import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from app.data_files import fetch_data


def test_fetch_data_checks_manifest_before_copying(tmp_path: Path):
    source = tmp_path / 'source'
    source.mkdir()
    payload = b'tiny fixture data'
    (source / 'sample.bin').write_bytes(payload)
    manifest = {'files': {'sample.bin': {'size': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()}}}
    (source / 'MANIFEST.json').write_text(json.dumps(manifest), encoding='utf-8')
    archive = tmp_path / 'bundle.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.write(source / 'sample.bin', 'sample.bin')
        bundle.write(source / 'MANIFEST.json', 'MANIFEST.json')

    target = tmp_path / 'target'
    fetch_data(archive.as_uri(), target)
    assert (target / 'sample.bin').read_bytes() == payload
    assert (target / 'MANIFEST.json').is_file()


def test_fetch_data_rejects_bad_hash(tmp_path: Path):
    archive = tmp_path / 'bad.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.writestr('sample.bin', 'wrong')
        bundle.writestr('MANIFEST.json', json.dumps({'files': {'sample.bin': {'size': 5, 'sha256': 'bad'}}}))
    with pytest.raises(ValueError, match='SHA-256'):
        fetch_data(archive.as_uri(), tmp_path / 'target')


def test_fetch_data_rejects_parent_paths(tmp_path: Path):
    archive = tmp_path / 'unsafe.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.writestr('../outside.txt', 'no')
    with pytest.raises(ValueError, match='Unsafe path'):
        fetch_data(archive.as_uri(), tmp_path / 'target')
