"""Build and slice the paired fit and pull-test coupons for the magnetic deck."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import build_magnetic_deck as M
from build_combined_cover_orange_wordmark import read_parts
from cover_3mf import write_3mf
from slice_flat_upper import slice_part, summary, S
from slice_magnetic_deck import surface_height

B = M.B
OUT = M.OUT / 'magnet-coupon'
PROJECT = OUT / 'daisys-lab-magnetic-coupon-X2D.3mf'
PARTS = (('Magnet coupon', 0), ('Steel target coupon', 0))
CENTRES = (-18.0, 18.0)
HEIGHT = 4.0
LAYER = M.LAYER_HEIGHT
DEPTHS = (M.MAGNET_RECESS, M.TARGET_RECESS)
BODY_RADIUS = 9.0
TAB_CENTRE = 11.5
PULL_HOLE = 3.2


def coupon(diameter, x, depth):
    outline = B.circle(0, 0, BODY_RADIUS)
    outline += B.rect(-TAB_CENTRE, -3.4, TAB_CENTRE, 3.4)
    outline += B.circle(-TAB_CENTRE, 0, 3.5) + B.circle(TAB_CENTRE, 0, 3.5)
    part = B.ext(outline, 0, HEIGHT)
    part -= B.ext(B.circle(0, 0, (diameter + M.RECESS_PLAY) / 2), HEIGHT - depth, HEIGHT + B.E)
    for tab in (-TAB_CENTRE, TAB_CENTRE):
        part -= B.c.hole_z(tab, 0, 0, HEIGHT, PULL_HOLE)
    return part.translate((x, 0, 0))


def check_geometry():
    samples = list(read_parts(PROJECT, PARTS))
    depths, diameters = [], []
    for part, x, hardware, nominal_depth in zip(samples, CENTRES, (M.MAGNET, M.TARGET), DEPTHS):
        assert part.status() == B.m.Error.NoError and len(part.decompose()) == 1
        (_, seat), = M.V.spans(part, x, 0)
        (_, top), = M.V.spans(part, x, 7.5)
        assert abs(top - HEIGHT) < 1e-5
        depth = top - seat
        assert abs(depth - nominal_depth) < 1e-5
        opening = B.cyl(x, 0, seat + 0.01, hardware[0] + .1, depth - 0.02)
        assert M.V.overlap(part, opening) <= M.V.TOUCH
        shelf = part.slice(top - 0.01)
        bore = min((ring for ring in shelf.to_polygons()
                    if np.min(ring[:, 0]) < x < np.max(ring[:, 0])
                    and np.min(ring[:, 1]) < 0 < np.max(ring[:, 1])),
                   key=lambda ring: np.ptp(ring[:, 0]))
        diameter = np.ptp(bore[:, 0])
        assert abs(diameter - hardware[0] - M.RECESS_PLAY) < 1e-5
        depths.append(round(depth, 4))
        diameters.append(round(diameter, 4))
    gap = sum(depths) - M.MAGNET[1] - M.TARGET[1] - M.MAGNET_ADHESIVE
    intended = json.loads((M.OUT / 'validation.json').read_text(encoding='utf8'))
    assert abs(gap - intended['nominal_magnetic_gap_mm']) < 1e-6
    return dict(project_sha256=M.R.sha(PROJECT), hardware='NOT_MEASURED', nominal_gap_mm=round(gap, 4),
                assumed_magnet_bond_line_mm=M.MAGNET_ADHESIVE, pocket_depth_mm=depths,
                pocket_diameter_mm=diameters, pull_hole_diameter_mm=PULL_HOLE)


def check_slice():
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    work = S.REPO / 'build/v5'
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='magnetic-coupon-', dir=work) as temp:
        plate, gcode = slice_part(exe, Path(temp) / 'coupon', PROJECT,
                                  ('--arrange', '0'), plate_index='1')
    model, scan = S.analyse(gcode)
    assert scan['support_extrusion_mm'] == 0
    assert [f['id'] for f in plate['filaments'] if f['main_used_g'] > 0] == [1]
    assert abs(scan['print_height_mm'] - HEIGHT) < 1e-5
    heights = sorted({z for _, z, *_ in model})
    assert np.allclose(np.diff([0, *heights]), LAYER, atol=1e-5)
    bounds = plate['objects'][0]['bbox']
    midpoint_x = bounds['x'] + bounds['width'] / 2
    midpoint_y = bounds['y'] + bounds['depth'] / 2
    # At the two pocket centres, the last deposited paths form the seats.
    # A radius of 2 mm stays inside both bores despite perimeters and bead width.
    seat_layers = [surface_height(model, midpoint_x + x, midpoint_y, 2.0) for x in CENTRES]
    landing_layers = [surface_height(model, midpoint_x + x, midpoint_y, 8.5, 6.0) for x in CENTRES]
    sliced_depths = [round(top - seat, 4) for top, seat in zip(landing_layers, seat_layers)]
    assert np.allclose(landing_layers, HEIGHT, atol=1e-5), landing_layers
    assert np.allclose(sliced_depths, DEPTHS, atol=1e-5), sliced_depths
    production = json.loads((M.OUT / 'slicer-check.json').read_text(encoding='utf8'))
    production_depths = [production[k]['insert_layers']['measured_toolpath_depth_mm'] for k in ('frame', 'lid')]
    assert sliced_depths == production_depths
    return dict(summary(plate, scan, PROJECT), bambu_studio=S.studio_version(exe), layer_mm=LAYER,
                seat_layer_z_mm=seat_layers, landing_layer_z_mm=landing_layers,
                pocket_depth_from_toolpaths_mm=sliced_depths, matches_production_slices=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--x2d-template', type=Path, default=M.LID_PATH)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    meshes = [B.to_trimesh(coupon(hardware[0], x, depth))
              for hardware, x, depth in zip((M.MAGNET, M.TARGET), CENTRES, DEPTHS)]
    with TemporaryDirectory() as work:
        geometry = Path(work) / 'coupon.3mf'
        write_3mf(geometry, meshes, (138.25, 117), parts=PARTS, title="Daisy's Lab magnet fit and pull test")
        M.C.native_project(geometry, args.x2d_template, PROJECT, title="Daisy's Lab magnet fit and pull test",
                           overrides=dict(layer_height=str(LAYER), initial_layer_print_height=str(LAYER),
                                          enable_support='0', enable_prime_tower='0'))
    result = check_geometry()
    result['slice'] = check_slice()
    (OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
