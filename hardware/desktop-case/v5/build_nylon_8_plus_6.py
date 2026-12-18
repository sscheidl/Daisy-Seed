"""Build and verify the rear-center tray fitted for stock 8+6 nylon supports."""

import json
from pathlib import Path

import build_rear_center as R
import check_rear_center as C

B, V = R.B, C.V
FOLDER = 'rear-center-nylon-8-plus-6'
OUT = B.ROOT / FOLDER
NAME = 'tray-rear-center-nylon-8-plus-6'
BODY = 8.0
SHORT_STUD = 4.4
WEB = 1.8
FEET = 2.0                       # Minimum clearance with the adhesive feet compressed.


def build():
    lv = B.levels()
    bottom = lv['bottom']
    top = lv['pcb_bottom'] - B.b('supports', 'gap_under_pcb') - BODY
    seat = top - WEB
    af = C.F('nut_af') + C.F('nut_clearance')
    diameter = B.b('supports', 'pedestal_diameter')
    stock_tray = R.lower_shell()
    for x, y in B.b('supports', 'xy'):
        # Fill the old wells before recutting them at the new level. The larger
        # top cut also keeps the adjacent floor rib below the post shoulder.
        fill = B.cyl(x, y, bottom, diameter, top - bottom)
        trim = B.cyl(x, y, top, diameter + 1, lv['support_pedestal_top'] - top + B.E)
        well = B.hex_z(x, y, bottom - B.E, seat, af)
        bore = B.c.hole_z(x, y, seat, top, C.F('hole'))
        stock_tray = ((stock_tray + fill) - trim) - well - bore
    return stock_tray


def check_support(tray, x, y):
    lv = B.levels()
    bottom = lv['bottom']
    nut_h = B.b('supports', 'nut_height')
    af = C.F('nut_af')
    # Read the nut seat and shoulder from the actual mesh.
    (seat, shoulder), = V.spans(tray, x + 2.3, y)
    assert abs(shoulder - seat - WEB) < 0.005
    deltas = []
    motions = {}
    for label, stud in [('stock', B.b('supports', 'post_stud')), ('shortened', SHORT_STUD)]:
        tip = shoulder - stud
        nut = B.hex_z(x, y, seat - nut_h, seat, af)
        shaft = B.cyl(x, y, tip, 3.0, stud + B.E)
        body = B.hex_z(x, y, shoulder, shoulder + BODY, C.F('post_af'))
        support = body + shaft + nut
        assert V.overlap(tray, support) <= V.TOUCH
        assert V.overlap(tray, B.hex_z(x, y, seat - nut_h, seat, af, 'y')) > V.TOUCH
        rise = C.upward_collision(nut, tray ^ B.box(x - 7, y - 7, bottom - 0.1, 14, 14, 10))
        assert rise <= V.TOUCH
        board_clearance = V.gap(support, V.BOARD)
        smd_clearance = V.gap(support, V.SMD_ALL)
        assert 0.19 < board_clearance < 0.21 and smd_clearance >= 1.0
        assert tip <= seat - nut_h - 0.19
        tip_above_base = tip - bottom
        clear_to_table = FEET + tip_above_base if label == 'stock' else tip_above_base
        assert clear_to_table > 0.39
        deltas.append(dict(hardware=label, stud_mm=stud, tip_above_base_mm=round(tip_above_base, 3),
                           table_clearance_mm=round(clear_to_table, 3),
                           nut_engagement_mm=nut_h, beyond_nut_mm=round(seat - nut_h - tip, 3),
                           PCB_clearance_mm=round(board_clearance, 3),
                           SMD_clearance_mm=round(smd_clearance, 3)))
        motions[label] = support
    return dict(xy_mm=[x, y], shoulder_above_base_mm=round(shoulder - bottom, 3),
                nut_ceiling_above_base_mm=round(seat - bottom, 3), configurations=deltas), motions['stock']


def main():
    B.load()
    parent_path = R.OUT / 'manifest.json'
    parent = json.loads(parent_path.read_text(encoding='utf8'))
    original = C.load_part(parent['parts']['tray-rear-center'])
    upper_meta = parent['parts']['carrier-rear-center']
    upper = C.load_part(upper_meta)

    B.export(NAME, build(), 'as-installed', folder=FOLDER,
             note='Pairs with rear-center/carrier-rear-center.stl')
    part = B.PARTS[NAME]
    tray = C.load_part(part)
    axes = B.b('supports', 'xy')
    window = B.union(B.box(x - 6.1, y - 6.1, C.Z0 - 0.1, 12.2, 12.2, 9.0) for x, y in axes)
    exterior_delta = C.delta(tray - window, original - window)
    assert exterior_delta <= V.TOUCH
    checks, hardware = zip(*(check_support(tray, x, y) for x, y in axes))
    obstacles = upper + V.BOARD + V.SMD_ALL + B.union(V.THT.values())
    intrusion = C.upward_collision(B.union(hardware), obstacles)
    assert intrusion <= V.TOUCH

    manifest = dict(hardware='NOT_MEASURED', status='DIGITALLY_VERIFIED',
                    generator_sha256=R.sha(Path(__file__)), parent_manifest_sha256=R.sha(parent_path),
                    parts={NAME: part}, paired_upper=upper_meta,
                    supports=checks, stock_minimum_compressed_foot_height_mm=FEET,
                    outside_support_regions_delta_mm3=round(exterior_delta, 6),
                    supports_tray_assembly_interference_mm3=round(intrusion, 6))
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
