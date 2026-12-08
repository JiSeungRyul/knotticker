import ctypes
import queue
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from storage import (load_stickers, save_stickers, create_sticker, delete_sticker,
                     load_groups, save_groups, create_group)
from sticker import StickerWindow
from tray import Tray
from config import ICON_PATH
from ui import (BG, CARD, CARD_SELECTED, FG, MUTED, ACCENT, PopupMenu, ask_text, ask_confirm,
                show_notice, folder_plus_button)

user32 = ctypes.windll.user32
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WM_SETICON = 0x0080
LR_LOADFROMFILE = 0x00000010
IMAGE_ICON = 1

PLACEHOLDER = "검색..."
WIDTH, HEIGHT = 340, 600
DRAG_THRESHOLD = 5


def native_handle(window):
    return user32.GetParent(window.winfo_id())


def format_date(value):
    if not value:
        return ""
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        return ""
    if when.year == datetime.now().year:
        return f"{when.month}월 {when.day}일"
    return f"{when.year}년 {when.month}월 {when.day}일"


class ManagerWindow:
    def __init__(self, root, instance=None):
        self.root = root
        self.instance = instance
        self.root.title("Knotticker")
        self.root.geometry(f"{WIDTH}x{HEIGHT}+80+80")
        self.root.overrideredirect(True)
        self.root.configure(bg=BG)

        self.stickers = load_stickers()
        self.groups = load_groups()
        self.open_windows = {}
        self.quitting = False
        self.commands = queue.Queue()
        self.selected_id = None
        self.cards = {}
        self.drag_offset = (0, 0)
        self.search_has_placeholder = True
        self.group_rows = []
        self.ungrouped_row = None
        self.group_drag = None
        self.drop_line = None

        self.create_ui()
        self.refresh_list()
        self.setup_taskbar()
        self.setup_autosave()
        self.tray = Tray(self.commands)
        self.tray.start()
        self.root.after(150, self.process_commands)

    def setup_taskbar(self):
        self.root.update_idletasks()
        hwnd = native_handle(self.root)
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW)
        self.root.withdraw()
        self.root.deiconify()
        for flag, size in ((0, 16), (1, 32)):
            hicon = user32.LoadImageW(None, ICON_PATH, IMAGE_ICON, size, size, LR_LOADFROMFILE)
            if hicon:
                user32.SendMessageW(hwnd, WM_SETICON, flag, hicon)

    def process_commands(self):
        while True:
            try:
                command = self.commands.get_nowait()
            except queue.Empty:
                break
            self.handle_command(command)
        if self.instance and self.instance.quit_requested():
            self.quit_app()
            return
        if self.instance and self.instance.show_requested():
            self.show_list()
        self.root.after(150, self.process_commands)

    def handle_command(self, command):
        if command == "list":
            self.show_list()
        elif command == "new":
            self.create_new_sticker()
        elif command == "show_all":
            for window in list(self.open_windows.values()):
                window.show()
        elif command == "hide_all":
            for window in list(self.open_windows.values()):
                window.hide()
        elif command == "quit":
            self.quit_app()

    def restore_open_stickers(self):
        restored = [s for s in self.stickers if s.get('open')]
        for sticker in restored:
            self.open_sticker(sticker)
        if restored:
            self.root.withdraw()

    def create_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Vertical.TScrollbar", background=CARD, troughcolor=BG,
                        bordercolor=BG, lightcolor=CARD, darkcolor=CARD, arrowcolor=MUTED)

        header = tk.Frame(self.root, bg=BG, height=44)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        header.bind("<ButtonPress-1>", self.start_drag)
        header.bind("<B1-Motion>", self.drag)

        tk.Button(header, text="+", command=self.create_new_sticker, bg=BG, fg=FG,
                  activebackground=BG, activeforeground=FG, relief=tk.FLAT, bd=0,
                  font=("Segoe UI", 14), cursor="hand2").pack(side=tk.LEFT, padx=(12, 4))
        folder_plus_button(header, self.prompt_new_group).pack(side=tk.LEFT)
        tk.Button(header, text="✕", command=self.on_closing, bg=BG, fg=FG,
                  activebackground=BG, activeforeground=FG, relief=tk.FLAT, bd=0,
                  font=("Segoe UI", 11), cursor="hand2").pack(side=tk.RIGHT, padx=10)

        heading = tk.Label(self.root, text="Knotticker", bg=BG, fg=FG, font=("Segoe UI", 16, "bold"), anchor="w")
        heading.pack(fill=tk.X, padx=16, pady=(0, 10))
        heading.bind("<ButtonPress-1>", self.start_drag)
        heading.bind("<B1-Motion>", self.drag)

        search_wrap = tk.Frame(self.root, bg=BG)
        search_wrap.pack(fill=tk.X, padx=14, pady=(0, 12))
        self.search = tk.Entry(search_wrap, bg=CARD, fg=MUTED, insertbackground=FG, relief=tk.FLAT,
                               bd=0, font=("Segoe UI", 10))
        self.search.pack(fill=tk.X, ipady=7, padx=2)
        self.search.insert(0, PLACEHOLDER)
        self.search.bind("<FocusIn>", self.on_search_focus_in)
        self.search.bind("<FocusOut>", self.on_search_focus_out)
        self.search.bind("<KeyRelease>", lambda e: self.refresh_list())

        list_wrap = tk.Frame(self.root, bg=BG)
        list_wrap.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(list_wrap, bg=BG, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(list_wrap, orient=tk.VERTICAL, command=self.canvas.yview,
                                  style="Dark.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.update_scroll_region())
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        for widget in (self.canvas, self.inner):
            widget.bind("<Button-3>", self.blank_menu)
        self.root.bind_all("<MouseWheel>", self.on_wheel)

    def update_scroll_region(self):
        width = self.canvas.winfo_width()
        height = max(self.inner.winfo_reqheight(), self.canvas.winfo_height())
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def on_canvas_resize(self, event):
        self.canvas.itemconfigure(self.win_id, width=event.width)
        self.update_scroll_region()

    def on_wheel(self, event):
        first, last = self.canvas.yview()
        if last - first >= 1.0:
            return
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def on_search_focus_in(self, event):
        if self.search_has_placeholder:
            self.search.delete(0, tk.END)
            self.search.configure(fg=FG)
            self.search_has_placeholder = False

    def on_search_focus_out(self, event):
        if not self.search.get():
            self.search.insert(0, PLACEHOLDER)
            self.search.configure(fg=MUTED)
            self.search_has_placeholder = True

    def search_query(self):
        if self.search_has_placeholder:
            return ""
        return self.search.get().strip().lower()

    def refresh_list(self):
        if self.group_drag and self.group_drag["active"]:
            return  # 드래그 중에는 다시 그리지 않는다. 놓을 때 다시 그린다
        for child in self.inner.winfo_children():
            child.destroy()
        self.cards = {}
        self.group_rows = []
        self.ungrouped_row = None
        self.drop_line = None
        query = self.search_query()
        items = [s for s in self.stickers
                 if query in s.get('title', '').lower() or query in s.get('text', '').lower()]
        items.sort(key=lambda s: s.get('updated_at', ''), reverse=True)

        group_ids = {g['id'] for g in self.groups}
        for group in self.groups:
            members = [s for s in items if s.get('group_id') == group['id']]
            if query and not members:
                continue
            collapsed = group.get('collapsed', False) and not query
            self.build_group_header(group, len(members), collapsed)
            if not collapsed:
                for sticker in members:
                    self.build_card(sticker)

        ungrouped = [s for s in items if s.get('group_id') not in group_ids]
        if self.groups and ungrouped:
            self.build_group_header(None, len(ungrouped), False)
        for sticker in ungrouped:
            self.build_card(sticker)
        if self.selected_id not in self.cards:
            self.selected_id = None
        self.paint_cards()

    def build_group_header(self, group, count, collapsed):
        row = tk.Frame(self.inner, bg=BG)
        row.pack(fill=tk.X, padx=14, pady=(4, 6))
        if group is None:
            text = "그룹 없음"
        else:
            text = f"{'▶' if collapsed else '▼'}  {group['name']}"
            row.configure(cursor="hand2")
        name = tk.Label(row, text=text, bg=BG, fg=FG, font=("Segoe UI", 10, "bold"), anchor="w")
        name.pack(side=tk.LEFT)
        counter = tk.Label(row, text=str(count), bg=BG, fg=MUTED, font=("Segoe UI", 9))
        counter.pack(side=tk.LEFT, padx=6)
        if group is None:
            self.ungrouped_row = row
        else:
            gid = group['id']
            for widget in (row, name, counter):
                widget.bind("<ButtonPress-1>", lambda e, i=gid: self.group_press(e, i))
                widget.bind("<B1-Motion>", self.group_motion)
                widget.bind("<ButtonRelease-1>", self.group_release)
                widget.bind("<Button-3>", lambda e, i=gid: self.group_menu(e, i))
            self.group_rows.append((gid, row, name))

    def group_press(self, event, gid):
        self.group_drag = {"gid": gid, "y": event.y_root, "active": False, "target": None}

    def group_motion(self, event):
        drag = self.group_drag
        if not drag or self.search_query():
            return
        if not drag["active"]:
            if abs(event.y_root - drag["y"]) < DRAG_THRESHOLD:
                return
            drag["active"] = True
            for gid, row, name in self.group_rows:
                if gid == drag["gid"]:
                    name.configure(fg=MUTED)
            self.drop_line = tk.Frame(self.inner, bg=ACCENT, height=2)
        drag["target"] = self.drop_index(event.y_root)
        self.drop_line.place(x=14, y=self.drop_y(drag["target"]), relwidth=1, width=-28)

    def group_release(self, event):
        drag, self.group_drag = self.group_drag, None
        if not drag:
            return
        if not drag["active"]:
            self.toggle_group(drag["gid"])
        elif drag["target"] is None:
            self.refresh_list()
        else:
            self.reorder_group(drag["gid"], drag["target"])

    def drop_index(self, y_root):
        for index, (gid, row, name) in enumerate(self.group_rows):
            if y_root < row.winfo_rooty() + row.winfo_height() / 2:
                return index
        return len(self.group_rows)

    def drop_y(self, index):
        if index < len(self.group_rows):
            return max(self.group_rows[index][1].winfo_y() - 3, 0)
        if self.ungrouped_row:
            return max(self.ungrouped_row.winfo_y() - 3, 0)
        return max(self.inner.winfo_reqheight() - 6, 0)

    def group_index(self, gid):
        return next(i for i, g in enumerate(self.groups) if g['id'] == gid)

    def reorder_group(self, gid, index):
        old = self.group_index(gid)
        group = self.groups.pop(old)
        if index > old:
            index -= 1
        self.groups.insert(index, group)
        save_groups(self.groups)
        self.refresh_list()

    def move_group(self, gid, delta):
        old = self.group_index(gid)
        new = old + delta
        if 0 <= new < len(self.groups):
            self.groups[old], self.groups[new] = self.groups[new], self.groups[old]
            save_groups(self.groups)
            self.refresh_list()

    def build_card(self, sticker):
        sid = sticker['id']
        card = tk.Frame(self.inner, bg=CARD, cursor="hand2")
        card.pack(fill=tk.X, padx=14, pady=(0, 10))
        accent = tk.Frame(card, bg=sticker['bg_color'], height=3)
        accent.pack(fill=tk.X)
        body = tk.Frame(card, bg=CARD)
        body.pack(fill=tk.X, padx=12, pady=(6, 10))
        date = tk.Label(body, text=format_date(sticker.get('updated_at')), bg=CARD,
                        fg=sticker['bg_color'], font=("Segoe UI", 8), anchor="e")
        date.pack(fill=tk.X)
        title = tk.Label(body, text=sticker.get('title') or 'Untitled', bg=CARD, fg=FG,
                         font=("Segoe UI", 10), anchor="w", justify=tk.LEFT, wraplength=280)
        title.pack(fill=tk.X, pady=(2, 0))
        fold = tk.Label(card, text="◢", bg=CARD, fg="#5a5a5a", font=("Segoe UI", 7), bd=0)
        fold.pack(side=tk.RIGHT, anchor="se", padx=4, pady=(0, 2))

        widgets = [card, body, title, date, fold]
        for widget in widgets:
            widget.bind("<Button-1>", lambda e, i=sid: self.select(i))
            widget.bind("<Double-Button-1>", lambda e, i=sid: self.open_by_id(i))
            widget.bind("<Button-3>", lambda e, i=sid: self.card_menu(e, i))
        self.cards[sid] = widgets

    def paint_cards(self):
        for sid, widgets in self.cards.items():
            color = CARD_SELECTED if sid == self.selected_id else CARD
            for widget in widgets:
                widget.configure(bg=color)

    def select(self, sid):
        self.selected_id = sid
        self.paint_cards()

    def find(self, sid):
        return next((s for s in self.stickers if s['id'] == sid), None)

    def open_by_id(self, sid):
        sticker = self.find(sid)
        if sticker:
            self.open_sticker(sticker)

    def card_menu(self, event, sid):
        self.select(sid)
        items = [("item", "열기", lambda: self.open_by_id(sid)), ("sep",)]
        items += self.move_items(sid)
        items += [("sep",), ("item", "삭제", self.delete_selected, {"danger": True})]
        PopupMenu(self.root, items, event.x_root, event.y_root)

    def move_items(self, sid):
        sticker = self.find(sid)
        current = sticker.get('group_id') if sticker else None
        group_ids = {g['id'] for g in self.groups}
        items = [("label", "그룹으로 이동")]
        for group in self.groups:
            items.append(("item", group['name'], lambda g=group['id']: self.move_to_group(sid, g),
                          {"checked": group['id'] == current}))
        items.append(("item", "그룹 없음", lambda: self.move_to_group(sid, None),
                      {"checked": current not in group_ids}))
        items.append(("item", "새 그룹 만들어 이동", lambda: self.move_to_new_group(sid)))
        return items

    def find_group(self, gid):
        return next((g for g in self.groups if g['id'] == gid), None)

    def ask_group_name(self, title, initial=""):
        name = ask_text(self.root, title, "그룹 이름을 입력하세요.", initial)
        if name is None:
            return None
        name = name.strip()
        if not name:
            return None
        if any(g['name'] == name and g['name'] != initial for g in self.groups):
            show_notice(self.root, title, f"'{name}' 그룹이 이미 있습니다.")
            return None
        return name

    def add_group(self, name):
        group = create_group(name)
        self.groups.append(group)
        save_groups(self.groups)
        return group

    def prompt_new_group(self):
        name = self.ask_group_name("새 그룹")
        if name:
            self.add_group(name)
            self.refresh_list()

    def move_to_group(self, sid, gid):
        sticker = self.find(sid)
        if not sticker:
            return
        sticker['group_id'] = gid
        save_stickers(self.stickers)
        self.refresh_list()

    def move_to_new_group(self, sid):
        name = self.ask_group_name("새 그룹")
        if name:
            self.move_to_group(sid, self.add_group(name)['id'])

    def toggle_group(self, gid):
        group = self.find_group(gid)
        if not group or self.search_query():
            return
        group['collapsed'] = not group.get('collapsed', False)
        save_groups(self.groups)
        self.refresh_list()

    def blank_menu(self, event):
        items = [("item", "새 메모", self.create_new_sticker),
                 ("item", "새 그룹", self.prompt_new_group)]
        if self.groups:
            items += [("sep",),
                      ("item", "모든 그룹 펼치기", lambda: self.set_all_collapsed(False)),
                      ("item", "모든 그룹 접기", lambda: self.set_all_collapsed(True))]
        PopupMenu(self.root, items, event.x_root, event.y_root)

    def set_all_collapsed(self, collapsed):
        for group in self.groups:
            group['collapsed'] = collapsed
        save_groups(self.groups)
        self.refresh_list()

    def group_menu(self, event, gid):
        index = self.group_index(gid)
        items = [("item", "이름 바꾸기", lambda: self.rename_group(gid))]
        moves = []
        if index > 0:
            moves.append(("item", "위로 이동", lambda: self.move_group(gid, -1)))
        if index < len(self.groups) - 1:
            moves.append(("item", "아래로 이동", lambda: self.move_group(gid, 1)))
        if moves:
            items += [("sep",)] + moves
        items += [("sep",), ("item", "그룹 삭제", lambda: self.delete_group(gid), {"danger": True})]
        PopupMenu(self.root, items, event.x_root, event.y_root)

    def rename_group(self, gid):
        group = self.find_group(gid)
        if not group:
            return
        name = self.ask_group_name("이름 바꾸기", group['name'])
        if name and name != group['name']:
            group['name'] = name
            save_groups(self.groups)
            self.refresh_list()

    def delete_group(self, gid):
        group = self.find_group(gid)
        if not group:
            return
        members = [s for s in self.stickers if s.get('group_id') == gid]
        message = f"'{group['name']}' 그룹을 삭제할까요?"
        if members:
            message += f"\n안에 있는 메모 {len(members)}개는 삭제되지 않고 '그룹 없음'으로 이동합니다."
        if not ask_confirm(self.root, "그룹 삭제", message):
            return
        for sticker in members:
            sticker['group_id'] = None
        save_stickers(self.stickers)
        self.groups = [g for g in self.groups if g['id'] != gid]
        save_groups(self.groups)
        self.refresh_list()

    def create_new_sticker(self):
        new_sticker = create_sticker()
        self.stickers.append(new_sticker)
        save_stickers(self.stickers)
        self.refresh_list()
        self.open_sticker(new_sticker)

    def delete_selected(self):
        if self.selected_id:
            self.delete_note(self.selected_id)

    def delete_note(self, sid):
        sticker = self.find(sid)
        if not sticker:
            return
        title = sticker.get('title') or 'Untitled'
        if not ask_confirm(self.root, "노트 삭제", f"'{title}' 노트를 삭제할까요?\n삭제하면 되돌릴 수 없습니다."):
            return
        if sid in self.open_windows:
            self.open_windows.pop(sid).window.destroy()
        self.stickers = delete_sticker(self.stickers, sid)
        if self.selected_id == sid:
            self.selected_id = None
        save_stickers(self.stickers)
        self.refresh_list()

    def open_sticker(self, sticker_data):
        sticker_id = sticker_data['id']
        if sticker_id in self.open_windows:
            self.open_windows[sticker_id].restore()
        else:
            sticker_data['open'] = True
            save_stickers(self.stickers)
            window = StickerWindow(
                self.root,
                sticker_data,
                on_update_callback=self.on_sticker_update,
                on_close_callback=self.on_sticker_close,
                on_new_callback=self.create_new_sticker,
                on_list_callback=self.show_list,
                on_delete_callback=self.delete_note
            )
            self.open_windows[sticker_id] = window

    def on_sticker_update(self, sticker_data):
        for i, sticker in enumerate(self.stickers):
            if sticker['id'] == sticker_data['id']:
                self.stickers[i] = sticker_data
                break
        save_stickers(self.stickers)
        self.refresh_list()

    def on_sticker_close(self, sticker_id):
        self.open_windows.pop(sticker_id, None)
        if self.quitting:
            return
        for sticker in self.stickers:
            if sticker['id'] == sticker_id:
                sticker['open'] = False
                save_stickers(self.stickers)
                break

    def setup_autosave(self):
        def autosave():
            for sticker_id, window in list(self.open_windows.items()):
                try:
                    sticker = window.sticker_data
                    sticker['x'] = window.window.winfo_x()
                    sticker['y'] = window.window.winfo_y()
                    self.on_sticker_update(sticker)
                except:
                    pass
            self.root.after(5000, autosave)

        self.root.after(5000, autosave)

    def start_drag(self, event):
        self.drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def drag(self, event):
        self.root.geometry(f"+{event.x_root - self.drag_offset[0]}+{event.y_root - self.drag_offset[1]}")

    def show_list(self):
        self.root.deiconify()
        self.root.lift()

    def on_closing(self):
        self.root.withdraw()

    def quit_app(self):
        self.quitting = True
        self.tray.stop()
        for window in list(self.open_windows.values()):
            window.on_closing()
        save_stickers(self.stickers)
        self.root.destroy()
