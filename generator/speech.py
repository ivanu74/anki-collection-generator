import os
from pathlib import Path
from time import monotonic

from . import audio


def prepare(req, deadline):
    start = monotonic()
    cache = Path(os.getenv('ACG_CACHE', 'output/audio-cache'))
    cache.mkdir(parents=True, exist_ok=True)
    session = audio.Session(cache, deadline)
    clips, missing, pending = {}, {}, {}
    for note in req.notes:
        if 'Back' in note.fields:
            text = audio.sentence(note.fields['Back'])
        else:
            text = audio.greek_example(note.fields['Example'])
        if text:
            pending[note.id] = text
        else:
            missing[note.id] = 'missing or invalid Greek example'

    for attempt in range(2):
        if attempt and monotonic() >= deadline:
            break
        for key, text in list(pending.items()):
            path, reason = session.clip(key, text)
            if path:
                clips[key] = path
                del pending[key]
                missing.pop(key, None)
                if attempt:
                    session.stats['recovered'] += 1
            else:
                missing[key] = reason

    end = monotonic()
    line = (f'{req.deck.filename}: audio {len(clips)}/{len(req.notes)}; missing {len(missing)}; '
            f'{dict(session.stats)}; deadline reached: {end >= deadline}; duration: {end-start:.1f}s')
    print(('::warning::' if missing else '') + line)
    details = [f'`{key}`: {reason}' for key, reason in missing.items()]
    for detail in details:
        print('Missing audio:', detail)
    if summary := os.getenv('GITHUB_STEP_SUMMARY'):
        with open(summary, 'a', encoding='utf-8') as stream:
            print('- ' + line, file=stream)
            for detail in details[:100]:
                print('  - ' + detail, file=stream)
            if len(details) > 100:
                print('  - Full list in Compile requests log', file=stream)
    return clips
