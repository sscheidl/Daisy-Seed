#!/usr/bin/env python3
"""Build a verified firmware package, or save it as a GitHub release draft."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlencode

from component_manifest import (ROOT, describe_product, image_name, load_registry,
                                product_version_source, project_directory, read_version)

PENDING = '<!-- firmware-package: pending -->'
RECEIPT = re.compile(r'^<!-- firmware-package: (\{[^\n]*\}) -->$', re.MULTILINE)
LGPL = Path('DaisySP/DaisySP-LGPL')
LGPL_ARCHIVE = 'DaisySP-LGPL-source.tar.gz'
METADATA = {'BUILD.txt', 'COMPONENTS.json', 'SHA256SUMS'}


def output(*args, **kwargs):
    return subprocess.check_output(args, cwd=ROOT, text=True, **kwargs).strip()


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def asset_names(product, version):
    names = {image_name(product, version)} | METADATA
    if product.get('lgpl'):
        names |= {LGPL_ARCHIVE, 'RELINK.md'}
    return names


def repository_url(repository):
    return 'https://github.com/' + repository


def append_output(variable, value):
    if path := os.environ.get(variable):
        with open(path, 'a', encoding='utf-8') as file:
            file.write(value + '\n')


def announce(release, reused=False):
    message = 'Reused the verified release draft' if reused else 'Saved the verified release draft'
    print(f"{message}: {release['html_url']}")
    append_output('GITHUB_STEP_SUMMARY', f"[Release draft]({release['html_url']}) · {message}.")


class GitHub:
    def __init__(self, repository):
        self.repository = repository

    def request(self, endpoint, *args, **kwargs):
        return output('gh', 'api', endpoint, *args, **kwargs)

    def endpoint(self, route):
        return f'repos/{self.repository}/{route}'

    def list(self, route):
        response = self.request(self.endpoint(route) + '?per_page=100', '--paginate', '--jq', '.[] | @json')
        return [json.loads(line) for line in response.splitlines()]

    def tagged(self, tag):
        refs = json.loads(self.request(self.endpoint(f'git/matching-refs/tags/{tag}')))
        return any(ref['ref'] == f'refs/tags/{tag}' for ref in refs)

    def write(self, route, method, values):
        return json.loads(self.request(self.endpoint(route), '--method', method, '--input', '-',
                                       input=json.dumps(values)))

    def upload(self, release, path):
        endpoint = release['upload_url'].split('{', 1)[0] + '?' + urlencode({'name': path.name})
        self.request(endpoint, '--method', 'POST', '--header', 'Content-Type: application/octet-stream',
                     '--input', str(path))


def verify_assets(api, release, expected):
    assets = api.list(f"releases/{release['id']}/assets")
    observed = {asset['name']: asset.get('digest') for asset in assets if asset['state'] == 'uploaded'}
    if len(assets) != len(expected) or observed != expected:
        raise ValueError(f"{release['tag_name']}: release asset names or SHA-256 digests differ. "
                         f"Inspect the draft at {release['html_url']}.")


def find_draft(api, tag, legacy_tag, commit, names):
    if api.tagged(tag):
        raise ValueError(f'{tag}: a Git tag already exists. Use the existing release or resolve the tag conflict.')
    if legacy_tag and api.tagged(legacy_tag):
        raise ValueError(f'{tag}: legacy Git tag {legacy_tag} already represents this product version.')
    releases = [entry for entry in api.list('releases') if entry['tag_name'] in (tag, legacy_tag)]
    if not releases:
        return None
    if len(releases) != 1:
        raise ValueError(f'{tag}: multiple releases or drafts claim this product version.')
    release = releases[0]
    url = release['html_url']
    if release['tag_name'] != tag:
        raise ValueError(f"{tag}: legacy release {release['tag_name']} already represents this version ({url}).")
    if not release['draft']:
        raise ValueError(f'{tag}: this version has already been published ({url}).')
    if release['target_commitish'] != commit:
        raise ValueError(f"{tag}: draft targets {release['target_commitish']}, selected commit is {commit} ({url}).")
    receipt = RECEIPT.search(release.get('body') or '')
    if not receipt:
        raise ValueError(f'{tag}: existing draft is incomplete or unmanaged. Inspect it at {url}.')
    expected = json.loads(receipt[1])
    if set(expected) != names or any(not re.fullmatch(r'sha256:[a-f0-9]{64}', value)
                                     for value in expected.values()):
        raise ValueError(f'{tag}: invalid package receipt in the draft at {url}.')
    verify_assets(api, release, expected)
    return release


def run_build(project, product, version, commit, package, repository):
    if package.exists():
        raise ValueError(f'Package directory already exists: {package}')
    if output('git', 'status', '--porcelain', '--untracked-files=normal'):
        raise ValueError('Build a firmware package from a clean checkout.')
    submodules = output('git', 'submodule', 'status', '--recursive')
    if any(line.startswith(('-', '+', 'U')) for line in submodules.splitlines()):
        raise ValueError('Initialize all submodules at their pinned commits before building.')
    toolchain = output('arm-none-eabi-gcc', '--version')
    make = ['make', f'PROJECT={project}']
    if output(*make, '-s', 'version') != version:
        raise ValueError(f'{project}: Make and the component registry disagree on the firmware version.')

    build = [*make, '-j4', 'all']
    commands = [[*make, 'clean'], [*make, 'test'], [*make, 'test-sanitize']]
    if product.get('thread_test'):
        commands.append([*make, 'test-thread'])
    commands.append(build)
    image = ROOT / product['directory'] / image_name(product, version)
    commands.append([sys.executable, 'scripts/check-firmware.py', '--project', project, str(image)])
    if check := product.get('elf_check'):
        script, *options = check
        commands.append([sys.executable, f'scripts/{script}', str(image.with_suffix('.elf')), *options])
    if check := product.get('make_check'):
        commands.append(['make', '-C', project_directory(product), *product.get('make_args', []), check])
    for command in commands:
        print(f'+ {shlex.join(command)}', flush=True)
        subprocess.run(command, cwd=ROOT, check=True)

    manifest = describe_product(project, image)
    if manifest['repository_commit'] != commit or manifest['working_tree_dirty']:
        raise ValueError('Source checkout changed during firmware validation.')
    package.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=package.parent) as tmp:
        stage = Path(tmp) / 'package'
        stage.mkdir()
        shutil.copyfile(image, stage / image.name)
        if sha256(stage / image.name) != manifest['image']['sha256']:
            raise ValueError('BIN changed while staging the package.')
        (stage / 'COMPONENTS.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        checks = '\n'.join(shlex.join(command) for command in commands)
        build_info = (
            f'Project: {project}\nVersion: {version}\nCommit: {commit}\n'
            f'Ref: {os.environ.get("GITHUB_REF", "local checkout")}\nWorking tree: clean\n'
            f'Build time (UTC): {datetime.now(timezone.utc).isoformat(timespec="seconds")}\n'
            f'Make arguments: {shlex.join(product.get("make_args", [])) or "(defaults)"}\n'
            f'Build command: {shlex.join(build)}\n\nARM toolchain\n{toolchain}\n\n'
            f'Pinned submodules\n{submodules}\n\nCommands completed successfully\n{checks}\n'
        )
        if run_id := os.environ.get('GITHUB_RUN_ID'):
            build_info += f'\nWorkflow run: {repository_url(repository)}/actions/runs/{run_id}\n'
        (stage / 'BUILD.txt').write_text(build_info, encoding='utf-8')
        if product.get('lgpl'):
            add_lgpl_sources(stage, project, commit, repository)
        (stage / 'SHA256SUMS').write_text(
            ''.join(f'{sha256(path)}  {path.name}\n' for path in sorted(stage.iterdir())), encoding='utf-8')
        stage.rename(package)
    print(f'Verified package: {package} ({manifest["image"]["sha256"]})')


def add_lgpl_sources(stage, project, commit, repository):
    subprocess.run(['git', '-C', str(LGPL), 'archive', '--format=tar.gz',
                    '--prefix=DaisySP-LGPL/', '-o', str(stage / LGPL_ARCHIVE), 'HEAD'],
                   cwd=ROOT, check=True)
    text = f"""# DaisySP-LGPL source and relinking

