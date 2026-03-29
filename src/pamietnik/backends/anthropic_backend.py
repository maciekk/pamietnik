import os
from pathlib import Path

import anthropic

from ..image_utils import load_image


class AnthropicBackend:
    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY is not set. "
                "Set it in .env or export it in your shell."
            )
        self.client = anthropic.Anthropic(api_key=api_key)

    def transcribe(self, image_path: Path, system_prompt: str, previous_context: str) -> str:
        image_data, media_type = load_image(image_path)

        content: list = []
        if previous_context:
            content.append({
                "type": "text",
                "text": (
                    f"[POPRZEDNIA STRONA - koniec tekstu dla kontekstu:]\n{previous_context}\n\n"
                    "[NOWA STRONA DO PRZEPISANIA:]"
                ),
            })
        else:
            content.append({"type": "text", "text": "[STRONA DO PRZEPISANIA:]"})

        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_data,
            },
        })
        content.append({
            "type": "text",
            "text": "Przepisz dokładnie tekst z tej strony pamiętnika.",
        })

        collected = []
        stop_reason = None

        with self.client.messages.stream(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": content}],
        ) as stream:
            for text_chunk in stream.text_stream:
                collected.append(text_chunk)
            final = stream.get_final_message()
            stop_reason = final.stop_reason

        text = "".join(collected).strip()
        if stop_reason == "max_tokens":
            text += "\n[UWAGA: tekst może być niekompletny]"
        return text
