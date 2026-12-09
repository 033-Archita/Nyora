from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.main import app


def main() -> None:
    output = ROOT / 'docs'
    output.mkdir(exist_ok=True)
    schema = app.openapi()
    (output / 'openapi.json').write_text(json.dumps(schema, indent=2) + '\n', encoding='utf-8')
    lines = ['# API reference', '', 'Generated from `openapi.json`. The interactive API is available at `/docs` when the backend is running.', '']
    for path, methods in schema['paths'].items():
        for method, details in methods.items():
            if method.lower() not in {'get', 'post', 'put', 'delete'}:
                continue
            summary = details.get('summary') or details.get('operationId') or ''
            lines.extend([f'## `{method.upper()} {path}`', '', summary, ''])
            parameters = details.get('parameters', [])
            if parameters:
                lines.append('Parameters: ' + ', '.join(f'`{item["name"]}` ({item["in"]})' for item in parameters) + '.')
                lines.append('')
    (output / 'API.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {output / "API.md"} and {output / "openapi.json"}')


if __name__ == '__main__':
    main()
