"""
app.py — Content Engine Pro
Extended from the lab engine with three new capabilities:
  Addition 1: AI Self-Critique Loop (auto-grades & regenerates weak assets)
  Addition 2: Voiceover Generation (script adapter + TTS audio player)
  Addition 3: Multi-Channel Adaptation (B2B LinkedIn / Gen-Z TikTok / Parents Facebook)
"""
import streamlit as st
from text_gen    import generate_tagline, generate_blog_intro, generate_social_posts
from image_gen   import build_image_prompt, generate_hero_image
from video_gen   import generate_video

# ── Addition 1 ──────────────────────────────────────────────────────────────
from critique    import critique_assets, regenerate_asset

# ── Addition 2 ──────────────────────────────────────────────────────────────
from voiceover   import adapt_blog_to_voiceover_script, generate_voiceover_audio

# ── Addition 3 ──────────────────────────────────────────────────────────────
from adaptation  import adapt_for_channel, CHANNELS


# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Content Engine Pro",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar — Input form
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 Product Brief")
    st.markdown("Fill in the brief. One click generates the full campaign suite.")

    product_name    = st.text_input("Product Name",     placeholder="e.g. Aurora Headphones")
    target_audience = st.text_input("Target Audience",  placeholder="e.g. Remote workers aged 25–40")
    brand_tone      = st.selectbox(
        "Brand Tone",
        options=["playful", "premium", "eco", "bold", "minimal"],
        index=1
    )

    st.divider()
    generate_btn = st.button("🚀 Generate Campaign Suite", type="primary", use_container_width=True)

    st.divider()
    st.caption("GenAI & Agentic AI Engineering · Day 3 Homework")
    st.caption("Content Engine Pro · Text + Image + Video + Audio + Critique + Adaptation")


# ─────────────────────────────────────────────────────────────────────────────
# Session state — holds all generated assets across reruns
# ─────────────────────────────────────────────────────────────────────────────
if "assets"        not in st.session_state:  st.session_state.assets        = {}
if "critique"      not in st.session_state:  st.session_state.critique      = {}
if "voiceover_script" not in st.session_state: st.session_state.voiceover_script = ""
if "voiceover_audio"  not in st.session_state: st.session_state.voiceover_audio  = None
if "adaptation"    not in st.session_state:  st.session_state.adaptation    = {}


# ─────────────────────────────────────────────────────────────────────────────
# Main title
# ─────────────────────────────────────────────────────────────────────────────
st.title("🚀 Content Engine Pro")
st.markdown("One brief → five creative assets · AI self-critique · Voiceover · Multi-channel adaptation")


