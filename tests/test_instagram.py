import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from renderer.instagram import plan,carousel

def fixture(root,name,preset,url="https://example.com/product"):
    package=root/(name+".zip")
    data=name.encode()
    path="media.mp4" if preset=="instagram-reels" else "media.png"
    with zipfile.ZipFile(package,"w") as z:
        z.writestr(path,data)
        z.writestr("product.json",json.dumps(dict(product_id="p1",store="test",title="Test",url=url)))
        z.writestr("manifest.json",json.dumps(dict(schema_version=1,product_id="p1",store="test",files=[dict(preset=preset,path=path,sha256=hashlib.sha256(data).hexdigest())])))
        z.writestr("captions.txt","New design")
        z.writestr("hashtags.txt","#design")
        z.writestr("alt-text.txt","Product design")
    return package

class InstagramTests(unittest.TestCase):
    def test_plans(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=fixture(root,"a","instagram-portrait")
            b=fixture(root,"b","instagram-portrait")
            c=fixture(root,"c","instagram-reels")
            self.assertEqual(plan(a,"123")["operation"],"photo_post")
            self.assertEqual(plan(c,"123","instagram-reels")["operation"],"reel_post")
            result=carousel([a,b],"123")
            self.assertFalse(result["network_enabled"])
            self.assertEqual(len(result["items"]),2)
            with self.assertRaises(ValueError):
                carousel([a,a],"123")
            with self.assertRaises(ValueError):
                carousel([a,c],"123")
            with self.assertRaises(ValueError):
                carousel([a,fixture(root,"d","instagram-portrait","https://example.com/other")],"123")
