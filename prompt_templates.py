"""
prompt_templates.py
--------------------
Pre-built, professional prompt-engineering templates for every content
type supported by the AI Content Generator.

Each template demonstrates:
  1. Role-based prompting      -> "You are a Senior ..."
  2. Explicit constraints       -> word limits, tone, structure
  3. Few-shot examples          -> one worked example embedded
  4. Chain-of-thought reasoning -> numbered internal reasoning steps
  5. Structured output          -> the model is told to return JSON

Templates are plain Python format-strings (using `.format(**kwargs)`),
which keeps them dependency-free and easy to inspect/print in the UI.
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
# Base system prompt shared across all content types (role injected per-type)
# ---------------------------------------------------------------------------
_SYSTEM_PREFIX = (
    "You are a {role} with over 10 years of experience crafting high-converting "
    "content for the {industry} industry. You write with precision, follow every "
    "constraint exactly, and never pad your output with filler."
)

# ---------------------------------------------------------------------------
# Few-shot examples (one compact worked example per content type)
# ---------------------------------------------------------------------------
_FEW_SHOT_EXAMPLES = {
    "Blog Post": (
        "EXAMPLE\nInput: EcoBrew, sustainable coffee brand, audience: eco-conscious millennials, "
        "goal: drive newsletter signups\n"
        "Output (trimmed): H1: 'Why Your Morning Coffee Habit Could Save the Planet' -> "
        "3 H2 sections (The Problem, The Solution, EcoBrew's Approach) -> CTA to join the newsletter."
    ),
    "Instagram Caption": (
        "EXAMPLE\nInput: GlowSkin, skincare brand, audience: Gen Z, goal: drive product page visits\n"
        "Output: 'Your skin called. It wants this. ✨ Meet the serum that's about to become your "
        "3am scroll obsession. 🧴💧 #SkincareRoutine #GlowUp #CleanBeauty' -> link in bio CTA."
    ),
    "Facebook Ad": (
        "EXAMPLE\nInput: FitTrack, fitness app, audience: busy professionals, goal: app downloads\n"
        "Output: Headline: 'Your Gym, In Your Pocket' | Primary text: 3-line value prop | "
        "CTA button: 'Download Now'."
    ),
    "LinkedIn Post": (
        "EXAMPLE\nInput: DataForge, B2B SaaS, audience: CTOs, goal: book demos\n"
        "Output: Opens with 'Most engineering teams waste 30% of sprint time on X.' -> insight -> "
        "'What's your team doing about it?' discussion prompt."
    ),
    "Product Description": (
        "EXAMPLE\nInput: TrailPro Boots, outdoor gear, audience: hikers, goal: increase conversions\n"
        "Output: 'Built for the trail, not the sidewalk.' -> 3 feature/benefit bullets -> spec table."
    ),
    "Email Newsletter": (
        "EXAMPLE\nInput: BrewCraft, coffee subscription, audience: existing subscribers, goal: upsell\n"
        "Output: Subject: 'Your next bag just got an upgrade ☕' -> warm opener -> upsell offer -> signature."
    ),
    "YouTube Script": (
        "EXAMPLE\nInput: CodeCamp, online course, audience: aspiring developers, goal: course signups\n"
        "Output: Hook (0:00-0:15): 'I went from zero to hired in 6 months. Here's exactly how.' -> "
        "3 main sections with timestamps -> outro CTA to enroll."
    ),
    "Tweet": (
        "EXAMPLE\nInput: LaunchPad, startup tool, audience: founders, goal: waitlist signups\n"
        "Output: 'Building a startup shouldn't feel like assembling IKEA furniture without the manual. "
        "We fixed that. Join the waitlist 👇 #buildinpublic #startups'"
    ),
}

# ---------------------------------------------------------------------------
# Chain-of-thought reasoning steps (content-type specific)
# ---------------------------------------------------------------------------
_COT_STEPS = {
    "Blog Post": [
        "Identify the primary search intent and target keyword for {target_audience}.",
        "Draft an H1 that includes the core keyword and a benefit.",
        "Outline 3-5 H2 sections that logically build toward the goal: {goal}.",
        "Write a conclusion that reinforces the value prop and inserts the CTA.",
    ],
    "Instagram Caption": [
        "Choose a hook for the first line that stops the scroll for {target_audience}.",
        "Write 2-3 lines of value/story in a {tone} tone.",
        "Select hashtags relevant to the {industry} niche.",
        "End with a CTA aligned to {goal}.",
    ],
    "Facebook Ad": [
        "Identify the single strongest pain point for {target_audience}.",
        "Write a headline under 40 characters that names the outcome.",
        "Write primary text that agitates the pain point and presents the solution.",
        "Close with a direct CTA aligned to {goal}.",
    ],
    "LinkedIn Post": [
        "Open with a contrarian or bold statement relevant to {target_audience}.",
        "Share one concrete insight, data point, or lesson.",
        "Tie the insight back to the {industry} industry.",
        "End with a question that invites comments, supporting {goal}.",
    ],
    "Product Description": [
        "List the top 3 features that matter most to {target_audience}.",
        "Translate each feature into a tangible benefit.",
        "Add technical specifications where relevant.",
        "Close with a CTA driving {goal}.",
    ],
    "Email Newsletter": [
        "Write a subject line under 60 characters with curiosity or benefit.",
        "Open with a warm, personal greeting in a {tone} tone.",
        "Deliver the core value/offer relevant to {goal}.",
        "Close with a signature block and clear CTA.",
    ],
    "YouTube Script": [
        "Write a 15-second hook that promises a specific outcome.",
        "Outline the main content in 2-4 timestamped sections.",
        "Weave in one story or example relevant to {industry}.",
        "Write an outro that drives {goal} and asks for subscribe/like.",
    ],
    "Tweet": [
        "Identify the single sharpest insight or hook for {target_audience}.",
        "Compress it into under 280 characters.",
        "Add 1-3 trending, relevant hashtags.",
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
    Construct the final prompt sent to the LLM, combining:
    role-based system framing + constraints + few-shot example + CoT steps
    + a structured JSON output instruction.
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

{few_shot}

CHAIN OF THOUGHT (internal reasoning before writing — do not output these steps)
{cot_text}

OUTPUT FORMAT
Return ONLY valid JSON (no markdown fences, no commentary) with this exact schema:
{{
  "title": "<a short title/headline for the content>",
  "body": "<the full generated content>",
  "hashtags": ["<hashtag1>", "<hashtag2>"],
  "cta": "<the call to action text, or empty string if not applicable>",
  "word_count": <integer word count of body>
}}
"""
    return prompt.strip()


def get_content_types() -> list[str]:
    return list(CONTENT_TYPE_CONFIGS.keys())


def get_config(content_type: str) -> ContentTypeConfig:
    return CONTENT_TYPE_CONFIGS[content_type]
