#!/usr/bin/env python3
"""Render the MENDELEJEW reference scores from the pinned source tree.

    python instruments/mendelejew/tools/reference/make_reference.py --out <dir> [--cxx g++]
        [--tree <instruments/elements of the pinned commit>]

Without --tree the vendored copy (instruments/mendelejew/pinned, byte-identical to the
pin, see verify_pinned.py) is used. Steps:

1. Build `pristine`: render_reference.cpp with the pinned engine and core as they are.
2. Build `tap`: the same with a copy of part.cc in which the reverb call is conditional.
3. Run both. The tapped build's full-path files must equal the pristine build's byte for
   byte: the tap leaves the unmodified render identical.
4. Write <out>/REFERENCE.json: compiler, flags and the SHA-256 and FNV-1a of every file.

The f32 files (<out>/<scenario>.full.f32 and .dry.f32) are what
`test_voice --compare <out>` compares the port with.
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
PIN = '5c862c1151cc619b54ed20e0b2952e363f4196f5'
DSP = ['exciter', 'multistage_envelope', 'part', 'resonator', 'sample_rate', 'tube', 'voice']
# The flags of the host tests (Makefile HOST_FLAGS without the warning set).
FLAGS = ['-std=c++17', '-O2', '-pthread', '-w', '-DTEST', '-D_USE_MATH_DEFINES']
REVERB_CALL = '  reverb_.Process(main, aux, size);\n'
TAPPED_CALL = '  if (!g_reference_skip_reverb) reverb_.Process(main, aux, size);\n'
TAP_FLAG = 'namespace elements {\nbool g_reference_skip_reverb = false;\n}  // namespace elements\n\n'


def run(command):
    print(' '.join(str(c) for c in command), flush=True)
    subprocess.run([str(c) for c in command], check=True)


def fnv1a(path):
    h = 14695981039346656037
    data = path.read_bytes()
    # The files are interleaved; the hash of tests/scenarios.h runs over left, then right.
    for channel in (0, 1):
        for i in range(channel * 4, len(data), 8):
            for b in data[i:i + 4]:
                h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


def build(cxx, tree, out, name, part_cc, extra):
    sources = [tree / 'core/elements/dsp' / f'{n}.cc' for n in DSP if n != 'part']
    sources += [part_cc, tree / 'core/elements/resources.cc', tree / 'core/stmlib/dsp/units.cc',
                tree / 'engine/engine.cpp', HERE / 'render_reference.cpp']
    exe = out / (name + ('.exe' if platform.system() == 'Windows' else ''))
    run([cxx, *FLAGS, *extra, f'-I{tree}', f'-I{tree / "core"}', f'-I{tree / "engine"}', f'-I{PROJECT / "tests"}',
         *sources, '-o', exe])
    return exe


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--tree', type=Path, default=PROJECT / 'pinned')
    parser.add_argument('--cxx', default='g++')
    args = parser.parse_args()
    tree = args.tree.resolve()
    out = args.out.resolve()
    (out / 'pristine').mkdir(parents=True, exist_ok=True)
    (out / 'build').mkdir(exist_ok=True)

    part = (tree / 'core/elements/dsp/part.cc').read_text(encoding='utf-8')
    if part.count(REVERB_CALL) != 1 or part.count('namespace elements {\n') != 1:
        sys.exit('part.cc is not the pinned file: the tap does not apply')
    tapped = part.replace(REVERB_CALL, TAPPED_CALL).replace('namespace elements {\n', TAP_FLAG + 'namespace elements {\n')
    tapped_cc = out / 'build' / 'part_tapped.cc'
    tapped_cc.write_text(tapped, encoding='utf-8', newline='\n')

    pristine = build(args.cxx, tree, out / 'build', 'reference_pristine', tree / 'core/elements/dsp/part.cc', [])
    tap = build(args.cxx, tree, out / 'build', 'reference_tap', tapped_cc, ['-DREFERENCE_TAP'])
    run([pristine, out / 'pristine'])
    run([tap, out])

    files = {}
    for full in sorted(out.glob('*.full.f32')):
        other = out / 'pristine' / full.name
        if not other.exists() or other.read_bytes() != full.read_bytes():
            sys.exit(f'{full.name}: the tapped build changed the full-path render')
    for f in sorted(out.glob('*.f32')):
        files[f.name] = {'frames': f.stat().st_size // 8, 'sha256': hashlib.sha256(f.read_bytes()).hexdigest(),
                         'fnv1a': fnv1a(f)}
    version = subprocess.run([args.cxx, '--version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    manifest = {
        'source': f'sscheidl/vst3_Plugins@{PIN}:instruments/elements (MENDELEJEW 0.1.4)',
        'tree': 'vendored instruments/mendelejew/pinned' if tree == (PROJECT / 'pinned').resolve() else str(tree),
        'sample_rate': 48000, 'quantum': 24, 'seed': '0x21',
        'format': 'interleaved stereo float32 little endian, left first',
        'compiler': version, 'flags': ' '.join(FLAGS), 'machine': platform.machine(), 'system': platform.system(),
        'tap': 'part.cc: reverb call conditional on g_reference_skip_reverb; full path identical to the pristine build',
        'files': files,
    }
    (out / 'REFERENCE.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'PASS: {len(files)} files, tapped full path identical to pristine; {out / "REFERENCE.json"}')


if __name__ == '__main__':
    main()
