"""Verify slicing for the magnetic deck variant without dispatching a print."""

import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import build_magnetic_deck as M
import build_daisy_logo_deck as logo
from build_combined_cover_orange_wordmark import read_parts
from slice_flat_upper import slice_part, summary
from slice_rear_center import rear_center_regions, S


def surface_height(model, x, y, outer, inner=0):
    """Highest printed Z with a model extrusion in the specified disk or ring."""
    heights = []
    for _, z, _, _, x0, y0, x1, y1 in model:
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if not length or max(x0, x1) < x - outer or min(x0, x1) > x + outer:
            continue
        if max(y0, y1) < y - outer or min(y0, y1) > y + outer:
            continue
        start, direction = (x0 - x, y0 - y), (dx / length, dy / length)
        outside = S.bore_length(start, direction, length, outer)
        inside = S.bore_length(start, direction, length, inner) if inner else 0
        if outside - inside > 0.005:
            heights.append(z)
    assert heights, (x, y, inner, outer)
    return round(max(heights), 4)


def pocket_layers(model, plate, pose, radius, rim_z, pocket_z, landing_z):
    bbox = plate['objects'][0]['bbox']
    offset = np.array([bbox['x'], bbox['y']])

    def at(x, y, outer, inner=0):
        cx, cy = (pose @ [x, y, 0, 1])[:2] + offset
        return surface_height(model, cx, cy, outer, inner)

    seats = [at(x, y, 2.0) for x, y in M.MAGNET_SITES]
    pads = [at(x, y, 6.85, radius + .45) for x, y in M.MAGNET_SITES]
    rim = [at(x, y, 0.65) for x, y in ((98, -7.65), (45, 118.6), (-2.8, 41), (197.8, 62))]
    assert np.allclose(seats, pocket_z, atol=.001), seats
    assert np.allclose(pads, landing_z, atol=.001), pads
    assert np.allclose(rim, rim_z, atol=.001), rim
    return dict(pocket_floor_z_mm=seats, landing_z_mm=pads, perimeter_z_mm=rim,
                measured_toolpath_depth_mm=round(abs(seats[0] - pads[0]), 3))


def main():
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    folder = Path(os.environ.get('BAMBU_PROFILES', exe.parent / 'resources/profiles/BBL'))
    flat = S.s4.profiles(folder)
    validation = json.loads((M.OUT / 'validation.json').read_text(encoding='utf8'))
    base = M.OUT / f'{M.TRAY}.stl'
    for path, key in [(base, 'base_sha256'), (M.FRAME_PATH, 'frame_sha256'), (logo.PROJECT, 'lid_sha256')]:
        assert M.R.sha(path) == validation[key]
    build = S.REPO / 'build/v5'
    build.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='magnetic-deck-slice-', dir=build) as temp:
        work = Path(temp)
        frame, text = slice_part(exe, work / 'frame', M.FRAME_PATH, ('--arrange', '0'), plate_index='1')
        pose = np.asarray(validation['frame_print_from_source'])
        meta = dict(print_to_installed=(M.B.REFLECT @ np.linalg.inv(pose)).tolist(),
                    print_size_mm=[*M.B.q('outer')[2:], M.FRAME_RIM])
        rear = rear_center_regions()['H5']
        regions = {'rear': rear, **{f'front_{x:g}': dict(rear, axis=(x, M.FRONT_REAR_SUM - M.R.Y), along=(0, -1))
                                    for x in M.FRONT_SCREWS}}
        model, scan = S.analyse(text, meta, regions)
        assert all(p['pocket_and_slot_mm'] + p['screw_hole_mm'] <= S.OVERLAP_TOLERANCE_MM
                   for p in scan['nut_pocket_support'].values()), scan['nut_pocket_support']
        frame_report = dict(summary(frame, scan, M.FRAME_PATH), insert_layers=pocket_layers(
            model, frame, pose, (M.MAGNET[0] + M.RECESS_PLAY) / 2, M.FRAME_RIM,
            M.LANDING - M.MAGNET_RECESS, M.LANDING))
        lid, text = slice_part(exe, work / 'lid', logo.PROJECT, ('--arrange', '0'), plate_index='1')
        _, inlay = read_parts(logo.PROJECT, logo.PARTS)
        lid_report = logo.check_toolpaths(inlay, lid, text)
        lid_pose = np.asarray(validation['lid_print_from_source'])
        top = M.B.levels()['cover_top']
        lid_report['insert_layers'] = pocket_layers(
            S.s4.parse(text), lid, lid_pose, (M.TARGET[0] + M.RECESS_PLAY) / 2,
            top - M.B.b('cover', 'ceiling'), top - M.LANDING - M.TARGET_RECESS, top - M.LANDING)
        for plate in (frame, lid):
            assert [item['id'] for item in plate['filaments'] if item['main_used_g'] > 0] == [1, 2]
        machine, process, filament = (work / f'{kind}.json' for kind in ('machine', 'process', 'filament'))
        S.s4.write_profile(flat, 'machine', S.MACHINE, machine)
        S.s4.write_profile(flat, 'process', S.PROCESS, process, dict(
            enable_support='0', wall_generator='arachne', curr_bed_type='Textured PEI Plate'))
        S.s4.write_profile(flat, 'filament', S.FILAMENT, filament)
        settings = ('--load-settings', f'{machine};{process}', '--load-filaments', str(filament))
        plate, text = slice_part(exe, work / 'base', base, settings)
        _, scan = S.analyse(text)
        assert scan['support_extrusion_mm'] == 0
    result = dict(hardware='NOT_MEASURED', bambu_studio=S.studio_version(exe), machine=S.MACHINE,
                  process=S.PROCESS, filament=S.FILAMENT, frame=frame_report, lid=lid_report,
                  base=summary(plate, scan, base))
    sliced_gap = (sum(r['insert_layers']['measured_toolpath_depth_mm'] for r in (frame_report, lid_report))
                  - M.MAGNET[1] - M.TARGET[1] - M.MAGNET_ADHESIVE)
    assert abs(sliced_gap - .4) < .001
    result['nominal_gap_from_toolpath_layers_mm'] = round(sliced_gap, 3)
    # The lid underside sits above the landing, while the frame rim also
    # extends above it. The clearance is the difference of those two steps.
    result['perimeter_clearance_from_toolpath_layers_mm'] = round(
        lid_report['insert_layers']['landing_z_mm'][0] - lid_report['insert_layers']['perimeter_z_mm'][0]
        - (frame_report['insert_layers']['perimeter_z_mm'][0]
           - frame_report['insert_layers']['landing_z_mm'][0]), 3)
    assert result['perimeter_clearance_from_toolpath_layers_mm'] >= .39
    assert min(result[k]['bed_margin_mm'] for k in ('frame', 'lid', 'base')) > 0
    (M.OUT / 'slicer-check.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    geometry = json.loads(logo.REPORT.read_text(encoding='utf8'))
    assert geometry['project_sha256'] == lid_report['sha256']
    geometry['slice'] = dict(lid_report, bambu_studio=result['bambu_studio'])
    (logo.REPORT).write_text(json.dumps(geometry, indent=2) + '\n', encoding='utf8')
    for name in ('frame', 'lid', 'base'):
        values = result[name]
        print(f"{name}: {values['estimated_time_s']} s, {sum(values['material_g']):.2f} g")


if __name__ == '__main__':
    main()
