"""
image_gen.py — image prompt + Pollinations.ai (free, no API key required)
"""
import time
import urllib.parse
import requests
from config import POLLINATIONS_IMAGE_URL, MAX_RETRIES, RETRY_DELAY_BASE

STYLE_MAP = {
    "playful": "bright flat illustration, vibrant colors, whimsical",
    "premium": "photorealistic, studio lighting, luxury aesthetic",
    "eco":     "watercolour, natural earth tones, organic textures",
    "bold":    "high-contrast graphic design, bold typography feel",
    "minimal": "clean modern, lots of white space, subtle shadows",
}


def build_image_prompt(product: str, tagline: str, tone: str) -> str:
    style = STYLE_MAP.get(tone, "clean modern, professional")
    return (
        f"A {style} hero image of {product}. "
        f"Evokes the feeling of: \"{tagline}\". "
        f"Centred composition, shallow depth of field, 16:9 aspect ratio. "
        f"No text, no logos, no watermarks."
    )


def generate_hero_image(image_prompt: str) -> str:
    """
    Returns an image URL from Pollinations.ai (free, no key needed).

    Verifies the response is actually image bytes (Content-Type image/*)
    before returning the URL. Retries up to MAX_RETRIES times with
    exponential backoff so transient Pollinations errors don't propagate
    to video generation as a bad URL.
    """
    encoded = urllib.parse.quote(image_prompt)
    url = f"{POLLINATIONS_IMAGE_URL}/{encoded}?width=1024&height=576&nologo=true"

    last_error = "unknown error"
    for attempt in range(MAX_RETRIES):
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()

            content_type = r.headers.get("Content-Type", "")
            if "image/" in content_type:
                # Valid image response — URL is confirmed good
                return url

            # Pollinations returned non-image (HTML error page, JSON, etc.)
            last_error = (
                f"unexpected content type '{content_type}' "
                f"(response preview: {r.text[:120].strip()!r})"
            )

        except requests.exceptions.Timeout:
            last_error = "request timed out"
        except requests.exceptions.RequestException as e:
            last_error = str(e)

        # Exponential backoff before retry
        if attempt < MAX_RETRIES - 1:
            time.sleep(RETRY_DELAY_BASE ** (attempt + 1))

    return f"[Image generation failed after {MAX_RETRIES} attempts: {last_error}]"
