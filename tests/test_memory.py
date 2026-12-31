import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import genanki
from generator import audio
from generator.builder import build, make_model
from generator.main import compile_batch
from generator.validator import ROOT, load

SOURCE = ROOT / 'requests/greek-a2-memory-test.json'


class MemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.req = load(SOURCE)

    def test_offline_package(self):
        def fake(text, voice, path):
            path.write_bytes(text.encode())

        with patch.dict(os.environ, ACG_CACHE=str(self.root), GITHUB_STEP_SUMMARY=''), \
                patch.object(audio, 'synth', side_effect=fake) as synth, \
                patch.object(audio, 'valid', Path.is_file):
            compile_batch([SOURCE], self.root)
            self.assertEqual([c.args[0] for c in synth.call_args_list],
                             [n.fields['Example'] for n in self.req.notes])
        model = make_model(self.req.model)
        for card, prompt in zip(model.templates, ['{{Word}}', '{{Translation}}'], strict=True):
            self.assertIn(prompt, card['qfmt'])
            self.assertEqual(card['qfmt'].count('{{'), 1)
            self.assertEqual(card['afmt'].count('{{Audio}}'), 1)
            self.assertIn('{{#Association}}<details open>', card['afmt'])
            self.assertEqual(card['afmt'].count('<details open>'), 1)
            for tense in ('Ενεστώτας', 'Παρατατικός', 'Αόριστος', 'Συνοπτικός μέλλοντας'):
                self.assertIn(tense, card['afmt'])
        count = len(self.req.notes)
        self.assertGreaterEqual(count, 5)
        with zipfile.ZipFile(self.root / (SOURCE.stem + '.apkg')) as archive, closing(sqlite3.connect(':memory:')) as db:
            db.deserialize(archive.read('collection.anki2'))
            self.assertEqual(db.execute('select count(*) from cards').fetchone()[0], 2 * count)
            files = {name: archive.read(key).decode() for key, name in json.loads(archive.read('media')).items()}
            self.assertEqual(len(files), count)
            rows = dict(db.execute('select guid, flds from notes'))
            self.assertEqual(len(rows), count)
            for n in self.req.notes:
                guid = genanki.guid_for('anki-collection-generator', str(self.req.deck.id), n.id)
                values = dict(zip([f['name'] for f in model.fields], rows[guid].split('\x1f'), strict=True))
                name = values['Audio'].removeprefix('[sound:').removesuffix(']')
                self.assertEqual(files[name], n.fields['Example'])
                self.assertEqual(values['HasForms'], '1')

    def test_minimal_without_audio(self):
        self.req.model.reverse = False
        self.req.notes = self.req.notes[:1]
        self.req.notes[0].fields = dict(Word='η θάλασσα', Translation='море',
            Example='Η θάλασσα είναι ζεστή.', ExampleTranslation='Море тёплое.')
        path = self.root / 'noun.json'
        path.write_text(self.req.model_dump_json(), encoding='utf-8')
        self.assertEqual(build(load(path), self.root / 'noun.apkg'), 1)
        with zipfile.ZipFile(self.root / 'noun.apkg') as archive, closing(sqlite3.connect(':memory:')) as db:
            db.deserialize(archive.read('collection.anki2'))
            values = db.execute('select flds from notes').fetchone()[0].split('\x1f')
            self.assertFalse(any(values[4:]))

    def test_invalid(self):
        path = self.root / 'bad.json'
        for key, value in [('Audio', 'fake'), ('HasForms', '1'), ('Example', ' '),
                           ('Association', '[sound:fake.mp3]')]:
            data = self.req.model_dump()
            data['notes'][0]['fields'][key] = value
            path.write_text(json.dumps(data), encoding='utf-8')
            with self.assertRaises(ValueError):
                load(path)
