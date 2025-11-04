import base64
import os
from pathlib import Path
from typing import Iterable

# tiny transparent png 32x32 (base64 encoded)
_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAAK0lEQVR42mP8z8DwnwEIwDiqB"
    "BUFVkFozyAkYdJhKSUYNAUjGkwWAwMAhRcN9i1wzYcAAAAASUVORK5CYII="
)


def ensure_sample_images(image_dir: str | os.PathLike) -> Iterable[str]:
    """Create deterministic placeholder PNG assets if missing."""
    target_dir = Path(image_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    png_bytes = base64.b64decode(_PNG_BASE64)
    for filename in ("case1.png",):
        path = target_dir / filename
        if not path.exists():
            path.write_bytes(png_bytes)
        outputs.append(str(path))
    return outputs
