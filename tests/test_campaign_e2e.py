import json
import shutil
import sqlite3
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from PIL import Image
from renderer.batch import batch
from renderer.assets import operate as assets
from renderer.brands import operate
from renderer.video_batch import run
from renderer.video_package import build

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class CampaignQualification(unittest.TestCase):
    def test_campaign(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            art=root/"art"
            art.mkdir()
            Image.new("RGBA",(100,100),"red").save(art/"design.png")
            db=root/"studio.sqlite3"
            cfg=dict(schema_version=1,canvas_width=200,canvas_height=200,print_quad=[[30,30],[170,30],[170,170],[30,170]],assets={"base":"base.png"})
            with sqlite3.connect(db) as conn:
                conn.execute("CREATE TABLE templates (id TEXT PRIMARY KEY, manifest TEXT, image BLOB)")
                for name,color in (("shirt","white"),("hoodie","gray")):
                    base=root/"base.png"
                    Image.new("RGBA",(200,200),color).save(base)
                    conn.execute("INSERT INTO templates VALUES (?,?,?)",(name,json.dumps(cfg),base.read_bytes()))
            operate(db,"add",profile={"id":"test","name":"Test","url":"https://example.com"})
            logo=root/"logo.png"
            Image.new("RGBA",(100,100),"green").save(logo)
            mark=assets(db,"add",source=logo,kind="logo",name="Test logo",license="Synthetic fixture",brand="test")["digest"]
            mockups=root/"mockups"
            self.assertTrue(all(r["status"]=="success" for r in batch(db,art,mockups,["shirt","hoodie"])))
            audio=root/"audio.wav"
            with wave.open(str(audio),"wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(8000)
                w.writeframes(bytes(8000))
            videos=root/"videos"
            results=run(mockups,videos,db,"test",["square"],campaign="Test campaign",seconds=1,motion="ken-burns",transition="crossfade",logo=mark,audio=audio,audio_license="Synthetic test silence",end_seconds=1)
            self.assertEqual(len(results),1)
            self.assertEqual(results[0]["status"],"success",results[0])
            catalog=root/"catalog.json"
            catalog.write_text(json.dumps({"products":[{"product_id":"test-1","store":"test","title":"Test shirt","url":"https://example.com/product"}]}))
            package=root/"package.zip"
            files=build(catalog,"test-1",videos,package,"design.png",alt="Red design on two garments")
            self.assertAlmostEqual(files[0]["duration"],2.6,delta=.15)
            self.assertEqual(files[0]["audio_license"],"Synthetic test silence")
            with zipfile.ZipFile(package) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("square/video.mp4",z.namelist())
                self.assertIn("thumbnails/square.jpg",z.namelist())
                self.assertEqual(json.loads(z.read("manifest.json"))["product_id"],"test-1")
