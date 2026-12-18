"""Slice the two rear-center print STLs and check the new and existing pockets."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import build_rear_center as R
import slicer_check_v5 as S


def rear_center_regions():
    regions = S.pocket_regions()
    corner = regions['H1']
    (well, well_top), (_, slot_top) = corner['gables']
    length = R.FRONT - R.Y
    slot = ((-1, 0, 0), (1, 0, length))
    regions['H5'] = dict(corner, axis=(R.X, R.Y), along=(0, 1), extent=length,
                         gables=((well, well_top), (slot, slot_top)))
    return regions


def main(out):
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    folder = Path(os.environ.get('BAMBU_PROFILES', exe.parent / 'resources/profiles/BBL'))
    flat = S.s4.profiles(folder)
    manifest_path = out / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf8'))
    regions = rear_center_regions()
    report = dict(hardware='NOT_MEASURED', bambu_studio=S.studio_version(exe), machine=S.MACHINE,
                  process=S.PROCESS, filament=S.FILAMENT, manifest_sha256=R.sha(manifest_path), runs={})
    # Keep toolpaths local and temporary. Each shell is centered on its own plate.
    work = S.REPO / 'build/v5'
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='rear-center-slice-', dir=work) as temp:
        work = Path(temp)
        machine, filament = work / 'machine.json', work / 'filament.json'
        report['profile_chain'] = dict(
            machine=S.s4.write_profile(flat, 'machine', S.MACHINE, machine),
            filament=S.s4.write_profile(flat, 'filament', S.FILAMENT, filament))
        for name, part in manifest['parts'].items():
            upper = name.startswith('carrier')
            job = work / name
            job.mkdir()
            source = R.B.ROOT / part['file']
            assert R.sha(source) == part['sha256']
            stl = job / 'part.stl'
            shutil.copyfile(source, stl)
            settings = dict(S.OVERRIDES, wall_generator='arachne',
                            enable_support='1' if upper else '0')
            process = job / 'process.json'
            profile = S.s4.write_profile(flat, 'process', S.PROCESS, process, settings)
            run = subprocess.run(
                [str(exe), '--slice', '0', '--load-settings', f'{machine};{process}',
                 '--load-filaments', str(filament), '--outputdir', str(job), str(stl)],
                capture_output=True, text=True, cwd=job, timeout=300)
            gcode = job / 'plate_1.gcode'
            if run.returncode or not gcode.exists():
                details = (run.stdout + run.stderr)[-3000:]
                if (job / 'result.json').exists():
                    details += (job / 'result.json').read_text(encoding='utf8')
                raise RuntimeError(f'{name}: Bambu Studio exit {run.returncode}\n{details}')
            plate = json.loads((job / 'result.json').read_text(encoding='utf8'))['sliced_plates'][0]
            _, result = S.analyse(gcode.read_text(encoding='utf8', errors='replace'), part,
                                  regions if upper else None)
            report['runs'][name] = dict(
                stl_sha256=part['sha256'], overrides=settings, process_chain=profile,
                estimated_time_s=round(plate['total_predication']),
                filament_g=round(sum(f['total_used_g'] for f in plate['filaments']), 2),
                warning=' '.join(plate.get('warning_message', '').split()), **result)
            print(name, report['runs'][name], flush=True)

    (out / 'slicer-check.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    for run in report['runs'].values():
        assert not run['warning'], run['warning']
        assert run['bed_margin_mm'] > 0
        for region in (run['nut_pocket_support'] or {}).values():
            assert region['pocket_and_slot_mm'] + region['screw_hole_mm'] <= S.OVERLAP_TOLERANCE_MM


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', nargs='?', default=R.FOLDER,
                        choices=(R.FOLDER, 'rear-center-nylon-8-plus-6'))
    main(R.B.ROOT / parser.parse_args().variant)
