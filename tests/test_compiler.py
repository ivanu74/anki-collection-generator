import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator

from generator.main import compile_batch
from generator.validator import ROOT, SCHEMA, load


class CompilerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / 'input.json'
        self.out = self.root / 'out'
        self.basic = ROOT / 'examples/geography.json'
        self.data = json.loads(self.basic.read_text('utf-8'))

    def save(self):
        self.src.write_text(json.dumps(self.data), 'utf-8')
        return self.src

    def inspect(self, name, count):
        with zipfile.ZipFile(self.out / (name + '.apkg')) as package:
            self.assertIsNone(package.testzip())
            db = package.extract('collection.anki2', self.root)
        conn = sqlite3.connect(db)
        try:
            self.assertEqual(conn.execute('pragma integrity_check').fetchone()[0], 'ok')
            self.assertEqual(conn.execute('select count(*) from cards').fetchone()[0], count)
            return conn.execute('select guid, mid, flds from notes order by guid').fetchall()
        finally:
            conn.close()

    def test_examples(self):
        Draft202012Validator.check_schema(SCHEMA)
        compile_batch(sorted((ROOT / 'examples').glob('*.json')), self.out)
        for name, count in [('geography', 1), ('vocabulary', 2), ('cloze', 2), ('greek-verbs', 4)]:
            with self.subTest(name=name):
                rows = self.inspect(name, count)
                self.assertEqual(len(rows), 2 if name == 'greek-verbs' else 1)

    def test_update_and_reverse(self):
        compile_batch([self.basic], self.out)
        old = self.inspect('geography', 1)[0]
        self.data['notes'][0]['fields']['Back'] = '<b>Αθήνα</b>'
        compile_batch([self.save()], self.out)
        new = self.inspect('geography', 1)[0]
        self.assertEqual(old[:2], new[:2])
        self.assertIn('&lt;b&gt;Αθήνα', new[2])
        self.data['model']['reverse'] = True
        compile_batch([self.save()], self.out)
        self.assertNotEqual(old[1], self.inspect('geography', 2)[0][1])

    def test_invalid_requests(self):
        for fields in [{'Front': 'only'}, {'Front': ' ', 'Back': 'x'}, {'Front': 'a', 'Back': 'b', 'Other': 'c'}]:
            self.data['notes'][0]['fields'] = fields
            with self.assertRaisesRegex(ValueError, 'geo-001'):
                load(self.save())
        self.data['model'] = {'template': 'cloze'}
        for text in ['no gaps', '{{c0::x}}', '{{c1:: }}', '{{c1::a}} {{c2::b']:
            self.data['notes'][0]['fields'] = {'Text': text}
            with self.assertRaises(ValueError):
                load(self.save())
        self.data['notes'][0]['fields'] = {'Text': '{{c1::ok}}'}
        self.data['model']['reverse'] = True
        with self.assertRaises(ValueError):
            load(self.save())

    def test_conflicts_and_paths(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate output'):
            compile_batch([self.basic, self.save()], self.out)
        self.assertFalse(self.out.exists())
        self.data['deck']['filename'] = '../escape'
        with self.assertRaises(ValueError):
            load(self.save())
        self.data['deck']['filename'] = 'safe'
        self.data['notes'] *= 2
        with self.assertRaisesRegex(ValueError, 'Duplicate note'):
            load(self.save())
