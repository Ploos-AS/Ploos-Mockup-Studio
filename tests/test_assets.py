import tempfile
import unittest
import sqlite3
from pathlib import Path
from PIL import Image
from renderer.assets import operate

class AssetTests(unittest.TestCase):
    def test_logo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=root/"assets.sqlite3"
            src=root/"logo.png"
            Image.new("RGBA",(100,100),"red").save(src)
            kwargs=dict(source=src,kind="logo",name="Test",license="Test fixture")
            meta=operate(db,"add",**kwargs)
            self.assertEqual(operate(db,"list"),[meta])
            with self.assertRaises(sqlite3.IntegrityError):
                operate(db,"add",**kwargs)
            out=root/"copy.png"
            operate(db,"extract",digest=meta["digest"],output=out)
            self.assertEqual(src.read_bytes(),out.read_bytes())
            with self.assertRaises(FileExistsError):
                operate(db,"extract",digest=meta["digest"],output=out)
            with self.assertRaises(ValueError):
                operate(db,"add",source=src,kind="font",name="Bad",license="Test")
