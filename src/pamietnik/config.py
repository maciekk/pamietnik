from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    provider: str = "gemini"
    model: str | None = None
    output_dir: Path = field(default_factory=lambda: Path("output"))
    combined: bool = False
    start_page: int = 1
    context_chars: int = 300
    use_context: bool = True
    max_image_size: int = 4096
    dry_run: bool = False
    verbose: bool = False
