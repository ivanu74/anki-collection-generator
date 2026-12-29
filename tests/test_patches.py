import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from generator.main import compile_batch
from generator.patches import load_patched
from generator.validator import ROOT


class PatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / 'sample.json'
        self.original = (ROOT / 'examples/geography.json').read_bytes()
        self.base.write_bytes(self.original)
        self.patch = self.root / 'sample--patch-001.json'
        self.data = dict(version=1, deck_id=1748203102, examples={'geo-001': ['Αθήνα', 'Афины']})

    def save(self):
        self.patch.write_text(json.dumps(self.data), encoding='utf-8')

    def row(self, paths):
        compile_batch(paths, self.root)
        with zipfile.ZipFile(self.root / 'geography.apkg') as archive:
            db = sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            db.deserialize(archive.read('collection.anki2'))
            row, = db.execute('select guid,mid,flds from notes')
            return row

    def test_repeat_and_identity(self):
        before = self.row([self.base])
        self.save()
        after = self.row([self.patch])
        self.assertEqual(after, self.row([self.base, self.patch]))
        self.assertEqual(after[:2], before[:2])
        self.assertEqual(after[2], before[2] + '<br><br>Αθήνα<br>Афины')
        self.assertEqual(self.base.read_bytes(), self.original)

    def test_rejections(self):
        self.save()
        other = self.root / 'sample--patch-002.json'
        other.write_bytes(self.patch.read_bytes())
        with self.assertRaisesRegex(ValueError, 'repeated'):
            load_patched(self.base)
        other.unlink()
        for change in [dict(deck_id=2), dict(examples={'missing':['a','b']}),
                       dict(examples={'geo-001':['a']}), dict(examples={'geo-001':['[sound:x]', 'b']})]:
            self.patch.write_text(json.dumps(self.data | change), encoding='utf-8')
            with self.assertRaises(ValueError):
                load_patched(self.base)
