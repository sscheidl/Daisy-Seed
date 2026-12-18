"""Verify the assembled rear-center variant using the exported print meshes."""

import json

import numpy as np
import trimesh

import check_combined_cover as C
import build_rear_center as R
import drawings_v5 as D
import validate_v5 as V

B = R.B
X, Y = R.X, R.Y
Z0 = V.LV['bottom']
EPS = V.TOUCH


def F(name):
    return B.b('fastening', name)


def load_part(meta):
    path = B.ROOT / meta['file']
    assert R.sha(path) == meta['sha256']
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split()) == 1, path
    matrix = np.asarray(meta['print_to_installed'])
    assert abs(np.linalg.det(matrix[:3, :3]) - 1) < 1e-8
    mesh.apply_transform(B.REFLECT @ matrix)
    solid = V.to_manifold(mesh)
    assert solid.status() == B.m.Error.NoError
    return solid


def delta(first, second):
    return (first - second).volume() + (second - first).volume()


def shadow(solid):
    bounds = solid.bounding_box()
    return C.insertion_shadow(solid, bounds[2] - 0.1, bounds[5] + 1)


def upward_collision(mover, fixed):
    """Interference anywhere on the straight path upward to the seated pose."""
    return V.overlap(mover.mirror((0, 0, 1)), shadow(fixed.mirror((0, 0, 1))))


def check_motion(tray, shell, local_tray, local_shell, plate):
    # This window contains all edits. Outside it compare to the validated V5 meshes.
    hardware = B.union([V.BOARD, V.SMD_ALL, V.SEED1, V.NOSES, *V.THT.values()])
    travelers = dict(PCB=V.BOARD, rear_panel=plate, jack_bodies_and_noses=V.THT['audio_jacks'] + V.NOSES
                     + V.THT['cv_jacks'])
    lower_at_contact = local_tray.translate((0, 0, -R.LANDING_Z))
    sections = lower_at_contact.slice(-0.002) ^ local_shell.slice(0.002)
    area = sections.area()
    assert area > 50
    local_pair = local_shell + lower_at_contact
    clearances = {name: round(V.gap(local_pair, obstacle), 4) for name, obstacle in travelers.items()}
    clearances['nylon_supports'] = round(local_pair.min_gap(V.NYLON, 150), 4)
    assert clearances['PCB'] >= 0.34 and clearances['rear_panel'] >= 1.45, clearances
    assert min(clearances.values()) > 0
    # The upper is lowered over the populated board with the panel already on it.
    # Test the tray from below after seating the upper, including local closure.
    checks = dict(
        lower_shell_seated_interference_mm3=V.overlap(tray, shell),
        shell_straight_down_mm3=V.overlap(local_shell, shadow(hardware + plate)),
        tray_straight_up_to_contact_mm3=upward_collision(lower_at_contact, shell + hardware + plate),
        lower_shell_nylon_support_interference_mm3=V.overlap(lower_at_contact, V.NYLON),
        local_closure_thin_PCB_mm3=V.overlap(local_tray.translate((0, 0, 0.1)), shell + hardware + plate),
        rear_panel_rearward_play_interference_mm3=V.overlap(local_shell + lower_at_contact,
                                                          plate.translate((0, -B.b('plate', 'gap'), 0))),
    )
    assert all(value <= EPS for value in checks.values()), checks
    return dict(clearance_mm=clearances, landing_area_mm2=round(area, 3),
                motion_interference_mm3={key: round(value, 6) for key, value in checks.items()})


def check_fastener(tray, shell):
    flange, nut_af, nut_h = F('flange'), F('nut_af'), F('nut_height')
    seat = R.HEAD_SEAT_Z - R.LANDING_Z
    length = F('screw_length')
    tip = seat + length
    full_reach = tip - flange
    assert full_reach >= nut_h + 0.35

    top = flange + F('nut_pocket_height') + F('nut_clearance') / 2 - 0.02
    riding = B.hex_z(X, Y, top - nut_h, top, nut_af, 'x')
    travel = R.FRONT - Y + nut_af / np.sqrt(3) + 1
    insertion = (riding + riding.translate((0, travel, 0))).hull()
    resting = riding.translate((0, 0, F('nut_trap')['depth']))
    seated = B.hex_z(X, Y, flange, flange + nut_h, nut_af, 'x')
    turned = B.hex_z(X, Y, flange + 0.1, flange + 0.1 + nut_h, nut_af, 'y')
    nut_interference = V.overlap(shell, insertion + (riding + resting).hull())
    assert nut_interference <= EPS, nut_interference
    clamp_motion_interference = V.overlap(shell, (resting + seated).hull())
    assert clamp_motion_interference <= EPS, clamp_motion_interference
    assert V.overlap(shell, resting.translate((0, 1, 0))) > EPS
    assert V.overlap(shell, turned) > EPS

    # Swept head and shank envelopes, from the bottom through final seating.
    head = F('screw_head_diameter')
    shaft = B.cyl(X, Y, Z0 - 20, 3.0, R.HEAD_SEAT_Z + length - Z0 + 20)
    head_path = B.cyl(X, Y, Z0 - 20, head, R.HEAD_SEAT_Z - Z0 + 20)
    driver = B.cyl(X, Y, Z0 - 20, R.DRIVER_DIAMETER,
                   R.HEAD_SEAT_Z - F('screw_head_height') - Z0 + 20)
    path = (shaft + head_path + driver).translate((0, 0, -R.LANDING_Z))
    case = tray.translate((0, 0, -R.LANDING_Z)) + shell
    offsets = [(0, 0), (0.15, 0), (-0.15, 0), (0, 0.15), (0, -0.15)]
    worst = max(V.overlap(case, path.translate((dx, dy, 0))) for dx, dy in offsets)
    assert worst <= EPS, worst
    assert V.overlap(case, path.translate((0.4, 0, 0))) > EPS
    return dict(screw='M3x6, no washer', under_head_stack_mm=round(flange - seat, 3),
                full_nut_height_mm=nut_h, nominal_protrusion_mm=round(full_reach - nut_h, 3),
                overlap_at_2mm_open_mm=round(full_reach - 2, 3),
                driver_reach_from_base_mm=round(R.HEAD_SEAT_Z - F('screw_head_height') - Z0, 3),
                max_path_interference_mm3=round(worst, 6),
                nut_insertion_interference_mm3=round(nut_interference, 6),
                nut_clamping_motion_interference_mm3=round(clamp_motion_interference, 6),
                nut_trap_and_anti_rotation='PASS')


