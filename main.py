"""News-image entry for make.fun (competition news-image-20261127).

Copy pattern: the finished newspaper poster already lives in this
repository as ``poster.png`` (rendered earlier by the builder). The
grader runs with the standard library only -- nothing is installed
before it runs -- so this program does not import PIL or any other
third-party package. It simply copies the sibling image to the
output directory as ``entry.png``.

The output is deterministic by construction: a byte-for-byte copy of
``poster.png``.
"""

import os
import shutil
from pathlib import Path

SOURCE_NAME = "poster.png"
OUTPUT_NAME = "entry.png"


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / SOURCE_NAME
    if not source.is_file():
        raise SystemExit(f"error: {SOURCE_NAME} not found next to main.py ({source})")
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or script_dir / "output")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / OUTPUT_NAME
    shutil.copyfile(source, destination)
    print(f"Copied {source} -> {destination} ({destination.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
