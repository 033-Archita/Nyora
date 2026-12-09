from __future__ import annotations
import re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# palette gate checks authored source, not generated bundles, data, or dependencies.
for path in ROOT.rglob('*'):
    if not path.is_file() or any(part in {'node_modules','.git','data','database','dist'} for part in path.parts): continue
    if path.suffix.lower() not in {'.css','.tsx','.ts','.jsx','.js','.html'}: continue
    text=path.read_text(encoding='utf-8',errors='ignore').lower()
    if re.search(r'#(?:fff(?:fff)?|000(?:000)?)\b|\b(?:white|black)\b|\b(?:cream|beige)\b',text):
        print(f'Forbidden palette value in {path.relative_to(ROOT)}'); sys.exit(1)
print('Palette check passed')
