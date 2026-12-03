from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import os
import re
import time

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from browser import open_browser
from config import URLS, SCREENSHOT_DIRS, PAGE_LOAD_TIMEOUT_MS, POST_LOAD_WAIT_MS

MAX_NAVIGATION_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 5
EXPECTED_HOST = "irl-inventory-instawork.replit.app"
EXPECTED_PATH = "/attention"

# Only strong authentication indicators belong here. A generic word such as
# "login" can appear in normal dashboard text and must not reject a valid page.
AUTH_MARKERS = (
    "sign in to continue",
    "log in to continue",
    "continue with google",
    "choose an account",
    "accounts.google.com",
    "verify it's you",
    "session expired",
    "unauthorized",
    "access denied",
)
DASHBOARD_MARKERS = (
    "attention", "inventory", "kolhapur", "device", "employee",
    "status", "assigned", "serial number", "asset",
)


def add_timestamp_watermark(image_path, label, captured_at):
    """Add a readable local date/time watermark to the bottom-right corner."""
    with Image.open(image_path).convert("RGBA") as image:
        draw = ImageDraw.Draw(image)
        date_text = captured_at.strftime("%d-%m-%Y")
        time_text = captured_at.strftime("%I:%M:%S %p")
        label_text = f"{label} | Kolhapur"
        try:
            font = ImageFont.truetype("arial.ttf", max(18, image.width // 90))
            small_font = ImageFont.truetype("arial.ttf", max(14, image.width // 115))
        except OSError:
            font = ImageFont.load_default()
            small_font = font
        padding = max(12, image.width // 120)
        gap = max(5, image.width // 300)
        lines = [(label_text, small_font), (date_text, font), (time_text, font)]
        boxes = [draw.textbbox((0, 0), text, font=font_obj) for text, font_obj in lines]
        text_width = max(box[2] - box[0] for box in boxes)
        text_height = sum(box[3] - box[1] for box in boxes) + gap * (len(lines) - 1)
        box_width = text_width + padding * 2
        box_height = text_height + padding * 2
        margin = max(16, image.width // 100)
        left = image.width - box_width - margin
        top = image.height - box_height - margin
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.rounded_rectangle(
            (left, top, left + box_width, top + box_height),
            radius=max(8, padding // 2), fill=(0, 0, 0, 175),
        )
        y = top + padding
        for (text, font_obj), box in zip(lines, boxes):
            overlay_draw.text((left + padding, y - box[1]), text,
                              font=font_obj, fill=(255, 255, 255, 255))
            y += (box[3] - box[1]) + gap
        Image.alpha_composite(image, overlay).convert("RGB").save(image_path, quality=95)


def validate_dashboard(page, label):
    """Fail closed unless the requested role dashboard, not an auth page, is visible."""
    parsed = urlparse(page.url)
    query = parse_qs(parsed.query)
    if parsed.scheme != "https" or parsed.hostname != EXPECTED_HOST:
        raise RuntimeError(f"{label}: unexpected website after navigation: {page.url}")
    if parsed.path.rstrip("/") != EXPECTED_PATH:
        raise RuntimeError(f"{label}: redirected away from dashboard route: {page.url}")
    if query.get("role", [""])[0].upper() != label.upper():
        raise RuntimeError(f"{label}: final URL role does not match: {page.url}")
    if query.get("city", [""])[0].casefold() != "kolhapur":
        raise RuntimeError(f"{label}: final URL city is not Kolhapur: {page.url}")

    body_text = page.locator("body").inner_text(timeout=10_000)
    normalized = re.sub(r"\s+", " ", body_text).strip().casefold()
    if len(normalized) < 40:
        raise RuntimeError(f"{label}: page content is too short; dashboard may be blank")

    auth_hits = [marker for marker in AUTH_MARKERS if marker in normalized]
    if auth_hits:
        raise RuntimeError(f"{label}: authentication content detected: {', '.join(auth_hits[:3])}")

    table_count = page.locator("table").count()
    grid_count = page.locator('[role="grid"], [role="table"]').count()
    marker_count = sum(marker in normalized for marker in DASHBOARD_MARKERS)
    if table_count == 0 and grid_count == 0 and marker_count < 2:
        raise RuntimeError(
            f"{label}: dashboard content not confirmed "
            f"(tables={table_count}, markers={marker_count})"
        )
    return page.url


def capture_dashboard(context, label, url, captured_at, timestamp):
    last_error = None
    for attempt in range(1, MAX_NAVIGATION_ATTEMPTS + 1):
        page = context.new_page()
        pending_path = None
        try:
            print(f"Opening {label} dashboard (attempt {attempt}/{MAX_NAVIGATION_ATTEMPTS})...")
            page.goto(url, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT_MS)
            try:
                page.wait_for_load_state("networkidle", timeout=15_000)
            except PlaywrightTimeoutError:
                pass
            page.wait_for_timeout(POST_LOAD_WAIT_MS)
            final_url = validate_dashboard(page, label)

            output_dir = SCREENSHOT_DIRS[label]
            output_dir.mkdir(parents=True, exist_ok=True)
            final_path = output_dir / f"{label}_Kolhapur_{timestamp}.png"
            pending_path = output_dir / f".{label}_Kolhapur_{timestamp}.pending.png"
            page.screenshot(path=str(pending_path), full_page=True, animations="disabled")
            add_timestamp_watermark(pending_path, label, captured_at)
            validate_dashboard(page, label)

            return {"path": final_path, "pending_path": pending_path, "final_url": final_url}
        except Exception as exc:
            last_error = exc
            if pending_path:
                Path(pending_path).unlink(missing_ok=True)
            print(f"{label} attempt {attempt} failed: {exc}")
        finally:
            # A browser/page can disappear during a network interruption.
            # Cleanup must not hide the original navigation/capture error.
            try:
                if not page.is_closed():
                    page.close()
            except Exception:
                pass
        if attempt < MAX_NAVIGATION_ATTEMPTS:
            wait_seconds = RETRY_WAIT_SECONDS * attempt
            print(f"Retrying {label} in {wait_seconds} seconds...")
            time.sleep(wait_seconds)

    raise RuntimeError(
        f"{label} dashboard failed after {MAX_NAVIGATION_ATTEMPTS} attempts: {last_error}"
    ) from last_error


def capture_all():
    """Capture both dashboards atomically; never return partial results."""
    captured_at = datetime.now()
    timestamp = captured_at.strftime("%Y%m%d_%H%M%S")
    playwright, context = open_browser()
    pending = {}
    try:
        for label, url in URLS.items():
            pending[label] = capture_dashboard(context, label, url, captured_at, timestamp)

        # Publish final screenshot files only after both roles have passed validation.
        results = {}
        for label, item in pending.items():
            os.replace(item["pending_path"], item["path"])
            results[label] = {"path": item["path"], "final_url": item["final_url"]}
        print("Both FO and IFO dashboards passed validation.")
        return results
    except Exception:
        for item in pending.values():
            Path(item["pending_path"]).unlink(missing_ok=True)
        raise
    finally:
        try:
            context.close()
        except Exception:
            pass
        try:
            playwright.stop()
        except Exception:
            pass
