"""Slice the six V5 print STLs and the two fastening coupons with the Bambu Studio CLI and inspect the G-code.

Digital print-readiness check only: no part was printed, no G-code is kept or
published. Machine 'Bambu Lab X2D 0.4 nozzle', process '0.20mm Standard @BBL
X2D', Classic and Arachne wall generators, tree supports on auto. The filament
profile is a slicing assumption for a dimensional trial, not a material choice.

Environment (defaults are the Windows install paths when present):
  BAMBU_STUDIO    command that starts the Bambu Studio CLI, split with shlex
  BAMBU_PROFILES  the system profile folder 'profiles/BBL' of that install
  SLICER_REUSE=1  re-evaluate existing G-code whose STL hash still matches

Run:  python hardware/desktop-case/v5/slicer_check_v5.py
"""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
sys.path.insert(0, str(ROOT.parent / 'v4'))
import slicer_check_v42 as s4  # noqa: E402  profile flattening and G-code parser only
import numpy as np  # noqa: E402
import build_v5 as B  # noqa: E402  parameters and frames for the nut pocket regions

WORK = REPO / 'build/v5/slicer'
MACHINE = 'Bambu Lab X2D 0.4 nozzle'
PROCESS = '0.20mm Standard @BBL X2D'
FILAMENT = 'Bambu PLA Basic @BBL X2D 0.4 nozzle'
GENERATORS = ['classic', 'arachne']
OVERRIDES = {'curr_bed_type': 'Textured PEI Plate', 'enable_support': '1', 'support_type': 'tree(auto)'}
# Extra runs: the only tray overhangs are the four screw recesses and the two
# blind nut pockets (bridges up to 7.4 mm), so the tray is also sliced unsupported.
EXTRA = [('tray', 'arachne', 'no-support', {'enable_support': '0'})]
BED = (20.5, 0.0, 256.0, 256.0)   # area both X2D nozzles reach (extruder_printable_area of the machine profile)
DEFAULT_EXE = Path('C:/Program Files/Bambu Studio/bambu-studio.exe')
PREVIEW_Z = {'tray': 13.0, 'carrier': 3.0, 'seed-slide-cover': 1.0, 'cv-cover-block': 8.0, 'control-cover-block': 10.0, 'audio-rear-panel': 1.0}


def studio_version(exe):
    if os.name == 'nt' and exe.exists():
        run = subprocess.run(['powershell', '-NoProfile', '-Command', f"$v = (Get-Item '{exe}').VersionInfo; if ($v.ProductVersion) {{ $v.ProductVersion }} else {{ $v.FileVersion }}"], capture_output=True, text=True)
        return run.stdout.strip() or 'unknown'
    return 'unknown'


def pocket_regions():
    """Nut well, entry slot and screw hole of every mount axis as source-frame tests (review finding B1)."""
    B.load()
    f = B.b('fastening', 'flange')
    naf = B.b('fastening', 'nut_af') + B.b('fastening', 'nut_clearance')
    top = f + B.b('fastening', 'nut_pocket_height') + B.b('fastening', 'nut_trap')['depth'] + B.b('fastening', 'nut_roof')['rise']
    out = {}
    for name, (mx, my) in B.mounts().items():
        bx0, by0, bx1, by1, direction = B.b('fastening', 'blocks')[name]
        ux, uy = {'+y': (0, 1), '+x': (1, 0), '-x': (-1, 0)}[direction]
        length = {'+y': by1 - my, '+x': bx1 - mx, '-x': mx - bx0}[direction]
        out[name] = dict(axis=(mx, my), u=(ux, uy), half=naf / 2, back=naf / math.sqrt(3), length=length, z=(f, top), hole=B.b('fastening', 'hole') / 2)
    return out


