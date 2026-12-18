"""Write a two-material cover model with one shared print pose."""
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from package_v4 import xml


def write_3mf(path, meshes, placement, *, parts=(('Cover', 0), ('Flower', 1)),
              title='Daisy Desktop V5 Control Cover', blockers=()):
    assert len(meshes) == len(parts)
    model = xml('model', unit='millimeter')
    resources = xml('resources')
    model.append(resources)
    assembly_id = str(len(parts) + len(blockers) + 1)
    colors_id = str(len(parts) + len(blockers) + 2)
    colors = xml('basematerials', id=colors_id)
    for (name, _), color in zip(parts, ('#202020', '#F08422')):
        colors.append(xml('base', name=name, displaycolor=color))
    resources.append(colors)
    components = xml('components')
    config = ET.Element('config')
    settings = ET.SubElement(config, 'object', id=assembly_id)
    ET.SubElement(settings, 'metadata', key='name', value=title)
    model_parts = [(name, material, mesh) for (name, material), mesh in zip(parts, meshes)]
    model_parts.extend((name, None, mesh) for name, mesh in blockers)
    for index, (name, material, mesh) in enumerate(model_parts, 1):
        obj = xml('object', id=str(index), type='model', name=name)
        if material is not None:
            obj.set('pid', colors_id)
            obj.set('pindex', str(material))
        vertices = xml('vertices')
        triangles = xml('triangles')
        vertices.extend(xml('vertex', x=f'{x:.8f}', y=f'{y:.8f}', z=f'{z:.8f}') for x, y, z in mesh.vertices)
        triangles.extend(xml('triangle', v1=str(i), v2=str(j), v3=str(k)) for i, j, k in mesh.faces)
        geometry = xml('mesh')
        geometry.extend([vertices, triangles])
        obj.append(geometry)
        resources.append(obj)
        components.append(xml('component', objectid=str(index)))
        subtype = 'support_blocker' if material is None else 'normal_part'
        part = ET.SubElement(settings, 'part', id=str(index), subtype=subtype)
        ET.SubElement(part, 'metadata', key='name', value=name)
        if material is not None:
            ET.SubElement(part, 'metadata', key='extruder', value=str(material + 1))
    assembly = xml('object', id=assembly_id, type='model', name=title)
    assembly.append(components)
    resources.append(assembly)
    build = xml('build')
    x, y = placement
    build.append(xml('item', objectid=assembly_id, transform=f'1 0 0 0 1 0 0 0 1 {x:.8f} {y:.8f} 0'))
    model.append(build)

    rels = ET.Element('Relationships', xmlns='http://schemas.openxmlformats.org/package/2006/relationships')
    ET.SubElement(rels, 'Relationship', Target='/3D/3dmodel.model', Id='rel0',
                  Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
    types = ET.Element('Types', xmlns='http://schemas.openxmlformats.org/package/2006/content-types')
    for ext, mime in (('rels', 'application/vnd.openxmlformats-package.relationships+xml'),
                      ('model', 'application/vnd.ms-package.3dmanufacturing-3dmodel+xml'),
                      ('config', 'application/xml')):
        ET.SubElement(types, 'Default', Extension=ext, ContentType=mime)
    with ZipFile(path, 'w') as archive:
        for name, element in (('[Content_Types].xml', types), ('_rels/.rels', rels),
                              ('3D/3dmodel.model', model), ('Metadata/model_settings.config', config)):
            archive.writestr(ZipInfo(name), ET.tostring(element, encoding='utf-8', xml_declaration=True),
                             compress_type=ZIP_DEFLATED)
