from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def fetch_data(url: str, destination: Path) -> None:
    """Download into a staging directory, validate every file, then install the bundle."""
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='nyora-data-') as temporary:
        temporary_path = Path(temporary)
        archive = temporary_path / 'bundle.zip'
        with urllib.request.urlopen(url, timeout=90) as response, archive.open('wb') as output:
            shutil.copyfileobj(response, output)

        unpacked = temporary_path / 'unpacked'
        unpacked.mkdir()
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.infolist():
                name = PurePosixPath(member.filename.replace(chr(92), '/'))
                if name.is_absolute() or '..' in name.parts or ':' in member.filename:
                    raise ValueError(f'Unsafe path in data archive: {member.filename}')
            bundle.extractall(unpacked)

        manifest_path = unpacked / 'MANIFEST.json'
        if not manifest_path.is_file():
            # Archives made from a parent folder may contain one wrapper directory.
            manifests = list(unpacked.glob('*/MANIFEST.json'))
            if len(manifests) != 1:
                raise ValueError('Data archive is missing MANIFEST.json')
            manifest_path = manifests[0]
            unpacked = manifest_path.parent

        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        files = manifest.get('files', manifest)
        for relative_name, details in files.items():
            relative = PurePosixPath(relative_name.replace(chr(92), '/'))
            if relative.is_absolute() or '..' in relative.parts or ':' in relative_name:
                raise ValueError(f'Unsafe manifest path: {relative_name}')
            source = unpacked.joinpath(*relative.parts)
            if not source.is_file():
                raise ValueError(f'{relative_name}: missing from downloaded data')
            expected_size = details.get('size')
            expected_hash = details.get('sha256')
            if expected_size is not None and source.stat().st_size != expected_size:
                raise ValueError(f'{relative_name}: file size does not match manifest')
            if not expected_hash or file_hash(source) != expected_hash:
                raise ValueError(f'{relative_name}: SHA-256 does not match manifest')

        for relative_name in files:
            relative = PurePosixPath(relative_name.replace(chr(92), '/'))
            target = destination.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(unpacked.joinpath(*relative.parts), target)
        shutil.copy2(manifest_path, destination / 'MANIFEST.json')


def ensure_data(data_dir: Path) -> None:
    expected = ('nyora_slim.db', 'case_vectors.f16.npy', 'passage_vectors.f16.npy',
                'case_ids.json', 'passage_ids.json', 'vectors_manifest.json')
    if all((data_dir / name).is_file() for name in expected):
        return
    url = os.getenv('NYORA_DATA_URL')
    if not url:
        missing = next((name for name in expected if not (data_dir / name).is_file()), expected[0])
        raise RuntimeError(f'{missing}: missing; set NYORA_DATA_URL to download the data bundle')
    fetch_data(url, data_dir)
