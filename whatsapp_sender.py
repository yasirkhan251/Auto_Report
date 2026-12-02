import ctypes
import os
import struct
import time
from datetime import datetime
from pathlib import Path

from pywinauto import Desktop

from config import BASE_DIR

GROUP_NAME = "IM Team - Core"
WHATSAPP_START_WAIT_SECONDS = 8
GROUP_SEARCH_WAIT_SECONDS = 3
GROUP_OPEN_WAIT_SECONDS = 3
ATTACHMENT_PREVIEW_WAIT_SECONDS = 8
AFTER_SEND_WAIT_SECONDS = 4

CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
GMEM_ZEROINIT = 0x0040


def _copy_file_to_clipboard(path: Path) -> None:
    """Set a valid Windows CF_HDROP clipboard payload for one file."""
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)

    payload = struct.pack("<IiiII", 20, 0, 0, 0, 1)
    payload += (str(path) + "\0\0").encode("utf-16le")

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p

    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, len(payload))
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    locked = kernel32.GlobalLock(handle)
    if not locked:
        kernel32.GlobalFree(handle)
        raise ctypes.WinError(ctypes.get_last_error())
    ctypes.memmove(locked, payload, len(payload))
    kernel32.GlobalUnlock(handle)

    if not user32.OpenClipboard(None):
        kernel32.GlobalFree(handle)
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not user32.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error())
        if not user32.SetClipboardData(CF_HDROP, handle):
            raise ctypes.WinError(ctypes.get_last_error())
        handle = None
    finally:
        user32.CloseClipboard()
        if handle:
            kernel32.GlobalFree(handle)


def _copy_text_to_clipboard(value: str) -> None:
    import win32clipboard
    import win32con

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, value)
    finally:
        win32clipboard.CloseClipboard()


def _whatsapp_window():
    for window in Desktop(backend="uia").windows():
        try:
            if "whatsapp" in window.window_text().lower():
                return window
        except Exception:
            continue
    return None


def _read_accessible_text(window) -> list[str]:
    """Collect text exposed by WhatsApp's Windows UI Automation tree."""
    texts = []
    try:
        title = window.window_text().strip()
        if title:
            texts.append(title)
        for control in window.descendants():
            try:
                name = control.window_text().strip()
                if name:
                    texts.append(name)
            except Exception:
                continue
    except Exception:
        pass
    return texts


def _open_and_verify_group(window) -> None:
    """Use Ctrl+F and keyboard selection; never send unless the group is verified."""
    window.set_focus()
    time.sleep(0.5)

    print(f"Searching WhatsApp for '{GROUP_NAME}' using Ctrl+F...")
    window.type_keys("^f", set_foreground=True)
    time.sleep(0.5)
    _copy_text_to_clipboard(GROUP_NAME)
    window.type_keys("^v", set_foreground=True)
    time.sleep(GROUP_SEARCH_WAIT_SECONDS)

    # User-confirmed interaction: Down selects the first matching chat result;
    # Enter opens it. No screen coordinates or mouse pointer are used.
    window.type_keys("{DOWN}", set_foreground=True)
    time.sleep(0.3)
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(GROUP_OPEN_WAIT_SECONDS)

    visible_text = _read_accessible_text(window)
    print("Checking WhatsApp's accessible chat text...")
    if not any(GROUP_NAME.casefold() in item.casefold() for item in visible_text):
        raise RuntimeError(
            f"Could not verify the active chat is '{GROUP_NAME}'. "
            "No images were sent. Your WhatsApp version may not expose the "
            "chat header through Windows UI Automation."
        )

    print(f"Verified active WhatsApp chat: {GROUP_NAME}")


def _send_one_image(window, label: str, path: Path, captured_at: datetime) -> None:
    caption_label = "KOL Fo update" if label == "FO" else "KOL IFo update"
    caption = f"{caption_label} {captured_at.strftime('%I:%M %p')}"

    print(f"Attaching {label}: {path.name}")
    _copy_file_to_clipboard(path)
    window.set_focus()
    time.sleep(0.5)
    window.type_keys("^v", set_foreground=True)
    print(f"Waiting for WhatsApp to prepare the {label} image...")
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)

    _copy_text_to_clipboard(caption)
    window.type_keys("^v", set_foreground=True)
    time.sleep(1)

    print(f"Submitting {label} image to WhatsApp...")
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)
    print(f"{label} send action submitted: {caption}")


def send_images(results: dict) -> None:
    """Send FO and IFO separately, only after verifying the exact group."""
    paths = {}
    for label in ("FO", "IFO"):
        if label not in results:
            raise ValueError(f"Missing {label} screenshot result.")
        path = Path(results[label]["path"])
        if not path.is_file():
            raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
        paths[label] = path

    print("Opening WhatsApp Desktop...")
    try:
        os.startfile("whatsapp://")
    except OSError:
        pass
    time.sleep(WHATSAPP_START_WAIT_SECONDS)

    window = _whatsapp_window()
    if window is None:
        raise RuntimeError(
            "WhatsApp Desktop window was not detected. Open WhatsApp and sign in."
        )

    _open_and_verify_group(window)
    captured_at = datetime.now().astimezone()
    _send_one_image(window, "FO", paths["FO"], captured_at)
    _send_one_image(window, "IFO", paths["IFO"], captured_at)

    print(f"Both image send actions were submitted to '{GROUP_NAME}'.")
