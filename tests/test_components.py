import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


manifest = load('component_manifest')
selection = load('select_test_suites')


def copy_version_sources(data, root):
    # Minimal checkout for registry validation: sources plus every version source.
    for item in data['components'].values():
        version = Path(item['version']['path'])
        if Path(item['source']) != version:
            (root / item['source']).mkdir(parents=True, exist_ok=True)
        (root / version).parent.mkdir(parents=True, exist_ok=True)
        (root / version).write_bytes((ROOT / version).read_bytes())
    for item in data['products'].values():
        if 'version' in item:
            source = Path(item['version']['path'])
            (root / source).parent.mkdir(parents=True, exist_ok=True)
            (root / source).write_bytes((ROOT / source).read_bytes())
    registry = root / 'components/registry.json'
    registry.parent.mkdir(exist_ok=True)
    return registry


ACID_SEQ_SUITES = ('stepseq', 'acid303', 'drive', 'delay', 'babbage')


class ComponentTests(unittest.TestCase):
    def test_versions_and_project_coverage(self):
        data = manifest.load_registry()
        mk = (ROOT / 'projects.mk').read_text()
        buildable = []
        for line in mk.splitlines():
            match = re.match(r'BUILDABLE_PROJECTS\s*(?::=|\+=)\s*(.*)', line)
            if match:
                buildable.extend(match.group(1).split())
        self.assertEqual(set(buildable), set(data['products']))
        self.assertEqual(manifest.read_version(data['components']['mod-on-daisy']['version']), '0.1.0')
        self.assertEqual(manifest.read_version(data['components']['mod-editor-web']['version']), '0.4.5')

    def test_composition_and_image_identity(self):
        for effect in ('torus', 'ambient'):
            project = 'kekule-fx-' + effect
            data = manifest.load_registry()['products'][project]
            version = manifest.read_version(data['version'])
            with tempfile.TemporaryDirectory() as folder:
                image = Path(folder) / f"{data['image']}-v{version}.bin"
                image.write_bytes(b'fixture\0' + (data['marker'] + version + '\0').encode())
                result = manifest.describe_product(project, image)
                ids = [item['id'] for item in result['components']]
                self.assertIn('torus-reverb' if effect == 'torus' else 'ambient-reverb', ids)
                self.assertIn('mod-on-daisy', ids)
                self.assertFalse(result['product']['legacy_device_version'])
                self.assertTrue(all(item['kind'] != 'panel' for item in result['components']))
                self.assertEqual(len(result['compatible_control_panels']), 3)
                image.write_bytes(b'incorrect firmware identity')
                with self.assertRaisesRegex(ValueError, 'identity'):
                    manifest.describe_product(project, image)
        with self.assertRaisesRegex(ValueError, 'Unknown product'):
            manifest.describe_product('does-not-exist')

    def test_unknown_dependency_and_cycle(self):
        data = json.loads((ROOT / 'components/registry.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            registry = copy_version_sources(data, root)
            data['components']['mod-on-daisy']['depends'] = ['missing']
            registry.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'Unknown component'):
                manifest.load_registry(root)
            data['components']['mod-on-daisy']['depends'] = ['mod-editor-juce']
            registry.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'cycle'):
                manifest.load_registry(root)

    def test_shared_control_consumers(self):
        suites = selection.select_suites(['modules/mod-on-daisy/include/mod_on_daisy/engine.h'])
        for key in ('toy', 'kekule', 'messier', 'ferrum', 'mod', 'editor', 'submodules'):
            self.assertTrue(suites[key], key)

    def test_nebulae_columns_reach_their_readers(self):
        suites = selection.select_suites(['instruments/messier/src/modulation.h'])
        for key in ('messier', 'mod', 'editor'):
            self.assertTrue(suites[key], key)

    def test_fx_consumers(self):
        suites = selection.select_suites(['common/audio/fx_contract.h'])
        self.assertTrue(suites['fx'] and suites['kekule'])
        self.assertTrue(suites['toy'])
        self.assertFalse(suites['ferrum'])
        suites = selection.select_suites(['effects/fourier/src/wet_path.cpp'])
        self.assertTrue(suites['fx'] and suites['kekule'] and suites['fourier'])
        suites = selection.select_suites(['instruments/kekule/torus/dsp/fx/reverb.h'])
        self.assertTrue(suites['fx'] and suites['kekule'])
        # Tape FX DSP: its own suite, the shared FX contract test and its Toy Piano consumer.
        suites = selection.select_suites(['effects/tape-fx/src/tape_fx.h'])
        self.assertTrue(suites['tape'] and suites['fx'] and suites['toy'] and suites['submodules'])
        self.assertFalse(suites['ferrum'])
        suites = selection.select_suites(['effects/tape-fx/tests/test_tape_fx.cpp'])
        self.assertTrue(suites['tape'] and suites['submodules'])
        self.assertFalse(suites['toy'] or suites['kekule'] or suites['ferrum'])

    def test_bootloader_entry(self):
        # Every firmware product embeds the shared bootloader entry with its own version;
        # the panels that send its request depend on it.
        data = manifest.load_registry()
        self.assertEqual(manifest.read_version(data['components']['bootloader-entry']['version']), '1.0.0')
        for name in data['products']:
            ids = [item['id'] for item in manifest.describe_product(name)['components']]
            self.assertIn('bootloader-entry', ids, name)
        for panel in ('mod-editor-web', 'mod-editor-juce', 'mod-editor-vst3'):
            self.assertIn('bootloader-entry', data['components'][panel]['depends'])
        suites = selection.select_suites(['common/bootloader/bootloader_entry.h'])
        for key in ('bootloader', 'toy', 'kekule', 'messier', 'ferrum', 'fourier', 'tape', 'mod',
                    'diagnostics', 'submodules'):
            self.assertTrue(suites[key], key)

    def test_sd_driver_consumers(self):
        # Nebulae links the read-only profile and the card reader, the looper the writable
        # profile and the reader; the Diagnostics card-reader image links only the reader.
        # Nothing else runs.
        suites = selection.select_suites(['common/sd/ro_sd.c'])
        self.assertTrue(suites['sd'] and suites['messier'] and suites['ferrum'] and suites['submodules'])
        for key in ('toy', 'kekule', 'fourier', 'tape', 'bootloader', 'diagnostics'):
            self.assertFalse(suites[key], key)
        reader = selection.select_suites(['common/sd/reader/msc_bot.cpp'])
        self.assertTrue(reader['sd'] and reader['messier'] and reader['diagnostics'] and reader['ferrum'])
        self.assertFalse(reader['toy'])
        ddp = selection.select_suites(['diagnostics/protocol/ddp.cpp'])
        self.assertTrue(ddp['messier'] and ddp['ferrum'])
        self.assertFalse(selection.select_suites(['diagnostics/windows/daisy_diag/looper.py'])['ferrum'])
        self.assertTrue(selection.select_suites(['Makefile'])['sd'])

    def test_sd_compositions(self):
        # Every SD image records its driver, exactly one filesystem profile and the reader.
        data = manifest.load_registry()
        for key in ('sd-driver', 'sd-fs-readonly', 'sd-fs-writable', 'sd-reader'):
            self.assertEqual(data['components'][key]['kind'], 'storage')
            self.assertTrue(manifest.read_version(data['components'][key]['version']))
        expected = {'messier': 'sd-fs-readonly', 'ferrum': 'sd-fs-writable', 'ferrum-mod': 'sd-fs-writable'}
        for project, profile in expected.items():
            components = data['products'][project]['components']
            self.assertIn('sd-driver', components)
            self.assertIn('sd-reader', components)
            self.assertEqual([c for c in components if c.startswith('sd-fs-')], [profile])

    def test_acid_seq_components(self):
        # Components are registered with their version sources; products follow only
        # with their first validated build (BUILDABLE_PROJECTS == products above).
        data = manifest.load_registry()
        expected = {'step-seq': 'sequencer', 'acid-303': 'instrument', 'saturation': 'dsp', 'fast-math': 'dsp',
                    'drive': 'effect', 'stereo-delay': 'effect'}
        for key, kind in expected.items():
            self.assertEqual(data['components'][key]['kind'], kind)
            self.assertRegex(manifest.read_version(data['components'][key]['version']), r'^\d+\.\d+\.\d+$')
        self.assertIn('saturation', data['components']['drive']['depends'])
        self.assertIn('fx-contract', data['components']['stereo-delay']['depends'])
        self.assertIn('filter-core', data['products']['toy-piano-filter']['components'])
        self.assertEqual(data['components']['saturation']['version']['path'], 'common/dsp/saturation.h')
        mk = (ROOT / 'projects.mk').read_text()
        for project in ('step-seq', 'acid-303', 'drive-fx', 'delay-fx', 'babbage'):
            self.assertRegex(mk, r'PROJECT_STATUS_' + re.escape(project) + r'\s*:=\s*(planned|buildable)')
        # Registered products name the device ID their firmware reports in IDENTIFY (D9).
        for name, product in data['products'].items():
            if 'device_id' not in product:
                continue
            source = ROOT / product['directory'].replace('/build', '') / 'src' / 'main.cpp'
            self.assertIn(f'"{product["device_id"]}"', source.read_text(encoding='utf-8'), name)

    def test_component_kinds(self):
        data = json.loads((ROOT / 'components/registry.json').read_text())
        self.assertIn('sequencer', manifest.KINDS)
        self.assertIn('dsp', manifest.KINDS)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            registry = copy_version_sources(data, root)
            registry.write_text(json.dumps(data))
            self.assertIn('step-seq', manifest.load_registry(root)['components'])
            data['components']['saturation']['kind'] = 'library'
            registry.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'Invalid kind'):
                manifest.load_registry(root)

    def assertOnly(self, suites, selected, label):
        selected = set(selected) | {'components'}
        for key, value in suites.items():
            if key == 'submodules':
                continue
            self.assertEqual(value, key in selected, f'{label}: {key}')

    def test_acid_seq_consumers(self):
        cases = {
            # Shared Step Seq base: every standalone firmware built on it (Codex F14).
            'sequencers/step-seq/include/step_seq/engine.h': ACID_SEQ_SUITES,
            'sequencers/step-seq/include/step_seq/spsc.h': ACID_SEQ_SUITES + ('streichwurst', 'mendelejew'),
            'sequencers/step-seq/include/step_seq/controls.h': ACID_SEQ_SUITES,
            'sequencers/step-seq/include/step_seq/diagnostics.h': ACID_SEQ_SUITES + ('streichwurst', 'mendelejew'),
            'sequencers/step-seq/tests/fakes/desktop_devkit.h': ACID_SEQ_SUITES + ('streichwurst', 'mendelejew'),
            'sequencers/step-seq/include/step_seq/device.h': ACID_SEQ_SUITES + ('editor', 'streichwurst', 'mendelejew'),
            'sequencers/step-seq/include/step_seq/sq_protocol.h': ACID_SEQ_SUITES + ('editor', 'streichwurst',
                                                                                      'mendelejew'),
            # Step Seq's own parts.
            'sequencers/step-seq/include/step_seq/midi_out.h': ('stepseq', 'babbage'),
            'sequencers/step-seq/include/step_seq/params.h': ('stepseq', 'babbage'),
            'sequencers/step-seq/src/main.cpp': ('stepseq', 'babbage'),
            'instruments/acid-303/include/acid303/voice.h': ('acid303', 'babbage'),
            # New effect cores and adapters also run the shared FX contract test.
            'effects/drive/include/drive/drive.h': ('drive', 'fx', 'babbage'),
            'effects/stereo-delay/include/stereo_delay/delay.h': ('delay', 'fx', 'babbage', 'streichwurst'),
            'instruments/babbage/src/main.cpp': ('babbage',),
            # The filter core and its test product.
            'modules/filter-core/include/filter_core/ladder.h': ('filter', 'toy'),
            # Shared saturation: its consumers only, no longer every suite.
            'common/dsp/saturation.h': ('tape', 'toy', 'drive', 'delay', 'fx', 'babbage', 'filter'),
            'common/dsp/fastmath.h': ('tape', 'toy', 'drive', 'delay', 'fx', 'babbage', 'filter'),
            'common/audio/fx_contract.h': ('toy', 'kekule', 'tape', 'fx', 'drive', 'delay', 'babbage', 'streichwurst',
                                           'cumulonimbus'),
            # Cumulonimbus: its own suite; the Toy Piano product also runs the Toy Piano suite.
            'effects/cumulonimbus/src/clouds/grain.h': ('cumulonimbus',),
            'instruments/toy-piano/src/cumulonimbus_host.h': ('toy', 'cumulonimbus'),
            'sequencers/step-seq/contracts/parameters.json': ACID_SEQ_SUITES + ('editor', 'streichwurst', 'mendelejew'),
            'sequencers/step-seq/docs/PROTOCOL.md': ACID_SEQ_SUITES + ('editor', 'streichwurst', 'mendelejew'),
            'tests/fixtures/acid-seq/manifest.json': ('acid303', 'drive', 'delay', 'babbage'),
            'sequencers/README.md': (),
            'sequencers/step-seq/README.md': ('stepseq', 'babbage'),
            # Streichwurst: its own suite; the contract also regenerates the editor labels.
            'instruments/streichwurst/include/streichwurst/instrument.h': ('streichwurst',),
            'effects/streichwurst-fx/include/streichwurst_fx/ensemble.h': ('streichwurst',),
            'instruments/streichwurst/contracts/parameters.json': ('streichwurst', 'editor'),
            'instruments/streichwurst/src/register.h': ('streichwurst', 'editor'),
            'sequencers/step-seq/tools/gen_params.py': ('stepseq', 'babbage', 'streichwurst', 'mendelejew', 'editor'),
            # MENDELEJEW: its own suite. Its contract is firmware-only until the editors have pages.
            'instruments/mendelejew/voice/instrument.cc': ('mendelejew',),
            'instruments/mendelejew/pinned/core/elements/dsp/voice.cc': ('mendelejew',),
            'instruments/mendelejew/contracts/parameters.json': ('mendelejew',),
            'instruments/mendelejew/src/main.cpp': ('mendelejew',),
        }
        for path, selected in cases.items():
            suites = selection.select_suites([path])
            self.assertOnly(suites, selected, path)
            self.assertEqual(suites['submodules'], bool(set(selected) - {'fx', 'editor'}), path)
        diagnostics = selection.select_suites(['modules/mod-on-daisy/adapters/callback_diagnostics.h'])
        for key in ACID_SEQ_SUITES:
            self.assertTrue(diagnostics[key], key)
        for path in ('Makefile', 'projects.mk', 'common/bootloader/bootloader_entry.h', '.github/workflows/quick.yml'):
            suites = selection.select_suites([path])
            for key in ACID_SEQ_SUITES:
                self.assertTrue(suites[key], f'{path}: {key}')
        # Changes elsewhere leave the BABBAGE suites alone.
        for path in ('instruments/toy-piano/src/toy_piano.cpp', 'effects/tape-fx/src/tape_fx.h',
                     'editors/mod-on-daisy/web/mod_protocol.js', 'common/sd/ro_sd.c'):
            suites = selection.select_suites([path])
            for key in ACID_SEQ_SUITES + ('streichwurst', 'mendelejew'):
                self.assertFalse(suites[key], f'{path}: {key}')
        # Streichwurst sources leave the other instruments alone.
        suites = selection.select_suites(['instruments/streichwurst/src/main.cpp'])
        self.assertOnly(suites, ('streichwurst',), 'streichwurst main')
        self.assertTrue(suites['submodules'])


if __name__ == '__main__':
    unittest.main()
