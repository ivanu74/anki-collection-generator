import os
from collections import Counter
from pathlib import Path

from . import audio


def prepare(req, deadline):
    cache = Path(os.getenv('ACG_CACHE', 'output/audio-cache'))
    cache.mkdir(parents=True, exist_ok=True)
    clips, stats = {}, Counter()
    for note in req.notes:
        text = audio.sentence(note.fields['Back'])
        if text:
            path = audio.clip(text, audio.voice_for(note.id), cache, deadline, stats)
            if path:
                clips[note.id] = path
    total = len(req.notes)
    line = f'{req.deck.filename}: audio {len(clips)}/{total}; missing {total-len(clips)}; {dict(stats)}'
    print(('::warning::' if len(clips) < total else '') + line)
    if summary := os.getenv('GITHUB_STEP_SUMMARY'):
        with open(summary, 'a', encoding='utf-8') as stream:
            print('- ' + line, file=stream)
    return clips
