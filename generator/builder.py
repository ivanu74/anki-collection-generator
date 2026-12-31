from hashlib import sha256
from html import escape

import genanki

from .validator import ROOT, SCHEMA


def render(value):
    return escape(value).replace('\n', '<br>')


def make_model(config):
    kind = config.template
    folder = ROOT / 'templates' / kind
    names = list(SCHEMA['$defs'][kind]['properties'])
    if kind == 'memory':
        names.extend(['Audio', 'HasForms'])
    signature = ':'.join(['anki-collection-generator', 'v1', kind, str(config.reverse), *names])
    mid = int.from_bytes(sha256(signature.encode()).digest()[:4], 'big') % 2_000_000_000 + 100_000_000
    back = (folder / 'back.html').read_text('utf-8')
    cards = [{'name': 'Forward', 'qfmt': (folder / 'front.html').read_text('utf-8'), 'afmt': back}]
    if config.reverse:
        cards.append({'name': 'Reverse', 'qfmt': (folder / 'reverse.html').read_text('utf-8'), 'afmt': back})
    styles = folder if kind == 'memory' else folder.parent
    return genanki.Model(
        mid, f'ACG v1 {kind} {mid}', fields=[{'name': name} for name in names],
        templates=cards, css=(styles / 'style.css').read_text('utf-8'),
        model_type=genanki.Model.CLOZE if kind == 'cloze' else genanki.Model.FRONT_BACK,
    )


def build(req, target, clips=None):
    clips = clips or {}
    model = make_model(req.model)
    deck = genanki.Deck(req.deck.id, req.deck.name, description=render(req.deck.description))
    count = 0
    for item in req.notes:
        fields = {key: render(value) for key, value in item.fields.items()}
        if req.model.template == 'memory':
            fields = {key: value for key, value in fields.items() if item.fields[key].strip()}
            if any(fields.get(k) for k in ('Present', 'Imperfect', 'Aorist', 'Future')):
                fields['HasForms'] = '1'
            if item.id in clips:
                fields['Audio'] = f'[sound:{clips[item.id].name}]'
        elif item.id in clips:
            example, translation = fields['Back'].rsplit('<br>', 1)
            fields['Back'] = f'{example} [sound:{clips[item.id].name}]<br>{translation}'
        note = genanki.Note(
            model=model,
            fields=[fields.get(field['name'], '') for field in model.fields],
            tags=list(dict.fromkeys(req.tags + item.tags)),
            guid=genanki.guid_for('anki-collection-generator', str(req.deck.id), item.id),
        )
        count += len(note.cards)
        deck.add_note(note)
    genanki.Package(deck, media_files=list(map(str, clips.values()))).write_to_file(str(target))
    return count
