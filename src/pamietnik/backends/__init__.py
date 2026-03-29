from typing import Protocol
from pathlib import Path


class Backend(Protocol):
    def transcribe(
        self,
        image_path: Path,
        system_prompt: str,
        previous_context: str,
    ) -> str: ...


def get_backend(provider: str, model: str | None) -> "Backend":
    if provider == "gemini":
        from .gemini_backend import GeminiBackend
        return GeminiBackend(model=model or "gemini-2.5-flash")
    elif provider == "anthropic":
        from .anthropic_backend import AnthropicBackend
        return AnthropicBackend(model=model or "claude-sonnet-4-6")
    else:
        raise ValueError(f"Unknown provider: {provider!r}. Use 'gemini' or 'anthropic'.")
