from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from browser import open_browser
from config import URLS, SCREENSHOT_DIRS, PAGE_LOAD_TIMEOUT_MS, POST_LOAD_WAIT_MS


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
        lines = [
            (label_text, small_font),
            (date_text, font),
            (time_text, font),
        ]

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
            radius=max(8, padding // 2),
            fill=(0, 0, 0, 175),
        )

        y = top + padding
        for (text, font_obj), box in zip(lines, boxes):
            overlay_draw.text(
                (left + padding, y - box[1]),
                text,
                font=font_obj,
                fill=(255, 255, 255, 255),
            )
            y += (box[3] - box[1]) + gap

        Image.alpha_composite(image, overlay).convert("RGB").save(image_path, quality=95)


def capture_all():
    captured_at = datetime.now()
    timestamp = captured_at.strftime("%Y%m%d_%H%M%S")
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
            add_timestamp_watermark(output, label, captured_at)

            results[label] = {"path": output, "final_url": page.url}
            print(f"Saved {label} with date/time watermark: {output}")
    finally:
        context.close()
        playwright.stop()
    return results
