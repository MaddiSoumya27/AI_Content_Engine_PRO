"""
critique.py — Addition 1: AI Self-Critique Loop
A critic prompt grades tagline, blog, and social posts against the brief.
If any asset fails, it is auto-regenerated with feedback injected. Max 2 retries.
"""
import json
from api_utils import pollinations_chat

# ─────────────────────────────────────────────────────────────────────────────
# Critic system prompt — lenient by design to avoid false failures
# ─────────────────────────────────────────────────────────────────────────────
CRITIC_SYSTEM = """
You are a senior content strategist reviewing campaign copy.
Grade each asset and return ONLY valid JSON — no markdown, no commentary, no extra text.
Return EXACTLY this structure:
{
  "tagline": { "pass": true, "issue": null },
  "blog":    { "pass": true, "issue": null },
  "social":  { "pass": true, "issue": null }
}
Rules — set pass=false ONLY if:
- The product name is completely absent from the copy
- The blog intro is fewer than 30 words (clearly too short)
- Social posts are entirely missing or completely empty strings
Default to pass=true for tone and audience fit — minor imperfections are acceptable.
Be very lenient. Most well-formed assets should pass.
"""

# ─────────────────────────────────────────────────────────────────────────────
# Regeneration prompts per asset type
# ─────────────────────────────────────────────────────────────────────────────
REGEN_TAGLINE_SYSTEM = """
You are a senior copywriter improving a campaign tagline based on specific feedback.
Rewrite the tagline to fix the identified issue while keeping the brand brief in mind.
Return ONLY the improved tagline text — no labels, no quotes, no commentary.
"""

REGEN_BLOG_SYSTEM = """
You are a senior copywriter improving a blog introduction based on specific feedback.
Rewrite the blog intro to fix the identified issue while keeping the brand brief in mind.
Return ONLY the improved blog intro text — no labels, no commentary.
"""

REGEN_SOCIAL_SYSTEM = """
You are a senior copywriter improving social media posts based on specific feedback.
Rewrite the social posts to fix the identified issue while keeping the brand brief in mind.
Return ONLY valid JSON with exactly this structure — no markdown fences, no commentary:
{"twitter": "...", "instagram": "...", "linkedin": "..."}
"""


def _extract_json(raw: str) -> dict:
    """
    Robustly extracts a JSON object from a string that may contain
    markdown fences, leading/trailing text, or extra whitespace.
    """
    text = raw.strip()

    # Strip markdown code fences (```json ... ``` or ``` ... ```)
    if text.startswith("```"):
        lines = text.split("\n")
        # Drop first line (``` or ```json) and last ``` line
        inner_lines = []
        for line in lines[1:]:
            if line.strip() == "```":
                break
            inner_lines.append(line)
        text = "\n".join(inner_lines).strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find the first { ... } block and try parsing that
    start = text.find("{")
    end   = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass

    # Give up — return sentinel
    raise ValueError(f"Could not parse JSON from: {raw[:300]}")


def critique_assets(
    product: str,
    audience: str,
    tone: str,
    tagline: str,
    blog: str,
    social: dict,
) -> dict:
    """
    Sends all three text assets to the critic model.
    Returns a verdict dict:
    {
      "tagline": {"pass": bool, "issue": str|None},
      "blog":    {"pass": bool, "issue": str|None},
      "social":  {"pass": bool, "issue": str|None}
    }
    On any parse failure, defaults all assets to pass=True so the
    pipeline is never blocked by a malformed critic response.
    """
    social_str = json.dumps(social, indent=2) if isinstance(social, dict) else str(social)

    user_prompt = (
        f"Product: {product}\n"
        f"Target audience: {audience}\n"
        f"Brand tone: {tone}\n\n"
        f"Tagline:\n{tagline}\n\n"
        f"Blog intro:\n{blog}\n\n"
        f"Social posts:\n{social_str}\n\n"
        "Grade each asset and return JSON only."
    )

    raw = pollinations_chat(
        system_prompt=CRITIC_SYSTEM,
        user_prompt=user_prompt,
        temperature=0.1,          # very low temp → deterministic, structured output
        error_prefix="Critic error",
    )

    # If the API itself returned an error string, default to all-pass
    if raw.startswith("[") and "error" in raw.lower():
        return {
            "tagline": {"pass": True, "issue": None},
            "blog":    {"pass": True, "issue": None},
            "social":  {"pass": True, "issue": None},
            "_parse_error": raw,
        }

    try:
        verdict = _extract_json(raw)

        # Normalise each field — ensure "pass" is a bool and "issue" exists
        default_field = {"pass": True, "issue": None}
        for key in ("tagline", "blog", "social"):
            if key not in verdict or not isinstance(verdict[key], dict):
                verdict[key] = default_field.copy()
            else:
                # Coerce "pass" to bool (model sometimes returns strings)
                raw_pass = verdict[key].get("pass", True)
                if isinstance(raw_pass, str):
                    raw_pass = raw_pass.strip().lower() != "false"
                verdict[key]["pass"] = bool(raw_pass)
                if "issue" not in verdict[key]:
                    verdict[key]["issue"] = None

        return verdict

    except (ValueError, KeyError):
        # Parsing failed — default all to pass so the pipeline continues
        return {
            "tagline": {"pass": True, "issue": None},
            "blog":    {"pass": True, "issue": None},
            "social":  {"pass": True, "issue": None},
            "_parse_error": raw,
        }


def regenerate_asset(
    asset_type: str,
    product: str,
    audience: str,
    tone: str,
    current_value,           # str for tagline/blog, dict for social
    issue: str,
) -> str | dict:
    """
    Regenerates a single failed asset with the critic's feedback injected.
    asset_type: "tagline" | "blog" | "social"

    Returns:
      - str  for tagline and blog
      - dict for social ({"twitter": ..., "instagram": ..., "linkedin": ...})
    Falls back to the original current_value if regeneration fails or
    produces an error string.
    """
    # Serialise social dict for the prompt
    current_str = (
        json.dumps(current_value, indent=2)
        if isinstance(current_value, dict)
        else str(current_value)
    )

    # Pick the right system prompt for each asset type
    system_map = {
        "tagline": REGEN_TAGLINE_SYSTEM,
        "blog":    REGEN_BLOG_SYSTEM,
        "social":  REGEN_SOCIAL_SYSTEM,
    }
    system_prompt = system_map.get(asset_type, REGEN_BLOG_SYSTEM)

    user_prompt = (
        f"Product: {product}\n"
        f"Target audience: {audience}\n"
        f"Brand tone: {tone}\n\n"
        f"Current {asset_type}:\n{current_str}\n\n"
        f"Issue identified by critic:\n{issue}\n\n"
        f"Rewrite the {asset_type} to fix this issue."
    )

    result = pollinations_chat(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.7,
        error_prefix=f"Regen {asset_type} error",
    )

    # If the API returned an error, fall back to the original value
    if not result or (isinstance(result, str) and result.startswith("[")):
        return current_value

    # For social posts: parse back to dict; fall back to original on failure
    if asset_type == "social":
        try:
            parsed = _extract_json(result)
            # Ensure all three keys are present
            for k in ("twitter", "instagram", "linkedin"):
                if k not in parsed:
                    parsed[k] = (
                        current_value.get(k, "")
                        if isinstance(current_value, dict)
                        else ""
                    )
            return parsed
        except (ValueError, KeyError):
            # Could not parse regenerated social posts — keep original
            return current_value

    return result.strip()
