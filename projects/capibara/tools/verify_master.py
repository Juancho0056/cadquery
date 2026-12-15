#!/usr/bin/env python3
"""Verify the recovered R13.04S baseline, independently of the original ZIP."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

ARCHIVE = '518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c'
INVENTORY = '8da9787e9e9f5304d9e5e7e727e97d6165d4baeb7dc5c305ea05abf3e434258d'
COUNT = 460
TOTAL = 296129168

def verify(master, manifest, tracked_repo=None):
    data = json.loads(manifest.read_text(encoding='utf-8'))
    files = data['files']
    encoded = json.dumps(files, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
    if (data['archive_sha256'] != ARCHIVE or data['file_count'] != COUNT or
        data['uncompressed_bytes'] != TOTAL or len(files) != COUNT or
        sum(r['bytes'] for r in files.values()) != TOTAL or
        hashlib.sha256(encoded).hexdigest() != INVENTORY):
        raise ValueError('Manifest does not match the original R13.04S inventory')
    errors = []
    for name, record in files.items():
        rel = PurePosixPath(name)
        path = master.joinpath(*rel.parts)
        if not path.is_file() or path.stat().st_size != record['bytes']:
            errors.append(name + ': missing or incorrect size (LFS not hydrated?)')
            continue
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != record['sha256']:
                errors.append(name + ': SHA-256 mismatch')
    if tracked_repo is not None:
        names = subprocess.check_output(['git', '-C', str(tracked_repo), 'ls-files', '-z', '--', 'projects/capibara/master']).decode('utf-8').split('\0')
        tracked = set(names)
        for name in files:
            if 'projects/capibara/master/' + name not in tracked:
                errors.append(name + ': not tracked in Git')
    if errors:
        raise ValueError('\n'.join(errors))
    print(f'PASS: {COUNT} exact source files, {TOTAL} bytes, inventory {INVENTORY}')

if __name__ == '__main__':
    project = Path(__file__).resolve().parents[1]
    try:
        verify(project / 'master', project / 'reports' / 'R13_04S_manifest.json', project.parents[1])
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        sys.exit(1)