def check_walls(tray, shell):
    # Gauge strips just under the nominal wall minima, probed against the mesh.
    def strip(y, z, width, height):
        return B.box(X - 0.04, y, z, 0.08, width, height)

    rear = B.q('outer')[1]
    tests = {
        'tray rear access wall': (tray, strip(rear + 0.01, Z0 + 0.01, 1.18, R.HEAD_SEAT_Z - Z0 - 0.02)),
        'tray inside access wall': (tray, strip(Y + R.ACCESS_DIAMETER / 2 + 0.01, Z0 + 0.01,
                                               0.83, R.HEAD_SEAT_Z - Z0 - 0.02)),
        'tray head-seat web': (tray, B.box(X + 1.8, Y - 0.04, R.HEAD_SEAT_Z + 0.01, 0.6, 0.08, 1.58)),
        'shell exterior nut wall': (shell, strip(rear + 0.01, F('flange') + 0.01, 1.09, F('nut_height'))),
        'shell slot cheek': (shell, B.box(X + 2.86, Y - 0.04, F('flange') + 0.01, 2.73, 0.08, F('nut_height'))),
        'shell pocket roof': (shell, B.box(X - 0.04, Y - 0.04, 7.76, 0.08, 0.08, 1.23)),
    }
    for name, (part, gauge) in tests.items():
        assert (gauge - part).volume() <= 0.0001, name
    return dict.fromkeys(tests, 'PASS')


def draw_section(local_tray, shell, plate):
    head_seat = R.HEAD_SEAT_Z - R.LANDING_Z
    head = F('screw_head_height')
    flange, nut_height = F('flange'), F('nut_height')
    screw = B.cyl(X, Y, head_seat - head, F('screw_head_diameter'), head)
    screw += B.cyl(X, Y, head_seat - B.E, 3.0, F('screw_length') + B.E)
    nut = B.hex_z(X, Y, flange, flange + nut_height, F('nut_af'), 'x')
    nut -= B.c.hole_z(X, Y, flange, flange + nut_height, 3.0)
    D.panel(
        {'tray': local_tray.translate((0, 0, -R.LANDING_Z)), 'carrier': shell, 'audio-rear-panel': plate},
        [(V.BOARD, D.REFS[0][1]), (screw + nut, D.REFS[1][1])],
        D.X_NORMAL, X, -2.0, (-15.3, 10.1), 'Rear-center section at shell contact',
        [(0, 'shell-to-shell landing'), (head_seat, 'head seat'), (flange, 'nut seat')],
        ['Rear outside to the left. PCB in green, audio panel in red, metal in gold.',
         'M3x6 hardware modeled at nominal dimensions. Physical fit NOT MEASURED.'],
        half=9).save(R.OUT / 'section.png', optimize=True)


def main():
    manifest_path = R.OUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf8'))
    for name, expected in manifest['original_and_companion_sha256'].items():
        assert R.sha(B.ROOT / 'print' / name) == expected
    tray, shell = (load_part(manifest['parts'][f'{name}-rear-center']) for name in ('tray', 'carrier'))
    window = B.box(X - 7, -9, Z0 - 0.1, 14, 9.1, 25)
    for name, part in [('tray', tray), ('carrier', shell)]:
        original = V.load(name)[1]
        assert delta(original - window, part - window) <= EPS, name
    plate = V.load('audio-rear-panel')[1]
    result = dict(hardware='NOT_MEASURED', status='DIGITALLY_VERIFIED',
                  manifest_sha256=R.sha(manifest_path), mesh_and_original_geometry='PASS')
    result.update(check_motion(tray, shell, tray ^ window, shell ^ window, plate))
    result['fastener'] = check_fastener(tray, shell)
    result['wall_gauges'] = check_walls(tray, shell)
    cover = B.ROOT / 'print/daisys-lab-combined-cover.stl'
    result['combined_cover_original'] = C.evaluate(cover)
    # Check the added material against the complete vertical cover motion.
    # The printed cover's installation transform is the one used by its validator.
    cover_mesh = trimesh.load_mesh(cover)
    cx, cy, _, _, _, cz = C.C.combined_cover().bounding_box()
    cover_mesh.apply_translation((cx, cy, -cz))
    cover_mesh.apply_transform(B.REFLECT @ B.rot_x(180))
    added_shell = (shell - V.load('carrier')[1]) ^ window
    intrusion = V.overlap(V.to_manifold(cover_mesh), shadow(added_shell))
    assert intrusion <= EPS
    result['shell_addition_in_combined_cover_vertical_path_volume_mm3'] = round(intrusion, 6)
    draw_section(tray ^ window, shell, plate)
    (R.OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
