# utils.py - Updated
"""
utils.py
--------
Shared helper functions used across app.py.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

import streamlit as st


def calculate_word_count(text: str) -> int:
    return len(text.split()) if text else 0


def estimate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
    from llm_manager import LLMManager
    return LLMManager().estimate_cost(model_name, input_tokens, output_tokens)


def generate_hashtags(topic: str, industry: str, count: int = 6) -> list[str]:
    """Simple deterministic hashtag generator."""
    base_words = re.findall(r"[A-Za-z]+", f"{topic} {industry}")
    tags = [f"#{w.capitalize()}" for w in base_words if len(w) > 2]
    generic = ["#Marketing", "#Growth", "#SmallBusiness", "#Branding", "#ContentMarketing"]
    combined = list(dict.fromkeys(tags + generic))
    return combined[:count]


def format_content(content) -> str:
    """Render a GeneratedContent as markdown."""
    parts = []
    if getattr(content, "title", None):
        parts.append(f"### {content.title}")
    if getattr(content, "body", None):
        parts.append(content.body)
    if getattr(content, "hashtags", None):
        parts.append(" ".join(content.hashtags))
    if getattr(content, "cta", None):
        parts.append(f"\n**📢 CTA:** {content.cta}")
    return "\n\n".join(parts)


def export_json(response) -> str:
    """Serialize a ContentGenerationResponse to JSON."""
    payload = {
        "success": response.success,
        "model": response.model,
        "content": response.content.model_dump() if response.content else None,
        "quality_score": response.quality_score,
        "input_tokens": response.input_tokens,
        "output_tokens": response.output_tokens,
        "estimated_cost": response.estimated_cost,
        "latency_seconds": response.latency_seconds,
        "generated_at": datetime.now().isoformat(),
    }
    return json.dumps(payload, indent=2)


def display_metrics(response) -> None:
    """Render a 4-card metric row."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("✨ Quality Score", f"{response.quality_score}/10")
    with col2:
        st.metric("📝 Word Count", response.content.word_count if response.content else 0)
    with col3:
        st.metric("⚡ Generation", f"{response.generation_time}s")
    with col4:
        st.metric("💰 Est. Cost", f"${response.estimated_cost:.5f}")


def compare_outputs(results: dict) -> None:
    """Render a comparison table for multi-model results."""
    import pandas as pd

    rows = []
    for model_name, res in results.items():
        rows.append({
            "🤖 Model": model_name,
            "✅ Success": "✅" if res.success else "❌",
            "⭐ Quality": res.quality_score if res.success else "-",
            "📝 Words": res.content.word_count if (res.success and res.content) else "-",
            "⏱️ Latency": res.latency_seconds,
            "💰 Cost": f"${res.estimated_cost:.5f}" if res.success else "-",
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)