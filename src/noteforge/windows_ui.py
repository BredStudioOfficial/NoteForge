"""Windows DPI and file-drop integration for NoteForge's own windows only."""

import ctypes
import os
from contextlib import contextmanager
from ctypes import wintypes


@contextmanager
def app_running_marker():
    """Let our installer ask for app closure without terminating user work."""
    if os.name != "nt":
        yield
        return
    system = ctypes.WinDLL("kernel32", use_last_error=True)
    system.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    system.CreateMutexW.restype = wintypes.HANDLE
    system.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = system.CreateMutexW(None, False, "Local\\BredStudio.NoteForge")
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        system.CloseHandle(handle)


def enable_dpi():
    if os.name == "nt":
        api = ctypes.WinDLL("user32", use_last_error=True)
        api.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        api.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
        # A false result can mean a manifest/host already selected the DPI mode.
        api.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


class FileDrop:
    """Receive the shell's HDROP data; never execute filenames or change UIPI policy."""

    def __init__(self, windows, receive):
        self.windows = []
        self.receive = receive
        if os.name != "nt":
            return
        self.shell = ctypes.WinDLL("shell32", use_last_error=True)
        self.controls = ctypes.WinDLL("comctl32", use_last_error=True)
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.user.GetAncestor.restype = wintypes.HWND
        self.shell.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
        self.shell.DragQueryFileW.argtypes = [
            wintypes.HANDLE,
            wintypes.UINT,
            wintypes.LPWSTR,
            wintypes.UINT,
        ]
        self.shell.DragQueryFileW.restype = wintypes.UINT
        self.shell.DragFinish.argtypes = [wintypes.HANDLE]
        callback_type = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t,
            wintypes.HWND,
            wintypes.UINT,
            ctypes.c_size_t,
            ctypes.c_ssize_t,
            ctypes.c_size_t,
            ctypes.c_size_t,
        )
        self.callback = callback_type(self._message)
        self.controls.SetWindowSubclass.argtypes = [
            wintypes.HWND,
            callback_type,
            ctypes.c_size_t,
            ctypes.c_size_t,
        ]
        self.controls.SetWindowSubclass.restype = wintypes.BOOL
        self.controls.RemoveWindowSubclass.argtypes = [
            wintypes.HWND,
            callback_type,
            ctypes.c_size_t,
        ]
        self.controls.DefSubclassProc.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            ctypes.c_size_t,
            ctypes.c_ssize_t,
        ]
        self.controls.DefSubclassProc.restype = ctypes.c_ssize_t
        for handle in windows:
            for candidate in (handle, self.user.GetAncestor(handle, 2)):
                if candidate and candidate not in self.windows:
                    if not self.controls.SetWindowSubclass(candidate, self.callback, id(self), 0):
                        self.close()
                        raise ctypes.WinError(ctypes.get_last_error())
                    self.shell.DragAcceptFiles(candidate, True)
                    self.windows.append(candidate)

    def _message(self, window, message, wparam, lparam, _subclass, _reference):
        if message == 0x0233:  # WM_DROPFILES
            paths = []
            try:
                count = self.shell.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)
                for index in range(min(count, 100)):
                    size = self.shell.DragQueryFileW(wparam, index, None, 0)
                    buffer = ctypes.create_unicode_buffer(size + 1)
                    self.shell.DragQueryFileW(wparam, index, buffer, size + 1)
                    paths.append(buffer.value)
                self.receive(tuple(paths))
            finally:
                self.shell.DragFinish(wparam)
            return 0
        return self.controls.DefSubclassProc(window, message, wparam, lparam)

    def close(self):
        for handle in self.windows:
            self.shell.DragAcceptFiles(handle, False)
            self.controls.RemoveWindowSubclass(handle, self.callback, id(self))
        self.windows.clear()
