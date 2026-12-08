import ctypes
import tkinter as tk
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from manager import ManagerWindow
from single_instance import SingleInstance
from storage import DATA_FILE

APP_ID = "Knotticker.StickyNotes"

if __name__ == "__main__":
    instance = SingleInstance(DATA_FILE.resolve())
    if instance.already_running:
        instance.notify_existing()
        sys.exit(0)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    root = tk.Tk()
    app = ManagerWindow(root, instance)
    app.restore_open_stickers()
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
