import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from renderer.facebook import plan

class FacebookTests(unittest.TestCase):
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            for preset,ext,operation in (("facebook-portrait","png","photo_post"),("square","mp4","video_post"),("facebook-reels","mp4","reel_post")):
                package=Path(tmp)/(preset+".zip")
                path="media."+ext
                product={"product_id":"p1","store":"test","title":"Test","url":"https://example.com/product"}
                row={"preset":preset,"path":path,"sha256":hashlib.sha256(b"fixture").hexdigest()}
                with zipfile.ZipFile(package,"w") as z:
                    z.writestr(path,b"fixture")
                    z.writestr("product.json",json.dumps(product))
                    z.writestr("manifest.json",json.dumps({"schema_version":1,"product_id":"p1","store":"test","files":[row]}))
                    z.writestr("captions.txt","New design")
                    z.writestr("hashtags.txt","#design")
                    z.writestr("alt-text.txt","Product design")
                result=plan(package,"123",preset)
                self.assertFalse(result["network_enabled"])
                self.assertEqual(result["operation"],operation)
                self.assertIn(product["url"],result["caption"])
                with self.assertRaises(ValueError):
                    plan(package,"invalid",preset)
