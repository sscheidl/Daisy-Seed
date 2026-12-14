"""Blender renders of the Daisy Desktop V5 prototype from the exported STLs.

Every image is rendered from the print-pose STL files listed in manifest.json,
placed with their recorded print->installed transform. Nothing is remodelled
here. Reference envelopes (PCB, Seed, fasteners, assumed knobs) are simplified
nominal boxes and are labelled as such in V5.md.

Run (Blender 5.x):
  blender -b -P hardware/desktop-case/v5/render_v5.py -- [--quick] [--only id,id] [--out DIR]
"""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = '--quick' in ARGS
ONLY = ARGS[ARGS.index('--only') + 1].split(',') if '--only' in ARGS else None
OUT = Path(ARGS[ARGS.index('--out') + 1]) if '--out' in ARGS else ROOT / 'renders'

COLORS = {
    'tray': (0.050, 0.055, 0.065), 'carrier': (0.110, 0.120, 0.135), 'seed-slide-cover': (0.85, 0.36, 0.05),
    'cv-cover-block': (0.05, 0.42, 0.45), 'control-cover-block': (0.62, 0.60, 0.55), 'audio-rear-panel': (0.55, 0.12, 0.10),
    'pcb-board': (0.02, 0.22, 0.08), 'pcb-smd-boxes': (0.30, 0.30, 0.30), 'pcb-tht-nominal': (0.035, 0.035, 0.04),
    'seed-module': (0.75, 0.62, 0.08), 'fasteners-metal': (0.80, 0.80, 0.82), 'supports-nylon': (0.92, 0.92, 0.86),
    'knobs-ASSUMED': (0.25, 0.25, 0.60), 'plugs-rear-side-ASSUMED': (0.55, 0.50, 0.12), 'plugs-cv-ASSUMED': (0.60, 0.20, 0.45),
    'coupon-fastening-upper': (0.42, 0.45, 0.50), 'coupon-fastening-lower': (0.20, 0.22, 0.26),
}
STROKE = json.loads((ROOT / 'v5-parameters.json').read_text(encoding='utf8'))['lid']['stroke']['value']
METAL = {'fasteners-metal'}
CASE = ['tray', 'carrier', 'seed-slide-cover', 'audio-rear-panel']
REFS = ['pcb-board', 'pcb-smd-boxes', 'pcb-tht-nominal', 'seed-module', 'fasteners-metal', 'supports-nylon']
MODES = {
    'developer': CASE + REFS + ['knobs-ASSUMED'],
    'play': CASE + ['cv-cover-block'] + REFS + ['knobs-ASSUMED'],
    'closed': CASE + ['cv-cover-block', 'control-cover-block'] + REFS + ['knobs-ASSUMED'],
    'shell-only': ['carrier'],
    'developer-plugs': CASE + REFS + ['knobs-ASSUMED', 'plugs-rear-side-ASSUMED', 'plugs-cv-ASSUMED'],
    'closed-plugs': CASE + ['cv-cover-block', 'control-cover-block'] + REFS + ['plugs-rear-side-ASSUMED'],
    'printed': CASE + ['cv-cover-block', 'control-cover-block'],
    'coupon': ['coupon-fastening-upper', 'coupon-fastening-lower'],
    'coupon-upper': ['coupon-fastening-upper'],
}
# installed frame: +X right, +Y rear, +Z up; source Y of the PCB = -installed Y
EXPLODE = {'tray': (0, 0, -32), 'carrier': (0, 0, 18), 'seed-slide-cover': (0, -14, 52), 'cv-cover-block': (0, 0, 52),
           'control-cover-block': (0, -6, 86), 'audio-rear-panel': (0, 46, 6), 'fasteners-metal': (0, 0, -6),
           'supports-nylon': (0, 0, -6), 'knobs-ASSUMED': (0, 0, 28)}

