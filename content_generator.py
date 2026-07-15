"""
content_generator.py
---------------------
The ContentGenerator class ties together prompt_templates.py (prompt
construction) and llm_manager.py (LLM execution), parses the model's
JSON output into a Pydantic schema, and returns a clean result object
the Streamlit UI can render directly.
"""

from __future__ import annotations

import json
import re
import time
import logging
from typing import Optional

from pydantic import BaseModel, Field, ValidationError

from prompt_templates import build_prompt, get_config
from llm_manager import LLMManager, GenerationResult

logger = logging.getLogger("content_generator")


class GeneratedContent(BaseModel):
    """Structured output schema every generation is coerced into."""
    title: str = Field(default="")
    body: str = Field(default="")
    hashtags: list[str] = Field(default_factory=list)
    cta: str = Field(default="")
    word_count: int = Field(default=0)


class ContentGenerationResponse(BaseModel):
    success: bool
    content: Optional[GeneratedContent] = None
    raw_text: str = ""
    error: Optional[str] = None
    prompt_used: str = ""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.0
    latency_seconds: float = 0.0
    quality_score: float = 0.0
    generation_time: float = 0.0


class ContentGenerator:
    """High-level orchestrator: prompt construction -> LLM call -> parsing."""

    def __init__(self, llm_manager: Optional[LLMManager] = None):
        self.llm_manager = llm_manager or LLMManager()

    # ------------------------------------------------------------------
    def _extract_json(self, text: str) -> dict:
        """Best-effort extraction of a JSON object from raw model output,
        tolerant of stray markdown fences, <think> reasoning blocks (common
        on newer reasoning models like gpt-oss), or leading/trailing commentary."""
        cleaned = (text or "").strip()

        # Strip <think>...</think> / <reasoning>...</reasoning> blocks some
        # reasoning models prepend before the actual answer.
        cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL | re.IGNORECASE).strip()
        cleaned = re.sub(r"<reasoning>.*?</reasoning>", "", cleaned, flags=re.DOTALL | re.IGNORECASE).strip()

        # Strip markdown code fences (```json ... ``` or ``` ... ```)
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.MULTILINE).strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        # Fallback: grab the LAST {...} block (reasoning models often print
        # partial JSON-looking scratch text before the real answer)
        matches = re.findall(r"\{.*\}", cleaned, re.DOTALL)
        for candidate in reversed(matches):
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

        # Last resort: treat the whole thing as the body
        return {"title": "", "body": cleaned, "hashtags": [], "cta": "", "word_count": len(cleaned.split())}

    # ------------------------------------------------------------------
    def generate_content(
        self,
        content_type: str,
        business_name: str,
        industry: str,
        target_audience: str,
        tone: str,
        language: str,
        goal: str,
        model_name: str,
        temperature: float = 0.7,
        max_tokens: int = 800,
        word_limit: int = 300,
        include_cta: bool = True,
        include_hashtags: bool = True,
        include_emojis: bool = True,
    ) -> ContentGenerationResponse:
        start = time.time()

        prompt = build_prompt(
            content_type=content_type,
            business_name=business_name,
            industry=industry,
            target_audience=target_audience,
            tone=tone,
            language=language,
            goal=goal,
            word_limit=word_limit,
            include_cta=include_cta,
            include_hashtags=include_hashtags,
            include_emojis=include_emojis,
        )

        result: GenerationResult = self.llm_manager.generate(
            model_name=model_name,
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        generation_time = round(time.time() - start, 2)

        if not result.success:
            return ContentGenerationResponse(
                success=False,
                error=result.error,
                prompt_used=prompt,
                model=model_name,
                generation_time=generation_time,
            )

        parsed_dict = self._extract_json(result.text)
        try:
            content = GeneratedContent(**parsed_dict)
        except ValidationError as exc:
            logger.warning("Schema validation failed, falling back to raw text: %s", exc)
            content = GeneratedContent(body=result.text, word_count=len(result.text.split()))

        if not content.word_count:
            content.word_count = len(content.body.split())

        if not content.body.strip():
            return ContentGenerationResponse(
                success=False,
                error=(
                    f"{model_name} returned an empty response. Try increasing Max Tokens "
                    f"(current output was likely cut off), or try again — this can also "
                    f"happen occasionally with reasoning models."
                ),
                prompt_used=prompt,
                model=model_name,
                raw_text=result.text,
                generation_time=generation_time,
            )

        # Local import to avoid a circular import at module load time
        from prompt_optimizer import PromptOptimizer
        quality_score = PromptOptimizer().score_quality(content.body, target_audience, tone)

        return ContentGenerationResponse(
            success=True,
            content=content,
            raw_text=result.text,
            prompt_used=prompt,
            model=model_name,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            estimated_cost=result.estimated_cost,
            latency_seconds=result.latency_seconds,
            quality_score=quality_score,
            generation_time=generation_time,
        )

    # ------------------------------------------------------------------
    def generate_multi_model(
        self,
        content_type: str,
        business_name: str,
        industry: str,
        target_audience: str,
        tone: str,
        language: str,
        goal: str,
        models: list[str],
        temperature: float = 0.7,
        max_tokens: int = 800,
        word_limit: int = 300,
        include_cta: bool = True,
        include_hashtags: bool = True,
        include_emojis: bool = True,
    ) -> dict[str, ContentGenerationResponse]:
        """Run the same brief across multiple models for side-by-side comparison."""
        results = {}
        for model_name in models:
            results[model_name] = self.generate_content(
                content_type=content_type,
                business_name=business_name,
                industry=industry,
                target_audience=target_audience,
                tone=tone,
                language=language,
                goal=goal,
                model_name=model_name,
                temperature=temperature,
                max_tokens=max_tokens,
                word_limit=word_limit,
                include_cta=include_cta,
                include_hashtags=include_hashtags,
                include_emojis=include_emojis,
            )
        return results
