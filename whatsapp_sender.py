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
AFTER_SEND_WAIT_SECONDS = 3


def load_recipient() -> str:
    if not RECIPIENT_FILE.exists():
        raise FileNotFoundError(
            "Create whatsapp_recipient.txt beside main.py and put the "
            "recipient number in international format, e.g. 919876543210."
        )
    digits = re.sub(r"\\D", "", RECIPIENT_FILE.read_text(encoding="utf-8"))
    if len(digits) < 10:
        raise ValueError("The WhatsApp recipient number does not look valid.")
    return digits


def _copy_file_to_clipboard(path: Path) -> None:
    """Place one file on the Windows clipboard as a CF_HDROP item."""
    normalized = str(path.resolve())
    payload = struct.pack("<IiiII", 20, 0, 0, 0, 1)
    payload += (normalized + "\\0\\0").encode("utf-16le")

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


def _send_one_image(window, label: str, path: Path, captured_at: datetime) -> None:
    """Attach one image, add its own caption, and submit it as one message."""
    caption_label = "KOL Fo update" if label == "FO" else "KOL IFo update"
    caption = f"{caption_label} {captured_at.strftime('%I:%M %p')}"

    print(f"Preparing {label} image for WhatsApp...")
    _copy_file_to_clipboard(path)
    window.set_focus()
    window.type_keys("^v", set_foreground=True)
    time.sleep(ATTACHMENT_PREVIEW_WAIT_SECONDS)

    _copy_text_to_clipboard(caption)
    window.type_keys("^v", set_foreground=True)
    time.sleep(1)

    # Submit this image and its caption as an individual WhatsApp message.
    window.type_keys("{ENTER}", set_foreground=True)
    time.sleep(AFTER_SEND_WAIT_SECONDS)
    print(f"{label} image send action submitted with caption: {caption}")


def send_images(results: dict) -> None:
    """Send FO and IFO screenshots as two separately captioned WhatsApp messages.

    WhatsApp Desktop does not expose a reliable delivery receipt to this script.
    A successful return means both send actions were submitted, not delivery confirmed.
    """
    paths = {}
    for label in ("FO", "IFO"):
        if label not in results:
            raise ValueError(f"Missing {label} screenshot result.")
        path = Path(results[label]["path"])
        if not path.is_file():
            raise FileNotFoundError(f"{label} screenshot does not exist: {path}")
        paths[label] = path

    recipient = load_recipient()
    print("Opening the configured WhatsApp chat...")
    os.startfile(f"whatsapp://send?phone={recipient}")
    time.sleep(WHATSAPP_START_WAIT_SECONDS)

    window = _whatsapp_window()
    if window is None:
        raise RuntimeError(
            "WhatsApp Desktop window was not detected. Open WhatsApp and sign in."
        )

    window.set_focus()
    time.sleep(1)

    captured_at = datetime.now().astimezone()
    _send_one_image(window, "FO", paths["FO"], captured_at)
    _send_one_image(window, "IFO", paths["IFO"], captured_at)

    print("Both individually captioned WhatsApp send actions were submitted.")
