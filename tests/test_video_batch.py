import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from renderer.brands import operate
from renderer.video_batch import run

class BatchVideoTests(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=root/"db.sqlite"
            operate(db,"add",profile={"id":"test","name":"Test","url":"https://example.com"})
            source=root/"source"
            source.mkdir()
            rows=[]
            for i,art in enumerate(("a","a","b")):
                name=f"{i}.png"
                (source/name).write_bytes(b"fixture")
                rows.append(dict(status="success",artwork=art,output=name))
            (source/"manifest.json").write_text(json.dumps(rows))
            def fake(images,dest,**kw):
                if len(images)==1: raise ValueError("fixture failure")
                dest.write_bytes(b"video")
            with patch("renderer.video_batch.render",side_effect=fake):
                result=run(source,root/"out",db,"test",["square","tiktok"])
            self.assertEqual([r["status"] for r in result],["success","failed","success","failed"])
            self.assertEqual(len(result[0]["sources"]),2)
            self.assertEqual(len(result[0]["sha256"]),64)
            self.assertEqual(json.loads((root/"out/manifest.json").read_text()),result)
