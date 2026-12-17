import tempfile
import unittest
from pathlib import Path
from renderer.commerce_connector import transfer

class CommerceTests(unittest.TestCase):
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/"feed.csv"
            src.write_text("id,title,link,image_link,item_group_id\n1,Cat,https://shop.example/p,https://images.example/a.png,g1\n")
            out=root/"catalog.json"
            result=transfer(src,out,"cattees","shop.example")
            self.assertEqual(result["products"][0]["group_id"],"g1")
            with self.assertRaises(FileExistsError):
                transfer(src,out,"cattees","shop.example")
            with self.assertRaises(ValueError):
                transfer(src,root/"bad.json","cattees","wrong.example")
