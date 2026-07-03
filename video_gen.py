"""
video_gen.py — local cinematic zoom-in video from hero image (no API needed)
Uses Pillow + imageio-ffmpeg to produce a real MP4, free with no credits.
"""
import io
import time
import tempfile
import requests
import numpy as np
import imageio.v3 as iio
from PIL import Image
from config import VIDEO_DURATION_SEC, MAX_RETRIES, RETRY_DELAY_BASE

FPS = 24

# Fallback: solid dark-grey placeholder frame when image cannot be fetched
_PLACEHOLDER_COLOR = (30, 30, 30)


def _fetch_image(image_url: str) -> Image.Image:
    """
    Fetches the hero image from the given URL with retries.
    Validates that the response is actually image bytes before passing
    to PIL so we never get 'cannot identify image file' from HTML/JSON.
    Raises RuntimeError if all attempts fail.
    """
    last_error = "unknown error"
    for attempt in range(MAX_RETRIES):
        try:
            r = requests.get(image_url, timeout=30)
            r.raise_for_status()

            content_type = r.headers.get("Content-Type", "")
            if "image/" not in content_type:
                last_error = (
                    f"non-image response (Content-Type: {content_type!r}); "
                    f"body preview: {r.text[:120].strip()!r}"
                )
                # Retry — Pollinations sometimes returns an error page transiently
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY_BASE ** (attempt + 1))
                continue

            img = Image.open(io.BytesIO(r.content))
            img.verify()                       # raises if file is corrupt/truncated
            # Re-open after verify (verify() closes the internal stream)
            img = Image.open(io.BytesIO(r.content)).convert("RGB")
            return img

        except requests.exceptions.Timeout:
            last_error = "request timed out"
        except requests.exceptions.RequestException as e:
            last_error = str(e)
        except Exception as e:
            last_error = f"PIL error: {e}"

        if attempt < MAX_RETRIES - 1:
            time.sleep(RETRY_DELAY_BASE ** (attempt + 1))

    raise RuntimeError(f"Could not fetch hero image after {MAX_RETRIES} attempts: {last_error}")


def _placeholder_image(width: int = 1024, height: int = 576) -> Image.Image:
    """Returns a solid-colour placeholder image when the real image is unavailable."""
    img = Image.new("RGB", (width, height), color=_PLACEHOLDER_COLOR)
    return img


def generate_video(image_url: str, progress_callback=None) -> str:
    """
    Creates a slow cinematic zoom-in MP4 from the hero image URL.
    Returns the path to the temporary .mp4 file, or an error string.

    If the image cannot be fetched after retries, falls back to a
    solid-colour placeholder so the pipeline always produces a video file.
    """
    if not image_url or image_url.startswith("["):
        return "[Video skipped — no hero image available]"

    if progress_callback:
        progress_callback("Generating cinematic video from hero image...")

    try:
        # ── Fetch and validate the hero image ────────────────────────────
        try:
            img = _fetch_image(image_url)
            if progress_callback:
                progress_callback("Hero image fetched successfully.")
        except RuntimeError as fetch_err:
            if progress_callback:
                progress_callback(f"⚠️ Image fetch failed ({fetch_err}). Using placeholder.")
            img = _placeholder_image()

        # ── Resize to target resolution ───────────────────────────────────
        img = img.resize((1024, 576), Image.LANCZOS)
        W, H = img.size   # 1024, 576

        total_frames = FPS * VIDEO_DURATION_SEC
        # Zoom from 100% → 115% (slow cinematic push-in)
        zoom_start, zoom_end = 1.0, 1.15

        # ── Build frames ─────────────────────────────────────────────────
        frames = []
        for i in range(total_frames):
            t = i / (total_frames - 1)
            scale = zoom_start + (zoom_end - zoom_start) * t

            crop_w = int(W / scale)
            crop_h = int(H / scale)
            x0 = (W - crop_w) // 2
            y0 = (H - crop_h) // 2

            cropped = img.crop((x0, y0, x0 + crop_w, y0 + crop_h))
            frame = cropped.resize((W, H), Image.LANCZOS)
            frames.append(np.array(frame))

        # ── Write MP4 ────────────────────────────────────────────────────
        tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        tmp.close()
        iio.imwrite(
            tmp.name,
            frames,
            fps=FPS,
            codec="libx264",
            output_params=["-pix_fmt", "yuv420p"],
        )

        if progress_callback:
            progress_callback("Video ready.")
        return tmp.name

    except Exception as e:
        return f"[Video generation failed: {e}]"
