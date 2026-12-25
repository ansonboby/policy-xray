"""Generate crisp minimalist PWA icons matching the Carbon + Cobalt ledger identity."""

from pathlib import Path
from PIL import Image, ImageDraw


def draw_icon(size: int, out_path: Path) -> None:
    img = Image.new("RGBA", (size, size), (14, 17, 16, 255))  # #0E1110 carbon
    d = ImageDraw.Draw(img)

    # Clean optical aperture frame
    p = int(size * 0.16)
    s = size - p
    # Two ledger bars + one bold cobalt signal bar
    bw = max(5, size // 16)
    r = max(2, bw // 2)
    x0 = int(size * 0.24)
    d.rounded_rectangle([x0, int(size * 0.30), int(size * 0.76), int(size * 0.30) + bw], radius=r, fill=(244, 245, 242, 235))
    d.rounded_rectangle([x0, int(size * 0.46), int(size * 0.64), int(size * 0.46) + bw], radius=r, fill=(29, 78, 216, 255))  # #1D4ED8 cobalt
    d.rounded_rectangle([x0, int(size * 0.62), int(size * 0.50), int(size * 0.62) + bw], radius=r, fill=(244, 245, 242, 160))

    # Crisp corner registration ticks (optical plate)
    tl = int(size * 0.11)
    tw = max(2, size // 36)
    col = (244, 245, 242, 95)
    for (cx, cy, dx, dy) in [(p, p, 1, 1), (s, p, -1, 1), (p, s, 1, -1), (s, s, -1, -1)]:
        d.line([(cx, cy), (cx + dx * tl, cy)], fill=col, width=tw)
        d.line([(cx, cy), (cx, cy + dy * tl)], fill=col, width=tw)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def main() -> None:
    draw_icon(192, Path("app/static/icon-192.png"))
    draw_icon(512, Path("app/static/icon-512.png"))
    print("Generated Carbon + Cobalt PWA icons.")


if __name__ == "__main__":
    main()
