# prompt_templates.py - Complete Fixed Version (No Circular Import)
"""
prompt_templates.py
--------------------
Pre-built, professional prompt-engineering templates for every content
type supported by the AI Content Generator.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict


@dataclass
class ContentTypeConfig:
    """Metadata describing a content type + its default generation params."""
    display_name: str
    role: str
    default_word_limit: int
    supports_hashtags: bool
    supports_cta: bool
    icon: str


CONTENT_TYPE_CONFIGS: Dict[str, ContentTypeConfig] = {
    "Blog Post": ContentTypeConfig("Blog Post", "Senior SEO Content Strategist", 800, False, True, "📝"),
    "Instagram Caption": ContentTypeConfig("Instagram Caption", "Social Media Copywriter", 150, True, True, "📸"),
    "Facebook Ad": ContentTypeConfig("Facebook Ad", "Performance Marketing Copywriter", 90, False, True, "📣"),
    "LinkedIn Post": ContentTypeConfig("LinkedIn Post", "B2B Thought Leadership Writer", 200, True, True, "💼"),
    "Product Description": ContentTypeConfig("Product Description", "Senior E-commerce Copywriter", 150, False, True, "🛍️"),
    "Email Newsletter": ContentTypeConfig("Email Newsletter", "Email Marketing Specialist", 300, False, True, "✉️"),
    "YouTube Script": ContentTypeConfig("YouTube Script", "Video Scriptwriter", 500, False, True, "🎬"),
    "Tweet": ContentTypeConfig("Tweet", "Social Media Manager", 40, True, False, "🐦"),
}


# ---------------------------------------------------------------------------
# Base system prompt
# ---------------------------------------------------------------------------
_SYSTEM_PREFIX = (
    "You are a {role} with over 10 years of experience crafting high-converting "
    "content for the {industry} industry. You write with precision, follow every "
    "constraint exactly, and never pad your output with filler."
)

# ---------------------------------------------------------------------------
# Few-shot examples with proper formatting
# ---------------------------------------------------------------------------
_FEW_SHOT_EXAMPLES = {
    "Blog Post": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "# Main Headline (H1 - Catchy and SEO-friendly)\n\n"
        "## Introduction (H2 - Hook the reader)\n"
        "Compelling opening paragraph that addresses the reader's pain point...\n\n"
        "## Section 1: The Problem (H2 - Identify the challenge)\n"
        "Detailed explanation of the problem with supporting points...\n\n"
        "## Section 2: The Solution (H2 - Present your solution)\n"
        "- Benefit 1: Clear explanation\n"
        "- Benefit 2: Clear explanation\n"
        "- Benefit 3: Clear explanation\n\n"
        "## Section 3: Why Choose Us (H2 - Differentiate)\n"
        "Key differentiators and unique value proposition...\n\n"
        "## Conclusion (H2 - Call to action)\n"
        "Summary and clear next step for the reader."
    ),
    "Instagram Caption": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "🚀 Hook: Attention-grabbing first line\n\n"
        "Body paragraph with value and engagement...\n\n"
        "👉 Call to action\n\n"
        "Hashtags: #hashtag1 #hashtag2 #hashtag3"
    ),
    "Facebook Ad": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "Headline: Short, punchy headline (under 40 chars)\n\n"
        "Primary Text:\n"
        "- Pain point identification\n"
        "- Solution introduction\n"
        "- Key benefit statement\n\n"
        "CTA: Clear action button text"
    ),
    "LinkedIn Post": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "💡 Bold Statement or Question\n\n"
        "Professional insight with data or experience...\n\n"
        "Key takeaway for industry professionals...\n\n"
        "💬 Discussion question to encourage engagement"
    ),
    "Product Description": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "Product Name: [Product Name]\n\n"
        "✨ The Hook: Benefit-driven opening\n\n"
        "Key Features:\n"
        "• Feature 1: Benefit explanation\n"
        "• Feature 2: Benefit explanation\n"
        "• Feature 3: Benefit explanation\n\n"
        "Technical Specifications:\n"
        "- Spec 1: Value\n"
        "- Spec 2: Value\n\n"
        "🛒 Call to Action"
    ),
    "Email Newsletter": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "Subject: Catchy subject line\n\n"
        "Hi [Name],\n\n"
        "Warm opening paragraph...\n\n"
        "Main value/content section...\n\n"
        "Call to action...\n\n"
        "Best regards,\n"
        "[Your Name/Company]"
    ),
    "YouTube Script": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "🎬 HOOK (0:00-0:15)\n"
        "Opening hook to grab attention...\n\n"
        "📝 MAIN CONTENT\n"
        "0:15-1:00 - Section 1: Introduction\n"
        "Script content...\n\n"
        "1:00-2:30 - Section 2: Main point\n"
        "Script content...\n\n"
        "🎯 OUTRO (End)\n"
        "Call to action and subscribe prompt"
    ),
    "Tweet": (
        "EXAMPLE OUTPUT FORMAT:\n"
        "Punchy, engaging hook (under 280 chars)\n\n"
        "Hashtags: #hashtag1 #hashtag2"
    ),
}

# ---------------------------------------------------------------------------
# Chain-of-thought reasoning steps
# ---------------------------------------------------------------------------
_COT_STEPS = {
    "Blog Post": [
        "Identify the primary search intent for {target_audience}.",
        "Create a compelling H1 headline with SEO keywords.",
        "Structure with clear H2 subheadings that build logical flow.",
        "Write introduction that hooks the reader immediately.",
        "Develop body paragraphs with clear benefits and value.",
        "Add bullet points or numbered lists for scannability.",
        "Write conclusion with strong call to action for {goal}.",
    ],
    "Instagram Caption": [
        "Create a scroll-stopping first line hook.",
        "Write engaging body text in a {tone} tone.",
        "Add relevant emojis for visual appeal.",
        "Include clear call to action for {goal}.",
        "Add relevant hashtags for discovery.",
    ],
    "Facebook Ad": [
        "Identify the strongest pain point for {target_audience}.",
        "Write compelling headline under 40 characters.",
        "Create primary text that agitates problem and presents solution.",
        "Add clear, action-oriented CTA for {goal}.",
    ],
    "LinkedIn Post": [
        "Open with contrarian or bold statement.",
        "Share specific insight or data point.",
        "Connect insight to {industry} industry context.",
        "End with discussion question for engagement.",
    ],
    "Product Description": [
        "Start with benefit-driven hook.",
        "List top 3 features with clear benefits.",
        "Add technical specifications.",
        "End with strong CTA for {goal}.",
    ],
    "Email Newsletter": [
        "Write curiosity-driven subject line.",
        "Open with warm, personalized greeting.",
        "Deliver core value proposition.",
        "Include clear CTA for {goal}.",
        "Add professional signature.",
    ],
    "YouTube Script": [
        "Write attention-grabbing hook (first 15s).",
        "Structure main content with timestamps.",
        "Include one relatable story or example.",
        "Write outro with subscribe CTA for {goal}.",
    ],
    "Tweet": [
        "Identify sharp insight or hook.",
        "Compress into under 280 characters.",
        "Add 1-3 relevant hashtags.",
    ],
}


def build_prompt(
    content_type: str,
    business_name: str,
    industry: str,
    target_audience: str,
    tone: str,
    language: str,
    goal: str,
    word_limit: int,
    include_cta: bool,
    include_hashtags: bool,
    include_emojis: bool,
) -> str:
    """
    Construct the final prompt sent to the LLM with proper formatting instructions.
    """
    config = CONTENT_TYPE_CONFIGS.get(content_type)
    if config is None:
        raise ValueError(f"Unknown content type: {content_type}")

    system_prefix = _SYSTEM_PREFIX.format(role=config.role, industry=industry)
    few_shot = _FEW_SHOT_EXAMPLES.get(content_type, "")

    cot_steps = _COT_STEPS.get(content_type, [])
    cot_text = "\n".join(
        f"{i+1}. " + step.format(
            target_audience=target_audience, goal=goal, tone=tone, industry=industry
        )
        for i, step in enumerate(cot_steps)
    )

    prompt = f"""{system_prefix}

