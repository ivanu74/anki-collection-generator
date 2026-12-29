import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from . import audio
from .builder import build
from .patches import load_patched
from .speech import prepare


def compile_batch(paths, output):
    jobs = []
    names, ids = set(), set()
    sources = {}
    for path in paths:
        if path.name.endswith('--audio.json'):
            if not path.is_file() or not path.stem[:-7]:
                raise ValueError(f'Invalid audio path: {path}')
            path = path.with_name(path.stem[:-7] + '.json')
        slug, marker, number = path.stem.partition('--patch-')
        if marker:
            if not slug or not number.isascii() or not number.isdigit() or path.suffix != '.json' or not path.is_file():
                raise ValueError(f'Invalid patch path: {path}')
            path = path.with_name(slug + '.json')
        sources[path] = None
    for path in sources:
        try:
            req = load_patched(path)
            if req.deck.filename in names or req.deck.id in ids:
                raise ValueError('Duplicate output filename or deck ID in batch')
            names.add(req.deck.filename)
            ids.add(req.deck.id)
            jobs.append((req, audio.enabled(path, req)))
        except (ValueError, OSError, RecursionError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
    output.mkdir(parents=True, exist_ok=True)
    deadline = monotonic() + 15 * 60
    with TemporaryDirectory(dir=output) as tmp:
        for req, speak in jobs:
            target = Path(tmp) / (req.deck.filename + '.apkg')
            clips = prepare(req, deadline) if speak else {}
            count = build(req, target, clips)
            print(f'{target.name}: {len(req.notes)} notes, {count} cards')
        for file in Path(tmp).glob('*.apkg'):
            file.replace(output / file.name)


def main():
    parser = argparse.ArgumentParser(description='Build Anki packages from JSON requests')
    parser.add_argument('requests', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, default=Path('output'))
    args = parser.parse_args()
    try:
        compile_batch(args.requests, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'ERROR: {exc}\n')


if __name__ == '__main__':
    main()
