"""
text_gen.py — YOU BUILD: tagline, blog, social prompts
Three sequential calls, each using a different prompting technique.
"""
import json
from api_utils import pollinations_chat


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT 1 — Campaign Tagline (few-shot prompting)
# ─────────────────────────────────────────────────────────────────────────────

FEW_SHOT_EXAMPLES = {
    "playful": [
        ("Energy drink for gamers", "Gen Z", "playful",
         "Fuel your respawn — sip, smash, repeat."),
        ("Kids' snack brand", "Parents of toddlers", "playful",
         "Tiny bites, huge smiles — mess-free fun."),
    ],
    "premium": [
        ("Luxury watch", "Affluent professionals", "premium",
         "Time, mastered."),
        ("High-end skincare", "Women 35-55", "premium",
         "Where science meets radiance."),
    ],
    "eco": [
        ("Reusable water bottle", "Eco-conscious millennials", "eco",
         "One bottle. Zero guilt. Infinite refills."),
        ("Organic coffee", "Sustainability-focused buyers", "eco",
         "From soil to soul — brew with purpose."),
    ],
    "bold": [
        ("Protein powder", "Gym-goers", "bold",
         "Shut up and lift."),
        ("Hot sauce", "Food adventurers", "bold",
         "Pain is flavor. Embrace it."),
    ],
    "minimal": [
        ("Noise-cancelling headphones", "Remote workers", "minimal",
         "Silence, engineered."),
        ("Smart notebook", "Designers", "minimal",
         "Think. Write. Done."),
    ],
}

TAGLINE_SYSTEM = """You are a creative director at a top ad agency.
Generate exactly ONE campaign tagline.
Rules:
- Match the brand tone EXACTLY.
- Max 10 words.
- No hashtags, no emojis, no quotation marks.
- Return ONLY the tagline, nothing else."""


def generate_tagline(product: str, audience: str, tone: str) -> str:
    """Few-shot tagline generation. Injects tone-matched examples."""
    examples = FEW_SHOT_EXAMPLES.get(tone, FEW_SHOT_EXAMPLES["minimal"])
    few_shot_block = "\n".join([
        f"Product: {p} | Audience: {a} | Tone: {t}\nTagline: {tag}"
        for p, a, t, tag in examples
    ])

    user_prompt = (
        f"{few_shot_block}\n\n"
        f"Now generate a tagline for:\n"
        f"Product: {product}\n"
        f"Audience: {audience}\n"
        f"Tone: {tone}\n"
        f"Tagline:"
    )
    return pollinations_chat(
        system_prompt=TAGLINE_SYSTEM,
        user_prompt=user_prompt,
        temperature=0.8,
        error_prefix="Tagline error",
    )


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT 2 — Blog Introduction (role-based prompting)
# ─────────────────────────────────────────────────────────────────────────────

BLOG_SYSTEM = """You are a senior content strategist writing for a leading brand blog.
Write a blog introduction of EXACTLY 200 words (±5 words).
Rules:
- Weave the campaign tagline naturally into the prose.
- Speak directly to the target audience.
- Match the brand tone.
- Open with a hook, close with a curiosity gap.
- Return ONLY the blog text, no title, no markdown."""


def generate_blog_intro(product: str, audience: str, tone: str, tagline: str) -> str:
    """Role-based blog intro. Tagline from Prompt 1 feeds in as context."""
    user_prompt = (
        f"Product: {product}\n"
        f"Target audience: {audience}\n"
        f"Brand tone: {tone}\n"
        f"Campaign tagline to weave in: \"{tagline}\"\n\n"
        f"Write the 200-word blog introduction now."
    )
    return pollinations_chat(
        system_prompt=BLOG_SYSTEM,
        user_prompt=user_prompt,
        temperature=0.8,
        error_prefix="Blog error",
    )


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT 3 — Social Media Post (structured output)
# ─────────────────────────────────────────────────────────────────────────────

SOCIAL_SYSTEM = """You are a social media manager.
Generate platform-specific social posts for the product.
Return ONLY valid JSON — no markdown fences, no commentary.
Rules:
- twitter: max 280 characters, punchy, may include 1-2 hashtags
- instagram: max 2200 characters, storytelling, 3-5 hashtags
- linkedin: max 700 characters, professional insight, no hashtags
- Match the brand tone across all platforms."""


def generate_social_posts(product: str, audience: str, tone: str, tagline: str) -> dict:
    """Structured JSON output with per-platform variants."""
    user_prompt = (
        f"Product: {product}\n"
        f"Target audience: {audience}\n"
        f"Brand tone: {tone}\n"
        f"Campaign tagline: \"{tagline}\"\n\n"
        f"Return JSON only."
    )
    raw = pollinations_chat(
        system_prompt=SOCIAL_SYSTEM,
        user_prompt=user_prompt,
        temperature=0.8,
        error_prefix="Social error",
    )

    # Strip markdown fences if the model adds them
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"twitter": raw, "instagram": raw, "linkedin": raw}