# ─────────────────────────────────────────────────────────────────────────────
# Input validation helper
# ─────────────────────────────────────────────────────────────────────────────
def validate_inputs(name: str, audience: str) -> str | None:
    """Returns an error message if inputs are invalid, else None."""
    if not name or not name.strip():
        return "Product Name cannot be empty."
    if not audience or not audience.strip():
        return "Target Audience cannot be empty."
    if len(name.strip()) < 2:
        return "Product Name is too short — please be more descriptive."
    if any(c.isdigit() for c in name) and not any(c.isalpha() for c in name):
        return "Product Name doesn't look like a real product. Please try again."
    return None


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE: one button → five AI calls + critique loop
# ─────────────────────────────────────────────────────────────────────────────
if generate_btn:
    # ── Validate inputs ──────────────────────────────────────────────────────
    err = validate_inputs(product_name, target_audience)
    if err:
        st.error(f"⚠️ {err}")
        st.stop()

    # Reset all state
    st.session_state.assets           = {}
    st.session_state.critique         = {}
    st.session_state.voiceover_script = ""
    st.session_state.voiceover_audio  = None
    st.session_state.adaptation       = {}

    progress = st.status("Generating campaign suite...", expanded=True)

    with progress:
        # ── STEP 1: Tagline ───────────────────────────────────────────────
        # Must succeed first — all subsequent text assets depend on it.
        st.write("🏷️ **Step 1/5** Generating campaign tagline (few-shot prompting)...")
        tagline = generate_tagline(product_name, target_audience, brand_tone)
        if not tagline or tagline.startswith("["):
            st.error(f"❌ Tagline generation failed: {tagline}")
            st.stop()
        st.session_state.assets["tagline"] = tagline
        st.write(f"✅ Tagline: *{tagline}*")

        # ── STEP 2: Blog Intro ────────────────────────────────────────────
        # Depends on tagline being ready (passed as argument).
        st.write("📝 **Step 2/5** Writing blog introduction (role-based prompting)...")
        blog_intro = generate_blog_intro(product_name, target_audience, brand_tone, tagline)
        if not blog_intro or blog_intro.startswith("["):
            st.error(f"❌ Blog intro generation failed: {blog_intro}")
            st.stop()
        st.session_state.assets["blog_intro"] = blog_intro
        st.write("✅ Blog intro complete.")

        # ── STEP 3: Hero Image ────────────────────────────────────────────
        # Video depends on hero image — must be generated before video.
        st.write("🎨 **Step 3/5** Generating hero image...")
        image_prompt   = build_image_prompt(product_name, tagline, brand_tone)
        hero_image_url = generate_hero_image(image_prompt)
        if not hero_image_url or hero_image_url.startswith("["):
            st.error(f"❌ Hero image generation failed: {hero_image_url}")
            st.stop()
        st.session_state.assets["hero_image"] = hero_image_url
        st.write("✅ Hero image complete.")

        # ── STEP 4: Video ─────────────────────────────────────────────────
        # Depends on hero_image_url being a valid URL (checked above).
        st.write("🎬 **Step 4/5** Generating promotional video (cinematic zoom)...")
        video_url = generate_video(
            st.session_state.assets["hero_image"],
            progress_callback=lambda m: st.write(f"   → {m}")
        )
        st.session_state.assets["video"] = video_url
        if video_url and not video_url.startswith("["):
            st.write("✅ Video complete.")
        else:
            st.warning(f"⚠️ Video generation issue: {video_url}")

        # ── STEP 5: Social Posts ──────────────────────────────────────────
        # No visual dependency — runs after video to keep video right after image.
        st.write("📱 **Step 5/5** Creating social posts (structured JSON output)...")
        social_posts = generate_social_posts(product_name, target_audience, brand_tone, tagline)
        st.session_state.assets["social_posts"] = social_posts
        st.write("✅ Social posts complete.")

        # ── ADDITION 1: Self-Critique Loop ────────────────────────────────
        st.write("🔍 **Critique** Running AI self-critique loop...")
        MAX_CRITIQUE_RETRIES = 2

        current_tagline = st.session_state.assets["tagline"]
        current_blog    = st.session_state.assets["blog_intro"]
        current_social  = st.session_state.assets["social_posts"]
        verdict         = {}

        for attempt in range(MAX_CRITIQUE_RETRIES):
            verdict = critique_assets(
                product_name, target_audience, brand_tone,
                current_tagline, current_blog, current_social
            )

            # If critic response failed to parse, treat as all-pass and move on
            if "_parse_error" in verdict:
                st.write("⚠️ Critic returned unexpected output — defaulting to pass.")
                break

            all_pass = (
                verdict.get("tagline", {}).get("pass", True) and
                verdict.get("blog",    {}).get("pass", True) and
                verdict.get("social",  {}).get("pass", True)
            )

            if all_pass:
                st.write(f"✅ Critique passed on attempt {attempt + 1}.")
                break

            # Identify which assets failed for a clear status message
            failed = []
            if not verdict.get("tagline", {}).get("pass", True): failed.append("tagline")
            if not verdict.get("blog",    {}).get("pass", True): failed.append("blog")
            if not verdict.get("social",  {}).get("pass", True): failed.append("social")
            st.write(
                f"⚠️ Critique attempt {attempt + 1}/{MAX_CRITIQUE_RETRIES} — "
                f"regenerating: {', '.join(failed)}..."
            )

            # Regenerate only the failed assets
            if not verdict.get("tagline", {}).get("pass", True):
                issue = verdict["tagline"].get("issue") or "tone mismatch"
                st.write(f"   ↺ Tagline — issue: *{issue}*")
                new_tagline = regenerate_asset(
                    "tagline", product_name, target_audience, brand_tone,
                    current_tagline, issue
                )
                # Only update if regen succeeded (not an error string)
                if new_tagline and not str(new_tagline).startswith("["):
                    current_tagline = new_tagline

            if not verdict.get("blog", {}).get("pass", True):
                issue = verdict["blog"].get("issue") or "does not match brief"
                st.write(f"   ↺ Blog intro — issue: *{issue}*")
                new_blog = regenerate_asset(
                    "blog", product_name, target_audience, brand_tone,
                    current_blog, issue
                )
                if new_blog and not str(new_blog).startswith("["):
                    current_blog = new_blog

            if not verdict.get("social", {}).get("pass", True):
                issue = verdict["social"].get("issue") or "tone mismatch"
                st.write(f"   ↺ Social posts — issue: *{issue}*")
                new_social = regenerate_asset(
                    "social", product_name, target_audience, brand_tone,
                    current_social, issue
                )
                # Only update if regen returned a valid dict
                if isinstance(new_social, dict) and new_social:
                    current_social = new_social
        else:
            # Ran out of retries — record final verdict and flag for review
            verdict = critique_assets(
                product_name, target_audience, brand_tone,
                current_tagline, current_blog, current_social
            )
            st.write("🚩 Critique still flagging issues after max retries — using best available assets.")

        # Store final (possibly regenerated) assets and critique verdict
        st.session_state.assets["tagline"]      = current_tagline
        st.session_state.assets["blog_intro"]   = current_blog
        st.session_state.assets["social_posts"] = current_social
        st.session_state.critique               = verdict

        # ── ADDITION 2: Voiceover ─────────────────────────────────────────
        # Depends on blog intro being finalised by critique loop (current_blog).
        # Runs after video — blog intro must be ready, video must be done.
        st.write("🎙️ **Voiceover** Adapting blog intro to voiceover script...")
        vo_script = adapt_blog_to_voiceover_script(current_blog)
        st.session_state.voiceover_script = vo_script
        st.write("✅ Voiceover script ready. Generating audio...")

        vo_audio = generate_voiceover_audio(vo_script)
        st.session_state.voiceover_audio = vo_audio
        if vo_audio:
            st.write("✅ Voiceover audio ready.")
        else:
            st.write("⚠️ Audio generation unavailable — script saved for display.")

    progress.update(label="✅ Campaign suite generated!", state="complete")


