"""Apply bilingual example patches to basic notes without modifying the source."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator

from .validator import MAX_BYTES, ROOT, load, unique_keys

PATCH = Draft202012Validator(json.loads((ROOT / 'schemas/patch.schema.json').read_text('utf-8')))


def load_patched(path):
    req = load(path)
    prefix = path.stem + '--patch-'
    files = sorted(p for p in path.parent.iterdir() if p.name.startswith(prefix) and p.suffix == '.json')
    if not files:
        return req
    if req.model.template != 'basic' or req.model.reverse:
        raise ValueError('Example patches require basic without reverse')
    notes = {n.id: n for n in req.notes}
    seen = set()
    remaining = MAX_BYTES
    for file in files:
        if not re.fullmatch(r'[0-9]+\.json', file.name[len(prefix):]):
            raise ValueError(f'Invalid patch name: {file.name}')
        if file.is_symlink() or not file.is_file():
            raise ValueError(f'Expected regular patch: {file.name}')
        with file.open('rb') as stream:
            raw = stream.read(remaining + 1)
        remaining -= len(raw)
        if remaining < 0:
            raise ValueError('Patches exceed 8 MiB')
        try:
            patch = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_keys)
            error = next(PATCH.iter_errors(patch), None)
            if error:
                raise ValueError(f'{error.json_path}: {error.message[:200]}')
            if patch['deck_id'] != req.deck.id:
                raise ValueError('Wrong deck ID')
            for key, lines in patch['examples'].items():
                if key not in notes or key in seen:
                    raise ValueError(f'Unknown or repeated note ID: {key}')
                seen.add(key)
                fields = notes[key].fields
                if '\n\n' in fields['Back']:
                    raise ValueError(f'Back already has a second paragraph: {key}')
                fields['Back'] += '\n\n' + '\n'.join(lines)
        except ValueError as exc:
            raise ValueError(f'{file.name}: {exc}') from exc
    # Apply all original checks, including merged size, field lengths and media.
    with TemporaryDirectory() as tmp:
        merged = Path(tmp) / 'merged.json'
        merged.write_text(req.model_dump_json(), encoding='utf-8')
        result = load(merged)
    print(f'{path.name}: {len(seen)} examples from {len(files)} patches')
    return result