def pocket_support(meta, model, support, regions, grow=0.3):
    """Support extrusion (mm) whose midpoint lies inside a nut pocket, its slot or the screw hole below it.

    The slicer centres the part on the plate, so the G-code is registered to
    the STL by the centres of the two XY bounding boxes; `grow` covers the
    half line width that the G-code path is inset by. The open slot mouth is
    not grown: it borders the deck underside, which is supported on purpose.
    """
    xs = [v for s in model for v in (s[4], s[6])]
    ys = [v for s in model for v in (s[5], s[7])]
    size = meta['print_size_mm']
    off = ((min(xs) + max(xs)) / 2 - size[0] / 2, (min(ys) + max(ys)) / 2 - size[1] / 2)
    to_source = np.linalg.inv(B.REFLECT) @ np.array(meta['print_to_installed'])
    out = {name: dict(pocket_and_slot_mm=0.0, screw_hole_mm=0.0, layers=set()) for name in regions}
    for seg in support:
        mid = to_source @ np.array([(seg[4] + seg[6]) / 2 - off[0], (seg[5] + seg[7]) / 2 - off[1], seg[1] - 0.1, 1.0])
        for name, r in regions.items():
            dx, dy = mid[0] - r['axis'][0], mid[1] - r['axis'][1]
            along, across = dx * r['u'][0] + dy * r['u'][1], abs(dx * r['u'][1] - dy * r['u'][0])
            length = math.hypot(seg[6] - seg[4], seg[7] - seg[5])
            if r['z'][0] - 0.05 <= mid[2] <= r['z'][1] + 0.2 and across <= r['half'] + grow and -r['back'] - grow <= along <= r['length']:
                out[name]['pocket_and_slot_mm'] += length
                out[name]['layers'].add(round(seg[1], 2))
            elif mid[2] < r['z'][0] - 0.05 and math.hypot(dx, dy) <= r['hole'] + grow:
                out[name]['screw_hole_mm'] += length
    return {name: dict(pocket_and_slot_mm=round(v['pocket_and_slot_mm'], 1), screw_hole_mm=round(v['screw_hole_mm'], 1),
                       print_z_mm=[min(v['layers']), max(v['layers'])] if v['layers'] else None) for name, v in out.items()}


def analyse(gcode_text, meta=None, regions=None):
    model = s4.parse(gcode_text)
    everything = s4.parse(gcode_text, skip=tuple(x for x in s4.SKIP if x != 'Support'))
    length = lambda s: math.hypot(s[6] - s[4], s[7] - s[5])
    features = {}
    for s in everything:
        features[s[2]] = features.get(s[2], 0.0) + length(s)
    support = sum(v for k, v in features.items() if k.startswith('Support'))
    xs = [v for s in model for v in (s[4], s[6])]
    ys = [v for s in model for v in (s[5], s[7])]
    narrow = sorted((s for s in model if length(s) > 0.5), key=lambda s: s[3])[:1]
    thin = sum(length(s) for s in model if s[3] < 0.30)
    pockets = None
    if regions:
        pockets = pocket_support(meta, model, [s for s in everything if s[2].startswith('Support')], regions)
    return model, dict(
        nut_pocket_support=pockets,
        layers=1 + max(s[0] for s in model), print_height_mm=round(max(s[1] for s in model), 2),
        model_xy_on_bed_mm=[round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)],
        bed_margin_mm=round(min(min(xs) - BED[0], min(ys) - BED[1], BED[2] - max(xs), BED[3] - max(ys)), 1),
        feature_length_mm={k: round(v, 1) for k, v in sorted(features.items())},
        support_extrusion_mm=round(support, 1),
        bridge_extrusion_mm=round(sum(v for k, v in features.items() if 'ridge' in k), 1),
        overhang_wall_mm=round(sum(v for k, v in features.items() if k.startswith('Overhang')), 1),
        narrowest_model_extrusion=dict(width_mm=narrow[0][3], feature=narrow[0][2], print_z_mm=narrow[0][1]) if narrow else None,
        model_extrusion_narrower_than_0_30_mm=round(thin, 1))


