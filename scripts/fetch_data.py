from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.data_files import fetch_data


def main() -> None:
    parser = argparse.ArgumentParser(description='Fetch and verify a Nyora data archive.')
    parser.add_argument('--data-dir', type=Path, default=Path('data'))
    parser.add_argument('--url', default=os.getenv('NYORA_DATA_URL'))
    args = parser.parse_args()
    if not args.url:
        parser.error('set NYORA_DATA_URL or pass --url')
    fetch_data(args.url, args.data_dir)
    print(f'Data downloaded and verified in {args.data_dir}')


if __name__ == '__main__':
    main()
