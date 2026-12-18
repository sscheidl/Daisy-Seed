"""Build the one-piece optional Daisy Desktop V5 control and CV/Gate cover."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import manifold3d as m
import numpy as np
import trimesh

import build_v5 as B
from cover_3mf import write_3mf


NAME = 'daisys-lab-combined-cover'
LABEL = "Daisy's Lab"
TITLE = "Daisy's Lab – Control and CV/Gate Cover"
LETTER_HEIGHT = 10.0  # Including the descender of y.
LETTER_DEPTH = 0.45


def wordmark(depth=LETTER_DEPTH):
    """Recess centered across the straight front face of the control skirt."""
    data = json.loads(Path(__file__).with_name('daisys-lab-outlines.json').read_text(encoding='utf8'))
    assert data['text'] == LABEL
    glyphs = m.CrossSection(data['contours'], m.FillRule.EvenOdd)
    gx0, gz0, gx1, gz1 = glyphs.bounds()
    s = LETTER_HEIGHT / (gz1 - gz0)
    x, y, w, d = B.q('outer')
    lv = B.levels()
    center_z = (lv['deck_top'] + 0.2 + lv['roof_top']) / 2
    face_y = y + d - B.b('cover', 'gap')
    glyphs = glyphs.translate((-(gx0 + gx1) / 2, -(gz0 + gz1) / 2))
    glyphs = glyphs.scale((s, s)).translate((x + w / 2, center_z))
    cut = B.ext(glyphs, 0, depth + B.E).rotate((90, 0, 0))
    return cut.translate((0, face_y + B.E, 0))


def combined_cover(engraving_depth=LETTER_DEPTH):
    lv = B.levels()
    _, _, control_outline = B.cover_plan()
    _, rear_y, _, _ = B.q('outer')
    band_front = B.b('body', 'band_front_y')
    px0, px1 = B.b('cv', 'pocket_x')
    gap = B.b('cv', 'block_gap')
    side, end = B.b('cv', 'block_wall')
    x0, x1 = px0 + gap, px1 - gap
    cv_outline = B.rect(x0, rear_y, x1, band_front)
    cv_walls = cv_outline - B.rect(x0 + side, rear_y + end, x1 - side, band_front - end)
    ceiling, top = B.b('cover', 'ceiling'), lv['cover_top']

    # Keep both original interfaces below the roofs. Raise the CV walls to the
    # shared roof instead of trapping material in a stacked pair of ceilings.
    cv_cut = lv['roof_inner'] - B.E
    original_cv = B.cv_block().trim_by_plane((0, 0, -1), -cv_cut)
    original_skirt = B.control_cover().trim_by_plane((0, 0, -1), -ceiling)
    walls = B.ext(cv_walls, cv_cut - B.E, ceiling + B.E)
    roof = B.stepped(control_outline + cv_outline, ceiling, top, B.b('body', 'top_chamfer'))
    cover = B.union([original_cv, original_skirt, walls, roof])
    return cover - wordmark(engraving_depth) if engraving_depth else cover


def native_project(geometry, settings, target, *, title=TITLE, overrides=None):
    """Apply the existing X2D project's printer and PLA settings to the new geometry."""
    with ZipFile(geometry) as raw, ZipFile(settings) as template, ZipFile(target, 'w') as archive:
        model = ET.fromstring(raw.read('3D/3dmodel.model'))
        ns = model.tag.split('}')[0][1:]
        ET.register_namespace('', ns)
        reference = ET.fromstring(template.read('3D/3dmodel.model'))
        for i, element in enumerate(reference.findall(f'{{{ns}}}metadata')):
            model.insert(i, element)
        assembly_id = model.find(f'{{{ns}}}build/{{{ns}}}item').get('objectid')
        for obj in model.findall(f'.//{{{ns}}}object'):
            if obj.get('id') == assembly_id:
                obj.set('name', title)

        model_settings = ET.fromstring(raw.read('Metadata/model_settings.config'))
        model_settings.find("./object/metadata[@key='name']").set('value', title)
        reference_settings = ET.fromstring(template.read('Metadata/model_settings.config'))
        plate = reference_settings.find('plate')
        plate.find("./model_instance/metadata[@key='object_id']").set('value', assembly_id)
        model_settings.append(plate)

        project = json.loads(template.read('Metadata/project_settings.config'))
        project.update(enable_support='0')
        project.update(overrides or {})
        replacements = {
            '3D/3dmodel.model': ET.tostring(model, encoding='utf-8', xml_declaration=True),
            'Metadata/model_settings.config': ET.tostring(model_settings, encoding='utf-8', xml_declaration=True),
            'Metadata/project_settings.config': json.dumps(project, indent=2).encode('utf-8'),
        }
        # A settings template can also contain thumbnails and sliced toolpaths
        # for its own model. Only carry the metadata for the new model.
        for name in ('_rels/.rels', '[Content_Types].xml'):
            archive.writestr(ZipInfo(name), raw.read(name), compress_type=ZIP_DEFLATED)
        for name, contents in replacements.items():
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)


def export(cover, output, settings):
    output.mkdir(parents=True, exist_ok=True)
    assert cover.status() == m.Error.NoError and len(cover.decompose()) == 1
    raw = cover.simplify(B.a('general', 'mesh_simplify_tolerance')).to_mesh64()
    mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
    pose = B.rot_x(180) @ B.REFLECT
    mesh.apply_transform(pose)
    pose[:3, 3] -= mesh.bounds[0]
    mesh.apply_translation(-mesh.bounds[0])
    stl = trimesh.Trimesh(vertices=np.asarray(mesh.vertices, dtype=np.float32), faces=mesh.faces)
    triangles = stl.faces
    valid = (triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2]) & (triangles[:, 2] != triangles[:, 0])
    stl.update_faces(valid)
    stl.remove_unreferenced_vertices()
    assert stl.is_volume
    stl.export(output / f'{NAME}.stl')

    flower = B.cover_inlay(cover)
    meshes = []
    for solid in (cover - flower, flower):
        raw = solid.to_mesh64()
        part = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
        part.apply_transform(pose)
        part.vertices[abs(part.vertices) < 1e-6] = 0
        assert part.is_volume
        meshes.append(part)
    geometry = output / f'{NAME}.3mf'
    placement = np.array([138.25, 117.0]) - mesh.extents[:2] / 2
    write_3mf(geometry, meshes, placement)
    if settings:
        native_project(geometry, settings, output / f'{NAME}-X2D.3mf')
    return pose


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--x2d-template', type=Path)
    args = parser.parse_args()
    B.load()
    export(combined_cover(), args.output, args.x2d_template)
