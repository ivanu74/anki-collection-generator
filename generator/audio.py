"""Optional synthesis for Greek examples on one-way basic cards."""
import asyncio
import json
import os
import unicodedata
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from mutagen.mp3 import MP3
from .validator import unique_keys

VOICES = ('el-GR-NestorasNeural', 'el-GR-AthinaNeural')
RATE = '-10%'


def enabled(source, req):
    path = source.with_name(source.stem + '--audio.json')
    if path.is_symlink():
        raise ValueError('Audio config cannot be a symlink')
    if not path.exists():
        return False
    if not path.is_file() or path.stat().st_size > 1024:
        raise ValueError('Invalid audio config file')
    cfg = json.loads(path.read_text('utf-8'), object_pairs_hook=unique_keys)
    if cfg != {'deck_id': req.deck.id, 'audio': 'el-GR'} or type(cfg['deck_id']) is not int:
        raise ValueError(f'{path.name}: expected matching deck_id and audio el-GR')
    if req.model.template != 'basic' or req.model.reverse:
        raise ValueError('Audio requires basic without reverse')
    return True


def sentence(back):
    lines = back.split('\n')
    if len(lines) != 5 or lines[2] or not lines[4].strip():
        return None
    text = unicodedata.normalize('NFC', lines[3].strip())
    letters = [c for c in text if c.isalpha()]
    if letters and len(text) <= 300 and all(unicodedata.name(c, '').startswith('GREEK ') for c in letters):
        return text
    return None


def voice_for(key):
    last = key[-1]
    return VOICES[(int(last) if last in '0123456789' else sha256(key.encode()).digest()[0]) % 2]


def synth(text, voice, path):
    if voice == 'gtts':
        from gtts import gTTS
        gTTS(text, lang='el', lang_check=False, timeout=(4, 8)).save(str(path))
    else:
        import edge_tts
        async def save():
            speech = edge_tts.Communicate(text, voice, rate=RATE)
            await asyncio.wait_for(speech.save(str(path)), 12)
        asyncio.run(save())


def valid(path):
    if path.is_symlink() or not path.is_file():
        return False
    try:
        return 0.2 < MP3(path).info.length < 120
    except Exception:
        return False


def clip(text, voice, cache, deadline, stats):
    for speaker in (voice, 'gtts'):
        key = sha256(f'v1|el|{speaker}|{RATE}|{text}'.encode()).hexdigest()
        dest = cache / f'acg_{key}.mp3'
        if valid(dest):
            stats['cache'] += 1
            return dest
        for _ in range(1 if speaker == 'gtts' else 2):
            if monotonic() >= deadline:
                break
            try:
                with TemporaryDirectory(dir=cache) as tmp:
                    part = Path(tmp) / 'clip.mp3'
                    synth(text, speaker, part)
                    if not valid(part):
                        raise ValueError('Invalid audio')
                    part.replace(dest)
                stats[speaker] += 1
                return dest
            except Exception as exc:
                print(f'TTS {speaker}: {type(exc).__name__}')
    return None
