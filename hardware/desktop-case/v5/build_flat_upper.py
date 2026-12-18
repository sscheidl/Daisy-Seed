"""Build Daisy's Lab's flat, bottom-fastened MIDI shell and slide-in grille."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import manifold3d as m
import numpy as np
import trimesh

import build_combined_cover as C
from build_combined_cover_orange_wordmark import read_parts
import build_rear_center as R
import check_rear_center as F
from cover_3mf import write_3mf
from slice_rear_center import rear_center_regions

B, V = R.B, F.V
FOLDER = 'flat-upper'
OUT = B.ROOT / FOLDER
PROJECT = OUT / 'daisys-lab-flat-upper-X2D.3mf'
GRILLE = 'daisys-lab-flat-upper-grille'
TITLE = "Daisy's Lab - Flat MIDI Upper Shell"
PARTS = (('Black upper shell', 0), ('Orange flower', 1), ('Orange wordmark', 1))
GRILLE_Y = 75.0
GRILLE_END = 52.3
RAIL_CLEARANCE = 0.25
VENT_WIDTH = 2.0
VENT_LENGTH = 16.0
VENT_X = tuple(range(7, 48, 4))


def rail(x0, x1, play):
    lv = B.levels()
    top, underside = lv['cover_top'], B.b('cover', 'ceiling')
    middle = (top + underside) / 2
    half_lip, half_channel = 10.5 + play, 11.5 + play
    yl, yh = GRILLE_Y - half_lip, GRILLE_Y + half_lip
    return B.prism_x([(yl, underside), (yh, underside), (GRILLE_Y + half_channel, middle),
                      (yh, top), (yl, top), (GRILLE_Y - half_channel, middle)], x0, x1)


def grille():
    left = B.q('outer')[0]
    top, underside = B.levels()['cover_top'], B.b('cover', 'ceiling')
    radius = VENT_WIDTH / 2
    end0 = GRILLE_Y - VENT_LENGTH / 2 + radius
    end1 = GRILLE_Y + VENT_LENGTH / 2 - radius
    slots = [B.rect(x - radius, end0, x + radius, end1)
             + B.circle(x, end0, radius) + B.circle(x, end1, radius) for x in VENT_X]
    return rail(left, GRILLE_END - RAIL_CLEARANCE, -RAIL_CLEARANCE) - B.union(
        B.ext(slot, underside - B.E, top + B.E) for slot in slots)


def attachment_blocks():
    """Keep the original V5 nut traps and contact pads at all five axes."""
    legacy = R.upper_shell()
    zones = []
    for block in B.blocks().values():
        x0, y0, x1, y1 = block['grown']
        zones.append(B.box(x0 - B.E, y0 - B.E, -B.E,
                           x1 - x0 + 2 * B.E, y1 - y0 + 2 * B.E, 9.0 + B.E))
    zones.append(B.box(R.X - R.HALF_WIDTH - B.E, B.q('outer')[1] - B.E, -B.E,
                       2 * (R.HALF_WIDTH + B.E), R.FRONT - B.q('outer')[1] + 2 * B.E,
                       R.NUT_BOSS_TOP + B.E))
    return legacy ^ B.union(zones)


def audio_panel():
    """Integrated rear jack shoulders with reliefs open to the board entry."""
    y_outer = B.q('outer')[1]
    ceiling = B.b('cover', 'ceiling')
    p0, p1, step, thickness = B.plate_planes()
    z0 = B.b('plate', 'bottom')
    x0, x1 = B.b('plate', 'x')
    neck0, neck1 = B.b('plate', 'neck_x')
    side0 = B.box(x0, p0 - thickness, z0, step - x0, thickness, ceiling - z0 + B.E)
    side1 = B.box(step - B.E, p1 - thickness, z0, x1 - step + B.E,
                  thickness, ceiling - z0 + B.E)
    panel = side0 + side1
    panel -= B.box(neck0, p0 - thickness - B.E, z0 - B.E, neck1 - neck0,
                   p1 - p0 + thickness + 2 * B.E, ceiling - z0 + 1)
    # Leave the central nut entrance open between the two rear jack banks.
    for lo, hi in B.b('plate', 'ribs_x'):
        setback = y_outer + B.b('body', 'wall') - B.E
        panel += B.box(lo, setback, z0, hi - lo, p0 - thickness - setback + 2 * B.E,
                       ceiling - z0 + B.E)
    axis_z, hole = B.a('c1', 'axis_z'), B.a('c1', 'hole')
    for x, plane in zip(B.q('audio_axis_x'), B.q('audio_planes_y')):
        rear = plane - thickness - B.E
        panel -= B.box(x - hole / 2, rear, z0 - B.E, hole, thickness + 2 * B.E, axis_z - z0 + B.E)
        panel -= B.c.y_cyl(x, rear, axis_z, hole, thickness + 2 * B.E)
    return panel


def shell():
    top, ceiling = B.levels()['cover_top'], B.b('cover', 'ceiling')
    plan = B.plan()
    body = B.ext(plan['out'], 0, top) - B.ext(plan['inn'], -B.E, ceiling)
    body = (body + audio_panel()) - B.port_cuts() - B.pcb_clearance() - B.intake_vents()
    body += attachment_blocks()
    # The rear-center well recesses into the perimeter wall itself.
    body -= B.nut_cavity('+y', R.FRONT - R.Y + B.E).translate((R.X, R.Y, 0))
    x0 = B.q('outer')[0]
    # Run the cutter a little past the outside face and both roof faces.
    surface_cuts = B.box(x0 - B.E, GRILLE_Y - 10.5, ceiling - B.E,
                         GRILLE_END - x0 + B.E, 21, top - ceiling + 2 * B.E)
    # Shallow access to the grille edge from the side wall.
    finger = B.prism_x([(GRILLE_Y - 5, ceiling), (GRILLE_Y + 5, ceiling),
                       (GRILLE_Y + 3.5, ceiling - 1.5), (GRILLE_Y - 3.5, ceiling - 1.5)],
                      x0 - B.E, x0 + B.b('body', 'wall') + B.E)
    return body - rail(x0 - B.E, GRILLE_END, 0) - surface_cuts - finger


def validate(upper, insert, tray):
    assert len(upper.decompose()) == len(insert.decompose()) == 1
    keepout = B.union([V.BOARD - V.pads_keepout(), V.SMD_ALL, V.SEED1, V.NOSES,
                      V.KNOBS, *V.THT.values()])
    grille_sweep = rail(2 * B.q('outer')[0] - GRILLE_END, GRILLE_END - RAIL_CLEARANCE, -RAIL_CLEARANCE)
    clashes = dict(upper_vertical_mount=V.overlap(upper, F.shadow(keepout)),
                   nominal_upper_to_tray=V.overlap(upper, tray),
                   grille_insertion=V.overlap(grille_sweep, upper))
    assert max(clashes.values()) <= V.TOUCH, clashes
    # Both lips hold the grille vertically and the enclosed end stops insertion.
    stops = [V.overlap(upper, insert.translate(v)) for v in ((0, 0, 0.6), (0, 0, -0.6), (0.6, 0, 0))]
    assert min(stops) > V.TOUCH, stops
    roof_clearance = B.b('cover', 'ceiling') - V.KNOBS.bounding_box()[5]
    assert roof_clearance >= 1.0
    plugs = V.plugs()
    plug_clearance = {name: round(V.gap(upper + tray, plugs[name]), 3)
                      for name in ('audio', 'midi', 'headphone', 'usb_j7', 'usb_seed')}
    assert min(plug_clearance.values()) > 0.15, plug_clearance
    side, mid, span = (B.q(name) for name in ('sd_card_face_x', 'sd_card_center_y', 'sd_card_z'))
    width, length, height = B.q('sd_card_size')
    card_path = B.box(side - 15, mid - length / 2, span, width + 15, length, height)
    assert V.overlap(card_path, upper + tray) <= V.TOUCH
    # An assumed 17 mm tool envelope reaches each jack shoulder from outside.
    audio_tool = B.union(B.c.y_cyl(x, -25, B.a('c1', 'axis_z'), 17, plane - 2 - (-25))
                         for x, plane in zip(B.q('audio_axis_x'), B.q('audio_planes_y')))
    assert V.overlap(upper, audio_tool) <= V.TOUCH
    # Reuse the V5 nut-motion and stack checks on the assembled shell pair.
    V.RECORDS.clear()
    V.check_fastening({'carrier': upper, 'tray': tray})
    fastener_fails = [entry['check'] for entry in V.RECORDS if entry['status'] == 'FAIL'
                      and entry['region'] != 'supports']
    assert not fastener_fails, fastener_fails
    return dict(assembly_mm3={key: round(value, 6) for key, value in clashes.items()},
                grille_blocked_motion_mm3=[round(s, 5) for s in stops],
                upper_screw_axes='PASS', rear_screw=F.check_fastener(tray, upper),
                plug_clearance_mm=plug_clearance, knob_roof_clearance_mm=roof_clearance,
                grille_free_area_mm2=round(len(VENT_X) * (VENT_WIDTH * (VENT_LENGTH - VENT_WIDTH)
                                         + np.pi * (VENT_WIDTH / 2)**2), 3))


def pocket_blockers(pose):
    """Keep roof-down supports out of the five nut entries and screw bores."""
    for name, region in rear_center_regions().items():
        x, y = region['axis']
        ux, uy = region['along']
        _, length_plane = region['gables'][1][0]
        length = length_plane[2]
        # Half the hex corner span behind the axis and through the slot mouth.
        behind = max(4.0, region['half'] + 0.7)
        xmin, xmax = sorted((x - ux * behind, x + ux * (length + 0.8)))
        ymin, ymax = sorted((y - uy * behind, y + uy * (length + 0.8)))
        margin = region['half'] + 0.65
        blocker = B.box(xmin - abs(uy) * margin, ymin - abs(ux) * margin, 0,
                        xmax - xmin + 2 * abs(uy) * margin, ymax - ymin + 2 * abs(ux) * margin,
                        region['gables'][0][1] + region['rise'] + 0.3)
        mesh = B.to_trimesh(blocker)
        mesh.apply_transform(pose)
        yield f'{name} nut access support blocker', mesh


def grille_blocker(pose):
    x0 = B.q('outer')[0]
    top, underside = B.levels()['cover_top'], B.b('cover', 'ceiling')
    blocker = B.to_trimesh(B.box(x0 - 0.8, GRILLE_Y - 12.3, underside - 1.8,
                                 GRILLE_END - x0 + 1.6, 24.6, top - underside + 1.8))
    blocker.apply_transform(pose)
    return 'Grille rail support blocker', blocker


def export(upper, template):
    x0, y0, width, depth = B.q('outer')
    top = B.levels()['cover_top']
    flower = B.cover_inlay(upper)
    letters = upper ^ C.wordmark(1.0).translate((0, B.b('cover', 'gap'), 0))
    black = upper - flower - letters
    meshes = []
    pose = B.rot_x(180) @ B.REFLECT
    pose[:3, 3] = (-x0, -y0, top)
    for solid in (black, flower, letters):
        raw = solid.to_mesh64()
        mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
        mesh.apply_transform(pose)
        mesh.vertices[abs(mesh.vertices) < 1e-6] = 0
        assert mesh.is_volume
        meshes.append(mesh)
    with TemporaryDirectory() as temp:
        geometry, native = (Path(temp) / name for name in ('geometry.3mf', 'native.3mf'))
        blockers = (*pocket_blockers(pose), grille_blocker(pose))
        write_3mf(geometry, meshes, np.array([138.25 - width / 2, 117 - depth / 2]),
                  parts=PARTS, title=TITLE, blockers=blockers)
        C.native_project(geometry, template, native, title=TITLE, overrides=dict(
            filament_colour=['#202020', '#F08422'], wall_generator='arachne',
            curr_bed_type='Textured PEI Plate', wipe_tower_x=['165'], wipe_tower_y=['196'],
            enable_support='1', support_type='tree(auto)', support_filament='1',
            support_interface_filament='1'))
        PROJECT.write_bytes(native.read_bytes())
    return pose


def check_exports(upper, pose, tray, tall_support_tray):
    black, flower, letters = read_parts(PROJECT, PARTS)
    solid = B.union([black, flower, letters])
    volume_sum = black.volume() + flower.volume() + letters.volume()
    assert abs(volume_sum - solid.volume()) <= V.TOUCH
    installed = solid.mirror((0, 0, 1)).translate((-pose[0, 3], -pose[1, 3], pose[2, 3]))
    assert F.delta(upper, installed) <= V.TOUCH
    insert = F.load_part(B.PARTS[GRILLE])
    assert abs(letters.bounding_box()[4] - letters.bounding_box()[1] - 1.0) < 1e-6
    assert abs(flower.bounding_box()[2]) < 1e-6
    assert abs(insert.bounding_box()[5] - B.levels()['cover_top']) < 1e-5
    assert V.overlap(installed, tall_support_tray) <= V.TOUCH
    bed_area = solid.slice(0.00005).area()
    assert bed_area > 24000
    return dict(validate(installed, insert, tray), roof_bed_contact_mm2=round(bed_area, 3),
                grille_rail_play_per_side_mm=RAIL_CLEARANCE)


def main():
    argp = argparse.ArgumentParser(description=__doc__)
    argp.add_argument('--x2d-template', type=Path, default=PROJECT)
    args = argp.parse_args()
    tray_info = json.loads((R.OUT / 'manifest.json').read_text(encoding='utf8'))
    tray = F.load_part(tray_info['parts']['tray-rear-center'])
    with (B.ROOT / 'rear-center-nylon-8-plus-6/manifest.json').open(encoding='utf8') as file:
        adapted = json.load(file)
    tall_support_tray = F.load_part(next(iter(adapted['parts'].values())))
    upper, insert = shell(), grille()
    B.export(GRILLE, insert, 'top-down', folder=FOLDER, note='Print the grille in orange.')
    pose = export(upper, args.x2d_template)
    checks = check_exports(upper, pose, tray, tall_support_tray)
    checks.update(hardware='NOT_MEASURED', project_sha256=R.sha(PROJECT),
                  grille_sha256=B.PARTS[GRILLE]['sha256'], print_from_source=pose.tolist())
    (OUT / 'validation.json').write_text(json.dumps(checks, indent=2) + '\n', encoding='utf8')
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    main()
