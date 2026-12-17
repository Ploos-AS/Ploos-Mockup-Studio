import argparse
from pathlib import Path
from PIL import Image, ImageOps, ImageCms
import io

PRESETS = {
    "pinterest-pin": (1000,1500),
    "pinterest-square": (1080,1080),
    "facebook-portrait": (1080,1350),
    "facebook-square": (1080,1080),
    "facebook-landscape": (1200,630),
    "facebook-story": (1080,1920),
    "instagram-portrait": (1080,1350),
    "instagram-square": (1080,1080),
    "instagram-story": (1080,1920),
}
def export(source, output, preset, mode="fit", background="#ffffff"):
    source,output=Path(source),Path(output)
    if source.resolve()==output.resolve():
        raise ValueError("Cannot overwrite source")
    if preset not in PRESETS or mode not in ("fit","crop"):
        raise ValueError("Invalid preset or mode")
    if output.suffix.lower() not in (".png",".jpg",".jpeg"):
        raise ValueError("Output must be PNG or JPEG")
    with Image.open(source) as im:
        if im.width*im.height>12000000:
            raise ValueError("Image exceeds 12 MP")
        im=ImageOps.exif_transpose(im)
        alpha=im.convert("RGBA").getchannel("A")
        rgb=im.convert("RGB")
        if im.info.get("icc_profile"):
            rgb=ImageCms.profileToProfile(rgb,ImageCms.ImageCmsProfile(io.BytesIO(im.info["icc_profile"])),ImageCms.createProfile("sRGB"),outputMode="RGB")
        rgb.putalpha(alpha)
    size=PRESETS[preset]
    canvas=Image.new("RGBA",size,background)
    if mode=="crop":
        layer=ImageOps.fit(rgb,size,Image.Resampling.LANCZOS)
    else:
        layer=ImageOps.contain(rgb,size,Image.Resampling.LANCZOS)
    canvas.alpha_composite(layer,((size[0]-layer.width)//2,(size[1]-layer.height)//2))
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    with output.open("xb") as f:
        if output.suffix.lower()==".png":
            canvas.convert("RGB").save(f,format="PNG",icc_profile=profile)
        else:
            canvas.convert("RGB").save(f,format="JPEG",quality=92,icc_profile=profile)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--preset",choices=PRESETS,required=True)
    p.add_argument("--mode",choices=["fit","crop"],default="fit")
    p.add_argument("--background",default="#ffffff")
    a=p.parse_args()
    export(a.source,a.output,a.preset,a.mode,a.background)

if __name__=="__main__":
    main()
