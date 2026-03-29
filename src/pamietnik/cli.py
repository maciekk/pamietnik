import sys
import time
from pathlib import Path

import click
from dotenv import load_dotenv

load_dotenv()


def _load_system_prompt() -> str:
    prompt_file = Path(__file__).parent.parent.parent.parent / "prompts" / "system_prompt.txt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8").strip()
    # Fallback if running outside the project tree
    return _DEFAULT_SYSTEM_PROMPT


_DEFAULT_SYSTEM_PROMPT = """\
Jesteś ekspertem od przepisywania odręcznie pisanych polskich tekstów ze skanów stron pamiętnika.
Twoim zadaniem jest wierne przepisanie treści odręcznej.

Zasady:
- Zachowaj wszystkie polskie znaki diakrytyczne dokładnie: ą ć ę ł ń ó ś ź ż (i ich wielkie odpowiedniki)
- Przepisuj tekst dokładnie tak, jak jest napisany, włącznie ze skrótami
- Słowa przekreślone zaznacz jako ~~przekreślone~~
- Wtrącenia/dopiski zaznacz jako ^dopisek^
- Słowo nieczytelne zapisz jako [nieczytelne]
- Gdy nie jesteś pewny konkretnego słowa, napisz swoje najlepsze odczytanie i dodaj (?) bezpośrednio po nim
- Zachowaj podział na akapity i strukturę tekstu tam, gdzie to istotne
- Nie dodawaj, nie wymyślaj ani nie parafrazuj treści
- Wypisz wyłącznie przepisany tekst, bez komentarzy ani objaśnień
- Pamiętnik jest pisany po polsku; cały wynik musi być poprawnym polskim tekstem w kodowaniu UTF-8\
"""


@click.command()
@click.argument("images", nargs=-1, required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--output-dir", "-o", default="output", type=click.Path(path_type=Path),
              show_default=True, help="Directory for output page files.")
@click.option("--provider", default="gemini", show_default=True,
              type=click.Choice(["gemini", "anthropic"]),
              help="Which AI backend to use.")
@click.option("--model", default=None, help="Override the specific model (e.g. claude-opus-4-6).")
@click.option("--start-page", default=1, show_default=True,
              help="Resume processing from this page number (1-indexed).")
@click.option("--combined", "-c", is_flag=True, default=False,
              help="Also write a combined.txt with all pages concatenated.")
@click.option("--combined-file", default=None, type=click.Path(path_type=Path),
              help="Path for combined file [default: <output-dir>/combined.txt].")
@click.option("--no-context", is_flag=True, default=False,
              help="Disable cross-page context injection.")
@click.option("--context-chars", default=300, show_default=True,
              help="Number of characters from the previous page to use as context.")
@click.option("--max-image-size", default=4096, show_default=True,
              help="Resize images whose longest side exceeds this pixel count.")
@click.option("--dry-run", is_flag=True, default=False,
              help="Preview what would be processed without calling any API.")
@click.option("--verbose", "-v", is_flag=True, default=False,
              help="Print per-page progress.")
def main(
    images: tuple[Path, ...],
    output_dir: Path,
    provider: str,
    model: str | None,
    start_page: int,
    combined: bool,
    combined_file: Path | None,
    no_context: bool,
    context_chars: int,
    max_image_size: int,
    dry_run: bool,
    verbose: bool,
) -> None:
    """Transcribe handwritten Polish diary pages from scanned images.

    IMAGES can be one or more image files (JPEG, PNG, TIFF).
    Pages are processed in the order provided (sort your filenames beforehand).
    """
    from .backends import get_backend
    from .output import load_progress, save_progress, write_combined, write_page

    image_paths = list(images)
    total = len(image_paths)

    if verbose or dry_run:
        click.echo(f"Found {total} image(s).")
        for i, p in enumerate(image_paths, 1):
            click.echo(f"  [{i:03d}] {p}")

    if dry_run:
        click.echo("Dry run complete — no API calls made.")
        return

    output_dir = Path(output_dir)
    combined_file = combined_file or (output_dir / "combined.txt")

    completed = load_progress(output_dir)
    if completed and verbose:
        click.echo(f"Resuming: {len(completed)} page(s) already done.")

    system_prompt = _load_system_prompt()
    backend = get_backend(provider, model)

    previous_context = ""
    # If resuming, load the last completed page's tail as context seed
    if completed and not no_context:
        last_done = max(completed)
        last_file = output_dir / f"page_{last_done:03d}.txt"
        if last_file.exists():
            text = last_file.read_text(encoding="utf-8")
            previous_context = text[-context_chars:]

    for page_num, image_path in enumerate(image_paths, start=1):
        if page_num < start_page or page_num in completed:
            if verbose:
                click.echo(f"  [{page_num:03d}/{total}] Skipping {image_path.name}")
            continue

        click.echo(f"  [{page_num:03d}/{total}] Transcribing {image_path.name} ...", nl=False)
        t0 = time.monotonic()

        try:
            text = _transcribe_with_retry(
                backend, image_path, system_prompt,
                previous_context if not no_context else "",
                max_image_size,
            )
        except Exception as e:
            click.echo(f" ERROR: {e}", err=True)
            sys.exit(1)

        elapsed = time.monotonic() - t0
        out_file = write_page(page_num, text, output_dir)
        completed.add(page_num)
        save_progress(output_dir, completed)

        click.echo(f" done ({elapsed:.1f}s) → {out_file}")

        if not no_context:
            previous_context = text[-context_chars:]

    if combined:
        write_combined(output_dir, combined_file)
        click.echo(f"Combined file written to {combined_file}")

    click.echo(f"Done. {len(completed)} page(s) transcribed to {output_dir}/")


def _transcribe_with_retry(backend, image_path: Path, system_prompt: str,
                           previous_context: str, max_image_size: int,
                           max_attempts: int = 3) -> str:
    from .image_utils import load_image
    last_exc = None
    current_max = max_image_size

    for attempt in range(1, max_attempts + 1):
        try:
            # Temporarily patch max size for retry with smaller image
            original_load = backend.__class__.__dict__.get("transcribe")
            return backend.transcribe(image_path, system_prompt, previous_context)
        except Exception as e:
            last_exc = e
            err_str = str(e).lower()
            # If the error looks like an oversized image, shrink and retry
            if attempt < max_attempts and any(
                kw in err_str for kw in ("too large", "size", "payload", "request entity")
            ):
                current_max = current_max // 2
                click.echo(
                    f" [retry {attempt}/{max_attempts - 1}: resizing to {current_max}px]",
                    nl=False,
                )
                continue
            break

    raise last_exc
