"""Prepare a clean, warm archival print for evidence-board cards and maps."""
import argparse
import math
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def prepare_image(source, long_edge, crop, color):
    with Image.open(source) as opened:
        oriented = ImageOps.exif_transpose(opened).convert("RGBA")
    width, height = oriented.size
    dx, dy = math.ceil(width * crop), math.ceil(height * crop)
    if 2 * dx >= width or 2 * dy >= height:
        raise ValueError(f"Crop leaves no image at {width}×{height}")
    oriented = oriented.crop((dx, dy, width - dx, height - dy))
    print_base = Image.new("RGB", oriented.size, (245, 239, 225))
    print_base.paste(oriented, mask=oriented.getchannel("A"))

    base = ImageOps.autocontrast(print_base if color else print_base.convert("L"), cutoff=1, preserve_tone=True)
    width, height = base.size
    scale = long_edge / max(width, height)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    base = base.resize(size, Image.Resampling.LANCZOS)
    base = base.filter(ImageFilter.UnsharpMask(radius=1.25, percent=55, threshold=3))

    luminance = np.asarray(base.convert("L"), dtype=np.float32)
    tones = (0, 100, 200, 255)
    channels = ((21, 105, 199, 248), (19, 101, 194, 243), (17, 96, 186, 233))
    paper = np.stack([np.interp(luminance, tones, values) for values in channels], axis=-1)
    if color:
        rgb = np.asarray(base, dtype=np.float32)
        paper += 0.47 * (rgb - luminance[..., None])
    return Image.fromarray(np.clip(np.rint(paper), 0, 255).astype(np.uint8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, required=True)
    parser.add_argument("--dst", type=Path, required=True)
    parser.add_argument("--long", type=int, default=1500, help="Output long edge in pixels")
    parser.add_argument("--color", action="store_true", help="Use muted warm colour")
    parser.add_argument("--crop", type=float, default=0.09, help="Fraction removed from each edge")
    args = parser.parse_args()
    if args.long < 1 or not 0 <= args.crop < 0.5:
        parser.error("--long must be positive and --crop must be in [0, 0.5)")
    scratch = None
    try:
        image = prepare_image(args.src, args.long, args.crop, args.color)
        args.dst.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=args.dst.parent, suffix=args.dst.suffix, delete=False) as output:
            scratch = Path(output.name)
        options = {"quality": 93, "subsampling": 0} if args.dst.suffix.lower() in {".jpg", ".jpeg"} else {}
        image.save(scratch, **options)
        scratch.replace(args.dst)
        print(f"width={image.width} height={image.height} aspect_ratio={image.width / image.height:.6f}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"prep_prints: {error}\n")
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