def preview(results, path):
    scale, pad = 4, 12
    names = list(PREVIEW_Z)
    tiles = []
    for name in names:
        segs = results[(name, 'arachne')]
        zs = sorted({s[1] for s in segs}, key=lambda z: abs(z - PREVIEW_Z[name]))
        z = zs[0]
        layer = [s for s in segs if abs(s[1] - z) < 1e-6]
        x0, y0 = min(min(s[4], s[6]) for s in segs), min(min(s[5], s[7]) for s in segs)
        x1, y1 = max(max(s[4], s[6]) for s in segs), max(max(s[5], s[7]) for s in segs)
        img = Image.new('RGB', (int((x1 - x0) * scale) + 2 * pad, int((y1 - y0) * scale) + 2 * pad + 22), 'white')
        draw = ImageDraw.Draw(img)
        draw.text((pad, 4), f'{name}  print Z {z:.1f} mm  (Arachne)', fill='#172d3d')
        for s in layer:
            colour = '#b8392b' if s[2].startswith(('Outer', 'Overhang')) else '#2f6f8f' if 'wall' in s[2] else '#9aa5ad'
            draw.line([pad + (s[4] - x0) * scale, 22 + pad + (y1 - s[5]) * scale, pad + (s[6] - x0) * scale, 22 + pad + (y1 - s[7]) * scale],
                      fill=colour, width=max(1, round(s[3] * scale)))
        tiles.append(img)
    width = max(tiles[0].width + tiles[1].width, sum(t.width for t in tiles[2:]) + 0) + 30
    rows = [[tiles[0]], [tiles[1]], [tiles[4]], [tiles[2], tiles[3]], [tiles[5]]]
    width = max(sum(t.width for t in row) + 10 * len(row) for row in rows) + 10
    height = sum(max(t.height for t in row) + 10 for row in rows) + 40
    sheet = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 8), 'Bambu Studio G-code, X2D 0.4 mm nozzle, 0.20 mm layers. One layer per part. Digital only, nothing printed.', fill='#172d3d')
    y = 34
    for row in rows:
        x = 10
        for t in row:
            sheet.paste(t, (x, y))
            x += t.width + 10
        y += max(t.height for t in row) + 10
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, optimize=True)