TASK
Write a {content_type} for the business "{business_name}".

CONTEXT
- Industry: {industry}
- Target Audience: {target_audience}
- Tone: {tone}
- Language: {language}
- Goal: {goal}

CONSTRAINTS
- Word limit: approximately {word_limit} words (do not exceed by more than 10%)
- Include a call-to-action: {"Yes" if include_cta else "No"}
- Include hashtags: {"Yes" if include_hashtags else "No"}
- Include emojis: {"Yes" if include_emojis else "No"}
- Language: write entirely in {language}

FORMATTING REQUIREMENTS (VERY IMPORTANT):
1. Use proper markdown formatting:
   - Use # for main headlines (H1)
   - Use ## for section headings (H2)
   - Use ### for sub-sections (H3)
   - Use bullet points (* or -) for lists
   - Use numbered lists (1., 2., 3.) for steps
   - Use **bold** for emphasis
   - Use *italic* for subtle emphasis

2. Structure your content clearly:
   - Start with a compelling headline (#)
   - Use sections with clear headings (##)
   - Break up text with bullet points for readability
   - End with a strong conclusion and call to action

3. Make it scannable:
   - Use short paragraphs (2-3 sentences max)
   - Use bullet points for key benefits
   - Use numbered lists for steps/processes

{few_shot}

CHAIN OF THOUGHT (internal reasoning)
{cot_text}

OUTPUT FORMAT
Return ONLY valid JSON (no markdown fences, no commentary) with this exact schema:
{{
  "title": "<the main headline/title for your content>",
  "body": "<the FULL content with proper markdown formatting including #, ##, bullet points, etc.>",
  "hashtags": ["<hashtag1>", "<hashtag2>"],
  "cta": "<the call to action text>",
  "word_count": <integer word count of body>
}}

IMPORTANT: Your body MUST use proper markdown formatting with #, ##, bullet points, and numbered lists for scannability. Make it look professional and well-structured.

Your entire response must start with {{ and end with }} — nothing before or after.
"""
    return prompt.strip()


def get_content_types() -> list[str]:
    return list(CONTENT_TYPE_CONFIGS.keys())


def get_config(content_type: str) -> ContentTypeConfig:
    return CONTENT_TYPE_CONFIGS[content_type]