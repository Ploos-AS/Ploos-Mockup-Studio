import tempfile
import unittest
from pathlib import Path
from psd_tools import PSDImage
from renderer.psd_import import inspect

class PSDTests(unittest.TestCase):
    def test_inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"sample.psd"
            PSDImage.new(mode="RGB",size=(100,80),color=(255,255,255)).save(src)
            original=src.read_bytes()
            report=inspect(src,root/"imported")
            self.assertEqual((report["width"],report["height"]),(100,80))
            self.assertTrue((root/"imported"/"base.png").is_file())
            self.assertEqual(src.read_bytes(),original)
            with self.assertRaises(FileExistsError):
                inspect(src,root/"imported")
            bad=root/"bad.psd"
            bad.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                inspect(bad,root/"bad")
