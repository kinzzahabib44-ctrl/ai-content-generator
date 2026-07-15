# app.py - Complete Working Version
"""
app.py
------
AI Content Generator — main Streamlit application.
Run with:  streamlit run app.py
"""

from __future__ import annotations

import json
import time
import os
from datetime import datetime

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from dotenv import load_dotenv

from prompt_templates import get_content_types, get_config, build_prompt
from content_generator import ContentGenerator
from prompt_optimizer import PromptOptimizer
from llm_manager import LLMManager
from utils import display_metrics, compare_outputs, format_content, export_json

load_dotenv()

# ============================================================================
# PAGE CONFIG
# ============================================================================
st.set_page_config(
    page_title="AI Content Generator",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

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
        with open("prompts_library.json", "r", encoding="utf-8") as f:
            st.session_state.library = json.load(f)["library"]
    except FileNotFoundError:
        st.session_state.library = []
if "total_tokens" not in st.session_state:
    st.session_state.total_tokens = 0
if "ab_results" not in st.session_state:
    st.session_state.ab_results = None
if "ab_run_attempted" not in st.session_state:
    st.session_state.ab_run_attempted = False

generator: ContentGenerator = st.session_state.generator
optimizer: PromptOptimizer = st.session_state.optimizer
llm_manager: LLMManager = generator.llm_manager

# ============================================================================
# CUSTOM CSS
# ============================================================================
CUSTOM_CSS = """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    :root {
        --primary: #6d5bd0;
        --primary-dark: #5b4bc4;
        --primary-light: #ede9fe;
        --grad: linear-gradient(135deg, #7c6ff5 0%, #6d5bd0 100%);
        --bg: #f7f7fb;
        --card: #ffffff;
        --border: #e7e7f0;
        --text: #16161f;
        --text-muted: #6b7280;
        --green: #22c55e;
        --red: #ef4444;
        --orange: #f59e0b;
        --shadow: 0 1px 3px rgba(16, 24, 40, 0.06);
    }

    .stApp { background: var(--bg); }

    h1, h2, h3, h4, h5, h6, p, .stMarkdown, label, span, div, .stCaption {
        color: var(--text) !important;
    }
    .stCaption { color: var(--text-muted) !important; font-weight: 400 !important; }

    section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid var(--border);
        padding: 0;
    }
    section[data-testid="stSidebar"] > div { padding: 16px 12px; }

    .sidebar-header {
        padding: 8px 8px 16px 8px;
        border-bottom: 1px solid var(--border);
        margin-bottom: 16px;
    }
    .sidebar-header h2 {
        font-size: 1.2rem;
        font-weight: 800;
        color: var(--text) !important;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 10px;
        letter-spacing: -0.5px;
    }
    .sidebar-header .subtitle {
        font-size: 0.72rem;
        color: var(--text-muted) !important;
        margin: 2px 0 0 0;
        font-weight: 400;
    }

    .nav-label {
        font-size: 0.6rem;
        font-weight: 700;
        color: var(--text-muted) !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 0 10px;
        margin-bottom: 6px;
    }

    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 2px;
        padding: 0 4px;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background: transparent;
        border-radius: 10px;
        padding: 8px 12px !important;
        margin-bottom: 1px;
        width: 100%;
        transition: all 0.15s ease;
        cursor: pointer;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: #f5f4fb;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p {
        color: var(--text) !important;
        font-weight: 500 !important;
        font-size: 0.88rem;
        text-transform: none;
        letter-spacing: 0;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label input:checked + div {
        background: var(--primary-light) !important;
        border-radius: 10px;
    }

    .status-section {
        padding: 12px 14px;
        background: #fafafa;
        border-radius: 12px;
        margin: 12px 4px;
        border: 1px solid var(--border);
    }
    .status-section .title {
        font-size: 0.6rem;
        font-weight: 700;
        color: var(--text-muted) !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 8px;
    }
    .status-item {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 3px 0;
        font-size: 0.82rem;
    }
    .status-dot {
        display: inline-block;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .status-on { background: var(--green); }
    .status-off { background: var(--red); }
    .status-warning { background: var(--orange); }

    .stats-section {
        padding: 14px 16px;
        background: var(--grad);
        border-radius: 12px;
        margin: 12px 4px;
        color: #ffffff !important;
    }
    .stats-section * { color: #ffffff !important; }
    .stats-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 3px 0;
    }
    .stats-label { font-size: 0.75rem; opacity: 0.85; font-weight: 500; }
    .stats-value { font-size: 0.95rem; font-weight: 700; }

    .hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 18px 24px;
        border-radius: 16px;
        background: linear-gradient(135deg, #ede9fe 0%, #f5f3ff 50%, #fdf2f8 100%);
        border: 1px solid #ece9fb;
        margin-bottom: 18px;
    }
    .hero-left { display: flex; align-items: center; gap: 14px; }
    .hero-icon {
        width: 46px; height: 46px;
        border-radius: 12px;
        background: var(--grad);
        display: flex; align-items: center; justify-content: center;
        font-size: 1.2rem;
        box-shadow: 0 4px 14px rgba(109, 91, 208, 0.3);
        flex-shrink: 0;
    }
    .hero h1 { font-size: 1.35rem; margin: 0; font-weight: 800; letter-spacing: -0.3px; }
    .hero p { color: var(--text-muted) !important; margin: 2px 0 0 0; font-size: 0.88rem; }

    .content-box {
        background: #ffffff;
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 24px 28px;
        margin: 12px 0 16px 0;
        line-height: 1.8;
        font-size: 0.95rem;
        box-shadow: var(--shadow);
    }
    .content-box h1 {
        font-size: 1.6rem;
        font-weight: 800;
        margin: 0 0 16px 0;
        color: var(--text) !important;
        border-bottom: 2px solid var(--primary-light);
        padding-bottom: 8px;
    }
    .content-box h2 {
        font-size: 1.3rem;
        font-weight: 700;
        margin: 20px 0 10px 0;
        color: var(--text) !important;
    }
    .content-box h3 {
        font-size: 1.1rem;
        font-weight: 600;
        margin: 16px 0 8px 0;
        color: var(--text) !important;
    }
    .content-box p { margin-bottom: 12px; color: var(--text) !important; }
    .content-box ul, .content-box ol {
        margin: 8px 0 12px 24px;
        color: var(--text) !important;
    }
    .content-box li { margin-bottom: 6px; color: var(--text) !important; }
    .content-box strong { color: var(--primary) !important; }
    .content-box blockquote {
        border-left: 4px solid var(--primary);
        padding-left: 16px;
        margin: 12px 0;
        color: var(--text-muted) !important;
        font-style: italic;
    }

    .hashtag {
        display: inline-block;
        background: var(--primary-light);
        color: var(--primary) !important;
        padding: 2px 12px;
        border-radius: 20px;
        font-size: 0.78rem;
        margin: 2px 4px 2px 0;
        font-weight: 500;
    }

    .cta-box {
        background: linear-gradient(135deg, #f0f7ff 0%, #ede9fe 100%);
        border-left: 4px solid var(--primary);
        padding: 14px 18px;
        border-radius: 8px;
        margin: 12px 0;
        font-weight: 600;
        color: var(--text) !important;
    }

    div[data-testid="stMetric"] {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 10px 12px;
        text-align: center;
    }
    div[data-testid="stMetric"] label {
        color: var(--text-muted) !important;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    div[data-testid="stMetric"] div {
        font-weight: 700;
        font-size: 1.15rem;
    }

    .prompt-box {
        background: #1a1a2e;
        border: 1px solid #2d2d44;
        border-radius: 12px;
        padding: 16px 18px;
        font-family: 'Courier New', monospace;
        font-size: 0.76rem;
        color: #a8e6cf !important;
        white-space: pre-wrap;
        max-height: 400px;
        overflow-y: auto;
        line-height: 1.6;
    }
    .prompt-box * { color: #a8e6cf !important; }

    .stButton>button {
        background: var(--grad) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.55rem 1.2rem !important;
        font-weight: 700 !important;
        transition: all 0.2s ease;
        box-shadow: 0 4px 14px rgba(109, 91, 208, 0.25);
        width: 100%;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(109, 91, 208, 0.35);
    }
    .stButton>button:active { transform: translateY(0); }
    .stButton>button:disabled { opacity: 0.5; transform: none; }

    .stDownloadButton>button {
        background: #ffffff !important;
        color: var(--primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        box-shadow: none !important;
    }
    .stDownloadButton>button:hover {
        background: var(--primary-light) !important;
        border-color: var(--primary) !important;
    }

    .welcome-box {
        text-align: center;
        padding: 32px 20px;
        background: var(--card);
        border-radius: 16px;
        border: 1px solid var(--border);
    }
    .welcome-box h2 { font-size: 1.3rem; margin-bottom: 8px; }
    .welcome-box p {
        color: var(--text-muted) !important;
        font-size: 0.95rem;
        max-width: 480px;
        margin: 0 auto;
    }
    .welcome-icon { font-size: 2.6rem; margin-bottom: 12px; }

    .tips-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 10px;
        margin-top: 14px;
    }
    .tip-card {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 12px 14px;
        text-align: center;
    }
    .tip-card .tip-icon { font-size: 1.3rem; margin-bottom: 4px; }
    .tip-card .tip-text {
        font-size: 0.78rem;
        color: var(--text-muted) !important;
        font-weight: 500;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #f5f5fa;
        border-radius: 12px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 6px 16px;
        font-weight: 600;
        color: var(--text-muted) !important;
    }
    .stTabs [aria-selected="true"] {
        background: #ffffff !important;
        color: var(--text) !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }

    [data-testid="stExpander"] {
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        background: #ffffff !important;
    }
    [data-testid="stExpander"] summary {
        color: var(--text) !important;
        font-weight: 600;
    }

    .model-warning {
        background: #fef3c7;
        border: 1px solid #f59e0b;
        border-radius: 8px;
        padding: 8px 12px;
        margin: 4px 0;
        font-size: 0.8rem;
        color: #92400e !important;
    }

    @media (max-width: 768px) {
        .hero { flex-direction: column; text-align: center; padding: 16px; }
        .hero-left { flex-direction: column; }
        .tips-grid { grid-template-columns: 1fr; }
        .content-box { padding: 16px; }
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ============================================================================
# SIDEBAR
# ============================================================================
with st.sidebar:
    st.markdown("""
    <div class="sidebar-header">
        <h2>✨ AI Content Studio</h2>
        <p class="subtitle">Multi-model content generation</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="nav-label">Navigation</div>', unsafe_allow_html=True)
    
    page_options = [
        "🚀 Generate Content",
        "⚖️ A/B Testing", 
        "🆚 Model Comparison",
        "📚 Prompt Library",
        "📊 Evaluation Dashboard"
    ]
    
    page = st.radio(
        "Page",
        page_options,
        index=0,
        label_visibility="collapsed",
        key="sidebar_nav"
    )

    st.markdown("""
    <div class="status-section">
        <div class="title">Model Status</div>
    """, unsafe_allow_html=True)
    
    status = llm_manager.status_report()
    for model_name, ok in status.items():
        if model_name == "GPT-4" and ok:
            dot_class = "status-warning"
            label = "⚠️ Quota Issue"
        else:
            dot_class = "status-on" if ok else "status-off"
            label = "Ready" if ok else "No API Key"
        
        st.markdown(
            f'<div class="status-item"><span class="status-dot {dot_class}"></span> {model_name} — {label}</div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

    total_gens = len(st.session_state.history)
    total_tokens = st.session_state.total_tokens
    
    st.markdown(f"""
    <div class="stats-section">
        <div class="stats-row">
            <span class="stats-label">📊 Generations</span>
            <span class="stats-value">{total_gens}</span>
        </div>
        <div class="stats-row">
            <span class="stats-label">🔢 Total Tokens</span>
            <span class="stats-value">{total_tokens:,}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not any(status.values()):
        st.info("⚠️ Add API keys to `.env` to activate models.")

# ============================================================================
# HERO HEADER
# ============================================================================
st.markdown("""
<div class="hero">
    <div class="hero-left">
        <div class="hero-icon">✨</div>
        <div>
            <h1>AI Content Generator</h1>
            <p>Advanced prompt engineering across GPT-4, Claude 3, Gemini Pro &amp; Llama 3</p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ============================================================================
# SHARED FUNCTIONS
# ============================================================================
def render_brief_inputs(key_prefix: str):
    c1, c2 = st.columns(2)
    with c1:
        content_type = st.selectbox("📝 Content Type", get_content_types(),
                                     key=f"{key_prefix}_content_type")
        business_name = st.text_input("🏢 Business Name", "Nova Coffee Co.", key=f"{key_prefix}_biz")
        industry = st.selectbox("🏭 Industry", ["Tech", "Fashion", "Food", "Health", "Education", "Other"],
                                 key=f"{key_prefix}_industry")
        target_audience = st.text_input("👥 Target Audience", "young urban professionals",
                                         key=f"{key_prefix}_audience")
    with c2:
        tone = st.selectbox("🎨 Tone", ["Professional", "Casual", "Humorous", "Inspirational"],
                             key=f"{key_prefix}_tone")
        language = st.selectbox("🌐 Language", ["English", "Urdu", "Spanish", "French", "Arabic"],
                                 key=f"{key_prefix}_lang")
        goal = st.text_input("🎯 Goal", "increase newsletter signups", key=f"{key_prefix}_goal")
        config = get_config(content_type)

    with st.expander("⚙️ Advanced Options"):
        a1, a2 = st.columns(2)
        with a1:
            word_limit = st.slider("📏 Word Limit", 20, 1500, config.default_word_limit, key=f"{key_prefix}_wl")
            include_cta = st.toggle("📢 Include CTA", value=config.supports_cta, key=f"{key_prefix}_cta")
        with a2:
            include_hashtags = st.toggle("#️⃣ Include Hashtags", value=config.supports_hashtags, key=f"{key_prefix}_ht")
            include_emojis = st.toggle("😊 Include Emojis", value=True, key=f"{key_prefix}_em")

    return dict(
        content_type=content_type, business_name=business_name, industry=industry,
        target_audience=target_audience, tone=tone, language=language, goal=goal,
        word_limit=word_limit, include_cta=include_cta,
        include_hashtags=include_hashtags, include_emojis=include_emojis,
    )


def render_model_params(key_prefix: str, multi: bool = False):
    all_models = list(llm_manager.status_report().keys())
    available_models = [m for m in all_models if llm_manager.is_available(m)]
    
    if not available_models:
        st.warning("⚠️ No models are configured. Please add API keys to .env file.")
    
    if multi:
        models = st.multiselect("🤖 Models to compare", all_models, 
                                 default=available_models[:2] if available_models else [],
                                 key=f"{key_prefix}_models")
    else:
        if "GPT-4" in all_models and llm_manager.is_available("GPT-4"):
            st.markdown('<div class="model-warning">⚠️ GPT-4 may have quota issues. Consider using another model.</div>', unsafe_allow_html=True)
        
        models = st.selectbox("🤖 Model", all_models, 
                               index=0 if all_models else -1,
                               key=f"{key_prefix}_model")
    
    c1, c2 = st.columns(2)
    with c1:
        temperature = st.slider("🌡️ Temperature", 0.0, 1.0, 0.7, 0.05, key=f"{key_prefix}_temp",
                                 help="Higher = more creative, lower = more focused")
    with c2:
        max_tokens = st.slider("📝 Max Tokens", 100, 4000, 1800, 50, key=f"{key_prefix}_maxtok",
                                 help="Reasoning models need ≥1500 for internal thinking")
        st.caption("💡 Reasoning models use part of this for internal thinking")
    
    return models, temperature, max_tokens


def render_content_with_formatting(content):
    """Render content with proper markdown formatting."""
    if not content:
        return
    
    if content.title:
        st.markdown(f"### {content.title}")
    
    if content.body:
        st.markdown(content.body)
    
    if content.hashtags:
        st.markdown("**#️⃣ Hashtags:** " + " ".join(f'<span class="hashtag">{h}</span>' for h in content.hashtags), unsafe_allow_html=True)
    
    if content.cta:
        st.markdown(f'<div class="cta-box">📢 {content.cta}</div>', unsafe_allow_html=True)


# ============================================================================
# PAGE: GENERATE CONTENT
# ============================================================================
if page == "🚀 Generate Content":
    left, right = st.columns([1, 1.15])

    with left:
        st.markdown("### 📋 Content Brief")
        brief = render_brief_inputs("gen")
        st.markdown("### 🤖 Model Settings")
        model_name, temperature, max_tokens = render_model_params("gen", multi=False)

        show_prompt = st.checkbox("🔍 Show engineered prompt", value=True)
        if show_prompt:
            try:
                prompt_preview = build_prompt(
                    content_type=brief["content_type"], business_name=brief["business_name"],
                    industry=brief["industry"], target_audience=brief["target_audience"],
                    tone=brief["tone"], language=brief["language"], goal=brief["goal"],
                    word_limit=brief["word_limit"], include_cta=brief["include_cta"],
                    include_hashtags=brief["include_hashtags"], include_emojis=brief["include_emojis"],
                )
                with st.expander("📄 View Engineered Prompt", expanded=False):
                    st.markdown(f'<div class="prompt-box">{prompt_preview}</div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Error building prompt: {str(e)}")

        generate_clicked = st.button("🚀 Generate Content", use_container_width=True, type="primary")

    with right:
        st.markdown("### 📄 Generated Content")
        
        if generate_clicked:
            if not llm_manager.is_available(model_name):
                st.error(f"❌ {model_name} has no valid API key. Check your .env file.")
            else:
                try:
                    with st.spinner(f"⏳ Generating with {model_name}..."):
                        response = generator.generate_content(
                            model_name=model_name, 
                            temperature=temperature,
                            max_tokens=max_tokens,
                            **brief
                        )
                    st.session_state.last_response = response

                    if response.success:
                        st.success("✅ Content generated successfully!")
                        st.session_state.history.append({
                            "model": response.model,
                            "quality_score": response.quality_score,
                            "content_type": brief["content_type"],
                            "timestamp": time.time(),
                            "tokens": response.input_tokens + response.output_tokens,
                        })
                        st.session_state.total_tokens += response.input_tokens + response.output_tokens
                    else:
                        st.error(f"❌ Generation failed: {response.error}")
                except Exception as e:
                    st.error(f"❌ An error occurred: {str(e)}")

        response = st.session_state.last_response
        if response and response.success:
            with st.container():
                render_content_with_formatting(response.content)

            display_metrics(response)

            flags = optimizer.detect_hallucination_flags(response.content.body)
            if flags:
                with st.expander("⚠️ Potential Hallucination Flags"):
                    for f in flags:
                        st.warning(f)

            d1, d2, d3 = st.columns(3)
            with d1:
                st.download_button("📥 Export JSON", export_json(response),
                                    file_name=f"content_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", 
                                    mime="application/json",
                                    use_container_width=True)
            with d2:
                st.download_button("📥 Export TXT", response.content.body,
                                    file_name=f"content_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt", 
                                    mime="text/plain",
                                    use_container_width=True)
            with d3:
                st.download_button("📥 Export Markdown", format_content(response.content),
                                    file_name=f"content_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md", 
                                    mime="text/markdown",
                                    use_container_width=True)
        elif not generate_clicked:
            st.markdown("""
            <div class="welcome-box">
                <div class="welcome-icon">🚀</div>
                <h2>Welcome to AI Content Studio</h2>
                <p>Fill in the content brief and click <strong>Generate Content</strong> to create engaging content with AI assistance.</p>
                <div class="tips-grid">
                    <div class="tip-card">
                        <div class="tip-icon">🎯</div>
                        <div class="tip-text">Be specific about your goals</div>
                    </div>
                    <div class="tip-card">
                        <div class="tip-icon">🎨</div>
                        <div class="tip-text">Choose the right tone</div>
                    </div>
                    <div class="tip-card">
                        <div class="tip-icon">⚙️</div>
                        <div class="tip-text">Use Advanced Options</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)


# ============================================================================
# PAGE: A/B TESTING
# ============================================================================
elif page == "⚖️ A/B Testing":
    st.markdown("### ⚖️ A/B Prompt Testing")
    st.caption("Generate two variants with different prompts/models and compare quality scores.")
    
    available_models = [m for m in llm_manager.status_report().keys() if llm_manager.is_available(m)]
    if available_models:
        st.info(f"✅ Available models: {', '.join(available_models)}")
    
    if "GPT-4" in available_models:
        st.warning("⚠️ **Note:** GPT-4 may have quota limitations. If you get a 429 error, try using a different model.")

    tab_a, tab_b = st.tabs(["📝 Variant A", "📝 Variant B"])
    with tab_a:
        st.markdown("#### Variant A Settings")
        brief_a = render_brief_inputs("ab_a")
        model_a, temp_a, maxtok_a = render_model_params("ab_a")
    with tab_b:
        st.markdown("#### Variant B Settings")
        brief_b = render_brief_inputs("ab_b")
        model_b, temp_b, maxtok_b = render_model_params("ab_b")

    if st.button("⚔️ Run A/B Test", use_container_width=True):
        st.session_state.ab_run_attempted = True
        
        model_a_available = llm_manager.is_available(model_a)
        model_b_available = llm_manager.is_available(model_b)
        
        errors = []
        if not model_a_available:
            errors.append(f"❌ {model_a} is not available (check API key)")
        if not model_b_available:
            errors.append(f"❌ {model_b} is not available (check API key)")
        
        if errors:
            for error in errors:
                st.error(error)
            st.session_state.ab_results = None
        else:
            st.session_state.ab_results = None
            
            with st.spinner("⏳ Generating both variants..."):
                res_a = generator.generate_content(
                    model_name=model_a, 
                    temperature=temp_a, 
                    max_tokens=maxtok_a, 
                    **brief_a
                )
                res_b = generator.generate_content(
                    model_name=model_b, 
                    temperature=temp_b, 
                    max_tokens=maxtok_b, 
                    **brief_b
                )

            st.session_state.ab_results = {
                "res_a": res_a,
                "res_b": res_b,
                "model_a": model_a,
                "model_b": model_b,
                "brief_a": brief_a,
                "brief_b": brief_b,
            }

    if st.session_state.ab_results:
        results = st.session_state.ab_results
        res_a = results["res_a"]
        res_b = results["res_b"]
        model_a = results["model_a"]
        model_b = results["model_b"]
        
        if res_a.success and res_b.success:
            ab_result = optimizer.run_ab_test(
                res_a.content.body, res_b.content.body,
                variant_a_label=f"A ({model_a})", variant_b_label=f"B ({model_b})",
            )
            
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"#### 📝 Variant A — {model_a}")
                with st.container(border=True):
                    render_content_with_formatting(res_a.content)
                st.metric("⭐ Quality Score", f"{ab_result.variant_a_score}/10")
                
            with c2:
                st.markdown(f"#### 📝 Variant B — {model_b}")
                with st.container(border=True):
                    render_content_with_formatting(res_b.content)
                st.metric("⭐ Quality Score", f"{ab_result.variant_b_score}/10")

            st.divider()
            if ab_result.variant_a_score > ab_result.variant_b_score:
                st.success(f"🏆 **Winner: Variant A ({model_a})** with {ab_result.variant_a_score}/10")
                st.balloons()
            elif ab_result.variant_b_score > ab_result.variant_a_score:
                st.success(f"🏆 **Winner: Variant B ({model_b})** with {ab_result.variant_b_score}/10")
                st.balloons()
            else:
                st.info("🤝 It's a tie! Both variants scored equally.")
                
            with st.expander("📄 View Full Content Comparison"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"### Variant A — {model_a}")
                    st.markdown(res_a.content.body)
                with c2:
                    st.markdown(f"### Variant B — {model_b}")
                    st.markdown(res_b.content.body)
                    
        else:
            st.error("❌ One or both generations failed.")
            
            if not res_a.success:
                st.error(f"**Variant A ({model_a}) failed:** {res_a.error}")
            if not res_b.success:
                st.error(f"**Variant B ({model_b}) failed:** {res_b.error}")
            
            if "GPT-4" in [model_a, model_b] and ("429" in str(res_a.error) or "429" in str(res_b.error)):
                st.info("💡 **Tip:** GPT-4 is hitting a quota limit. Try using a different model like Llama 3 or Claude 3.")


# ============================================================================
# PAGE: MODEL COMPARISON
# ============================================================================
elif page == "🆚 Model Comparison":
    st.markdown("### 🆚 Multi-Model Comparison")
    st.caption("Generate the same content across multiple models simultaneously.")

    brief = render_brief_inputs("cmp")
    models, temperature, max_tokens = render_model_params("cmp", multi=True)

    if st.button("🚀 Generate & Compare", use_container_width=True):
        available_selected = [m for m in models if llm_manager.is_available(m)]
        if not available_selected:
            st.error("❌ None of the selected models have valid API keys.")
        else:
            with st.spinner(f"⏳ Generating across {len(available_selected)} model(s)..."):
                results = generator.generate_multi_model(
                    models=available_selected, temperature=temperature, max_tokens=max_tokens, **brief
                )

            compare_outputs(results)

            if results:
                tabs = st.tabs(list(results.keys()))
                for tab, (model_name, res) in zip(tabs, results.items()):
                    with tab:
                        if res.success:
                            with st.container(border=True):
                                render_content_with_formatting(res.content)
                            display_metrics(res)
                        else:
                            st.error(f"❌ {res.error}")


# ============================================================================
# PAGE: PROMPT LIBRARY
# ============================================================================
elif page == "📚 Prompt Library":
    st.markdown("### 📚 Prompt Library")
    st.caption(f"{len(st.session_state.library)} pre-built, versioned prompt templates.")

    f1, f2, f3 = st.columns(3)
    with f1:
        filter_type = st.selectbox("📝 Content Type", ["All"] + get_content_types())
    with f2:
        filter_tone = st.selectbox("🎨 Tone", ["All", "Professional", "Casual", "Humorous", "Inspirational"])
    with f3:
        filter_industry = st.selectbox("🏭 Industry", ["All", "Tech", "Fashion", "Food", "Health", "Education"])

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
            f"({prompt['version']}) — ⭐ {prompt['performance_score']}/10"
        ):
            st.caption(f"Role: {prompt['role']} | Used {prompt['usage_count']} times")
            st.markdown(f'<div class="prompt-box">{prompt["prompt_template"]}</div>', unsafe_allow_html=True)
            if st.button("📥 Load into Generator", key=f"load_{prompt['id']}"):
                st.session_state["gen_content_type"] = prompt["content_type"]
                st.session_state["gen_tone"] = prompt["tone"]
                st.session_state["gen_industry"] = prompt["industry"]
                st.toast("✅ Loaded into Generate tab!", icon="✅")


# ============================================================================
# PAGE: EVALUATION DASHBOARD
# ============================================================================
elif page == "📊 Evaluation Dashboard":
    st.markdown("### 📊 Evaluation Dashboard")
    st.caption("Track your content generation performance and quality metrics.")

    history = st.session_state.history
    if not history:
        st.info("💡 No generations yet. Generate some content to see analytics.")
    else:
        df = pd.DataFrame(history)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("📊 Total Generations", len(df))
        m2.metric("⭐ Avg Quality Score", round(df["quality_score"].mean(), 2) if not df.empty else 0)
        m3.metric("🤖 Models Used", df["model"].nunique() if not df.empty else 0)
        m4.metric("🔢 Total Tokens", f"{st.session_state.total_tokens:,}")

        if not df.empty:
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
                marker=dict(size=8),
            ))
            fig3.update_layout(
                title="Quality Score Trend Over Session",
                template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Generation #",
                yaxis_title="Quality Score",
            )
            st.plotly_chart(fig3, use_container_width=True)

            st.markdown("#### 📋 Generation History")
            st.dataframe(df, use_container_width=True, hide_index=True)