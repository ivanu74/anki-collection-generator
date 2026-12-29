import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from generator import audio
from generator.main import compile_batch
from generator.patches import load_patched


class AudioTests(unittest.TestCase):
    def test_selection(self):
        self.assertIsNone(audio.sentence('ήθελα\nхотеть'))
        self.assertIsNone(audio.sentence('Афины\n\nΉθελα να πάω σπίτι.\nПеревод'))
        self.assertIsNone(audio.sentence('ήθελα\nхотеть\n\nΉθελα домой.\nперевод'))
        self.assertNotEqual(audio.voice_for('p47-01'), audio.voice_for('p47-02'))

    def test_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / 'sample.json'
            deck_id = 1748203102
            base.write_text(json.dumps({
                'version': 1,
                'deck': {'id': deck_id, 'name': 'Greek audio test', 'filename': 'sample'},
                'model': {'template': 'basic'},
                'notes': [{'id': 'verb-001', 'fields': {'Front': 'θέλω', 'Back': 'ήθελα\nхотеть'}}],
            }), encoding='utf-8')
            cfg = root / 'sample--audio.json'
            cfg.write_text(json.dumps(dict(deck_id=deck_id, audio='el-GR')))
            ex = 'Ήθελα να πάω σπίτι.'
            translation = 'Я хотел пойти домой.'
            part = root / 'sample--patch-001.json'
            part.write_text(json.dumps(dict(version=1, deck_id=deck_id, examples={'verb-001': [ex, translation]})))
            self.assertEqual(audio.sentence(load_patched(base).notes[0].fields['Back']), ex)
            calls = []

            def fake(text, voice, path):
                calls.append((text, voice))
                if voice != 'gtts':
                    raise TimeoutError()
                path.write_bytes(b'mock audio')

            with patch.dict(os.environ, ACG_CACHE=tmp, GITHUB_STEP_SUMMARY=''), patch.object(audio, 'synth', fake), patch.object(audio, 'valid', Path.is_file):
                compile_batch([cfg, part, base], root)
                self.assertEqual(calls, [(ex, audio.VOICES[1])] * 2 + [(ex, 'gtts')])
                with patch.object(audio, 'synth') as synth:
                    synth.side_effect = TimeoutError()
                    compile_batch([cfg], root)
                    self.assertEqual(synth.call_count, 2)
            with zipfile.ZipFile(root / 'sample.apkg') as archive:
                name = json.loads(archive.read('media'))['0']
                self.assertEqual(archive.read('0'), b'mock audio')
                db = sqlite3.connect(':memory:')
                self.addCleanup(db.close)
                db.deserialize(archive.read('collection.anki2'))
                front, back = db.execute('select flds from notes').fetchone()[0].split('\x1f')
                self.assertNotIn('[sound:', front)
                self.assertIn(f'{ex} [sound:{name}]<br>{translation}', back)
