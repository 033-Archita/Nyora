from __future__ import annotations

import json
import os
import random
import sqlite3
import urllib.parse
import urllib.request


def main() -> None:
    data_dir = os.getenv('NYORA_DATA_DIR', 'data')
    uri = f'file:{os.path.abspath(data_dir).replace(chr(92), "/")}/nyora_slim.db?mode=ro&immutable=1'
    with sqlite3.connect(uri, uri=True) as connection:
        cases = connection.execute('select case_pk,title,headnote from cases').fetchall()
    sample = random.Random(42).sample(cases, min(20, len(cases)))
    api = os.getenv('NYORA_API', 'http://127.0.0.1:8000').rstrip('/')
    matches = 0
    for case_pk, title, headnote in sample:
        query = f'{title or ""} {(headnote or "")[:100]}'.strip()[:300]
        params = urllib.parse.urlencode({'q': query, 'mode': 'semantic', 'per_page': 5})
        with urllib.request.urlopen(f'{api}/api/search?{params}', timeout=30) as response:
            result = json.load(response)
        if result['mode'] != 'hybrid':
            raise SystemExit('The API is in keyword mode; start it with SEMANTIC=on before this check.')
        if any(item['case']['case_pk'] == case_pk for item in result['results']):
            matches += 1
    print(f'Semantic top-5 title/headnote recall: {matches}/{len(sample)}')
    if len(sample) == 20 and matches < 17:
        raise SystemExit('Recall is below 17/20; review query prefix and normalization.')


if __name__ == '__main__':
    main()
