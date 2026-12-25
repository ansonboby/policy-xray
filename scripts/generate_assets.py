"""Generate minimal crisp PWA icons (192x192 and 512x512) using Pillow."""

from pathlib import Path
from PIL import Image, ImageDraw


def draw_icon(size: int, out_path: Path) -> None:
    img = Image.new("RGBA", (size, size), (15, 42, 34, 255))  # #0F2A22 forest ink
    draw = ImageDraw.Draw(img)

    pad = int(size * 0.14)
    # Soft inner rounded frame
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=int(size * 0.18),
        outline=(110, 231, 183, 255),  # mint highlight
        width=max(3, size // 28),
    )

    # Stylized document lines (X-ray scan vibe)
    lx = int(size * 0.28)
    rx = int(size * 0.72)
    for i, frac in enumerate([0.32, 0.44, 0.56, 0.68]):
        y = int(size * frac)
        end_x = rx if i != 3 else int(size * 0.56)
        col = (251, 249, 244, 220) if i != 1 else (245, 183, 66, 255)  # amber scan bar
        h = max(4, size // 22)
        draw.rounded_rectangle([lx, y - h // 2, end_x, y + h // 2], radius=h // 2, fill=col)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def main() -> None:
    draw_icon(192, Path("app/static/icon-192.png"))
    draw_icon(512, Path("app/static/icon-512.png"))
    print("Generated app/static/icon-192.png and icon-512.png")


if __name__ == "__main__":
    main()
