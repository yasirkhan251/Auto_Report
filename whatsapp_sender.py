import ctypes
import os
import struct
import time
from datetime import datetime
from pathlib import Path

from pywinauto import Desktop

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
    """Return an existing WhatsApp window without launching another instance."""
    for window in Desktop(backend="uia").windows():
        try:
            if "whatsapp" in window.window_text().lower():
                return window
        except Exception:
            continue
    return None


def _active_group_header_matches(window) -> bool:
    """
    Look for the exact group title in the conversation header area (right pane).
    A matching item in the left chat/search list must not count as verification.
    """
    try:
        win_rect = window.rectangle()
        win_width = win_rect.right - win_rect.left
        for control in window.descendants():
            try:
                name = control.window_text().strip()
                if name.casefold() != GROUP_NAME.casefold():
                    continue

                rect = control.rectangle()
                relative_x = rect.left - win_rect.left
                relative_y = rect.top - win_rect.top

                # Chat list/search results are in the left pane. The active
                # conversation title is in the upper part of the right pane.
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


def _click_first_exact_search_result(window) -> bool:
    """
    Click the topmost exact-name result in WhatsApp's left search pane.
    This is only navigation; the active conversation header is verified later.
    """
    try:
        win_rect = window.rectangle()
        win_width = win_rect.right - win_rect.left
        candidates = []

        for control in window.descendants():
            try:
                if control.window_text().strip().casefold() != GROUP_NAME.casefold():
                    continue

                rect = control.rectangle()
                relative_x = rect.left - win_rect.left
                relative_y = rect.top - win_rect.top

                # Search results belong to the left pane, below the app toolbar.
                if (
                    0 <= relative_x < win_width * 0.40
                    and relative_y >= 45
                    and rect.width() > 0
                    and rect.height() > 0
                ):
                    candidates.append((relative_y, control))
            except Exception:
                continue

        if not candidates:
            return False

        # The smallest vertical position is the first visible exact-name result.
        candidates.sort(key=lambda item: item[0])
        candidates[0][1].click_input()
        print(f"Clicked the first exact search result: {GROUP_NAME}")
        return True
    except Exception as exc:
        print(f"Could not click the exact search result through UI Automation: {exc}")
        return False


def _click_search_result_by_layout(window) -> bool:
    """
    Fallback for current WhatsApp Desktop when UI Automation exposes the
    search field but not the result row. The target is the first result row
    in the left Chats pane, not the search box or the messages list.
    """
    try:
        rect = window.rectangle()
        width = rect.right - rect.left
        height = rect.bottom - rect.top
        if width < 900 or height < 600:
            print(f"WhatsApp window is too small for safe layout fallback: {width}x{height}")
            return False

        # In the observed WhatsApp layout, the first exact search result is
        # below the filter chips in the left pane. Use proportional coordinates
        # so this works at different maximized resolutions.
        x = int(width * 0.22)
        y = int(height * 0.325)
        print(f"UIA did not expose the result row; clicking its observed left-pane position ({x}, {y}).")
        window.click_input(coords=(x, y))
        return True
    except Exception as exc:
        print(f"Layout-based search-result click failed: {exc}")
        return False


def _search_and_open_group(window) -> None:
    """Search for the group, open the first exact result, then verify the header."""
    print(f"Current chat is not '{GROUP_NAME}'. Searching for the group...")
    _focus_whatsapp(window)
    window.type_keys("^f", set_foreground=True)
    time.sleep(0.5)

    # Clear old search text so repeated runs never append to the previous query.
    window.type_keys("^a", set_foreground=True)
    window.type_keys("{BACKSPACE}", set_foreground=True)
    _copy_text_to_clipboard(GROUP_NAME)
    window.type_keys("^v", set_foreground=True)
    time.sleep(GROUP_SEARCH_WAIT_SECONDS)

    # When the target group is not already open, use the user's confirmed
    # WhatsApp navigation sequence: six Tab presses from the search field,
    # then Enter to open the group result. This path is intentionally only
    # reached from _ensure_correct_group after the active-chat check fails.
    for tab_number in range(6):
        window.type_keys("{TAB}", set_foreground=True)
        time.sleep(0.15)

    window.type_keys("{ENTER}", set_foreground=True)
    print("Used the six-Tab + Enter sequence to open the group search result.")
    time.sleep(GROUP_OPEN_WAIT_SECONDS)
    if not _active_group_header_matches(window):
        raise RuntimeError(
            f"Clicked the search result, but could not verify '{GROUP_NAME}' "
            "in the active conversation header. No images were sent."
        )


def _ensure_correct_group(window) -> None:
    """Reuse the current chat when correct; otherwise search and verify it."""
    _focus_whatsapp(window)

    if _active_group_header_matches(window):
        print(f"WhatsApp is already open in '{GROUP_NAME}'. Skipping search.")
        return

    _search_and_open_group(window)

    if not _active_group_header_matches(window):
        raise RuntimeError(
            f"Could not verify that the active conversation is '{GROUP_NAME}'. "
            "No images were sent. The group name must be visible in the active "
            "conversation header; a result in the chat list is not sufficient."
        )

    print(f"Verified active WhatsApp chat: {GROUP_NAME}")


def _send_one_image(window, label: str, path: Path, captured_at: datetime) -> None:
    """Send one image to the group already verified by send_images()."""
    caption_label = "KOL Fo update" if label == "FO" else "KOL IFo update"
    caption = f"{caption_label} {captured_at.strftime('%I:%M %p')}"

    print(f"{label}: preparing attachment {path.name}")
    _copy_file_to_clipboard(path)
    _focus_whatsapp(window)
    window.type_keys("^v", set_foreground=True)
    print(f"{label}: attachment pasted; waiting for preview")
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)

    _copy_text_to_clipboard(caption)
    window.type_keys("^v", set_foreground=True)
    time.sleep(1)

    print(f"{label}: submitting image with caption: {caption}")
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)
    print(f"{label}: send keystroke completed (delivery not independently confirmed)")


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

    # First inspect for an existing window. Only launch WhatsApp if none exists.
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
        raise RuntimeError(
            "WhatsApp Desktop window was not detected. Open WhatsApp and sign in."
        )

    # Verify the exact destination once before either image is sent. Keep the
    # same WhatsApp conversation active for both sends; repeated UIA tree scans
    # between FO and IFO were intermittently causing the second image to abort.
    _ensure_correct_group(window)

    captured_at = datetime.now().astimezone()
    _send_one_image(window, "FO", paths["FO"], captured_at)
    _send_one_image(window, "IFO", paths["IFO"], captured_at)

    print(f"FO and IFO send keystrokes completed for '{GROUP_NAME}'. "
          "Check WhatsApp for delivery confirmation.")
