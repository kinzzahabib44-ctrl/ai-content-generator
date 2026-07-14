"""
prompt_optimizer.py
--------------------
Lightweight, dependency-free evaluation layer for generated content:
  * Quality scoring (0-10) blending readability, engagement and clarity
  * Basic hallucination / unsupported-claim heuristic flags
  * A/B test runner (two prompt variants -> compare scores)
  * Prompt version comparison + simple JSON-file performance tracking
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Optional

HISTORY_FILE = "generation_history.json"


@dataclass
class ABTestResult:
    variant_a_label: str
    variant_b_label: str
    variant_a_score: float
    variant_b_score: float
    variant_a_text: str
    variant_b_text: str
    winner: str


class PromptOptimizer:
    """Evaluation + experimentation utilities for the content generator."""

    # -- Quality scoring ----------------------------------------------------
    def score_quality(self, text: str, target_audience: str = "", tone: str = "") -> float:
        """
        Blends three heuristic sub-scores (each 0-10):
          - readability: sentence length variance + word complexity
          - engagement:  presence of hooks, questions, emojis, CTA verbs
          - clarity:     structure signals (paragraphs, lists) & lack of repetition
        Returns a single rounded score out of 10.
        """
        if not text or not text.strip():
            return 0.0

        readability = self._readability_score(text)
        engagement = self._engagement_score(text)
        clarity = self._clarity_score(text)

        final = round((readability * 0.35) + (engagement * 0.4) + (clarity * 0.25), 1)
        return max(0.0, min(10.0, final))

    def _readability_score(self, text: str) -> float:
        sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
        if not sentences:
            return 5.0
        avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
        # Sweet spot ~12-18 words/sentence for marketing copy
        if 10 <= avg_len <= 20:
            score = 10.0
        else:
            score = max(3.0, 10.0 - abs(avg_len - 15) * 0.4)
        return round(score, 1)

    def _engagement_score(self, text: str) -> float:
        score = 5.0
        if re.search(r"[?!]", text):
            score += 1.5
        if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", text):
            score += 1.0
        hook_words = ["imagine", "discover", "you", "your", "free", "new", "now", "secret", "proven"]
        hits = sum(1 for w in hook_words if w in text.lower())
        score += min(2.5, hits * 0.4)
        return round(min(10.0, score), 1)

    def _clarity_score(self, text: str) -> float:
        score = 7.0
        if "\n" in text or re.search(r"^[-*•]", text, re.MULTILINE):
            score += 1.5
        words = text.lower().split()
        if words:
            repetition_ratio = 1 - (len(set(words)) / len(words))
            score -= repetition_ratio * 5
        return round(max(0.0, min(10.0, score)), 1)

    # -- Hallucination detection (heuristic) --------------------------------
    def detect_hallucination_flags(self, text: str) -> list[str]:
        """
        Flags patterns that often indicate fabricated/unverifiable claims:
        specific stats without source, absolute claims, fake citations, etc.
        This is a heuristic aid for human review — not a guarantee.
        """
        flags = []
        if re.search(r"\b\d{1,3}%\b", text) and "study" not in text.lower() and "source" not in text.lower():
            flags.append("Contains a percentage statistic with no cited source.")
        if re.search(r"\b(guaranteed|100% proven|clinically proven|#1 in the world)\b", text, re.IGNORECASE):
            flags.append("Contains an absolute/unverifiable superlative claim.")
        if re.search(r"\baccording to (a study|research|scientists)\b", text, re.IGNORECASE):
            flags.append("References an unnamed study — verify before publishing.")
        return flags

    # -- A/B testing ---------------------------------------------------------
    def run_ab_test(
        self,
        variant_a_text: str,
        variant_b_text: str,
        variant_a_label: str = "Variant A",
        variant_b_label: str = "Variant B",
        target_audience: str = "",
        tone: str = "",
    ) -> ABTestResult:
        score_a = self.score_quality(variant_a_text, target_audience, tone)
        score_b = self.score_quality(variant_b_text, target_audience, tone)
        winner = variant_a_label if score_a >= score_b else variant_b_label
        return ABTestResult(
            variant_a_label=variant_a_label,
            variant_b_label=variant_b_label,
            variant_a_score=score_a,
            variant_b_score=score_b,
            variant_a_text=variant_a_text,
            variant_b_text=variant_b_text,
            winner=winner,
        )

    # -- Version tracking / persistence --------------------------------------
    def save_generation_record(self, record: dict) -> None:
        """Append a generation record to the local JSON history file."""
        history = self.load_history()
        record["timestamp"] = time.time()
        history.append(record)
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)

    def load_history(self) -> list[dict]:
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []

    def compare_versions(self, records: list[dict]) -> dict:
        """Given a list of generation records (with 'quality_score' and
        'model' keys), returns aggregate stats useful for the evaluation
        dashboard (avg score per model, best/worst, trend)."""
        if not records:
            return {}
        by_model: dict[str, list[float]] = {}
        for r in records:
            by_model.setdefault(r.get("model", "unknown"), []).append(r.get("quality_score", 0))

        summary = {
            model: {
                "avg_score": round(sum(scores) / len(scores), 2),
                "count": len(scores),
                "best": max(scores),
                "worst": min(scores),
            }
            for model, scores in by_model.items()
        }
        return summary
