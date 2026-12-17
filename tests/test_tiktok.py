import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from renderer.tiktok import plan

class TikTokTests(unittest.TestCase):
    def test_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            package=Path(tmp)/"video.zip"
            product=dict(product_id="p1",store="test",title="Test",url="https://example.com/product")
            row=dict(preset="tiktok",path="video.mp4",sha256=hashlib.sha256(b"video").hexdigest(),duration=5,audio_license="Synthetic silence")
            with zipfile.ZipFile(package,"w") as z:
                z.writestr("video.mp4",b"video")
                z.writestr("product.json",json.dumps(product))
                z.writestr("manifest.json",json.dumps(dict(schema_version=1,product_id="p1",store="test",files=[row])))
                z.writestr("captions.txt","New design")
                z.writestr("hashtags.txt","#design")
                z.writestr("alt-text.txt","Product design")
            result=plan(package,"test")
            self.assertFalse(result["network_enabled"])
            self.assertTrue(result["review_required"])
            self.assertEqual(result["settings"]["privacy"],"private")
            self.assertEqual(result["settings"]["commercial"],"unspecified")
            self.assertFalse(result["settings"]["duet"])
            reviewed=plan(package,"test",commercial="own-brand",ai="yes",comments=True)
            self.assertEqual(reviewed["settings"]["ai_generated"],"yes")
            self.assertTrue(reviewed["settings"]["comments"])
            self.assertEqual(reviewed["media"]["audio_license"],"Synthetic silence")
            with self.assertRaises(ValueError):
                plan(package,"test",commercial="invalid")
