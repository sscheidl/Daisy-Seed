"""Verify the assembled cover against the V5 print meshes and nominal envelopes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh

import build_combined_cover as C
import validate_v5 as V


def insertion_shadow(fixed, floor, ceiling):
    """Extend every upward-facing surface to the floor in XY.

    At any XY location the highest upward-facing surface defines where a cover
    descending from above would first touch. Horizontal surfaces in a layer
    are batched. Sloping surfaces use the convex hull of each triangle and
    its three vertices projected onto the floor.
    """
    raw = fixed.to_mesh64()
    vertices = raw.vert_properties[:, :3]
    flat = defaultdict(list)
    slopes = []
    for tri in vertices[raw.tri_verts]:
        normal = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        if normal[2] <= 1e-10 or tri[:, 2].max() <= floor:
            continue
        if np.ptp(tri[:, 2]) < 1e-7:
            flat[np.ceil(tri[:, 2].max() * 1e6) / 1e6].append(tri[:, :2])
            continue
        assert tri[:, 2].min() >= floor - 1e-6
        base = np.column_stack((tri[:, :2], np.full(3, floor)))
        slopes.append(m.Manifold.hull_points(np.vstack((tri, base))))
    faces = [C.B.ext(m.CrossSection(polys), floor, z) for z, polys in flat.items()]
    shadow = C.B.union(faces + slopes)
    assert shadow.status() == m.Error.NoError and shadow.bounding_box()[5] < ceiling
    return shadow


def evaluate(stl):
    reference = C.combined_cover()
    original_cv = C.B.cv_block()
    original_control = C.B.control_cover()
    mesh = trimesh.load_mesh(stl)
    assert mesh.is_volume and len(mesh.split()) == 1
    x0, y0, _, _, _, z1 = reference.bounding_box()
    mesh.apply_translation((x0, y0, -z1))
    mesh.apply_transform(C.B.rot_x(180))
    mesh.apply_transform(C.B.REFLECT)
    part = V.to_manifold(mesh)
    assert part.status() == m.Error.NoError

    obstacles = {name: V.load(name)[1] for name in ('carrier', 'seed-slide-cover', 'audio-rear-panel')}
    obstacles.update({name: V.THT[name] for name in ('cv_jacks', 'pots', 'keys', 'toggles')})
    obstacles['knobs'] = V.KNOBS
    obstacles['audio plug barrels'] = C.B.plug_envelopes()['audio']
    floor = part.bounding_box()[2] - 0.1
    mx0, my0, _, mx1, my1, mz1 = part.bounding_box()
    test_window = C.B.box(mx0 - 0.1, my0 - 0.1, floor, mx1 - mx0 + 0.2, my1 - my0 + 0.2, 80)

    result = {'status': 'DIGITALLY_VERIFIED / PHYSICAL FIT NOT_MEASURED', 'mm3_contact_tolerance': V.TOUCH}
    checks = result['obstacles'] = {}
    for name, fixed in obstacles.items():
        clipped = fixed ^ test_window
        shadow = insertion_shadow(clipped, floor, mz1 + 40) if not clipped.is_empty() else clipped
        clash = V.overlap(part, shadow)
        checks[name] = dict(seated_intersection_mm3=round(V.overlap(part, fixed), 6),
                            straight_insertion_intersection_mm3=round(clash, 6))
        assert clash <= V.TOUCH, (name, clash)

    shell = obstacles['carrier']
    shifts = {'right': (0.6, 0, 0), 'left': (-0.6, 0, 0), 'front': (0, 0.6, 0),
              'rear': (0, -0.6, 0), 'past_depth_stop': (0, 0, -0.3)}
    result['blocked_shifts_mm3'] = {}
    for name, shift in shifts.items():
        clash = V.overlap(part.translate(shift), shell)
        assert clash > V.TOUCH
        result['blocked_shifts_mm3'][name] = round(clash, 6)

    cv_cut = V.LV['roof_inner'] - 0.2
    x0, _, _, x1, y1, _ = original_cv.bounding_box()
    y0 = C.B.q('outer')[1]
    cv_zone = C.B.box(x0 - 0.1, y0 - 0.1, 0, x1 - x0 + 0.2, y1 - y0 - 0.1, cv_cut)
    new_cv = reference ^ cv_zone
    old_cv = original_cv ^ cv_zone
    cv_delta = (old_cv - new_cv).volume() + (new_cv - old_cv).volume()
    assert cv_delta <= V.TOUCH
    result['cv_guide_region_volume_difference_mm3'] = round(cv_delta, 6)

    engraving_z = C.wordmark().bounding_box()
    locator_zone = C.B.box(mx0 - 0.1, my1 - 8, 0, mx1 - mx0 + 0.2, 8.2, engraving_z[2] - 0.1)
    old_locator = original_control ^ locator_zone
    new_locator = reference ^ locator_zone
    locator_delta = (old_locator - new_locator).volume() + (new_locator - old_locator).volume()
    assert locator_delta <= V.TOUCH
    result['front_locator_region_volume_difference_mm3'] = round(locator_delta, 6)

    # 3MF and STL share the same exterior bed plane. Check nonzero area of both
    # materials at that plane and a solid roof after the orange inlay ends.
    flower = C.B.cover_inlay(reference)
    at_top = V.LV['cover_top'] - 0.00005
    result['bed_contact_mm2'] = {'total': round(reference.slice(at_top).area(), 3),
                                 'flower': round(flower.slice(at_top).area(), 3)}
    result['wordmark_width_mm'] = round(engraving_z[3] - engraving_z[0], 3)
    result['stl_size_mm'] = [round(float(v), 4) for v in mesh.extents]
    assert result['bed_contact_mm2']['total'] > 10000 and result['bed_contact_mm2']['flower'] > 100
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stl', type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.stl), indent=2))
