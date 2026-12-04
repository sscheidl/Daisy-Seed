"""Slice V4.1 and V4.2 tray/carrier with Bambu Studio and inspect the layers.

Digital print-readiness check only; it is not a printed or measured result.
Profiles: Bambu Lab X2D 0.4 nozzle, 0.20mm Standard @BBL X2D, Classic and
Arachne wall generators. The G-code is evaluated around the MIDI opening and
the volume-wheel niche: extrusion inside the three former webs, isolated short
extrusion islands and the narrowest extrusion width in that region.

Environment:
  BAMBU_STUDIO   command that starts the Bambu Studio CLI, split with shlex.
                 '{workdir}' is replaced with the working directory, e.g.
                 'dbus-run-session -- flatpak run --filesystem={workdir}
                 --command=bambu-studio com.bambulab.BambuStudio'
                 or '"C:/Program Files/Bambu Studio/bambu-studio.exe"'.
  BAMBU_PROFILES the system profile folder 'profiles/BBL' of that install.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
OUT=ROOT/'full-v4.2'
WORK=REPO/'build/v4.2/slicer'
VERSIONS={'4.1':ROOT/'full-v4.1','4.2':OUT}
MACHINE='Bambu Lab X2D 0.4 nozzle'
PROCESS='0.20mm Standard @BBL X2D'
# Filament family of the parts in the V4 order; it does not change geometry.
FILAMENTS={'tray':'Bambu PETG Basic @BBL X2D 0.4 nozzle','carrier':'Bambu ASA @BBL X2D 0.4 nozzle'}
GENERATORS=['classic','arachne']
OVERRIDES={'curr_bed_type':'Textured PEI Plate','enable_support':'1','support_type':'tree(auto)'}
SKIP=('Custom','Support','Prime tower','Skirt','Brim','Undefined','Wipe')
CLUSTER_GAP=0.6      # mm; separate extrusions closer than this are joined
ISOLATED_LENGTH=10.  # mm; an island with less total extrusion is reported
SAMPLE=0.2           # mm; spacing of points sampled along each extrusion


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def profiles(folder):
    index={}
    for kind in ['machine','process','filament']:
        for path in (folder/kind).rglob('*.json'):
            try: data=json.loads(path.read_text(encoding='utf8'))
            except (ValueError,UnicodeDecodeError): continue
            if 'name' in data: index[(kind,data['name'])]=(data,path)
    def flat(kind,name,used):
        data,path=index[(kind,name)]; used.append(dict(name=name,file=path.relative_to(folder).as_posix(),sha256=sha(path)))
        out=flat(kind,data['inherits'],used) if data.get('inherits') else {}
        out.update(data); return out
    return flat


def write_profile(flat,kind,name,path,extra=None):
    used=[]; data=flat(kind,name,used); data.pop('inherits',None)
    data['from']='user' if kind=='process' else 'system'
    data.update(extra or {})
    path.write_text(json.dumps(data,indent=1)+'\n',encoding='utf8')
    return used


def parse(gcode,skip=SKIP):
    """Return model extrusion segments (layer, z, feature, width, x0, y0, x1, y1)."""
    segs=[]; layer=-1; z=0.; feature=''; width=0.; x=y=0.; absolute=True
    num=re.compile(r'([XYZEIJF])(-?\d*\.?\d+)')
    for line in gcode.splitlines():
        if line.startswith(';'):
            if line.startswith('; CHANGE_LAYER'): layer+=1
            elif line.startswith('; Z_HEIGHT:'): z=float(line.split(':')[1])
            elif line.startswith('; FEATURE:'): feature=line.split(':',1)[1].strip()
            elif line.startswith('; LINE_WIDTH:'): width=float(line.split(':')[1])
            continue
        code=line.split(';',1)[0].strip()
        if not code: continue
        word=code.split()[0]
        if word=='G90': absolute=True; continue
        if word=='G91': absolute=False; continue
        if word not in ('G0','G1','G2','G3'): continue
        values={k:float(v) for k,v in num.findall(code)}
        nx=values.get('X',x if absolute else 0.); ny=values.get('Y',y if absolute else 0.)
        if not absolute: nx+=x; ny+=y
        # A positive E without XY travel only re-primes after a retraction.
        moved=abs(nx-x)>1e-9 or abs(ny-y)>1e-9 or word in ('G2','G3')
        extruding=values.get('E',0.)>0 and moved and layer>=0 and not feature.startswith(skip)
        if extruding:
            if word in ('G2','G3') and 'I' in values and 'J' in values:
                cx,cy=x+values['I'],y+values['J']; r=math.hypot(x-cx,y-cy)
                a0=math.atan2(y-cy,x-cx); a1=math.atan2(ny-cy,nx-cx)
                if word=='G2':
                    while a1>=a0: a1-=2*math.pi
                else:
                    while a1<=a0: a1+=2*math.pi
                steps=max(1,int(abs(a1-a0)*r/0.3))
                px,py=x,y
                for i in range(1,steps+1):
                    a=a0+(a1-a0)*i/steps; qx,qy=cx+r*math.cos(a),cy+r*math.sin(a)
                    segs.append((layer,z,feature,width,px,py,qx,qy)); px,py=qx,qy
            else:
                segs.append((layer,z,feature,width,x,y,nx,ny))
        x,y=nx,ny
    return segs


def clusters(segs):
    parent=list(range(len(segs)))
    def find(i):
        while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
        return i
    grid={}; points=[]
    for i,s in enumerate(segs):
        x0,y0,x1,y1=s[4:8]; n=max(1,int(math.hypot(x1-x0,y1-y0)/SAMPLE))
        for k in range(n+1):
            px,py=x0+(x1-x0)*k/n,y0+(y1-y0)*k/n
            points.append((px,py,i)); grid.setdefault((int(px//CLUSTER_GAP),int(py//CLUSTER_GAP)),[]).append(len(points)-1)
    for (cx,cy),items in grid.items():
        near=[p for dx in (-1,0,1) for dy in (-1,0,1) for p in grid.get((cx+dx,cy+dy),())]
        for a in items:
            ax,ay,ai=points[a]
            for b in near:
                bx,by,bi=points[b]
                if bi!=ai and (ax-bx)**2+(ay-by)**2<=CLUSTER_GAP**2:
                    ra,rb=find(ai),find(bi)
                    if ra!=rb: parent[ra]=rb
    groups={}
    for i in range(len(segs)): groups.setdefault(find(i),[]).append(i)
    return list(groups.values())


def analyse(segs,meta,stl_bounds,p):
    q=lambda k:p['case'][k]['value']
    # Map installed physical XY to G-code XY. Centres of the extrusion and
    # STL bounding boxes coincide; the half line-width insets cancel.
    xs=[c for s in segs for c in (s[4],s[6])]; ys=[c for s in segs for c in (s[5],s[7])]
    dx=(min(xs)+max(xs))/2-(stl_bounds[0][0]+stl_bounds[1][0])/2
    dy=(min(ys)+max(ys))/2-(stl_bounds[0][1]+stl_bounds[1][1])/2
    dz=-meta['installed_z_offset']
    a=q('midi_port_size'); zlo=q('midi_axis_z')-a/2; zhi=zlo+a
    x0,y0,w,d=q('outer'); face=x0+w; wall_in=face-q('wall')
    axes=q('midi_axes_y'); niche=q('wheel_niche')
    webs=[(f'former 1 mm divider {i}',ya+a/2,yb-a/2) for i,(ya,yb) in enumerate(zip(axes,axes[1:]),1)]
    webs.append(('former residual web to wheel niche',axes[-1]+a/2,niche[0]))
    web_length={}; half=p['print_check']['layer_height']['value']/2
    for label,ya,yb in webs:
        total=0.
        for s in segs:
            # Z_HEIGHT is the layer top; count layers whose middle lies
            # strictly inside the opening height, not the sill or lintel.
            mx,my=(s[4]+s[6])/2-dx,-((s[5]+s[7])/2-dy); mz=s[1]-half-dz
            if wall_in<=mx<=face and ya<=my<=yb and zlo<mz-1e-3 and mz+1e-3<zhi: total+=math.hypot(s[6]-s[4],s[7]-s[5])
        web_length[label]=round(total,3)
    # Region: MIDI hood right side, opening and wheel niche (source Y).
    core=(q('midi_hood')[0],face+1,q('midi_opening_y')[0]-2,niche[1]+2)
    pad=10.
    def inside(s,box):
        # Bounding-box overlap, so long moves crossing the box are included.
        ax,bx=sorted((s[4]-dx,s[6]-dx)); ay,by=sorted((-(s[5]-dy),-(s[7]-dy)))
        return bx>=box[0] and ax<=box[1] and by>=box[2] and ay<=box[3]
    outer_box=(core[0]-pad,core[1]+pad,core[2]-pad,core[3]+pad)
    by_layer={}
    for s in segs:
        if inside(s,outer_box): by_layer.setdefault(s[0],[]).append(s)
    isolated=[]; widths={}; core_length=0.
    for layer,items in sorted(by_layer.items()):
        for s in items:
            if inside(s,core):
                core_length+=math.hypot(s[6]-s[4],s[7]-s[5])
                kind='wall' if 'wall' in s[2] else 'infill'
                if kind not in widths or s[3]<widths[kind]['width_mm']:
                    widths[kind]=dict(width_mm=s[3],feature=s[2],installed_z_mm=round(s[1]-dz,3),
                        source_xy_mm=[round((s[4]+s[6])/2-dx,2),round(-((s[5]+s[7])/2-dy),2)])
        for group in clusters(items):
            pts=[(c-dx,-(e-dy)) for i in group for c,e in ((items[i][4],items[i][5]),(items[i][6],items[i][7]))]
            gx=[t[0] for t in pts]; gy=[t[1] for t in pts]
            touches=min(gx)<=outer_box[0]+CLUSTER_GAP or max(gx)>=outer_box[1]-CLUSTER_GAP or min(gy)<=outer_box[2]+CLUSTER_GAP or max(gy)>=outer_box[3]-CLUSTER_GAP
            length=sum(math.hypot(items[i][6]-items[i][4],items[i][7]-items[i][5]) for i in group)
            hit=any(inside(items[i],core) for i in group)
            if hit and not touches and length<ISOLATED_LENGTH:
                isolated.append(dict(layer=layer,print_z_mm=round(items[group[0]][1],3),
                    installed_z_mm=round(items[group[0]][1]-dz,3),
                    source_x_mm=[round(min(gx),3),round(max(gx),3)],source_y_mm=[round(min(gy),3),round(max(gy),3)],
                    extrusion_mm=round(length,3),features=sorted({items[i][2] for i in group})))
    return dict(gcode_to_installed_offset_xy_mm=[round(-dx,4),round(dy,4)],
        web_zone_extrusion_mm=web_length,core_region_source_xy_mm=[round(c,3) for c in core],
        core_region_extrusion_mm=round(core_length,1),core_narrowest_extrusion=widths,
        isolated_islands=isolated),(dx,dy,dz)


def lintel_support(gcode,offset,p):
    # Support below the MIDI hood lintel over the shared opening (carrier).
    q=lambda k:p['case'][k]['value']; dx,dy,dz=offset
    a=q('midi_port_size'); top=q('midi_axis_z')+a/2; lo,hi=q('midi_opening_y')
    x0,_,w,_=q('outer'); face=x0+w; out={}
    for s in parse(gcode,skip=tuple(x for x in SKIP if x!='Support')):
        mx,my=(s[4]+s[6])/2-dx,-((s[5]+s[7])/2-dy); z=s[1]-dz
        if face-q('wall')<=mx<=face and lo<=my<=hi and z<=top and s[2].startswith('Support'):
            out[s[2]]=out.get(s[2],0.)+math.hypot(s[6]-s[4],s[7]-s[5])
    return {k:round(v,1) for k,v in sorted(out.items())}


def preview(results,path,p):
    # Top views of one layer per part around the MIDI opening, in source
    # coordinates: Y toward the player downward, X (MIDI side) to the right.
    q=lambda k:p['case'][k]['value']
    layers={'tray':3.0,'carrier':15.0}
    x_lo,x_hi=q('midi_hood')[0]-1,q('outer')[0]+q('outer')[2]+1; y_lo,y_hi=q('midi_opening_y')[0]-4,q('wheel_niche')[1]+2
    scale=7; tile_w=int((x_hi-x_lo)*scale)+90; tile_h=int((y_hi-y_lo)*scale)+90
    keys=[(v,part,g) for part in ['tray','carrier'] for v in VERSIONS for g in GENERATORS]
    cols=4; img=Image.new('RGB',(cols*tile_w+20,2*tile_h+120),'white'); draw=ImageDraw.Draw(img)
    try: font=ImageFont.truetype('DejaVuSans.ttf',16); title=ImageFont.truetype('DejaVuSans-Bold.ttf',20)
    except OSError: font=title=ImageFont.load_default()
    draw.text((20,12),'Bambu Studio G-code: X2D, 0.4 mm nozzle, 0.20 mm layers',fill='#172d3d',font=title)
    draw.text((20,40),'MIDI opening (right wall) and wheel niche, top view; red circle = isolated island; digital, NOT MEASURED',fill='#486272',font=font)
    for k,(v,part,g) in enumerate(keys):
        r=results[(v,part,g)]; segs,(dx,dy,dz)=r['segments'],r['offset']
        target=layers[part]; zs=sorted({s[1] for s in segs},key=lambda z:abs(z-dz-target))
        z=zs[0]; ox,oy=(k%cols)*tile_w+30,(k//cols)*tile_h+140
        draw.text((ox,oy-48),f'V{v} {part}',fill='#172d3d',font=title)
        draw.text((ox,oy-22),f'{g}, installed Z {z-dz:.1f} mm',fill='#486272',font=font)
        draw.rectangle([ox,oy,ox+(x_hi-x_lo)*scale,oy+(y_hi-y_lo)*scale],outline='#c8d0d6')
        for label,yy in [('niche',q('wheel_niche')[0])]:
            yy=oy+(yy-y_lo)*scale; draw.line([ox,yy,ox+(x_hi-x_lo)*scale,yy],fill='#e4b46a',width=1)
        for s in segs:
            if abs(s[1]-z)>1e-6: continue
            ax,ay=s[4]-dx,-(s[5]-dy); bx,by=s[6]-dx,-(s[7]-dy)
            if not (x_lo<=ax<=x_hi and y_lo<=ay<=y_hi and x_lo<=bx<=x_hi and y_lo<=by<=y_hi): continue
            colour='#b8392b' if s[2].startswith(('Outer','Overhang')) else '#2f6f8f' if 'wall' in s[2] else '#7f8c95'
            draw.line([ox+(ax-x_lo)*scale,oy+(ay-y_lo)*scale,ox+(bx-x_lo)*scale,oy+(by-y_lo)*scale],
                      fill=colour,width=max(1,round(s[3]*scale)))
        for item in r['analysis']['isolated_islands']:
            if abs(item['print_z_mm']-z)<1e-6:
                ix,iy=item['source_x_mm'][0],item['source_y_mm'][0]
                draw.ellipse([ox+(ix-x_lo)*scale-9,oy+(iy-y_lo)*scale-9,ox+(ix-x_lo)*scale+9,oy+(iy-y_lo)*scale+9],outline='#d10000',width=3)
    path.parent.mkdir(parents=True,exist_ok=True); img.save(path,optimize=True)


def main():
    command=os.environ.get('BAMBU_STUDIO'); folder=os.environ.get('BAMBU_PROFILES')
    if not command or not folder: raise SystemExit(__doc__)
    folder=Path(folder); p=json.loads((ROOT/'v4-parameters.json').read_text(encoding='utf8'))
    # SLICER_REUSE=1 re-evaluates existing G-code without slicing again.
    reuse=os.environ.get('SLICER_REUSE')=='1' and WORK.exists()
    if not reuse:
        if WORK.exists(): shutil.rmtree(WORK)
        WORK.mkdir(parents=True)
    flat=profiles(folder); used={}
    used['machine']=write_profile(flat,'machine',MACHINE,WORK/'machine.json')
    for part,name in FILAMENTS.items(): used['filament_'+part]=write_profile(flat,'filament',name,WORK/f'filament-{part}.json')
    for g in GENERATORS: used['process_'+g]=write_profile(flat,'process',PROCESS,WORK/f'process-{g}.json',dict(OVERRIDES,wall_generator=g))
    base=shlex.split(command.replace('{workdir}',str(WORK)))
    version=subprocess.run(base+['--help'],capture_output=True,text=True).stdout
    version=next((line.strip().rstrip(':') for line in version.splitlines() if line.startswith('BambuStudio')),'unknown')
    import trimesh
    results={}; report=[]
    for v,folder_v in VERSIONS.items():
        manifest=json.loads((folder_v/'manifest.json').read_text(encoding='utf8'))
        for part in ['tray','carrier']:
            meta=manifest['parts'][part]; stl=folder_v/meta['file']
            mesh=trimesh.load(stl,force='mesh'); bounds=mesh.bounds.tolist()
            for g in GENERATORS:
                job=WORK/f'v{v}-{part}-{g}'
                if reuse and sha(job/(part+'.stl'))==meta['sha256']: run=None
                else:
                    job.mkdir(exist_ok=True); shutil.copy(stl,job/(part+'.stl'))
                    settings=f'{WORK/"machine.json"};{WORK/("process-"+g+".json")}'
                    run=subprocess.run(base+['--slice','0','--load-settings',settings,
                        '--load-filaments',str(WORK/f'filament-{part}.json'),'--outputdir',str(job),str(job/(part+'.stl'))],
                        capture_output=True,text=True,cwd=job)
                gcode=job/'plate_1.gcode'
                if not gcode.exists(): raise SystemExit(f'Slicing failed: {job}\n{run and run.stdout[-2000:]}')
                sliced=json.loads((job/'result.json').read_text(encoding='utf8'))['sliced_plates'][0]
                segs=parse(gcode.read_text(encoding='utf8',errors='replace'))
                analysis,offset=analyse(segs,meta,bounds,p)
                if part=='carrier':
                    analysis['support_below_midi_lintel_mm']=lintel_support(gcode.read_text(encoding='utf8',errors='replace'),offset,p)
                results[(v,part,g)]=dict(segments=segs,offset=offset,analysis=analysis)
                report.append(dict(version=v,part=part,wall_generator=g,stl_sha256=meta['sha256'],
                    gcode_sha256=sha(gcode),layers=1+max(s[0] for s in segs),
                    estimated_time_s=round(sliced['total_predication']),
                    filament_g=round(sum(f['total_used_g'] for f in sliced['filaments']),2),
                    warning=sliced.get('warning_message',''),**analysis))
                print(v,part,g,analysis['web_zone_extrusion_mm'],len(analysis['isolated_islands']),analysis['core_narrowest_extrusion'])
    def row(v,part,g): return next(r for r in report if (r['version'],r['part'],r['wall_generator'])==(v,part,g))
    checks=[]
    for part in ['tray','carrier']:
        for g in GENERATORS:
            new=row('4.2',part,g); old=row('4.1',part,g)
            checks.append(dict(part=part,wall_generator=g,
                v42_web_zone_extrusion_zero=all(x==0 for x in new['web_zone_extrusion_mm'].values()),
                v42_isolated_islands=len(new['isolated_islands']),
                v41_web_zone_extrusion_mm=old['web_zone_extrusion_mm'],
                v41_isolated_islands=len(old['isolated_islands'])))
    passed=all(c['v42_web_zone_extrusion_zero'] and c['v42_isolated_islands']==0 for c in checks)
    image=OUT/'images/v4.2-slicer-layers.png'; preview(results,image,p)
    data=dict(generated_at_utc=datetime.now(timezone.utc).isoformat(),passed=passed,hardware='NOT MEASURED',
        meaning='Bambu Studio CLI slicing of the actual STLs and G-code inspection; no printed part was examined.',
        bambu_studio=version,machine=MACHINE,process=PROCESS,filaments=FILAMENTS,process_overrides=OVERRIDES,
        wall_generators=GENERATORS,profile_chain=used,
        method=dict(cluster_gap_mm=CLUSTER_GAP,isolated_length_mm=ISOLATED_LENGTH,sample_mm=SAMPLE,
            skipped_features=list(SKIP),region='MIDI hood right side from its left wall to the outer face, source Y from the opening start -2 mm to the wheel niche end +2 mm, all layers'),
        checks=checks,runs=report,preview=image.relative_to(OUT).as_posix(),
        script_sha256=sha(Path(__file__)),parameters_sha256=sha(ROOT/'v4-parameters.json'))
    (OUT/'slicer-check.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps(dict(passed=passed,checks=checks),indent=1))
    if not passed: raise SystemExit(1)


if __name__=='__main__': main()
