"""Draw the catalog icon: the eight WHO-class colours as bars rising left to
right. Not a logo of the GHAP authors or of Peking University, which this
mirror does not use.

    python tools/icon.py      # writes catalog/_assets/icon.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402

OUT = ghap.CATALOG / "_assets" / "icon.png"
SIZE, GAP = 256, 6


def main() -> None:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    n = len(ghap.CLASSES)
    width = (SIZE - (n + 1) * GAP) / n
    for i, (_, _, _, colour) in enumerate(ghap.CLASSES):
        x = GAP + i * (width + GAP)
        top = SIZE - GAP - (SIZE - 2 * GAP) * (i + 2) / (n + 1)
        draw.rounded_rectangle([x, top, x + width, SIZE - GAP], radius=6, fill=colour)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, optimize=True)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
