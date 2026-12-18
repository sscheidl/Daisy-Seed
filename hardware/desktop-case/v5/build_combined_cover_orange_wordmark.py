"""Export and check the flush orange-wordmark variant of the V5 combined cover."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import manifold3d as m
import numpy as np
import trimesh

import build_combined_cover as C
import check_combined_cover as V
from build_rear_center import sha
from cover_3mf import write_3mf
import slicer_check_v5 as S

B = C.B
DEPTH = 1.0
PARTS = (('Black cover', 0), ('Orange flower', 1), ('Orange wordmark', 1))
OUT = B.ROOT / 'print' / 'daisys-lab-combined-cover-orange-wordmark.3mf'
REPORT = B.ROOT / 'combined-cover-orange-wordmark-check.json'
TITLE = "Daisy's Lab – Combined Cover with Orange Wordmark"
PLACEMENT_CENTER = np.array([138.25, 117.0])


def export(template):
    cover = C.combined_cover(engraving_depth=0.0)
    flower = B.cover_inlay(cover)
    letters = cover ^ C.wordmark(DEPTH)
    black = cover - flower - letters
    pose = B.rot_x(180) @ B.REFLECT
    size = np.subtract(cover.bounding_box()[3:], cover.bounding_box()[:3])
    x0, y0, _, _, _, z1 = cover.bounding_box()
    pose[:3, 3] = (-x0, -y0, z1)
    meshes = []
    for solid in (black, flower, letters):
        assert solid.status() == m.Error.NoError
        raw = solid.to_mesh64()
        mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
        mesh.apply_transform(pose)
        mesh.vertices[abs(mesh.vertices) < 1e-6] = 0
        assert mesh.is_volume
        meshes.append(mesh)
    with TemporaryDirectory() as temp:
        geometry, project = (Path(temp) / name for name in ('geometry.3mf', 'project.3mf'))
        write_3mf(geometry, meshes, PLACEMENT_CENTER - size[:2] / 2, parts=PARTS, title=TITLE)
        C.native_project(geometry, template, project, title=TITLE, overrides=dict(
            filament_colour=['#202020', '#F08422'], wall_generator='arachne',
            curr_bed_type='Textured PEI Plate', wipe_tower_x=['165'], wipe_tower_y=['196']))
        OUT.write_bytes(project.read_bytes())
    return cover, pose, size


def read_parts(path=OUT, parts=PARTS):
    """Read the exact serialized 3MF meshes and verify colour assignments."""
    with ZipFile(path) as archive:
        model = ET.fromstring(archive.read('3D/3dmodel.model'))
        config = ET.fromstring(archive.read('Metadata/model_settings.config'))
    ns = {'m': model.tag.split('}')[0][1:]}
    objects = model.findall('./m:resources/m:object', ns)
    colours = model.findall('./m:resources/m:basematerials/m:base', ns)
    assert [entry.get('displaycolor') for entry in colours] == ['#202020', '#F08422']
    packed_parts = config.findall("./object/part[@subtype='normal_part']")
    assert len(packed_parts) == len(parts)
    assert len({obj.get('id') for obj in objects}) == len(objects)
    assert [c.get('objectid') for c in objects[-1].findall('./m:components/m:component', ns)] == [
        obj.get('id') for obj in objects[:-1]]
    solids = {obj.get('id'): obj for obj in objects[:-1]}
    for part, (name, material) in zip(packed_parts, parts):
        obj = solids[part.get('id')]
        assert obj.get('name') == name and obj.get('pindex') == str(material)
        assert obj.get('id') == part.get('id')
        assert part.find("./metadata[@key='extruder']").get('value') == str(material + 1)
        mesh = obj.find('m:mesh', ns)
        vertices = [[float(v.get(axis)) for axis in 'xyz'] for v in mesh.findall('./m:vertices/m:vertex', ns)]
        faces = [[int(t.get(index)) for index in ('v1', 'v2', 'v3')] for t in mesh.findall('./m:triangles/m:triangle', ns)]
        yield m.Manifold(m.Mesh64(np.asarray(vertices), np.asarray(faces, dtype=np.uint64)))


def check(cover, pose, size):
    solids = list(read_parts())
    assert all(part.status() == m.Error.NoError and part.volume() > 0 for part in solids)
    black, flower, letters = solids
    total = B.union(solids)
    expected = cover.mirror((0, 0, 1)).translate(pose[:3, 3])
    eps = 0.0001  # mm³, 3MF vertices serialize to 8 decimal places.
    overlap = sum(part.volume() for part in solids) - total.volume()
    delta = (total - expected).volume() + (expected - total).volume()
    assert abs(overlap) <= eps and delta <= eps, (overlap, delta)
    assert len(total.decompose()) == 1

    x0, y0, z0, x1, y1, z1 = letters.bounding_box()
    face = size[1] - B.b('cover', 'gap')
    assert abs(y1 - face) < 1e-6 and abs(y1 - y0 - DEPTH) < 1e-6
    # The same glyph solid translated inward must have black backing behind
    # the whole outline, including the thin strokes and punctuation.
    backing = B.b('cover', 'wall') - B.b('cover', 'gap') - DEPTH
    backing_probe = letters.translate((0, -backing + 1e-5, 0)) - letters
    assert (backing_probe - black).volume() <= eps
    flower_expected = B.cover_inlay(cover).mirror((0, 0, 1)).translate(pose[:3, 3])
    assert (flower_expected - flower).volume() + (flower - flower_expected).volume() <= eps

    with TemporaryDirectory() as temp:
        # Feed the exact recombined export to the existing cover fit check.
        path = Path(temp) / 'cover.stl'
        B.to_trimesh(total).export(path)
        fit = V.evaluate(path)
    return dict(status='DIGITALLY_VERIFIED', hardware='NOT_MEASURED', model_sha256=sha(OUT),
                print_size_mm=[round(float(v), 4) for v in size],
                wordmark_size_mm=[round(x1 - x0, 4), round(z1 - z0, 4)],
                wordmark_depth_mm=round(y1 - y0, 6), continuous_black_backing_mm=round(backing, 4),
                front_step_mm=round(y1 - face, 6), orange_wordmark_components=len(letters.decompose()),
                wordmark_volume_mm3=round(letters.volume(), 4),
                shared_volume_mm3=round(abs(overlap), 7), combined_shape_delta_mm3=round(delta, 7),
                fit=fit)


def inspect_slice():
    exe = Path(os.environ.get('BAMBU_STUDIO', S.DEFAULT_EXE))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        run = subprocess.run([str(exe), '--slice', '1', '--arrange', '0',
                              '--outputdir', str(work), str(OUT)],
                             cwd=work, capture_output=True, text=True, timeout=300)
        result_path = work / 'result.json'
        if run.returncode or not result_path.exists():
            details = result_path.read_text(encoding='utf8') if result_path.exists() else run.stderr
            raise RuntimeError(f'Bambu Studio returned {run.returncode}\n{details}')
        result = json.loads(result_path.read_text(encoding='utf8'))
        plate, = result['sliced_plates']
        text = (work / 'plate_1.gcode').read_text(encoding='utf8', errors='replace')

    assert not plate['warning_message']
    assert [filament['id'] for filament in plate['filaments'] if filament['main_used_g'] > 0] == [1, 2]
    tool, tagged = 0, []
    for line in text.splitlines():
        selection = re.match(r'^T([01])(?: |$)', line)
        if selection:
            tool = int(selection[1])
        if tool == 1 and line == '; FEATURE: Outer wall':
            line = '; FEATURE: Orange outer wall'
        tagged.append(line)
    segments = S.s4.parse('\n'.join(tagged),
                          skip=tuple(t for t in S.s4.SKIP if t not in ('Prime tower', 'Support')))
    assert all(not part[2].startswith('Support') for part in segments)
    orange = np.array([(z, (x0 + x1) / 2, (y0 + y1) / 2)
                       for _, z, feature, _, x0, y0, x1, y1 in segments if feature == 'Orange outer wall'])
    box = plate['objects'][0]['bbox']
    letters = list(read_parts())[-1].translate((box['x'], box['y'], 0))
    # Look for orange outer-wall paths at the face of every separate glyph
    # component. Half a layer accounts for G-code Z being the top of the bead.
    half_layer = result['layer_height'] / 2
    hits = []
    for component in sorted(letters.decompose(), key=lambda solid: solid.bounding_box()[::2]):
        x0, _, z0, x1, y1, z1 = component.bounding_box()
        mask = ((orange[:, 0] - half_layer >= z0) & (orange[:, 0] - half_layer <= z1)
                & (orange[:, 1] >= x0) & (orange[:, 1] <= x1) & (orange[:, 2] >= y1 - 0.48))
        hits.append(int(np.count_nonzero(mask)))
    assert all(hits), hits
    assert min(min(s[4], s[6]) for s in segments) >= S.BED[0]
    assert max(max(s[4], s[6]) for s in segments) <= S.BED[2]
    assert min(min(s[5], s[7]) for s in segments) >= S.BED[1]
    assert max(max(s[5], s[7]) for s in segments) <= S.BED[3]
    return dict(bambu_studio=S.studio_version(exe), machine=S.MACHINE, process=S.PROCESS,
                filament=S.FILAMENT, layer_height_mm=round(result['layer_height'], 2),
                estimated_time_s=round(plate['total_predication']),
                material_g=[round(item['total_used_g'], 2) for item in plate['filaments']],
                prime_tower_height_mm=max(s[1] for s in segments if s[2] == 'Prime tower'),
                orange_face_paths_per_component=hits, support_extrusion_mm=0, warning='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--x2d-template', type=Path, default=OUT,
                        help='Two-material X2D project. The delivered 3MF can serve as its own template.')
    parser.add_argument('--slice', action='store_true', help='Slice the saved project and write the validation report.')
    args = parser.parse_args()
    result = check(*export(args.x2d_template))
    if args.slice:
        result['slice'] = inspect_slice()
        REPORT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))
