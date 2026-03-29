import json
from pathlib import Path


def write_page(page_num: int, text: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    page_file = output_dir / f"page_{page_num:03d}.txt"
    page_file.write_text(text, encoding="utf-8")
    return page_file


def write_combined(output_dir: Path, combined_file: Path) -> None:
    pages = sorted(output_dir.glob("page_*.txt"))
    combined_file.parent.mkdir(parents=True, exist_ok=True)
    with combined_file.open("w", encoding="utf-8") as f:
        for i, page_file in enumerate(pages):
            if i > 0:
                f.write("\n\n")
            f.write(page_file.read_text(encoding="utf-8"))


def load_progress(output_dir: Path) -> set[int]:
    """Return set of already-completed page numbers."""
    progress_file = output_dir / "progress.json"
    if not progress_file.exists():
        return set()
    data = json.loads(progress_file.read_text(encoding="utf-8"))
    return set(data.get("completed", []))


def save_progress(output_dir: Path, completed: set[int]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    progress_file = output_dir / "progress.json"
    progress_file.write_text(
        json.dumps({"completed": sorted(completed)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
