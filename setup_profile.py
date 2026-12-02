import subprocess

from config import AUTOMATION_USER_DATA, CHROME_EXE, URLS


def main() -> None:
    if not CHROME_EXE.exists():
        raise FileNotFoundError(f"Chrome was not found: {CHROME_EXE}")

    AUTOMATION_USER_DATA.mkdir(parents=True, exist_ok=True)

    # Use a separate persistent Chrome profile. The everyday office profile
    # is not copied, opened, or modified.
    command = [
        str(CHROME_EXE),
        f"--user-data-dir={AUTOMATION_USER_DATA}",
        "--no-first-run",
        "--new-window",
        URLS["FO"],
    ]

    print("Opening the dedicated Auto Reporter Chrome profile...")
    subprocess.Popen(command)

    print("\n" + "=" * 58)
    print("  SIGN IN TO YOUR COMPANY DASHBOARD")
    print("=" * 58)
    print("1. Complete your company-approved Okta sign-in in Chrome.")
    print("2. Wait until the FO dashboard is fully visible.")
    print("3. Close the automation Chrome window.")
    print("4. Return here and press ENTER to finish setup.")
    print("\nThis setup script will wait here; it will not close Chrome.")
    print("=" * 58)

    input("\nPress ENTER only after you have finished signing in and closed Chrome: ")
    print("\nSetup finished. Your dedicated Chrome profile is ready.")


if __name__ == "__main__":
    main()
