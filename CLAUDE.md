# pamietnik — Claude instructions

## Project

CLI tool that transcribes scanned handwritten Polish diary pages using AI vision models.
Two backends: Gemini (free, default) and Anthropic Claude (paid, higher quality).

## Key files

- `src/pamietnik/cli.py` — Click entry point, main processing loop
- `src/pamietnik/backends/` — provider implementations behind `Backend` protocol
- `src/pamietnik/image_utils.py` — Pillow image loading, resizing, base64 encoding
- `src/pamietnik/output.py` — file writing and `progress.json` for resumption
- `prompts/system_prompt.txt` — editable OCR prompt (Polish handwriting rules)

## Conventions

- Always use `uv` (`uv run`, `uv add`, `uv sync`) — never bare `python` or `pip`
- Python 3.14+; use `X | Y` union syntax, not `Optional[X]` or `Union[X, Y]`
- Default provider is `gemini`, default model is `gemini-2.5-flash` (free on AI Studio projects without billing); `anthropic` is the paid upgrade path
- `gemini-2.0-flash` may return quota errors on free AI Studio projects even without billing — use `gemini-2.5-flash`
- Each page is written to disk immediately after transcription — never batch writes
- `progress.json` in the output dir tracks completed pages for safe resumption
- The system prompt lives in `prompts/system_prompt.txt` and is loaded at runtime

## Running

```bash
uv run pamietnik --help
uv run pamietnik pages/*.jpg --dry-run --verbose
uv run pamietnik pages/*.jpg --output-dir transcripts/
```

## Adding a new backend

1. Create `src/pamietnik/backends/<name>_backend.py` with a class implementing `Backend` protocol
2. Add a branch to `get_backend()` in `src/pamietnik/backends/__init__.py`
3. Add the new provider name to the `--provider` Click choice in `cli.py`
