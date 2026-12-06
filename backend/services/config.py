from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

PLACEHOLDER_VALUES = {
    "",
    "your_gemini_api_key_here",
    "your_api_key_here",
    "dummy_key",
    "dummy",
    "replace_me",
    "changeme",
}


def is_usable_api_key(value: str) -> bool:
    clean = (value or "").strip()
    if not clean:
        return False
    lower = clean.lower()
    if lower in PLACEHOLDER_VALUES or lower.startswith("your_") or lower.startswith("dummy"):
        return False
    return len(clean) >= 12


@dataclass
class AIState:
    provider: Literal["auto", "gemini", "openai", "anthropic", "local"] = (
        os.getenv("AI_PROVIDER", "auto").strip().lower() or "auto"  # type: ignore[assignment]
    )
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "").strip()
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest").strip()

    def active_provider(self) -> str:
        if self.provider == "local":
            return "local"
        if self.provider == "gemini":
            return "gemini" if is_usable_api_key(self.gemini_api_key) else "local"
        if self.provider == "openai":
            return "openai" if is_usable_api_key(self.openai_api_key) else "local"
        if self.provider == "anthropic":
            return "anthropic" if is_usable_api_key(self.anthropic_api_key) else "local"
        # auto priority: Gemini -> OpenAI -> Anthropic -> Local
        if is_usable_api_key(self.gemini_api_key):
            return "gemini"
        if is_usable_api_key(self.openai_api_key):
            return "openai"
        if is_usable_api_key(self.anthropic_api_key):
            return "anthropic"
        return "local"

    def active_model(self) -> str:
        active = self.active_provider()
        if active == "gemini":
            return self.gemini_model
        if active == "openai":
            return self.openai_model
        if active == "anthropic":
            return self.anthropic_model
        return "LegalEase Local Legal Engine"

    def update(
        self,
        provider: str,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        if provider in {"auto", "gemini", "openai", "anthropic", "local"}:
            self.provider = provider  # type: ignore[assignment]
        if api_key is not None and api_key.strip():
            clean_key = api_key.strip()
            if provider == "anthropic" or clean_key.startswith("sk-ant-"):
                self.anthropic_api_key = clean_key
                if provider == "auto":
                    self.provider = "anthropic"
            elif provider == "openai" or clean_key.startswith("sk-"):
                self.openai_api_key = clean_key
                if provider == "auto":
                    self.provider = "openai"
            else:
                self.gemini_api_key = clean_key
                if provider == "auto":
                    self.provider = "gemini"
        if model is not None and model.strip():
            clean_model = model.strip()
            target = provider if provider != "auto" else self.active_provider()
            if target == "anthropic":
                self.anthropic_model = clean_model
            elif target == "openai":
                self.openai_model = clean_model
            elif target == "gemini":
                self.gemini_model = clean_model


ai_state = AIState()
