"""같은 데이터 파일을 쓰는 Knotticker가 두 개 뜨지 않게 막고, 실행 중인 앱에 신호를 보낸다.

여러 개가 동시에 돌면 서로 stickers.json을 덮어써서 메모가 사라질 수 있다.
두 번째로 실행된 쪽은 이미 떠 있는 쪽에 "목록 창 보여줘" 신호만 보내고 종료한다.
설치 프로그램과 build.py는 "종료" 신호로 앱이 메모를 저장하고 스스로 끝나게 한다.
"""
import ctypes
import hashlib
import os
import subprocess
import time
from pathlib import Path
from ctypes import wintypes

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.OpenEventW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
kernel32.OpenEventW.restype = wintypes.HANDLE
kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
kernel32.WaitForSingleObject.restype = wintypes.DWORD
kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)

ERROR_ALREADY_EXISTS = 183
EVENT_MODIFY_STATE = 0x0002
WAIT_OBJECT_0 = 0


def installed_data_file():
    """exe로 실행될 때 쓰는 데이터 파일. storage.py의 frozen 경로와 같아야 한다."""
    return (Path(os.environ["APPDATA"]) / "Knotticker" / "stickers.json").resolve()


def names(data_path):
    tag = hashlib.md5(str(data_path).lower().encode("utf-8")).hexdigest()[:16]
    base = f"Local\\Knotticker-{tag}"
    return base, base + "-show", base + "-quit"


def signal(data_path, kind):
    """실행 중인 앱에 'show' 또는 'quit' 신호를 보낸다. 받을 앱이 없으면 False."""
    _, show, quit_ = names(data_path)
    handle = kernel32.OpenEventW(EVENT_MODIFY_STATE, False, show if kind == "show" else quit_)
    if not handle:
        return False
    kernel32.SetEvent(handle)
    kernel32.CloseHandle(handle)
    return True


def app_running():
    # 출력은 시스템 언어 인코딩(한국어 Windows는 cp949)이라 바이트로 받아 영문 이름만 찾는다
    result = subprocess.run(["tasklist", "/FI", "IMAGENAME eq knotticker.exe", "/NH"],
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return b"knotticker.exe" in result.stdout.lower()


def stop_running_app(data_path, timeout=5.0):
    """앱이 메모를 저장하고 스스로 끝나게 한다. 시간 안에 안 끝나면 강제 종료한다."""
    if not app_running():
        return "not running"
    if signal(data_path, "quit"):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not app_running():
                return "quit"
            time.sleep(0.2)
    subprocess.run(["taskkill", "/IM", "knotticker.exe", "/F"],
                   capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(1)
    return "killed"


class SingleInstance:
    def __init__(self, data_path):
        self.data_path = data_path
        mutex, show, quit_ = names(data_path)
        # 핸들은 프로세스가 끝날 때까지 쥐고 있어야 잠금이 유지된다
        self.mutex = kernel32.CreateMutexW(None, False, mutex)
        self.already_running = ctypes.get_last_error() == ERROR_ALREADY_EXISTS
        self.show_event = self.quit_event = None
        if not self.already_running:
            self.show_event = kernel32.CreateEventW(None, False, False, show)
            self.quit_event = kernel32.CreateEventW(None, False, False, quit_)

    def notify_existing(self):
        signal(self.data_path, "show")

    @staticmethod
    def _fired(event):
        return bool(event) and kernel32.WaitForSingleObject(event, 0) == WAIT_OBJECT_0

    def show_requested(self):
        return self._fired(self.show_event)

    def quit_requested(self):
        return self._fired(self.quit_event)
