"""Run against a disposable Compose studio, never a production database."""
import io
import json
import urllib.request
import urllib.error
import urllib.parse
import uuid
import zipfile
import struct
import zlib

BASE = "http://127.0.0.1:8080"
ID = "smoke-" + uuid.uuid4().hex
def request(path, data=None, content_type=None, expected=200, origin=BASE):
    headers = {"Origin": origin, "X-Studio-Render": "1"}
    if content_type:
        headers["Content-Type"] = content_type
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE+path, data=data, headers=headers), timeout=100) as response:
            assert response.status == expected, response.status
            return response.read()
    except urllib.error.HTTPError as error:
        assert error.code == expected, (error.code, error.read())
        return b""

def form(**fields):
    return urllib.parse.urlencode(fields).encode()

def post(expected=200, **fields):
    return request("/models", form(identity=ID, **fields), "application/x-www-form-urlencoded", expected)

def upload(path, fields, key, filename, payload):
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in (fields.items() if isinstance(fields, dict) else fields):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for key, filename, payload in ([(key, filename, payload)] if isinstance(key, str) else key):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()+payload+b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return request(path, b"".join(parts), "multipart/form-data; boundary="+boundary)

def chunk(kind, data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
png = b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",32,48,8,2,0,0,0))+chunk(b"IDAT",zlib.compress((b"\0"+b"\xff"*96)*48))+chunk(b"IEND",b"")
import hashlib
digest = hashlib.sha256(png).hexdigest()
assert b"Virtual Fashion Studio" in request("/models")
request("/models",form(action="add-identity",identity=ID,name="Fixture"),"application/x-www-form-urlencoded",403,origin="https://example.invalid")
assert b"Fixture" in post(action="add-identity",name="Fixture")
assert b"Test portrait" in post(action="set-profile",description="Synthetic fixture",prompt="Test portrait")
page=upload("/models",dict(action="import-photo",identity=ID,provider="Fixture",license="Test only",garment="shirt",color="white",pose="front",scene="studio"),"photo","fixture.png",png)
assert digest.encode() in page
assert request("/models?photo="+digest).startswith(b"\xff\xd8")
assert request("/models?photo="+digest+"&original=1")==png
request("/models?photo="+digest+"&mockup=1",expected=403)
assert b"Use in Template Editor" in post(action="review-photo",digest=digest,status="approved",note="Fixture approved")
assert request("/models?photo="+digest+"&mockup=1").startswith(b"\x89PNG")
package=request("/models?export="+ID)
with zipfile.ZipFile(io.BytesIO(package)) as archive:
    manifest=json.loads(archive.read("character.json"))
    assert manifest["identity"]==ID
    assert len(manifest["photos"])==1
assert b"loadModelReference" in request("/")
print("Model management HTTP lifecycle passed")

# Save a verified model-backed template and inspect authoritative metadata.
import base64
base = request("/models?photo="+digest+"&mockup=1")
template = dict(id=ID, product_type="t-shirt", canvas_width=32, canvas_height=48,
                print_quad=[[8,10],[24,10],[24,32],[8,32]], model_reference=digest,
                attribution="Untrusted client attribution", license="Untrusted client license")
def save_template(cfg, image, expected=200):
    return request("/api/templates", json.dumps(dict(template=cfg,image=base64.b64encode(image).decode())).encode(),
                   "application/json", expected)
art = b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",32,48,8,2,0,0,0))+chunk(b"IDAT",zlib.compress((b"\0"+b"\x00"*96)*48))+chunk(b"IEND",b"")
save_template(dict(template,id=ID+"-bad"),art,400)
save_template(template,base)
stored=next(t for t in json.loads(request("/api/templates")) if t["id"]==ID)
assert stored["model_reference"]==digest
assert stored["model_provenance"]["identity"]==ID
assert stored["model_provenance"]["provider"]=="Fixture"
assert stored["license"]=="Test only"
stored_base=request("/api/templates?id="+ID)
rendered=upload("/api/render",dict(template=json.dumps(stored)),[("base","base.png",stored_base),("artwork","art.png",art)],None,None)
assert rendered.startswith(b"\x89PNG")
assert struct.unpack(">II",rendered[16:24])==(32,48)
presets=[("pinterest-pin",(1000,1500)),("facebook-portrait",(1080,1350)),("instagram-portrait",(1080,1350))]
for preset, dimensions in presets:
    result=upload("/api/social",dict(presets=preset,mode="fit",format="png",background="#ffffff"),"image","mockup.png",rendered)
    assert result.startswith(b"\x89PNG"), preset
    assert struct.unpack(">II",result[16:24])==dimensions, preset
print("Model to template to render to social export passed")

# Revocation blocks retrieval while retaining the historical manifest.
post(action="review-photo",digest=digest,status="rejected",note="Fixture revoked")
request("/api/templates?id="+ID,expected=400)
request("/models?photo="+digest+"&mockup=1",expected=403)
assert any(t["id"]==ID for t in json.loads(request("/api/templates")))
post(action="review-photo",digest=digest,status="approved",note="Fixture reinstated")
assert request("/api/templates?id="+ID).startswith(b"\x89PNG")
print("Model revocation and reinstatement passed")

# Browser audit history must show the model's recorded review transitions.
history=request("/models?id="+ID)
for marker in (b"Activity history",b"identity-created",b"profile-updated",b"photo-imported",b"photo-reviewed",b"Fixture revoked",b"Fixture reinstated"):
    assert marker in history, marker
assert b"Activity history unavailable" not in history
print("Model audit history browser endpoint passed")
