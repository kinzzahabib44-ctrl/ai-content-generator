"""
utils.py
--------
Shared helper functions used across app.py: metric display helpers,
formatting, export, word-count, cost estimation, hashtag generation.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

import streamlit as st


# ---------------------------------------------------------------------------
def calculate_word_count(text: str) -> int:
    return len(text.split()) if text else 0


# ---------------------------------------------------------------------------
def estimate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
    from llm_manager import LLMManager
    return LLMManager().estimate_cost(model_name, input_tokens, output_tokens)


# ---------------------------------------------------------------------------
def generate_hashtags(topic: str, industry: str, count: int = 6) -> list[str]:
    """Simple deterministic hashtag generator used as a fallback / preview
    when the model output doesn't include hashtags."""
    base_words = re.findall(r"[A-Za-z]+", f"{topic} {industry}")
    tags = [f"#{w.capitalize()}" for w in base_words if len(w) > 2]
    generic = ["#Marketing", "#Growth", "#SmallBusiness", "#Branding", "#ContentMarketing"]
    combined = list(dict.fromkeys(tags + generic))
    return combined[:count]


# ---------------------------------------------------------------------------
def format_content(content) -> str:
    """Render a GeneratedContent pydantic object as nicely formatted markdown."""
    parts = []
    if getattr(content, "title", None):
        parts.append(f"### {content.title}")
    if getattr(content, "body", None):
        parts.append(content.body)
    if getattr(content, "hashtags", None):
        parts.append(" ".join(content.hashtags))
    if getattr(content, "cta", None):
        parts.append(f"\n**CTA:** {content.cta}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
def export_json(response) -> str:
    """Serialize a ContentGenerationResponse into a downloadable JSON string."""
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


# ---------------------------------------------------------------------------
def display_metrics(response) -> None:
    """Render a 4-card metric row for a single generation result."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("✨ Quality Score", f"{response.quality_score}/10")
    col2.metric("📝 Word Count", response.content.word_count if response.content else 0)
    col3.metric("⚡ Generation Time", f"{response.generation_time}s")
    col4.metric("💰 Est. Cost", f"${response.estimated_cost}")


# ---------------------------------------------------------------------------
def compare_outputs(results: dict) -> None:
    """Render a side-by-side comparison table for multi-model results."""
    import pandas as pd

    rows = []
    for model_name, res in results.items():
        rows.append({
            "Model": model_name,
            "Success": "✅" if res.success else "❌",
            "Quality Score": res.quality_score if res.success else "-",
            "Word Count": res.content.word_count if (res.success and res.content) else "-",
            "Latency (s)": res.latency_seconds,
            "Est. Cost ($)": res.estimated_cost,
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
