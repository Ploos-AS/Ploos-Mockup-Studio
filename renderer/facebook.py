import argparse
import json
from renderer.meta import prepare

PROFILES={"facebook-portrait":"image","facebook-square":"image","facebook-landscape":"image","facebook-reels":"reel","square":"video"}

def plan(package,page,preset="facebook-portrait"):
    result=prepare(package,page,preset,PROFILES)
    result.update(platform="facebook",destination_type="page",operation={"image":"photo_post","video":"video_post","reel":"reel_post"}[result["media"]["kind"]])
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("package")
    p.add_argument("--page",required=True)
    p.add_argument("--preset",choices=PROFILES,default="facebook-portrait")
    print(json.dumps(plan(**vars(p.parse_args())),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
