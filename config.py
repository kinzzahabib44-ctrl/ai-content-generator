# config.py - Centralized configuration
"""
config.py
---------
Centralized configuration for the AI Content Generator.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Model configuration
AVAILABLE_MODELS = {
    "GPT-4": {
        "display_name": "GPT-4",
        "provider": "openai",
        "env_key": "OPENAI_API_KEY",
        "model_id": "gpt-4o",
        "pricing": {"input": 0.03, "output": 0.06},
    },
    "Claude 3": {
        "display_name": "Claude 3",
        "provider": "anthropic",
        "env_key": "ANTHROPIC_API_KEY",
        "model_id": "claude-3-5-sonnet-20241022",
        "pricing": {"input": 0.015, "output": 0.075},
    },
    "Gemini Pro": {
        "display_name": "Gemini Pro",
        "provider": "google",
        "env_key": "GOOGLE_API_KEY",
        "model_id": "gemini-1.5-pro",
        "pricing": {"input": 0.0005, "output": 0.0015},
    },
    "Llama 3": {
        "display_name": "Llama 3",
        "provider": "groq",
        "env_key": "GROQ_API_KEY",
        "model_id": "llama-3.3-70b-versatile",
        "pricing": {"input": 0.0005, "output": 0.0008},
    },
}

def is_model_available(model_name: str) -> bool:
    """Check if a model's API key is configured."""
    if model_name not in AVAILABLE_MODELS:
        return False
    config = AVAILABLE_MODELS[model_name]
    key_val = os.getenv(config["env_key"], "")
    return bool(key_val) and not key_val.startswith("sk-your") and len(key_val) > 10

def get_available_models() -> list[str]:
    """Get list of available models."""
    return [m for m in AVAILABLE_MODELS if is_model_available(m)]

def get_model_config(model_name: str) -> dict:
    """Get configuration for a model."""
    return AVAILABLE_MODELS.get(model_name, {})