"""Normalize the Markdown Viewer icon artwork and regenerate every derived icon.

The first run snapshots assets/mdviewer-icon.png into the immutable design master
assets/mdviewer-icon-source.png (it is never rewritten afterwards); later runs
always read that master. Run from the repository root:

    python scripts/generate-icons.py
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SOURCE = ASSETS / "mdviewer-icon.png"
MASTER = ASSETS / "mdviewer-icon-source.png"
ICO = ASSETS / "mdviewer.ico"
RGBA32 = ASSETS / "mdviewer-icon-32.rgba"
CANVAS, FILL, ALPHA = 1024, 99.5, 128
# Fixed frame set, plus the sizes the current ICO already carries beyond them.
FRAMES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
EXTRA = (72, 96)


def bounds(image):
    """Alpha bounding box of the solid artwork, ignoring the faint drop shadow."""
    mask = image.getchannel("A").point(lambda a: 255 if a >= ALPHA else 0)
    return mask.getbbox()


def check(image, label):
    if image.width != image.height:
        raise SystemExit(f"non-square {label}: {image.width}x{image.height}")
    if image.width / image.height - 1 > 0.01 or not image.getchannel("A").getbbox():
        raise SystemExit(f"gross aspect or transparent input: {label}")


def normalize(master):
    box = bounds(master)
    if not box:
        raise SystemExit(f"transparent input: no pixel reaches alpha {ALPHA} in {MASTER}")
    x0, y0, x1, y1 = box
    scale = CANVAS * FILL / 100 / max(x1 - x0, y1 - y0)
    size = (round((x1 - x0) * scale), round((y1 - y0) * scale))
    art = master.crop(box).resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canvas.paste(art, ((CANVAS - size[0]) // 2, (CANVAS - size[1]) // 2))
    return canvas, box


def export(normalized):
    frames = {n: normalized.resize((n, n), Image.Resampling.LANCZOS) for n in FRAMES + EXTRA}
    frames[256].save(ICO, format="ICO", sizes=[(n, n) for n in FRAMES + EXTRA],
                     append_images=[frames[n] for n in FRAMES + EXTRA if n != 256])
    RGBA32.write_bytes(frames[32].tobytes())
    return frames


def main():
    if not MASTER.exists():
        with Image.open(SOURCE) as image:
            master = image.convert("RGBA")
        check(master, str(SOURCE))
        master.save(MASTER, format="PNG")
        print(f"design master created: {MASTER.relative_to(ROOT)} {master.width}x{master.height}")
    with Image.open(MASTER) as image:
        master = image.convert("RGBA")
    check(master, str(MASTER))
    normalized, box = normalize(master)
    normalized.save(SOURCE, format="PNG")
    frames = export(normalized)
    print(f"master: {MASTER.name} {master.width}x{master.height} alpha>={ALPHA} bbox {box}")
    print(f"{'png':>8}: 1024x1024 bbox {bounds(normalized)}")
    for n, image in frames.items():
        print(f"{f'ico-{n}':>8}: {n}x{n} bbox {bounds(image)}")
    print(f"rgba32: {RGBA32.name} 32x32 RGBA8 {RGBA32.stat().st_size} bytes")
    with Image.open(ICO) as ico:
        for n in FRAMES + EXTRA:
            ico.size = (n, n)
            ico.load()
            x0, y0, x1, y1 = bounds(ico.convert("RGBA"))
            print(f"ico frame {n:>3}: bbox {(x0, y0, x1, y1)} centre ({(x0 + x1) / 2:.1f}, {(y0 + y1) / 2:.1f})")


if __name__ == "__main__":
    main()
