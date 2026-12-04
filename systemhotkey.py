"""
file: systemhotkey.py
description: 系统热键模块，用于注册 Ctrl + Shift + Alt + A 快捷键。
author: IYATT-yx
copyright:  Copyright (c) 2026 IYATT-yx.
            Licensed under the MIT License. See LICENSE file in the project root for full license information.
"""
import ctypes
from ctypes import wintypes
import threading

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

# 修饰键常量
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000  # 防止长按重复触发

VK_A = 0x41  # 'A' 键虚拟键码
ERROR_HOTKEY_ALREADY_REGISTERED = 1409


class SystemHotkey:
    def __init__(self, onTrigger):
        self.onTrigger = onTrigger
        self.threadId = None
        self.thread = None
        self.hotkeyId = 1
        self.lastError = 0

    def start(self, modifiers: int, vk: int) -> bool:
        ready = threading.Event()
        result = {"ok": False, "err": 0}

        def msgLoop():
            self.threadId = kernel32.GetCurrentThreadId()
            ok = bool(user32.RegisterHotKey(None, self.hotkeyId, modifiers, vk))
            err = ctypes.get_last_error() if not ok else 0
            result["ok"] = ok
            result["err"] = err
            self.lastError = err
            ready.set()
            if not ok:
                return

            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == WM_HOTKEY and msg.wParam == self.hotkeyId:
                    self.onTrigger()
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

            user32.UnregisterHotKey(None, self.hotkeyId)

        self.thread = threading.Thread(target=msgLoop, daemon=True)
        self.thread.start()
        ready.wait(timeout=3)
        return result["ok"]

    def stop(self):
        if self.threadId:
            user32.PostThreadMessageW(self.threadId, WM_QUIT, 0, 0)