# ─────────────────────────────────────────────────────────────────────────────
# DISPLAY — Original suite (text + visuals)
# ─────────────────────────────────────────────────────────────────────────────
assets  = st.session_state.assets
verdict = st.session_state.critique

if assets:
    st.divider()
    st.header("📦 Generated Campaign Suite")

    col_text, col_visual = st.columns([1, 1], gap="large")

    with col_text:
        st.subheader("📝 Text Assets")

        # ── Tagline ───────────────────────────────────────────────────────
        if "tagline" in assets:
            st.markdown("### 🏷️ Campaign Tagline")
            # Show critique badge inline
            t_verdict = verdict.get("tagline", {})
            badge = "✅ Passed critique" if t_verdict.get("pass", True) else f"🚩 {t_verdict.get('issue', 'Failed')}"
            st.markdown(f"> **{assets['tagline']}**")
            st.caption(f"Technique: Few-shot prompting · Critique: {badge}")
            st.divider()

        # ── Blog Intro ────────────────────────────────────────────────────
        if "blog_intro" in assets:
            st.markdown("### 📄 Blog Introduction")
            b_verdict = verdict.get("blog", {})
            badge = "✅ Passed critique" if b_verdict.get("pass", True) else f"🚩 {b_verdict.get('issue', 'Failed')}"
            st.markdown(assets["blog_intro"])
            st.caption(f"Technique: Role-based prompting · ~{len(assets['blog_intro'].split())} words · Critique: {badge}")
            st.divider()

        # ── Social Posts ──────────────────────────────────────────────────
        if "social_posts" in assets:
            st.markdown("### 📱 Social Media Posts")
            s_verdict = verdict.get("social", {})
            badge = "✅ Passed critique" if s_verdict.get("pass", True) else f"🚩 {s_verdict.get('issue', 'Failed')}"
            sp = assets["social_posts"]
            tab_tw, tab_ig, tab_li = st.tabs(["Twitter / X", "Instagram", "LinkedIn"])
            with tab_tw:
                st.text(sp.get("twitter", ""))
                st.caption("Max 280 chars")
            with tab_ig:
                st.text(sp.get("instagram", ""))
                st.caption("Max 2200 chars")
            with tab_li:
                st.text(sp.get("linkedin", ""))
                st.caption("Max 700 chars")
            st.caption(f"Technique: Structured JSON output · Critique: {badge}")

    with col_visual:
        st.subheader("🎨 Visual Assets")

        if "hero_image" in assets:
            st.markdown("### 🖼️ Campaign Hero Image")
            img = assets["hero_image"]
            if img and not img.startswith("["):
                st.image(img, use_container_width=True)
            else:
                st.warning(img)
            st.caption("Technique: Pollinations.ai image generation")
            st.divider()

        if "video" in assets:
            st.markdown("### 🎬 Promotional Video")
            vid = assets["video"]
            if vid and not vid.startswith("["):
                st.video(vid)
            else:
                st.warning(vid)
            st.caption(f"Technique: Cinematic zoom · {8}s clip")


# ─────────────────────────────────────────────────────────────────────────────
# ADDITION 1 — Self-Critique Verdict Panel
# ─────────────────────────────────────────────────────────────────────────────
if verdict:
    st.divider()
    st.header("🔍 Addition 1 — AI Self-Critique Verdict")
    st.markdown(
        "The critic AI graded all three text assets against the brief. "
        "Any failures triggered automatic regeneration (max 2 retries)."
    )

    c1, c2, c3 = st.columns(3)
    for col, key, label in [(c1, "tagline", "🏷️ Tagline"), (c2, "blog", "📄 Blog"), (c3, "social", "📱 Social")]:
        with col:
            v = verdict.get(key, {})
            if v.get("pass", True):
                st.success(f"{label}\n\n✅ **Passed**")
            else:
                issue = v.get("issue", "Unknown issue")
                st.error(f"{label}\n\n🚩 **Failed**\n\n_{issue}_")

    if "_parse_error" in verdict:
        with st.expander("⚠️ Critic response parsing failed — raw output"):
            st.code(verdict["_parse_error"])


