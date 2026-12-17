import argparse
import json
from renderer.meta import prepare

PROFILES={"instagram-portrait":"image","instagram-square":"image","instagram-reels":"reel"}

def plan(package,account,preset="instagram-portrait"):
    result=prepare(package,account,preset,PROFILES)
    result.update(platform="instagram",destination_type="professional_account",operation="reel_post" if preset=="instagram-reels" else "photo_post")
    return result

def carousel(packages,account,preset="instagram-portrait"):
    if preset not in ("instagram-portrait","instagram-square") or not 2<=len(packages)<=10:
        raise ValueError("Choose 2–10 image packages with one common profile")
    items=[plan(p,account,preset) for p in packages]
    if len({p["media"]["sha256"] for p in items})!=len(items):
        raise ValueError("Duplicate carousel media")
    if len({p["product_url"] for p in items})!=1:
        raise ValueError("Carousel must describe one product")
    return dict(schema_version=1,platform="instagram",mode="dry-run",network_enabled=False,account_id=account,destination_type="professional_account",operation="carousel_post",preset=preset,caption=items[0]["caption"],product_url=items[0]["product_url"],items=[dict(package_sha256=p["package_sha256"],media=p["media"],alt_text=p["alt_text"]) for p in items])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("package",nargs="+")
    p.add_argument("--account",required=True)
    p.add_argument("--preset",choices=PROFILES,default="instagram-portrait")
    p.add_argument("--carousel",action="store_true")
    a=p.parse_args()
    if a.carousel:
        result=carousel(a.package,a.account,a.preset)
    else:
        if len(a.package)!=1: p.error("Choose one package or --carousel")
        result=plan(a.package[0],a.account,a.preset)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
