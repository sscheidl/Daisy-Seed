"""Dimensioned section drawings of the V5 fastening axes, cut from the STLs.

The printed parts are sliced from the exported STL files (manifest transforms).
PCB, posts, nuts and screws are the simplified nominal envelopes of the
parameter files. Levels are Z relative to the PCB top; the number in brackets
is the height above the outside bottom. Nominal geometry, NOT_MEASURED.

Run:  python hardware/desktop-case/v5/drawings_v5.py
"""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import validate_v5 as V  # noqa: E402  loaders and reference envelopes
B = V.B

SCALE = 22
COLORS = [('tray', '#3d4650'), ('carrier', '#77828c'), ('audio-rear-panel', '#a8322b'), ('seed-slide-cover', '#d9731a'),
          ('cv-cover-block', '#1f8f95')]
REFS = [('PCB', '#1f7a3a'), ('metal', '#c9a227'), ('nylon', '#e9e6d8')]
X_NORMAL = [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]     # (y, z) in the plane x = const
Y_NORMAL = [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]]    # (x, z) in the plane y = const


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def polygons(solid, matrix, coordinate):
    if matrix is Y_NORMAL:
        coordinate = -coordinate
    return solid.transform(matrix).slice(coordinate).to_polygons()


def area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2


def panel(parts, refs, matrix, coordinate, centre, zlim, title, levels, notes, half=15.0):
    w, h = int(2 * half * SCALE), int((zlim[1] - zlim[0]) * SCALE)
    margin_r, top = 330, 46
    img = Image.new('RGB', (w + margin_r, h + top + 14 + 20 * len(notes)), 'white')
    draw = ImageDraw.Draw(img)
    px = lambda u, z: ((u - centre + half) * SCALE, top + (zlim[1] - z) * SCALE)
    for solid, colour in [(parts[n], c) for n, c in COLORS if n in parts] + refs:
        mask = Image.new('L', (w, h + top), 0)
        md = ImageDraw.Draw(mask)
        polys = sorted(polygons(solid, matrix, coordinate), key=lambda p: -abs(area(p)))
        for poly in polys:
            md.polygon([px(u, z) for u, z in poly], fill=255 if area(poly) > 0 else 0)
        img.paste(colour, (0, 0), mask)
    draw.rectangle([0, 0, w + margin_r, top - 1], fill='white')
    draw.rectangle([0, top, w - 1, top + h - 1], outline='#9aa5ad')
    draw.text((6, 6), title, fill='#172d3d', font=font(20))
    used = []
    for z, label in sorted(levels, key=lambda t: -t[0]):
        y = top + (zlim[1] - z) * SCALE
        for x in range(0, w, 10):
            draw.line([x, y, x + 5, y], fill='#1b4f72', width=1)
        ty = y - 9
        while any(abs(ty - u) < 17 for u in used):
            ty += 17
        used.append(ty)
        draw.line([w, y, w + 14, ty + 9], fill='#1b4f72', width=1)
        draw.text((w + 18, ty), f'Z {z:+.1f} ({z - V.LV["bottom"]:.1f})  {label}', fill='#172d3d', font=font(15))
    for i, note in enumerate(notes):
        draw.text((6, top + h + 8 + 20 * i), note, fill='#34495e', font=font(15))
    return img


