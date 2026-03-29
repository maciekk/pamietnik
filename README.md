# pamietnik

Transcribe handwritten Polish diary pages from scanned images using AI vision models.

## How it works

Each image is sent to an AI vision model along with a Polish handwriting specialist prompt. The last 300 characters of the previous page are injected as context to anchor recurring names and places across pages. Output is one `.txt` file per page plus an optional combined file.

Supported annotation conventions in output:
- `[nieczytelne]` — illegible word
- `słowo(?)` — uncertain reading
- `~~słowo~~` — crossed-out text
- `^dopisek^` — marginal insertion

## Setup

```bash
# 1. Copy env file and add your API key(s)
cp .env.example .env
# Edit .env — you only need one key

# 2. Install dependencies (uv required)
uv sync
```

### Getting API keys

- **Gemini (free):** https://aistudio.google.com → "Get API key" → "Create API key in new project"
- **Anthropic (paid):** https://console.anthropic.com → API keys

> **Gemini model note:** The default model is `gemini-2.5-flash`. On free-tier AI Studio projects,
> `gemini-2.0-flash` may return a quota error despite no billing being set up — `gemini-2.5-flash`
> works and is free as long as no billing account is linked to the project.

## Usage

```bash
# Transcribe a single page (uses Gemini gemini-2.5-flash by default)
uv run pamietnik page_001.jpg

# Transcribe all pages in a directory
uv run pamietnik pages/*.jpg --output-dir transcripts/

# Preview what would be processed (no API calls)
uv run pamietnik pages/*.jpg --dry-run --verbose

# Resume an interrupted run from page 15
uv run pamietnik pages/*.jpg --start-page 15 --output-dir transcripts/

# Also write a single combined file
uv run pamietnik pages/*.jpg --output-dir transcripts/ --combined

# Switch to Claude for higher quality (requires ANTHROPIC_API_KEY)
uv run pamietnik pages/*.jpg --provider anthropic --output-dir transcripts/

# Use Claude Opus (best quality, higher cost)
uv run pamietnik pages/*.jpg --provider anthropic --model claude-opus-4-6
```

## Two-step workflow

1. **Test with Gemini (free):** run a few pages, inspect output, tune `prompts/system_prompt.txt`
   ```bash
   uv run pamietnik page_001.jpg  # gemini-2.5-flash, free on AI Studio
   ```
2. **Run full batch with Claude if higher quality is needed:**
   ```bash
   uv run pamietnik pages/*.jpg --provider anthropic --output-dir transcripts/
   ```

Estimated cost for a ~200-page diary if using paid tier: Claude Sonnet ~$1–3 · Claude Opus ~$10–15.

## Options

| Option | Default | Description |
|---|---|---|
| `--output-dir / -o` | `output` | Directory for page files |
| `--provider` | `gemini` | `gemini` or `anthropic` |
| `--model` | `gemini-2.5-flash` / `claude-sonnet-4-6` | Override model name |
| `--start-page` | `1` | Resume from this page |
| `--combined / -c` | off | Also write `combined.txt` |
| `--combined-file` | `<output-dir>/combined.txt` | Path for combined file |
| `--no-context` | off | Disable cross-page context |
| `--context-chars` | `300` | Chars of prev page to use |
| `--max-image-size` | `4096` | Max image dimension (px) |
| `--dry-run` | off | Preview, no API calls |
| `--verbose / -v` | off | Per-page progress |

## Tuning the prompt

Edit `prompts/system_prompt.txt` to adjust transcription behaviour — no code changes needed. Useful tweaks:
- Add specific names or places that appear frequently
- Adjust illegibility conventions
- Add instructions for dates, headers, or numbered entries

## Credits
- pamietnik--sample.jpg - https://internetowa-milosc.blogspot.com/p/kartki-z-pamietnika-natalii
- pamietnik-sample-harder.jpg - https://www.facebook.com/p/Kartka-z-Pami%C4%99tnika-100063997036315/

