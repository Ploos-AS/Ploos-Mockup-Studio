"""Local virtual fashion model registry; imports are pending review."""
import argparse
import hashlib
import io
import json
import re
import sqlite3
import zipfile
from pathlib import Path

from PIL import Image

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 12_000_000


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value):
        raise ValueError("Invalid identity ID")
    return value


def required(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise ValueError("Required metadata must contain 1–500 characters")
    return value.strip()


def operate(database, action, identity=None, name=None, source=None,
            provider=None, license=None, garment=None, color=None,
            pose=None, scene=None, digest=None, output=None, status=None, note=None, description=None, prompt=None):
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS virtual_identities (id TEXT PRIMARY KEY, name TEXT NOT NULL)")
        db.execute("""CREATE TABLE IF NOT EXISTS virtual_photos (
            digest TEXT PRIMARY KEY, identity TEXT NOT NULL REFERENCES virtual_identities(id),
            metadata TEXT NOT NULL, data BLOB NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS virtual_profiles (
            identity TEXT PRIMARY KEY REFERENCES virtual_identities(id),
            description TEXT NOT NULL, prompt TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS virtual_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            identity TEXT NOT NULL REFERENCES virtual_identities(id),
            action TEXT NOT NULL, digest TEXT, details TEXT NOT NULL)""")
        def audit(person, event, photo=None, **details):
            db.execute("INSERT INTO virtual_audit(identity,action,digest,details) VALUES (?,?,?,?)",
                       (person,event,photo,json.dumps(details)))
        if action == "list-audit":
            query = "SELECT id,occurred_at,identity,action,digest,details FROM virtual_audit"
            args = ()
            if identity is not None:
                query += " WHERE identity=?"
                args = (identifier(identity),)
            return [dict(id=i,occurred_at=t,identity=p,action=a,digest=d,details=json.loads(v))
                    for i,t,p,a,d,v in db.execute(query+" ORDER BY id DESC LIMIT 500",args)]
        if action in ("set-profile", "get-profile"):
            identity = identifier(identity)
            if not db.execute("SELECT 1 FROM virtual_identities WHERE id=?", (identity,)).fetchone():
                raise ValueError("Unknown identity")
            if action == "set-profile":
                values = []
                for value in (description, prompt):
                    if not isinstance(value, str) or not value.strip() or len(value) > 12000:
                        raise ValueError("Profile fields must contain 1–12000 characters")
                    values.append(value.strip())
                db.execute("""INSERT INTO virtual_profiles VALUES (?,?,?)
                    ON CONFLICT(identity) DO UPDATE SET description=excluded.description,
                    prompt=excluded.prompt""", (identity, *values))
                audit(identity,"profile-updated")
            row = db.execute("SELECT description,prompt FROM virtual_profiles WHERE identity=?", (identity,)).fetchone()
            if row is None:
                raise ValueError("Profile not configured")
            return dict(identity=identity, description=row[0], prompt=row[1])
        if action == "add-identity":
            meta = dict(id=identifier(identity), name=required(name))
            db.execute("INSERT INTO virtual_identities VALUES (?,?)", (meta["id"], meta["name"]))
            audit(meta["id"],"identity-created",name=meta["name"])
            return meta
        if action == "list-identities":
            return [dict(id=i, name=n) for i,n in db.execute("SELECT id,name FROM virtual_identities ORDER BY id")]
        if action == "import-photo":
            identity = identifier(identity)
            if not db.execute("SELECT 1 FROM virtual_identities WHERE id=?", (identity,)).fetchone():
                raise ValueError("Unknown identity")
            meta = {k: required(v) for k,v in dict(provider=provider, license=license,
                    garment=garment, color=color, pose=pose, scene=scene).items()}
            with Path(source).open("rb") as f:
                data = f.read(MAX_BYTES + 1)
            if not data or len(data) > MAX_BYTES:
                raise ValueError("Invalid photo size")
            with Image.open(io.BytesIO(data)) as im:
                if im.format not in ("PNG", "JPEG", "WEBP") or im.width * im.height > MAX_PIXELS or getattr(im, "n_frames", 1) != 1:
                    raise ValueError("Expected single PNG/JPEG/WebP up to 12 MP")
                im.load()
                meta.update(format=im.format, width=im.width, height=im.height)
            digest = hashlib.sha256(data).hexdigest()
            meta.update(digest=digest, identity=identity, review_status="pending", size=len(data))
            db.execute("INSERT INTO virtual_photos VALUES (?,?,?,?)", (digest, identity, json.dumps(meta), data))
            audit(identity,"photo-imported",digest,provider=meta["provider"],license=meta["license"])
            return meta
        if action == "import-package":
            with zipfile.ZipFile(source) as archive:
                entries = archive.infolist()
                names = [entry.filename for entry in entries]
                if len(entries) > 103 or len(set(names)) != len(names) or sum(e.file_size for e in entries) > 256 * 1024 * 1024:
                    raise ValueError("Invalid package limits")
                def read(name, limit):
                    info = archive.getinfo(name)
                    if info.file_size > limit:
                        raise ValueError("Package entry too large")
                    return archive.read(info)
                manifest = json.loads(read("character.json", 1024 * 1024))
                if manifest.get("schema_version") != 1:
                    raise ValueError("Unsupported package version")
                identity = identifier(manifest.get("identity"))
                name = required(manifest.get("name"))
                description = read("description.txt", 48000).decode("utf-8").strip()
                prompt = read("prompt.txt", 48000).decode("utf-8").strip()
                if not description or not prompt or max(len(description), len(prompt)) > 12000:
                    raise ValueError("Invalid profile")
                photos = manifest.get("photos")
                if not isinstance(photos, list) or not 1 <= len(photos) <= 100:
                    raise ValueError("Invalid reference count")
                expected = {"character.json", "description.txt", "prompt.txt"}
                db.execute("INSERT INTO virtual_identities VALUES (?,?)", (identity, name))
                db.execute("INSERT INTO virtual_profiles VALUES (?,?,?)", (identity, description, prompt))
                for photo in photos:
                    key = photo.get("digest")
                    fmt = photo.get("format")
                    ext = {"PNG":"png", "JPEG":"jpg", "WEBP":"webp"}.get(fmt)
                    if not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key) or ext is None:
                        raise ValueError("Invalid photo identifier")
                    path = "references/" + key + "." + ext
                    if photo.get("path") != path or path in expected or photo.get("identity") != identity:
                        raise ValueError("Invalid reference path or identity")
                    expected.add(path)
                    data = read(path, MAX_BYTES)
                    if hashlib.sha256(data).hexdigest() != key:
                        raise ValueError("Photo integrity failure")
                    with Image.open(io.BytesIO(data)) as im:
                        if im.format != fmt or im.width * im.height > MAX_PIXELS or getattr(im, "n_frames", 1) != 1:
                            raise ValueError("Invalid reference image")
                        im.load()
                        meta = dict(format=fmt, width=im.width, height=im.height)
                    for field in ("provider", "license", "garment", "color", "pose", "scene"):
                        meta[field] = required(photo.get(field))
                    meta.update(digest=key, identity=identity, review_status="pending", size=len(data))
                    db.execute("INSERT INTO virtual_photos VALUES (?,?,?,?)", (key, identity, json.dumps(meta), data))
                if set(names) != expected:
                    raise ValueError("Unexpected package entries")
                audit(identity,"package-imported",count=len(photos))
                for photo in photos:
                    audit(identity,"photo-imported",photo["digest"],source="package")
                return dict(identity=identity, imported=len(photos), review_status="pending")
        if action == "export-package":
            identity = identifier(identity)
            person = db.execute("SELECT name FROM virtual_identities WHERE id=?", (identity,)).fetchone()
            profile = db.execute("SELECT description,prompt FROM virtual_profiles WHERE identity=?", (identity,)).fetchone()
            if person is None or profile is None:
                raise ValueError("Identity and profile required")
            manifest = dict(schema_version=1, identity=identity, name=person[0], photos=[])
            # Spool to disk to avoid holding the entire package in memory.
            import tempfile
            import shutil
            with tempfile.TemporaryFile() as spool:
                with zipfile.ZipFile(spool, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("description.txt", profile[0])
                    archive.writestr("prompt.txt", profile[1])
                    total = len(profile[0].encode("utf-8")) + len(profile[1].encode("utf-8"))
                    for key, raw, data in db.execute("SELECT digest,metadata,data FROM virtual_photos WHERE identity=? ORDER BY digest", (identity,)):
                        meta = json.loads(raw)
                        if hashlib.sha256(data).hexdigest() != key or meta.get("digest") != key:
                            raise ValueError("Photo integrity failure")
                        if meta.get("review_status") != "approved":
                            continue
                        ext = {"PNG":"png", "JPEG":"jpg", "WEBP":"webp"}.get(meta.get("format"))
                        if ext is None:
                            raise ValueError("Unknown photo format")
                        path = "references/" + key + "." + ext
                        total += len(data)
                        if len(manifest["photos"]) >= 100 or total > 256 * 1024 * 1024:
                            raise ValueError("Package exceeds import limits")
                        archive.writestr(path, data)
                        manifest["photos"].append(dict(meta, path=path))
                    if not manifest["photos"]:
                        raise ValueError("No approved references")
                    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")
                    if len(manifest_bytes) > 1024 * 1024 or total + len(manifest_bytes) > 256 * 1024 * 1024:
                        raise ValueError("Package exceeds import limits")
                    archive.writestr("character.json", manifest_bytes)
                spool.seek(0)
                with Path(output).open("xb") as target:
                    shutil.copyfileobj(spool, target)
            return manifest
        if action in ("extract-photo", "review-photo", "thumbnail-photo"):
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Invalid photo digest")
            row = db.execute("SELECT metadata,data FROM virtual_photos WHERE digest=?", (digest,)).fetchone()
            if row is None:
                raise ValueError("Unknown photo")
            meta, data = json.loads(row[0]), row[1]
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Photo integrity failure")
            if action == "thumbnail-photo":
                from PIL import ImageOps
                import base64
                with Image.open(io.BytesIO(data)) as im:
                    im = ImageOps.exif_transpose(im)
                    im.thumbnail((480, 480))
                    buffer = io.BytesIO()
                    im.convert("RGB").save(buffer, format="JPEG", quality=85)
                return dict(image=base64.b64encode(buffer.getvalue()).decode("ascii"))
            if action == "extract-photo":
                with Path(output).open("xb") as target:
                    target.write(data)
                return meta
            if status not in ("approved", "rejected", "pending"):
                raise ValueError("Invalid review status")
            previous = meta["review_status"]
            meta.update(review_status=status, review_note=required(note))
            db.execute("UPDATE virtual_photos SET metadata=? WHERE digest=?", (json.dumps(meta), digest))
            audit(meta["identity"],"photo-reviewed",digest,previous=previous,status=status,note=meta["review_note"])
            return meta
        if action == "list-photos":
            if identity is None:
                rows = db.execute("SELECT metadata FROM virtual_photos ORDER BY digest")
            else:
                rows = db.execute("SELECT metadata FROM virtual_photos WHERE identity=? ORDER BY digest", (identifier(identity),))
            return [json.loads(row[0]) for row in rows]
        raise ValueError("Unknown action")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--database", required=True)
    sub = p.add_subparsers(dest="action", required=True)
    add = sub.add_parser("add-identity")
    add.add_argument("identity")
    add.add_argument("--name", required=True)
    sub.add_parser("list-identities")
    sub.add_parser("list-audit").add_argument("--identity")
    photo = sub.add_parser("import-photo")
    photo.add_argument("identity")
    photo.add_argument("source")
    for field in ("provider", "license", "garment", "color", "pose", "scene"):
        photo.add_argument("--" + field, required=True)
    sub.add_parser("list-photos").add_argument("--identity")
    extract = sub.add_parser("extract-photo")
    extract.add_argument("digest")
    extract.add_argument("output")
    review = sub.add_parser("review-photo")
    review.add_argument("digest")
    review.add_argument("--status", choices=["approved", "rejected", "pending"], required=True)
    review.add_argument("--note", required=True)
    profile = sub.add_parser("set-profile")
    profile.add_argument("identity")
    profile.add_argument("--description", required=True)
    profile.add_argument("--prompt", required=True)
    sub.add_parser("get-profile").add_argument("identity")
    package = sub.add_parser("export-package")
    package.add_argument("identity")
    package.add_argument("output")
    package_import = sub.add_parser("import-package")
    package_import.add_argument("source")
    sub.add_parser("thumbnail-photo").add_argument("digest")
    print(json.dumps(operate(**vars(p.parse_args())), indent=2))


if __name__ == "__main__":
    main()
