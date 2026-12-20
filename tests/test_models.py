import sqlite3
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from renderer.models import operate


class ModelTests(unittest.TestCase):
    def test_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "studio.sqlite3"
            src = root / "model.png"
            Image.new("RGB", (100, 120), "white").save(src)
            identity = operate(db, "add-identity", identity="model-001", name="Fictional model")
            self.assertEqual(operate(db, "list-identities"), [identity])
            kwargs = dict(identity="model-001", source=src, provider="Test fixture",
                          license="Synthetic test fixture", garment="shirt-001",
                          color="white", pose="front", scene="studio")
            meta = operate(db, "import-photo", **kwargs)
            self.assertEqual(meta["review_status"], "pending")
            self.assertEqual(meta["width"], 100)
            self.assertEqual(operate(db, "list-photos", identity="model-001"), [meta])
            with self.assertRaises(sqlite3.IntegrityError):
                operate(db, "import-photo", **kwargs)
            with self.assertRaises(ValueError):
                operate(db, "import-photo", **dict(kwargs, identity="missing"))
            with self.assertRaises(ValueError):
                operate(db, "import-photo", **dict(kwargs, license=""))
            with self.assertRaises(ValueError):
                operate(db, "add-identity", identity="../bad", name="Invalid")
            gif = root / "bad.gif"
            Image.new("RGB", (10, 10)).save(gif)
            with self.assertRaises(ValueError):
                operate(db, "import-photo", **dict(kwargs, source=gif))
            self.assertEqual(operate(db, "list-photos"), [meta])

    def test_review_and_extract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "studio.sqlite3"
            src = root / "reference.webp"
            Image.new("RGB", (32, 48), "white").save(src)
            operate(db, "add-identity", identity="pvm-001", name="Alex")
            meta = operate(db, "import-photo", identity="pvm-001", source=src,
                           provider="Gemini", license="Test fixture only",
                           garment="shirt", color="white", pose="front", scene="studio")
            digest = meta["digest"]
            self.assertEqual(meta["format"], "WEBP")
            out = root / "copy.webp"
            operate(db, "extract-photo", digest=digest, output=out)
            self.assertEqual(out.read_bytes(), src.read_bytes())
            with self.assertRaises(FileExistsError):
                operate(db, "extract-photo", digest=digest, output=out)
            with self.assertRaises(ValueError):
                operate(db, "review-photo", digest=digest, status="approved", note="")
            for status in ("approved", "rejected", "pending"):
                result = operate(db, "review-photo", digest=digest, status=status, note="Fixture review")
                self.assertEqual(result["review_status"], status)
                self.assertEqual(operate(db, "list-photos")[0], result)
            with self.assertRaises(ValueError):
                operate(db, "review-photo", digest=digest, status="invalid", note="Test")
            with sqlite3.connect(db) as conn:
                conn.execute("UPDATE virtual_photos SET data=? WHERE digest=?", (b"corrupt", digest))
            with self.assertRaises(ValueError):
                operate(db, "extract-photo", digest=digest, output=root / "bad.webp")
            with self.assertRaises(ValueError):
                operate(db, "review-photo", digest=digest, status="approved", note="Test")

    def test_character_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "studio.sqlite3"
            with self.assertRaises(ValueError):
                operate(db, "set-profile", identity="pvm-001", description="Alex", prompt="Portrait")
            operate(db, "add-identity", identity="pvm-001", name="Alex")
            with self.assertRaises(ValueError):
                operate(db, "get-profile", identity="pvm-001")
            profile = operate(db, "set-profile", identity="pvm-001",
                              description="Fictional adult fashion model", prompt="Studio portrait")
            self.assertEqual(operate(db, "get-profile", identity="pvm-001"), profile)
            with self.assertRaises(ValueError):
                operate(db, "set-profile", identity="pvm-001", description="", prompt="Portrait")
            self.assertEqual(operate(db, "get-profile", identity="pvm-001"), profile)
            updated = operate(db, "set-profile", identity="pvm-001",
                              description="Fictional adult fashion model", prompt="Updated portrait")
            self.assertEqual(operate(db, "get-profile", identity="pvm-001"), updated)

    def test_reference_package(self):
        import json
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "studio.sqlite3"
            operate(db, "add-identity", identity="pvm-001", name="Alex")
            operate(db, "set-profile", identity="pvm-001", description="Fictional model", prompt="Portrait")
            photos = []
            for color in ("white", "black", "red"):
                src = root / (color + ".png")
                Image.new("RGB", (32, 48), color).save(src)
                photos.append(operate(db, "import-photo", identity="pvm-001", source=src,
                                      provider="Fixture", license="Test only", garment="shirt",
                                      color=color, pose="front", scene="studio"))
            out = root / "alex.zip"
            with self.assertRaises(ValueError):
                operate(db, "export-package", identity="pvm-001", output=out)
            self.assertFalse(out.exists())
            operate(db, "review-photo", digest=photos[0]["digest"], status="approved", note="Fixture")
            operate(db, "review-photo", digest=photos[1]["digest"], status="rejected", note="Fixture")
            manifest = operate(db, "export-package", identity="pvm-001", output=out)
            self.assertEqual(len(manifest["photos"]), 1)
            with zipfile.ZipFile(out) as archive:
                self.assertEqual(json.loads(archive.read("character.json")), manifest)
                self.assertEqual(archive.read("description.txt"), b"Fictional model")
                self.assertEqual(archive.read("prompt.txt"), b"Portrait")
                self.assertEqual(archive.read(manifest["photos"][0]["path"]), (root / "white.png").read_bytes())
                self.assertEqual(len(archive.namelist()), 4)
            with self.assertRaises(FileExistsError):
                operate(db, "export-package", identity="pvm-001", output=out)

    def test_package_import(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "source.sqlite3"
            dest = root / "dest.sqlite3"
            src = root / "ref.png"
            Image.new("RGB", (32, 48), "white").save(src)
            operate(db, "add-identity", identity="pvm-001", name="Alex")
            operate(db, "set-profile", identity="pvm-001", description="Model", prompt="Portrait")
            photo = operate(db, "import-photo", identity="pvm-001", source=src,
                            provider="Fixture", license="Test only", garment="shirt",
                            color="white", pose="front", scene="studio")
            operate(db, "review-photo", digest=photo["digest"], status="approved", note="Fixture")
            package = root / "model.zip"
            operate(db, "export-package", identity="pvm-001", output=package)
            result = operate(dest, "import-package", source=package)
            self.assertEqual(result["imported"], 1)
            self.assertEqual(operate(dest, "get-profile", identity="pvm-001")["prompt"], "Portrait")
            self.assertEqual(operate(dest, "list-photos")[0]["review_status"], "pending")
            with self.assertRaises(sqlite3.IntegrityError):
                operate(dest, "import-package", source=package)
            self.assertEqual(len(operate(dest, "list-photos")), 1)
            with zipfile.ZipFile(package, "a") as archive:
                archive.writestr("../unexpected.txt", "bad")
            other = root / "other.sqlite3"
            with self.assertRaises(ValueError):
                operate(other, "import-package", source=package)
            self.assertEqual(operate(other, "list-identities"), [])
            self.assertEqual(operate(other, "list-photos"), [])

    def test_audit_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "studio.sqlite3"
            src = root / "ref.png"
            Image.new("RGB", (32,48), "white").save(src)
            operate(db,"add-identity",identity="alex",name="Alex")
            operate(db,"set-profile",identity="alex",description="Model",prompt="Portrait")
            photo=operate(db,"import-photo",identity="alex",source=src,provider="Fixture",license="Test",garment="shirt",color="white",pose="front",scene="studio")
            operate(db,"review-photo",digest=photo["digest"],status="approved",note="Approved")
            operate(db,"review-photo",digest=photo["digest"],status="rejected",note="Rights review")
            events=operate(db,"list-audit",identity="alex")
            self.assertEqual([e["action"] for e in events],["photo-reviewed","photo-reviewed","photo-imported","profile-updated","identity-created"])
            self.assertEqual(events[0]["details"],dict(previous="approved",status="rejected",note="Rights review"))
            with self.assertRaises(ValueError):
                operate(db,"review-photo",digest=photo["digest"],status="approved",note="")
            self.assertEqual(operate(db,"list-audit"),events)
