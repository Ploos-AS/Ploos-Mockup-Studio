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
