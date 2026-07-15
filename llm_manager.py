# llm_manager.py - Fixed with correct model names and better error handling
"""
llm_manager.py
--------------
Centralizes access to all four supported LLM providers.
"""

from __future__ import annotations

import os
import time
import logging
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("llm_manager")


# ---------------------------------------------------------------------------
# Pricing table ($ per 1K tokens) — approximate
# ---------------------------------------------------------------------------
PRICING = {
    "GPT-4":      {"input": 0.03,   "output": 0.06,   "provider": "openai"},
    "Claude 3":   {"input": 0.015,  "output": 0.075,  "provider": "anthropic"},
    "Gemini Pro": {"input": 0.0005, "output": 0.0015, "provider": "google"},
    "Llama 3":    {"input": 0.0005, "output": 0.0008, "provider": "groq"},
}

# FIXED: Updated to working model names
MODEL_IDS = {
    "GPT-4": "gpt-4o",  # Use gpt-4o or gpt-4-turbo
    "Claude 3": "claude-3-5-sonnet-20241022",  # Use latest Claude 3.5 Sonnet
    "Gemini Pro": "gemini-1.5-pro-latest",
    "Llama 3": "llama-3.3-70b-versatile",  # Updated to a working Groq model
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
            # Check if key exists and is not a placeholder
            is_placeholder = (not key_val) or key_val.startswith("sk-your") or "your-" in key_val or len(key_val) < 10
            status[model_name] = bool(key_val) and not is_placeholder
            if status[model_name]:
                logger.info(f"✅ {model_name} API key found")
            else:
                logger.warning(f"❌ {model_name} API key missing or invalid")
        return status

    def available_models(self) -> list[str]:
        return [m for m, ok in self._availability.items() if ok]

    def is_available(self, model_name: str) -> bool:
        return self._availability.get(model_name, False)

    def status_report(self) -> dict:
        return dict(self._availability)

    # -- Model construction -------------------------------------------------
    def _build_chat_model(self, model_name: str, temperature: float, max_tokens: int):
        provider = PRICING[model_name]["provider"]
        model_id = MODEL_IDS[model_name]

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=model_id, 
                temperature=temperature, 
                max_tokens=max_tokens, 
                timeout=60,
                max_retries=0  # We'll handle retries ourselves
            )
        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=model_id, 
                temperature=temperature, 
                max_tokens=max_tokens, 
                timeout=60,
                max_retries=0
            )
        elif provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model=model_id, 
                temperature=temperature, 
                max_output_tokens=max_tokens, 
                timeout=60,
                max_retries=0
            )
        elif provider == "groq":
            from langchain_groq import ChatGroq
            return ChatGroq(
                model=model_id, 
                temperature=temperature, 
                max_tokens=max_tokens, 
                timeout=60,
                max_retries=0
            )
        else:
            raise ValueError(f"Unknown provider for model {model_name}")

    # -- Cost estimation ------------------------------------------------
    @staticmethod
    def estimate_tokens(text: str) -> int:
        return max(1, len(text) // 4)

    def estimate_cost(self, model_name: str, input_tokens: int, output_tokens: int) -> float:
        rate = PRICING[model_name]
        return round((input_tokens / 1000) * rate["input"] + (output_tokens / 1000) * rate["output"], 5)

    # -- Generation with retry/backoff ------------------------------------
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
                error=f"❌ '{model_name}' is not configured. Add its API key to your .env file.",
                model=model_name,
            )

        input_tokens = self.estimate_tokens(prompt)
        attempt = 0
        backoff = 1.5
        start = time.time()

        while attempt < max_retries:
            try:
                logger.info(f"🔄 Generating with {model_name} (attempt {attempt + 1}/{max_retries})")
                llm = self._build_chat_model(model_name, temperature, max_tokens)
                response = llm.invoke(prompt)
                text = response.content if hasattr(response, "content") else str(response)

                # Handle reasoning models
                if not text or not text.strip():
                    kwargs = getattr(response, "additional_kwargs", {}) or {}
                    text = (
                        kwargs.get("reasoning_content")
                        or kwargs.get("reasoning")
                        or ""
                    )

                if not text or not text.strip():
                    # Check if it's a finish_reason issue
                    meta = getattr(response, "response_metadata", {}) or {}
                    finish_reason = meta.get("finish_reason") or meta.get("stop_reason")
                    if finish_reason == "length":
                        raise RuntimeError(
                            "Model hit the max_tokens limit. Increase Max Tokens (try 1500-2000)."
                        )
                    else:
                        raise RuntimeError(f"Model returned empty response. Finish reason: {finish_reason}")

                output_tokens = self.estimate_tokens(text)
                latency = round(time.time() - start, 2)
                cost = self.estimate_cost(model_name, input_tokens, output_tokens)
                
                logger.info(f"✅ Generation successful with {model_name} in {latency}s")
                return GenerationResult(
                    success=True,
                    text=text,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    estimated_cost=cost,
                    latency_seconds=latency,
                    model=model_name,
                )
            except Exception as exc:
                attempt += 1
                error_msg = str(exc)
                logger.warning(f"⚠️ Generation attempt {attempt}/{max_retries} failed for {model_name}: {error_msg}")
                
                # Check for specific errors
                error_lower = error_msg.lower()
                
                if "quota" in error_lower or "credit balance" in error_lower or "insufficient" in error_lower:
                    # These won't be fixed by retrying
                    return GenerationResult(
                        success=False,
                        error=f"❌ {model_name}: Please add credits or check your billing. Error: {error_msg}",
                        model=model_name,
                        latency_seconds=round(time.time() - start, 2),
                    )
                elif "model not found" in error_lower or "not found" in error_lower:
                    # Model name issue - return immediately
                    return GenerationResult(
                        success=False,
                        error=f"❌ {model_name}: Model not found. Please update the model name. Error: {error_msg}",
                        model=model_name,
                        latency_seconds=round(time.time() - start, 2),
                    )
                elif "authentication" in error_lower or "api key" in error_lower:
                    return GenerationResult(
                        success=False,
                        error=f"❌ {model_name}: Authentication failed. Please check your API key.",
                        model=model_name,
                        latency_seconds=round(time.time() - start, 2),
                    )
                elif "rate limit" in error_lower or "too many" in error_lower:
                    wait = backoff ** attempt * 3
                    logger.info(f"⏳ Rate limit hit, waiting {wait:.1f}s...")
                    time.sleep(wait)
                    continue
                elif "connection" in error_lower or "timeout" in error_lower:
                    if attempt >= max_retries:
                        return GenerationResult(
                            success=False,
                            error=f"❌ {model_name}: Connection failed after {max_retries} attempts.",
                            model=model_name,
                            latency_seconds=round(time.time() - start, 2),
                        )
                    time.sleep(backoff ** attempt)
                    continue
                
                # For other errors, retry if we have attempts left
                if attempt >= max_retries:
                    return GenerationResult(
                        success=False,
                        error=f"❌ {model_name}: {error_msg}",
                        model=model_name,
                        latency_seconds=round(time.time() - start, 2),
                    )
                time.sleep(backoff ** attempt)

        return GenerationResult(success=False, error="❌ Unknown failure", model=model_name)