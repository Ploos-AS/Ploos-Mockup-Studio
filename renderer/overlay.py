import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageColor

def compose(source, output, profile, title="", campaign="", logo=None, font=None, margin=0.06, safe_top=0.08, safe_bottom=0.12):
    source, output = Path(source), Path(output)
    if output.suffix.lower() not in (".png",".jpg",".jpeg"):
        raise ValueError("Invalid output format")
    if not 0.02<=margin<=0.2 or not 0<=safe_top<=0.3 or not 0<=safe_bottom<=0.3:
        raise ValueError("Invalid margins")
    with Image.open(source) as im:
        if im.width*im.height>12000000:
            raise ValueError("Image too large")
        canvas=ImageOps.exif_transpose(im).convert("RGBA")
    w,h=canvas.size
    m=round(w*margin)
    top=round(h*safe_top)
    bottom=h-round(h*safe_bottom)
    if w<200 or h<200:
        raise ValueError("Canvas too small")
    colors=profile.get("colors",{})
    fg=ImageColor.getrgb(colors.get("text","#ffffff"))
    bg=ImageColor.getrgb(colors.get("overlay","#111111"))
    draw=ImageDraw.Draw(canvas)
    def line(text,y,anchor):
        if not text:
            return 0
        if len(text)>200 or any(c in text for c in "\r\n"):
            raise ValueError("Invalid overlay text")
        size=max(12,round(w*0.045))
        while size>=12:
            face=ImageFont.truetype(font,size) if font else ImageFont.load_default(size=size)
            box=draw.textbbox((0,0),text,font=face)
            if box[2]-box[0]<=w-2*m-16:
                break
            size-=1
        else:
            raise ValueError("Text does not fit")
        height=box[3]-box[1]+16
        y0=y if anchor=="top" else y-height
        draw.rectangle((m,y0,w-m,y0+height),fill=bg)
        draw.text((w/2,y0+8-box[1]),text,font=face,fill=fg,anchor="mt")
        return height
    top+=line(campaign,top,"top")+8 if campaign else 0
    top+=line(title,top,"top")+8 if title else 0
    bottom-=line(profile.get("url","").removeprefix("https://"),bottom,"bottom")+8
    if logo:
        with Image.open(logo) as im:
            if im.width*im.height>12000000:
                raise ValueError("Logo too large")
            mark=ImageOps.contain(im.convert("RGBA"),(round(w*0.2),round(h*0.12)))
        if top+mark.height>bottom:
            raise ValueError("Overlays overlap")
        canvas.alpha_composite(mark,(m,top))
    elif top>bottom:
        raise ValueError("Overlays overlap")
    with output.open("xb") as f:
        canvas.convert("RGB").save(f,format="PNG" if output.suffix.lower()==".png" else "JPEG")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--brand",required=True)
    p.add_argument("--title",default="")
    p.add_argument("--campaign",default="")
    p.add_argument("--logo")
    p.add_argument("--font")
    p.add_argument("--margin",type=float,default=.06)
    p.add_argument("--safe-top",type=float,default=.08)
    p.add_argument("--safe-bottom",type=float,default=.12)
    a=p.parse_args()
    compose(a.source,a.output,json.loads(Path(a.brand).read_text()),a.title,a.campaign,a.logo,a.font,a.margin,a.safe_top,a.safe_bottom)

if __name__=="__main__":
    main()