# id, mode, view direction (camera position relative to target), options
VIEWS = [
    ('01-closed-front-left', 'closed', (-0.55, -0.80, 0.62), {}),
    ('02-closed-rear-right', 'closed', (0.55, 0.85, 0.55), {}),
    ('03-play-front-left', 'play', (-0.55, -0.80, 0.62), {}),
    ('04-developer-front-left', 'developer', (-0.55, -0.80, 0.62), {}),
    ('05-developer-front-right', 'developer', (0.60, -0.80, 0.62), {}),
    ('06-developer-rear-left', 'developer', (-0.55, 0.85, 0.55), {}),
    ('07-top-developer', 'developer', (0, 0, 1), {'up': (0, 1, 0)}),
    ('08-top-closed', 'closed', (0, 0, 1), {'up': (0, 1, 0)}),
    ('09-front-play', 'play', (0, -1, 0), {}),
    ('10-rear-play', 'play', (0, 1, 0), {}),
    ('11-left-play', 'play', (-1, 0, 0), {}),
    ('12-right-play', 'play', (1, 0, 0), {}),
    ('13-bottom', 'play', (0, 0, -1), {'up': (0, 1, 0)}),
    ('14-exploded', 'closed', (-0.55, -0.80, 0.50), {'explode': True}),
    ('15-shell-underside', 'shell-only', (-0.45, -0.60, -0.75), {}),
    ('16-pot1-niche', 'developer', (0.35, -0.75, 0.70), {'focus': ((20, -100, -2), (100, -40, 30))}),
    ('17-seed-bay-open', 'developer', (-0.50, -0.70, 0.75), {'hide': ['seed-slide-cover'], 'focus': ((-6, -92, -2), (64, -56, 28))}),
    ('18-seed-bay-open-top', 'developer', (0, 0, 1), {'up': (0, 1, 0), 'hide': ['seed-slide-cover'], 'focus': ((-6, -92, -2), (70, -40, 28))}),
    ('19-developer-plugs-rear-left', 'developer-plugs', (-0.55, 0.85, 0.55), {}),
    ('34-closed-plugs-front-right', 'closed-plugs', (0.60, -0.80, 0.62), {}),
    ('35-seed-lid-slid-open', 'developer', (-0.50, -0.70, 0.75), {'move': {'seed-slide-cover': (0, -STROKE, 0)}, 'focus': ((-6, -100, -2), (70, -50, 30))}),
    ('36-seed-lid-lifted', 'developer', (-0.50, -0.70, 0.75), {'move': {'seed-slide-cover': (0, -STROKE, 16)}, 'focus': ((-6, -100, -2), (70, -50, 44))}),
    # sections: cut = (axis, coordinate, side kept: +1 keeps the larger coordinates)
    ('37-section-H2-detail', 'play', (-1, 0, 0), {'cut': ('x', 5.0, 1), 'focus': ((5, -121, -16), (12, -89, 27))}),
    ('38-section-H4-detail', 'play', (1, 0, 0), {'cut': ('x', 192.0, -1), 'focus': ((185, -121, -16), (192, -89, 27))}),
    ('20-section-H1-H2-x5', 'play', (-1, 0, 0), {'cut': ('x', 5.0, 1)}),
    ('21-section-H3-H4-x192', 'play', (1, 0, 0), {'cut': ('x', 192.0, -1)}),
    ('22-section-H3-detail', 'play', (1, 0, 0), {'cut': ('x', 192.0, -1), 'focus': ((185, -22, -16), (192, 10, 27))}),
    ('23-section-H1-detail', 'play', (-1, 0, 0), {'cut': ('x', 5.0, 1), 'focus': ((5, -22, -16), (12, 10, 27))}),
    ('24-section-pot1-y56', 'play', (0, -1, 0), {'cut': ('y', -56.0, 1), 'focus': ((-5, -56, -16), (110, -50, 30))}),
    ('25-section-seed-usb-y74', 'play', (0, -1, 0), {'cut': ('y', -73.7, 1), 'focus': ((-5, -73.7, -16), (75, -70, 30))}),
    ('26-section-supports-y93', 'play', (0, -1, 0), {'cut': ('y', -93.0, 1)}),
    ('27-section-cv-guides-y3', 'play', (0, 1, 0), {'cut': ('y', -3.0, -1), 'focus': ((60, -10, -16), (145, -3.0, 30))}),
    ('28-section-plate-neck-x100', 'play', (-1, 0, 0), {'cut': ('x', 100.0, 1), 'focus': ((100, -48, -16), (106, 10, 30))}),
    ('29-section-plate-rib-x27', 'play', (-1, 0, 0), {'cut': ('x', 27.0, 1), 'focus': ((27, -48, -16), (33, 10, 30))}),
    ('30-section-seed-long-x27', 'closed', (-1, 0, 0), {'cut': ('x', 27.0, 1)}),
    ('31-section-cover-x112', 'closed', (-1, 0, 0), {'cut': ('x', 112.3, 1)}),
    ('32-section-lid-tab-y76', 'play', (0, -1, 0), {'cut': ('y', -76.0, 1), 'focus': ((-6, -76, 4), (60, -70, 28))}),
    ('39-fastening-coupon-pair', 'coupon', (-0.60, -0.70, 0.55), {'move': {'coupon-fastening-upper': (0, 0, 12)}}),
    ('40-fastening-coupon-upper-underside', 'coupon-upper', (-0.55, -0.50, -0.75), {}),
    ('41-fastening-coupon-section-x192', 'coupon', (-1, 0, 0), {'cut': ('x', 192.0, 1)}),
    ('42-j7-guide-underside', 'shell-only', (-0.20, -0.45, -0.85), {'focus': ((-5, -52, -1), (16, -30, 20))}),
    ('43-section-j7-y41', 'play', (0, -1, 0), {'cut': ('y', -41.09, 1), 'focus': ((-5, -41.09, -16), (30, -38, 30))}),
    ('33-section-closed-iso-y56', 'closed', (-0.45, -0.85, 0.55), {'cut': ('y', -56.0, 1)}),
]


def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = 0.35 if name in METAL else 0.62
    bsdf.inputs['Metallic'].default_value = 0.9 if name in METAL else 0.0
    return mat