def main():
    parts = {name: V.load(name)[1] for name in ('tray', 'carrier', 'audio-rear-panel', 'seed-slide-cover', 'cv-cover-block')}
    refs = [(V.BOARD, REFS[0][1]), (V.METAL, REFS[1][1]), (V.NYLON, REFS[2][1])]
    f = lambda k: V.b('fastening', k)
    axes = json.loads((ROOT / 'validation.json').read_text(encoding='utf8'))['tables']
    panels = []
    for row in axes['fastening_axes']:
        mx, my = row['xy']
        levels = [(row['outside_bottom'], 'outside bottom'), (row['recess_ceiling'], f"screw head seat, recess {row['recess_depth']:.1f} deep"),
                  (row['pedestal_top'], f"pedestal top, {row['residual_under_head']:.1f} under the head"), (row['pcb_underside'], 'PCB underside = top of 8 mm post'),
                  (0.0, 'PCB top = shell contact pad'), (row['flange_top'], f"nut seat, flange {row['flange_thickness']:.1f}"),
                  (row['stud_tip'], 'stud tip'), (row['stud_relief_top'], 'gable still 3.6 wide (stud relief)'), (row['nut_pocket_top'] + f('nut_roof')['rise'], 'gable ridge of the nut well')]
        notes = [f"Bottom screw M3x{f('screw_length'):.0f}: {row['screw_engagement_in_post']:.1f} mm in the post, head {row['screw_head_below_bottom']:.1f} below the bottom plane (head {f('screw_head_height')} ASSUMED).",
                 f"Stud {f('post_stud'):.0f} - PCB 1.6 - flange {row['flange_thickness']:.1f} = {row['stud_above_flange']:.1f} above the nut seat: full {f('nut_height')} nut, tip {row['stud_tip_to_relief_top']:.1f} below the 3.6 mm wide part of the gable.",
                 f"Nut slides in from {f('blocks')[row['axis']][4]}; well 0.5 deeper than the slot (nut trap, shell upside down); 45 degree gable, no support.",
                 f"Horizontal axis: source Y, player to the right. Female depth of the post NOT_MEASURED (nominal screw intrusion 4.0, {f('female_depth_required')} with trial reserve)."]
        panels.append(panel(parts, refs, X_NORMAL, mx, my, (-15.6, 9.6), f"{row['axis']}  ({mx:g}, {my:g})   section X = {mx:g}", levels, notes))
    for row in axes['supports']:
        sx, sy = row['xy']
        levels = [(V.LV['bottom'], 'outside bottom'), (row['stud_end'], f"stud end / nut bottom, {row['stud_end_inside_bottom_plane']:.1f} inside"),
                  (row['nut_seat'], 'nut seat (blind hex pocket)'), (row['pedestal_top'], f"pedestal top, {row['clamped_print']:.1f} clamped"),
                  (row['post_top'], f"nylon post top, air gap {row['air_gap_under_pcb']:.1f}"), (V.LV['pcb_bottom'], 'PCB underside'), (0.0, 'PCB top')]
        notes = ['Nylon M3 5+6 post, stud down, nylon nut held in the hex pocket; the post is turned from above before the PCB is fitted.',
                 'Insulating contact only; two 0.6 mm vias lie under each contact (Rev4 KiCad, NOMINAL). Horizontal axis: source X.']
        panels.append(panel(parts, refs, Y_NORMAL, sy, sx, (-15.6, 9.6), f"{row['support']}  ({sx:g}, {sy:g})   section Y = {sy:g}", levels, notes))
    cols = 2
    cell_w, cell_h = max(p.width for p in panels), max(p.height for p in panels)
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell_w + 30, rows * cell_h + 96), 'white')
    draw = ImageDraw.Draw(sheet)
    draw.text((14, 10), 'Daisy Desktop V5 proto3: fastening sections cut from the exported STLs (mm, nominal, hardware NOT_MEASURED)', fill='#172d3d', font=font(24))
    draw.text((14, 44), 'dark = tray, grey = upper shell, red = audio panel, green = PCB envelope, gold = metal post / nut / screw envelopes, cream = nylon support.  Z (height above outside bottom)',
              fill='#486272', font=font(16))
    for i, p in enumerate(panels):
        sheet.paste(p, (14 + (i % cols) * cell_w, 80 + (i // cols) * cell_h))
    out = ROOT / 'images/v5-fastening-sections.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)
    print('written', out.relative_to(ROOT), sheet.size)


if __name__ == '__main__':
    main()
