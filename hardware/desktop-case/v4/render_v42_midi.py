"""Right-side elevation of the MIDI wall from the actual V4.1 and V4.2 STLs.

Only the outer right wall slab (installed X from the inner wall face to the
outer face) is projected, so the openings are visible. Viewer at +X looking
toward -X: physical +Y (rear, audio) points right, +Z up.
"""
import json
from pathlib import Path

import manifold3d as m
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from validate_v4_coupons import to_solid

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'full-v4.2'
VERSIONS=[('V4.1',ROOT/'full-v4.1'),('V4.2',OUT)]
COLOURS={'tray':('#9aa7b0','#3e4f5b'),'carrier':('#e9eef1','#243b4c')}


def wall_projection(folder,name,p):
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    meta=manifest['parts'][name]
    mesh=trimesh.load(folder/meta['file'],force='mesh'); mesh.apply_translation((0,0,meta['installed_z_offset']))
    x0,_,w,_=p['case']['outer']['value']; face=x0+w; inner=face-p['case']['wall']['value']
    slab=to_solid(mesh)^m.Manifold.cube((face-inner+1,400,200)).translate((inner,-200,-100))
    # (x, y, z) -> (y, z, x): projecting along the new Z views the wall from +X.
    side=slab.transform([[0,1,0,0],[0,0,1,0],[1,0,0,0]])
    return m.CrossSection(side.project().to_polygons(),m.FillRule.Positive)


def main():
    p=json.loads((ROOT/'v4-parameters.json').read_text(encoding='utf8'))
    q=lambda k:p['case'][k]['value']
    x0,y0,w,d=q('outer')
    y_lo,y_hi=-(y0+d)-2,-y0+2; z_lo,z_hi=-16,27
    scale=7; pad=70; tile_h=int((z_hi-z_lo)*scale)
    width=int((y_hi-y_lo)*scale)+2*pad; height=2*(tile_h+110)+80
    img=Image.new('RGB',(width,height),'white'); draw=ImageDraw.Draw(img)
    try:
        font=ImageFont.truetype('DejaVuSans.ttf',18); title=ImageFont.truetype('DejaVuSans-Bold.ttf',24)
    except OSError: font=title=ImageFont.load_default()
    draw.text((pad,18),'Right wall seen from the MIDI side (+X), actual STLs, installed position',fill='#172d3d',font=title)
    draw.text((pad,52),'Front/player left, rear/audio right. Tray grey, carrier light. Nominal, NOT MEASURED.',fill='#486272',font=font)
    a=q('midi_port_size'); zlo=q('midi_axis_z')-a/2; zhi=zlo+a; lo,hi=q('midi_opening_y')
    niche=q('wheel_niche')
    for row,(label,folder) in enumerate(VERSIONS):
        oy=110+row*(tile_h+110)
        X=lambda y:pad+(y-y_lo)*scale
        Y=lambda z:oy+(z_hi-z)*scale
        draw.text((pad,oy-34),label+(': three 23 mm cuts, two 1 mm dividers, 0.2 mm web' if label=='V4.1' else ': one shared MIDI opening, Y 8.8-80.0 mm, Z -1.5 to +21.5 mm'),fill='#172d3d',font=font)
        for name in ['tray','carrier']:
            fill,edge=COLOURS[name]
            for poly in wall_projection(folder,name,p).to_polygons():
                pts=[(X(u),Y(v)) for u,v in np.asarray(poly)]
                draw.polygon(pts,fill=fill,outline=edge)
        for z in [zlo,zhi]:
            draw.line([X(-hi)-8,Y(z),X(-lo)+8,Y(z)],fill='#c0392b',width=1)
        draw.text((X(-hi)+8,Y(zhi)+6),'MIDI opening',fill='#c0392b',font=font)
        draw.text((X(-niche[1])+8,Y(q('wheel_window_z')[1])+6),'wheel niche',fill='#9a6a1b',font=font)
    img.save(OUT/'images/v4.2-midi-opening.png',optimize=True)
    print('Wrote',OUT/'images/v4.2-midi-opening.png')


if __name__=='__main__': main()