# ─────────────────────────────────────────────────────────────────────────────
# ADDITION 2 — Voiceover Panel
# ─────────────────────────────────────────────────────────────────────────────
vo_script = st.session_state.voiceover_script
vo_audio  = st.session_state.voiceover_audio

if vo_script:
    st.divider()
    st.header("🎙️ Addition 2 — Voiceover")
    st.markdown(
        "The blog intro was adapted into a voiceover script "
        "(short sentences, breath-pause commas, no visual references) "
        "and converted to audio."
    )

    col_script, col_audio = st.columns([1, 1], gap="large")

    with col_script:
        st.markdown("#### 📜 Voiceover Script")
        st.markdown(vo_script)
        st.caption("Adapted from blog intro — optimised for spoken delivery")

    with col_audio:
        st.markdown("#### 🔊 Audio Player")
        if vo_audio:
            with open(vo_audio, "rb") as f:
                audio_bytes = f.read()
            ext = vo_audio.rsplit(".", 1)[-1]
            mime = "audio/mpeg" if ext == "mp3" else "audio/wav"
            st.audio(audio_bytes, format=mime)
            st.download_button(
                label=f"⬇️ Download voiceover (.{ext})",
                data=audio_bytes,
                file_name=f"voiceover.{ext}",
                mime=mime
            )
            st.caption("Generated with gTTS (Google Text-to-Speech, free)")
        else:
            st.info(
                "Audio generation requires the `gTTS` package. "
                "Run: `pip install gTTS` then restart the app."
            )


# ─────────────────────────────────────────────────────────────────────────────
# ADDITION 3 — Multi-Channel Adaptation Panel
# ─────────────────────────────────────────────────────────────────────────────
if assets and "tagline" in assets:
    st.divider()
    st.header("📡 Addition 3 — Multi-Channel Adaptation")
    st.markdown(
        "Select a channel to rewrite all text assets for that audience. "
        "**Image and video stay unchanged.**"
    )

    selected_channel = st.selectbox(
        "Target Channel",
        options=["— select a channel —"] + CHANNELS,
        index=0
    )

    adapt_btn = st.button("🔄 Adapt for Channel", type="secondary")

    if adapt_btn and selected_channel != "— select a channel —":
        with st.spinner(f"Adapting campaign for {selected_channel}..."):
            adapted = adapt_for_channel(
                channel=selected_channel,
                tagline=assets.get("tagline", ""),
                blog=assets.get("blog_intro", ""),
                social=assets.get("social_posts", {})
            )
            st.session_state.adaptation = {"channel": selected_channel, "data": adapted}

    elif adapt_btn:
        st.warning("Please select a channel first.")

    # Display adaptation results
    adaptation = st.session_state.adaptation
    if adaptation:
        ch   = adaptation["channel"]
        data = adaptation["data"]

        st.markdown(f"### Adapted for: **{ch}**")

        if "_parse_error" in data:
            st.warning("⚠️ Adaptation parsing failed — showing raw output:")
            st.code(data["_parse_error"])
        else:
            col_a, col_b = st.columns([1, 1], gap="large")

            with col_a:
                st.markdown("#### 🏷️ Adapted Tagline")
                st.markdown(f"> **{data.get('tagline', '')}**")
                st.divider()
                st.markdown("#### 📄 Adapted Blog Intro")
                st.markdown(data.get("blog", ""))

            with col_b:
                st.markdown("#### 📱 Adapted Social Posts")
                soc = data.get("social", {})
                if isinstance(soc, dict):
                    tab_tw, tab_ig, tab_li = st.tabs(["Twitter / X", "Instagram", "LinkedIn"])
                    with tab_tw:
                        st.text(soc.get("twitter", ""))
                    with tab_ig:
                        st.text(soc.get("instagram", ""))
                    with tab_li:
                        st.text(soc.get("linkedin", ""))
                else:
                    st.text(soc)

                st.divider()
                st.markdown("#### 🖼️ Hero Image (unchanged)")
                img = assets.get("hero_image", "")
                if img and not img.startswith("["):
                    st.image(img, use_container_width=True)
                st.caption("Image and video are unchanged across channel adaptations.")


# ─────────────────────────────────────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────────────────────────────────────
st.divider()
st.caption(
    "GenAI & Agentic AI Engineering · Student Programme · Day 3 Homework — Content Engine Pro · "
    "Text + Image + Video + Audio · Self-Critique + Voiceover + Multi-Channel Adaptation"
)