def load_parts():
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf8'))
    objects = {}
    for name, part in manifest['parts'].items():
        bpy.ops.wm.stl_import(filepath=str(ROOT / part['file']))
        ob = bpy.context.selected_objects[0]
        ob.name = name
        ob.matrix_world = Matrix(part['print_to_installed'])
        ob.data.materials.append(material(name, COLORS.get(name, (0.5, 0.5, 0.5))))
        objects[name] = ob
    bpy.context.view_layer.update()
    return objects


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for engine in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    if scene.render.engine == 'CYCLES':
        scene.cycles.samples = 24 if QUICK else 64
        scene.cycles.use_denoising = True
    else:
        try:
            scene.eevee.taa_render_samples = 16 if QUICK else 64
            scene.eevee.use_raytracing = True
        except AttributeError:
            pass
    scene.render.resolution_x, scene.render.resolution_y = (1000, 700) if QUICK else (1800, 1260)
    scene.render.image_settings.file_format = 'JPEG'     # 38 shaded views: PNG would add about 48 MB to the repository
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('World')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.93, 0.94, 0.96, 1)
    bg.inputs['Strength'].default_value = 0.55
    scene.world = world
    return scene


def add_light(kind, rot, energy, name):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    if kind == 'SUN':
        data.angle = math.radians(12)
    ob = bpy.data.objects.new(name, data)
    ob.rotation_euler = rot
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bounds(objs):
    pts = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def aim(cam, direction, lo, hi, up=None, margin=1.10):
    scene = bpy.context.scene
    d = Vector(direction).normalized()
    centre = (lo + hi) / 2
    z = d
    upv = Vector(up) if up else Vector((0, 0, 1))
    x = upv.cross(z).normalized()
    y = z.cross(x).normalized()
    rot = Matrix((x, y, z)).transposed()
    corners = [Vector((a, b, c)) for a in (lo.x, hi.x) for b in (lo.y, hi.y) for c in (lo.z, hi.z)]
    w = max(abs((p - centre).dot(x)) for p in corners) * 2
    h = max(abs((p - centre).dot(y)) for p in corners) * 2
    aspect = scene.render.resolution_x / scene.render.resolution_y
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(w, h * aspect) * margin
    cam.data.clip_start, cam.data.clip_end = 1, 5000
    cam.matrix_world = Matrix.Translation(centre + d * 1500) @ rot.to_4x4()


def cut_objects(objs, axis, coord, keep):
    """Boolean-remove the half space that is not kept. Returns the temporary objects."""
    idx = 'xyz'.index(axis)
    size = 2000
    bpy.ops.mesh.primitive_cube_add(size=size)
    cutter = bpy.context.active_object
    loc = [0, 0, 0]
    loc[idx] = coord - keep * size / 2
    cutter.location = loc
    cutter.hide_render = True
    cap = material('cut', (0.9, 0.9, 0.9))
    for ob in objs:
        mod = ob.modifiers.new('section', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.object = cutter
        try:
            mod.solver = 'EXACT'
        except TypeError:
            pass
    return cutter


def uncut(objs, cutter):
    for ob in objs:
        for mod in list(ob.modifiers):
            ob.modifiers.remove(mod)
    bpy.data.objects.remove(cutter, do_unlink=True)


def main():
    scene = setup_scene()
    objects = load_parts()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    key = add_light('SUN', (math.radians(48), math.radians(8), math.radians(-28)), 3.6, 'key')
    add_light('SUN', (math.radians(62), 0, math.radians(140)), 1.5, 'fill')
    add_light('SUN', (math.radians(160), 0, math.radians(20)), 1.2, 'under')
    OUT.mkdir(parents=True, exist_ok=True)
    home = {name: ob.matrix_world.copy() for name, ob in objects.items()}
    for vid, mode, direction, opt in VIEWS:
        if ONLY and not any(vid.startswith(o) for o in ONLY):
            continue
        visible = [n for n in MODES[mode] if n not in opt.get('hide', [])]
        for name, ob in objects.items():
            ob.hide_render = name not in visible
            ob.matrix_world = home[name]
            if opt.get('explode') and name in EXPLODE:
                ob.matrix_world = Matrix.Translation(EXPLODE[name]) @ home[name]
            if name in opt.get('move', {}):
                ob.matrix_world = Matrix.Translation(opt['move'][name]) @ home[name]
        bpy.context.view_layer.update()
        shown = [objects[n] for n in visible]
        cutter = None
        if 'cut' in opt:
            cutter = cut_objects(shown, *opt['cut'])
        lo, hi = bounds(shown)
        if 'cut' in opt:
            axis, coord, keep = opt['cut']
            i = 'xyz'.index(axis)
            if keep > 0:
                lo[i] = coord
            else:
                hi[i] = coord
        if 'focus' in opt:
            lo, hi = Vector(opt['focus'][0]), Vector(opt['focus'][1])
        aim(cam, direction, lo, hi, opt.get('up'))
        scene.render.filepath = str(OUT / (vid + '.jpg'))
        bpy.ops.render.render(write_still=True)
        if cutter:
            uncut(shown, cutter)
        print('rendered', vid, flush=True)


main()