def main():
    command = os.environ.get('BAMBU_STUDIO') or (f'"{DEFAULT_EXE.as_posix()}"' if DEFAULT_EXE.exists() else None)
    folder = os.environ.get('BAMBU_PROFILES') or (str(DEFAULT_EXE.parent / 'resources/profiles/BBL') if DEFAULT_EXE.exists() else None)
    if not command or not folder:
        raise SystemExit(__doc__)
    folder = Path(folder)
    reuse = os.environ.get('SLICER_REUSE') == '1' and WORK.exists()
    if not reuse:
        if WORK.exists():
            shutil.rmtree(WORK)
        WORK.mkdir(parents=True)
    flat = s4.profiles(folder)
    used = dict(machine=s4.write_profile(flat, 'machine', MACHINE, WORK / 'machine.json'),
                filament=s4.write_profile(flat, 'filament', FILAMENT, WORK / 'filament.json'))
    for g in GENERATORS:
        used['process_' + g] = s4.write_profile(flat, 'process', PROCESS, WORK / f'process-{g}.json', dict(OVERRIDES, wall_generator=g))
    for _, g, label, extra in EXTRA:
        s4.write_profile(flat, 'process', PROCESS, WORK / f'process-{g}-{label}.json', dict(OVERRIDES, wall_generator=g, **extra))
    base = shlex.split(command.replace('{workdir}', str(WORK)))
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf8'))
    report, segments = [], {}
    regions = pocket_regions()
    coupon_axis = {B.COUPON['axis']: regions[B.COUPON['axis']]}
    pocket_parts = {'carrier': regions, 'coupon-fastening-upper': coupon_axis}
    for name, meta in manifest['parts'].items():
        if meta['role'] not in ('print', 'coupon'):
            continue
        stl = ROOT / meta['file']
        for g, label in [(g, '') for g in GENERATORS] + [(g, label) for part, g, label, _ in EXTRA if part == name]:
            suffix = f'-{label}' if label else ''
            job = WORK / f'{name}-{g}{suffix}'
            run = None
            if not (reuse and (job / 'part.stl').exists() and s4.sha(job / 'part.stl') == meta['sha256'] and (job / 'plate_1.gcode').exists()):
                job.mkdir(exist_ok=True)
                shutil.copy(stl, job / 'part.stl')
                settings = f'{WORK / "machine.json"};{WORK / ("process-" + g + suffix + ".json")}'
                run = subprocess.run(base + ['--slice', '0', '--load-settings', settings, '--load-filaments', str(WORK / 'filament.json'),
                                             '--outputdir', str(job), str(job / 'part.stl')], capture_output=True, text=True, cwd=job)
            gcode = job / 'plate_1.gcode'
            if not gcode.exists():
                raise SystemExit(f'Slicing failed: {job}\n{run and (run.stdout + run.stderr)[-2000:]}')
            sliced = json.loads((job / 'result.json').read_text(encoding='utf8'))['sliced_plates'][0]
            model, analysis = analyse(gcode.read_text(encoding='utf8', errors='replace'), meta, pocket_parts.get(name))
            if not label and meta['role'] == 'print':
                segments[(name, g)] = model
            report.append(dict(part=name, wall_generator=g, variant=label or 'default', print_pose=meta['print_pose'], stl_sha256=meta['sha256'],
                               estimated_time_s=round(sliced['total_predication']),
                               filament_g=round(sum(f['total_used_g'] for f in sliced['filaments']), 2),
                               warning=' '.join(sliced.get('warning_message', '').split()), **analysis))
            print(f"{name:22s} {g:8s} {label:10s} {report[-1]['estimated_time_s'] / 3600:5.2f} h {report[-1]['filament_g']:7.2f} g  support {analysis['support_extrusion_mm']:9.1f} mm"
                  f"  margin {analysis['bed_margin_mm']}  warning: {report[-1]['warning'] or '-'}")
            if analysis['nut_pocket_support']:
                print('   nut pockets:', {k: (v['pocket_and_slot_mm'], v['screw_hole_mm']) for k, v in analysis['nut_pocket_support'].items()})
    image = ROOT / 'images/v5-slicer-layers.png'
    preview(segments, image)
    exe = Path(shlex.split(command)[0])
    data = dict(generated_at_utc=datetime.now(timezone.utc).isoformat(), hardware='NOT_MEASURED',
                meaning='Bambu Studio CLI slicing of the actual V5 STLs and G-code inspection. No part was printed; no G-code is stored or released as a print job.',
                bambu_studio=studio_version(exe), machine=MACHINE, process=PROCESS, filament_profile=FILAMENT,
                filament_note='Slicing assumption for a dimensional trial only. Final polymer and profile are an owner decision.',
                process_overrides=OVERRIDES, extra_runs=[dict(part=a, wall_generator=g, variant=l, overrides=o) for a, g, l, o in EXTRA],
                wall_generators=GENERATORS, profile_chain=used, common_nozzle_area_mm=list(BED),
                process_summary={k: flat('process', PROCESS, []).get(k) for k in ('layer_height', 'wall_loops', 'top_shell_layers', 'bottom_shell_layers', 'sparse_infill_density',
                                                                                 'sparse_infill_pattern', 'line_width', 'support_threshold_angle', 'brim_type')},
                runs=report, preview=image.relative_to(ROOT).as_posix(), script_sha256=s4.sha(Path(__file__)),
                manifest_sha256=s4.sha(ROOT / 'manifest.json'))
    data['nut_pocket_support_total_mm'] = round(sum(v['pocket_and_slot_mm'] + v['screw_hole_mm'] for r in report if r['nut_pocket_support'] for v in r['nut_pocket_support'].values()), 1)
    (ROOT / 'slicer-check.json').write_text(json.dumps(data, indent=1) + '\n', encoding='utf8', newline='\n')
    write_report(data)
    if data['nut_pocket_support_total_mm'] > 0:
        raise SystemExit(f"FAIL: {data['nut_pocket_support_total_mm']} mm of support extrusion inside nut pockets, slots or screw holes")


