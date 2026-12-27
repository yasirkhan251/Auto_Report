import ctypes
import os
import re
import struct
import time
from pathlib import Path

from pywinauto import Desktop

from config import BASE_DIR, LOCATION_SHORT

GROUP_NAME = "IM Team - Core"
WHATSAPP_START_WAIT_SECONDS = 10
GROUP_SEARCH_WAIT_SECONDS = 3
GROUP_OPEN_WAIT_SECONDS = 3
ATTACHMENT_PREVIEW_WAIT_SECONDS = 8
AFTER_SEND_WAIT_SECONDS = 2
MESSAGE_VERIFY_TIMEOUT_SECONDS = 25
MESSAGE_VERIFY_POLL_SECONDS = 1
CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
GMEM_ZEROINIT = 0x0040


def _copy_file_to_clipboard(path: Path) -> None:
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


def _whatsapp_window():
    for window in Desktop(backend="uia").windows():
        try:
            if "whatsapp" in window.window_text().lower():
                return window
        except Exception:
            continue
    return None


def _focus_whatsapp(window):
    try:
        if window.is_minimized():
            window.restore()
    except Exception:
        pass
    window.set_focus()
    time.sleep(0.5)


def _open_whatsapp():
    window = _whatsapp_window()
    if window is None:
        try:
            os.startfile("whatsapp://")
        except OSError:
            pass
        for _ in range(WHATSAPP_START_WAIT_SECONDS):
            time.sleep(1)
            window = _whatsapp_window()
            if window is not None:
                break
    if window is None:
        raise RuntimeError("WhatsApp Desktop window was not detected. Open WhatsApp and sign in.")
    return window


def _header_text(window):
    try:
        rect = window.rectangle()
        parts = []
        for control in window.descendants():
            try:
                c_rect = control.rectangle()
                if 0 <= c_rect.top - rect.top <= 180 and c_rect.left - rect.left >= (rect.right - rect.left) * 0.30:
                    value = control.window_text().strip()
                    if value:
                        parts.append(value)
            except Exception:
                continue
        return " ".join(parts).casefold()
    except Exception:
        return ""


def _search_and_open(window, target, expected_header):
    _focus_whatsapp(window)
    window.type_keys("^f", set_foreground=True)
    time.sleep(0.5)
    window.type_keys("^a", set_foreground=True)
    window.type_keys("{BACKSPACE}", set_foreground=True)
    window.type_keys(target, with_spaces=True, set_foreground=True)
    time.sleep(GROUP_SEARCH_WAIT_SECONDS)
    # Retain the previously tested six-Tab navigation used by this project.
    for _ in range(6):
        window.type_keys("{TAB}", set_foreground=True)
        time.sleep(0.15)
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(GROUP_OPEN_WAIT_SECONDS)
    if expected_header.casefold() not in _header_text(window):
        raise RuntimeError(
            f"Could not verify the intended WhatsApp conversation ({expected_header}). "
            "Nothing was sent."
        )


def _ensure_group(window):
    if GROUP_NAME.casefold() not in _header_text(window):
        _search_and_open(window, GROUP_NAME, GROUP_NAME)


def _caption_occurrences(window, caption):
    matches = 0
    try:
        for control in window.descendants():
            try:
                if control.window_text().strip() == caption:
                    matches += 1
            except Exception:
                continue
    except Exception:
        pass
    return matches


def _wait_for_new_caption(window, caption, previous_count, label):
    deadline = time.monotonic() + MESSAGE_VERIFY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _caption_occurrences(window, caption) > previous_count:
            print(f"{label}: WhatsApp UI shows the newly submitted caption.")
            return
        time.sleep(MESSAGE_VERIFY_POLL_SECONDS)
    raise RuntimeError(
        f"{label}: WhatsApp did not expose the new caption within "
        f"{MESSAGE_VERIFY_TIMEOUT_SECONDS} seconds. The message may or may not have sent."
    )


def _send_image(window, label, path):
    role_caption = "Fo" if label == "FO" else "IFo"
    caption = f"{LOCATION_SHORT} {role_caption} update"
    if not path.is_file():
        raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
    previous_count = _caption_occurrences(window, caption)
    _focus_whatsapp(window)
    _copy_file_to_clipboard(path)
    window.type_keys("^v", set_foreground=True)
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)
    window.type_keys(caption, with_spaces=True, set_foreground=True)
    time.sleep(0.5)
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)
    _wait_for_new_caption(window, caption, previous_count, label)


def send_images(results: dict) -> None:
    paths = {}
    for label in ("FO", "IFO"):
        if label not in results:
            raise ValueError(f"Missing {label} screenshot result.")
        path = Path(results[label]["path"])
        if not path.is_file():
            raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
        paths[label] = path

    window = _open_whatsapp()
    _ensure_group(window)
    _send_image(window, "FO", paths["FO"])
    print("FO is visible in the WhatsApp chat. Proceeding to IFO.")
    _send_image(window, "IFO", paths["IFO"])
    print(f"FO and IFO captions are visible in '{GROUP_NAME}'.")


def _read_personal_recipient():
    path = BASE_DIR / "whatsapp_recipient.txt"
    if not path.is_file():
        raise FileNotFoundError(
            "Create whatsapp_recipient.txt containing your personal WhatsApp number "
            "in international format, for example +91XXXXXXXXXX."
        )
    number = path.read_text(encoding="utf-8").strip()
    digits = re.sub(r"\D", "", number)
    if len(digits) < 10 or len(digits) > 15:
        raise ValueError("whatsapp_recipient.txt must contain a valid international phone number.")
    return number, digits


def send_failure_alert(message: str, log_path: Path) -> None:
    """Send a text failure alert and attach the current reporter log to the personal chat."""
    number, digits = _read_personal_recipient()
    window = _open_whatsapp()
    header = _header_text(window)
    # Search by international number unless that exact number is already the active header.
    if digits not in re.sub(r"\D", "", header):
        _search_and_open(window, number, digits)

    _focus_whatsapp(window)
    window.type_keys(message[:5000], with_spaces=True, set_foreground=True)
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)

    log_path = Path(log_path)
    if log_path.is_file():
        _focus_whatsapp(window)
        _copy_file_to_clipboard(log_path)
        window.type_keys("^v", set_foreground=True)
        time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)
        window.type_keys("Auto Report failure log", with_spaces=True, set_foreground=True)
        window.type_keys("{ENTER}", set_foreground=True)
        time.sleep(AFTER_SEND_WAIT_SECONDS)
    print("Personal WhatsApp failure alert submitted.")
