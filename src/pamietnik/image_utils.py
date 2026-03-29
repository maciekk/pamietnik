import base64
import io
from pathlib import Path

from PIL import Image


def load_image(path: Path, max_size: int = 4096) -> tuple[str, str]:
    """Load an image, resize if needed, return (base64_data, media_type)."""
    with Image.open(path) as img:
        # Convert TIFF or other formats to JPEG for API compatibility
        if img.format in ("TIFF", "BMP") or path.suffix.lower() in (".tiff", ".tif", ".bmp"):
            target_format = "JPEG"
            media_type = "image/jpeg"
            # JPEG doesn't support alpha
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGB")
        elif path.suffix.lower() == ".png":
            target_format = "PNG"
            media_type = "image/png"
        else:
            target_format = "JPEG"
            media_type = "image/jpeg"
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGB")

        # Resize if larger than max_size on longest dimension
        w, h = img.size
        if max(w, h) > max_size:
            scale = max_size / max(w, h)
            new_w, new_h = int(w * scale), int(h * scale)
            img = img.resize((new_w, new_h), Image.LANCZOS)

        buf = io.BytesIO()
        save_kwargs: dict = {}
        if target_format == "JPEG":
            save_kwargs["quality"] = 92
        img.save(buf, format=target_format, **save_kwargs)
        data = base64.standard_b64encode(buf.getvalue()).decode("ascii")

    return data, media_type
