"""
app.py
------
AI Content Generator — main Streamlit application.
Run with:  streamlit run app.py
"""

from __future__ import annotations

import json
import time
import random

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from prompt_templates import get_content_types, get_config, build_prompt
from content_generator import ContentGenerator
from prompt_optimizer import PromptOptimizer
from llm_manager import LLMManager
from utils import display_metrics, compare_outputs, format_content, export_json, generate_hashtags


# ============================================================================
# PAGE CONFIG + GLOBAL STYLE
# ============================================================================
st.set_page_config(
    page_title="AI Content Generator",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .stApp {
        background: linear-gradient(180deg, #0f0c29 0%, #302b63 45%, #24243e 100%);
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
        border-right: 1px solid rgba(255,255,255,0.08);
    }

    .hero {
        padding: 28px 32px;
        border-radius: 20px;
        background: linear-gradient(120deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        box-shadow: 0 10px 40px rgba(118, 75, 162, 0.35);
        margin-bottom: 22px;
    }
    .hero h1 {
        color: white;
        font-size: 2.1rem;
        margin: 0;
        font-weight: 800;
        letter-spacing: -0.5px;
    }
    .hero p {
        color: rgba(255,255,255,0.9);
        margin: 6px 0 0 0;
        font-size: 1rem;
    }

    .glass-card {
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 16px;
        padding: 18px 20px;
        backdrop-filter: blur(10px);
        margin-bottom: 14px;
    }

    div[data-testid="stMetric"] {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(255,255,255,0.10);
        border-radius: 14px;
        padding: 12px 10px;
    }

    .stButton>button {
        background: linear-gradient(120deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.2rem;
        font-weight: 700;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        box-shadow: 0 4px 14px rgba(118,75,162,0.35);
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 22px rgba(118,75,162,0.5);
    }

    .status-dot {
        display: inline-block;
        width: 9px; height: 9px;
        border-radius: 50%;
        margin-right: 6px;
    }
    .status-on { background: #2ecc71; box-shadow: 0 0 8px #2ecc71; }
    .status-off { background: #e74c3c; box-shadow: 0 0 8px #e74c3c; }

    h1, h2, h3, h4, p, label, .stMarkdown { color: #eaeaf5; }

    .prompt-box {
        background: #12121f;
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 14px;
        font-family: 'Courier New', monospace;
        font-size: 0.82rem;
        color: #9be7c4;
        white-space: pre-wrap;
        max-height: 380px;
        overflow-y: auto;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ============================================================================
# SESSION STATE INIT
# ============================================================================
if "history" not in st.session_state:
    st.session_state.history = []
if "last_response" not in st.session_state:
    st.session_state.last_response = None
if "generator" not in st.session_state:
    st.session_state.generator = ContentGenerator()
if "optimizer" not in st.session_state:
    st.session_state.optimizer = PromptOptimizer()
if "library" not in st.session_state:
    try:
        with open("prompts_library.json") as f:
            st.session_state.library = json.load(f)["library"]
    except FileNotFoundError:
        st.session_state.library = []


generator: ContentGenerator = st.session_state.generator
optimizer: PromptOptimizer = st.session_state.optimizer
llm_manager: LLMManager = generator.llm_manager


# ============================================================================
# HERO HEADER
# ============================================================================
st.markdown("""
<div class="hero">
    <h1>✨ AI Content Generator</h1>
    <p>Advanced prompt engineering across GPT-4, Claude 3, Gemini Pro & Llama 3</p>
</div>
""", unsafe_allow_html=True)


# ============================================================================
# SIDEBAR — NAVIGATION + STATUS
# ============================================================================
with st.sidebar:
    st.markdown("## 🧭 Navigation")
    page = st.radio(
        "Go to",
        ["🚀 Generate", "⚖️ A/B Testing", "🆚 Model Comparison",
         "📚 Prompt Library", "📊 Evaluation Dashboard"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("## 🔌 Model Status")
    status = llm_manager.status_report()
    for model_name, ok in status.items():
        dot_class = "status-on" if ok else "status-off"
        label = "Ready" if ok else "No API Key"
        st.markdown(
            f'<span class="status-dot {dot_class}"></span>**{model_name}** — {label}',
            unsafe_allow_html=True,
        )
    if not any(status.values()):
        st.info("Add API keys to your `.env` file to activate models.")

    st.markdown("---")
    st.markdown("## 📈 Session Stats")
    st.metric("Generations this session", len(st.session_state.history))


# ============================================================================
# SHARED SIDEBAR-STYLE INPUT PANEL (used by Generate + A/B + Comparison)
# ============================================================================
def render_brief_inputs(key_prefix: str):
    c1, c2 = st.columns(2)
    with c1:
        content_type = st.selectbox("Content Type", get_content_types(),
                                     key=f"{key_prefix}_content_type")
        business_name = st.text_input("Business Name", "Nova Coffee Co.", key=f"{key_prefix}_biz")
        industry = st.selectbox("Industry", ["Tech", "Fashion", "Food", "Health", "Education", "Other"],
                                 key=f"{key_prefix}_industry")
        target_audience = st.text_input("Target Audience", "young urban professionals",
                                         key=f"{key_prefix}_audience")
    with c2:
        tone = st.selectbox("Tone", ["Professional", "Casual", "Humorous", "Inspirational"],
                             key=f"{key_prefix}_tone")
        language = st.selectbox("Language", ["English", "Urdu", "Spanish", "French", "Arabic"],
                                 key=f"{key_prefix}_lang")
        goal = st.text_input("Goal", "increase newsletter signups", key=f"{key_prefix}_goal")
        config = get_config(content_type)

    with st.expander("⚙️ Advanced Options"):
        a1, a2 = st.columns(2)
        with a1:
            word_limit = st.slider("Word Limit", 20, 1500, config.default_word_limit, key=f"{key_prefix}_wl")
            include_cta = st.toggle("Include CTA", value=config.supports_cta, key=f"{key_prefix}_cta")
        with a2:
            include_hashtags = st.toggle("Include Hashtags", value=config.supports_hashtags, key=f"{key_prefix}_ht")
            include_emojis = st.toggle("Include Emojis", value=True, key=f"{key_prefix}_em")

    return dict(
        content_type=content_type, business_name=business_name, industry=industry,
        target_audience=target_audience, tone=tone, language=language, goal=goal,
        word_limit=word_limit, include_cta=include_cta,
        include_hashtags=include_hashtags, include_emojis=include_emojis,
    )


def render_model_params(key_prefix: str, multi: bool = False):
    available = llm_manager.available_models()
    all_models = list(llm_manager.status_report().keys())
    if multi:
        models = st.multiselect("Models to compare", all_models, default=all_models,
                                 key=f"{key_prefix}_models")
    else:
        models = st.selectbox("Model", all_models, key=f"{key_prefix}_model")
    c1, c2 = st.columns(2)
    with c1:
        temperature = st.slider("Temperature (creativity)", 0.0, 1.0, 0.7, 0.05, key=f"{key_prefix}_temp")
    with c2:
        max_tokens = st.slider("Max Tokens", 100, 2000, 800, 50, key=f"{key_prefix}_maxtok")
    return models, temperature, max_tokens


# ============================================================================
# PAGE: GENERATE
# ============================================================================
if page == "🚀 Generate":
    left, right = st.columns([1, 1.15])

    with left:
        st.markdown("### 📋 Content Brief")
        brief = render_brief_inputs("gen")
        st.markdown("### 🤖 Model Settings")
        model_name, temperature, max_tokens = render_model_params("gen", multi=False)

        show_prompt = st.checkbox("Show the engineered prompt before generating", value=True)
        if show_prompt:
            prompt_preview = build_prompt(
                content_type=brief["content_type"], business_name=brief["business_name"],
                industry=brief["industry"], target_audience=brief["target_audience"],
                tone=brief["tone"], language=brief["language"], goal=brief["goal"],
                word_limit=brief["word_limit"], include_cta=brief["include_cta"],
                include_hashtags=brief["include_hashtags"], include_emojis=brief["include_emojis"],
            )
            with st.expander("🔍 View Engineered Prompt", expanded=False):
                st.markdown(f'<div class="prompt-box">{prompt_preview}</div>', unsafe_allow_html=True)

        generate_clicked = st.button("✨ Generate Content", use_container_width=True)

    with right:
        st.markdown("### 📄 Generated Content")
        if generate_clicked:
            if not llm_manager.is_available(model_name):
                st.error(f"❌ {model_name} has no valid API key configured. Update your .env file.")
            else:
                with st.spinner(f"Generating with {model_name}..."):
                    response = generator.generate_content(model_name=model_name, **brief)
                st.session_state.last_response = response

                if response.success:
                    st.success("✅ Content generated successfully!")
                    st.session_state.history.append({
                        "model": response.model,
                        "quality_score": response.quality_score,
                        "content_type": brief["content_type"],
                        "timestamp": time.time(),
                    })
                else:
                    st.error(f"❌ Generation failed: {response.error}")

        response = st.session_state.last_response
        if response and response.success:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            if response.content.title:
                st.markdown(f"#### {response.content.title}")
            st.write(response.content.body)
            if response.content.hashtags:
                st.markdown(" ".join(f"`{h}`" for h in response.content.hashtags))
            if response.content.cta:
                st.info(f"**Call to Action:** {response.content.cta}")
            st.markdown('</div>', unsafe_allow_html=True)

            display_metrics(response)

            flags = optimizer.detect_hallucination_flags(response.content.body)
            if flags:
                with st.expander("⚠️ Potential Hallucination Flags"):
                    for f in flags:
                        st.warning(f)

            d1, d2, d3 = st.columns(3)
            with d1:
                st.download_button("⬇️ Export JSON", export_json(response),
                                    file_name="content.json", mime="application/json",
                                    use_container_width=True)
            with d2:
                st.download_button("⬇️ Export TXT", response.content.body,
                                    file_name="content.txt", mime="text/plain",
                                    use_container_width=True)
            with d3:
                st.download_button("⬇️ Export Markdown", format_content(response.content),
                                    file_name="content.md", mime="text/markdown",
                                    use_container_width=True)
        elif not generate_clicked:
            st.markdown(
                '<div class="glass-card">👋 Fill in the content brief and click '
                '<b>Generate Content</b> to see your result here.</div>',
                unsafe_allow_html=True,
            )


# ============================================================================
# PAGE: A/B TESTING
# ============================================================================
elif page == "⚖️ A/B Testing":
    st.markdown("### ⚖️ A/B Prompt Testing")
    st.caption("Generate two variants (e.g. different tones or models) on the same brief and compare quality scores.")

    tab_a, tab_b = st.tabs(["Variant A", "Variant B"])
    with tab_a:
        brief_a = render_brief_inputs("ab_a")
        model_a, temp_a, maxtok_a = render_model_params("ab_a")
    with tab_b:
        brief_b = render_brief_inputs("ab_b")
        model_b, temp_b, maxtok_b = render_model_params("ab_b")

    if st.button("⚔️ Run A/B Test", use_container_width=True):
        if not (llm_manager.is_available(model_a) and llm_manager.is_available(model_b)):
            st.error("❌ Both selected models need valid API keys.")
        else:
            with st.spinner("Generating both variants..."):
                res_a = generator.generate_content(model_name=model_a, **brief_a)
                res_b = generator.generate_content(model_name=model_b, **brief_b)

            if res_a.success and res_b.success:
                ab_result = optimizer.run_ab_test(
                    res_a.content.body, res_b.content.body,
                    variant_a_label=f"A ({model_a})", variant_b_label=f"B ({model_b})",
                )
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"#### Variant A — {model_a}")
                    st.markdown(f'<div class="glass-card">{res_a.content.body}</div>', unsafe_allow_html=True)
                    st.metric("Quality Score", f"{ab_result.variant_a_score}/10")
                with c2:
                    st.markdown(f"#### Variant B — {model_b}")
                    st.markdown(f'<div class="glass-card">{res_b.content.body}</div>', unsafe_allow_html=True)
                    st.metric("Quality Score", f"{ab_result.variant_b_score}/10")

                st.success(f"🏆 Winner: **{ab_result.winner}**")
            else:
                st.error("One or both generations failed. Check API keys and try again.")


# ============================================================================
# PAGE: MODEL COMPARISON
# ============================================================================
elif page == "🆚 Model Comparison":
    st.markdown("### 🆚 Multi-Model Comparison")
    st.caption("Generate the same content brief across all four models simultaneously.")

    brief = render_brief_inputs("cmp")
    models, temperature, max_tokens = render_model_params("cmp", multi=True)

    if st.button("🚀 Generate & Compare", use_container_width=True):
        available_selected = [m for m in models if llm_manager.is_available(m)]
        if not available_selected:
            st.error("❌ None of the selected models have valid API keys configured.")
        else:
            with st.spinner(f"Generating across {len(available_selected)} model(s)..."):
                results = generator.generate_multi_model(
                    models=available_selected, temperature=temperature, max_tokens=max_tokens, **brief
                )

            compare_outputs(results)

            tabs = st.tabs(list(results.keys()))
            for tab, (model_name, res) in zip(tabs, results.items()):
                with tab:
                    if res.success:
                        st.markdown(f'<div class="glass-card">{res.content.body}</div>', unsafe_allow_html=True)
                        display_metrics(res)
                    else:
                        st.error(res.error)


# ============================================================================
# PAGE: PROMPT LIBRARY
# ============================================================================
elif page == "📚 Prompt Library":
    st.markdown("### 📚 Prompt Library")
    st.caption(f"{len(st.session_state.library)} pre-built, versioned prompt templates across content types, tones, and industries.")

    f1, f2, f3 = st.columns(3)
    with f1:
        filter_type = st.selectbox("Content Type", ["All"] + get_content_types())
    with f2:
        filter_tone = st.selectbox("Tone", ["All", "Professional", "Casual", "Humorous", "Inspirational"])
    with f3:
        filter_industry = st.selectbox("Industry", ["All", "Tech", "Fashion", "Food", "Health", "Education"])

    filtered = st.session_state.library
    if filter_type != "All":
        filtered = [p for p in filtered if p["content_type"] == filter_type]
    if filter_tone != "All":
        filtered = [p for p in filtered if p["tone"] == filter_tone]
    if filter_industry != "All":
        filtered = [p for p in filtered if p["industry"] == filter_industry]

    st.write(f"Showing **{len(filtered)}** prompt(s)")

    for prompt in filtered[:30]:
        with st.expander(
            f"{prompt['content_type']} · {prompt['tone']} · {prompt['industry']} "
            f"({prompt['version']}) — score {prompt['performance_score']}/10"
        ):
            st.caption(f"Role: {prompt['role']} | Used {prompt['usage_count']} times")
            st.markdown(f'<div class="prompt-box">{prompt["prompt_template"]}</div>', unsafe_allow_html=True)
            if st.button("📥 Load into Generator", key=f"load_{prompt['id']}"):
                st.session_state["gen_content_type"] = prompt["content_type"]
                st.session_state["gen_tone"] = prompt["tone"]
                st.session_state["gen_industry"] = prompt["industry"]
                st.toast("Loaded into Generate tab — switch tabs to view.")


# ============================================================================
# PAGE: EVALUATION DASHBOARD
# ============================================================================
elif page == "📊 Evaluation Dashboard":
    st.markdown("### 📊 Evaluation Dashboard")

    history = st.session_state.history
    if not history:
        st.info("No generations yet this session. Generate some content first to populate the dashboard.")
    else:
        df = pd.DataFrame(history)

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Generations", len(df))
        m2.metric("Avg Quality Score", round(df["quality_score"].mean(), 2))
        m3.metric("Models Used", df["model"].nunique())

        c1, c2 = st.columns(2)
        with c1:
            fig1 = px.bar(
                df.groupby("model", as_index=False)["quality_score"].mean(),
                x="model", y="quality_score", title="Average Quality Score by Model",
                color="model", color_discrete_sequence=px.colors.sequential.Plasma,
            )
            fig1.update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig1, use_container_width=True)
        with c2:
            fig2 = px.pie(
                df, names="content_type", title="Generations by Content Type",
                color_discrete_sequence=px.colors.sequential.Magma,
            )
            fig2.update_layout(template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)

        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            y=df["quality_score"], mode="lines+markers", name="Quality Score",
            line=dict(color="#a78bfa", width=3),
        ))
        fig3.update_layout(
            title="Quality Score Trend Over Session",
            template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig3, use_container_width=True)

        st.markdown("#### Raw History")
        st.dataframe(df, use_container_width=True, hide_index=True)
