import argparse
from pathlib import Path
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 25_000_000

def render(base_path, artwork_path, output_path, box):
    base_path, artwork_path, output_path = map(Path, (base_path, artwork_path, output_path))
    if output_path.resolve() in (base_path.resolve(), artwork_path.resolve()):
        raise ValueError("Output must not overwrite inputs")
    if output_path.suffix.lower() != ".png":
        raise ValueError("Output must be PNG")
    with Image.open(base_path) as source:
        base = ImageOps.exif_transpose(source).convert("RGBA")
    with Image.open(artwork_path) as source:
        if source.format != "PNG":
            raise ValueError("Artwork must be PNG")
        art = source.convert("RGBA")
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) <= 0 or x+w > base.width or y+h > base.height:
        raise ValueError("Print box outside canvas")
    art = ImageOps.contain(art, (w, h), Image.Resampling.LANCZOS)
    base.alpha_composite(art, (x+(w-art.width)//2, y+(h-art.height)//2))
    with output_path.open("xb") as output:
        base.save(output, format="PNG")

def main():
    parser = argparse.ArgumentParser(description="Render a rectangular product mockup")
    parser.add_argument("base")
    parser.add_argument("artwork")
    parser.add_argument("output")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--box", nargs=4, type=int, metavar=("X","Y","W","H"))
    group.add_argument("--template", action="store_true", help="Interpret base argument as template JSON")
    args = parser.parse_args()
    try:
        if args.template:
            from renderer.templates import render_template
            render_template(args.base, args.artwork, args.output)
        else:
            render(args.base, args.artwork, args.output, args.box)
    except (ValueError, OSError, KeyError, TypeError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Render failed: {exc}\n")

if __name__ == "__main__":
    main()
