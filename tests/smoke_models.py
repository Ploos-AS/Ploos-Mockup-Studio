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
    headers = {"Origin": origin}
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
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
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
