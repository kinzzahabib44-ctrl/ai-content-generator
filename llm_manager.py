"""
llm_manager.py
--------------
Centralizes access to all four supported LLM providers:
    - OpenAI        (GPT-4 / GPT-4o)      via langchain-openai
    - Anthropic     (Claude 3 / 3.5)      via langchain-anthropic
    - Google        (Gemini Pro)          via langchain-google-genai
    - Groq          (Llama 3)             via langchain-groq

Responsibilities:
  * API key validation / availability checks
  * Building a LangChain chat model instance per provider
  * Basic exponential-backoff retry wrapper
  * Rough token + cost estimation per call
"""

from __future__ import annotations

import os
import time
import logging
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("llm_manager")


# ---------------------------------------------------------------------------
# Pricing table ($ per 1K tokens) — approximate, for cost-estimation display
# ---------------------------------------------------------------------------
PRICING = {
    "GPT-4":      {"input": 0.03,   "output": 0.06,   "provider": "openai"},
    "Claude 3":   {"input": 0.015,  "output": 0.075,  "provider": "anthropic"},
    "Gemini Pro": {"input": 0.0005, "output": 0.0015, "provider": "google"},
    "Llama 3":    {"input": 0.0005, "output": 0.0008, "provider": "groq"},
}

MODEL_IDS = {
    "GPT-4": "gpt-4o",
    "Claude 3": "claude-3-5-sonnet-20241022",
    "Gemini Pro": "gemini-1.5-pro",
    "Llama 3": "llama3-70b-8192",
}

ENV_KEYS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google": "GOOGLE_API_KEY",
    "groq": "GROQ_API_KEY",
}


@dataclass
class GenerationResult:
    success: bool
    text: str = ""
    error: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.0
    latency_seconds: float = 0.0
    model: str = ""


class LLMManager:
    """Unified interface across all supported LLM providers."""

    def __init__(self):
        self._availability = self._check_availability()

    # -- Availability -----------------------------------------------------
    def _check_availability(self) -> dict:
        status = {}
        for model_name, meta in PRICING.items():
            key_name = ENV_KEYS[meta["provider"]]
            key_val = os.getenv(key_name, "")
            is_placeholder = (not key_val) or key_val.startswith("sk-your") or "your-" in key_val
            status[model_name] = bool(key_val) and not is_placeholder
        return status

    def available_models(self) -> list[str]:
        return [m for m, ok in self._availability.items() if ok]

    def is_available(self, model_name: str) -> bool:
        return self._availability.get(model_name, False)

    def status_report(self) -> dict:
        """Returns a dict {model_name: bool} for the sidebar status indicators."""
        return dict(self._availability)

    # -- Model construction -------------------------------------------------
    def _build_chat_model(self, model_name: str, temperature: float, max_tokens: int):
        provider = PRICING[model_name]["provider"]
        model_id = MODEL_IDS[model_name]

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model_id, temperature=temperature, max_tokens=max_tokens)
        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model_id, temperature=temperature, max_tokens=max_tokens)
        elif provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(model=model_id, temperature=temperature, max_output_tokens=max_tokens)
        elif provider == "groq":
            from langchain_groq import ChatGroq
            return ChatGroq(model=model_id, temperature=temperature, max_tokens=max_tokens)
        else:
            raise ValueError(f"Unknown provider for model {model_name}")

    # -- Cost estimation ------------------------------------------------
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Cheap heuristic token estimate (~4 chars/token) to avoid a hard
        tiktoken dependency for non-OpenAI providers."""
        return max(1, len(text) // 4)

    def estimate_cost(self, model_name: str, input_tokens: int, output_tokens: int) -> float:
        rate = PRICING[model_name]
        return round((input_tokens / 1000) * rate["input"] + (output_tokens / 1000) * rate["output"], 5)

    # -- Generation with retry / backoff ------------------------------------
    def generate(
        self,
        model_name: str,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 800,
        max_retries: int = 3,
    ) -> GenerationResult:
        if not self.is_available(model_name):
            return GenerationResult(
                success=False,
                error=f"'{model_name}' is not configured. Add its API key to your .env file.",
                model=model_name,
            )

        input_tokens = self.estimate_tokens(prompt)
        attempt = 0
        backoff = 1.5
        start = time.time()

        while attempt < max_retries:
            try:
                llm = self._build_chat_model(model_name, temperature, max_tokens)
                response = llm.invoke(prompt)
                text = response.content if hasattr(response, "content") else str(response)
                output_tokens = self.estimate_tokens(text)
                latency = round(time.time() - start, 2)
                cost = self.estimate_cost(model_name, input_tokens, output_tokens)
                return GenerationResult(
                    success=True,
                    text=text,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    estimated_cost=cost,
                    latency_seconds=latency,
                    model=model_name,
                )
            except Exception as exc:  # noqa: BLE001 - surfaced to the UI
                attempt += 1
                logger.warning("Generation attempt %s/%s failed for %s: %s",
                                attempt, max_retries, model_name, exc)
                if attempt >= max_retries:
                    return GenerationResult(
                        success=False,
                        error=f"{model_name} failed after {max_retries} attempts: {exc}",
                        model=model_name,
                        latency_seconds=round(time.time() - start, 2),
                    )
                time.sleep(backoff ** attempt)  # exponential backoff

        return GenerationResult(success=False, error="Unknown failure", model=model_name)
