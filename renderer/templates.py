import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageChops
from renderer.__main__ import Image as _limited_image

MAX_PIXELS = 12_000_000

def check_size(im):
    if im.width * im.height > MAX_PIXELS:
        raise ValueError('Image exceeds pixel limit')

def displace(layer, map_image, strength):
    if not np.isfinite(strength) or not 0 <= strength <= 64:
        raise ValueError('Displacement strength must be 0–64 pixels')
    # RGB map: red/green encode inverse X/Y offsets, 128 is neutral.
    field = np.asarray(map_image.convert('RGB'), dtype=np.float32)
    src = np.asarray(layer.convert('RGBa'), dtype=np.float32)
    h, w = src.shape[:2]
    out = np.zeros((h,w,4), dtype=np.uint8)
    for start in range(0,h,128):
        end = min(h,start+128)
        yy, xx = np.mgrid[start:end,0:w]
        x = xx + (field[start:end,:,0]-128)*strength/128
        y = yy + (field[start:end,:,1]-128)*strength/128
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x-x0, y-y0
        acc = np.zeros((end-start,w,4),dtype=np.float32)
        for dx,dy,weight in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
            ix,iy = x0+dx,y0+dy
            valid = (ix>=0)&(ix<w)&(iy>=0)&(iy<h)
            acc += src[np.clip(iy,0,h-1),np.clip(ix,0,w-1)]*(weight*valid)[...,None]
        out[start:end] = np.clip(np.rint(acc),0,255).astype(np.uint8)
    return Image.frombytes('RGBa',(w,h),out.tobytes()).convert('RGBA')

def render_template(manifest, artwork, output):
    manifest, artwork, output = map(Path, (manifest, artwork, output))
    root = manifest.resolve().parent
    cfg = json.loads(manifest.read_text())
    if cfg.get("schema_version") != 1:
        raise ValueError("Unsupported template version")
    def asset(name):
        p = (root / cfg["assets"][name]).resolve()
        if not p.is_relative_to(root):
            raise ValueError("Asset outside template")
        return p
    paths = {k: asset(k) for k in cfg["assets"]}
    if output.resolve() in {manifest.resolve(), artwork.resolve(), *paths.values()}:
        raise ValueError("Output overlaps input")
    if output.suffix.lower() != ".png":
        raise ValueError("Output must be PNG")
    with Image.open(paths["base"]) as im:
        check_size(im)
        base = ImageOps.exif_transpose(im).convert("RGBA")
    if base.size != (cfg["canvas_width"], cfg["canvas_height"]):
        raise ValueError("Canvas mismatch")
    q = np.asarray(cfg["print_quad"], dtype=float)
    if q.shape != (4,2) or not np.isfinite(q).all():
        raise ValueError("Invalid print quad")
    edges = np.roll(q,-1,axis=0)-q
    nxt = np.roll(edges,-1,axis=0)
    cross = edges[:,0]*nxt[:,1]-edges[:,1]*nxt[:,0]
    if not (cross > 0).all() or (q < 0).any() or (q > np.array(base.size)).any():
        raise ValueError("Print quad must be clockwise, convex and within canvas")
    w = max(1, round((np.linalg.norm(edges[0])+np.linalg.norm(edges[2]))/2))
    h = max(1, round((np.linalg.norm(edges[1])+np.linalg.norm(edges[3]))/2))
    if w*h > MAX_PIXELS:
        raise ValueError('Print area exceeds pixel limit')
    with Image.open(artwork) as im:
        check_size(im)
        if im.format != "PNG":
            raise ValueError("Artwork must be PNG")
        art = ImageOps.contain(im.convert("RGBA"), (w,h), Image.Resampling.LANCZOS)
    layer = Image.new("RGBA",(w,h))
    layer.alpha_composite(art,((w-art.width)//2,(h-art.height)//2))
    rows, rhs = [], []
    for (x,y),(u,v) in zip(q,[(0,0),(w,0),(w,h),(0,h)]):
        rows.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        rhs.extend([u,v])
    coeff = np.linalg.solve(rows,rhs)
    warped = layer.convert("RGBa").transform(base.size,Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC).convert("RGBA")
    def gray(key):
        with Image.open(paths[key]) as im:
            if im.size != base.size:
                raise ValueError("Map dimensions must match canvas")
            return im.convert("L")
    if "displacement" in paths:
        with Image.open(paths["displacement"]) as im:
            if im.size != base.size:
                raise ValueError("Map dimensions must match canvas")
            warped = displace(warped, im, float(cfg.get("displacement_strength", 8)))
    if "mask" in paths:
        warped.putalpha(ImageChops.multiply(warped.getchannel("A"),gray("mask")))
    if "shading" in paths:
        rgba = np.asarray(warped).copy()
        factor = np.asarray(gray("shading"),dtype=float)/128
        rgba[:,:,:3] = np.clip(rgba[:,:,:3]*factor[:,:,None],0,255).astype("uint8")
        warped = Image.fromarray(rgba)
    base.alpha_composite(warped)
    with output.open("xb") as f:
        base.save(f,format="PNG")
