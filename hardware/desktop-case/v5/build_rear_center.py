"""Export the V5 rear-center shell pair separately from the original V5 parts."""

import hashlib
import json
from pathlib import Path

import build_v5 as B

FOLDER = 'rear-center'
OUT = B.ROOT / FOLDER
X, Y = 97.5, -4.4                # PCB frame, mm
HALF_WIDTH = 5.6
FRONT = -0.35
LANDING_Z = -0.2
HEAD_SEAT_Z = -1.8
ACCESS_DIAMETER = 6.4
DRIVER_DIAMETER = 5.5
NUT_BOSS_TOP = 9.0               # Flush with the CV pocket deck and cover seat.
TONGUE_RELIEF_WIDTH = 13.6


def lower_shell():
    lv = B.levels()
    bottom, rim = lv['bottom'], lv['tray_rim']
    rear = B.q('outer')[1]
    width = 2 * HALF_WIDTH
    half_relief = TONGUE_RELIEF_WIDTH / 2
    tongue_cut = B.box(X - half_relief, rear + B.b('body', 'wall') - B.E,
                       rim - B.E, TONGUE_RELIEF_WIDTH, 8, 4)
    column = B.box(X - HALF_WIDTH, rear, bottom, width, FRONT - rear, rim - bottom)
    # Keep the landing inside the enclosure and leave the exterior shadow gap.
    landing = B.box(X - HALF_WIDTH, rear + 1.15, rim - B.E,
                    width, FRONT - rear - 1.15, LANDING_Z - rim + B.E)
    access = B.cyl(X, Y, bottom - B.E, ACCESS_DIAMETER, HEAD_SEAT_Z - bottom + B.E)
    bore = B.c.hole_z(X, Y, HEAD_SEAT_Z, LANDING_Z, B.b('fastening', 'hole'))
    return ((B.tray() - tongue_cut) + column + landing) - access - bore


def upper_shell():
    rear = B.q('outer')[1]
    flange = B.b('fastening', 'flange')
    block = B.box(X - HALF_WIDTH, rear, 0, 2 * HALF_WIDTH, FRONT - rear, NUT_BOSS_TOP)
    pocket = B.nut_cavity('+y', FRONT - Y + B.E).translate((X, Y, 0))
    bore = B.c.hole_z(X, Y, 0, flange, B.b('fastening', 'hole'))
    return (B.shell() + block) - pocket - bore


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    B.load()
    names = ('tray-rear-center', 'carrier-rear-center')
    for name, solid in zip(names, (lower_shell(), upper_shell())):
        B.export(name, solid, 'as-installed', folder=FOLDER,
                 note='Daisy’s Lab Desktop V5 rear-center shell pair')
    inputs = [Path(__file__), Path(B.__file__), Path(B.c.__file__),
              B.ROOT / 'v5-parameters.json', B.V4 / 'v4-parameters.json']
    companion_names = ('tray.stl', 'carrier.stl', 'daisys-lab-combined-cover.stl',
                       'daisys-lab-combined-cover.3mf', 'audio-rear-panel.stl', 'seed-slide-cover.stl')
    manifest = dict(
        variant='Daisy’s Lab Desktop V5 rear-center',
        hardware='NOT_MEASURED',
        base_commit=B.git('rev-parse', 'HEAD'),
        source='Local V5 working tree',
        source_sha256={path.name: sha(path) for path in inputs},
        original_and_companion_sha256={name: sha(B.ROOT / 'print' / name) for name in companion_names},
        datum='PCB frame (X right, Y toward player, Z up, Z=0 PCB top), mm',
        geometry=dict(axis_xy=[X, Y], boss_width=2 * HALF_WIDTH, boss_front_y=FRONT,
                      tray_landing_z=LANDING_Z, head_seat_z=HEAD_SEAT_Z,
                      access_diameter=ACCESS_DIAMETER, driver_diameter=DRIVER_DIAMETER,
                      nut_boss_top_z=NUT_BOSS_TOP, tongue_relief_width=TONGUE_RELIEF_WIDTH),
        parts={name: B.PARTS[name] for name in names},
    )
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
