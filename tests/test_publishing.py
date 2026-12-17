import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from renderer.publishing import operate

class PublishingTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=root/"db.sqlite"
            package=root/"package.zip"
            with zipfile.ZipFile(package,"w") as z:
                z.writestr("square/video.mp4",b"fixture")
                z.writestr("manifest.json",json.dumps({"schema_version":1,"files":[{"path":"square/video.mp4","sha256":hashlib.sha256(b"fixture").hexdigest()}]}))
            def add():
                return operate(db,"add",package=package,platform="pinterest",account="test")
            job=add()["id"]
            self.assertEqual(add()["id"],job)
            with self.assertRaises(ValueError):
                operate(db,"dry-run",job=job)
            self.assertEqual(operate(db,"approve",job=job)["state"],"approved")
            self.assertEqual(operate(db,"dry-run",job=job)["state"],"simulated")
            self.assertEqual(len(operate(db,"audit",job=job)),3)
            other=operate(db,"add",package=package,platform="youtube",account="test")["id"]
            with zipfile.ZipFile(package,"a") as z:
                z.writestr("extra.txt","changed")
            with self.assertRaises(ValueError):
                operate(db,"approve",job=other)
