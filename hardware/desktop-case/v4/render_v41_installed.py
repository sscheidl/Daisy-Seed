"""Draw orthographic views from the V4.1 STLs in their installed positions."""
import json
from pathlib import Path

import manifold3d as m
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from validate_v4_coupons import to_solid


ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'full-v4.1'
MESH_INK = '#243b4c'
INK = '#172d3d'
MUTED = '#486272'
PANEL = '#efad51'
PANEL_EDGE = '#784616'
OLD_EDGE = '#ac4e41'


def load_parts(manifest):
    solids = {}
    for name, part in manifest['parts'].items():
        mesh = trimesh.load(OUT / part['file'], force='mesh')
        mesh.apply_translation((0, 0, part['installed_z_offset']))
        solids[name] = to_solid(mesh)
    return solids


def projection(solid):
    outlines = solid.project().to_polygons()
    return m.CrossSection(outlines, m.FillRule.Positive)


def paint(image, section, project, fill, edge):
    stroke = ImageDraw.Draw(image)
    mask = Image.new('L', image.size)
    silhouette = ImageDraw.Draw(mask)
    outlines = []
    for polygon in section.to_polygons():
        x, y = polygon.T
        area = np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))
        outlines.append((area, [project(x, y) for x, y in polygon]))
    for area, points in sorted(outlines, key=lambda outline: -abs(outline[0])):
        silhouette.polygon(points, fill=255 if area > 0 else 0)
    image.paste(fill, mask=mask)
    for _, points in outlines:
        stroke.line([*points, points[0]], fill=edge, width=2)


def main():
    manifest = json.loads((OUT / 'manifest.json').read_text(encoding='utf8'))
    validation = json.loads((OUT / 'validation.json').read_text(encoding='utf8'))
    dimensions = validation['rear_panel_revision']
    params = json.loads((OUT / manifest['parameters']).read_text(encoding='utf8'))['case']
    parts = load_parts(manifest)
    left, right = dimensions['installed_carrier_hood_edges_x_mm']
    old_right = dimensions['v4_panel_edges_x_mm'][1]
    bottom, top = params['rear_plate_bottom']['value'], params['rear_plate_top']['value']
    image = Image.new('RGB', (1536, 1216), '#eaf0f3')
    draw = ImageDraw.Draw(image)

    def label(x, y, value, size=24, fill=INK, anchor='lt'):
        draw.text((x, y), value, fill=fill, font=ImageFont.load_default(size=size), anchor=anchor)

    def line(points, fill=MUTED, width=2):
        draw.line(points, fill=fill, width=width)

    label(64, 42, 'Daisy Seed Desktop Case V4.1', 42)
    label(64, 97, 'Audio jack panel in its installed position', 24, MUTED)
    draw.rounded_rectangle((56, 144, 1480, 734), 22, fill='#f8fbfc')
    draw.rounded_rectangle((56, 756, 1480, 1134), 22, fill='#f8fbfc')
    label(90, 173, 'Top view', 29)

    plan = lambda x, y: (244 + 3.65*x, 257 - 3.65*y)
    paint(image, projection(parts['tray']), plan, '#586f7d', MESH_INK)
    paint(image, projection(parts['carrier']), plan, '#395364', MESH_INK)
    paint(image, projection(parts['paper']), plan, '#e1dcd0', '#869199')
    paint(image, projection(parts['seed-service-cover']), plan, '#607987', MESH_INK)
    roof = (top+params['audio_inner_roof']['value']+params['wall']['value'])/2
    paint(image, parts['carrier'].slice(roof), plan, '#64818e', MESH_INK)
    paint(image, projection(parts['rear-panel']), plan, PANEL, PANEL_EDGE)

    label(982, 211, 'Rear / audio', 22)
    label(982, 251, 'Panel shown through the carrier', 20, MUTED)
    line([plan(right, -2.5), (951, 266), (966, 266)], PANEL_EDGE)
    label(982, 313, f'Right edge   X {right:.1f} mm', 24)
    label(982, 348, f'Left edge     X {left:.1f} mm', 24)
    label(982, 400, 'Both edges align with the', 22, MUTED)
    label(982, 429, 'audio hoods in plan.', 22, MUTED)
    label(982, 497, 'Horizontal return removed', 22)
    label(982, 531, 'Maximum panel depth 2.035 mm', 20, MUTED)
    label(982, 600, 'Seed on left   /   MIDI on right', 21, MUTED)

    label(90, 784, 'Rear panel detail', 29)
    label(90, 826, 'Carrier section through the fastening pads', 21, MUTED)
    elevation = lambda x, z: (181 + 6.05*x, 1000 - 6.05*z)
    p1 = params['audio_planes_y']['value'][1]
    section = parts['carrier'].rotate((-90, 0, 0)).slice(p1+.2)
    paint(image, section, elevation, '#d6e5ec', '#91aab8')
    paint(image, projection(parts['rear-panel'].rotate((-90, 0, 0))),
          elevation, PANEL, PANEL_EDGE)
    old_x, old_top = elevation(old_right, top)
    _, old_bottom = elevation(old_right, bottom)
    for y in range(round(old_top), round(old_bottom), 10):
        line([(old_x, y), (old_x, min(y+5, old_bottom))], OLD_EDGE)
    end_x, _ = elevation(right, top)
    dim_y = old_top-20
    for x in (end_x, old_x):
        line([(x, old_top-4), (x, dim_y-5)], OLD_EDGE)
    line([(end_x, dim_y), (old_x, dim_y)], OLD_EDGE)
    label(old_x+12, dim_y, f'{dimensions["right_trim_mm"]:.1f} mm trim', 22, OLD_EDGE, 'lm')
    label(old_x+12, old_top+34, 'V4 edge', 19, OLD_EDGE, 'lm')

    for x, z in params['rear_plate_mounts']['value']:
        px, py = elevation(x, z)
        line([(px, py-12), (px, 872)], PANEL_EDGE)
        label(px, 854, f'M3 at X {x:.1f}', 19, PANEL_EDGE, 'ms')
    x_mid = (end_x+elevation(left, 0)[0])/2
    label(x_mid, 1065, f'{right-left:.1f} mm panel width   /   Four 11.4 mm diameter jack openings',
          22, INK, 'mm')
    label(90, 1167, 'Orthographic STL views. Dimensions are nominal and referenced to the PCB.',
          20, MUTED)
    path = OUT / 'images/v4.1-installed.png'
    path.parent.mkdir(exist_ok=True)
    image.save(path)
    print(path)


if __name__ == '__main__':
    main()
