from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image, ImageOps, ImageDraw, ImageFont
import re

def logo_image(path, size, opacity=1):
    if not 0.1<=opacity<=1 or Path(path).stat().st_size>10*1024*1024:
        raise ValueError("Invalid logo or opacity")
    with Image.open(path) as im:
        if im.format!="PNG" or im.width*im.height>12000000:
            raise ValueError("Logo must be PNG under 12 MP")
        result=ImageOps.contain(im.convert("RGBA"),size)
    result.putalpha(result.getchannel("A").point(lambda a:round(a*opacity)))
    return result

def watermark(canvas, path, position="top-right", opacity=0.8):
    if position not in ("top-left","top-right","bottom-left","bottom-right"):
        raise ValueError("Invalid logo position")
    w,h=canvas.size
    logo=logo_image(path,(int(w*.18),int(h*.10)),opacity)
    x=int(w*.08) if position.endswith("left") else int(w*.92)-logo.width
    y=int(h*.03) if position.startswith("top") else int(h*.97)-logo.height
    canvas.alpha_composite(logo,(x,y))

def end_card(output,width,height,logo=None,website="",cta="Shop now",qr_url="",background="#202020",color="#ffffff",font=None):
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in (background,color)):
        raise ValueError("Invalid colors")
    if font and Path(font).stat().st_size>10*1024*1024:
        raise ValueError("Font too large")
    im=Image.new("RGBA",(width,height),background)
    draw=ImageDraw.Draw(im)
    if logo:
        mark=logo_image(logo,(int(width*.5),int(height*.2)))
        im.alpha_composite(mark,((width-mark.width)//2,int(height*.12)))
    for text,y in ((cta,.40),(website,.52)):
        if len(text)>160 or any(ord(c)<32 for c in text):
            raise ValueError("Invalid end card text")
        if not text: continue
        for size in range(int(min(width,height)*.06),11,-2):
            face=ImageFont.truetype(font,size) if font else ImageFont.load_default(size=size)
            if draw.textlength(text,font=face)<=width*.84: break
        else: raise ValueError("Text does not fit")
        draw.text((width/2,height*y),text,font=face,fill=color,anchor="mm")
    if qr_url:
        import qrcode
        u=urlsplit(qr_url)
        if len(qr_url)>500 or u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("QR requires HTTPS URL")
        qr=qrcode.QRCode(box_size=1,border=4)
        qr.add_data(qr_url)
        qr.make(fit=True)
        img=qr.make_image().convert("RGBA")
        scale=int(min(width*.35,height*.24))//img.width
        if scale<3: raise ValueError("QR too dense")
        img=img.resize((img.width*scale,img.height*scale),Image.Resampling.NEAREST)
        im.alpha_composite(img,((width-img.width)//2,int(height*.64)))
    im.convert("RGB").save(output)
