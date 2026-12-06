"""Independent validation of actual full-case STL/SVG files, not CAD helpers.

All probe meshes are written and reimported before intersection. Nominal model
clearance does not establish physical fit, strength or exact HYCW USB support.
"""
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import manifold3d as m
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'full-v4.2'
V4_ARCHIVE=ROOT/'full'
V41_ARCHIVE=ROOT/'full-v4.1'
sys.path.insert(0,str(ROOT.parent))
from check_stl_orientation import winding
from validate_v4_coupons import source_box, source_cylinder, to_solid


class Validation:
    def __init__(self):
        self.p=json.loads((ROOT/'v4-parameters.json').read_text(encoding='utf8'))
        self.manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
        self.meshes={}; self.solids={}; self.parts={}; self.probes={}; self.checks=[]; self.orientation={}
        self.probe_dir=ROOT.parents[2]/'build/v4.2/probes'
        self.probe_dir.mkdir(parents=True,exist_ok=True)
        self.tol=self.v('general','collision_tolerance')
        for name,meta in self.manifest['parts'].items():
            path=OUT/meta['file']; mesh=trimesh.load(path,force='mesh')
            components=len(to_solid(mesh).decompose())
            integrity=bool(mesh.is_watertight and mesh.is_winding_consistent and mesh.volume>0 and components==1 and abs(mesh.bounds[0,2])<1e-5)
            self.parts[name]=dict(file=meta['file'],sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                closed=bool(mesh.is_watertight),outward=bool(mesh.is_winding_consistent and mesh.volume>0),
                components=components,print_size_mm=mesh.extents.round(5).tolist(),passed=integrity)
            mesh.apply_translation((0,0,meta['installed_z_offset']))
            self.meshes[name]=mesh; self.solids[name]=to_solid(mesh)

    def v(self,g,k): return self.p[g][k]['value']
    def q(self,k): return self.v('case',k)

    def probe(self,name,mesh):
        path=self.probe_dir/(name+'.stl'); mesh.export(path)
        loaded=trimesh.load(path,force='mesh')
        assert loaded.is_watertight and loaded.is_winding_consistent and loaded.volume>0,name
        solid=to_solid(loaded)
        self.probes[name]=dict(file=path.relative_to(ROOT.parents[2]).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        return solid

    def box(self,name,*args): return self.probe(name,source_box(*args))
    def cylinder(self,name,*args,**kwargs): return self.probe(name,source_cylinder(*args,**kwargs))

    def test(self,group,label,probe,names=None,expected_clear=True):
        if names is None: names=list(self.parts)
        for name in names:
            vol=max(0.,float((self.solids[name]^probe).volume()))
            self.checks.append(dict(group=group,probe=label,part=name,intersection_mm3=round(vol,7),
                required_clear=expected_clear,passed=vol<self.tol if expected_clear else True))

    def blocked(self,group,label,probe,name):
        # Touch protection: the rejection probe must hit material, not pass.
        vol=max(0.,float((self.solids[name]^probe).volume()))
        self.checks.append(dict(group=group,probe=label,part=name,intersection_mm3=round(vol,7),
            required_clear=False,required_blocked=True,passed=vol>=self.tol))

    def landmarks(self):
        p=self.p; l=self.manifest['levels_pcb_relative']; z=(l['lower_bottom']+l['lower_top'])/2
        markers={}
        for name,meta in self.manifest['parts'].items():
            a=meta['marker_source']; physical=lambda x:[x[0],-x[1],x[2]]
            markers[name]=[('ID opening/material',physical(a['void']),physical(a['solid']))]
        # Literal PCB landmarks independent of the constructor's coordinate
        # mapping, plus adjacent material: an outside void cannot pass alone.
        x0,y0,w,d=self.q('outer')
        tray_z=2
        markers['tray'] += [('right wheel',(198.5,-91.6,tray_z),(198.5,-108,tray_z)),
            ('left USB',(-3,-41.09,1.68),(-3,-55,1.68)),
            ('rear audio',(39.915,7,2),(90,7,2))]
        markers['tray'] += [('Seed intake vent',(-3,-58,2.9),(-3,-60,2.9))]
        # V4.2: the former dividers and the residual web are open; the
        # tray wall below the shared MIDI opening is still material.
        markers['tray'] += [('former MIDI divider 1',(198,-32.3,2),(198,-32.3,-5)),
            ('former MIDI divider 2',(198,-56.3,2),(198,-56.3,-5)),
            ('former residual web to wheel niche',(196.8,-79.9,3),(196.8,-79.9,-5))]
        markers['carrier'] += [('former MIDI divider 1 in hood',(198,-32.3,15),(198,-32.3,23)),
            ('former MIDI divider 2 in hood',(198,-56.3,15),(198,-56.3,23)),
            ('MIDI hood front post',(198,-10,15),(198,-8.2,15)),
            ('MIDI hood rear post',(198,-79.9,15),(198,-81,15))]
        markers['carrier'] += [('S1',(69,-85,8.5),(73,-85,8.5)),
            ('D1 behind S1',(69,-78,8.5),(72,-78,8.5)),
            ('closed wheel roof',(198.5,-91.6,4),(198.5,-91.6,8.5)),
            ('Seed roof vent',(33,-74,18),(35,-74,18))]
        panel_y=-(3.5-self.q('rear_plate_thickness')/2)
        markers['rear-panel'] += [('J4 axis',(39.915,panel_y,8.14),(53,panel_y,8.14))]
        # With the return removed, the 0.035 mm depth step still fixes the
        # panel's Y orientation. Sample just inside the left exterior face.
        markers['rear-panel'] += [('J4 side of depth step',(30,-1.48,12),(30,-1.52,12))]
        markers['rear-panel'] += [('central fastener left',(80.5,-2.535,16),(85,-2.535,16)),
            ('central fastener right',(124.5,-2.535,16),(120,-2.535,16))]
        markers['carrier'] += [('joined CV pocket rear',(117.35,-15.8,8),(117.35,-23.6,8)),
            ('joined CV pocket front',(117.35,-31.4,8),(117.35,-39,8))]
        for name in ['lower-acrylic','upper-acrylic','paper']:
            meta=self.manifest['parts'][name]; zz=meta['installed_z_offset']+self.meshes[name].extents[2]/2
            markers[name]+=[('S1 / web',(69,-85,zz),(73,-85,zz))]
        for name,pairs in markers.items():
            mesh=self.meshes[name]; tests=[]
            for label,empty,filled in pairs:
                a,b=winding(mesh,empty),winding(mesh,filled)
                tests.append(dict(landmark=label,void=empty,material=filled,void_winding=round(a,7),material_winding=round(b,7),passed=bool(abs(a)<1e-4 and abs(b-1)<1e-4)))
            mirror=mesh.copy(); mirror.apply_transform(np.array([[1,0,0,0],[0,-1,0,float(mesh.bounds[:,1].sum())],[0,0,1,0],[0,0,0,1]]))
            rejected=not all(abs(winding(mirror,empty))<1e-4 and abs(winding(mirror,filled)-1)<1e-4 for _,empty,filled in pairs)
            self.orientation[name]=dict(checks=tests,reflected_negative_control_rejected=bool(rejected),passed=all(t['passed'] for t in tests) and bool(rejected))

    def svg_checks(self):
        result={}
        for name,thickness in [('lower-acrylic',self.v('c5','lower_acrylic')),('upper-acrylic',self.v('c5','upper_acrylic')),('paper',self.v('c5','paper'))]:
            path=OUT/'sheets'/(name+'.svg'); root=ET.fromstring(path.read_text(encoding='utf8')); polygons=[]
            for item in root.findall('{http://www.w3.org/2000/svg}path'):
                numbers=[float(x) for x in re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',item.attrib['d'])]
                polygons.append(np.asarray(numbers).reshape(-1,2))
            area=abs(sum(float(np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1)))/2 for a in polygons))
            actual_thickness=float(self.meshes[name].extents[2])
            mesh_area=float(self.meshes[name].volume)/actual_thickness
            def inside(point):
                x,y=point; crossings=0
                for poly in polygons:
                    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: crossings+=1
                return crossings%2==1
            holes=[]
            for i,(x,y) in enumerate(self.v('full_board','keys')):
                holes.append(dict(landmark=f'S{i+1}',passed=not inside((x,y)) and inside((x+4,y))))
            for i,(x,y) in enumerate(self.v('full_board','leds')):
                holes.append(dict(landmark=f'D{i+1}',passed=inside((x,y))==(name!='paper')))
            for group in ['pots','jacks','toggles','mounts']:
                for i,xy in enumerate(self.v('full_board',group)): holes.append(dict(landmark=group+str(i+1),passed=not inside(xy)))
            result[name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),svg_area_mm2=area,stl_area_mm2=mesh_area,
                delta_mm2=abs(area-mesh_area),thickness_delta_mm=abs(actual_thickness-thickness),
                landmarks=holes,passed=abs(area-mesh_area)<.01 and abs(actual_thickness-thickness)<self.v('general','mesh_simplify_tolerance') and all(x['passed'] for x in holes))
        return result

    def rear_fastener_checks(self):
        q=self.q; v=self.v
        for i,(x,z) in enumerate(q('rear_plate_mounts')):
            plane=q('audio_planes_y')[0 if x<q('rear_plate_step_x') else 1]
            face=plane-q('rear_plate_thickness'); head=v('screw','head_height')
            start=q('outer')[1]-q('rear_driver_reach')
            for label,y,d,length in [('head seated',face-head,v('screw','head_diameter'),head),
                ('head insertion',start,v('screw','head_diameter'),face-start),
                ('straight hex key',start,q('rear_driver_diameter'),face-start),
                ('shaft seated',face,v('screw','thread_diameter'),q('rear_mount_screw_length'))]:
                self.test('rear_fasteners',f'mount {i+1} {label}',
                    self.cylinder(f'rear-mount-{i+1}-{label.replace(" ","-")}',x,y,z,d,length,'y'))
            seat=plane+q('rear_mount_pad_length')-v('screw','nut_height')
            for label,length in [('nut seated',v('screw','nut_height')),
                ('nut insertion',v('screw','nut_height')+q('rear_nut_insertion_distance'))]:
                # A real hexagonal envelope, independently constructed in the
                # physical frame; a circular probe would not fit a hex pocket.
                mesh=trimesh.creation.cylinder(radius=v('screw','nut_af')/math.sqrt(3),height=length,sections=6)
                mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi/6,[0,0,1]))
                mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0]))
                mesh.apply_translation((x,-seat-length/2,z))
                self.test('rear_fasteners',f'mount {i+1} {label}',
                    self.probe(f'rear-mount-{i+1}-{label.replace(" ","-")}',mesh))

    def paired_jack_checks(self):
        q=self.q; l=self.manifest['levels_pcb_relative']; e=self.v('general','csg_margin')
        width,depth=q('jack_body_pocket')
        for y in sorted({xy[1] for xy in self.v('full_board','jacks')}):
            x1,x2=sorted(xy[0] for xy in self.v('full_board','jacks') if xy[1]==y)[-2:]
            self.test('paired_jacks','shared pocket Y'+str(y),self.box('paired-jack-pocket-'+str(y),
                x1-width/2+e,y+q('jack_body_offset_y')+e,l['deck_bottom']+e,
                x2-x1+width-2*e,depth-2*e,q('skin')-2*e))

    def rear_panel_revision_checks(self):
        q=self.q
        panel=self.solids['rear-panel']
        carrier=self.solids['carrier']
        archive=json.loads((V4_ARCHIVE/'manifest.json').read_text(encoding='utf8'))
        old_meta=archive['parts']['rear-panel']
        old_path=V4_ARCHIVE/old_meta['file']
        assert hashlib.sha256(old_path.read_bytes()).hexdigest()==old_meta['sha256']
        old_mesh=trimesh.load(old_path,force='mesh')
        old_mesh.apply_translation((0,0,old_meta['installed_z_offset']))
        old=to_solid(old_mesh)

        # Measure the two rear roof edges from the installed carrier mesh.
        xy_tol=self.v('general','mesh_simplify_tolerance')
        roof=(q('rear_plate_top')+q('audio_inner_roof')+q('wall'))/2
        sections=[np.asarray(poly) for poly in carrier.slice(roof).to_polygons()]
        rear_hoods=[xy for xy in sections if abs(xy[:,1].max()+q('outer')[1])<xy_tol]
        assert len(rear_hoods)==2
        left=min(xy[:,0].min() for xy in rear_hoods)
        right=max(xy[:,0].max() for xy in rear_hoods)
        x0,x1=self.meshes['rear-panel'].bounds[:,0]
        old_x0,old_x1=old_mesh.bounds[:,0]
        t=q('rear_plate_thickness')
        bottom,top=q('rear_plate_bottom'),q('rear_plate_top')
        step=q('rear_plate_step_x')
        spans=list(zip((left,step),(step,right),q('audio_planes_y')[:2]))
        clipping=m.Manifold()
        for i,(lo,hi,seat) in enumerate(spans,1):
            clipping+=to_solid(source_box(lo,seat-t,bottom,hi-lo,t,top-bottom))
            # Sweep the unperforated panel envelope. This includes every
            # intermediate Z of the panel/PCB drop and the carrier drop.
            low=self.meshes['carrier'].bounds[0,2]
            # Carrier-relative panel motion is downward. Tray-relative panel
            # motion starts above the tray, whose rim is below panel top.
            sweep_low=min(low,bottom)
            sweep_top=max(top,self.meshes['tray'].bounds[1,2])
            down=self.box(f'carrier-drop-panel-envelope-{i}',lo,seat-t,sweep_low,hi-lo,t,top-sweep_low)
            up=self.box(f'tray-drop-panel-envelope-{i}',lo,seat-t,bottom,hi-lo,t,sweep_top-bottom)
            self.test('panel_installation',f'lower carrier over panel span {i}',down,['carrier'])
            self.test('panel_installation',f'lower PCB with panel into tray, span {i}',up,['tray'])

        # The axial path of each ferrule through its opening on the bare PCB
        # is the full occupied length from the tip back to the seating face.
        for i,(x,seat) in enumerate(zip(q('audio_axis_x'),q('audio_planes_y')),1):
            length=self.v('c1','nose_length')
            probe=self.cylinder(f'audio-ferrule-{i}',x,seat-length,self.v('c1','axis_z'),
                                q('audio_ferrule_diameter'),length,'y')
            self.test('panel_installation',f'axial slide over audio ferrule {i}',probe,['rear-panel'])

        # Compare actual STLs. Clipping the archived panel down to the two
        # flat spans must preserve the holes, seats, left edge and witness.
        expected=old^clipping
        missing=max(0.,float((expected-panel).volume()))
        added=max(0.,float((panel-expected).volume()))
        old_drop_collision=max(0.,float((old^carrier.translate((0,0,10))).volume()))
        new_drop_collision=max(0.,float((panel^carrier.translate((0,0,10))).volume()))
        bore_ligament=x1-max(q('audio_axis_x'))-self.v('c1','hole')/2
        preserved=[name for name,meta in self.parts.items()
                   if meta['sha256']==archive['parts'][name]['sha256']]
        passed=(abs(x0-left)<xy_tol and abs(x1-right)<xy_tol
                and abs(old_x0-left)<xy_tol and old_x1-right>xy_tol
                and bore_ligament>xy_tol
                and missing+added<self.tol and old_drop_collision>self.tol
                and new_drop_collision<self.tol
                and set(preserved)==set(self.parts)-{'rear-panel','tray','carrier'})
        self.panel_revision=dict(passed=bool(passed),
            old_panel_stl_sha256=old_meta['sha256'],
            installed_carrier_hood_edges_x_mm=[round(float(left),4),round(float(right),4)],
            v4_panel_edges_x_mm=old_mesh.bounds[:,0].round(4).tolist(),
            v41_panel_edges_x_mm=self.meshes['rear-panel'].bounds[:,0].round(4).tolist(),
            right_trim_mm=round(float(old_x1-x1),4),
            old_right_overhang_mm=round(float(old_x1-right),4),
            new_right_overhang_mm=round(float(x1-right),4),
            rightmost_bore_ligament_mm=round(float(bore_ligament),4),
            removed_volume_mm3=round(float(old.volume()-panel.volume()),6),
            missing_from_expected_mm3=round(missing,7),added_to_expected_mm3=round(added,7),
            carrier_drop_z_offset_mm=10,
            v4_carrier_drop_collision_mm3=round(old_drop_collision,6),
            v41_carrier_drop_collision_mm3=round(new_drop_collision,6),
            stls_byte_identical_to_v4=preserved)

    def thin_features(self,solid,z_offset,region,radius,erosion,min_extent,layer):
        # Slice the part in its print pose at layer centres. A morphological
        # opening with `radius` removes every strip narrower than 2*radius.
        # The residue is eroded by `erosion` and short pieces are discarded,
        # which suppresses polygonal corner artefacts. Region is installed XYZ.
        x0,x1,y0,y1,z0,z1=region; found=[]
        box=m.CrossSection.square((x1-x0,y1-y0)).translate((x0,y0))
        mesh_bottom=z0-z_offset
        z=layer/2+math.floor(max(0.,mesh_bottom)/layer)*layer
        while z+z_offset<=z1:
            if z+z_offset>=z0:
                section=solid.slice(float(z+z_offset))^box
                opened=section.offset(-radius,m.JoinType.Round).offset(radius,m.JoinType.Round)
                residue=(section-opened).offset(-erosion,m.JoinType.Miter)
                for poly in residue.to_polygons():
                    a=np.asarray(poly)
                    lo,hi=a.min(0),a.max(0)
                    if max(hi-lo)<min_extent: continue
                    found.append(dict(print_z_mm=round(float(z),3),installed_z_mm=round(float(z+z_offset),3),
                        x_mm=[round(float(lo[0]),3),round(float(hi[0]),3)],
                        y_mm=[round(float(lo[1]),3),round(float(hi[1]),3)]))
            z+=layer
        return found

    def midi_opening_revision_checks(self):
        q=self.q; e=self.v('general','csg_margin')
        a=q('midi_port_size'); zlo=q('midi_axis_z')-a/2; zhi=zlo+a
        lo,hi=q('midi_opening_y'); x0,y0,w,d=q('outer'); face=x0+w
        wall_in=face-q('wall')
        old={}
        archive=json.loads((V41_ARCHIVE/'manifest.json').read_text(encoding='utf8'))
        for name in ['tray','carrier']:
            meta=archive['parts'][name]; path=V41_ARCHIVE/meta['file']
            assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
            mesh=trimesh.load(path,force='mesh'); mesh.apply_translation((0,0,meta['installed_z_offset']))
            old[name]=(to_solid(mesh),meta['installed_z_offset'])
        # The complete shared opening through the right wall, both parts.
        opening=self.box('midi-shared-opening',q('midi_port_start_x')+e,lo+e,zlo+e,
                         face+1-q('midi_port_start_x')-e,hi-lo-2*e,a-2*e)
        self.test('midi_opening','shared opening through right wall',opening,['tray','carrier'])
        # The three former webs: 1 mm dividers and the 0.2 mm residual web.
        webs=[]
        axes=q('midi_axes_y')
        for i,(y_a,y_b) in enumerate(zip(axes,axes[1:]),1):
            webs.append((f'former 1 mm divider {i}',y_a+a/2,y_b-a/2))
        webs.append(('former residual web to wheel niche',axes[-1]+a/2,q('wheel_niche')[0]))
        web_report=[]
        for label,ya,yb in webs:
            probe=self.box('midi-'+label.replace(' ','-'),wall_in,ya,zlo+e,face+1-wall_in,yb-ya,a-2*e)
            self.test('midi_opening',label,probe,['tray','carrier'])
            v41=sum(max(0.,float((old[n][0]^probe).volume())) for n in old)
            v42=sum(max(0.,float((self.solids[n]^probe).volume())) for n in old)
            web_report.append(dict(web=label,y_mm=[round(ya,3),round(yb,3)],
                v41_material_mm3=round(v41,6),v42_material_mm3=round(v42,7),
                passed=bool(v41>self.tol and v42<self.tol)))
        # Layer-wise minimum-width check around the opening. V4.1 is the
        # negative control: it must report the residual web.
        layer=self.v('print_check','layer_height'); radius=self.v('print_check','min_feature_width')/2
        region=(q('midi_hood')[0]+q('midi_left_wall')+e,face+1,-hi-q('wheel_chamfer')-2,-lo+2,zlo,zhi)
        thin={}; old_thin={}
        for name in ['tray','carrier']:
            off=self.manifest['parts'][name]['installed_z_offset']
            args=(region,radius,self.v('print_check','erosion'),self.v('print_check','min_extent'),layer)
            thin[name]=self.thin_features(self.solids[name],off,*args)
            old_thin[name]=self.thin_features(old[name][0],old[name][1],*args)
        # Retained material beside the opening, measured in the actual carrier.
        section=self.solids['carrier'].slice((zlo+zhi)/2)^m.CrossSection.square((face-wall_in,d)).translate((wall_in,-(y0+d)))
        posts=sorted((round(float(np.asarray(p)[:,1].min()),3),round(float(np.asarray(p)[:,1].max()),3))
                     for p in section.to_polygons() if np.asarray(p)[:,1].max()<0 and np.asarray(p)[:,1].min()>-hi-5)
        changed=[n for n,meta in self.parts.items() if meta['sha256']!=archive['parts'][n]['sha256']]
        passed=(all(x['passed'] for x in web_report) and not thin['tray'] and not thin['carrier']
                and len(old_thin['tray'])>0 and sorted(changed)==['carrier','tray'])
        self.midi_revision=dict(passed=bool(passed),
            opening_y_mm=[lo,hi],opening_installed_z_mm=[zlo,zhi],opening_start_x_mm=q('midi_port_start_x'),
            webs=web_report,
            min_feature_check=dict(layer_height_mm=layer,min_feature_width_mm=2*radius,
                erosion_mm=self.v('print_check','erosion'),min_extent_mm=self.v('print_check','min_extent'),
                region_installed_xyz_mm=[round(float(x),3) for x in region],
                v42_findings=thin,v41_negative_control_findings=old_thin),
            carrier_hood_posts_physical_y_mm=posts,
            v41_base_stl_sha256={n:archive['parts'][n]['sha256'] for n in ['tray','carrier']},
            stls_changed_from_v41=changed,
            stls_byte_identical_to_v41=[n for n in self.parts if n not in changed])

    def run(self):
        v=self.v; q=self.q; l=self.manifest['levels_pcb_relative']
        for a,b in itertools.combinations(self.solids,2): self.test('assembly',a+' / '+b,self.solids[b],[a])
        pcb=to_solid(source_box(0,0,-v('board','thickness'),v('board','width'),v('board','depth'),v('board','thickness')))
        for x,y in v('full_board','mounts'):
            pcb-=to_solid(source_cylinder(x,y,-2*v('board','thickness'),v('board','mount_hole'),3*v('board','thickness')))
        raw=pcb.to_mesh(); pcb=self.probe('PCB',trimesh.Trimesh(vertices=np.asarray(raw.vert_properties)[:,:3],faces=np.asarray(raw.tri_verts),process=True))
        self.test('hardware','PCB',pcb)
        for item in self.p['modeled_component_boxes']['value']:
            self.test('modeled_components',item['ref'],self.box('model-'+item['ref'],*item['xyzwhd']))
        for i,(x,y) in enumerate(v('full_board','pots')):
            w,d,h=q('pot_body'); body=self.box('pot-body-'+str(i),x-w/2,y-d/2,0,w,d,h)
            self.test('controls','pot body '+str(i+1),body)
            shaft=self.cylinder('pot-shaft-'+str(i),x,y,h,q('pot_shaft_diameter'),q('pot_shaft_top')-h)
            self.test('controls','pot shaft '+str(i+1),shaft)
        for i,(x,y) in enumerate(v('full_board','keys')):
            for shape,cap,height in [('square',v('c2','square_cap'),v('c2','cap_height_square')),
                                      ('round',v('c2','round_cap'),v('c2','cap_height_round'))]:
                z=v('c2','cap_top')-height
                mesh=source_box(x-cap/2,y-cap/2,z,cap,cap,height) if shape=='square' else source_cylinder(x,y,z,cap,height)
                capsolid=self.probe(f'cap-{shape}-{i}',mesh)
                for state,dz in [('rest',0),('pressed',-v('c2','stroke'))]:
                    self.test('keys',f'S{i+1} {shape} {state}',capsolid.translate((0,0,dz)))
        for i,(x,y) in enumerate(v('full_board','leds')):
            w,d,h=v('board','led_size'); self.test('led','D'+str(i+1),self.box('LED-'+str(i),x-w/2,y-d/2,0,w,d,h))
            path=self.cylinder('LED-path-'+str(i),x,y,0,q('paper_led_hole'),l['upper_top'])
            self.test('led_paths','D'+str(i+1)+' vertical',path,['carrier','paper'])
        for i,(x,y) in enumerate(v('full_board','jacks')):
            w,d,h=q('jack_body'); self.test('jacks','body '+str(i),self.box('CV-body-'+str(i),x-w/2,y+q('jack_body_offset_y'),0,w,d,h))
            self.test('jacks','thread '+str(i),self.cylinder('CV-thread-'+str(i),x,y,h,v('screw','thread_diameter')*2,q('jack_thread_top')-h))
        for i,(x,y) in enumerate(v('full_board','toggles')):
            w,d,h=q('toggle_body'); self.test('toggles','body '+str(i),self.box('toggle-body-'+str(i),x-w/2,y-d/2,0,w,d,h))
            self.test('toggles','bushing '+str(i),self.cylinder('toggle-bushing-'+str(i),x,y,h,self.v('c2','square_cap'),q('toggle_bushing_top')-h))
            for angle in [-q('toggle_lean_degrees'),q('toggle_lean_degrees')]:
                mesh=source_cylinder(x,y,q('toggle_bushing_top'),q('toggle_lever_diameter'),q('toggle_lever_length'))
                matrix=trimesh.transformations.rotation_matrix(math.radians(angle),[1,0,0],point=[x,-y,q('toggle_bushing_top')])
                mesh.apply_transform(matrix)
                self.test('toggles','lever '+str(i)+' '+str(angle),self.probe(f'toggle-lever-{i}-{angle}',mesh))
        for i,(x,plane) in enumerate(zip(q('audio_axis_x'),q('audio_planes_y'))):
            w,d,h=q('audio_body')
            self.test('audio','jack body '+str(i),self.box('audio-body-'+str(i),x-w/2,plane,0,w,d,h))
            face=plane-v('c1','nose_length')
            self.test('access','audio plug '+str(i),self.cylinder('audio-plug-'+str(i),x,face-q('audio_plug_length'),v('c1','axis_z'),q('audio_plug_diameter'),q('audio_plug_length'),'y'))
            end=plane-q('rear_plate_thickness')
            self.test('tools','OD16 socket '+str(i),self.cylinder('socket-'+str(i),x,end-v('c1','socket_depth'),v('c1','axis_z'),v('c1','socket_diameter'),v('c1','socket_depth'),'y'))
        for i,y in enumerate(q('midi_axes_y')):
            x,w,d,h=q('midi_body'); self.test('midi','body '+str(i),self.box('MIDI-body-'+str(i),x,y-d/2,0,w,d,h))
            self.test('access','MIDI plug '+str(i),self.cylinder('MIDI-plug-'+str(i),q('midi_face_x'),y,q('midi_axis_z'),v('c3','midi_diameter'),v('c3','midi_length'),'x'))
        for key in ['j7','seed']:
            x,y,z=v('c4',key+'_center'); w,d,h=v('c4',key+'_shell')
            if key=='seed': z+=v('c4','seed_pcb_top')
            self.test('usb',key+' shell reference',self.box(key+'-shell',x-w/2,y-d/2,z-h/2,w,d,h))
            self.test('access',key+' full 12x6 plug',self.box(key+'-plug',x-w/2-q('usb_plug_length'),y-v('c4','plug_width')/2,z-v('c4','plug_height')/2,q('usb_plug_length'),v('c4','plug_width'),v('c4','plug_height')))
        # Official Seed3 FBX mesh bounds, independently transformed from its
        # source frame; the 9-mm module seating height remains an assumption.
        for i,item in enumerate(self.p['seed_model_boxes']['value']):
            self.test('seed_model',item['ref'],self.box('seed-'+str(i),*item['xyzwhd']))
        for i,(x,y) in enumerate(q('seed_buttons')):
            probe=self.cylinder('seed-service-'+str(i),x,y,q('seed_button_top'),q('service_finger_diameter'),q('seed_inner_roof')+q('wall')-q('seed_button_top'))
            self.test('access','Seed button '+str(i)+' cover removed',probe,[n for n in self.parts if n!='seed-service-cover'])
        wx,wy=v('c3','wheel_center'); radius=v('c3','wheel_radius'); rf=v('c3','finger_radius')
        self.test('wheel','flat disk',self.cylinder('wheel-disk',wx,wy,v('c3','wheel_z_bottom'),2*radius,v('c3','wheel_thickness')))
        for angle in v('c3','finger_angles'):
            rad=math.radians(angle); mesh=trimesh.creation.icosphere(subdivisions=4,radius=rf)
            mesh.apply_translation((wx+(radius+rf)*math.cos(rad),-(wy+(radius+rf)*math.sin(rad)),v('c3','wheel_z_bottom')+v('c3','wheel_thickness')/2))
            self.test('access','wheel finger '+str(angle),self.probe('wheel-finger-'+str(angle),mesh))
        self.test('headphone','body H5',self.box('headphone-body',*v('c3','headphone_body')))
        x,y,z=v('c3','headphone_axis')
        self.test('access','headphone full plug',self.cylinder('headphone-plug',x,y,z,v('c3','headphone_diameter'),v('c3','headphone_length'),'y'))
        sw,sd,sh=q('sd_card_size'); cy=q('sd_card_center_y'); cz=q('sd_card_z')
        for travel in [0,q('sd_eject_travel')]:
            self.test('access','microSD card '+str(travel),self.box('SD-card-'+str(travel),q('sd_card_face_x')-sw-travel,cy-sd/2,cz-sh/2,sw,sd,sh))
        self.test('access','microSD blunt tool',self.cylinder('SD-tool',-20,cy,cz,v('screw','thread_diameter'),22,'x'))
        postd=2*v('c5','post_af')/math.sqrt(3)
        for i,(x,y) in enumerate(v('full_board','mounts')):
            self.test('metal','lower spacer '+str(i),self.cylinder('lower-spacer-'+str(i),x,y,l['floor_top'],postd,v('c5','lower_post')))
            shims=v('c5','washers')*v('c5','washer_thickness')
            self.test('metal','upper spacer '+str(i),self.cylinder('upper-spacer-'+str(i),x,y,shims,postd,v('c5','upper_post')))
            self.test('metal','post shims '+str(i),self.cylinder('post-shims-'+str(i),x,y,0,v('c5','washer_od'),shims))
            self.test('access','Knurlie head '+str(i),self.cylinder('Knurlie-head-'+str(i),x,y,l['upper_top'],q('knurlie_head_diameter'),q('knurlie_head_height')+q('knurlie_washer')))
        # Vents: a small probe proves each slot is open through the wall, the
        # IP3X-sized rod must be rejected by the same slot (touch protection).
        x0=self.q('outer')[0]; wall=q('wall'); lo,hi=q('tray_vent_z'); zmid=(lo+hi)/2
        for y in q('tray_vent_y'):
            self.test('vents','tray intake open Y'+str(y),self.cylinder(f'vent-tray-open-{y}',x0-1,y,zmid,q('vent_open_probe_diameter'),wall+2,'x'))
            self.blocked('vents','tray intake rejects probe Y'+str(y),self.cylinder(f'vent-tray-probe-{y}',x0-1,y,zmid,q('vent_access_probe_diameter'),wall+2,'x'),'tray')
        y0,y1=q('seed_roof_vent_y'); roof=q('seed_inner_roof')
        for x in q('seed_roof_vent_x'):
            self.test('vents','Seed roof exhaust open X'+str(x),self.cylinder(f'vent-roof-open-{x}',x,(y0+y1)/2,roof-1,q('vent_open_probe_diameter'),wall+2))
            self.blocked('vents','Seed roof exhaust rejects probe X'+str(x),self.cylinder(f'vent-roof-probe-{x}',x,(y0+y1)/2,roof-1,q('vent_access_probe_diameter'),wall+2),'carrier')
        w=q('vent_slot_width')
        self.vent_area=dict(tray_intake_mm2=round(len(q('tray_vent_y'))*w*(hi-lo),3),
            seed_roof_exhaust_mm2=round(len(q('seed_roof_vent_x'))*w*(y1-y0),3))
        self.rear_fastener_checks(); self.paired_jack_checks()
        self.rear_panel_revision_checks()
        self.midi_opening_revision_checks()

    def report(self):
        self.landmarks(); sheets=self.svg_checks()
        failures=[x for x in self.checks if not x['passed']]
        fresh=self.manifest['parameters_sha256']==hashlib.sha256((ROOT/'v4-parameters.json').read_bytes()).hexdigest() and self.manifest['generator_sha256']==hashlib.sha256((ROOT/'build_v4.py').read_bytes()).hexdigest()
        fresh=fresh and self.manifest['geometry_helper_sha256']==hashlib.sha256((ROOT/'build_v4_coupons.py').read_bytes()).hexdigest()
        passed=fresh and self.panel_revision['passed'] and self.midi_revision['passed'] and all(x['passed'] for x in self.parts.values()) and all(x['passed'] for x in self.orientation.values()) and all(x['passed'] for x in sheets.values()) and not failures
        data=dict(generated_at_utc=datetime.now(timezone.utc).isoformat(),hardware='NOT MEASURED',dimensions='NOMINAL',
            passed=passed,inputs_match_export=fresh,meaning='Actual STL/SVG digital integrity, orientation and specified nominal envelopes; not physical fit/force/strength acceptance.',
            parameters_sha256=hashlib.sha256((ROOT/'v4-parameters.json').read_bytes()).hexdigest(),
            validator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),parts=self.parts,
            orientation=self.orientation,svg=sheets,rear_panel_revision=self.panel_revision,midi_opening_revision=self.midi_revision,
            vent_open_area_nominal=self.vent_area,probes=self.probes,collisions=self.checks,failures=failures,
            limitations=['HYCW J7 body/shoulders unmeasured; GCT remains reference. Fit USB saddles with insulating shims without forcing PCB.',
                'Modeled component and Seed boxes are conservative CAD bounds, not measured solder profiles.',
                'Seed seating9, cap height13, toggle shoulder and nuts remain nominal. Recovery access assumes cover removed.',
                'Finger sphere sampled at five positions, no continuous human-hand or friction simulation.',
                'Vent touch protection is nominal slot geometry against a rigid 2.5-mm probe; printed slot width, airflow and operating temperature are not measured.',
                'No mechanical stress, thread torque, fatigue, acoustics or optical performance measured.'])
        (OUT/'validation.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
        print(json.dumps(dict(passed=passed,parts={k:v['passed'] for k,v in self.parts.items()},orientation={k:v['passed'] for k,v in self.orientation.items()},svg={k:v['passed'] for k,v in sheets.items()},rear_panel_revision=self.panel_revision['passed'],midi_opening_revision=self.midi_revision,checks=len(self.checks),failures=failures),indent=2))
        return passed


if __name__=='__main__':
    task=Validation(); task.run()
    if not task.report(): raise SystemExit(1)
