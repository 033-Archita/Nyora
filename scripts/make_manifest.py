from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description='Write SHA-256 checksums for the Nyora data bundle.')
    parser.add_argument('--data-dir', type=Path, default=Path('data'))
    args = parser.parse_args()
    records = {}
    for path in sorted(item for item in args.data_dir.rglob('*') if item.is_file() and item.name != 'MANIFEST.json'):
        name = path.relative_to(args.data_dir).as_posix()
        records[name] = {'size': path.stat().st_size, 'sha256': checksum(path)}
    target = args.data_dir / 'MANIFEST.json'
    target.write_text(json.dumps({'files': records}, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(records)} checksums to {target}')


if __name__ == '__main__':
    main()
