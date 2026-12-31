import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from generator.audio import sentence
from generator.builder import build, make_model
from generator.patches import load_patched
from generator.validator import Model, ROOT


class CompatibilityTests(unittest.TestCase):
    def test_model_signatures(self):
        legacy = {
            'basic': 'Front:Back',
            'vocabulary': 'Word:Translation:Transcription:Example:ExampleTranslation:Comment',
            'conjugation': 'Word:Translation:Present:Imperfect:Aorist:Future:Example:ExampleTranslation:Comment',
            'cloze': 'Text:Extra',
        }
        for kind, fields in legacy.items():
            for reverse in ([False] if kind == 'cloze' else [False, True]):
                signature = f'anki-collection-generator:v1:{kind}:{reverse}:{fields}'
                expected = int(sha256(signature.encode()).hexdigest()[:8], 16) % 2_000_000_000 + 100_000_000
                self.assertEqual(make_model(Model(template=kind, reverse=reverse)).model_id, expected)

    def test_existing_imperfect_examples(self):
        req = load_patched(ROOT / 'requests/greek-a2-paratatikos-47.json')
        original = {f'p{page}-{i:02}' for page, n in [(47, 40), (48, 48)] for i in range(1, n + 1)}
        examples = {note.id for note in req.notes if sentence(note.fields['Back'])}
        self.assertLessEqual(original, examples)
        with TemporaryDirectory() as tmp:
            self.assertEqual(build(req, Path(tmp) / 'legacy.apkg'), len(req.notes))
