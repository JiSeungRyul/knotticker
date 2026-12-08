"""노트 목록 창에서 쓰는 다크 테마 위젯: 팝업 메뉴, 입력/확인 창, 아이콘 버튼, 툴팁."""
import tkinter as tk

BG = "#202020"
CARD = "#2b2b2b"
CARD_SELECTED = "#3a3a3a"
FG = "#f0f0f0"
MUTED = "#8a8a8a"
BORDER = "#3d3d3d"
HOVER = "#383838"
DANGER = "#ff7b72"
ACCENT = "#FFFACD"

FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 8)
FONT_BOLD = ("Segoe UI", 10, "bold")


def bordered_toplevel(root):
    top = tk.Toplevel(root, bg=BORDER)
    top.overrideredirect(True)
    top.attributes("-topmost", True)
    inner = tk.Frame(top, bg=CARD)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    return top, inner


def place_on_screen(top, x, y):
    top.update_idletasks()
    w, h = top.winfo_reqwidth(), top.winfo_reqheight()
    x = min(x, top.winfo_screenwidth() - w - 4)
    y = min(y, top.winfo_screenheight() - h - 4)
    top.geometry(f"+{max(x, 0)}+{max(y, 0)}")


class PopupMenu:
    """항목 목록으로 그리는 팝업 메뉴.

    items: ("item", 라벨, 콜백, {"danger": bool, "checked": bool, "indent": bool})
           ("label", 텍스트) — 작은 회색 소제목
           ("sep",)
    """

    current = None

    def __init__(self, root, items, x, y):
        if PopupMenu.current:
            PopupMenu.current.close()
        PopupMenu.current = self
        self.root = root
        self.top, body = bordered_toplevel(root)
        frame = tk.Frame(body, bg=CARD)
        frame.pack(fill=tk.BOTH, expand=True, pady=4)
        for entry in items:
            kind = entry[0]
            if kind == "sep":
                tk.Frame(frame, bg=BORDER, height=1).pack(fill=tk.X, padx=8, pady=4)
            elif kind == "label":
                tk.Label(frame, text=entry[1], bg=CARD, fg=MUTED, font=FONT_SMALL,
                         anchor="w").pack(fill=tk.X, padx=14, pady=(4, 2))
            else:
                self.add_item(frame, *entry[1:])
        place_on_screen(self.top, x, y)
        self.top.bind("<Escape>", lambda e: self.close())
        self.top.bind("<FocusOut>", self.on_focus_out)
        self.top.focus_force()
        # 메뉴를 연 클릭이 곧바로 닫기로 처리되지 않도록 한 박자 늦게 건다
        self.root.after(1, lambda: self.root.bind("<ButtonPress>", lambda e: self.close()))

    def add_item(self, frame, text, command, opts=None):
        opts = opts or {}
        fg = DANGER if opts.get("danger") else FG
        row = tk.Frame(frame, bg=CARD, cursor="hand2")
        row.pack(fill=tk.X, padx=4)
        lead = "✓" if opts.get("checked") else ""
        check = tk.Label(row, text=lead, bg=CARD, fg=ACCENT, font=FONT_SMALL, width=2)
        check.pack(side=tk.LEFT, padx=(6 if opts.get("indent") else 2, 0))
        label = tk.Label(row, text=text, bg=CARD, fg=fg, font=FONT, anchor="w")
        label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 18), pady=5)
        widgets = (row, check, label)

        def paint(color):
            for widget in widgets:
                widget.configure(bg=color)

        for widget in widgets:
            widget.bind("<Enter>", lambda e: paint(HOVER))
            widget.bind("<Leave>", lambda e: paint(CARD))
            widget.bind("<ButtonRelease-1>", lambda e: self.run(command))

    def run(self, command):
        self.close()
        self.root.after_idle(command)

    def on_focus_out(self, event):
        self.top.after(50, self.close_if_unfocused)

    def close_if_unfocused(self):
        try:
            focus = self.top.focus_get()
        except (KeyError, tk.TclError):
            focus = None
        if focus is None or not str(focus).startswith(str(self.top)):
            self.close()

    def close(self):
        if PopupMenu.current is self:
            PopupMenu.current = None
        try:
            self.root.unbind("<ButtonPress>")
            self.top.destroy()
        except tk.TclError:
            pass


