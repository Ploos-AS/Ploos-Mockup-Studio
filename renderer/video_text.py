import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def layer(output, width, height, title="", campaign="", cta="", website="", color="#ffffff", font=None):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
        raise ValueError("Invalid text color")
    if font and Path(font).stat().st_size>10*1024*1024:
        raise ValueError("Font too large")
    im=Image.new("RGBA",(width,height))
    draw=ImageDraw.Draw(im)
    margin=int(width*.08)
    top=int(height*.12)
    bottom=int(height*.80)
    def line(text, y, scale):
        if not text:
            return y
        if len(text)>160 or any(ord(c)<32 for c in text):
            raise ValueError("Invalid text")
        size=max(12,int(min(width,height)*scale))
        while size>=12:
            face=ImageFont.truetype(font,size) if font else ImageFont.load_default(size=size)
            box=draw.textbbox((0,0),text,font=face)
            if box[2]-box[0]<=width-2*margin-24:
                break
            size-=2
        else:
            raise ValueError("Text does not fit")
        h=box[3]-box[1]+24
        draw.rounded_rectangle((margin,y,width-margin,y+h),radius=12,fill=(0,0,0,190))
        draw.text(((width-(box[2]-box[0]))/2-box[0],y+12-box[1]),text,font=face,fill=color)
        return y+h+8
    y=line(title,top,.055)
    y=line(campaign,y,.035)
    end=line(cta,bottom,.04)
    end=line(website,end,.028)
    if y>bottom or end>height*.94:
        raise ValueError("Text exceeds safe area")
    im.save(output)
