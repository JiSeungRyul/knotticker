import json
import os
import shutil
import sys
from pathlib import Path
from datetime import datetime
import uuid

if getattr(sys, "frozen", False):
    DATA_DIR = Path(os.environ["APPDATA"]) / "Knotticker"
else:
    DATA_DIR = Path(__file__).parent.parent / "data"
DATA_FILE = DATA_DIR / "stickers.json"
GROUPS_FILE = DATA_DIR / "groups.json"
BACKUP_FILE = DATA_DIR / "stickers.backup.json"

def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def read_json_list(path):
    if not path.exists():
        return []
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:
        print(f"Error loading {path.name}: {e}")
        return []

def write_json(path, data):
    """임시 파일에 다 쓴 뒤 교체한다. 쓰다가 꺼져도 기존 파일은 온전히 남는다."""
    ensure_data_dir()
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except Exception as e:
        print(f"Error saving {path.name}: {e}")
        return False

def backup_once():
    """그룹 기능 도입 전 데이터를 한 번만 보관한다."""
    if DATA_FILE.exists() and not BACKUP_FILE.exists():
        try:
            shutil.copy2(DATA_FILE, BACKUP_FILE)
        except Exception as e:
            print(f"Error backing up stickers: {e}")

def load_stickers():
    ensure_data_dir()
    backup_once()
    return read_json_list(DATA_FILE)

def save_stickers(stickers):
    return write_json(DATA_FILE, stickers)

def load_groups():
    ensure_data_dir()
    return read_json_list(GROUPS_FILE)

def save_groups(groups):
    return write_json(GROUPS_FILE, groups)

def create_group(name):
    return {
        "id": str(uuid.uuid4()),
        "name": name,
        "collapsed": False,
        "created_at": datetime.now().isoformat(),
    }

def create_sticker(text="", bg_color="#FFFACD", text_color="#2C3E50", font=("Segoe UI", 11)):
    return {
        "id": str(uuid.uuid4()),
        "title": "Untitled",
        "text": text,
        "bg_color": bg_color,
        "text_color": text_color,
        "font_family": font[0],
        "font_size": font[1],
        "bold": False,
        "italic": False,
        "underline": False,
        "strikethrough": False,
        "always_on_top": False,
        "group_id": None,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "x": 100,
        "y": 100,
        "width": 320,
        "height": 280,
    }

def update_sticker(stickers, sticker_id, **kwargs):
    for sticker in stickers:
        if sticker["id"] == sticker_id:
            sticker.update(kwargs)
            sticker["updated_at"] = datetime.now().isoformat()
            return True
    return False

def delete_sticker(stickers, sticker_id):
    return [s for s in stickers if s["id"] != sticker_id]