This firmware links DaisySP-LGPL under LGPL-2.1. The accompanying source archive includes its license.

1. Clone {repository_url(repository)} and check out `{commit}`.
2. Run `git submodule update --init --recursive` and install the ARM toolchain in `docs/BUILD.md`.
3. Place the supplied DaisySP-LGPL source (or your modified copy) in `{LGPL.as_posix()}`.
4. Run `make PROJECT={project} -j4` from the repository root to compile and relink.
"""
    (stage / 'RELINK.md').write_text(text, encoding='utf-8')


def release_notes(repository, project, product, version, commit, manifest):
    source_url = f'{repository_url(repository)}/blob/{commit}/'
    directory = project_directory(product)
    notes = product.get('notes', f'{directory}/CHANGELOG.md')
    if not (ROOT / notes).is_file():
        notes = f'{directory}/README.md'
        if not (ROOT / notes).is_file():
            notes = f'{directory}/'
    heading = None
    if notes.endswith('CHANGELOG.md'):
        pattern = rf'^## (.*(?<![\d.]){re.escape(version)}(?![\d.]).*)$'
        # Some historical changelogs contain legacy punctuation elsewhere in the file.
        changelog = (ROOT / notes).read_text(encoding='utf-8', errors='replace')
        heading = re.search(pattern, changelog, re.MULTILINE)
    version_notes = f'{heading[1]}\n\n' if heading else ''
    notes_link = f'{source_url}{notes}'
    if notes.endswith('/'):
        notes_link = f'{repository_url(repository)}/tree/{commit}/{notes}'
    guide = product.get('flash_guide', 'docs/FLASHING.md')
    image = manifest['image']
    return (
        f'## {project} v{version}\n\n'
        f'{version_notes}[Version notes and project details]({notes_link})\n\n'
        f'Download `{image["name"]}` ({image["bytes"]:,} bytes) and verify it against `SHA256SUMS`.\n'
        f'BIN SHA-256: `{image["sha256"]}`\n\n'
        f'[Flash guide]({source_url}{guide}) · [Source commit]({repository_url(repository)}/commit/{commit})\n\n'
        '**Hardware acceptance: NOT MEASURED**\n\n'
        'Record the hardware result, date and BIN SHA-256 here. Publish this draft after acceptance.\n'
    )


def save_draft(api, project, product, version, commit, tag, legacy_tag, package):
    names = asset_names(product, version)
    existing = find_draft(api, tag, legacy_tag, commit, names)
    if existing:
        return existing, True

    if {path.name for path in package.iterdir()} != names:
        raise ValueError('Package is missing required files or contains unexpected attachments.')
    manifest = json.loads((package / 'COMPONENTS.json').read_text(encoding='utf-8'))
    image = manifest['image']
    digest = image['sha256']
    checksums = {name: sha256(package / name) for name in sorted(names)}
    if (image['name'] != image_name(product, version) or
            manifest['repository_commit'] != commit or
            manifest['working_tree_dirty'] or
            manifest['product']['id'] != project or manifest['product']['version'] != version or
            checksums[image['name']] != digest):
        raise ValueError('Package manifest disagrees with the build or selected project.')
    expected_sums = ''.join(f'{value}  {name}\n' for name, value in checksums.items() if name != 'SHA256SUMS')
    if (package / 'SHA256SUMS').read_text(encoding='utf-8') != expected_sums:
        raise ValueError('Package checksums disagree with the staged files.')
    expected = {name: f'sha256:{value}' for name, value in checksums.items()}
    notes = release_notes(api.repository, project, product, version, commit, manifest)
    release = api.write('releases', 'POST', {
        'tag_name': tag, 'target_commitish': commit, 'draft': True, 'name': f'{tag} (package incomplete)',
        'body': f'{PENDING}\n\n**Package incomplete. Hardware acceptance: NOT MEASURED.**\n'
                'Wait for the successful Firmware run summary before testing this draft.',
    })
    if not release['draft'] or release['tag_name'] != tag or release['target_commitish'] != commit:
        raise ValueError(f"{tag}: GitHub returned unexpected release metadata at {release['html_url']}.")
    print(f"Uploading to draft: {release['html_url']}", flush=True)
    for name in sorted(names):
        api.upload(release, package / name)
    verify_assets(api, release, expected)
    receipt = json.dumps(expected, separators=(',', ':'))
    ready = api.write(f"releases/{release['id']}", 'PATCH',
                      {'name': tag, 'body': f'{notes}\n<!-- firmware-package: {receipt} -->\n'})
    if not ready['draft'] or ready['target_commitish'] != commit or not RECEIPT.search(ready['body']):
        raise ValueError(f"{tag}: GitHub did not confirm the verified draft at {ready['html_url']}.")
    return ready, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preflight', 'build', 'draft'))
    parser.add_argument('project')
    parser.add_argument('--package', type=Path)
    args = parser.parse_args()
    try:
        data = load_registry()
        if args.project not in data['products']:
            raise ValueError(f'Unknown firmware project {args.project!r}. Run make list.')
        project = args.project
        product = data['products'][project]
        version = read_version(product_version_source(data, product))
        commit = output('git', 'rev-parse', 'HEAD')
        repository = os.environ.get('GITHUB_REPOSITORY', 'sscheidl/Daisy-Seed')
        if args.action == 'build':
            if args.package is None:
                parser.error('build requires --package')
            run_build(project, product, version, commit, args.package.resolve(), repository)
            return
        if os.environ.get('GITHUB_SHA', commit) != commit:
            raise ValueError('The checked-out commit differs from the dispatched commit.')
        api = GitHub(repository)
        tag = f'{project}-v{version}'
        legacy_tag = product.get('legacy_tag_prefix')
        if legacy_tag:
            legacy_tag += version
        if args.action == 'preflight':
            release = find_draft(api, tag, legacy_tag, commit, asset_names(product, version))
            append_output('GITHUB_OUTPUT', 'build=false' if release else 'build=true')
            append_output('GITHUB_OUTPUT', 'thread_test=true' if product.get('thread_test') else 'thread_test=false')
            if release:
                announce(release, reused=True)
            else:
                print(f'{tag} is available for commit {commit}.')
        else:
            if args.package is None:
                parser.error('draft requires --package')
            release, reused = save_draft(api, project, product, version, commit, tag, legacy_tag,
                                         args.package)
            announce(release, reused)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Firmware release: {error}\n')


if __name__ == '__main__':
    main()
