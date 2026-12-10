"""Firmware selection, package and release checks with local fixtures and a fake API."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import firmware_release as fw
from component_manifest import load_registry, product_version_source, read_version
from generate_firmware_catalog import generated_files

COMMIT = 'a' * 40
PROJECT = 'ferrum'
TAG = 'ferrum-v0.6.1'
VERSION = '0.6.1'
PRODUCT = {'directory': 'instruments/ferrum/build', 'image': 'Ferrum'}
IMAGE = fw.image_name(PRODUCT, VERSION)


class FakeGitHub:
    repository = 'sscheidl/Daisy-Seed'

    def __init__(self):
        self.releases = []
        self.tags = set()
        self.assets = []
        self.writes = []
        self.fail_upload = False
        self.fail_list = False

    def tagged(self, tag):
        return tag in self.tags

    def list(self, route):
        if route == 'releases':
            if self.fail_list:
                raise subprocess.CalledProcessError(1, 'gh api')
            return self.releases
        return self.assets

    def write(self, route, method, values):
        self.writes.append((route, method, values))
        if method == 'POST':
            self.releases.append(dict(values, id=7, html_url='https://example.invalid/draft'))
        else:
            self.releases[0].update(values)
        return self.releases[0]

    def upload(self, release, path):
        if self.fail_upload:
            raise OSError('upload failed')
        self.assets.append({'name': path.name, 'state': 'uploaded', 'digest': f'sha256:{fw.sha256(path)}'})


class CatalogueTests(unittest.TestCase):
    def test_generated_choices_make_catalogue_and_overview_match_registry(self):
        for name, expected in generated_files().items():
            self.assertEqual((ROOT / name).read_text(encoding='utf-8'), expected, name)
        registry = load_registry()
        workflow = (ROOT / '.github/workflows/build.yml').read_text(encoding='utf-8')
        choices = workflow.split('# BEGIN GENERATED PROJECTS\n')[1].split('# END GENERATED PROJECTS')[0]
        self.assertEqual([line.strip()[2:] for line in choices.splitlines() if line.strip()],
                         sorted(registry['products']))
        for project in registry['planned']:
            self.assertNotIn(project, choices)

    def test_invalid_selection_fails_before_network_or_build(self):
        for project in ('all', 'grain-cloud', 'ferrum;echo unsafe'):
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/firmware_release.py'),
                                     'preflight', project], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Unknown firmware project', result.stderr)

    def test_release_notes_render_for_every_product(self):
        data = load_registry()
        for project, product in data['products'].items():
            with self.subTest(project=project):
                version = read_version(product_version_source(data, product))
                name = fw.image_name(product, version)
                manifest = {'image': {'name': name, 'bytes': 1, 'sha256': 'a' * 64}}
                notes = fw.release_notes('example/repo', project, product, version, COMMIT, manifest)
                self.assertIn(f'{project} v{version}', notes)
                self.assertIn(product.get('flash_guide', 'docs/FLASHING.md'), notes)
                self.assertIn('NOT MEASURED', notes)

    def test_paginated_api_uses_all_entries_and_exact_git_ref(self):
        api = fw.GitHub('example/repo')
        with patch.object(api, 'request', return_value='{"tag_name":"v0.1"}\n{"tag_name":"v0.2"}') as req:
            self.assertEqual(api.list('releases')[-1]['tag_name'], 'v0.2')
            req.assert_called_once_with('repos/example/repo/releases?per_page=100',
                                        '--paginate', '--jq', '.[] | @json')
        with patch.object(api, 'request', return_value='[{"ref":"refs/tags/ferrum-v0.6.10"}]'):
            self.assertFalse(api.tagged(TAG))


class DraftTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.package = self.root / 'package'
        self.package.mkdir()
        (self.package / IMAGE).write_bytes(b'firmware fixture')
        self.manifest = {
            'repository_commit': COMMIT, 'working_tree_dirty': False,
            'product': {'id': PROJECT, 'version': VERSION},
            'image': {'name': IMAGE, 'bytes': (self.package / IMAGE).stat().st_size,
                      'sha256': fw.sha256(self.package / IMAGE)},
        }
        (self.package / 'COMPONENTS.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        (self.package / 'BUILD.txt').write_text(f'Commit: {COMMIT}\n', encoding='utf-8')
        (self.package / 'SHA256SUMS').write_text(
            ''.join(f'{fw.sha256(path)}  {path.name}\n' for path in sorted(self.package.iterdir())),
            encoding='utf-8')
        self.api = FakeGitHub()

    def save(self):
        return fw.save_draft(self.api, PROJECT, PRODUCT, VERSION, COMMIT, TAG, None, self.package)

    def find(self, legacy=None):
        return fw.find_draft(self.api, TAG, legacy, COMMIT, fw.asset_names(PRODUCT, VERSION))

    def test_package_is_uploaded_once_and_reused(self):
        release, reused = self.save()
        self.assertFalse(reused)
        self.assertTrue(release['draft'])
        self.assertEqual(release['target_commitish'], COMMIT)
        self.assertIn('NOT MEASURED', release['body'])
        self.assertIn(self.manifest['image']['sha256'], release['body'])
        self.assertIn('docs/FLASHING.md', release['body'])
        self.assertIn(fw.PENDING, self.api.writes[0][2]['body'])
        self.assertEqual(set(self.api.writes[1][2]), {'name', 'body'})  # never publish or retarget
        self.assertEqual(self.find(), release)
        self.assertEqual(self.save(), (release, True))
        self.assertEqual(len(self.api.writes), 2)
        self.assertEqual(len(self.api.assets), 4)

    def test_existing_tag_and_legacy_tag(self):
        self.api.tags.add(TAG)
        with self.assertRaisesRegex(ValueError, 'Git tag already exists'):
            self.find()
        self.api.tags = {'v0.6.1'}
        with self.assertRaisesRegex(ValueError, 'legacy Git tag'):
            self.find(legacy='v0.6.1')
        self.assertEqual(self.api.writes, [])

    def test_published_legacy_and_conflicting_releases(self):
        self.api.releases = [{'tag_name': TAG, 'draft': False, 'html_url': 'https://example.invalid/published'}]
        with self.assertRaisesRegex(ValueError, 'already been published'):
            self.find()
        self.api.releases[0].update(tag_name='v0.6.1', draft=True)
        with self.assertRaisesRegex(ValueError, 'legacy release'):
            self.find(legacy='v0.6.1')
        self.api.releases[0].update(tag_name=TAG, target_commitish='b' * 40)
        with self.assertRaisesRegex(ValueError, 'selected commit'):
            self.find()
        self.api.releases.append(self.api.releases[0])
        with self.assertRaisesRegex(ValueError, 'multiple releases'):
            self.find()
        self.assertEqual(self.api.writes, [])

    def test_api_failure_blocks_creation(self):
        self.api.fail_list = True
        with self.assertRaises(subprocess.CalledProcessError):
            self.save()
        self.assertEqual(self.api.writes, [])

    def test_upload_failure_leaves_incomplete_draft_and_blocks_unsafe_retries(self):
        self.api.fail_upload = True
        with self.assertRaisesRegex(OSError, 'upload failed'):
            self.save()
        self.assertEqual(len(self.api.writes), 1)
        self.assertIn(fw.PENDING, self.api.releases[0]['body'])
        self.api.fail_upload = False
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            self.save()
        self.assertEqual(len(self.api.writes), 1)

    def test_tampered_asset_and_incomplete_package_fail_closed(self):
        self.save()
        self.api.assets[0]['digest'] = None
        with self.assertRaisesRegex(ValueError, 'digests differ'):
            self.find()
        self.api = FakeGitHub()
        (self.package / IMAGE).write_bytes(b'wrong image')
        with self.assertRaisesRegex(ValueError, 'manifest disagrees'):
            self.save()
        (self.package / IMAGE).unlink()
        with self.assertRaisesRegex(ValueError, 'missing required files'):
            self.save()
        self.assertEqual(self.api.writes, [])

    def test_build_failure_prevents_staging(self):
        with patch.object(fw, 'output', side_effect=['', ' commit submodule', 'pinned GCC', VERSION]), \
                patch.object(fw.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'make')) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                fw.run_build(PROJECT, PRODUCT, VERSION, COMMIT, self.root / 'failed', self.api.repository)
        self.assertFalse((self.root / 'failed').exists())
        self.assertEqual(run.call_count, 1)


if __name__ == '__main__':
    unittest.main()
