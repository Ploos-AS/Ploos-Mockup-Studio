import tempfile
import unittest
import sqlite3
from pathlib import Path
from renderer.brands import operate, validate

class BrandTests(unittest.TestCase):
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"studio.sqlite3"
            p={"id":"shop","name":"Shop","url":"https://example.com","presets":["pinterest-pin"],"colors":{"primary":"#123456"}}
            saved=operate(db,"add",p)
            self.assertEqual(operate(db,"get",ident="shop"),saved)
            self.assertEqual(operate(db,"list"),[saved])
            with self.assertRaises(sqlite3.IntegrityError):
                operate(db,"add",p)
            for changes in [{"id":"../bad"},{"url":"http://example.com"},{"presets":["bad"]},{"colors":{"primary":"red"}}]:
                with self.assertRaises(ValueError):
                    validate(dict(p,**changes))
