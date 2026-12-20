import tempfile
import unittest
import sqlite3
from pathlib import Path
from PIL import Image
from renderer.models import operate
from renderer.backup import copy_database, verify

class BackupTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=root/"studio.sqlite3"
            photo=root/"ref.png"
            Image.new("RGB",(32,48),"white").save(photo)
            operate(db,"add-identity",identity="alex",name="Alex")
            operate(db,"import-photo",identity="alex",source=photo,provider="Fixture",license="Test",garment="shirt",color="white",pose="front",scene="studio")
            backup=root/"backup.sqlite3"
            restored=root/"restored.sqlite3"
            self.assertEqual(copy_database(db,backup)["verified_references"],1)
            self.assertEqual(copy_database(backup,restored)["verified_references"],1)
            self.assertEqual(operate(db,"list-photos"),operate(restored,"list-photos"))
            with self.assertRaises(FileExistsError):
                copy_database(db,backup)
            with sqlite3.connect(restored) as conn:
                conn.execute("UPDATE virtual_photos SET data=?", (b"bad",))
            with self.assertRaises(ValueError):
                verify(restored)
            with self.assertRaises(ValueError):
                copy_database(restored,root/"invalid.sqlite3")
            self.assertFalse((root/"invalid.sqlite3").exists())
