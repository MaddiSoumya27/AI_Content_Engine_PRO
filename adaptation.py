"""
adaptation.py — Addition 3: Multi-Channel Adaptation
Rewrites all three text assets for a target channel.
Image and video stay unchanged (per spec).
Channels: B2B LinkedIn, Gen-Z TikTok, Parents Facebook
"""
import json
from api_utils import pollinations_chat

# ─────────────────────────────────────────────────────────────────────────────
# Channel adaptation system prompt (as specified in homework brief)
# ─────────────────────────────────────────────────────────────────────────────
ADAPT_SYSTEM_TEMPLATE = """
Rewrite these three marketing assets for {channel}.
Adapt tone, vocabulary, and emoji for the target channel audience.
Return ONLY valid JSON — no markdown fences, no commentary.
Use exactly these keys:
{{
  "tagline":     "...",
  "blog":        "...",
  "social":      {{ "twitter": "...", "instagram": "...", "linkedin": "..." }}
}}

Channel guidelines:
- B2B LinkedIn:    Professional, insight-driven, no emoji, formal vocabulary, focus on ROI/value
- Gen-Z TikTok:    Casual, energetic, heavy emoji use, slang, short punchy sentences, trending vocabulary
- Parents Facebook: Warm, reassuring, family-focused, moderate emoji, clear benefits, trustworthy tone
"""

CHANNELS = ["B2B LinkedIn", "Gen-Z TikTok", "Parents Facebook"]


def adapt_for_channel(
    channel: str,
    tagline: str,
    blog: str,
    social: dict
) -> dict:
    """
    Rewrites tagline, blog, and social posts for the given channel.
    Image and video are NOT touched (returned unchanged by the caller).

    Returns a dict:
    {
      "tagline": str,
      "blog":    str,
      "social":  {"twitter": str, "instagram": str, "linkedin": str}
    }
    """
    system_prompt = ADAPT_SYSTEM_TEMPLATE.format(channel=channel)
    social_str = json.dumps(social, indent=2)

    user_prompt = (
        f"Channel: {channel}\n\n"
        f"Original tagline:\n{tagline}\n\n"
        f"Original blog intro:\n{blog}\n\n"
        f"Original social posts:\n{social_str}\n\n"
        f"Rewrite all three assets for {channel}. Return JSON only."
    )

    raw = pollinations_chat(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.7,
        error_prefix="Adaptation error",
    )

    # Strip markdown fences if the model adds them
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    try:
        result = json.loads(cleaned)
        # Ensure social is a dict (not a string)
        if isinstance(result.get("social"), str):
            result["social"] = {
                "twitter":   result["social"],
                "instagram": result["social"],
                "linkedin":  result["social"],
            }
        return result
    except json.JSONDecodeError:
        return {
            "tagline": tagline,
            "blog":    blog,
            "social":  social,
            "_parse_error": raw,
        }
