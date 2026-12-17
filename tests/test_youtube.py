import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from renderer.youtube import plan

class YouTubeTests(unittest.TestCase):
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            for preset in ("youtube-shorts","youtube-landscape"):
                package=Path(tmp)/(preset+".zip")
                product=dict(product_id="p1",store="test",title="Test",url="https://example.com/product")
                row=dict(preset=preset,path="video.mp4",sha256=hashlib.sha256(b"video").hexdigest(),thumbnail="thumb.jpg",thumbnail_sha256=hashlib.sha256(b"thumb").hexdigest(),duration=5,audio_license=None)
                with zipfile.ZipFile(package,"w") as z:
                    z.writestr("video.mp4",b"video")
                    z.writestr("thumb.jpg",b"thumb")
                    z.writestr("product.json",json.dumps(product))
                    z.writestr("manifest.json",json.dumps(dict(schema_version=1,product_id="p1",store="test",files=[row])))
                    z.writestr("captions.txt","New design")
                    z.writestr("hashtags.txt","#design #design")
                    z.writestr("alt-text.txt","Product design")
                result=plan(package,"UC"+"a"*22,preset)
                self.assertFalse(result["network_enabled"])
                self.assertEqual(result["metadata"]["privacy"],"private")
                self.assertEqual(result["metadata"]["audience"],"unspecified")
                self.assertEqual(result["metadata"]["tags"],["design"])
                with self.assertRaises(ValueError):
                    plan(package,"invalid",preset)
