import shutil
import subprocess
import sys

from config import AUTOMATION_USER_DATA, SOURCE_PROFILE_NAME, SOURCE_USER_DATA


def chrome_is_running() -> bool:
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq chrome.exe"],
            capture_output=True, text=True, check=False
        )
        return "chrome.exe" in result.stdout.lower()
    except OSError:
        return False


def main() -> None:
    if chrome_is_running():
        print("Close ALL Chrome windows and background Chrome processes first.")
        sys.exit(1)

    source_profile = SOURCE_USER_DATA / SOURCE_PROFILE_NAME
    local_state = SOURCE_USER_DATA / "Local State"
    if not source_profile.is_dir() or not local_state.is_file():
        raise FileNotFoundError(
            "Profile 1 or Local State not found. Check config.py against chrome://version."
        )

    if AUTOMATION_USER_DATA.exists() and any(AUTOMATION_USER_DATA.iterdir()):
        print(f"Automation profile already exists: {AUTOMATION_USER_DATA}")
        print("It will not be overwritten.")
        return

    AUTOMATION_USER_DATA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(local_state, AUTOMATION_USER_DATA / "Local State")
    target_profile = AUTOMATION_USER_DATA / SOURCE_PROFILE_NAME
    ignored = {
        "Cache", "Code Cache", "GPUCache", "ShaderCache",
        "GrShaderCache", "DawnCache", "Service Worker",
    }

    def ignore(_directory: str, names: list[str]) -> list[str]:
        return [n for n in names if n in ignored or n.startswith("Singleton")]

    print("Copying Chrome profile to the automation-only directory...")
    shutil.copytree(source_profile, target_profile, dirs_exist_ok=True, ignore=ignore)
    print(f"Profile copy completed: {target_profile}")
    print("Next run: python main.py --once")


if __name__ == "__main__":
    main()
