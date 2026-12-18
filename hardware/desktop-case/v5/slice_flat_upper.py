"""Slice the saved flat upper shell project and orange grille locally."""

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

import build_flat_upper as K
from slice_rear_center import rear_center_regions, S


def slice_part(exe, work, source, settings=(), plate_index='0'):
    work.mkdir()
    part = work / source.name
    shutil.copyfile(source, part)
    run = subprocess.run([str(exe), '--slice', plate_index, '--outputdir', str(work), *settings, str(part)],
                         cwd=work, capture_output=True, text=True, timeout=300)
    result = work / 'result.json'
    if run.returncode or not result.exists():
        detail = result.read_text(encoding='utf8') if result.exists() else run.stderr
        raise RuntimeError(f'{source.name}: Bambu Studio exit {run.returncode}\n{detail}')
    plate, = json.loads(result.read_text(encoding='utf8'))['sliced_plates']
    assert not plate['warning_message'], plate['warning_message']
    text = (work / 'plate_1.gcode').read_text(encoding='utf8', errors='replace')
    return plate, text


def summary(plate, scan, path):
    return dict(sha256=K.R.sha(path), estimated_time_s=round(plate['total_predication']),
                material_g=[round(item['total_used_g'], 2) for item in plate['filaments']],
                warning=plate['warning_message'], **scan)


def check_rail(plate, text):
    """Distinguish support in the open channel from support touching its guides."""
    box = plate['objects'][0]['bbox']
    x0, y0, _, _ = K.B.q('outer')
    face_x = box['x']
    end_x = face_x + K.GRILLE_END - x0
    center_y = box['y'] + K.GRILLE_Y - y0
    bounds = ((1, 0, end_x), (-1, 0, -face_x),
              (0, 1, center_y + 11.5), (0, -1, 11.5 - center_y))
    guides = ((*bounds, (0, -1, -(center_y + 10.1))),
              (*bounds, (0, 1, center_y - 10.1)),
              (*bounds, (-1, 0, -(end_x - 0.4))))
    channel, interfaces, contact = 0.0, 0.0, 0.0
    skip = tuple(x for x in S.s4.SKIP if x != 'Support')
    for _, z, feature, width, ax, ay, bx, by in S.s4.parse(text, skip=skip):
        if not feature.startswith('Support') or z > K.B.b('cover', 'roof') + 1e-6:
            continue
        length = math.hypot(bx - ax, by - ay)
        interval = S.clip_planes((ax, ay), (bx, by), bounds, width / 2)
        if interval:
            sublength = (interval[1] - interval[0]) * length
            channel += sublength
            if feature.startswith('Support interface'):
                interfaces += sublength
        for guide in guides:
            portion = S.clip_planes((ax, ay), (bx, by), guide, width / 2)
            if portion:
                contact += (portion[1] - portion[0]) * length
    assert max(contact, interfaces) <= S.OVERLAP_TOLERANCE_MM, (contact, interfaces)
    return dict(open_channel_support_mm=round(channel, 6), guide_support_mm=round(contact, 6),
                open_channel_support_interface_mm=round(interfaces, 6))


def main():
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    profiles = Path(os.environ.get('BAMBU_PROFILES', exe.parent / 'resources/profiles/BBL'))
    validation = json.loads((K.OUT / 'validation.json').read_text(encoding='utf8'))
    flat = S.s4.profiles(profiles)
    grille = K.OUT / f'{K.GRILLE}.stl'
    assert K.R.sha(K.PROJECT) == validation['project_sha256']
    assert K.R.sha(grille) == validation['grille_sha256']
    build = S.REPO / 'build/v5'
    build.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='flat-upper-slice-', dir=build) as temp:
        work = Path(temp)
        upper_plate, text = slice_part(exe, work / 'upper', K.PROJECT, ('--arrange', '0'), plate_index='1')
        assert [f['id'] for f in upper_plate['filaments'] if f['main_used_g'] > 0] == [1, 2]
        pose = np.asarray(validation['print_from_source'])
        meta = dict(print_to_installed=(K.B.REFLECT @ np.linalg.inv(pose)).tolist(),
                    print_size_mm=[*K.B.q('outer')[2:], K.B.levels()['cover_top']])
        _, scan = S.analyse(text, meta, rear_center_regions())
        assert all(p['pocket_and_slot_mm'] + p['screw_hole_mm'] <= S.OVERLAP_TOLERANCE_MM
                   for p in scan['nut_pocket_support'].values()), scan['nut_pocket_support']
        scan['grille_rail_support'] = check_rail(upper_plate, text)
        upper = summary(upper_plate, scan, K.PROJECT)
        machine, process, filament = (work / f'{kind}.json' for kind in ('machine', 'process', 'filament'))
        S.s4.write_profile(flat, 'machine', S.MACHINE, machine)
        S.s4.write_profile(flat, 'process', S.PROCESS, process, dict(
            enable_support='0', wall_generator='arachne', curr_bed_type='Textured PEI Plate'))
        S.s4.write_profile(flat, 'filament', S.FILAMENT, filament)
        settings = ('--load-settings', f'{machine};{process}', '--load-filaments', str(filament))
        grille_plate, text = slice_part(exe, work / 'grille', grille, settings)
        _, scan = S.analyse(text)
        assert scan['support_extrusion_mm'] == 0
        assert min(scan['bed_margin_mm'], upper['bed_margin_mm']) > 0
        result = dict(hardware='NOT_MEASURED', bambu_studio=S.studio_version(exe), machine=S.MACHINE,
                      process=S.PROCESS, filament=S.FILAMENT, upper=upper,
                      orange_grille=summary(grille_plate, scan, grille))
    (K.OUT / 'slicer-check.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    for name in ('upper', 'orange_grille'):
        values = result[name]
        print(f"{name}: {values['estimated_time_s']} s, {sum(values['material_g']):.2f} g")


if __name__ == '__main__':
    main()
