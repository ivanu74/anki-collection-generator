import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / 'schemas/request.schema.json').read_text('utf-8'))
VALIDATOR = Draft202012Validator(SCHEMA)
MAX_BYTES = 8 * 1024 * 1024
CLOZE = re.compile(r'\{\{c([1-9][0-9]?)::([^{}]+)\}\}')


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')


class Deck(StrictModel):
    id: int
    name: str
    filename: str
    description: str = ''


class Model(StrictModel):
    template: str
    reverse: bool = False


class Note(StrictModel):
    id: str
    fields: dict[str, str]
    tags: list[str] = Field(default_factory=list)


class Request(StrictModel):
    version: int
    deck: Deck
    model: Model
    notes: list[Note]
    tags: list[str] = Field(default_factory=list)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key!r}')
        result[key] = value
    return result


def check_cloze(text):
    matches = list(CLOZE.finditer(text))
    rest = CLOZE.sub('', text)
    if not matches or '{{' in rest or '}}' in rest:
        return False
    for match in matches:
        parts = match[2].split('::')
        if len(parts) > 2 or not all(part.strip() for part in parts):
            return False
    return True


def load(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Expected a regular request file')
    with path.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Request exceeds 8 MiB')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_keys)
    error = next(VALIDATOR.iter_errors(data), None)
    if error:
        loc = list(error.absolute_path)
        label = ''
        if len(loc) >= 2 and loc[0] == 'notes' and isinstance(loc[1], int):
            item = data['notes'][loc[1]]
            if isinstance(item, dict):
                label = f"Note {item.get('id', '?')!r}: "
        raise ValueError(f'{label}{error.json_path}: {error.message[:300]}')
    req = Request.model_validate(data)
    if not re.fullmatch('[a-z0-9_-]{1,80}', req.deck.filename):
        raise ValueError('Invalid deck filename')
    if any(not part.strip() for part in req.deck.name.split('::')):
        raise ValueError('Empty subdeck name')
    seen = set()
    for note in req.notes:
        if note.id in seen:
            raise ValueError(f'Duplicate note ID: {note.id}')
        seen.add(note.id)
        if req.model.template == 'cloze' and not check_cloze(note.fields['Text']):
            raise ValueError(f'Note {note.id}, Text: expected {{{{c1::answer}}}} or {{{{c1::answer::hint}}}}')
        for key, value in note.fields.items():
            if re.search(r'\[(?:sound:|anki:tts|latex\]|\$\$?\])', value, re.I):
                raise ValueError(f'Note {note.id}, {key}: media and LaTeX are unsupported')
    # Anki separates fields with U+001F. Reject control characters in all strings.
    serialized = json.dumps(data, ensure_ascii=False)
    serialized.encode('utf-8')
    for value in [req.deck.name, req.deck.description, *req.tags, *(
        s for n in req.notes for s in (n.id, *n.tags, *n.fields.values())
    )]:
        if re.search(r'[\x00-\x08\x0b-\x1f]', value):
            raise ValueError('Unsupported control character')
    if any('\n' in s or '\t' in s for s in [req.deck.name, *req.tags, *(
        s for n in req.notes for s in (n.id, *n.tags)
    )]):
        raise ValueError('Unexpected whitespace in name, ID or tag')
    return req