def write_report(data):
    L = ['# Daisy Desktop V5 — slicer check', '',
         f"Bambu Studio {data['bambu_studio']} CLI · machine `{data['machine']}` · process `{data['process']}` · filament profile `{data['filament_profile']}` "
         f"· area reached by both nozzles X {data['common_nozzle_area_mm'][0]}..{data['common_nozzle_area_mm'][2]}, Y {data['common_nozzle_area_mm'][1]}..{data['common_nozzle_area_mm'][3]} mm · generated {data['generated_at_utc'][:19]}Z by `slicer_check_v5.py`", '',
         '**Digital result only.** ' + data['meaning'] + ' ' + data['filament_note'], '',
         'Process overrides: ' + ', '.join(f'`{k}={v}`' for k, v in data['process_overrides'].items()) + '. Each part is sliced alone in the print pose of `manifest.json`, '
         'with both wall generators. Profile values: ' + ', '.join(f'{k} {v}' for k, v in data['process_summary'].items()) + '.', '',
         'Extra runs: ' + '; '.join(f"{e['part']} {e['wall_generator']} `{e['variant']}` with " + ', '.join(f'`{k}={v}`' for k, v in e['overrides'].items()) for e in data['extra_runs']) + '.', '',
         '| part | pose | walls | variant | time h | filament g | layers | height mm | bed margin mm | support mm | Bridge feature mm | overhang wall mm | extrusion < 0.30 mm wide (mm) | narrowest | warning |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in data['runs']:
        n = r['narrowest_model_extrusion']
        L.append(f"| {r['part']} | {r['print_pose']} | {r['wall_generator']} | {r['variant']} | {r['estimated_time_s'] / 3600:.2f} | {r['filament_g']} | {r['layers']} | {r['print_height_mm']} | {r['bed_margin_mm']} "
                 f"| {r['support_extrusion_mm']} | {r['bridge_extrusion_mm']} | {r['overhang_wall_mm']} | {r['model_extrusion_narrower_than_0_30_mm']} "
                 f"| {n['width_mm']} ({n['feature']}, Z {n['print_z_mm']}) | {r['warning'] or '-'} |")
    L += ['', 'The warning on `coupon-fastening-upper` concerns the 0.4 mm relief between the corner block and the PCB around the contact pad: in the coupon the slicer places no tree support under it, '
          'in the full carrier it places a few millimetres. In both cases that surface is printed as a bridge two layers above the bed. Its sag is NOT_MEASURED.']
    L += ['', '## Support inside the captive-nut pockets', '',
          'Review finding B1: proto1 received tree support in all four nut pockets and entry slots. This table sums the support extrusion whose path midpoint lies inside '
          'a nut well, its entry slot (up to the gable flat) or the screw hole below it, per mount axis. The G-code is registered to the STL by the bounding-box centres; '
          'the regions are grown by 0.3 mm except at the open slot mouth, which borders the intentionally supported deck underside. The script fails if the total is not zero.', '',
          '| part | walls | variant | axis | support in pocket and slot (mm) | support in screw hole (mm) | print Z of that support |', '|---|---|---|---|---|---|---|']
    for r in data['runs']:
        for axis, v in (r['nut_pocket_support'] or {}).items():
            L.append(f"| {r['part']} | {r['wall_generator']} | {r['variant']} | {axis} | {v['pocket_and_slot_mm']} | {v['screw_hole_mm']} | {v['print_z_mm'] or '-'} |")
    L += ['', f"Total: **{data['nut_pocket_support_total_mm']} mm**. Digital slicer result for this profile only; surface quality of the 45 degree gable and the cleanliness of the printed pocket are NOT_MEASURED "
          'and are what the fastening coupon is for.']
    L += ['', 'Lengths are summed G-code extrusion path lengths per feature type; the slicer labels solid layers over sparse infill as Bridge as well, so that column is not only free-air bridging. Time and filament are the slicer estimates including supports. '
          'Support length 0 means the slicer generated no support for that part in that pose. The bed margin is the smallest distance of model extrusion to the edge of the area both nozzles reach, as placed by the slicer; '
          'skirt, brim and purge structures are not included.', '', f"![One sliced layer per part]({data['preview']})", '']
    (ROOT / 'SLICER.md').write_text('\n'.join(L), encoding='utf8', newline='\n')


if __name__ == '__main__':
    main()
