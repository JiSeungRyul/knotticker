"""같은 데이터 파일을 쓰는 Knotticker가 두 개 뜨지 않게 막는다.

여러 개가 동시에 돌면 서로 stickers.json을 덮어써서 메모가 사라질 수 있다.
두 번째로 실행된 쪽은 이미 떠 있는 쪽에 "목록 창 보여줘" 신호만 보내고 종료한다.
"""
import ctypes
import hashlib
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


class SingleInstance:
    def __init__(self, data_path):
        tag = hashlib.md5(str(data_path).lower().encode("utf-8")).hexdigest()[:16]
        self.event_name = f"Local\\Knotticker-{tag}-show"
        # 핸들은 프로세스가 끝날 때까지 쥐고 있어야 잠금이 유지된다
        self.mutex = kernel32.CreateMutexW(None, False, f"Local\\Knotticker-{tag}")
        self.already_running = ctypes.get_last_error() == ERROR_ALREADY_EXISTS
        self.event = None
        if not self.already_running:
            self.event = kernel32.CreateEventW(None, False, False, self.event_name)

    def notify_existing(self):
        handle = kernel32.OpenEventW(EVENT_MODIFY_STATE, False, self.event_name)
        if handle:
            kernel32.SetEvent(handle)
            kernel32.CloseHandle(handle)

    def show_requested(self):
        return bool(self.event) and kernel32.WaitForSingleObject(self.event, 0) == WAIT_OBJECT_0
