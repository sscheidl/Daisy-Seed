"""Independent checks of the exported Daisy Desktop V5 STLs.

Everything is evaluated on the print-pose STL files named in manifest.json,
placed with their recorded transform. The generator is imported only for the
simplified reference envelopes (PCB, SMD boxes, nominal through-hole parts,
Seed, fasteners, assumed knobs/plugs) and for parameter access; no enclosure
geometry is taken from it.

Frames: STL print pose -> installed RH frame (manifest transform, det +1) ->
PCB source frame of the brief (single reflection y -> -y). All coordinates in
the report are source coordinates: X right/MIDI, Y toward the player, Z up,
Z=0 top of the main PCB.

Results are DIGITALLY_VERIFIED nominal geometry. Nothing here is a physical
measurement; every hardware dimension keeps the status given in the parameters.

Run:  python hardware/desktop-case/v5/validate_v5.py
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import manifold3d as m
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import build_v5 as B  # noqa: E402

B.load()
a, b, q, box, cyl, union = B.a, B.b, B.q, B.box, B.cyl, B.union
LV = B.levels()
MAN = json.loads((ROOT / 'manifest.json').read_text(encoding='utf8'))
TOUCH = 0.02          # mm3: interference volume below this is float32 contact noise
RECORDS = []
TABLES = {}
SEARCH = 30.0


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def to_manifold(mesh):
    return m.Manifold(m.Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32), tri_verts=np.asarray(mesh.faces, dtype=np.uint32)))


def load(name):
    part = MAN['parts'][name]
    mesh = trimesh.load(ROOT / part['file'], process=True)
    installed = mesh.copy()
    installed.apply_transform(np.array(part['print_to_installed']))
    return mesh, to_manifold(installed).mirror((0, 1, 0))


def rec(region, check, value=None, limit=None, op='>=', unit='mm', kind='clearance', note='', expect_fail=False, status=None):
    if status is None:
        if limit is None:
            status = 'INFO'
        else:
            ok = {'>=': lambda: value >= limit - 1e-6, '<=': lambda: value <= limit + 1e-6,
                  '==': lambda: abs(value - limit) <= 2e-3, 'true': lambda: bool(value) is bool(limit)}[op]()
            status = ('PASS' if not ok else 'FAIL') if expect_fail else ('PASS' if ok else 'FAIL')
    entry = dict(region=region, check=check, kind='negative-control' if expect_fail else kind, value=value if not isinstance(value, float) else round(value, 4),
                 limit=limit, op=op if limit is not None else None, unit=unit, status=status, evidence='DIGITALLY_VERIFIED', note=note)
    RECORDS.append(entry)
    return status


def overlap(x, y): return float((x ^ y).volume())


def gap(x, y):
    """Minimum distance; 0.0 when the solids touch or intersect."""
    if overlap(x, y) > TOUCH:
        return 0.0
    return float(x.min_gap(y, SEARCH))


def spans(part, x, y, s=0.12):
    col = part ^ box(x - s / 2, y - s / 2, -60, s, s, 140)
    out = []
    for piece in col.decompose():
        bb = piece.bounding_box()
        out.append((round(bb[2], 3), round(bb[5], 3)))
    return sorted(out)


def moved(solid, dx=0.0, dy=0.0, dz=0.0): return solid.translate((dx, dy, dz))


# --------------------------------------------------------------------------
# Reference envelopes (source frame, simplified, not measured)
# --------------------------------------------------------------------------

BOARD = B.board_envelope()
SMD = {v['ref']: box(*v['xyzwhd']) for v in B.P4['modeled_component_boxes']['value']}
SMD_ALL = union(SMD.values())
THT = B.tht_envelopes()
SEED0 = B.seed_envelope(0.0)
LIFT = b('envelopes', 'seed_lift_range')[1]
SEED1 = B.seed_envelope(LIFT)
METAL, NYLON = B.fastener_envelopes()
POSTS = METAL ^ box(-50, -50, LV['mount_pedestal_top'] + 0.01, 300, 250, 30.0)       # posts, studs and nuts without the bottom screws
NOSES = union([B.c.y_cyl(x, plane - 8.0, a('c1', 'axis_z'), q('audio_ferrule_diameter'), 8.0) for x, plane in zip(q('audio_axis_x'), q('audio_planes_y'))])
KNOBS = B.knob_envelopes()
POTS = a('full_board', 'pots')
MOUNTS = dict(zip(['H1', 'H2', 'H3', 'H4'], a('full_board', 'mounts')))
X0, Y0, W, D = q('outer')


plugs = B.plug_envelopes


# --------------------------------------------------------------------------
# 1. Mesh integrity, transforms, bed fit
# --------------------------------------------------------------------------

def check_meshes(meshes):
    table = []
    bed = 256.0
    margin = q('print_bed_margin')
    for name, part in MAN['parts'].items():
        mesh = meshes[name]
        path = ROOT / part['file']
        t = np.array(part['print_to_installed'])
        bodies = len(mesh.split(only_watertight=False))
        edges = mesh.edges_sorted
        _, counts = np.unique(edges, axis=0, return_counts=True)
        row = dict(part=name, role=part['role'], watertight=bool(mesh.is_watertight), winding_consistent=bool(mesh.is_winding_consistent),
                   outward=bool(mesh.volume > 0), volume_cm3=round(float(mesh.volume) / 1000, 3), bodies=bodies,
                   non_manifold_edges=int((counts != 2).sum()), euler=int(mesh.euler_number), triangles=int(len(mesh.faces)),
                   print_size_mm=[round(float(v), 3) for v in mesh.extents], on_bed=bool(np.allclose(mesh.bounds[0], 0, atol=1e-4)),
                   sha256_matches=hashlib.sha256(path.read_bytes()).hexdigest() == part['sha256'],
                   transform_det=round(float(np.linalg.det(t[:3, :3])), 9),
                   transform_orthonormal=bool(np.allclose(t[:3, :3] @ t[:3, :3].T, np.eye(3), atol=1e-9)))
        table.append(row)
        if part['role'] not in ('print', 'coupon'):
            continue
        good = (row['watertight'] and row['winding_consistent'] and row['outward'] and bodies == 1 and row['non_manifold_edges'] == 0
                and row['on_bed'] and row['sha256_matches'] and abs(row['transform_det'] - 1) < 1e-9 and row['transform_orthonormal'])
        rec('mesh', f'{name}: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform', good, True, 'true', '', 'mesh')
        fits = max(mesh.extents[:2]) <= bed - 2 * margin and mesh.extents[2] <= 256
        rec('print', f'{name}: fits the X2D bed {bed:.0f} mm with {margin} mm margin per side', float(max(mesh.extents[:2])), bed - 2 * margin, '<=', 'mm', 'print')
    TABLES['meshes'] = table


def check_envelope(P):
    lo = np.min([P[n].bounding_box()[:3] for n in ('tray', 'carrier', 'seed-slide-cover', 'cv-cover-block', 'audio-rear-panel')], axis=0)
    hi = np.max([P[n].bounding_box()[3:] for n in ('tray', 'carrier', 'seed-slide-cover', 'cv-cover-block', 'audio-rear-panel')], axis=0)
    rec('datum', 'Main body height, outside bottom to common roof (tray + shell + lid + CV block + panel)', float(hi[2] - lo[2]), b('stack', 'case_height'), '==', 'mm', 'datum')
    rec('datum', 'PCB top above outside bottom', float(-lo[2]), b('stack', 'pcb_top_above_bottom'), '==', 'mm', 'datum')
    rec('datum', 'Footprint X', float(hi[0] - lo[0]), W, '==', 'mm', 'datum')
    rec('datum', 'Footprint Y', float(hi[1] - lo[1]), D, '==', 'mm', 'datum')
    for name in ('seed-slide-cover', 'cv-cover-block'):
        rec('datum', f'{name}: top flush with the 40 mm plane', float(P[name].bounding_box()[5]), LV['roof_top'], '==', 'mm', 'datum')
    top = float(P['control-cover-block'].bounding_box()[5])
    rec('datum', 'Control cover outside face at its nominal height, with flush flower', top, LV['cover_top'], '==', 'mm', 'datum')
    rec('datum', 'control-cover-block: top above the 40 mm plane (CONDITIONAL RAISED cover)', top - LV['roof_top'], None, unit='mm', kind='deviation',
        note='Flush is impossible with the nominal bare pot shaft top Z=25 against a 23.0 inner ceiling. Owner decision required.')
    seam = float(P['carrier'].bounding_box()[2]) - (LV['tray_rim'])
    rec('datum', 'Seam gap between shell rim and tray rim (posts are the vertical datum)', seam, b('stack', 'seam_gap'), '==', 'mm', 'datum')


def check_cover_3mf(mesh):
    part = MAN['parts']['control-cover-block']
    model = part['two_color_model']
    path = ROOT / model['file']
    rec('mesh', 'Two-color control cover 3MF archive hash', hashlib.sha256(path.read_bytes()).hexdigest() == model['sha256'],
        True, 'true', '', 'mesh')
    ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read('3D/3dmodel.model'))
        settings = ET.fromstring(archive.read('Metadata/model_settings.config'))
    parts = root.findall('m:resources/m:object', ns)
    volumes = []
    for component in parts[:2]:
        vertices = [[float(v.attrib[k]) for k in ('x', 'y', 'z')] for v in component.findall('.//m:vertex', ns)]
        triangles = [[int(t.attrib[k]) for k in ('v1', 'v2', 'v3')] for t in component.findall('.//m:triangle', ns)]
        volume = trimesh.Trimesh(vertices, triangles, process=False)
        volumes.append(volume)
        rec('mesh', f'{component.attrib["name"]} is watertight and starts on the bed',
            bool(volume.is_volume and abs(volume.bounds[0, 2]) < 1e-6), True, 'true', '', 'mesh')

    assembly = parts[2].findall('m:components/m:component', ns)
    items = root.findall('m:build/m:item', ns)
    slots = [entry.attrib.get('value') for entry in settings.findall('./object/part/metadata') if entry.attrib['key'] == 'extruder']
    rec('mesh', 'Cover and flower share one print placement and use two filament slots',
        len(items) == 1 and items[0].attrib['objectid'] == parts[2].attrib['id']
        and [entry.attrib['objectid'] for entry in assembly] == [p.attrib['id'] for p in parts[:2]]
        and all('transform' not in entry.attrib for entry in assembly) and slots == ['1', '2'],
        True, 'true', '', 'mesh')
    # Preserve the precision of the shared material boundary when loading the 3MF.
    body, flower = [m.Manifold(m.Mesh64(v.vertices, v.faces.astype(np.uint64))) for v in volumes]
    combined = body + flower
    stl = to_manifold(mesh)
    rec('mesh', 'Control cover material volumes do not overlap', overlap(body, flower), TOUCH, '<=', 'mm3', 'mesh')
    rec('mesh', 'Union of the colored volumes reproduces the cover STL',
        float((combined - stl).volume() + (stl - combined).volume()), TOUCH, '<=', 'mm3', 'mesh')
    rec('datum', 'Flower color volume extends inward from the bed only',
        float(volumes[1].bounds[1, 2]), b('cover', 'logo')['inlay_depth'], '==', 'mm', 'datum')
    on_bed = np.max(np.abs(mesh.triangles[:, :, 2]), axis=1) < 1e-6
    rec('print', 'Planar outside surface of the single-color cover on the bed',
        float(sum(mesh.area_faces[on_bed])), 12000.0, '>=', 'mm2', 'print')


# --------------------------------------------------------------------------
# 2. Handedness landmarks with negative controls
# --------------------------------------------------------------------------

def landmarks(body):
    """True when the asymmetric openings sit where the real PCB needs them."""
    tests = []
    free = lambda probe: overlap(body, probe) < TOUCH
    solid = lambda probe: float((probe - body).volume()) < TOUCH
    _, sy, sz = a('c4', 'seed_center')
    tests.append(('Seed USB window open in the left wall', free(box(X0 + 0.1, sy - 4, 8, 2.2, 8, 7))))
    tests.append(('MIDI opening in the right wall', free(box(X0 + W - 2.3, q('midi_axes_y')[0] - 4, 6, 2.2, 8, 8))))
    hx = a('c3', 'headphone_axis')[0]
    tests.append(('Headphone window in the front wall', free(box(hx - 3, Y0 + D - 2.3, 0.5, 6, 2.2, 4))))
    tests.append(('Left wall solid opposite MIDI IN', solid(box(X0 + 0.2, q('midi_axes_y')[0] - 2, 10, 2.0, 4, 4))))
    tests.append(('Front wall solid at the mirrored headphone position', solid(box(2 * (X0 + W / 2) - hx - 2, Y0 + D - 2.2, 1, 4, 2.0, 3))))
    tx, ty = a('full_board', 'toggles')[0]
    tests.append(('Toggle 1 aperture open', free(cyl(tx, ty, LV['deck_bottom'] + 0.2, 4.6, LV['deck_top'] - LV['deck_bottom'] - 0.4))))
    tests.append(('Deck solid at the mirrored toggle position', solid(cyl(2 * (X0 + W / 2) - tx, ty, LV['deck_bottom'] + 0.2, 2.0, 2.0))))
    return tests


def check_landmarks(P):
    body = P['carrier'] + P['tray']
    cx, cy = X0 + W / 2, Y0 + D / 2
    good = landmarks(body)
    for name, ok in good:
        rec('orientation', name, ok, True, 'true', '', 'landmark')
    variants = {'X-mirrored mesh': body.mirror((1, 0, 0)).translate((2 * cx, 0, 0)),
                'Y-mirrored mesh': body.mirror((0, 1, 0)).translate((0, 2 * cy, 0)),
                'mesh rotated 180 degrees about Z': body.rotate((0, 0, 180)).translate((2 * cx, 2 * cy, 0))}
    for label, variant in variants.items():
        res = landmarks(variant)
        rec('orientation', f'Negative control: {label} must fail the landmark set ({sum(not ok for _, ok in res)} of {len(res)} landmarks fail)',
            all(ok for _, ok in res), True, 'true', '', expect_fail=True)


def check_apertures(P):
    c = P['carrier']
    zb, zt = LV['deck_bottom'] + 0.15, LV['deck_top'] - 0.15
    bad = []
    groups = [('pots', POTS, lambda x, y: cyl(x, y, zb, q('pot_hole') - 0.2, zt - zb)),
              ('LEDs', a('full_board', 'leds'), lambda x, y: cyl(x, y, zb, q('led_hole') - 0.2, zt - zb)),
              ('keys', a('full_board', 'keys'), lambda x, y: box(x - q('cap_hole') / 2 + 0.1, y - q('cap_hole') / 2 + 0.1, zb, q('cap_hole') - 0.2, q('cap_hole') - 0.2, zt - zb)),
              ('toggles', a('full_board', 'toggles'), lambda x, y: cyl(x, y, zb, q('toggle_lower_hole') - 0.2, zt - zb)),
              ('CV jacks', a('full_board', 'jacks'), lambda x, y: cyl(x, y, zb, 6.2, zt - zb))]
    for label, pts, probe in groups:
        n = sum(overlap(c, probe(x, y)) < TOUCH for x, y in pts)
        rec('controls', f'{label}: apertures open at the unchanged PCB centres', n, len(pts), '==', 'count', 'landmark')
    for name, (mx, my) in MOUNTS.items():
        ok = overlap(P['carrier'] + P['tray'], cyl(mx, my, LV['bottom'] - 1, 3.3, 1 + b('fastening', 'stud_relief_top') - LV['bottom'] - 0.1)) < TOUCH
        rec('fastening', f'{name}: one free M3 axis from the outside bottom to the stud relief at the PCB hole centre', ok, True, 'true', '', 'landmark')


# --------------------------------------------------------------------------
# 3. Fastener stacks
# --------------------------------------------------------------------------

def stack_case(post_body, stud, pcb, flange, nut, screw, residual, head, recess, washer=0.0, pedestal_top=None, retained=True, top_fastener=False, relief=None, pocket=None):
    pedestal_top = LV['mount_pedestal_top'] if pedestal_top is None else pedestal_top
    relief = b('fastening', 'stud_relief_top') - b('fastening', 'flange') if relief is None else relief
    pocket = b('fastening', 'nut_pocket_height') if pocket is None else pocket
    out = dict(pcb_underside_error=round(pedestal_top + post_body - LV['pcb_bottom'], 4),
               stud_above_flange=round(stud - pcb - flange, 4),
               nut_thread_engagement=round(max(0.0, min(nut, stud - pcb - flange)), 4),
               stud_tip_to_relief_top=round(relief - (stud - pcb - flange), 4),
               nut_free_play_in_pocket=round(pocket - nut, 4),
               screw_engagement_in_post=round(screw - residual - washer, 4),
               screw_head_below_bottom=round(recess - head - washer, 4),
               upper_shell_positively_retained=retained, uses_top_fastener=top_fastener)
    fails = []
    if abs(out['pcb_underside_error']) > 0.05:
        fails.append('post top is %+.1f mm off the PCB underside datum' % out['pcb_underside_error'])
    if retained and out['nut_thread_engagement'] < 2.0:
        fails.append('stud engagement in the nut below 2.0 mm')
    if retained and out['stud_tip_to_relief_top'] < 0.3:
        fails.append('stud bottoms out in the shell')
    if out['screw_engagement_in_post'] < 3.0:
        fails.append('bottom screw engagement below one diameter')
    if out['screw_head_below_bottom'] < 0.0:
        fails.append('screw head proud of the bottom plane')
    if not retained:
        out.update(stud_above_flange=None, nut_thread_engagement=None, stud_tip_to_relief_top=None, nut_free_play_in_pocket=None)
        fails = [x for x in fails if 'nut' not in x and 'shell' not in x]
        fails.append('no upper stud and nut: upper shell not positively retained')
    if top_fastener:
        fails.append('needs a top fastener (forbidden)')
    out['fails'] = fails
    return out


SLOT_VEC = {'+y': (0, 1), '+x': (1, 0), '-x': (-1, 0)}


def void_width(local, mx, my, direction, along, z):
    """Free width across the nut slot (perpendicular to its axis) at height z, `along` mm from the mount axis."""
    ux, uy = SLOT_VEC[direction]
    cx, cy = mx + ux * along, my + uy * along
    t, span = 0.04, 7.0          # stays inside the 1.15 mm ligament between the H3 pocket and the MIDI cut
    strip = box(cx - (t / 2 if ux == 0 else 0) - (span / 2 if ux == 0 else t / 2), cy - (span / 2 if ux != 0 else t / 2), z - t / 2,
                span if ux == 0 else t, span if ux != 0 else t, t)
    return span - float((strip ^ local).volume()) / (t * t)


def pocket_profile(carrier, mx, my, direction):
    """Wall top, roof flat and gable angle of the nut well and of its entry slot, measured on the mesh."""
    local = carrier ^ box(mx - 8, my - 8, -0.5, 16, 16, 12)
    naf = b('fastening', 'nut_af') + b('fastening', 'nut_clearance')
    out = {}
    for key, along in (('well', 0.0), ('slot', 4.0)):
        zs = np.round(np.arange(1.7, 8.0, 0.02), 3)
        widths = np.array([void_width(local, mx, my, direction, along, z) for z in zs])
        full = zs[widths > naf - 0.03]
        open_ = zs[widths > 0.05]
        wall_top, flat_top = float(full.max()) + 0.02, float(open_.max()) + 0.02
        za, zc = wall_top + 0.5, wall_top + 1.5
        wa, wc = (void_width(local, mx, my, direction, along, z) for z in (za, zc))
        clear = zs[widths >= b('fastening', 'stud_relief_diameter') - 0.03]
        out[key] = dict(wall_top=round(wall_top, 2), flat_top=round(flat_top, 2), stud_clear_top=round(float(clear.max()), 2), width_in_nut_zone=round(float(widths[zs <= 4.0].min()), 3),
                        flat_width=round(void_width(local, mx, my, direction, along, flat_top - 0.1), 2),
                        roof_angle_from_horizontal_deg=round(math.degrees(math.atan2(2 * (zc - za), wa - wc)), 1))
    return out


def check_fastening(P):
    f = lambda k: b('fastening', k)
    rows = []
    profiles = {}
    for name, (mx, my) in MOUNTS.items():
        direction = f('blocks')[name][4]
        ux, uy = SLOT_VEC[direction]
        tray = spans(P['tray'], mx + 2.6, my)
        shell = spans(P['carrier'], mx + 2.6 * abs(uy), my + 2.6 * abs(ux))        # column beside the axis, across the slot
        bottom, ceiling_lo, pedestal = LV['bottom'], tray[0][0], tray[0][1]
        flange_lo, flange_hi = shell[0]
        prof = profiles[name] = pocket_profile(P['carrier'], mx, my, direction)
        pocket_top = prof['well']['wall_top']
        relief_top = prof['well']['stud_clear_top']
        row = dict(axis=name, xy=[mx, my], outside_bottom=bottom, recess_ceiling=ceiling_lo, recess_depth=round(ceiling_lo - bottom, 3),
                   residual_under_head=round(pedestal - ceiling_lo, 3), pedestal_top=pedestal,
                   post_top=round(pedestal + f('post_body'), 3), pcb_underside=LV['pcb_bottom'],
                   flange_bottom=flange_lo, flange_top=flange_hi, flange_thickness=round(flange_hi - flange_lo, 3),
                   nut_pocket_top=pocket_top, nut_pocket_height=round(pocket_top - flange_hi, 3), stud_relief_top=relief_top,
                   stud_tip=round(LV['pcb_bottom'] + f('post_stud'), 3))
        res = stack_case(f('post_body'), f('post_stud'), a('board', 'thickness'), row['flange_thickness'], f('nut_height'), f('screw_length'),
                         row['residual_under_head'], f('screw_head_height'), row['recess_depth'], pedestal_top=pedestal,
                         relief=relief_top - flange_hi, pocket=row['nut_pocket_height'])
        row.update(res)
        rows.append(row)
        rec('fastening', f'{name}: nominal stack closes (post reaches PCB, full nut engaged, screw >= 1 d in the post, head recessed)', len(res['fails']) == 0, True, 'true', '', 'stack',
            note='; '.join(res['fails']))
        rec('fastening', f'{name}: flange lower face sits on the PCB top (intended contact on the plated pad)', flange_lo, 0.0, '==', 'mm', 'contact')
        for key in ('well', 'slot'):
            pr = prof[key]
            rec('print', f'{name}: nut {key} roof is a gable, angle from horizontal (print pose = installed pose; review B1)', pr['roof_angle_from_horizontal_deg'], 44.0, '>=', 'deg', 'print')
            rec('print', f'{name}: nut {key} roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines)', pr['flat_width'], 0.8, '<=', 'mm', 'print')
            rec('fastening', f'{name}: nut {key} keeps the full width for the nut below Z 4.0', pr['width_in_nut_zone'], f('nut_af') + 0.15, '>=', 'mm', 'stack')
        rec('fastening', f'{name}: nut well is deeper than the entry slot (trap for upside-down assembly; review M1-F)', round(prof['well']['wall_top'] - prof['slot']['wall_top'], 2),
            b('fastening', 'nut_trap')['depth'] - 0.05, '>=', 'mm', 'stack')
    TABLES['fastening_axes'] = rows
    TABLES['nut_pockets'] = [dict(axis=name, slot_direction=f('blocks')[name][4], **{f'{key}_{k}': v for key, pr in prof.items() for k, v in pr.items()}) for name, prof in profiles.items()]

    # tolerance extremes, all four axes share the same nominal stack
    base = dict(post_body=f('post_body'), stud=f('post_stud'), pcb=a('board', 'thickness'), flange=f('flange'), nut=f('nut_height'),
                screw=f('screw_length'), residual=rows[0]['residual_under_head'], head=f('screw_head_height'), recess=rows[0]['recess_depth'])
    cases = {
        'nominal': {},
        'short stud 5.5, thick PCB 1.7, flange printed 1.8': dict(stud=5.5, pcb=1.7, flange=1.8),
        'long stud 6.5, thin PCB 1.5, flange printed 1.4, thin nut 2.2': dict(stud=6.5, pcb=1.5, flange=1.4, nut=2.2),
        'one stock washer 0.5 under the bottom screw head': dict(washer=0.5),
        'screw head 3.0 high (socket-cap style)': dict(head=3.0),
        'tray residual printed 2.3 thick': dict(residual=2.3),
    }
    tol = []
    for label, change in cases.items():
        res = stack_case(**{**base, **change})
        tol.append(dict(case=label, **res))
        rec('fastening', f'Tolerance case "{label}"', len(res['fails']) == 0, True, 'true', '', 'stack', note='; '.join(res['fails']))
    TABLES['fastening_tolerance_cases'] = tol
    negative = {
        'V4 lower post 10 mm on the V5 pedestal': dict(post_body=10.0),
        'flange 4.0 mm thick with the 6 mm stud': dict(flange=4.0),
        'V4 bottom recess 1.8 mm in the 5 mm V5 pedestal stack': dict(recess=1.8, residual=3.2),
        'F/F post with bottom screw only, no captive upper element': dict(retained=False),
        'PreenFM style top screws into M/F spacers': dict(top_fastener=True),
    }
    neg = []
    for label, change in negative.items():
        res = stack_case(**{**base, **change})
        neg.append(dict(case=label, **res))
        declared = ' (declared property of the concept, not a geometric test)' if ('retained' in change or 'top_fastener' in change) else ''
        rec('fastening', f'Negative control: invalid stack "{label}" must be rejected', len(res['fails']) == 0, True, 'true', '', expect_fail=True, note='; '.join(res['fails']) + declared)
    TABLES['fastening_negative_controls'] = neg

    # captive nut: insertion path and anti-rotation
    nut_h, af = f('nut_height'), f('nut_af')
    for name, (mx, my) in MOUNTS.items():
        direction = f('blocks')[name][4]
        vec = {'+y': (0, 1), '+x': (1, 0), '-x': (-1, 0)}[direction]
        nut = B.hex_z(mx, my, f('flange') + 0.1, f('flange') + 0.1 + nut_h, af, 'y' if direction.endswith('x') else 'x')
        worst = max(overlap(P['carrier'], moved(nut, vec[0] * s, vec[1] * s)) for s in np.arange(0, 14.01, 0.25))
        rec('fastening', f'{name}: M3 nut slides sideways ({direction}) into its pocket without interference (shell right side up, nut on the seat)', worst, TOUCH, '<=', 'mm3', 'motion')
        rec('fastening', f'{name}: shell right side up, a loose nut can slide back out through its slot (stated, not prevented: assemble upside down)', worst <= TOUCH, None, unit='', kind='assembly',
            note='Review M1-F. The trap below acts only with the shell upside down.')
        # shell upside down: the nut lies on the roof side. Slot level first, then it drops into the well.
        local = P['carrier'] ^ box(mx - 16, my - 16, -0.5, 32, 32, 12)
        slot_top = profiles[name]['slot']['wall_top'] + (f('nut_af') + f('nut_clearance') - af) / 2
        well_top = profiles[name]['well']['wall_top'] + (f('nut_af') + f('nut_clearance') - af) / 2
        riding = B.hex_z(mx, my, slot_top - nut_h - 0.02, slot_top - 0.02, af, 'y' if direction.endswith('x') else 'x')
        resting = B.hex_z(mx, my, well_top - nut_h - 0.02, well_top - 0.02, af, 'y' if direction.endswith('x') else 'x')
        worst = max(overlap(local, moved(riding, vec[0] * s, vec[1] * s)) for s in np.arange(0, 14.01, 0.25))
        rec('fastening', f'{name}: shell upside down, nut rides along the slot roof to the axis without interference', worst, TOUCH, '<=', 'mm3', 'motion')
        rec('fastening', f'{name}: shell upside down, nut rests in the well on the gable (drop {well_top - slot_top:.2f} mm)', overlap(local, resting), TOUCH, '<=', 'mm3', 'motion')
        back = min(overlap(local, moved(resting, vec[0] * s, vec[1] * s)) for s in (1.0, 2.0, 4.0))
        rec('fastening', f'{name}: shell upside down, nut in the well cannot slide back into the slot (1, 2, 4 mm must be blocked)', back, TOUCH, '<=', 'mm3', expect_fail=True)
        free = max(s for s in np.arange(0, 1.01, 0.05) if overlap(local, moved(resting, vec[0] * s, vec[1] * s)) <= TOUCH)
        rec('fastening', f'{name}: free travel of the trapped nut toward the slot before the step stops it', float(free), 0.6, '<=', 'mm', 'stack')
        turned = B.hex_z(mx, my, f('flange') + 0.1, f('flange') + 0.1 + nut_h, af, 'x' if direction.endswith('x') else 'y')
        rec('fastening', f'{name}: pocket blocks nut rotation (nut turned 30 degrees must collide)', overlap(P['carrier'], turned), TOUCH, '<=', 'mm3', expect_fail=True)
        rec('fastening', f'{name}: nut cannot leave upward (pocket roof above the nut)', overlap(P['carrier'], moved(nut, dz=1.5)), TOUCH, '<=', 'mm3', expect_fail=True)

    # middle supports
    rows = []
    s = lambda k: b('supports', k)
    for i, (sx, sy) in enumerate(s('xy')):
        col = spans(P['tray'], sx + 2.3, sy)
        seat, top = col[0][0], col[0][1]
        post_top = top + s('post_body')
        row = dict(support=f'S{i + 1}', xy=[sx, sy], pedestal_top=top, nut_seat=seat, clamped_print=round(top - seat, 3),
                   post_top=round(post_top, 3), air_gap_under_pcb=round(LV['pcb_bottom'] - post_top, 3),
                   stud_end=round(top - s('post_stud'), 3), nut_thread_engagement=round(min(s('nut_height'), s('post_stud') - (top - seat)), 3),
                   stud_end_inside_bottom_plane=round(top - s('post_stud') - LV['bottom'], 3))
        rows.append(row)
        rec('supports', f'S{i + 1}: nylon post top never higher than the four mount seats (air gap under PCB)', row['air_gap_under_pcb'], 0.0, '>=', 'mm', 'stack')
        rec('supports', f'S{i + 1}: nylon nut fully engaged', row['nut_thread_engagement'], s('nut_height'), '>=', 'mm', 'stack')
        rec('supports', f'S{i + 1}: stud end and nut stay inside the bottom plane', row['stud_end_inside_bottom_plane'], 0.5, '>=', 'mm', 'stack')
        ok = overlap(P['tray'], cyl(sx, sy, LV['bottom'] - 1, 3.2, top - LV['bottom'] + 2)) < TOUCH
        rec('supports', f'S{i + 1}: free M3 axis through pedestal and floor', ok, True, 'true', '', 'landmark')
    TABLES['supports'] = rows
    corners = 2 * f('post_af') / math.sqrt(3)
    rec('fastening', 'Metal post hexagon (across corners) stays inside the 7.0 mm plated PCB pad, radial margin', (f('contact_pad_diameter') - corners) / 2, 0.2, '>=', 'mm', 'stack',
        note='Pad diameter NOMINAL from the Rev4 KiCad footprint; post across-flats 5.5 NOMINAL, not measured')
    rec('supports', 'Metal fasteners versus SMD boxes', gap(METAL, SMD_ALL), 1.0, '>=', 'mm')
    rec('supports', 'Nylon supports versus SMD boxes (underside parts)', gap(NYLON, SMD_ALL), 1.0, '>=', 'mm')


def check_coupons(P):
    """The fastening coupons must be the geometry of the full parts, cut by a box, and close on each other like them."""
    cp = B.COUPON
    (cx0, cx1), (cy0, cy1) = cp['x'], cp['y']
    mx, my = MOUNTS[cp['axis']]
    for key, parent, (z0, z1) in (('upper', 'carrier', cp['upper_z']), ('lower', 'tray', cp['lower_z'])):
        coupon = P[f'coupon-fastening-{key}']
        cut = P[parent] ^ box(cx0, cy0, z0, cx1 - cx0, cy1 - cy0, z1 - z0)
        rec('coupon', f'Fastening coupon {key}: no material that the full {parent} does not have', float((coupon - P[parent]).volume()), TOUCH, '<=', 'mm3', 'mesh')
        near = box(mx - 7.5, my - 7.5, z0, 15, 15, z1 - z0)
        rec('coupon', f'Fastening coupon {key}: identical to the full {parent} within 7.5 mm of the {cp["axis"]} axis', float(((cut - coupon) ^ near).volume()), TOUCH, '<=', 'mm3', 'mesh')
        rec('coupon', f'Fastening coupon {key}: share of the box cut that was dropped as loose fragments', round(1 - float(coupon.volume()) / float(cut.volume()), 4), 0.03, '<=', '', 'mesh')
    rec('coupon', 'Fastening coupons: upper and lower piece do not interfere when stacked as in the case',
        overlap(P['coupon-fastening-upper'], P['coupon-fastening-lower']), TOUCH, '<=', 'mm3', 'motion')


# --------------------------------------------------------------------------
# 4. Region-by-region clearances
# --------------------------------------------------------------------------

def closest(part, solids, n=5):
    vals = sorted((gap(part, s), ref) for ref, s in solids.items())
    return vals[:n]


def check_clearances(P):
    shell, tray, lid, cvb, cover, plate = (P[k] for k in ('carrier', 'tray', 'seed-slide-cover', 'cv-cover-block', 'control-cover-block', 'audio-rear-panel'))
    pads = union([cyl(x, y, -0.1, b('fastening', 'contact_pad_diameter') + 0.2, 1.0) for x, y in MOUNTS.values()])
    table = []

    def row(region, x, y, limit, note='', kind='clearance'):
        value = gap(x, y)
        inter = overlap(x, y)
        table.append(dict(region=region, min_clearance_mm=round(value, 4), interference_mm3=round(inter, 4), limit_mm=limit, note=note))
        rec('clearance', region, value, limit, '>=', 'mm', kind, note)
        return value

    row('Shell vs main PCB outside the four contact pads', shell - pads, BOARD, 0.39, 'PCB edge and top clearance 0.4')
    v = overlap(shell, BOARD)
    rec('clearance', 'Shell does not penetrate the main PCB (pads only touch)', v, TOUCH, '<=', 'mm3', 'contact')
    near = closest(shell, SMD)
    row('Shell vs all 186 SMD component boxes', shell, SMD_ALL, 0.40, 'closest: ' + ', '.join(f'{r} {g:.2f}' for g, r in near))
    inherited = 'pocket inherited unchanged from V4 (nominal body + 0.05 CSG margin); the V4 print seated over these parts (OBSERVED), no new evidence'
    for key, limit, note in (('pots', 0.25, ''), ('keys', 0.25, 'cap guide 5.6 for the 5.0 cap, as V4'), ('toggles', 0.04, inherited), ('cv_jacks', 0.04, inherited),
                             ('audio_jacks', 0.25, ''), ('midi', 0.25, ''), ('wheel_headphone', 0.25, '')):
        row(f'Shell vs nominal {key} envelopes', shell, THT[key], limit, note)
    row('Shell vs Seed module, nominal seating (lateral, at the pot 1 niche wall)', shell, SEED0, 0.6)
    row(f'Shell vs Seed module raised {LIFT} mm (assumed tolerance)', shell, SEED1, 0.6)
    row('Seed lid vs Seed module, nominal seating', lid, SEED0, 2.0)
    row(f'Seed lid vs Seed module raised {LIFT} mm', lid, SEED1, 0.5)
    row('Seed lid vs toggle envelopes (nominal lever sweep)', lid, THT['toggles'], 1.0)
    row('Seed lid vs assumed knob 1', lid, KNOBS, 1.0, 'knob diameter 14 is ASSUMED_NOT_MEASURED')
    row('Tray vs main PCB', tray, BOARD, 0.39)
    near = closest(tray, SMD)
    row('Tray vs SMD boxes (underside parts)', tray, SMD_ALL, 1.0, 'closest: ' + ', '.join(f'{r} {g:.2f}' for g, r in near))
    row('Tray vs Seed module', tray, SEED0, 1.0)
    row('Tray vs through-hole envelopes', tray, union(THT.values()), 0.25)
    row('Rear panel vs main PCB', plate, BOARD, 0.5)
    row('Rear panel vs SMD boxes', plate, SMD_ALL, 0.5)
    row('Rear panel vs shell (captured with play, no load)', plate, shell, 0.15)
    row('Rear panel vs tray', plate, tray, 0.5, 'The tray does not touch the panel; capture is by the shell only (documented deviation)')
    row('Rear panel vs CV jacks', plate, THT['cv_jacks'], 2.0)
    row('CV block vs CV jack bodies and noses (never rests on a jack)', cvb, THT['cv_jacks'], 0.7, 'underside relief: 0.75 lateral, 1.5 vertical above every jack body')
    row('CV block vs rear panel', cvb, plate, 0.25)
    row('CV block vs assumed knobs', cvb, KNOBS, 3.0)
    row('Control cover vs assumed knobs (cover ceiling)', cover, KNOBS, 0.8, 'ASSUMED knob top Z=28')
    row('Control cover vs nominal pot shafts', cover, THT['pots'], 2.0)
    row('Control cover vs toggle envelopes', cover, THT['toggles'], 2.0)
    row('Control cover vs key caps', cover, THT['keys'], 2.0)
    row('Control cover vs Seed lid (hovering, never loads it)', cover, lid, 0.25)
    row('Control cover vs CV block (hovering, never loads it)', cover, cvb, 0.25)
    row('Shell vs assumed knobs', shell, KNOBS, 1.0)
    for i, (x, y) in enumerate(POTS):
        k = b('cover', 'knob')
        knob = cyl(x, y, k['bottom'], k['diameter'], k['top'] - k['bottom'])
        table.append(dict(region=f'Knob {i + 1} (assumed 14 mm) to shell + lid + CV block', min_clearance_mm=round(gap(knob, shell + lid + cvb), 3)))
    for name, x in (('lid on the bay walls', lid), ('CV block on the deck', cvb), ('control cover on the frame', cover)):
        v = overlap(shell, x)
        rec('clearance', f'Intended contact only, no penetration: {name}', v, TOUCH, '<=', 'mm3', 'contact')
    rec('clearance', 'Shell and tray do not intersect (lap joint with play)', overlap(shell, tray), TOUCH, '<=', 'mm3', 'contact')
    rec('clearance', 'Shell rim to tray, minimum distance (tongue play)', gap(shell, tray), 0.2, '>=', 'mm')
    rec('clearance', 'Metal fasteners do not penetrate shell or tray', overlap(METAL, shell + tray), TOUCH, '<=', 'mm3', 'contact')
    rec('clearance', 'Nylon supports do not penetrate the tray', overlap(NYLON, tray), TOUCH, '<=', 'mm3', 'contact')
    TABLES['clearances'] = table


# --------------------------------------------------------------------------
# 5. Motions, access, plugs, fingers
# --------------------------------------------------------------------------

def sweep(mover, fixed, path):
    return max(overlap(moved(mover, *p), fixed) for p in path)


def check_motions(P):
    shell, tray, lid, cvb, cover, plate = (P[k] for k in ('carrier', 'tray', 'seed-slide-cover', 'cv-cover-block', 'control-cover-block', 'audio-rear-panel'))
    stroke = b('lid', 'stroke')
    dn = b('lid', 'detent')
    fy = b('body', 'seed_hood')[1] + b('body', 'seed_hood')[3] - b('body', 'wall')
    ridge = box(dn['x'][0] - 0.2, fy + dn['ridge_y'][0] - 0.1, LV['lid_bottom'] + 0.001, dn['x'][1] - dn['x'][0] + 0.4, dn['ridge_y'][1] - dn['ridge_y'][0] + 0.2, dn['height'] + 0.2)
    world = (shell - ridge) + SEED1 + THT['toggles'] + THT['pots'] + KNOBS
    rec('motion', 'Seed lid detent: lid sliding over the 0.3 mm ridge interferes by design (snap, needs the 0.4 mm tab play); volume', overlap(moved(lid, 0, stroke / 2, 0), shell), None,
        unit='mm3', kind='intended-interference', note='Only intended elastic interference in the design; fit and feel NOT_MEASURED')
    rec('motion', 'Seed lid closed: no interference with the detent ridge (ridge sits in the groove)', overlap(lid, shell), TOUCH, '<=', 'mm3', 'contact')
    slide = [(0, s, 0) for s in np.linspace(0, stroke, 12)]
    lift = [(0, stroke, z) for z in np.linspace(0, 30, 61)]
    full_world = shell + SEED1 + THT['toggles'] + THT['pots'] + KNOBS
    flat_path = [(0, s, 0) for s in np.arange(0, stroke + 1e-9, 0.05)] + [(0, stroke, z) for z in np.arange(0, 30.01, 0.05)]
    rec('motion', f'Seed lid, flat path on the full meshes: slide {stroke} mm then lift (collides with the detent ridge; review M4-F)', sweep(lid, full_world, flat_path), None,
        unit='mm3', kind='intended-interference', note='A rigid lid cannot follow this path. The removal motion is the cam path of the next row.')
    rise = dn['height']
    cam = ([(0, 0.5 * t, rise * t) for t in np.arange(0, 1.0001, 0.02)] + [(0, s, rise) for s in np.arange(0.5, stroke + 1e-9, 0.05)]
           + [(0, stroke, z) for z in np.arange(rise, 30.01, 0.05)])
    rec('motion', f'Seed lid, cam path on the full meshes: rise {rise} mm over the first 0.5 mm, slide to {stroke} mm, lift 30 mm (Seed raised {LIFT} mm, toggles, knobs; 0.05 mm steps)',
        sweep(lid, full_world, cam), TOUCH, '<=', 'mm3', 'motion', note='Nominal rigid geometry with near-zero clearance at the ridge; flex, wear and feel NOT_MEASURED')
    rec('motion', f'Seed lid with the detent ridge removed: slide {stroke} mm, then lift 30 mm (everything except the detent)', sweep(lid, world, slide + lift), TOUCH, '<=', 'mm3', 'motion')
    rec('motion', 'Seed lid retention: straight lift without sliding must be blocked', sweep(lid, shell, [(0, 0, z) for z in (0.6, 1.0, 1.5)]), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'Seed lid positive stop: sliding 1 mm past the open position must be blocked', overlap(moved(lid, 0, stroke + 1.0, 0), shell), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'Seed lid positive stop: sliding 0.6 mm rearward past the closed position must be blocked', overlap(moved(lid, 0, -0.6, 0), shell), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'Seed lid lateral location: 0.5 mm sideways shift must be blocked', min(overlap(moved(lid, dx, 0, 0), shell) for dx in (-0.5, 0.5)), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'Seed lid with the control cover installed: lid slide is blocked (removal order: cover first)', sweep(lid, cover, slide[1:]), TOUCH, '<=', 'mm3', expect_fail=True)
    up = [(0, 0, z) for z in np.linspace(0, 40, 81)]
    rec('motion', f'Seed module: vertical extraction 40 mm with the lid removed (module raised {LIFT} mm)', sweep(SEED1, shell + THT['pots'], up), TOUCH, '<=', 'mm3', 'motion')
    rec('motion', 'Seed module: vertical extraction 40 mm, nominal seating', sweep(SEED0, shell + THT['pots'], up), TOUCH, '<=', 'mm3', 'motion')

    rec('motion', 'CV block: straight vertical extraction 30 mm (jacks, panel, lid, knobs present)', sweep(cvb, shell + THT['cv_jacks'] + plate + lid + KNOBS, up[:61]), TOUCH, '<=', 'mm3', 'motion')
    for label, vec in (('+X', (0.6, 0, 0)), ('-X', (-0.6, 0, 0)), ('toward the player', (0, 0.6, 0)), ('rearward', (0, -0.6, 0)), ('down', (0, 0, -0.3))):
        rec('motion', f'CV block location: 0.6 mm shift {label} must be blocked' if label != 'down' else 'CV block depth stop: 0.3 mm further down must be blocked',
            overlap(moved(cvb, *vec), shell), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'Control cover: straight vertical extraction 40 mm (lid, CV block, knobs, toggles, keys present)',
        sweep(cover, shell + lid + cvb + KNOBS + THT['toggles'] + THT['keys'] + THT['pots'], up), TOUCH, '<=', 'mm3', 'motion')
    rec('motion', 'Control cover without the CV block: extraction 40 mm', sweep(cover, shell + lid + KNOBS + THT['toggles'], up), TOUCH, '<=', 'mm3', 'motion')
    for label, vec in (('+X', (1.0, 0, 0)), ('-X', (-1.0, 0, 0)), ('toward the player', (0, 1.0, 0)), ('rearward', (0, -1.0, 0)), ('down', (0, 0, -0.5))):
        rec('motion', f'Control cover location: 1 mm shift {label} must be blocked' if label != 'down' else 'Control cover seat: 0.5 mm further down must be blocked',
            overlap(moved(cover, *vec), shell), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('motion', 'CV block can be removed while the control cover is installed (must be blocked: cover first)', sweep(cvb, cover, up[1:20]), TOUCH, '<=', 'mm3', expect_fail=True, note='Removal order: control cover, then CV block or Seed lid.')

    populated = BOARD + SMD_ALL + union(THT.values()) + SEED1 + plate
    rec('motion', 'Shell closes vertically over populated PCB, raised Seed and rear panel (30 mm approach)', sweep(shell, populated - pads_keepout(), up[:61]), TOUCH, '<=', 'mm3', 'motion')
    rec('motion', 'Tray closes vertically from below over PCB, posts and supports (20 mm approach)',
        sweep(tray + NYLON, BOARD + SMD_ALL + SEED0 + union(THT.values()) + shell + POSTS, [(0, 0, -z) for z in np.linspace(0, 20, 41)]), TOUCH, '<=', 'mm3', 'motion',
        note='Moving: tray with both nylon supports. Fixed: PCB, parts, shell and the four metal posts with their nuts (bottom screws not yet fitted).')
    rec('motion', 'Rear panel: axial installation over the four jack noses, 12 mm rearward travel, shell absent', sweep(plate, BOARD + SMD_ALL + THT['cv_jacks'] + THT['midi'] + NOSES, [(0, -s, 0) for s in np.linspace(0, 12, 25)]), TOUCH, '<=', 'mm3', 'motion',
        note='Includes four jack noses as %.1f mm cylinders (V4 audio_ferrule_diameter, NOMINAL); nuts and washers are fitted afterwards' % q('audio_ferrule_diameter'))
    rec('motion', 'Rear panel: free play toward and away from the player before the shell takes load (review M3-F)', b('plate', 'gap'), None, unit='mm', kind='deviation',
        note='Within this play the panel is held only by the four jack noses and their solder joints. Vertical location is by the jacks; the shell stops upward motion only.')
    for label, vec in (('rearward (plug extraction)', (0, -0.6, 0)), ('toward the player (plug insertion)', (0, 0.6, 0)), ('+X', (0.8, 0, 0)), ('-X', (-0.8, 0, 0)), ('up', (0, 0, 0.6))):
        rec('motion', f'Rear panel capture: 0.6-0.8 mm shift {label} must be blocked by the shell', overlap(moved(plate, *vec), shell), TOUCH, '<=', 'mm3', expect_fail=True)

    pl = plugs()
    body = shell + tray
    table = []
    for key, limit, note in (('audio', 0.8, 'reference plug 16 x 30 in the 18 mm port'), ('usb_j7', 0.5, 'representative overmould 12 x 6.5; opening unchanged from V4'),
                             ('usb_seed', 0.2, 'representative overmould 12 x 6.5 at the nominal Seed height; lower edge 6.8 unchanged as specified'),
                             ('headphone', 0.4, '10 mm plug barrel, opening unchanged'), ('midi', 0.8, '21 mm DIN plug in the 23 mm shared opening')):
        value = gap(pl[key], body)
        table.append(dict(plug=key, min_clearance_mm=round(value, 3), note=note))
        rec('access', f'Plug envelope {key}: clearance to tray + shell', value, limit, '>=', 'mm', 'clearance', note)
    value = gap(pl['cv'], shell + lid)
    table.append(dict(plug='six eurorack plugs, CV block removed', min_clearance_mm=round(value, 3), note='9.5 x 30 barrels, ASSUMED_NOT_MEASURED'))
    rec('access', 'Six straight patch plugs at once, CV block removed: clearance to shell', value, 1.0, '>=', 'mm', 'clearance', '9.5 mm barrel assumed')
    rec('access', 'Six patch plugs to assumed knobs', gap(pl['cv'], KNOBS), 5.0, '>=', 'mm', 'clearance')
    rec('access', 'Audio plugs (16 mm reference) to the CV block', gap(pl['audio'], cvb), 3.0, '>=', 'mm', 'clearance')
    TABLES['plugs'] = table

    # microSD: card travel and opening
    cw, cd, ch = q('sd_card_size')
    card = box(q('sd_card_face_x'), q('sd_card_center_y') - cd / 2, q('sd_card_z'), cw, cd, ch)
    rec('access', 'microSD card: 15 mm straight withdrawal through the left wall', sweep(card, body, [(-s, 0, 0) for s in np.linspace(0, 15, 31)]), TOUCH, '<=', 'mm3', 'motion')
    sx, sy, sw, sd = b('ports', 'sd_window')
    lo, hi = b('ports', 'sd_window_z')
    tip = b('envelopes', 'finger')
    TABLES['microsd'] = dict(opening_y=[sy, sy + sd], opening_width=sd, outer_width_with_lead_in=sd + 2 * b('ports', 'sd_lead_in'), opening_z=[lo, hi], opening_height=hi - lo,
                             lower_edge_above_bottom=round(lo - LV['bottom'], 3), card_face_depth_behind_outer_wall=round(q('sd_card_face_x') - X0, 3),
                             v4_opening_y=[83, 105], v4_opening_z=[-0.5, 6.5], assumed_fingertip_diameter=tip,
                             note='Width is 4.7 mm less than V4 (Seed USB widening and the H2 nut block); height is 2.0 mm more. Fingertip reach NOT_MEASURED.')
    rec('access', 'microSD opening lower edge moved down by exactly 2.0 mm from V4', -0.5 - lo, 2.0, '==', 'mm', 'datum')
    rec('access', 'microSD opening upper edge unchanged from V4', hi, 6.5, '==', 'mm', 'datum')
    rec('access', 'microSD opening outer width versus assumed 14 mm fingertip', sd + 2 * b('ports', 'sd_lead_in') - tip, 3.0, '>=', 'mm', 'clearance', 'ASSUMED fingertip')
    probe = box(X0 - 1, sy + 0.2, lo + 0.2, 4 - X0 * 0 + 1.5, sd - 0.4, hi - lo - 0.4)
    rec('access', 'microSD opening free from the outer wall face to the card edge', overlap(body, probe), TOUCH, '<=', 'mm3', 'landmark')
    (ya, yb), (za, zb) = b('ports', 'seed_usb_y'), b('ports', 'seed_usb_z')
    # review M6-F: rigid fingertip pushed straight in along X, and the Seed USB plug on a raised Seed
    finger_probe = B.c.x_cyl(-8.0, 94.0, 2.0, tip, 8.0)
    rec('access', f'microSD: rigid {tip:g} mm fingertip pushed straight in along X at Y 94, Z 2.0 (X -8..0) clips the opening by', overlap(body, finger_probe), None, unit='mm3', kind='deviation',
        note='Review M6-F. The 17.3 mm throat and the 9.0 mm height do not admit a rigid 14 mm cylinder; nail and soft fingertip access NOT_MEASURED (deviation D4).')
    usb_rows = []
    for lift in (0.0, 1.5, 3.0, 3.5, 4.0):
        usb_rows.append(dict(seed_lift_mm=lift, plug_to_opening_mm=round(gap(pl['usb_seed'].translate((0, 0, lift)), body), 3),
                             overlap_mm3=round(overlap(pl['usb_seed'].translate((0, 0, lift)), body), 3)))
    TABLES['seed_usb_plug_versus_seed_lift'] = dict(note='Assumed 12 x 6.5 overmould moved up with the Seed. Seed seating height and the real plug are NOT_MEASURED.', rows=usb_rows)
    first_clash = next((r['seed_lift_mm'] for r in usb_rows if r['overlap_mm3'] > TOUCH), None)
    rec('access', 'Seed USB: smallest sampled Seed lift at which the assumed plug hits the upper edge of the opening (0, 1.5, 3, 3.5, 4 mm)', first_clash, None, unit='mm', kind='deviation',
        note='Review M6-F. See tables.seed_usb_plug_versus_seed_lift')
    rec('access', 'Seed USB opening: 18.0 wide, Z 6.8..17.0, free through the wall', overlap(body, box(X0 - 1, ya + 0.1, za + 0.1, 2.4 + 2, yb - ya - 0.2, zb - za - 0.2)), TOUCH, '<=', 'mm3', 'landmark')
    _, jy, _ = a('c4', 'j7_center')
    jz = q('usb_j7_window_z')
    rec('access', 'J7 opening unchanged: 16.0 wide, Z -2.5..6.0, free through the wall', overlap(body, box(X0 - 1, jy - 7.9, jz[0] + 0.1, 3.4, 15.8, jz[1] - jz[0] - 0.2)), TOUCH, '<=', 'mm3', 'landmark')
    solid = lambda probe: float((probe - body).volume()) < TOUCH
    rec('access', 'J7 opening not enlarged (wall solid 0.3 mm outside each edge)', all(solid(box(X0 + 0.3, y, 0.6, 1.8, 0.2, 3)) for y in (jy - 8.4, jy + 8.2)), True, 'true', '', 'landmark')

    # finger approach around the knobs
    finger = b('envelopes', 'finger')
    k = b('cover', 'knob')
    rows = []
    everything = shell + lid + cvb
    for i, (x, y) in enumerate(POTS):
        others = union([cyl(px, py, k['bottom'], k['diameter'], k['top'] - k['bottom']) for j, (px, py) in enumerate(POTS) if j != i])
        obstacles = everything ^ box(x - 40, y - 40, 5, 80, 80, 60)
        near = (obstacles + others) ^ box(x - 24, y - 24, 10, 48, 48, 55)
        entry = dict(pot=i + 1)
        for z0 in (14.0, 18.0, 22.0):
            free = 0
            for deg in range(0, 360):
                r = k['diameter'] / 2 + finger / 2 + 0.5
                probe = cyl(x + r * math.cos(math.radians(deg)), y + r * math.sin(math.radians(deg)), z0, finger, 60 - z0)
                free += overlap(probe, near) < TOUCH
            entry[f'free_finger_arc_deg_from_z{z0:g}'] = free
        radial = []
        for deg in range(0, 360, 15):
            best = 0.0
            for r in np.arange(0.5, 30.01, 0.5):
                probe = cyl(x + (k['diameter'] / 2 + r - 0.25) * math.cos(math.radians(deg)), y + (k['diameter'] / 2 + r - 0.25) * math.sin(math.radians(deg)), 20.0, 0.5, 5.0)
                if overlap(probe, obstacles) > 1e-4:
                    break
                best = r
            radial.append(best)
        entry['min_radial_clearance_knob_to_fixed_body_z20_25'] = min(radial)
        rows.append(entry)
    TABLES['knob_finger_access'] = dict(assumptions=f'knob {k["diameter"]} mm (ASSUMED_NOT_MEASURED), fingertip cylinder {finger} mm placed 0.5 mm off the knob, neighbours fitted, CV block and Seed lid installed',
                                        rows=rows)
    p1 = rows[0]
    rec('ergonomics', 'Pot 1: fingertip arc from Z 22 (degrees) versus the worst other pot (reported, not a requirement)', p1['free_finger_arc_deg_from_z22'], None, unit='deg', kind='ergonomics',
        note='worst other pot: %d deg; rigid 14 mm cylinder 0.5 mm off an assumed 14 mm knob; see tables.knob_finger_access' % min(r['free_finger_arc_deg_from_z22'] for r in rows[1:]))
    upper = lambda i: cyl(POTS[i][0], POTS[i][1], 20.0, k['diameter'], k['top'] - 20.0)
    shaft1 = cyl(POTS[0][0], POTS[0][1], 9.2, 14.0, 60)
    rec('ergonomics', 'Pot 1: assumed knob can be pushed on and pulled off vertically (14 mm column above the deck, lid fitted)', overlap(shaft1, obstacles), TOUCH, '<=', 'mm3', 'motion')
    rec('ergonomics', 'Pot 1: largest knob diameter that still clears the niche cylinder by 0.3 mm', 2 * (b('pot1', 'r_low') - 0.3), None, unit='mm', kind='ergonomics')
    rec('ergonomics', 'Pot 8: assumed knob, upper part from Z 20, to the MIDI band wall', gap(upper(7), shell), 4.0, '>=', 'mm')
    rec('ergonomics', 'All pots: assumed knob rear edge to the rear band front face', POTS[0][1] - k['diameter'] / 2 - b('body', 'band_front_y'), 5.0, '>=', 'mm', 'clearance',
        'owner estimate of the remaining finger space in the concept: about 5 mm')

    # CV block grip faces
    pxl, pxr = b('cv', 'pocket_x')
    front = box(pxl + 2, b('body', 'band_front_y') + 0.05, LV['deck_top'] + 0.5, pxr - pxl - 4, 12, 16)
    rear = box(pxl + 2, Y0 - 20, LV['deck_top'] + 0.5, pxr - pxl - 4, 20 - 0.05, 16)
    rec('ergonomics', 'CV block: thumb zone in front of its front face is free of shell (12 mm deep, full block width)', overlap(front, shell), TOUCH, '<=', 'mm3', 'landmark')
    rec('ergonomics', 'CV block: finger zone behind its rear face is free of shell and audio plugs', overlap(rear, shell + pl['audio']), TOUCH, '<=', 'mm3', 'landmark')
    knob_gap = gap(front ^ box(-50, 41, 0, 300, 5.9, 60), KNOBS)
    TABLES['cv_block_grip'] = dict(front_face_y=b('body', 'band_front_y'), exposed_height=LV['roof_top'] - LV['deck_top'], block_width=pxr - pxl - 2 * b('cv', 'block_gap'),
                                   thumb_room_to_assumed_knobs=round(float(POTS[0][1] - b('cover', 'knob')['diameter'] / 2 - b('body', 'band_front_y')), 3),
                                   rear_face='flush with the case rear wall, fully exposed')

    # vents
    slots, _ = B.lid_vent_slots()
    open_ok = sum(overlap(lid, box(x + 0.1, y + 0.1, LV['lid_bottom'] - 0.5, w - 0.2, d - 0.2, 3)) < TOUCH for x, y, w, d in slots)
    rec('vents', 'Seed lid exhaust slots open through the lid', open_ok, len(slots), '==', 'count', 'landmark')
    covered = sum(overlap(cover, box(x, y, LV['roof_top'], w, d, 20)) > TOUCH for x, y, w, d in slots)
    rec('vents', 'Exhaust slots covered by the control cover', covered, 0, '==', 'count', 'landmark')
    intake = [box(X0 - 0.5, y - q('vent_slot_width') / 2 + 0.1, q('tray_vent_z')[0] + 0.1, 3.4, q('vent_slot_width') - 0.2, q('tray_vent_z')[1] - q('tray_vent_z')[0] - 0.2) for y in q('tray_vent_y')]
    rec('vents', 'Six intake slots open through the left wall', sum(overlap(body, v) < TOUCH for v in intake), 6, '==', 'count', 'landmark')
    TABLES['vents'] = dict(exhaust_slots=len(slots), exhaust_slot_width=b('lid', 'vent_width'), exhaust_open_area_mm2=round(sum(w * d for _, _, w, d in slots), 1),
                           exhaust_web_between_slots=round(b('lid', 'vent_x')[1] - b('lid', 'vent_x')[0] - b('lid', 'vent_width'), 2),
                           intake_slots=6, intake_open_area_mm2=round(6 * q('vent_slot_width') * (q('tray_vent_z')[1] - q('tray_vent_z')[0]), 1),
                           touch_probe='slot width 2.0 < 2.5 mm access probe (IEC 60529 IP3X geometry only)', thermal='NOT_MEASURED')


def pads_keepout():
    return union([cyl(x, y, -0.05, b('fastening', 'contact_pad_diameter') + 0.2, 0.2) for x, y in MOUNTS.values()])


# --------------------------------------------------------------------------
# 6. Thin features in print pose
# --------------------------------------------------------------------------

def check_thin(meshes):
    layer = 0.2
    table = {}
    for name, part in MAN['parts'].items():
        if part['role'] != 'print':
            continue
        solid = to_manifold(meshes[name])
        t = np.array(part['print_to_installed'])
        height = meshes[name].extents[2]
        found = {}
        for width in (0.45, 0.85):
            hits = []
            for k in range(int(height / layer)):
                z = (k + 0.5) * layer
                sec = solid.slice(z)
                thin = sec - sec.offset(-width / 2, m.JoinType.Round, 2.0, 24).offset(width / 2 + 0.02, m.JoinType.Round, 2.0, 24)
                for piece in thin.decompose():
                    x0, y0, x1, y1 = piece.bounds()
                    if piece.area() > 0.12 and max(x1 - x0, y1 - y0) > 1.0:
                        centre = t @ np.array([(x0 + x1) / 2, (y0 + y1) / 2, z, 1.0])
                        hits.append((round(float(centre[0]), 1), round(float(-centre[1]), 1), round(float(centre[2]), 2), round(piece.area(), 2), round(max(x1 - x0, y1 - y0), 1)))
            clusters = {}
            for x, y, z, area, length in hits:
                key = (round(x / 4), round(y / 4))
                c = clusters.setdefault(key, dict(source_xy=[x, y], z_min=z, z_max=z, layers=0, max_length=0.0))
                c['z_min'], c['z_max'], c['layers'], c['max_length'] = min(c['z_min'], z), max(c['z_max'], z), c['layers'] + 1, max(c['max_length'], length)
            found[f'thinner_than_{width}'] = sorted(clusters.values(), key=lambda c: -c['layers'])
        table[name] = found
        n = sum(c['layers'] for c in found['thinner_than_0.45'] if c['layers'] >= 3)
        rec('print', f'{name}: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum)', n, 0, '==', 'layers', 'print',
            note='; '.join(f"({c['source_xy'][0]},{c['source_xy'][1]}) Z {c['z_min']}..{c['z_max']}" for c in found['thinner_than_0.45'] if c['layers'] >= 3)[:400])
        rec('print', f'{name}: locations thinner than two lines (0.85 mm), listed for review', len([c for c in found['thinner_than_0.85'] if c['layers'] >= 3]), None, unit='clusters', kind='print')
    TABLES['thin_features'] = table


# --------------------------------------------------------------------------
# 7. Negative controls against the archived V4.2 carrier
# --------------------------------------------------------------------------

def check_v4_controls(P):
    folder = ROOT.parent / 'v4' / 'full-v4.2'
    man = json.loads((folder / 'manifest.json').read_text(encoding='utf8'))
    try:
        parts = {}
        for key in ('carrier', 'tray'):
            mesh = trimesh.load(folder / man['parts'][key]['file'], process=True)
            mesh.apply_translation((0, 0, man['parts'][key]['installed_z_offset']))
            parts[key] = to_manifold(mesh).mirror((0, 1, 0))
    except Exception as exc:  # archive missing: report, never invent
        rec('negative-control', f'V4.2 archive not readable: {exc}', status='NOT_RUN')
        return
    old = parts['carrier'] + parts['tray']
    zb = LV['deck_bottom'] + 0.15
    probes = [cyl(x, y, zb, q('pot_hole') - 0.2, 2.0) for x, y in POTS] + [cyl(x, y, zb, q('toggle_lower_hole') - 0.2, 2.0) for x, y in a('full_board', 'toggles')]
    tx, ty = a('full_board', 'toggles')[0]
    mirrored_solid = float((cyl(2 * (X0 + W / 2) - tx, ty, zb + 0.1, 2.0, 1.5) - old).volume()) < TOUCH
    ok = all(overlap(old, p) < TOUCH for p in probes) and mirrored_solid
    rec('negative-control', 'V4.2 archive loads in the same frame (8 pot and 2 toggle apertures open, mirrored toggle position solid)', ok, True, 'true', '', 'landmark')
    k = b('cover', 'knob')
    v5 = P['carrier'] + P['seed-slide-cover']

    def radial(body, z):
        slab = body ^ box(POTS[0][0] - 40, POTS[0][1] - 40, z - 0.002, 80, 80, 0.004)
        if slab.is_empty():
            return None
        d = float(cyl(POTS[0][0], POTS[0][1], z - 0.002, 0.1, 0.004).min_gap(slab, 45.0))
        return None if d >= 44.9 else round(d + 0.05, 2)

    profile = [dict(z=z, v42_radius=radial(old, z), v5_radius=radial(v5, z)) for z in (10, 12, 14, 16, 18, 19, 20, 22, 24, 25.3)]
    TABLES['pot1_free_radius_from_axis'] = dict(note='Horizontal distance from the pot 1 axis to the nearest body surface at each height; null = nothing within 45 mm. '
                                                     'V4.2 Seed hood top was Z 19.2; V5 is 6.2 mm higher, as required.', rows=profile)
    worse = [p for p in profile if p['z'] <= 19 and p['v5_radius'] < p['v42_radius'] + 2.0]
    rec('ergonomics', 'Pot 1: V5 free radius exceeds V4.2 by at least 2 mm at every height of the old Seed hood (Z <= 19)', len(worse), 0, '==', 'heights', 'clearance')
    at22 = [p for p in profile if p['z'] == 22][0]['v5_radius']
    rec('ergonomics', 'Pot 1: radial room between an assumed 14 mm knob and the niche at Z 22', at22 - k['diameter'] / 2, 8.0, '>=', 'mm', 'clearance', 'knob ASSUMED_NOT_MEASURED')
    knob1 = cyl(POTS[0][0], POTS[0][1], 14.0, k['diameter'], 5.0)
    rec('negative-control', 'Old V4.2 carrier: an assumed 14 mm knob on pot 1 between Z 14 and 19 is free of the Seed hood (must fail)', overlap(knob1, old), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('ergonomics', 'V5: the same knob section is free', overlap(knob1, v5), TOUCH, '<=', 'mm3', 'contact')
    high = B.seed_envelope(3.5)
    rec('negative-control', 'Old V4.2 carrier: Seed envelope raised 3.5 mm (owner estimate of missing height) is free (must fail)', overlap(old, high), TOUCH, '<=', 'mm3', expect_fail=True)
    rec('clearance', 'V5 shell + lid: Seed envelope raised 3.5 mm is free', overlap(v5, high), TOUCH, '<=', 'mm3', 'contact')
    (ya, yb), (za, zb) = b('ports', 'seed_usb_y'), b('ports', 'seed_usb_z')
    window = box(X0 - 1, ya + 0.1, za + 0.1, 3.4, yb - ya - 0.2, zb - za - 0.2)
    rec('negative-control', 'Old V4.2 body: the V5 Seed USB opening is free (must fail: old opening 16 x 7.2)', overlap(old, window), TOUCH, '<=', 'mm3', expect_fail=True)
    sx, sy, sw, sd = b('ports', 'sd_window')
    low = box(X0 - 1, sy + 0.5, -2.4, 3.4, sd - 1.0, 1.7)
    rec('negative-control', 'Old V4.2 body: microSD opening free down to Z -2.5 (must fail: old lower edge -0.5)', overlap(old, low), TOUCH, '<=', 'mm3', expect_fail=True)
    domes = union([cyl(x, y, LV['deck_bottom'] + 0.3, 2.6, 2.0) for x, y in ((5, -4.5), (192, -4.5), (5, 115.5), (192, 115.5))])
    rec('negative-control', 'Old V4.2 carrier has no top-screw holes at the four auxiliary dome axes (must fail)', overlap(parts['carrier'], domes) > 4 * 9.0, True, 'true', '', expect_fail=True)
    tops = [cyl(5, -4.5, LV['roof_inner'] + 0.3, 2.6, 1.8), cyl(192, -4.5, LV['roof_inner'] + 0.3, 2.6, 1.8),
            cyl(5, 115.5, LV['deck_bottom'] + 0.3, 2.6, 1.8), cyl(192, 115.5, LV['deck_bottom'] + 0.3, 2.6, 1.8)]
    closed = sum(float((t - P['carrier']).volume()) < TOUCH for t in tops)
    rec('fastening', 'V5 shell: top skin closed at the four former auxiliary top-screw axes (no top screws)', closed, 4, '==', 'count', 'landmark')


# --------------------------------------------------------------------------
# Readable report
# --------------------------------------------------------------------------

def md_table(rows, columns):
    out = ['| ' + ' | '.join(title for title, _ in columns) + ' |', '|' + '---|' * len(columns)]
    for r in rows:
        out.append('| ' + ' | '.join(str(r.get(key, '') if not callable(key) else key(r)).replace('|', '/') for _, key in columns) + ' |')
    return out


def write_report(data):
    T = data['tables']
    L = ['# Daisy Desktop V5 — validation report', '',
         f"Version `{data['version']}` · generated {data['generated_at_utc'][:19]}Z by `validate_v5.py` · **hardware: NOT_MEASURED**", '',
         'Every number below is a nominal digital result computed on the exported print-pose STL files placed with the transforms of `manifest.json`. '
         'PCB, component, Seed, fastener, knob and plug shapes are simplified envelopes from the parameter files, not exact CAD and not measurements. '
         'No part was printed, assembled or tested. Coordinates are PCB source coordinates (X right/MIDI, Y toward the player, Z up, Z=0 PCB top).', '',
         '## Summary', '']
    L += [f'- {k}: {v}' for k, v in sorted(data['summary'].items())]
    L += ['', '`PASS` on a negative control means the deliberately wrong case was rejected: its value violates the stated requirement (interference volumes in mm3 for blocked motions). `INFO` rows carry a value without a requirement.', '',
          '## Meshes', '']
    L += md_table(T['meshes'], [('part', 'part'), ('role', 'role'), ('watertight', 'watertight'), ('bodies', 'bodies'), ('non-manifold edges', 'non_manifold_edges'),
                                ('volume cm3', 'volume_cm3'), ('print size mm', 'print_size_mm'), ('det', 'transform_det'), ('hash ok', 'sha256_matches')])
    L += ['', 'Reference envelopes consist of several separate boxes by design; only the six `print` parts and the two `coupon` parts must be single bodies.', '',
          '## Four mount axes, measured on the meshes (Z relative to PCB top)', '']
    L += md_table(T['fastening_axes'], [('axis', 'axis'), ('recess depth', 'recess_depth'), ('residual under head', 'residual_under_head'), ('pedestal top', 'pedestal_top'),
                                        ('post top', 'post_top'), ('flange', lambda r: f"{r['flange_bottom']}..{r['flange_top']}"), ('nut well wall top', 'nut_pocket_top'),
                                        ('stud tip', 'stud_tip'), ('gable 3.6 wide up to', 'stud_relief_top'), ('nut engagement', 'nut_thread_engagement'),
                                        ('screw in post', 'screw_engagement_in_post'), ('head below bottom', 'screw_head_below_bottom')])
    L += ['', '### Captive-nut pockets (print pose = installed pose)', '',
          'Free width across the slot axis, sampled every 0.02 mm in Z on the carrier mesh: at the mount axis (`well`) and 4 mm along the entry slot (`slot`). '
          'The roof is a 45 degree gable; the well walls are taller than the slot walls, which traps the nut when the shell lies upside down. '
          'Whether the printed pocket is clean enough for the nut is NOT_MEASURED (fastening coupon).', '']
    L += md_table(T['nut_pockets'], [('axis', 'axis'), ('slot from', 'slot_direction'), ('well wall top', 'well_wall_top'), ('well ridge', 'well_flat_top'), ('well roof angle', 'well_roof_angle_from_horizontal_deg'),
                                     ('well width below Z 4', 'well_width_in_nut_zone'), ('slot wall top', 'slot_wall_top'), ('slot ridge', 'slot_flat_top'), ('slot roof angle', 'slot_roof_angle_from_horizontal_deg'),
                                     ('3.6 wide up to (well)', 'well_stud_clear_top')])
    cols = [('case', 'case'), ('PCB datum error', 'pcb_underside_error'), ('nut engagement', 'nut_thread_engagement'), ('tip to relief', 'stud_tip_to_relief_top'),
            ('screw in post', 'screw_engagement_in_post'), ('head below bottom', 'screw_head_below_bottom'), ('rejected because', lambda r: '; '.join(r['fails']) or '-')]
    L += ['', '### Tolerance cases (assumed ranges, not measured)', ''] + md_table(T['fastening_tolerance_cases'], cols)
    L += ['', '### Negative controls (must be rejected)', ''] + md_table(T['fastening_negative_controls'], cols)
    L += ['', '## Middle supports', ''] + md_table(T['supports'], [('support', 'support'), ('pedestal top', 'pedestal_top'), ('nut seat', 'nut_seat'), ('clamped print', 'clamped_print'),
                                                                 ('post top', 'post_top'), ('air gap under PCB', 'air_gap_under_pcb'), ('nut engagement', 'nut_thread_engagement'),
                                                                 ('stud end inside bottom plane', 'stud_end_inside_bottom_plane')])
    L += ['', '## Minimum clearances by region (mm)', ''] + md_table(T['clearances'], [('region', 'region'), ('min clearance', 'min_clearance_mm'), ('limit', 'limit_mm'), ('note', 'note')])
    L += ['', '## Plug envelopes', ''] + md_table(T['plugs'], [('plug', 'plug'), ('min clearance mm', 'min_clearance_mm'), ('note', 'note')])
    L += ['', '### Seed USB plug versus Seed lift', '', T['seed_usb_plug_versus_seed_lift']['note'], '']
    L += md_table(T['seed_usb_plug_versus_seed_lift']['rows'], [('Seed lift mm', 'seed_lift_mm'), ('plug to opening mm', 'plug_to_opening_mm'), ('overlap mm3', 'overlap_mm3')])
    L += ['', '## Pot 1 niche: free radius from the pot axis (mm)', '', T['pot1_free_radius_from_axis']['note'], '']
    L += md_table(T['pot1_free_radius_from_axis']['rows'], [('Z', 'z'), ('V4.2', 'v42_radius'), ('V5', 'v5_radius')])
    L += ['', '## Fingertip approach around the knobs', '', T['knob_finger_access']['assumptions'], '']
    L += md_table(T['knob_finger_access']['rows'], [('pot', 'pot'), ('free arc from Z14 (deg)', 'free_finger_arc_deg_from_z14'), ('from Z18', 'free_finger_arc_deg_from_z18'),
                                                    ('from Z22', 'free_finger_arc_deg_from_z22'), ('knob to fixed body, Z20..25 (mm)', 'min_radial_clearance_knob_to_fixed_body_z20_25')])
    L += ['', '## microSD, vents, CV block grip', '', '```json', json.dumps(dict(microsd=T['microsd'], vents=T['vents'], cv_block_grip=T['cv_block_grip']), indent=1), '```', '',
          '## Thin features in print pose', '',
          'Cross-sections of the print-pose meshes every 0.2 mm, eroded by half the stated width. Every cluster is listed with source XY, installed Z range, layer count and longest length. '
          'One- and two-layer clusters are where a chamfer, lip or cone runs out to an edge; a 0.45 mm cluster over three or more layers would be a single-line wall and fails the check, a 0.85 mm one is reported for review.', '']
    for name, found in T['thin_features'].items():
        for key, clusters in found.items():
            keep = clusters
            L.append(f"- `{name}` {key.replace('_', ' ')} mm: " + ('none' if not keep else '; '.join(f"({c['source_xy'][0]}, {c['source_xy'][1]}) Z {c['z_min']}..{c['z_max']}, {c['layers']} layers, {c['max_length']} mm" for c in keep)))
    L += ['', '## All checks', '']
    for region in dict.fromkeys(r['region'] for r in data['records']):
        L += ['', f'### {region}', '']
        L += md_table([r for r in data['records'] if r['region'] == region],
                      [('status', 'status'), ('kind', 'kind'), ('check', 'check'), ('value', 'value'), ('requirement', lambda r: '' if r['limit'] is None else ('must violate: ' if r['kind'] == 'negative-control' else '') + f"{r['op']} {r['limit']}"),
                       ('unit', 'unit'), ('note', 'note')])
    (ROOT / 'VALIDATION.md').write_text('\n'.join(L) + '\n', encoding='utf8', newline='\n')


# --------------------------------------------------------------------------

def main():
    meshes, P = {}, {}
    for name in MAN['parts']:
        meshes[name], P[name] = load(name)
    check_meshes(meshes)
    check_envelope(P)
    check_cover_3mf(meshes['control-cover-block'])
    check_landmarks(P)
    check_apertures(P)
    check_fastening(P)
    check_coupons(P)
    check_clearances(P)
    check_motions(P)
    check_thin(meshes)
    check_v4_controls(P)
    counts = {}
    for r in RECORDS:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    data = dict(version=MAN['version'], generated_at_utc=datetime.now(timezone.utc).isoformat(), hardware='NOT_MEASURED',
                scope='Nominal digital checks of the exported STLs. No physical fit, print, thermal or connector test has been performed.',
                frame='PCB source frame: X right/MIDI, Y toward player, Z up, Z=0 PCB top',
                manifest_sha256=hashlib.sha256((ROOT / 'manifest.json').read_bytes()).hexdigest(),
                parameters_sha256=hashlib.sha256((ROOT / 'v5-parameters.json').read_bytes()).hexdigest(),
                validator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                contact_noise_threshold_mm3=TOUCH, summary=counts, records=RECORDS, tables=TABLES)
    (ROOT / 'validation.json').write_text(json.dumps(data, indent=1) + '\n', encoding='utf8', newline='\n')
    write_report(data)
    for r in RECORDS:
        if r['status'] not in ('PASS', 'INFO'):
            print(r['status'], '|', r['region'], '|', r['check'], '|', r['value'], r['op'], r['limit'], '|', r['note'][:160])
    print(counts)
    return 0 if counts.get('FAIL', 0) == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
