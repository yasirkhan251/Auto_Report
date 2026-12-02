import os
import re
import struct
import time
from datetime import datetime
from pathlib import Path

import win32clipboard
import win32con
from pywinauto import Desktop

from config import BASE_DIR

RECIPIENT_FILE = BASE_DIR / "whatsapp_recipient.txt"
WHATSAPP_START_WAIT_SECONDS = 10
ATTACHMENT_PREVIEW_WAIT_SECONDS = 6


def load_recipient() -> str:
    if not RECIPIENT_FILE.exists():
        raise FileNotFoundError(
            "Create whatsapp_recipient.txt beside main.py and put the "
            "recipient number in international format, e.g. 919876543210."
        )
    digits = re.sub(r"\D", "", RECIPIENT_FILE.read_text(encoding="utf-8"))
    if len(digits) < 10:
        raise ValueError("The WhatsApp recipient number does not look valid.")
    return digits


def _copy_files_to_clipboard(paths: list[Path]) -> None:
    """Place a Windows CF_HDROP file list on the clipboard for WhatsApp paste."""
    normalized = [str(path.resolve()) for path in paths]
    # DROPFILES header (20 bytes) followed by a UTF-16LE double-null list.
    payload = struct.pack("<IiiII", 20, 0, 0, 0, 1)
    payload += ("\0".join(normalized) + "\0\0").encode("utf-16le")

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_HDROP, payload)
    finally:
        win32clipboard.CloseClipboard()


def _copy_text_to_clipboard(value: str) -> None:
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


def send_images(results: dict) -> None:
    """Send the latest FO and IFO screenshots to the configured WhatsApp chat.

    This uses the signed-in WhatsApp Desktop app and Windows clipboard file paste.
    WhatsApp does not expose a delivery receipt through this desktop automation,
    so success here means the send action was submitted, not delivery confirmed.
    """
    required = ("FO", "IFO")
    paths = []
    for label in required:
        if label not in results:
            raise ValueError(f"Missing {label} screenshot result.")
        path = Path(results[label]["path"])
        if not path.is_file():
            raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
        paths.append(path)

    recipient = load_recipient()
    deep_link = f"whatsapp://send?phone={recipient}"
    print("Opening the configured WhatsApp chat...")
    os.startfile(deep_link)
    time.sleep(WHATSAPP_START_WAIT_SECONDS)

    window = _whatsapp_window()
    if window is None:
        raise RuntimeError(
            "WhatsApp Desktop window was not detected. Open WhatsApp and sign in."
        )

    # The recipient is controlled by the local, git-ignored recipient file.
    # Keep the WhatsApp window foregrounded so Ctrl+V reaches the active chat.
    window.set_focus()
    time.sleep(1)

    _copy_files_to_clipboard(paths)
    window.type_keys("^v", set_foreground=True)
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)

    captured_at = datetime.now().astimezone()
    caption = (
        f"Kolhapur Inventory Update | "
        f"{captured_at.strftime('%d-%m-%Y %I:%M %p')}\n"
        "FO and IFO dashboard screenshots"
    )
    _copy_text_to_clipboard(caption)
    window.type_keys("^v", set_foreground=True)
    time.sleep(1)

    # Enter submits the prepared media message in WhatsApp.
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(2)
    print("WhatsApp send action submitted for FO and IFO screenshots.")