class Dialog:
    """창 가운데에 뜨는 모달 창. ask_text / ask_confirm에서 쓴다."""

    def __init__(self, root, title, message):
        self.root = root
        self.result = None
        self.top, body = bordered_toplevel(root)
        self.body = tk.Frame(body, bg=CARD)
        self.body.pack(fill=tk.BOTH, expand=True, padx=18, pady=16)
        tk.Label(self.body, text=title, bg=CARD, fg=FG, font=("Segoe UI", 11, "bold"),
                 anchor="w").pack(fill=tk.X)
        if message:
            tk.Label(self.body, text=message, bg=CARD, fg=MUTED, font=FONT, anchor="w",
                     justify=tk.LEFT, wraplength=260).pack(fill=tk.X, pady=(6, 0))
        self.top.bind("<Escape>", lambda e: self.finish(None))

    def buttons(self, ok_text, ok_value, danger=False):
        row = tk.Frame(self.body, bg=CARD)
        row.pack(fill=tk.X, pady=(16, 0))
        ok_bg = DANGER if danger else ACCENT
        ok = tk.Label(row, text=ok_text, bg=ok_bg, fg="#1f1f1f", font=FONT_BOLD,
                      padx=14, pady=4, cursor="hand2")
        ok.pack(side=tk.RIGHT)
        ok.bind("<Button-1>", lambda e: self.finish(ok_value()))
        cancel = tk.Label(row, text="취소", bg=CARD, fg=MUTED, font=FONT, padx=12, pady=4, cursor="hand2")
        cancel.pack(side=tk.RIGHT, padx=(0, 4))
        cancel.bind("<Button-1>", lambda e: self.finish(None))
        cancel.bind("<Enter>", lambda e: cancel.configure(fg=FG))
        cancel.bind("<Leave>", lambda e: cancel.configure(fg=MUTED))
        self.top.bind("<Return>", lambda e: self.finish(ok_value()))

    def show(self, focus=None):
        self.top.update_idletasks()
        w, h = 300, self.top.winfo_reqheight()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        y = self.root.winfo_rooty() + 140
        self.top.geometry(f"{w}x{h}+{x}+{y}")
        self.top.grab_set()
        (focus or self.top).focus_force()
        self.root.wait_window(self.top)
        return self.result

    def finish(self, value):
        self.result = value
        self.top.grab_release()
        self.top.destroy()


def ask_text(root, title, message="", initial=""):
    dialog = Dialog(root, title, message)
    entry = tk.Entry(dialog.body, bg=BG, fg=FG, insertbackground=FG, relief=tk.FLAT, bd=0,
                     font=FONT, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
    entry.pack(fill=tk.X, pady=(10, 0), ipady=6)
    entry.insert(0, initial)
    entry.select_range(0, tk.END)
    dialog.buttons("확인", lambda: entry.get())
    return dialog.show(focus=entry)


def ask_confirm(root, title, message, ok_text="삭제"):
    dialog = Dialog(root, title, message)
    dialog.buttons(ok_text, lambda: True, danger=True)
    return bool(dialog.show())


def show_notice(root, title, message):
    dialog = Dialog(root, title, message)
    dialog.buttons("확인", lambda: None)
    dialog.show()


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def show(self, event=None):
        if self.tip:
            return
        self.tip, body = bordered_toplevel(self.widget)
        tk.Label(body, text=self.text, bg=CARD, fg=FG, font=FONT_SMALL, padx=8, pady=3).pack()
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        place_on_screen(self.tip, x, y)

    def hide(self, event=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


def folder_plus_button(parent, command, size=28):
    """폴더 모양에 작은 +가 붙은 아이콘 버튼. 새 메모(+)와 구분된다."""
    canvas = tk.Canvas(parent, width=size, height=size, bg=BG, highlightthickness=0, bd=0, cursor="hand2")
    # 폴더 몸통과 탭
    folder = canvas.create_polygon(5, 9, 11, 9, 13, 11, 22, 11, 22, 21, 5, 21,
                                   outline=MUTED, fill="", width=1.6, joinstyle=tk.ROUND)
    # 오른쪽 아래 + 배지
    badge = canvas.create_oval(15, 15, 26, 26, fill=BG, outline=BG)
    plus = [canvas.create_line(20.5, 17.5, 20.5, 23.5, fill=MUTED, width=1.8, capstyle=tk.ROUND),
            canvas.create_line(17.5, 20.5, 23.5, 20.5, fill=MUTED, width=1.8, capstyle=tk.ROUND)]

    def paint(color):
        canvas.itemconfigure(folder, outline=color)
        for line in plus:
            canvas.itemconfigure(line, fill=color)

    canvas.bind("<Enter>", lambda e: paint(FG))
    canvas.bind("<Leave>", lambda e: paint(MUTED))
    canvas.bind("<ButtonRelease-1>", lambda e: command())
    canvas.itemconfigure(badge, state=tk.NORMAL)
    Tooltip(canvas, "새 그룹")
    return canvas
