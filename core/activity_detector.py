"""Windows activity detection using ctypes and psutil."""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import platform
from typing import Tuple, Optional

try:
    import psutil
except Exception as exc:
    psutil = None
    print(f'ActivityDetector: failed to import psutil: {exc}')

if platform.system() != 'Windows':
    raise RuntimeError('This module only supports Windows platform')

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

user32.GetForegroundWindow.restype = ctypes.wintypes.HWND
user32.GetWindowTextW.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetWindowThreadProcessId.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(ctypes.wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = ctypes.wintypes.DWORD
user32.GetLastInputInfo.argtypes = [ctypes.c_void_p]
user32.GetLastInputInfo.restype = ctypes.wintypes.BOOL
kernel32.GetTickCount.restype = ctypes.wintypes.DWORD
kernel32.OpenProcess.argtypes = [ctypes.wintypes.DWORD, ctypes.wintypes.BOOL, ctypes.wintypes.DWORD]
kernel32.OpenProcess.restype = ctypes.wintypes.HANDLE
kernel32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
kernel32.CloseHandle.restype = ctypes.wintypes.BOOL
kernel32.QueryFullProcessImageNameW.argtypes = [
    ctypes.wintypes.HANDLE,
    ctypes.wintypes.DWORD,
    ctypes.wintypes.LPWSTR,
    ctypes.POINTER(ctypes.wintypes.DWORD),
]
kernel32.QueryFullProcessImageNameW.restype = ctypes.wintypes.BOOL

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def get_foreground_window_handle() -> int:
    hwnd = user32.GetForegroundWindow()
    return int(hwnd or 0)


def get_window_text(hwnd: int) -> str:
    if not hwnd:
        return ''

    length = 1024
    buffer = ctypes.create_unicode_buffer(length)
    copied = user32.GetWindowTextW(ctypes.wintypes.HWND(hwnd), buffer, length)
    if copied <= 0:
        return ''
    return buffer.value


def get_window_process_id(hwnd: int) -> Optional[int]:
    if not hwnd:
        print('ActivityDetector: cannot resolve PID because HWND is empty')
        return None

    pid = ctypes.wintypes.DWORD(0)
    thread_id = user32.GetWindowThreadProcessId(ctypes.wintypes.HWND(hwnd), ctypes.byref(pid))
    if thread_id == 0:
        win_error = ctypes.get_last_error()
        print(f'ActivityDetector: GetWindowThreadProcessId failed for hwnd={hwnd}, win_error={win_error}')
        return None

    if pid.value == 0:
        print(f'ActivityDetector: GetWindowThreadProcessId returned thread_id={thread_id} but pid=0 for hwnd={hwnd}')
        return None

    return int(pid.value)


def get_process_name(pid: int) -> Optional[str]:
    if pid is None:
        print('ActivityDetector: process lookup skipped because PID is None')
        return None

    if psutil is None:
        print('ActivityDetector: psutil unavailable, falling back to WinAPI process lookup')
        return _get_process_name_via_winapi(pid)

    try:
        process = psutil.Process(pid)
        name = process.name()
        if name:
            return name

        exe_path = process.exe()
        if exe_path:
            return os.path.basename(exe_path)

        print(f'ActivityDetector: psutil resolved PID {pid} but process name is empty')
        return None
    except Exception as exc:
        print(f'ActivityDetector: psutil lookup failed for pid={pid}: {exc!r}')
        fallback_name = _get_process_name_via_winapi(pid)
        if fallback_name:
            print(f'ActivityDetector: WinAPI fallback resolved process name for pid={pid}: {fallback_name}')
        return fallback_name


def _get_process_name_via_winapi(pid: int) -> Optional[str]:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        win_error = ctypes.get_last_error()
        print(f'ActivityDetector: OpenProcess failed for pid={pid}, win_error={win_error}')
        return None

    try:
        buffer_length = ctypes.wintypes.DWORD(1024)
        buffer = ctypes.create_unicode_buffer(buffer_length.value)
        ok = kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(buffer_length))
        if not ok:
            win_error = ctypes.get_last_error()
            print(f'ActivityDetector: QueryFullProcessImageNameW failed for pid={pid}, win_error={win_error}')
            return None
        return os.path.basename(buffer.value)
    except Exception as exc:
        print(f'ActivityDetector: WinAPI fallback failed for pid={pid}: {exc!r}')
        return None
    finally:
        kernel32.CloseHandle(handle)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ('cbSize', ctypes.wintypes.UINT),
        ('dwTime', ctypes.wintypes.DWORD),
    ]


def get_idle_seconds() -> float:
    last_input = LASTINPUTINFO()
    last_input.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(last_input)):
        return 0.0

    tick_count = kernel32.GetTickCount()
    last_tick = last_input.dwTime

    if tick_count >= last_tick:
        elapsed_ms = tick_count - last_tick
    else:
        elapsed_ms = (0x100000000 + tick_count) - last_tick

    return elapsed_ms / 1000.0


def get_active_window_info(debug: bool = False) -> Tuple[int, str, Optional[int], Optional[str]]:
    hwnd = get_foreground_window_handle()
    title = get_window_text(hwnd)
    pid = get_window_process_id(hwnd)
    pname = get_process_name(pid) if pid is not None else None

    if debug:
        print(f'ActivityDetector Debug: hwnd={hwnd}')
        print(f'ActivityDetector Debug: pid={pid}')
        print(f'ActivityDetector Debug: process_name={pname or ""}')
        print(f'ActivityDetector Debug: window_title={title}')

    return hwnd, title, pid, pname


if __name__ == '__main__':
    hwnd, title, pid, pname = get_active_window_info(debug=True)
    idle = get_idle_seconds()
    print('HWND:', hwnd)
    print('Title:', title)
    print('PID:', pid)
    print('Process:', pname)
    print('Idle (s):', idle)
