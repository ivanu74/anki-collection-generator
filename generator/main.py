import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from .builder import build
from .patches import load_patched


def compile_batch(paths, output):
    jobs = []
    names, ids = set(), set()
    # A push may contain both the base and several patches for it.
    sources = {}
    for path in paths:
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
            jobs.append(req)
        except (ValueError, OSError, RecursionError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        for req in jobs:
            target = Path(tmp) / (req.deck.filename + '.apkg')
            count = build(req, target)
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
