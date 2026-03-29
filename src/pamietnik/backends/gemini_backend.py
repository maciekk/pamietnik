import os
from pathlib import Path

from google import genai
from google.genai import types

from ..image_utils import load_image


class GeminiBackend:
    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model = model
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "GEMINI_API_KEY is not set. "
                "Get a free key at https://aistudio.google.com and add it to .env"
            )
        self.client = genai.Client(api_key=api_key)

    def transcribe(self, image_path: Path, system_prompt: str, previous_context: str) -> str:
        image_data, media_type = load_image(image_path)

        user_parts: list = []
        if previous_context:
            user_parts.append(
                types.Part.from_text(
                    text=(
                        f"[POPRZEDNIA STRONA - koniec tekstu dla kontekstu:]\n{previous_context}\n\n"
                        "[NOWA STRONA DO PRZEPISANIA:]"
                    )
                )
            )
        else:
            user_parts.append(types.Part.from_text(text="[STRONA DO PRZEPISANIA:]"))

        import base64
        image_bytes = base64.b64decode(image_data)
        user_parts.append(types.Part.from_bytes(data=image_bytes, mime_type=media_type))
        user_parts.append(types.Part.from_text(text="Przepisz dokładnie tekst z tej strony pamiętnika."))

        response = self.client.models.generate_content(
            model=self.model,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.1,
                max_output_tokens=4096,
            ),
            contents=[types.Content(role="user", parts=user_parts)],
        )

        text = response.text or ""
        if not text and response.candidates:
            finish_reason = response.candidates[0].finish_reason
            if str(finish_reason) in ("MAX_TOKENS", "FinishReason.MAX_TOKENS"):
                text += "\n[UWAGA: tekst może być niekompletny]"
        return text.strip()
