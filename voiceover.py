"""
voiceover.py — Addition 2: Voiceover Generation
A script adapter prompt rewrites the blog intro as a voiceover script,
then TTS generates audio using gTTS (free, no API key needed).
"""
import tempfile
from api_utils import pollinations_chat

# ─────────────────────────────────────────────────────────────────────────────
# Script adapter prompt (as specified in homework brief)
# ─────────────────────────────────────────────────────────────────────────────
SCRIPT_ADAPTER = """
Rewrite this blog intro as a voiceover script.
- Add commas for breath pauses, ellipses for dramatic pauses.
- Short sentences (max 15 words each).
- Remove visual references (e.g. "see", "look", "image").
- Output text only — no labels, no markdown, no commentary.
"""


def adapt_blog_to_voiceover_script(blog_intro: str) -> str:
    """
    Converts a blog intro into a voiceover-ready script.
    Returns the adapted script text.
    """
    return pollinations_chat(
        system_prompt=SCRIPT_ADAPTER,
        user_prompt=blog_intro,
        temperature=0.5,
        error_prefix="Script adapter error",
    )


def generate_voiceover_audio(script: str) -> str | None:
    """
    Converts text to speech using gTTS (free, no key needed).
    Returns the path to a temporary .mp3 file, or None on failure.
    """
    try:
        from gtts import gTTS
        tts = gTTS(text=script, lang="en", slow=False)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tmp.close()
        tts.save(tmp.name)
        return tmp.name
    except ImportError:
        # gTTS not installed — try pyttsx3 as fallback (offline TTS)
        return _pyttsx3_fallback(script)
    except Exception:
        return None


def _pyttsx3_fallback(script: str) -> str | None:
    """
    Offline TTS fallback using pyttsx3.
    Saves audio to a temp .wav file and returns its path.
    """
    try:
        import pyttsx3
        import os
        engine = pyttsx3.init()
        engine.setProperty("rate", 165)   # slightly slower for clarity
        engine.setProperty("volume", 1.0)
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        engine.save_to_file(script, tmp.name)
        engine.runAndWait()
        return tmp.name
    except Exception:
        return None
