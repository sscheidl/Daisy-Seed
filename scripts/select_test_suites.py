#!/usr/bin/env python3
"""Targeted host checks, including consumers of shared DSP/control headers."""
import argparse
import os
import subprocess


def select_suites(changed):
    def touched(*prefixes):
        return any(p.startswith(prefixes) for p in changed)
    # common/audio/ (FX contract), common/dsp/ (shared saturation) and common/sd/ (Nebulae,
    # the looper and the Diagnostics card reader) have their own consumer rules instead of selecting
    # every firmware suite.
    shared = any(p in ('Makefile', 'projects.mk', 'libDaisy', 'DaisySP') or
                 (p.startswith('common/') and
                  not p.startswith(('common/audio/', 'common/dsp/', 'common/sd/')))
                 for p in changed)
    mod_api = touched('modules/mod-on-daisy/include/', 'modules/mod-on-daisy/adapters/')
    fx = touched('common/audio/', 'effects/torus-reverb/', 'effects/fourier/src/', 'effects/tape-fx/src/', 'tests/fx/',
                 'instruments/kekule/torus/dsp/fx/',
                 'instruments/kekule/third_party/stmlib/')
    # Shared saturation curves (common/dsp/): Tape FX, its Toy Piano build and Drive.
    dsp = touched('common/dsp/')
    # BABBAGE effects: their wet-only cores and adapters run in the shared FX test.
    acid_fx = touched('effects/drive/', 'effects/stereo-delay/')
    fx_contract = touched('common/audio/', 'tests/fx/')
    # The SQ protocol contract (vectors, parameter IDs) is shared by the firmware cores,
    # the product and the editor; the reference fixtures by Drive, Delay and the product.
    sq_contract = touched('sequencers/step-seq/contracts/', 'sequencers/step-seq/docs/PROTOCOL.md')
    # The editor core compiles the firmware's SQ codec and device (tests/test_sq.cpp).
    sq_codec = touched(*('sequencers/step-seq/include/step_seq/' + name for name in
                         ('sq_protocol.h', 'device.h', 'param_table.h', 'pattern.h', 'cv.h')))
    # The standalone Acid 303, Drive and Delay firmwares build on the Step Seq controls,
    # SQ device, queues and diagnostics (controls.h pulls in engine.h and pattern.h) and
    # their firmware tests on the Step Seq host fakes. Only midi_out.h and params.h are
    # Step Seq's own (Codex F14).
    stepseq_base = touched('sequencers/step-seq/tests/fakes/', *(
        'sequencers/step-seq/include/step_seq/' + name for name in
        ('controls.h', 'cv.h', 'device.h', 'diagnostics.h', 'engine.h', 'param_table.h', 'pattern.h',
         'spsc.h', 'sq_protocol.h')))
    fixtures = touched('tests/fixtures/acid-seq/', 'tests/test_acid_seq_contracts.py')
    diagnostics_adapter = touched('modules/mod-on-daisy/adapters/')
    acid_common = shared or diagnostics_adapter or sq_contract or stepseq_base
    # Streichwurst: instrument, FX component and product; the product embeds the SQ device
    # and queues of Step Seq, Mod on Daisy, the FX contract, and its test swaps in the
    # stereo delay. The shared parameter generator writes its table and the editor labels.
    sq_generator = touched('sequencers/step-seq/tools/gen_params.py')
    streichwurst = (shared or mod_api or fx_contract or sq_contract or sq_generator or touched(
        'instruments/streichwurst/', 'effects/streichwurst-fx/', 'effects/stereo-delay/include/',
        'sequencers/step-seq/tests/fakes/', *('sequencers/step-seq/include/step_seq/' + name for name in
                                              ('device.h', 'diagnostics.h', 'spsc.h', 'sq_protocol.h',
                                               'param_table.h', 'pattern.h', 'cv.h'))))
    # MENDELEJEW: the pinned voice, its product and firmware test; the product embeds the SQ
    # device, queues and diagnostics of Step Seq and its test runs on the Step Seq fakes.
    mendelejew = (shared or sq_contract or sq_generator or touched(
        'instruments/mendelejew/', 'sequencers/step-seq/tests/fakes/',
        *('sequencers/step-seq/include/step_seq/' + name for name in
          ('device.h', 'diagnostics.h', 'spsc.h', 'sq_protocol.h', 'param_table.h', 'pattern.h', 'cv.h'))))
    stepseq = acid_common or touched('sequencers/step-seq/')
    acid303 = acid_common or fixtures or touched('instruments/acid-303/') # renders the 303 fixture
    drive = acid_common or dsp or fx_contract or fixtures or touched('effects/drive/')
    delay = acid_common or dsp or fx_contract or fixtures or touched('effects/stereo-delay/')
    suites = {
        'bootloader': shared or touched('common/bootloader/'),
        'toy': shared or touched('instruments/toy-piano/', 'modules/filter-core/') or mod_api or fx or dsp,
        'kekule': shared or touched('instruments/kekule/') or mod_api or fx,
        # Nebulae 0.2 links common/sd (read-only FatFs, card reader) and the DDP framing.
        'messier': shared or touched('instruments/messier/', 'common/sd/', 'diagnostics/protocol/',
                                      'diagnostics/firmware/src/ring_buffer.h') or mod_api,
        # The looper links common/sd in its writable profile, the card reader and the DDP framing.
        'ferrum': shared or touched('instruments/ferrum/', 'common/sd/', 'diagnostics/protocol/',
                                    'diagnostics/firmware/src/ring_buffer.h') or mod_api,
        'fourier': shared or touched('effects/fourier/'),
        'tape': shared or fx or dsp or touched('effects/tape-fx/'),
        'mod': shared or touched('modules/mod-on-daisy/', 'instruments/messier/src/modulation.h'),
        # The editor's Streichwurst simulator and patch use the product register and tables.
        'editor': shared or touched('editors/mod-on-daisy/', 'instruments/messier/src/modulation.h',
                                    'instruments/streichwurst/contracts/',
                                    'instruments/streichwurst/src/register.h', 'instruments/streichwurst/src/mod_targets.h',
                                    'instruments/streichwurst/include/streichwurst/param_table.h',
                                    'instruments/streichwurst/include/streichwurst/params.h',
                                    'effects/streichwurst-fx/include/streichwurst_fx/params.h') or mod_api or
                  sq_contract or sq_codec or sq_generator,
        'diagnostics': shared or touched('diagnostics/', 'common/sd/reader/'),
        'fx': shared or fx or dsp or acid_fx,
        'sd': shared or touched('common/sd/', 'scripts/check-sd-symbols.py'),
        'filter': shared or dsp or touched('modules/filter-core/'),
        'stepseq': stepseq,
        'acid303': acid303,
        'drive': drive,
        'delay': delay,
        # Any change to one of its cores also tests the composed product.
        'babbage': stepseq or acid303 or drive or delay or touched('instruments/babbage/'),
        'streichwurst': streichwurst,
        'mendelejew': mendelejew,
        # Cumulonimbus (Clouds granular FX) and its Toy Piano product: the component, the Torus reverb
        # and FX contract it composes, the Toy Piano sources and the Mod on Daisy API.
        'cumulonimbus': shared or fx or mod_api or touched('effects/cumulonimbus/', 'instruments/toy-piano/'),
        'components': True, # tiny registry/selection tests; no compiler or dependencies
    }
    if '.github/workflows/quick.yml' in changed:
        suites = {key: True for key in suites}
    suites['submodules'] = any(suites[k] for k in ('toy', 'kekule', 'messier', 'ferrum', 'fourier', 'tape',
                                                    'stepseq', 'acid303', 'drive', 'delay', 'babbage',
                                                    'streichwurst', 'mendelejew', 'cumulonimbus'))
    return suites


def changed_files(base, head):
    def exists(sha):
        return bool(sha) and bool(sha.strip('0')) and subprocess.run(
            ['git', 'cat-file', '-e', sha + '^{commit}'], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL).returncode == 0
    if exists(base):
        return subprocess.check_output(['git', 'diff', '--name-only', base,
                                        head if exists(head) else 'HEAD'], text=True).splitlines()
    return ['Makefile'] # history unavailable: exercise consumers rather than skip


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default=os.environ.get('BASE_SHA', ''))
    parser.add_argument('--head', default=os.environ.get('HEAD_SHA', ''))
    args = parser.parse_args()
    files = changed_files(args.base, args.head)
    suites = select_suites(files)
    print('Changed files:', len(files))
    print('Selected suites:', ', '.join(k for k, selected in suites.items() if selected))
    lines = ''.join(f"{k}={'true' if v else 'false'}\n" for k, v in suites.items())
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
            output.write(lines)
    else:
        print(lines, end='')
