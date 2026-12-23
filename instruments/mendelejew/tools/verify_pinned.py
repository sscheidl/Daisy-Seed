#!/usr/bin/env python3
"""Check that instruments/mendelejew/pinned is the pinned MENDELEJEW 0.1.4 source.

    python instruments/mendelejew/tools/verify_pinned.py
        Every file under pinned/ is listed in pinned/PINNED.sha256 with its SHA-256, and
        nothing else is there. Runs in `make test`; needs no network and no other repository.

    python instruments/mendelejew/tools/verify_pinned.py --repo <clone of sscheidl/vst3_Plugins>
        Additionally compares every file with the blob of the pinned commit.

    python instruments/mendelejew/tools/verify_pinned.py --repo <clone> --write
        Rewrites PINNED.sha256 from the pinned commit (only when the pin moves).

Hashes are taken over the content as Git stores it: a Windows checkout with CRLF line
endings is normalized to LF first.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

PINNED = Path(__file__).resolve().parent.parent / 'pinned'
LIST = PINNED / 'PINNED.sha256'
PIN = '5c862c1151cc619b54ed20e0b2952e363f4196f5'
PREFIX = 'instruments/elements/'
# The vendored part of the pinned tree: the DSP core, the engine layer, the license texts
# and the provenance record. Not vendored: plug-in shell, adapter, tests, docs, tools.
TREES = ('core/', 'engine/', 'licenses/')
FILES = ('UPSTREAM.md', 'SHA256SUMS.upstream')


def normalized(data):
    return data.replace(b'\r\n', b'\n')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def vendored():
    return sorted(p.relative_to(PINNED).as_posix() for p in PINNED.rglob('*') if p.is_file() and p != LIST)


def blob(repo, path):
    return subprocess.run(['git', '-C', str(repo), 'show', f'{PIN}:{PREFIX}{path}'], capture_output=True,
                          check=True).stdout


def pinned_paths(repo):
    out = subprocess.run(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only', PIN, PREFIX], capture_output=True,
                         text=True, check=True).stdout.split('\n')
    paths = [p[len(PREFIX):] for p in out if p]
    return sorted(p for p in paths if p.startswith(TREES) or p in FILES)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--repo', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if args.write:
        if not args.repo:
            sys.exit('--write needs --repo')
        lines = [f'{digest(blob(args.repo, p))}  {p}' for p in pinned_paths(args.repo)]
        LIST.write_text(f'# sscheidl/vst3_Plugins@{PIN}:{PREFIX} (MENDELEJEW 0.1.4), SHA-256 of each blob\n'
                        + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        print(f'wrote {len(lines)} entries')
    expected = {}
    for line in LIST.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            value, path = line.split('  ', 1)
            expected[path] = value
    errors = []
    present = vendored()
    for path in present:
        if path not in expected:
            errors.append(f'not in the pinned list: {path}')
        elif digest(normalized((PINNED / path).read_bytes())) != expected[path]:
            errors.append(f'differs from the pinned file: {path}')
    errors += [f'missing: {path}' for path in expected if path not in present]
    if args.repo:
        if sorted(expected) != pinned_paths(args.repo):
            errors.append('PINNED.sha256 does not list the pinned commit\'s files')
        for path in present:
            if path in expected and normalized((PINNED / path).read_bytes()) != blob(args.repo, path):
                errors.append(f'differs from the blob of {PIN[:7]}: {path}')
    for e in errors:
        print('FAIL', e)
    if errors:
        sys.exit(1)
    print(f'PASS: {len(present)} vendored files are the pinned ones'
          + (f' (compared with the blobs of {PIN[:7]})' if args.repo else ' (PINNED.sha256)'))


if __name__ == '__main__':
    main()
