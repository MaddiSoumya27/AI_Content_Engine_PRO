"""
config.py — API keys + model settings
"""
import os
from dotenv import load_dotenv

load_dotenv()

# --- API Keys ---
OPENROUTER_API_KEY       = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_API_KEY_MEDIA = os.getenv("OPENROUTER_API_KEY_MEDIA")

# --- Model Settings ---
TEXT_MODEL  = "openai"   # free via Pollinations.ai (no key needed)
IMAGE_MODEL = "flux"     # free via Pollinations.ai (no key needed)
VIDEO_MODEL = "google/veo-3"  # no free alternative available

# --- Endpoints ---
POLLINATIONS_TEXT_URL = "https://text.pollinations.ai/openai"   # free, no key
POLLINATIONS_IMAGE_URL = "https://image.pollinations.ai/prompt" # free, no key
OPENROUTER_MEDIA_URL  = "https://openrouter.ai/api/v1/chat/completions"

# --- Defaults ---
DEFAULT_TONE_OPTIONS = ["playful", "premium", "eco", "bold", "minimal"]
VIDEO_DURATION_SEC   = 8
MAX_RETRIES          = 3
RETRY_DELAY_BASE     = 2  # seconds — exponential backoff base
