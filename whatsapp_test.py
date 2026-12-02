import re
import time
from pathlib import Path

from pywinauto import Desktop

BASE_DIR = Path(__file__).resolve().parent
RECIPIENT_FILE = BASE_DIR / "whatsapp_recipient.txt"


def load_recipient() -> str:
    if not RECIPIENT_FILE.exists():
        raise FileNotFoundError(
            "Create whatsapp_recipient.txt beside this script and put your "
            "number in international format, e.g. 919876543210."
        )

    raw = RECIPIENT_FILE.read_text(encoding="utf-8").strip()
    digits = re.sub(r"\D", "", raw)
    if not digits or len(digits) < 10:
        raise ValueError("The WhatsApp recipient number does not look valid.")
    return digits


def main() -> None:
    recipient = load_recipient()
    deep_link = f"whatsapp://send?phone={recipient}"

    print("Opening the recipient chat in WhatsApp Desktop...")
    try:
        import os
        os.startfile(deep_link)
    except OSError as exc:
        raise RuntimeError(
            "Windows could not open the WhatsApp link. Check that WhatsApp "
            "Desktop is installed and registered as the whatsapp:// handler."
        ) from exc

    print("Waiting for WhatsApp Desktop to open...")
    time.sleep(12)

    desktop = Desktop(backend="uia")
    windows = desktop.windows()
    matches = []
    for window in windows:
        try:
            title = window.window_text()
            if "whatsapp" in title.lower():
                matches.append(window)
        except Exception:
            continue

    if not matches:
        print("\nWhatsApp window was not detected through Windows UI Automation.")
        print("Confirm WhatsApp opened and is signed in, then share this output.")
        print("\nVisible top-level windows:")
        for window in windows:
            try:
                title = window.window_text()
                if title:
                    print(f" - {title}")
            except Exception:
                pass
        return

    window = matches[0]
    print(f"\nDetected WhatsApp window: {window.window_text()!r}")
    print("Visible UI controls (diagnostic only; nothing is sent):")
    try:
        for index, control in enumerate(window.descendants()):
            if index >= 180:
                print("... output limited to 180 controls")
                break
            try:
                name = control.window_text().replace("\n", " ").strip()
                control_type = control.element_info.control_type
                automation_id = control.element_info.automation_id
                if name or control_type or automation_id:
                    print(
                        f"{index:03d} | type={control_type!r} | "
                        f"name={name!r} | automation_id={automation_id!r}"
                    )
            except Exception:
                continue
    except Exception as exc:
        print(f"Could not inspect controls: {exc}")

    print("\nDiagnostic complete. No message or image was sent.")


if __name__ == "__main__":
    main()
