import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

def https(value, host=None):
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or (host and u.hostname!=host):
        raise ValueError("Unverified HTTPS URL")
    return value

def transfer(source, output, store, host):
    if not re.fullmatch(r"[a-z0-9-]{1,80}",store) or not host:
        raise ValueError("Store and verified hostname required")
    with Path(source).open("rb") as f:
        raw=f.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:
        raise ValueError("Feed too large")
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    required={"id","title","link","image_link"}
    if not required.issubset(reader.fieldnames or []) or len(set(reader.fieldnames))!=len(reader.fieldnames):
        raise ValueError("Invalid feed headers")
    products=[]
    seen=set()
    for row in reader:
        if len(products)>=50000:
            raise ValueError("Too many products")
        ident=row["id"]
        if not ident or ident in seen or not row["title"]:
            raise ValueError("Missing or duplicate product")
        seen.add(ident)
        products.append(dict(store=store,product_id=ident,title=row["title"],url=https(row["link"],host),image_url=https(row["image_link"]),group_id=row.get("item_group_id",""),description=row.get("description","")))
    if not products:
        raise ValueError("Empty feed")
    result=dict(schema_version=1,store=store,source_sha256=hashlib.sha256(raw).hexdigest(),products=products)
    with Path(output).open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--store",required=True)
    p.add_argument("--host",required=True)
    a=p.parse_args()
    result=transfer(**vars(a))
    print(json.dumps({"count":len(result["products"]),"source_sha256":result["source_sha256"]}))

if __name__=="__main__":
    main()
