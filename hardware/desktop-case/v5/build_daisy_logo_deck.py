"""Use the owner's supplied Daisy artwork as a flush magnetic-deck inlay."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

import build_magnetic_deck as M
from build_combined_cover_orange_wordmark import read_parts
from slice_flat_upper import check_rail, slice_part, summary, S

B = M.B
OUT = M.OUT
OUTLINE = OUT / 'daisy-logo-outlines.json'
PROJECT = OUT / 'daisys-lab-magnetic-deck-logo-X2D.3mf'
REPORT = OUT / 'daisy-logo-check.json'
PARTS = (('Black deck', 0), ('Orange Daisy logo', 1))
LOGO_WIDTH = 128.0
LEFT_X = 62.0
DEPTH = 0.6


def trace_image(image_path):
    """Trace the half-intensity edge of the orange-on-black raster."""
    red = np.asarray(Image.open(image_path).convert('RGB'))[:, :, 0].astype(float)
    threshold = 127.5
    ink = red > threshold
    assert not (ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any())
    corners = ((0, 0), (1, 0), (1, 1), (0, 1))
    edges = defaultdict(list)
    coordinates = {}
    boundary = ((ink[:-1, :-1] != ink[:-1, 1:]) | (ink[:-1, :-1] != ink[1:, :-1])
                | (ink[:-1, :-1] != ink[1:, 1:]))
    for y, x in np.argwhere(boundary):
        samples = [(int(x + dx), int(y + dy)) for dx, dy in corners]
        values = [red[py, px] for px, py in samples]
        active = [value > threshold for value in values]
        crossings = {}
        for i in range(4):
            j = (i + 1) % 4
            if active[i] == active[j]:
                continue
            a, b = samples[i], samples[j]
            fraction = (threshold - values[i]) / (values[j] - values[i])
            edge = tuple(sorted((a, b)))
            crossings[i] = edge
            coordinates[edge] = tuple(a[k] + (b[k] - a[k]) * fraction for k in range(2))
        if len(crossings) == 2:
            pairs = [tuple(crossings.values())]
        else:
            assert len(crossings) == 4
            centre = sum(values) / 4 > threshold
            pairs = [(crossings[(i - 1) % 4], crossings[i]) for i in range(4) if active[i] != centre]
        for a, b in pairs:
            edges[a].append(b)
            edges[b].append(a)

    polygons = []
    seen = set()
    for first in edges:
        if first in seen:
            continue
        path, current, previous = [], first, None
        while current not in seen:
            seen.add(current)
            path.append(coordinates[current])
            a, b = edges[current]
            previous, current = current, b if a == previous else a
        assert current == first and len(path) >= 3
        polygons.append(np.asarray(path))
    shape = B.m.CrossSection(polygons, B.m.FillRule.EvenOdd)
    x0, y0, x1, y1 = shape.bounds()
    normalized = shape.translate((-x0, -(y0 + y1) / 2)).scale((1 / (x1 - x0),) * 2)
    outline = normalized.simplify(0.055 / LOGO_WIDTH)
    assert len(outline.decompose()) == 15
    assert abs(outline.area() - normalized.area()) < normalized.area() * 0.002
    data = dict(source='Owner-supplied Daisy artwork', source_sha256=M.R.sha(image_path),
                contours=[np.round(poly, 8).tolist() for poly in outline.to_polygons()])
    OUTLINE.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf8')


def logo():
    data = json.loads(OUTLINE.read_text(encoding='utf8'))
    shape = B.m.CrossSection(data['contours'], B.m.FillRule.EvenOdd)
    # Source coordinates increase toward the player along +Y, matching the
    # downward direction in the raster when looking at the installed lid.
    return shape.scale((LOGO_WIDTH, LOGO_WIDTH)).translate((LEFT_X, M.K.GRILLE_Y))


def build():
    lid = M.deck()
    top = B.levels()['cover_top']
    design = logo()
    cutter = B.ext(design, top - DEPTH, top + B.E)
    inlay = lid ^ cutter
    assert abs(inlay.volume() - design.area() * DEPTH) < 0.0001
    pose = M.pose_for(lid, roof_down=True)
    M.export_project(PROJECT, lid, inlay, pose, PARTS, M.LID_PATH, support=False)
    black, orange = read_parts(PROJECT, PARTS)
    exported = M.read_export(PROJECT, PARTS, pose)
    delta = M.F.delta(lid, exported)
    assert delta <= M.V.TOUCH
    assert M.V.overlap(black, orange) <= 0.0001
    assert len(orange.decompose()) == 15
    x0, y0, z0, x1, y1, z1 = orange.bounding_box()
    assert abs(z0) < 1e-6 and abs(z1 - DEPTH) < 1e-6
    assert abs((y0 + y1) / 2 - pose[1, 3] - M.K.GRILLE_Y) < 1e-5
    clearance_to_grille = LEFT_X - M.K.GRILLE_END
    return orange, dict(hardware='NOT_MEASURED', project_sha256=M.R.sha(PROJECT),
                        outline_sha256=sha256(OUTLINE.read_text(encoding='utf8').encode('utf8')).hexdigest(),
                        inlay_depth_mm=round(z1 - z0, 4),
                        logo_size_mm=[round(x1 - x0, 3), round(y1 - y0, 3)],
                        logo_clearance_to_grille_mm=round(clearance_to_grille, 3),
                        logo_and_grille_centreline_y_mm=M.K.GRILLE_Y,
                        logo_components=len(orange.decompose()), deck_shape_delta_mm3=round(delta, 7))


def check_slice(logo_solid):
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    work = S.REPO / 'build/v5'
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='daisy-logo-', dir=work) as temp:
        plate, gcode = slice_part(exe, Path(temp) / 'lid', PROJECT,
                                  ('--arrange', '0'), plate_index='1')
    return dict(check_toolpaths(logo_solid, plate, gcode), bambu_studio=S.studio_version(exe))


def check_toolpaths(logo_solid, plate, gcode):
    _, scan = S.analyse(gcode)
    assert scan['support_extrusion_mm'] == 0
    scan['grille_rail_support'] = check_rail(plate, gcode)
    assert [item['id'] for item in plate['filaments'] if item['main_used_g'] > 0] == [1, 2]
    tool, tagged = 0, []
    for line in gcode.splitlines():
        selection = re.match(r'^T([01])(?: |$)', line)
        if selection:
            tool = int(selection[1])
        elif tool == 1 and line.startswith('; FEATURE: Outer wall'):
            line = '; FEATURE: Orange outer wall'
        tagged.append(line)
    paths = np.array([((x0 + x1) / 2, (y0 + y1) / 2) for _, z, feature, _, x0, y0, x1, y1
                      in S.s4.parse('\n'.join(tagged)) if feature == 'Orange outer wall' and z <= 0.20001])
    bbox = plate['objects'][0]['bbox']
    paths -= [bbox['x'], bbox['y']]
    for item in logo_solid.decompose():
        x0, y0, _, x1, y1, _ = item.bounding_box()
        assert np.any((paths[:, 0] > x0) & (paths[:, 0] < x1)
                      & (paths[:, 1] > y0) & (paths[:, 1] < y1)), (x0, y0)
    return dict(summary(plate, scan, PROJECT), logo_components_on_first_layer=len(logo_solid.decompose()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace-image', type=Path, help='Refresh the vector outline from the supplied image.')
    args = parser.parse_args()
    if args.trace_image:
        trace_image(args.trace_image)
    orange, result = build()
    result['slice'] = check_slice(orange)
    REPORT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
