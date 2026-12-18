"""Build the separate magnetic deck, fixed frame and PCB-fastened base."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh

import build_flat_upper as K
import build_nylon_8_plus_6 as N
from build_combined_cover_orange_wordmark import read_parts
from cover_3mf import write_3mf

B, C, R, F, V = K.B, K.C, K.R, K.F, K.V
FOLDER = 'magnetic-deck'
OUT = B.ROOT / FOLDER
FRAME_PATH = OUT / 'daisys-lab-magnetic-frame-X2D.3mf'
LID_PATH = OUT / 'daisys-lab-magnetic-deck-X2D.3mf'
TRAY = 'daisys-lab-magnetic-base-8-plus-6'
FRAME_PARTS = (('Black frame', 0), ('Orange wordmark', 1))
LID_PARTS = (('Black deck', 0), ('Orange flower', 1))
LAYER_HEIGHT = 0.20
FRAME_RIM = 28.6
LANDING = 28.0
MAGNET_RECESS = 2.4
TARGET_RECESS = 2.2
MAGNET = 8.0, 2.0               # supermagnete S-08-02-N
TARGET = 10.0, 2.0              # supermagnete PAS-10, self-adhesive
RECESS_PLAY = 0.6
MAGNET_ADHESIVE = 0.20
FRONT_SCREWS = (35.0, 160.0)
FRONT_REAR_SUM = 111.0
MAGNET_X = (20.0, 175.0)
MAGNET_REAR_Y = 1.2
MAGNET_SITES = tuple((x, y) for x in MAGNET_X for y in (MAGNET_REAR_Y, FRONT_REAR_SUM - MAGNET_REAR_Y))


def station_body(solid):
    """Isolate the rear-center latch geometry for reuse at the front."""
    rear = B.q('outer')[1]
    return solid ^ B.box(R.X - 7, rear - 0.1, V.LV['bottom'] - 0.1, 14, -rear + 0.2, 24.0)


def front_station(solid, x):
    return solid.mirror((0, 1, 0)).translate((x - R.X, FRONT_REAR_SUM, 0))


def base():
    lower = N.build()
    rear = B.q('outer')[1]
    region = B.box(R.X - 7, rear - 0.1, V.LV['bottom'] - 0.1, 14, -rear + 0.2, 24.0)
    sample = lower ^ region
    for x in FRONT_SCREWS:
        lower = (lower - front_station(region, x)) + front_station(sample, x)
    return lower


def magnetic_shelves():
    # Supported transition from the rear wall to each magnet seat.
    pads = []
    for x in MAGNET_X:
        rear = B.prism_x([(-8, 16.8), (-6.6, 16.8), (8.5, 27.1), (8.5, LANDING),
                          (-8, LANDING)], x - 7.3, x + 7.3)
        pads.extend((rear, rear.mirror((0, 1, 0)).translate((0, FRONT_REAR_SUM, 0))))
    return B.union(pads)


def frame():
    plan = B.plan()
    core = B.ext(plan['out'] - plan['inn'], 0, FRAME_RIM)
    panel = K.audio_panel().trim_by_plane((0, 0, -1), -LANDING)
    core = (core + panel + magnetic_shelves()) - B.port_cuts() - B.pcb_clearance() - B.intake_vents()
    legacy = station_body(R.upper_shell())
    recess = B.nut_cavity('+y', R.FRONT - R.Y + B.E).translate((R.X, R.Y, 0))
    for material, pocket in [(legacy, recess), *((front_station(legacy, x), front_station(recess, x))
                                                for x in FRONT_SCREWS)]:
        core = (core + material) - pocket
    for x, y in MAGNET_SITES:
        core -= B.ext(B.circle(x, y, (MAGNET[0] + RECESS_PLAY) / 2),
                      LANDING - MAGNET_RECESS, LANDING + B.E)
    # Keep a finger opening in the front edge below the magnetic deck.
    border = B.q('outer')[1] + B.q('outer')[3]
    core -= B.prism_y([(R.X - 9, FRAME_RIM), (R.X + 9, FRAME_RIM),
                       (R.X + 7.0, FRAME_RIM - 2.0), (R.X - 7.0, FRAME_RIM - 2.0)],
                      border - B.b('body', 'wall') - B.E, border + B.E)
    return core


def deck():
    ceiling, top = B.b('cover', 'ceiling'), B.levels()['cover_top']
    left = B.q('outer')[0]
    shell = B.ext(B.plan()['out'], ceiling, top)
    # The two narrow faces of the double dovetail trap the grille vertically.
    shell -= K.rail(left - B.E, K.GRILLE_END, 0)
    shell -= B.box(left - B.E, K.GRILLE_Y - 10.5, ceiling - B.E,
                   K.GRILLE_END - left + B.E, 21, top - ceiling + 2 * B.E)
    for x, y in MAGNET_SITES:
        shell += B.cyl(x, y, LANDING, 14.0, ceiling - LANDING + B.E)
        shell -= B.ext(B.circle(x, y, (TARGET[0] + RECESS_PLAY) / 2),
                       LANDING - B.E, LANDING + TARGET_RECESS)
    # Four short locators control lateral motion independently of the magnets.
    tabs = [(-1.3, 35, 2.1, 9.0), (194.2, 53, 2.1, 9.0),
            (84, -6.1, 9.0, 2.1), (111, 115.0, 9.0, 2.1)]
    for x, y, w, d in tabs:
        shell += B.frustum(x + .4, y + .4, x + w - .4, y + d - .4, 26.9,
                           x, y, x + w, y + d, 27.6)
        shell += B.box(x, y, 27.6 - B.E, w, d, ceiling - 27.6 + 2 * B.E)
    return shell


def install_board(base_solid, frame_solid):
    board = V.BOARD
    hardware = []
    posts = []
    lower_screws = []
    for x, y in B.mounts().values():
        sh, foot = V.LV['pcb_bottom'], V.LV['mount_pedestal_top']
        body = B.hex_z(x, y, foot, sh, F.F('post_af'))
        stud = B.cyl(x, y, sh - B.E, 3.0, F.F('post_stud') + B.E)
        nut = B.hex_z(x, y, 0, F.F('nut_height'), F.F('nut_af'))
        posts.append(body + stud)
        hardware.append(body + stud + nut)
        seat, pedestal = V.spans(base_solid, x + 2.6, y)[0]
        assert abs(pedestal - foot) < 0.005
        under_head = pedestal - seat
        intrusion = F.F('screw_length') - under_head
        head_clearance = seat - F.F('screw_head_height') - V.LV['bottom']
        head = B.cyl(x, y, seat - F.F('screw_head_height'), F.F('screw_head_diameter'), F.F('screw_head_height'))
        shank = B.cyl(x, y, seat, 3.0, F.F('screw_length'))
        assert V.overlap(base_solid, head + shank) <= V.TOUCH
        assert head_clearance > .5 and intrusion >= 3.0
        lower_screws.append(dict(xy_mm=[x, y], intrusion_mm=round(intrusion, 3),
                                 head_below_base_mm=round(head_clearance, 3),
                                 trial_female_depth_with_reserve_mm=round(intrusion + 0.5, 3)))
    screws = B.union(hardware)
    clearance = V.gap(screws, frame_solid)
    assert clearance > 0.2, clearance
    # Fitted standoffs extend only through the PCB mount holes. The plate can
    # lower onto the four posts with the fixed outer frame off.
    board_entry = V.overlap(board, F.shadow(B.union(posts)))
    assert board_entry <= V.TOUCH, board_entry
    assert V.overlap(base_solid, screws) <= V.TOUCH
    return dict(pcb_axis_count=len(posts), pcb_free_stud_mm=round(F.F('post_stud') + V.LV['pcb_bottom'], 3),
                pcb_fasteners_to_frame_mm=round(clearance, 3), pcb_vertical_insertion_mm3=round(board_entry, 6),
                lower_screws=lower_screws, post_female_depth='NOT_MEASURED')


def check_deck_datum(frame_solid, deck_solid):
    """Make sure all four landings seat before the perimeter or locators do."""
    rim_clearance = B.b('cover', 'ceiling') - FRAME_RIM
    assert rim_clearance >= .39
    probe_z = .03
    touched = frame_solid ^ deck_solid.translate((0, 0, -probe_z))
    pads = [B.cyl(x, y, LANDING - probe_z - B.E, 14.02, probe_z + 2 * B.E)
            for x, y in MAGNET_SITES]
    areas = [round(V.overlap(touched, pad) / probe_z, 3) for pad in pads]
    assert min(areas) >= 50, areas
    stray = (touched - B.union(pads)).volume()
    assert stray < 0.0001, stray
    return dict(landing_z_mm=LANDING, perimeter_clearance_mm=round(rim_clearance, 3),
                contact_area_per_pad_mm2=areas, outside_landing_overlap_mm3=round(stray, 7))


def validate(base_solid, frame_solid, deck_solid, insert):
    assert all(len(solid.decompose()) == 1 for solid in (base_solid, frame_solid, deck_solid))
    mounted = B.union([V.BOARD, V.SMD_ALL, V.SEED1, V.NOSES, V.KNOBS, *V.THT.values()])
    clashes = dict(frame_onto_populated_base=V.overlap(frame_solid, F.shadow(mounted + base_solid)),
                   lid_onto_fixed_frame=V.overlap(deck_solid, F.shadow(frame_solid + mounted)))
    # The independent shell joints meet after the original 0.2 mm take-up.
    clamped_frame = frame_solid.translate((0, 0, R.LANDING_Z))
    clamped_lid = deck_solid.translate((0, 0, R.LANDING_Z))
    clashes['clamped_frame'] = V.overlap(clamped_frame, mounted + base_solid)
    clashes['clamped_lid'] = V.overlap(clamped_lid, mounted + clamped_frame)
    rail = K.rail(2 * B.q('outer')[0] - K.GRILLE_END, K.GRILLE_END - K.RAIL_CLEARANCE,
                  -K.RAIL_CLEARANCE)
    clashes['side_entry_grille'] = V.overlap(rail, frame_solid + deck_solid)
    assert max(clashes.values()) <= V.TOUCH, clashes
    fasteners = {'rear': F.check_fastener(base_solid, frame_solid)}
    F.check_walls(base_solid, frame_solid)
    for x in FRONT_SCREWS:
        def to_rear(solid):
            return solid.mirror((0, 1, 0)).translate((R.X - x, FRONT_REAR_SUM, 0))
        fasteners[f'front_{x:g}'] = F.check_fastener(to_rear(base_solid), to_rear(frame_solid))
        F.check_walls(to_rear(base_solid), to_rear(frame_solid))
    magnets = B.union(B.cyl(x, y, LANDING - MAGNET_RECESS + MAGNET_ADHESIVE, MAGNET[0] + .1, MAGNET[1] + .1)
                     for x, y in MAGNET_SITES)
    targets = B.union(B.cyl(x, y, LANDING + TARGET_RECESS - TARGET[1] - .1, TARGET[0] + .1, TARGET[1] + .1)
                     for x, y in MAGNET_SITES)
    assert V.overlap(frame_solid + deck_solid, magnets + targets) <= V.TOUCH
    assert V.overlap(mounted, magnets + targets) <= V.TOUCH
    magnetic_gap = V.gap(magnets, targets)
    assert abs(magnetic_gap - 0.2) <= 1e-5, magnetic_gap
    assert min(V.overlap(deck_solid.translate(v), frame_solid)
               for v in ((.7, 0, 0), (-.7, 0, 0), (0, .7, 0), (0, -.7, 0))) > V.TOUCH
    assembled = clamped_frame + clamped_lid + base_solid
    stop_overlaps = [round(V.overlap(frame_solid + deck_solid, insert.translate(v)), 5)
                     for v in ((0, 0, .6), (0, 0, -.6), (.6, 0, 0))]
    assert min(stop_overlaps) > V.TOUCH, stop_overlaps
    card_face, card_centre, card_z = (B.q(name) for name in ('sd_card_face_x', 'sd_card_center_y', 'sd_card_z'))
    width, length, height = B.q('sd_card_size')
    card_path = B.box(card_face - 15, card_centre - length / 2, card_z, width + 15, length, height)
    sd_interference = V.overlap(card_path, assembled)
    assert sd_interference <= V.TOUCH
    tool = B.union(B.c.y_cyl(x, -25, B.a('c1', 'axis_z'), 17, plane - B.q('rear_plate_thickness') + 25)
                   for x, plane in zip(B.q('audio_axis_x'), B.q('audio_planes_y')))
    tool_interference = V.overlap(clamped_frame, tool)
    assert tool_interference <= V.TOUCH, tool_interference
    nominal_knob_clearance = B.b('cover', 'ceiling') - V.KNOBS.bounding_box()[5]
    knob_clearance = V.gap(V.KNOBS, clamped_frame + clamped_lid)
    assert nominal_knob_clearance >= 1.0 and knob_clearance >= .79, knob_clearance
    plugs = V.plugs()
    plug_clearance = {name: round(V.gap(assembled, plugs[name]), 3)
                      for name in ('audio', 'midi', 'headphone', 'usb_j7', 'usb_seed')}
    assert min(plug_clearance.values()) > .15, plug_clearance
    return dict(clearance_mm3={key: round(value, 6) for key, value in clashes.items()},
                frame_to_base_fasteners=fasteners, pcb=install_board(base_solid, frame_solid),
                lid_datum=check_deck_datum(frame_solid, deck_solid), station_wall_gauges='PASS',
                plug_clearance_at_contact_mm=plug_clearance, knob_clearance_at_contact_mm=round(knob_clearance, 3),
                sd_card_path_interference_mm3=round(sd_interference, 6),
                audio_tool_path_interference_mm3=round(tool_interference, 6),
                grille_stop_overlap_mm3=stop_overlaps,
                magnet_sites_mm=MAGNET_SITES, magnet_pocket_diameter_mm=MAGNET[0] + RECESS_PLAY,
                target_pocket_diameter_mm=TARGET[0] + RECESS_PLAY,
                magnet_pocket_depth_mm=MAGNET_RECESS, target_pocket_depth_mm=TARGET_RECESS,
                magnet_bond_line_mm=MAGNET_ADHESIVE,
                nominal_magnetic_gap_mm=round(MAGNET_RECESS + TARGET_RECESS - MAGNET[1] - TARGET[1] - MAGNET_ADHESIVE, 3),
                minimum_gap_with_maximum_material_mm=round(magnetic_gap, 3),
                hold_force='NOT_MEASURED')


def pose_for(solid, roof_down):
    # Source X is MIDI/right, source Y points toward the player.
    pose = (B.rot_x(180) @ B.REFLECT) if roof_down else B.REFLECT.copy()
    minimum = np.min(B.to_trimesh(solid).vertices @ pose[:3, :3].T, axis=0)
    pose[:3, 3] = -minimum
    return pose


def export_project(path, body, orange, pose, parts, template, support):
    meshes = []
    for solid in (body - orange, orange):
        raw = solid.to_mesh64()
        mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
        mesh.apply_transform(pose)
        mesh.vertices[abs(mesh.vertices) < 1e-6] = 0
        assert mesh.is_volume
        meshes.append(mesh)
    width, depth = B.q('outer')[2:]
    with TemporaryDirectory() as work:
        geometry, native = (Path(work) / name for name in ('geometry.3mf', 'native.3mf'))
        write_3mf(geometry, meshes, np.array([138.25 - width / 2, 117 - depth / 2]),
                  parts=parts, title=path.stem)
        C.native_project(geometry, template, native, title=path.stem, overrides=dict(
            filament_colour=['#202020', '#F08422'], wall_generator='arachne',
            curr_bed_type='Textured PEI Plate', wipe_tower_x=['165'], wipe_tower_y=['196'],
            layer_height=str(LAYER_HEIGHT), initial_layer_print_height=str(LAYER_HEIGHT),
            enable_support='1' if support else '0', support_type='tree(auto)',
            support_filament='1', support_interface_filament='1'))
        path.write_bytes(native.read_bytes())


def read_export(path, parts, pose):
    black, orange = read_parts(path, parts)
    combined = B.union((black, orange))
    assert len(combined.decompose()) == 1
    inverse = np.linalg.inv(pose)
    # Manifold's mirror maintains triangle winding through this reflection.
    flip_axis = 2 if inverse[2, 2] < 0 else 1
    axis = np.eye(3)[flip_axis]
    return combined.mirror(axis).translate(inverse[:3, 3])


def build_parts(template):
    lower, fixed, lid = base(), frame(), deck()
    OUT.mkdir(exist_ok=True)
    B.export(TRAY, lower, 'as-installed', folder=FOLDER, note='For 8+6 nylon middle supports.')
    fixed_pose, lid_pose = pose_for(fixed, False), pose_for(lid, True)
    wordmark = fixed ^ C.wordmark(1.0).translate((0, B.b('cover', 'gap'), 0))
    export_project(FRAME_PATH, fixed, wordmark, fixed_pose, FRAME_PARTS, template, support=True)
    export_project(LID_PATH, lid, B.cover_inlay(lid), lid_pose, LID_PARTS, template, support=False)
    return fixed_pose, lid_pose


def verify_exports(logo_path, logo_parts, fixed_pose, lid_pose):
    lower = F.load_part(B.PARTS[TRAY])
    fixed = read_export(FRAME_PATH, FRAME_PARTS, fixed_pose)
    lid = read_export(logo_path, logo_parts, lid_pose)
    legacy = read_export(LID_PATH, LID_PARTS, lid_pose)
    assert F.delta(lid, legacy) <= V.TOUCH
    grille_path = K.OUT / f'{K.GRILLE}.stl'
    grille_pose = pose_for(K.grille(), True)
    grille_meta = dict(file=grille_path.relative_to(B.ROOT).as_posix(), sha256=R.sha(grille_path),
                       print_to_installed=(B.REFLECT @ np.linalg.inv(grille_pose)).tolist())
    insert = F.load_part(grille_meta)
    result = validate(lower, fixed, lid, insert)
    result.update(hardware='NOT_MEASURED', frame_sha256=R.sha(FRAME_PATH), lid_sha256=R.sha(logo_path),
                  flower_lid_sha256=R.sha(LID_PATH), grille_sha256=grille_meta['sha256'],
                  base_sha256=B.PARTS[TRAY]['sha256'], frame_print_from_source=fixed_pose.tolist(),
                  lid_print_from_source=lid_pose.tolist())
    (OUT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    return result


def main():
    import build_daisy_logo_deck as logo

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--x2d-template', type=Path, default=K.PROJECT)
    args = parser.parse_args()
    fixed_pose, lid_pose = build_parts(args.x2d_template)
    _, logo_geometry = logo.build()
    result = verify_exports(logo.PROJECT, logo.PARTS, fixed_pose, lid_pose)
    logo.REPORT.write_text(json.dumps(logo_geometry, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
