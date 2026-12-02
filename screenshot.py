from datetime import datetime
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from browser import open_browser
from config import URLS, SCREENSHOT_DIRS, PAGE_LOAD_TIMEOUT_MS, POST_LOAD_WAIT_MS


def capture_all():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    playwright, context = open_browser()
    results = {}
    try:
        page = context.new_page()
        for label, url in URLS.items():
            print(f"Opening {label} dashboard...")
            page.goto(url, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT_MS)
            try:
                page.wait_for_load_state("networkidle", timeout=15_000)
            except PlaywrightTimeoutError:
                pass
            page.wait_for_timeout(POST_LOAD_WAIT_MS)

            output_dir = SCREENSHOT_DIRS[label]
            output_dir.mkdir(parents=True, exist_ok=True)
            output = output_dir / f"{label}_Kolhapur_{timestamp}.png"
            page.screenshot(path=str(output), full_page=True, animations="disabled")
            results[label] = {"path": output, "final_url": page.url}
            print(f"Saved {label}: {output}")
    finally:
        context.close()
        playwright.stop()
    return results
