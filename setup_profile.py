import subprocess
import sys

from config import AUTOMATION_USER_DATA, CHROME_EXE, URLS


def main() -> None:
    if not CHROME_EXE.exists():
        raise FileNotFoundError(f"Chrome was not found: {CHROME_EXE}")

    AUTOMATION_USER_DATA.mkdir(parents=True, exist_ok=True)

    # Launch Chrome with its own new user-data directory. Chrome creates
    # the Default profile inside it. The user's everyday Chrome profile
    # is neither copied nor modified.
    command = [
        str(CHROME_EXE),
        f"--user-data-dir={AUTOMATION_USER_DATA}",
        "--no-first-run",
        "--new-window",
        URLS["FO"],
    ]

    print("Launching the dedicated Auto Reporter Chrome profile...")
    print(f"Profile data directory: {AUTOMATION_USER_DATA}")
    print("Complete the normal company-approved Okta sign-in in this window.")
    print("Confirm that the FO dashboard loads, then close this Chrome window.")
    print("Your sign-in will be saved in the dedicated automation profile.")
    subprocess.Popen(command)


if __name__ == "__main__":
    main()
