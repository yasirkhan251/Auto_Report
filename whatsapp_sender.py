import ctypes
import os
import struct
import time
from datetime import datetime
from pathlib import Path

from pywinauto import Desktop
from config import LOCATION_SHORT

GROUP_NAME = "IM Team - Core"
# GROUP_NAME = "yasir"
WHATSAPP_START_WAIT_SECONDS = 8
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


def _whatsapp_window():
    """Return an existing WhatsApp window without launching another instance."""
    for window in Desktop(backend="uia").windows():
        try:
            if "whatsapp" in window.window_text().lower():
                return window
        except Exception:
            continue
    return None


def _active_group_header_matches(window) -> bool:
    """Confirm the exact group title in the active conversation header."""
    try:
        win_rect = window.rectangle()
        win_width = win_rect.right - win_rect.left
        for control in window.descendants():
            try:
                if control.window_text().strip().casefold() != GROUP_NAME.casefold():
                    continue
                rect = control.rectangle()
                relative_x = rect.left - win_rect.left
                relative_y = rect.top - win_rect.top
                if (
                    relative_x >= win_width * 0.30
                    and 0 <= relative_y <= 180
                    and rect.width() > 0
                    and rect.height() > 0
                ):
                    return True
            except Exception:
                continue
    except Exception:
        return False
    return False


def _focus_whatsapp(window) -> None:
    try:
        if window.is_minimized():
            window.restore()
    except Exception:
        pass
    window.set_focus()
    time.sleep(0.5)


def _search_and_open_group(window) -> None:
    print(f"Current chat is not '{GROUP_NAME}'. Searching for the group...")
    _focus_whatsapp(window)
    window.type_keys("^f", set_foreground=True)
    time.sleep(0.5)
    window.type_keys("^a", set_foreground=True)
    window.type_keys("{BACKSPACE}", set_foreground=True)
    # Use keyboard typing here; keep the clipboard available for image attachments.
    window.type_keys(GROUP_NAME, with_spaces=True, set_foreground=True)
    time.sleep(GROUP_SEARCH_WAIT_SECONDS)
    for _ in range(6):
        window.type_keys("{TAB}", set_foreground=True)
        time.sleep(0.15)
    window.type_keys("{ENTER}", set_foreground=True)
    print("Used the six-Tab + Enter sequence to open the group search result.")
    time.sleep(GROUP_OPEN_WAIT_SECONDS)
    if not _active_group_header_matches(window):
        raise RuntimeError(
            f"Could not verify '{GROUP_NAME}' in the active conversation header. "
            "No images were sent."
        )


def _ensure_correct_group(window) -> None:
    _focus_whatsapp(window)
    if _active_group_header_matches(window):
        print(f"WhatsApp is already open in '{GROUP_NAME}'. Skipping search.")
        return
    _search_and_open_group(window)
    if not _active_group_header_matches(window):
        raise RuntimeError(
            f"Could not verify that the active conversation is '{GROUP_NAME}'. "
            "No images were sent."
        )
    print(f"Verified active WhatsApp chat: {GROUP_NAME}")


def _caption_occurrences(window, caption: str) -> int:
    """Count accessible instances of a caption in the currently rendered chat."""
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


def _wait_for_new_caption(window, caption: str, previous_count: int, label: str) -> None:
    """Wait until WhatsApp exposes an additional matching outgoing caption."""
    deadline = time.monotonic() + MESSAGE_VERIFY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        current_count = _caption_occurrences(window, caption)
        if current_count > previous_count:
            print(f"{label}: WhatsApp UI now shows the newly submitted caption.")
            return
        time.sleep(MESSAGE_VERIFY_POLL_SECONDS)

    raise RuntimeError(
        f"{label}: WhatsApp did not expose a new '{caption}' message within "
        f"{MESSAGE_VERIFY_TIMEOUT_SECONDS} seconds. Stopping before the next report. "
        "Check WhatsApp manually; the image may or may not have been sent."
    )


def _send_one_image(window, label: str, path: Path, captured_at: datetime) -> None:
    role_caption = "Fo" if label == "FO" else "IFo"
    caption = f"{LOCATION_SHORT} {role_caption} update"

    if not path.is_file():
        raise FileNotFoundError(f"{label} screenshot does not exist: {path}")

    previous_count = _caption_occurrences(window, caption)
    print(f"{label}: preparing attachment {path.name}")
    _focus_whatsapp(window)
    _copy_file_to_clipboard(path)
    window.type_keys("^v", set_foreground=True)
    print(f"{label}: attachment pasted; waiting for preview")
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)

    # Type the caption directly so the image-file clipboard payload is not
    # replaced while WhatsApp may still be processing the attachment.
    window.type_keys(caption, with_spaces=True, set_foreground=True)
    time.sleep(0.5)

    print(f"{label}: submitting image with caption: {caption}")
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)
    _wait_for_new_caption(window, caption, previous_count, label)


def send_images(results: dict) -> None:
    """Send FO and IFO separately, verifying each visible message before continuing."""
    paths = {}
    for label in ("FO", "IFO"):
        if label not in results:
            raise ValueError(f"Missing {label} screenshot result.")
        path = Path(results[label]["path"])
        if not path.is_file():
            raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
        paths[label] = path

    window = _whatsapp_window()
    if window is None:
        print("WhatsApp Desktop is not open. Launching it...")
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

    _ensure_correct_group(window)
    captured_at = datetime.now().astimezone()

    _send_one_image(window, "FO", paths["FO"], captured_at)
    print("FO is visible in the WhatsApp chat. Proceeding to IFO.")
    _send_one_image(window, "IFO", paths["IFO"], captured_at)

    print(
        f"FO and IFO captions are visible in '{GROUP_NAME}'. "
        "This confirms UI submission, not recipient delivery/read status."
    )
