"""Daisy Desktop V5 "Monolith", parametric prototype (5.0-proto3).

Six printable parts from v5-parameters.json plus the unchanged PCB master data
of ../v4/v4-parameters.json. Nothing here is a measured or accepted fit.

Model frame: PCB source X right (MIDI), Y toward the player, Z up, Z=0 PCB top.
Export reflects Y exactly once into the installed right-handed frame
(+X right, +Y rear, +Z up) and then applies a proper rotation into the print
pose. manifest.json stores the rigid print->installed transform of each STL.

Run:  python hardware/desktop-case/v5/build_v5.py
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import manifold3d as m
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent
V4 = ROOT.parent / 'v4'
sys.path.insert(0, str(V4))
import build_v4_coupons as c  # noqa: E402  shared primitives only, no V4 geometry

P4 = {}
P5 = {}
PARTS = {}
E = 0.05
SEG = 96


def load():
    global P4, P5, E
    P5.update(json.loads((ROOT / 'v5-parameters.json').read_text(encoding='utf8')))
    P4.update(json.loads((ROOT / P5['inherits']['file']).read_text(encoding='utf8')))
    c.P = P4
    E = a('general', 'csg_margin')


def a(group, name): return P4[group][name]['value']
def q(name): return a('case', name)
def b(group, name): return P5[group][name]['value']


box = c.box
cyl = c.cyl
union = c.union


def rect(x0, y0, x1, y1): return m.CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))
def circle(x, y, r): return m.CrossSection.circle(r, SEG).translate((x, y))
def ext(section, z0, z1): return m.Manifold.extrude(section, z1 - z0).translate((0, 0, z0))


def grow(section, d):
    return section.offset(d, m.JoinType.Round, 2.0, SEG)


def opened(section, r):
    """Round convex plan corners only (morphological opening)."""
    return grow(grow(section, -r), r)


def _ccw(points):
    p = [tuple(map(float, t)) for t in points]
    area = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    return p if area > 0 else p[::-1]


def prism_x(yz, x0, x1):
    """Polygon given as (y, z), extruded along X. Proper rotation, no mirror."""
    solid = m.Manifold.extrude(m.CrossSection([_ccw(yz)]), x1 - x0)
    return solid.transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])


def prism_y(xz, y0, y1):
    """Polygon given as (x, z), extruded along Y. Proper rotation, no mirror."""
    solid = m.Manifold.extrude(m.CrossSection([_ccw([(z, x) for x, z in xz])]), y1 - y0)
    return solid.transform([[0, 1, 0, 0], [0, 0, 1, y0], [1, 0, 0, 0]])


def hull(points): return m.Manifold.hull_points([tuple(map(float, p)) for p in points])


def frustum(x0, y0, x1, y1, z0, X0, Y0, X1, Y1, z1):
    """Convex hull of a lower and an upper axis-parallel rectangle."""
    return hull([(x, y, z0) for x in (x0, x1) for y in (y0, y1)] + [(x, y, z1) for x in (X0, X1) for y in (Y0, Y1)])


def chamfered(section, z0, z1, ch):
    """Convex plan section extruded z0..z1 with a 45 degree top chamfer."""
    lo = np.asarray(section.to_polygons()[0])
    hi = np.asarray(section.offset(-ch, m.JoinType.Miter, 4.0).to_polygons()[0])
    return hull([(x, y, z0) for x, y in lo] + [(x, y, z1 - ch) for x, y in lo] + [(x, y, z1) for x, y in hi])


def stepped(section, z0, z1, ch, layer=0.2):
    """Arbitrary plan section with a top chamfer made of print layers."""
    n = max(1, round(ch / layer))
    parts = [ext(section, z0, z1 - ch)]
    for k in range(n):
        parts.append(ext(section.offset(-(k + 0.5) * ch / n, m.JoinType.Miter, 4.0), z1 - ch + k * ch / n - 1e-4, z1 - ch + (k + 1) * ch / n))
    return union(parts)


def hex_z(x, y, z0, z1, af, flat_normal='x'):
    """Hexagonal prism; two flats are perpendicular to the named axis."""
    solid = cyl(0, 0, 0, 2 * af / math.sqrt(3), z1 - z0, 6)  # vertex on +X
    if flat_normal == 'x':
        solid = solid.rotate((0, 0, 30))
    return solid.translate((x, y, z0))


# --------------------------------------------------------------------------
# Datums
# --------------------------------------------------------------------------

def levels():
    bottom = -b('stack', 'pcb_top_above_bottom')
    roof_top = bottom + b('stack', 'case_height')
    deck_top = b('stack', 'deck_top')
    ped = bottom + b('stack', 'floor') + b('fastening', 'pedestal_height')
    assert abs(ped + b('fastening', 'post_body') + a('board', 'thickness')) < 1e-9, 'post stack does not reach the PCB underside'
    return dict(bottom=bottom, floor_top=bottom + b('stack', 'floor'), pcb_bottom=-a('board', 'thickness'),
                split=b('stack', 'split_z'), tray_rim=b('stack', 'split_z') - b('stack', 'seam_gap'),
                deck_bottom=deck_top - b('stack', 'deck_skin'), deck_top=deck_top,
                roof_top=roof_top, roof_inner=roof_top - b('stack', 'roof_skin'),
                lid_bottom=roof_top - b('lid', 'thickness'), mount_pedestal_top=ped,
                support_pedestal_top=-a('board', 'thickness') - b('supports', 'gap_under_pcb') - b('supports', 'post_body'),
                cover_top=b('cover', 'ceiling') + b('cover', 'roof'))


def plan():
    x, y, w, d = q('outer')
    wall = b('body', 'wall')
    r = b('body', 'corner_radius')
    out = grow(rect(x + r, y + r, x + w - r, y + d - r), r)
    inn = out.offset(-wall, m.JoinType.Round, 2.0, SEG)
    bf = b('body', 'band_front_y')
    sx = b('body', 'shoulder_x')
    sy0, sy1 = b('body', 'shoulder_y')
    hx, hy, hw, hd = b('body', 'seed_hood')
    mx, my, mw, md = b('body', 'midi_band')
    rects = dict(band=(x, y, x + w, bf), midi=(mx, my, mx + mw, my + md),
                 shoulder=(x, sy0, sx, sy1), seed=(hx, hy, hx + hw, hy + hd))
    raised = opened(m.CrossSection.batch_boolean([rect(*v) for v in rects.values()], m.OpType.Add), b('body', 'inner_radius')) ^ out
    pieces = {k: rect(*v) ^ raised for k, v in rects.items()}
    mlw = b('body', 'midi_left_wall')
    cav = dict(band=(x + wall, y + wall, x + w - wall, bf - wall),
               midi=(mx + mlw, y + wall, x + w - wall, my + md - wall),
               shoulder=(x + wall, sy0, sx - wall, hy + wall + 1.6),
               seed=(hx + wall, hy + wall, hx + hw - wall, hy + hd - wall))
    cavities = {k: rect(*v) ^ inn for k, v in cav.items()}
    return dict(out=out, inn=inn, rects=rects, raised=raised, pieces=pieces, cavities=cavities, cav=cav)


def cone(extra=0.0, z_from=None, z_to=60.0):
    """Pot 1 niche: cylinder r_low below z_cone, widening to r_top at the roof."""
    lv = levels()
    px, py = a('full_board', 'pots')[0]
    r0 = b('pot1', 'r_low') + extra
    r1 = b('pot1', 'r_top') + extra
    zc = b('pot1', 'z_cone')
    z0 = lv['deck_top'] if z_from is None else z_from
    low = m.Manifold.cylinder(zc - z0, r0, r0, SEG).translate((px, py, z0))
    mid = m.Manifold.cylinder(lv['roof_top'] - zc, r0, r1, SEG).translate((px, py, zc))
    top = m.Manifold.cylinder(z_to - lv['roof_top'], r1, r1, SEG).translate((px, py, lv['roof_top']))
    # the niche never bites into the rear band: its front face stays one plane
    return (low + mid + top) ^ box(px - 60, b('body', 'band_front_y') - extra, z0 - 1, 120, 120, z_to - z0 + 2)


def plate_planes():
    p0, p1 = q('audio_planes_y')[:2]
    return p0, p1, q('rear_plate_step_x'), q('rear_plate_thickness')


def pcb_clearance():
    e = q('pcb_edge_clearance')
    t = a('board', 'thickness')
    return box(-e, -e, -t - e, a('board', 'width') + 2 * e, a('board', 'depth') + 2 * e, t + 2 * e)


def port_cuts():
    """Wall openings shared by tray and shell. J7, headphone, wheel and the
    shared MIDI opening are the V4.2 cuts; Seed USB and microSD are enlarged."""
    x0, y0, w, d = q('outer')
    face = x0 + w
    cuts = []
    for x, plane in zip(q('audio_axis_x'), q('audio_planes_y')):
        end = plane - q('rear_plate_thickness')
        cuts.append(c.y_cyl(x, y0 - E, a('c1', 'axis_z'), q('audio_port_diameter'), end - y0 + E))
    size = q('midi_port_size')
    lo, hi = q('midi_opening_y')
    assert abs(hi - q('wheel_niche')[0]) < 1e-9
    cuts.append(box(q('midi_port_start_x'), lo, q('midi_axis_z') - size / 2, w, hi + E - lo, size))
    _, cy, _ = a('c4', 'j7_center')
    lo, hi = q('usb_j7_window_z')
    cuts.append(box(x0 - E, cy - q('usb_window_y_size') / 2, lo, -x0 + 2 * E, q('usb_window_y_size'), hi - lo))
    (ya, yb), (lo, hi) = b('ports', 'seed_usb_y'), b('ports', 'seed_usb_z')
    cuts.append(box(x0 - E, ya, lo, -x0 + 2 * E, yb - ya, hi - lo))
    sx, sy, sw, sd = b('ports', 'sd_window')
    lo, hi = b('ports', 'sd_window_z')
    cuts.append(box(sx, sy, lo, sw, sd, hi - lo))
    li = b('ports', 'sd_lead_in')
    for edge, sgn in ((sy, -1), (sy + sd, 1)):
        cuts.append(ext(m.CrossSection([_ccw([(x0 - E, edge - sgn * E), (x0 - E, edge + sgn * (li + E)), (x0 + li, edge - sgn * E)])]), lo, hi))
    hx, hy, hw, hd = q('headphone_window')
    lo, hi = q('headphone_window_z')
    cuts.append(box(hx, hy, lo, hw, hd, hi - lo))
    lo, hi = q('wheel_niche')
    zlo, zhi = q('wheel_window_z')
    bw = a('board', 'width')
    cuts.append(box(bw + E, lo, zlo, face - bw, hi - lo, zhi - zlo))
    cuts.append(box(face - q('wall') - E, lo, 0, q('wall') + 2 * E, hi - lo, zhi))
    wedge = m.CrossSection([[(face - q('wall'), lo), (face + E, lo - q('wheel_chamfer')),
                             (face + E, hi + q('wheel_chamfer')), (face - q('wall'), hi)]])
    niche = ext(wedge, zlo, zhi)
    niche -= box(x0 - E, y0 - E, zlo - E, bw - x0 + E, d + 2 * E, -zlo + E)
    cuts.append(niche)
    return union(cuts)


def intake_vents():
    x0 = q('outer')[0]
    w = q('vent_slot_width')
    lo, hi = q('tray_vent_z')
    return union([box(x0 - E, y - w / 2, lo, q('wall') + 2 * E, w, hi - lo) for y in q('tray_vent_y')])


def blocks():
    """Shell corner blocks: plan rectangle grown into the adjacent outer walls."""
    x0, y0, w, d = q('outer')
    wall = b('body', 'wall')
    out = {}
    for name, (bx0, by0, bx1, by1, direction) in b('fastening', 'blocks').items():
        gx0 = bx0 - 1.2 if abs(bx0 - (x0 + wall)) < 1e-6 else bx0
        gx1 = bx1 + 1.2 if abs(bx1 - (x0 + w - wall)) < 1e-6 else bx1
        gy0 = by0 - 1.2 if abs(by0 - (y0 + wall)) < 1e-6 else by0
        gy1 = by1 + 1.2 if abs(by1 - (y0 + d - wall)) < 1e-6 else by1
        out[name] = dict(core=(bx0, by0, bx1, by1), grown=(gx0, gy0, gx1, gy1), direction=direction)
    return out


def mounts(): return dict(zip(['H1', 'H2', 'H3', 'H4'], a('full_board', 'mounts')))


def nut_cavity(direction, length):
    """Captive nut pocket with its entry slot, axis at the origin.

    Cross-section: 5.7 wide between vertical walls, closed by a 45 degree gable
    (rise = half width minus half the ridge flat), so the as-installed print
    pose needs no support in it.
    Over the nut footprint the walls are `trap` taller than in the slot: with
    the shell upside down the nut drops into that well and cannot slide back.
    """
    f = b('fastening', 'flange')
    naf = b('fastening', 'nut_af') + b('fastening', 'nut_clearance')
    nh = b('fastening', 'nut_pocket_height')
    roof, trap = b('fastening', 'nut_roof'), b('fastening', 'nut_trap')

    def gable(wall_top, y0, y1):
        ridge = [(0.0, wall_top + roof['rise'])] if roof['flat'] <= 0 else [(roof['flat'] / 2, wall_top + roof['rise']), (-roof['flat'] / 2, wall_top + roof['rise'])]
        return prism_y([(-naf / 2, f), (naf / 2, f), (naf / 2, wall_top), *ridge, (-naf / 2, wall_top)], y0, y1)

    corner = naf / math.sqrt(3)                                  # pocket hexagon, vertices on the slot axis
    well = gable(f + nh + trap['depth'], -corner - E, corner / 2 + trap['extent']) ^ hex_z(0, 0, f - E, 40.0, naf, 'x')
    solid = well + gable(f + nh, 0.0, length)
    assert abs(naf - roof['flat'] - 2 * roof['rise']) < 1e-9, 'nut_roof must be a 45 degree gable'
    clear = f + nh + trap['depth'] + (naf - b('fastening', 'stud_relief_diameter')) / 2
    assert abs(clear - b('fastening', 'stud_relief_top')) < 1e-9, clear
    return solid.rotate((0, 0, {'+y': 0.0, '+x': -90.0, '-x': 90.0}[direction]))


def j7_guide():
    """V4 J7 guide restored (D15): the pad positions, lower edges and gaps are the
    V4 values; only the carrier is new: a block on the left wall above the J7
    window that starts at the V4 deck underside and runs up into the shoulder
    roof, so that no roof area above it is left without support. Returns
    (pads, carrier)."""
    z0 = b('ports', 'j7_guide')['underside']
    x0 = q('outer')[0]
    wall = b('body', 'wall')
    cx, cy, cz = a('c4', 'j7_center')
    sx, sy, sz = a('c4', 'j7_shell')
    gap = q('usb_gap')
    top = cz + sz / 2
    pads = []
    xa, xb = q('usb_top_pad_x')
    pads.append(box(xa, cy - q('usb_top_pad_width') / 2, top + gap, xb - xa, q('usb_top_pad_width'), z0 + E - top - gap))
    bottom = q('usb_lower_stop_z')
    th = q('usb_stop_thickness')
    side_w = max(sy, q('usb_j7_keepout_width'))
    side_t = q('usb_j7_side_stop_width')
    for sign in (-1, 1):
        yy = cy + sign * (sy / 2 - q('usb_corner_inset')) - q('usb_stop_width') / 2
        pads.append(box(cx + sx / 2 + gap, yy, bottom, th, q('usb_stop_width'), z0 + E - bottom))
        yy = cy + side_w / 2 + gap if sign > 0 else cy - side_w / 2 - gap - side_t
        pads.append(box(cx - sx / 2 + a('c4', 'shoulder_x_offset'), yy, bottom, th, side_t, z0 + E - bottom))
    ya, yb = cy - side_w / 2 - gap - side_t, cy + side_w / 2 + gap + side_t
    xw = x0 + wall - 0.3
    xe = cx + sx / 2 + gap + th
    carrier = box(xw, ya, z0, xe - xw, yb - ya, levels()['roof_inner'] + E - z0)
    return union(pads), carrier


def lid_vent_slots():
    lv = levels()
    px, py = a('full_board', 'pots')[0]
    w = b('lid', 'vent_width')
    ya, yb = b('lid', 'vent_y')
    keep = b('pot1', 'r_top') + b('pot1', 'wall') + 2.0
    slots = []
    for vx in b('lid', 'vent_x'):
        y = ya
        dx = px - (vx + w / 2)
        if abs(dx) < keep:
            y = max(ya, py + math.sqrt(keep ** 2 - dx ** 2))
        y = math.ceil(y * 2) / 2
        if yb - y >= 5.0:
            slots.append((vx - w / 2, y, w, yb - y))
    return slots, lv


# --------------------------------------------------------------------------
# Upper shell ("carrier")
# --------------------------------------------------------------------------

def shell():
    lv = levels()
    S = plan()
    wall = b('body', 'wall')
    ch = b('body', 'top_chamfer')
    x0, y0, w, d = q('outer')
    x1 = x0 + w
    zt, zi, db, dt = lv['roof_top'], lv['roof_inner'], lv['deck_bottom'], lv['deck_top']

    s = ext(S['out'], lv['split'], dt) - ext(S['inn'], lv['split'] - E, db)
    solids = {k: chamfered(sec, db, zt, ch) for k, sec in S['pieces'].items()}
    # overlap shoulder and hood so that the two chamfers cannot leave a groove
    sr = S['rects']['shoulder']
    solids['shoulder'] = chamfered(rect(sr[0], sr[1], sr[2], sr[3] + 4.0) ^ S['raised'], db, zt, ch)
    s += union(solids.values())
    s -= union([ext(sec, lv['split'] - E, zi) for sec in S['cavities'].values()])

    # --- CV pocket: deck floor, two partitions, pocket open to front and rear
    pxl, pxr = b('cv', 'pocket_x')
    tl, tr = b('cv', 'partition')
    bf = b('body', 'band_front_y')
    s += box(pxl - tl, y0 + wall - E, db, pxr + tr - pxl + tl, bf - wall - y0 - wall + 2 * E, dt - db)
    s += (box(pxl - tl, y0, db, tl, bf - y0, zt - db) + box(pxr, y0, db, tr, bf - y0, zt - db)) ^ solids['band']
    s -= box(pxl, y0 - 1, dt, pxr - pxl, bf - y0 + 2, 40)
    g = b('cv', 'guide')
    proud, gtop, fl, fh = g['proud'], g['top'], g['flare'], g['flare_height']
    for xf, sgn, gy0, gy1 in [(xf, sgn, *gy) for xf, sgn in ((pxl, 1), (pxr, -1)) for gy in g['ys']]:
        xa, xb = sorted((xf - sgn * 0.3, xf + sgn * proud))
        s += box(xa, gy0, dt - E, xb - xa, gy1 - gy0, gtop - 1.0 - dt + E)
        s += hull(                                                                     # lead-in
            [(xf - sgn * 0.3, yy, gtop - 1.0) for yy in (gy0, gy1)] + [(xf + sgn * proud, yy, gtop - 1.0) for yy in (gy0, gy1)] +
            [(xf - sgn * 0.3, yy, gtop) for yy in (gy0 + 0.6, gy1 - 0.6)] + [(xf + sgn * (proud - 0.6), yy, gtop) for yy in (gy0 + 0.6, gy1 - 0.6)])
        # localized taper: the last flare_height of insertion takes up the play
        s += hull([(xf - sgn * 0.3, yy, dt - E) for yy in (gy0 - fl, gy1 + fl)] + [(xf + sgn * (proud + fl), yy, dt - E) for yy in (gy0 - fl, gy1 + fl)] +
                  [(xf - sgn * 0.3, yy, dt + fh) for yy in (gy0, gy1)] + [(xf + sgn * proud, yy, dt + fh) for yy in (gy0, gy1)])

    # --- Four corner blocks: clamped flange, captive nut, stud relief
    f = b('fastening', 'flange')
    naf = b('fastening', 'nut_af') + b('fastening', 'nut_clearance')
    nh = b('fastening', 'nut_pocket_height')
    B = blocks()
    for name, blk in B.items():
        gx0, gy0b, gx1, gy1b = blk['grown']
        rear = blk['core'][1] < 0                                # H1, H3 stand free under the rear band
        s += ext(rect(gx0, gy0b, gx1, gy1b) ^ S['out'], lv['split'], b('fastening', 'block_top_rear' if rear else 'block_top'))

    # --- Rear panel capture: corner cheeks, rear buttress ribs, roof groove
    p0, p1, step, pt = plate_planes()
    gap = b('plate', 'gap')
    xa, xb = b('plate', 'x')
    rear_face = min(p0, p1) - pt - gap
    front_face = max(p0, p1) + gap
    back = y0 + wall - 0.6
    ribs = [(lo, hi, zi + E) for lo, hi in b('plate', 'ribs_x')]
    ribs += [(pxl - tl, pxl, db + E), (pxr, pxr + tr, db + E)]              # partition buttresses under the deck
    ribs += [(B['H1']['core'][2] - 2.5, B['H1']['core'][2], zi + E), (B['H3']['core'][0], B['H3']['core'][0] + 2.5, zi + E)]
    rib_solids = [box(lo, back, lv['split'], hi - lo, rear_face - back, top - lv['split']) for lo, hi, top in ribs]
    relief = prism_x([(-0.6, lv['split'] - E), (rear_face + E, lv['split'] - E), (rear_face + E, rear_face + 0.6 + E)], x0, x1)
    s += union(rib_solids) - relief
    for lo, hi in ((B['H1']['core'][2] - 2.5, B['H1']['core'][2]), (B['H3']['core'][0], B['H3']['core'][0] + 2.5)):
        s += box(lo, front_face, lv['split'], hi - lo, 3.0, zi + E - lv['split'])  # front cheek on the block
    gs = b('plate', 'gusset')
    for lo, hi in b('plate', 'ribs_x'):                       # front fins: insertion load path into the roof
        s += prism_x([(front_face, lv['split']), (front_face + gs['foot'], lv['split']), (front_face + gs['depth'], zi + E), (front_face, zi + E)], lo, hi)
    top = b('plate', 'top')
    nx0, nx1 = b('plate', 'neck_x')
    slot_y = (rear_face, front_face - rear_face)
    z0 = lv['split'] - E                                       # slot ends keep a 1.2 mm wall to the nut pockets
    s -= box(xa - 0.25, slot_y[0], z0, B['H1']['core'][2] + E - xa + 0.25, slot_y[1], top + gap - z0)
    s -= box(B['H3']['core'][0] - E, slot_y[0], z0, xb + 0.25 - B['H3']['core'][0] + E, slot_y[1], top + gap - z0)
    s -= box(xa - 0.5, slot_y[0], zi - E, nx0 + 0.3 - xa + 0.5, slot_y[1], top + gap - zi + E)
    s -= box(nx1 - 0.3, slot_y[0], zi - E, xb + 0.5 - nx1 + 0.3, slot_y[1], top + gap - zi + E)

    for name, blk in B.items():
        mx, my = mounts()[name]
        direction = blk['direction']
        bx0, by0, bx1, by1 = blk['core']
        s -= c.hole_z(mx, my, lv['split'], f, b('fastening', 'hole'))
        length = {'+y': by1 - my, '+x': bx1 - mx, '-x': mx - bx0}[direction] + E
        s -= nut_cavity(direction, length).translate((mx, my, 0))

    # --- Seed bay: roof opening, walls lowered to the lid underside, rear lip,
    #     two bayonet slots, detent ridge
    lb = lv['lid_bottom']
    hx, hy, hw, hd = b('body', 'seed_hood')
    cx0, cy0, cx1, cy1 = S['cav']['seed']
    ry = b('lid', 'rear_y')
    lip = b('lid', 'lip')
    s -= box(cx0, cy0, zi - 0.1, cx1 - cx0, cy1 - cy0, 40)
    s -= box(cx0, ry, zi - 0.1, S['cav']['shoulder'][2] - cx0, cy0 - ry + E, 40)
    s -= box(hx - 1, ry, lb, hw + 2, hy + hd - ry + 1, 40)
    lipz = zt - lip
    s += prism_x([(ry - E, lipz), (ry - E, zt), (ry + lip, zt)], hx, hx + hw) ^ (solids['seed'] + solids['shoulder'])
    t = b('lid', 'tab')
    (ty0, ty1), tooth, (tz0, tz1) = t['y'], t['tooth'], t['z']
    stroke = b('lid', 'stroke')
    lg = b('lid', 'gap')
    zs0 = tz0 - 0.3
    for xw, sgn in ((cx0, -1), (cx1, 1)):                    # wall inner face, outward direction
        xo = xw + sgn * (tooth + 0.0)
        lo, hi = sorted((xw - sgn * E, xo))
        s -= box(lo, ty0 + stroke - lg, zs0, hi - lo, ty1 - ty0 + 2 * lg, lb - zs0 + E)        # vertical entry leg
        prof = lambda dz: [(xw - sgn * E, zs0), (xo, zs0), (xo, tz1 - tooth + 0.2 + dz), (xw - sgn * E, tz1 + 0.2 + dz + E)]
        s -= prism_y(prof(0.2), ty0 + 1.5, ty0 + stroke)                                         # running part
        s -= prism_y(prof(-0.05), ty0 - lg, ty0 + 1.5 + E)                                       # tapered closed end
    dn = b('lid', 'detent')
    fy = hy + hd - wall
    s += prism_x([(fy + dn['ridge_y'][0], lb - E), (fy + dn['ridge_y'][1], lb - E), (fy + dn['ridge_top_y'][1], lb + dn['height']), (fy + dn['ridge_top_y'][0], lb + dn['height'])], *dn['x'])

    # --- Pot 1 niche: cylindrical corner wall, then the conical cut
    px, py = a('full_board', 'pots')[0]
    s += cyl(px, py, db, 2 * (b('pot1', 'r_low') + b('pot1', 'wall')), b('pot1', 'z_cone') - db) ^ box(hx, hy, db, hw, hd, 30)
    s -= cone()

    # --- J7 guide (D15): V4 pads under a block that hangs from wall and shoulder roof
    jp, jc = j7_guide()
    s += jp + jc

    # --- Deck apertures, unchanged V4 control geometry
    for x, y in a('full_board', 'keys'):
        k = q('cap_hole')
        s -= box(x - k / 2, y - k / 2, db - E, k, k, dt - db + 2 * E)
    for x, y in a('full_board', 'leds'):
        s -= c.hole_z(x, y, db, dt, q('led_hole'))
    for x, y in a('full_board', 'pots'):
        s -= c.hole_z(x, y, db, dt, q('pot_hole'))
        pw, pd, ptop = q('pot_pocket')
        s -= box(x - pw / 2, y - pd / 2, db - E, pw, pd, ptop - db + E)
    jw, jd = q('jack_body_pocket')
    for x, y in a('full_board', 'jacks'):
        s -= box(x - jw / 2, y + q('jack_body_offset_y') - E, db - E, jw, jd, dt - db + 2 * E)
    for y in sorted({xy[1] for xy in a('full_board', 'jacks')}):
        xl, xr = sorted(xy[0] for xy in a('full_board', 'jacks') if xy[1] == y)[-2:]
        s -= box(xl, y + q('jack_body_offset_y') - E, db - E, xr - xl, jd, dt - db + 2 * E)
    for x, y in a('full_board', 'toggles'):
        tw, td, th = q('toggle_body')
        s -= box(x - tw / 2 - E, y - td / 2 - E, db - E, tw + 2 * E, td + 2 * E, th + q('underside_component_gap') - db + E)
        s -= c.hole_z(x, y, db, dt, q('toggle_lower_hole'))
    gapc = q('underside_component_gap')
    for comp in P4['modeled_component_boxes']['value']:
        if comp['ref'] in ('J7', 'MICRO_SD7'):
            continue
        x, y, z, cw, cd, chh = comp['xyzwhd']
        if z + chh + gapc > db:
            ex = b('body', 'relief_extra').get(comp['ref'], [0, 0, 0, 0])
            s -= box(x - gapc - ex[0], y - gapc - ex[1], db - E, cw + 2 * gapc + ex[0] + ex[2], cd + 2 * gapc + ex[1] + ex[3], z + chh + gapc - db + E)

    # --- Locating rib for the optional control cover (front edge of the deck)
    for lo, hi in COVER_RIB_X:
        yr = y0 + d - b('cover', 'wall') - b('cover', 'gap') - 1.5
        s += hull([(x, y, dt - E) for x in (lo, hi) for y in (yr - 0.2, yr + 1.7)] + [(x, y, dt + 1.6) for x in (lo + 0.3, hi - 0.3) for y in (yr, yr + 1.5)])

    s = s - port_cuts() - pcb_clearance() - intake_vents()
    # The only intended shell/PCB contact: four annular pads on the plated mount pads
    for mx, my in a('full_board', 'mounts'):
        s += cyl(mx, my, lv['split'], b('fastening', 'contact_pad_diameter'), q('pcb_edge_clearance') + E) - c.hole_z(mx, my, lv['split'] - E, 1.0, b('fastening', 'hole'))
    return s


COVER_RIB_X = [(70.0, 90.0), (130.0, 150.0)]


# --------------------------------------------------------------------------
# Tray
# --------------------------------------------------------------------------

def tray():
    lv = levels()
    S = plan()
    wall = b('body', 'wall')
    x0, y0, w, d = q('outer')
    zb, ft, rim = lv['bottom'], lv['floor_top'], lv['tray_rim']
    t = ext(S['out'], zb, rim) - ext(S['inn'], ft, rim + E)
    r = b('body', 'corner_radius') + wall
    for yy in q('floor_rib_y'):
        t += box(r, yy, ft - E, a('board', 'width') - 2 * r, wall, q('floor_rib_height') + E)
    pd = b('fastening', 'pedestal_diameter')
    for mx, my in a('full_board', 'mounts'):
        foot = m.Manifold.cylinder(lv['mount_pedestal_top'] - ft + E, b('fastening', 'pedestal_base_diameter') / 2, pd / 2, SEG).translate((mx, my, ft - E))
        t += foot ^ ext(S['out'], zb, 0)
    for sx, sy in b('supports', 'xy'):
        t += cyl(sx, sy, ft - E, b('supports', 'pedestal_diameter'), lv['support_pedestal_top'] - ft + E)
    for sx, sy in b('supports', 'xy'):                           # the floor rib must not stand proud of the support seat
        t -= cyl(sx, sy, lv['support_pedestal_top'], b('supports', 'pedestal_diameter') + 1.0, 6.0)
    # wheel niche: robust lip instead of the 0.45 mm V4 residue
    lo, hi = q('wheel_niche')
    bt = b('ports', 'wheel_buttress')
    bz = b('ports', 'wheel_buttress_top')
    t += box(x0 + w - wall - bt, lo, ft - E, bt + E, hi - lo, bz - ft + E)
    # V4 left a 0.4 mm wall skin under the PCB edge between the window sill and the PCB clearance: remove it
    skin = box(x0 + w - wall - bt - E, lo, bz, a('board', 'width') - (x0 + w - wall - bt) + 2 * E, hi - lo, 0.0 - bz)
    # locating tongue on the front and rear walls
    tg = b('tray', 'tongue')
    tt, th, tgap = tg['thickness'], tg['height'], tg['gap']
    for key, yi, sgn in (('rear', y0 + wall, 1), ('front', y0 + d - wall, -1)):
        ya, yb = yi + sgn * tgap, yi + sgn * (tgap + tt)
        for lo, hi in tg[key]:
            t += prism_x([(yi - sgn * E, rim - 2.7 - tgap - tt), (yi - sgn * E, rim), (yb, rim), (yb, rim - 2.7)], lo, hi)
            t += prism_x([(ya, rim - E), (ya, th - 0.4), (ya + sgn * 0.4, th), (yb - sgn * 0.4, th), (yb, th - 0.4), (yb, rim - E)], lo, hi)
    hole = b('fastening', 'hole')
    for mx, my in a('full_board', 'mounts'):
        t -= c.hole_z(mx, my, zb, lv['mount_pedestal_top'], hole)
        t -= cyl(mx, my, zb - E, b('fastening', 'recess_diameter'), b('fastening', 'recess_depth') + E)
    seat = lv['support_pedestal_top'] - b('supports', 'post_stud') + b('supports', 'nut_height')
    for sx, sy in b('supports', 'xy'):
        t -= c.hole_z(sx, sy, zb, lv['support_pedestal_top'], hole)
        t -= hex_z(sx, sy, zb - E, seat, b('fastening', 'nut_af') + b('fastening', 'nut_clearance'))
    return t - port_cuts() - pcb_clearance() - skin


# --------------------------------------------------------------------------
# Covers and rear panel
# --------------------------------------------------------------------------

def seed_lid():
    lv = levels()
    S = plan()
    ch = b('body', 'top_chamfer')
    zt, lb = lv['roof_top'], lv['lid_bottom']
    hx, hy, hw, hd = b('body', 'seed_hood')
    cx0, cy0, cx1, cy1 = S['cav']['seed']
    ry, lip, lg = b('lid', 'rear_y'), b('lid', 'lip'), b('lid', 'gap')
    body = chamfered(S['pieces']['seed'], lb - 1, zt, ch)
    lid = body ^ box(hx - 1, ry + lg, lb, hw + 2, hd + 5, zt - lb + 1)
    lid -= prism_x([(ry + lg - E, zt - lip - 0.1), (ry + lg + lip + 0.1, zt + E), (ry + lg - E, zt + E)], hx - 1, hx + hw + 1)
    # conical skirt of the pot 1 niche, inside the bay only
    zc = b('pot1', 'z_cone') + 0.4
    skirt = (cone(b('pot1', 'wall'), z_from=zc - 1) - cone(0, z_from=zc - 2)) ^ box(cx0 + 10, cy0 + lg, zc, cx1 - lg - cx0 - 10, 20, lb + E - zc)
    lid += skirt
    lid -= cone(0, z_from=zc - 2)
    # bayonet tabs
    t = b('lid', 'tab')
    (ty0, ty1), tk, tooth, (tz0, tz1) = t['y'], t['thickness'], t['tooth'], t['z']
    for xw, sgn in ((cx0, -1), (cx1, 1)):
        xi = xw - sgn * lg                                    # tab face next to the wall
        lo, hi = sorted((xi, xi - sgn * tk))
        lid += box(lo, ty0, tz0, hi - lo, ty1 - ty0, lb + E - tz0)
        lid += prism_y([(xi - sgn * E, tz0), (xi + sgn * tooth, tz0), (xi + sgn * tooth, tz1 - tooth), (xi - sgn * E, tz1 + E)], ty0, ty1)
    slots, _ = lid_vent_slots()
    lid -= union([box(x, y, lb - E, w, dd, zt - lb + 2 * E) for x, y, w, dd in slots])
    fy = hy + hd - b('body', 'wall')
    dn = b('lid', 'detent')
    lid -= box(dn['x'][0] - 0.3, fy + dn['groove_y'][0], lb - E, dn['x'][1] - dn['x'][0] + 0.6, dn['groove_y'][1] - dn['groove_y'][0], dn['groove_depth'] + E)
    return lid


def cv_block():
    lv = levels()
    S = plan()
    ch = b('body', 'top_chamfer')
    x0, y0, w, d = q('outer')
    zt, zi, dt = lv['roof_top'], lv['roof_inner'], lv['deck_top']
    pxl, pxr = b('cv', 'pocket_x')
    g = b('cv', 'block_gap')
    ws, wf = b('cv', 'block_wall')
    bf = b('body', 'band_front_y')
    xa, xb = pxl + g, pxr - g
    band = chamfered(S['pieces']['band'], dt - 1, zt, ch)
    blk = band ^ box(xa, y0 - 1, dt, xb - xa, bf - y0 + 2, 40)
    blk -= box(xa + ws, y0 + wf, dt - E, xb - xa - 2 * ws, bf - y0 - 2 * wf, zi - dt + E)
    gd = b('cv', 'guide')
    proud, gtop, extra = gd['proud'], gd['top'], gd['groove_extra']
    depth = proud + extra
    for xf, sgn, gy0, gy1 in [(xf, sgn, *gy) for xf, sgn in ((xa, 1), (xb, -1)) for gy in gd['ys']]:
        lo, hi = sorted((xf + sgn * (ws - E), xf + sgn * (ws + depth)))
        blk += box(lo, gy0 - extra - ws, dt, hi - lo, gy1 - gy0 + 2 * (extra + ws), zi - dt + E)
        lo, hi = sorted((xf - sgn * E, xf + sgn * (depth - g)))
        blk -= box(lo, gy0 - extra, dt - E, hi - lo, gy1 - gy0 + 2 * extra, gtop + 0.6 - dt + E)
    blk = blk ^ band                                             # bosses never leave the band envelope
    jw, jd, _ = q('jack_body')
    keep = 0.75
    relief = [box(x - jw / 2 - keep, y + q('jack_body_offset_y') - keep, dt - E, jw + 2 * keep, jd + 2 * keep, gd['body_relief'] + E) for x, y in a('full_board', 'jacks')]
    return blk - union(relief)


def rear_plate():
    p0, p1, step, pt = plate_planes()
    xa, xb = b('plate', 'x')
    bot, top = b('plate', 'bottom'), b('plate', 'top')
    nx0, nx1 = b('plate', 'neck_x')
    pl = box(xa, p0 - pt, bot, step - xa, pt, top - bot) + box(step, p1 - pt, bot, xb - step, pt, top - bot)
    pl -= box(nx0, p0 - pt - 1, b('plate', 'neck_top'), nx1 - nx0, pt + 2, 40)
    for y in (p0 - pt, p1):                                   # lead-in on both top edges
        s = 1 if y < p0 else -1
        pl -= prism_x([(y - s * E, top - 0.5), (y + s * 0.5, top + E), (y - s * E, top + E)], xa - 1, xb + 1)
    for x, plane in zip(q('audio_axis_x'), q('audio_planes_y')):
        pl -= c.y_cyl(x, plane - pt - E, a('c1', 'axis_z'), a('c1', 'hole'), pt + 2 * E)
    return pl


def daisy(cx, cy, diameter, petals):
    """Explicit PLACEHOLDER flower. Not an Electro-Smith or project logo."""
    ro = diameter / 2
    rc = ro * 0.26
    length = ro - rc * 0.55
    width = 2 * math.pi * (rc + length * 0.55) / petals * 0.78
    shapes = [circle(cx, cy, rc)]
    for k in range(petals):
        ang = 2 * math.pi * k / petals
        pts = []
        for i in range(48):
            th = 2 * math.pi * i / 48
            u = rc * 0.55 + length / 2 + length / 2 * math.cos(th)
            v = width / 2 * math.sin(th)
            pts.append((cx + u * math.cos(ang) - v * math.sin(ang), cy + u * math.sin(ang) + v * math.cos(ang)))
        shapes.append(m.CrossSection([pts]))
    ring = circle(cx, cy, rc * 0.62)
    return m.CrossSection.batch_boolean(shapes, m.OpType.Add) - (circle(cx, cy, rc * 0.80) - ring)


def cover_plan():
    S = plan()
    px, py = a('full_board', 'pots')[0]
    hood = rect(*S['rects']['seed'])
    deck = S['out'] - m.CrossSection.batch_boolean([rect(*v) for v in S['rects'].values()], m.OpType.Add)
    open_top = deck + (circle(px, py, b('pot1', 'r_top')) ^ hood)
    outline = grow(open_top, b('cover', 'overlap')) ^ S['out']
    return S, deck, outline


def control_cover():
    """CONDITIONAL RAISED cover: see cover.status in the parameters."""
    lv = levels()
    S, deck, G = cover_plan()
    wall, gap = b('cover', 'wall'), b('cover', 'gap')
    zt, dt = lv['roof_top'], lv['deck_top']
    ceil, top = b('cover', 'ceiling'), lv['cover_top']
    ring = G - G.offset(-wall, m.JoinType.Miter, 4.0)
    cover = stepped(G, ceil, top, b('body', 'top_chamfer'))
    cover += ext(ring, zt, ceil + E)                                     # rim resting on the fixed 40 mm frame
    skirt = ring ^ deck.offset(-gap, m.JoinType.Miter, 4.0)
    cover += ext(skirt, dt + 0.2, zt + E)                                # front skirt, 0.2 above the deck
    # never load the removable parts: 0.3 relief above CV block and Seed lid
    pxl, pxr = b('cv', 'pocket_x')
    x0, y0, w, d = q('outer')
    hx, hy, hw, hd = b('body', 'seed_hood')
    cover -= box(pxl - 0.5, y0, zt - E, pxr - pxl + 1.0, b('body', 'band_front_y') - y0 + 0.5, 0.3 + E)
    cover -= box(hx - 1, b('lid', 'rear_y') - 0.5, zt - E, hw + 1.5, hy + hd - b('lid', 'rear_y') + 1.0, 0.3 + E)
    # channel straddling the deck rib: Y and X location, tapered rib = anti-rattle
    yr = y0 + d - wall - gap - 1.5
    for lo, hi in COVER_RIB_X:
        cover += box(lo - 2.3, yr - gap - wall, dt + 0.2, hi - lo + 4.6, y0 + d - wall - (yr - gap - wall) + E, 3.0)
        cover -= box(lo - gap, yr - gap, dt, hi - lo + 2 * gap, 1.5 + 2 * gap, 1.9 + 0.2)
    lg = b('cover', 'logo')
    cx, cy = cover_logo_center(G)
    cover += ext(daisy(cx, cy, lg['diameter'], lg['petals']), top - E, top + lg['relief'])
    return cover


def cover_logo_center(G=None):
    """Centre of the uninterrupted control field: pots and both key rows."""
    pots = a('full_board', 'pots')
    keys = a('full_board', 'keys')
    xs = [p[0] for p in pots + keys]
    ys = [p[1] for p in pots + keys]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


# --------------------------------------------------------------------------
# Simplified reference envelopes (NOT FOR PRINT, not exact CAD)
# --------------------------------------------------------------------------

def seed_envelope(lift=0.0):
    return union([box(*v['xyzwhd']) for v in P4['seed_model_boxes']['value']]).translate((0, 0, lift))


def board_envelope():
    bw, bd, bt = a('board', 'width'), a('board', 'depth'), a('board', 'thickness')
    solid = box(0, 0, -bt, bw, bd, bt)
    for mx, my in a('full_board', 'mounts'):
        solid -= c.hole_z(mx, my, -bt, 0, a('board', 'mount_hole'))
    return solid


def smd_envelope():
    return union([box(*v['xyzwhd']) for v in P4['modeled_component_boxes']['value']])


def tht_envelopes():
    """Nominal through-hole part envelopes from the V4 parameter set."""
    out = {}
    pw, pd, ph = q('pot_body')
    out['pots'] = union([box(x - pw / 2, y - pd / 2, 0, pw, pd, ph) + cyl(x, y, ph - E, q('pot_shaft_diameter'), q('pot_shaft_top') - ph + E)
                         for x, y in a('full_board', 'pots')])
    kw, kd, kh = a('c2', 'switch_housing_box')
    cap = a('c2', 'square_cap')
    out['keys'] = union([box(x - kw / 2, y - kd / 2, 0, kw, kd, kh) + box(x - cap / 2, y - cap / 2, kh - E, cap, cap, a('c2', 'cap_top') - kh + E)
                         for x, y in a('full_board', 'keys')])
    tw, td, th = q('toggle_body')
    bush, tip = q('toggle_bushing_top'), q('toggle_bushing_top') + q('toggle_lever_length')
    sway = q('toggle_lever_length') * math.sin(math.radians(q('toggle_lean_degrees')))
    r = q('toggle_lever_diameter') / 2
    togg = []
    for x, y in a('full_board', 'toggles'):
        ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
        lever = hull([(px, py, bush) for px, py in ring] + [(px, py + s, tip) for px, py in ring for s in (-sway, sway)])
        togg.append(box(x - tw / 2, y - td / 2, 0, tw, td, th) + cyl(x, y, th - E, 5.0, bush - th + E) + lever)
    out['toggles'] = union(togg)
    jw, jd, jh = q('jack_body')
    out['cv_jacks'] = union([box(x - jw / 2, y + q('jack_body_offset_y'), 0, jw, jd, jh) + cyl(x, y, jh - E, 6.0, q('jack_thread_top') - jh + E)
                             for x, y in a('full_board', 'jacks')])
    aw, ad, ah = q('audio_body')
    pt = q('rear_plate_thickness')
    aud = []
    for x, plane in zip(q('audio_axis_x'), q('audio_planes_y')):
        aud.append(box(x - aw / 2, plane, 0, aw, ad, ah))
        aud.append(c.y_cyl(x, plane - pt - q('audio_nut_thickness') - 1.0, a('c1', 'axis_z'), q('audio_ferrule_diameter'), pt + q('audio_nut_thickness') + 1.0 + E))
    out['audio_jacks'] = union(aud)
    mx, mw, md, mh = q('midi_body')
    out['midi'] = union([box(mx, y - md / 2, 0, mw, md, mh) for y in q('midi_axes_y')])
    wx, wy = a('c3', 'wheel_center')
    hx, hy, hz, hw, hd, hh = a('c3', 'headphone_body')
    out['wheel_headphone'] = cyl(wx, wy, a('c3', 'wheel_z_bottom'), 2 * a('c3', 'wheel_radius'), a('c3', 'wheel_thickness')) + box(hx, hy, hz, hw, hd, hh)
    return out


def fastener_envelopes():
    lv = levels()
    f = b('fastening', 'flange')
    out = []
    for name, (mx, my) in mounts().items():
        out.append(hex_z(mx, my, lv['mount_pedestal_top'], lv['pcb_bottom'], b('fastening', 'post_af')))
        out.append(cyl(mx, my, lv['pcb_bottom'] - E, 3.0, b('fastening', 'post_stud') + E))
        flat = 'y' if b('fastening', 'blocks')[name][4].endswith('x') else 'x'
        out.append(hex_z(mx, my, f + 0.1, f + 0.1 + b('fastening', 'nut_height'), b('fastening', 'nut_af'), flat))
        zr = lv['bottom'] + b('fastening', 'recess_depth')
        out.append(cyl(mx, my, zr - b('fastening', 'screw_head_height'), b('fastening', 'screw_head_diameter'), b('fastening', 'screw_head_height')))
        out.append(cyl(mx, my, zr - E, 3.0, b('fastening', 'screw_length') + E))
    metal = union(out)
    out = []
    for sx, sy in b('supports', 'xy'):
        top = lv['support_pedestal_top']
        out.append(hex_z(sx, sy, top, top + b('supports', 'post_body'), b('fastening', 'post_af')))
        out.append(cyl(sx, sy, top - b('supports', 'post_stud'), 3.0, b('supports', 'post_stud') + E))
        out.append(hex_z(sx, sy, top - b('supports', 'post_stud'), top - b('supports', 'post_stud') + b('supports', 'nut_height'), b('fastening', 'nut_af')))
    return metal, union(out)


def knob_envelopes():
    k = b('cover', 'knob')
    return union([cyl(x, y, k['bottom'], k['diameter'], k['top'] - k['bottom']) for x, y in a('full_board', 'pots')])


def plug_envelopes():
    """Representative plug bodies; every size is ASSUMED_NOT_MEASURED or a V4 nominal."""
    x0, y0, w, d = q('outer')
    out = {}
    pt = q('rear_plate_thickness')
    out['audio'] = union([c.y_cyl(x, y0 - q('audio_plug_length'), a('c1', 'axis_z'), q('audio_plug_diameter'), q('audio_plug_length') + plane - pt - y0 - 3.5)
                          for x, plane in zip(q('audio_axis_x'), q('audio_planes_y'))])
    e = b('envelopes', 'eurorack_plug')
    out['cv'] = union([cyl(x, y, q('jack_thread_top'), e['diameter'], e['length']) for x, y in a('full_board', 'jacks')])
    u = b('envelopes', 'usb_plug')
    _, jy, jz = a('c4', 'j7_center')
    _, sy, sz = a('c4', 'seed_center')
    sz += a('c4', 'seed_pcb_top')
    out['usb_j7'] = box(x0 - u['length'], jy - u['width'] / 2, jz - u['height'] / 2, u['length'] - x0, u['width'], u['height'])
    out['usb_seed'] = box(x0 - u['length'], sy - u['width'] / 2, sz - u['height'] / 2, u['length'] - x0, u['width'], u['height'])
    hx, hy, hz = a('c3', 'headphone_axis')
    out['headphone'] = c.y_cyl(hx, hy + 1.0, hz, a('c3', 'headphone_diameter'), a('c3', 'headphone_length') + 12)
    out['midi'] = union([c.x_cyl(q('midi_face_x'), y, q('midi_axis_z'), a('c3', 'midi_diameter'), a('c3', 'midi_length')) for y in q('midi_axes_y')])
    return out


def references():
    metal, nylon = fastener_envelopes()
    tht = tht_envelopes()
    plug = plug_envelopes()
    return {'pcb-board': board_envelope(), 'pcb-smd-boxes': smd_envelope(), 'pcb-tht-nominal': union(tht.values()),
            'seed-module': seed_envelope(), 'fasteners-metal': metal, 'supports-nylon': nylon, 'knobs-ASSUMED': knob_envelopes(),
            'plugs-rear-side-ASSUMED': union([plug[k] for k in ('audio', 'usb_j7', 'usb_seed', 'headphone', 'midi')]), 'plugs-cv-ASSUMED': plug['cv']}


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------

REFLECT = np.diag([1., -1., 1., 1.])


def rot_x(deg):
    r = math.radians(deg)
    t = np.eye(4)
    t[1:3, 1:3] = [[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]
    return t


def to_trimesh(solid):
    solid = solid.simplify(a('general', 'mesh_simplify_tolerance'))
    raw = solid.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(raw.vert_properties)[:, :3], faces=np.asarray(raw.tri_verts), process=True)


def export(name, solid, pose, folder='print', role='print', note=''):
    assert solid.status() == m.Error.NoError and solid.volume() > 0, name
    mesh = to_trimesh(solid)
    mesh.apply_transform(REFLECT)                     # source -> installed, exactly once
    rot = {'as-installed': np.eye(4), 'top-down': rot_x(180), 'rear-face-down': rot_x(-90)}[pose]
    mesh.apply_transform(rot)
    shift = np.eye(4)
    shift[:3, 3] = -mesh.bounds[0]
    mesh.apply_transform(shift)
    mesh = trimesh.Trimesh(vertices=np.asarray(mesh.vertices, dtype=np.float32), faces=mesh.faces, process=True)
    fc = mesh.faces
    mesh.update_faces((fc[:, 0] != fc[:, 1]) & (fc[:, 1] != fc[:, 2]) & (fc[:, 0] != fc[:, 2]))
    mesh.remove_unreferenced_vertices()
    path = ROOT / folder / (name + '.stl')
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(path)
    to_installed = np.linalg.inv(shift @ rot)
    assert abs(np.linalg.det(to_installed[:3, :3]) - 1) < 1e-9
    PARTS[name] = dict(file=path.relative_to(ROOT).as_posix(), role=role, print_pose=pose,
                       print_size_mm=[round(float(v), 4) for v in mesh.extents],
                       print_to_installed=[[round(float(v), 9) for v in row] for row in to_installed],
                       volume_mm3=round(float(mesh.volume), 2), triangles=int(len(mesh.faces)),
                       sha256=hashlib.sha256(path.read_bytes()).hexdigest(), note=note)
    return mesh


def git(*args):
    try:
        return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return 'unknown'


def build():
    load()
    return dict(tray=tray(), carrier=shell(), lid=seed_lid(), cv=cv_block(), cover=control_cover(), plate=rear_plate())


COUPON = dict(axis='H3', x=(180.0, 200.0), y=(-9.0, 16.0), upper_z=(-1.0, 10.0), lower_z=(-15.0, 3.0))


def coupons(tray_solid, shell_solid):
    """Corner pieces cut out of the real tray and shell around one mount axis.

    They are intersections of the print solids with a box, so pocket, slot,
    flange, pedestal and recess are the geometry of the full parts.
    """
    (cx0, cx1), (cy0, cy1) = COUPON['x'], COUPON['y']
    out = {}
    for key, solid, (z0, z1) in (('upper', shell_solid, COUPON['upper_z']), ('lower', tray_solid, COUPON['lower_z'])):
        piece = solid ^ box(cx0, cy0, z0, cx1 - cx0, cy1 - cy0, z1 - z0)
        mx, my = mounts()[COUPON['axis']]
        parts = sorted(piece.decompose(), key=lambda part: -part.volume())
        out[key] = parts[0]
        assert parts[0].volume() > 0.97 * piece.volume(), (key, [round(part.volume(), 1) for part in parts])
    return out


def main():
    load()
    lv = levels()
    tray_solid, shell_solid = tray(), shell()
    export('tray', tray_solid, 'as-installed', note='Lower shell, floor on the bed.')
    export('carrier', shell_solid, 'as-installed', note='Continuous monolithic upper shell, rim and four corner flanges on the bed; supports under deck and roofs, none inside the nut pockets.')
    export('seed-slide-cover', seed_lid(), 'top-down', note='Required ventilated Seed lid, top face on the bed, no supports.')
    export('cv-cover-block', cv_block(), 'top-down', note='Optional CV/Gate block, top face on the bed, no supports.')
    export('control-cover-block', control_cover(), 'as-installed',
           note='OPTIONAL, CONDITIONAL RAISED GEOMETRY: top is %.1f mm above the 40 mm plane. Placeholder logo. Supports under rim and roof.' % (lv['cover_top'] - lv['roof_top']))
    export('audio-rear-panel', rear_plate(), 'rear-face-down', note='Captured audio jack panel, exterior rear face on the bed, no supports.')
    for key, solid in coupons(tray_solid, shell_solid).items():
        export(f'coupon-fastening-{key}', solid, 'as-installed', folder='coupon', role='coupon',
               note=f"Fastening fit coupon: {key} corner at {COUPON['axis']}, cut from the full part (X {COUPON['x']}, Y {COUPON['y']}). Same print pose as the full part.")
    for name, solid in references().items():
        export(name, solid, 'as-installed', folder='reference-NOT-FOR-PRINT', role='reference-not-for-print',
               note='Simplified nominal envelope for visual and clearance checks. Not exact CAD, not measured, never print.')
    data = dict(
        version=P5['version'], generated_at_utc=datetime.now(timezone.utc).isoformat(), hardware='NOT_MEASURED',
        status='Design/fit prototype under review. PRINT RELEASE ON HOLD (see V5.md). Not a release, not a validated print job.',
        units='mm', scale=1.0,
        source_commit=git('rev-parse', 'HEAD'), source_branch=git('rev-parse', '--abbrev-ref', 'HEAD'),
        frame='Installed RH frame: +X right/MIDI, +Y rear/audio, +Z up, Z=0 top of the main PCB. '
              'installed = print_to_installed @ [x, y, z, 1] for every vertex of the print-pose STL. All transforms are proper rotations plus translation; never mirror.',
        parameters=dict(file='v5-parameters.json', sha256=hashlib.sha256((ROOT / 'v5-parameters.json').read_bytes()).hexdigest()),
        inherited_parameters=dict(file=P5['inherits']['file'], sha256=hashlib.sha256((ROOT / P5['inherits']['file']).read_bytes()).hexdigest(),
                                  git_blob=P5['inherits']['git_blob']),
        generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        geometry_helper=dict(file='../v4/build_v4_coupons.py', sha256=hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()),
        levels_pcb_relative={k: round(v, 4) for k, v in lv.items()},
        levels_above_bottom={k: round(v - lv['bottom'], 4) for k, v in lv.items()},
        parts=PARTS)
    (ROOT / 'manifest.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf8', newline='\n')
    for name, part in PARTS.items():
        if part['role'] != 'print':
            continue
        print(f"{name:22s} {part['print_size_mm']}  {part['volume_mm3'] / 1000:.1f} cm3  {part['triangles']} tris")
    print(f"V5 {P5['version']}: six print STLs and two coupon STLs exported. Hardware NOT_MEASURED. Print release on hold.")


if __name__ == '__main__':
    main()
