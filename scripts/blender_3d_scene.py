#!/usr/bin/env python3
"""Procedural, fully open-source 3D automotive explainer scene renderer."""
import bpy, math, sys
from mathutils import Vector

def args():
    values=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    return values

a=args()
visual=a[0] if len(a)>0 else "car"
frames=int(a[1]) if len(a)>1 else 120
out=a[2] if len(a)>2 else "/tmp/avf3d/frame_"

bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
if hasattr(scene,"eevee"): scene.eevee.taa_render_samples=16
scene.render.resolution_x=540; scene.render.resolution_y=960; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=frames
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
scene.render.filepath=out
scene.world.color=(0.025,0.045,0.065)
scene.view_settings.view_transform="AgX" if hasattr(scene.view_settings,"view_transform") else "Standard"

def mat(name,color,metal=0.0,rough=.35,emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
    if emission:
        (bs.inputs["Emission Color"] if "Emission Color" in bs.inputs else bs.inputs["Emission"]).default_value=(*color,1); bs.inputs["Emission Strength"].default_value=emission
    return m
navy=mat("Midnight graphite",(0.025,.065,.09),.72,.24)
glass=mat("Smoked glass",(.025,.12,.17),.55,.16)
silver=mat("Brushed alloy",(.38,.52,.59),.82,.23)
rubber=mat("Tire rubber",(.012,.018,.024),.05,.8)
lime=mat("Electric lime",(.55,.95,.18),.35,.25,1.8)
cyan=mat("Energy cyan",(.05,.65,.95),.3,.22,1.5)
white=mat("Studio white",(.72,.84,.9),.2,.3)
floor=mat("Studio floor",(.018,.035,.05),.25,.42)

def cube(name,loc,scale,material,bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new("Machined rounded edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    o.data.materials.append(material); return o

def cyl(name,loc,radius,depth,material,rotation=(0,0,0),vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rotation)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    mod=o.modifiers.new("Edge highlights","BEVEL"); mod.width=.035; mod.segments=2
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL"); return o

def animate_spin(o,axis="Z"):
    o.rotation_euler[2]=0; o.keyframe_insert(data_path="rotation_euler",frame=1)
    o.rotation_euler[2]=math.tau; o.keyframe_insert(data_path="rotation_euler",frame=frames)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation="LINEAR"

def curve(name,points,material,radius=.025):
    c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.bevel_depth=radius; c.bevel_resolution=3
    s=c.splines.new("POLY"); s.points.add(len(points)-1)
    for p,co in zip(s.points,points): p.co=(*co,1)
    o=bpy.data.objects.new(name,c); scene.collection.objects.link(o); o.data.materials.append(material); return o

def build_car():
    cube("SUV lower body",(0,0,.62),(3.7,1.55,.72),navy,.22)
    cube("SUV hood",(1.15,0,1.02),(1.1,1.48,.32),silver,.13)
    cube("SUV cabin",(-.28,0,1.42),(1.95,1.38,.82),glass,.18)
    cube("Roof",(-.3,0,1.86),(1.45,1.25,.12),navy,.06)
    for y in (-.79,.79):
        for x in (-1.18,1.18):
            w=cyl("Alloy wheel",(x,y,.47),.43,.22,rubber,(math.pi/2,0,0))
            hub=cyl("Wheel hub",(x,y*1.16,.47),.22,.235,silver,(math.pi/2,0,0))
            animate_spin(w); animate_spin(hub)
            for k in range(6):
                ang=k*math.tau/6
                spoke=cube("Wheel spoke",(x+.0,y*1.17,.47),( .34,.045,.055),lime,.02)
                spoke.location.x=x+math.cos(ang)*.12; spoke.location.z=.47+math.sin(ang)*.12
                spoke.rotation_euler[1]=-ang
    for y in (-.48,.48): cube("LED headlight",(1.87,y,.82),(.06,.25,.12),cyan,.025)
    cube("Front grille",(1.89,0,.58),(.07,.65,.3),silver,.02)
    cube("Studio plinth",(0,0,.04),(4.5,2.2,.12),floor,.08)

def build_battery():
    cube("Battery enclosure",(0,0,.35),(2.9,1.7,.48),navy,.12)
    for row in range(3):
        for col in range(8):
            x=-1.18+col*.34; y=-.48+row*.48
            cell=cube("LFP cell",(x,y,.72),(.25,.34,.48),lime if (row+col)%3==0 else silver,.045)
            cell.location.z=.72
            cell.keyframe_insert(data_path="location",frame=1)
            cell.location.z+=.12; cell.keyframe_insert(data_path="location",frame=max(2,frames//2))
            cell.location.z-=.12; cell.keyframe_insert(data_path="location",frame=frames)
    for x in (-1.35,1.35): curve("Power bus",[(x,-.65,1.02),(x,.65,1.02)],cyan,.035)

def build_motor():
    base=cyl("Motor stator",(0,0,.6),.92,.72,silver,(math.pi/2,0,0))
    rotor=cyl("Rotor",(0,-.42,.6),.52,.2,lime,(math.pi/2,0,0))
    animate_spin(rotor)
    for k in range(12):
        ang=k*math.tau/12
        cube("Stator winding",(math.cos(ang)*.72,-.4,.6+math.sin(ang)*.72),(.22,.16,.34),cyan,.05).rotation_euler[1]=-ang
    cyl("Drive shaft",(0,-.72,.6),.14,1.2,silver,(math.pi/2,0,0))

def build_inverter():
    cube("Inverter housing",(0,0,.55),(2.3,1.35,.65),navy,.16)
    for i in range(6):
        x=-.82+i*.33
        cube("Cooling fin",(x,-.02,.96),(.12,1.0,.18),silver,.035)
    for i in range(4):
        cube("Power module",(-.6+i*.4,0,.25),(.25,.72,.18),lime,.03)

def build_energy():
    build_battery(); build_motor()
    for i in range(5):
        x=-1.2+i*.6
        curve("Energy transfer",[(x,-.9,1.25),(x+.3,-.2,1.45),(x+.6,.45,1.3)],cyan,.025)

if visual in ("car","threecars","hybrid","promo","question"): build_car()
elif visual in ("battery","charging","temperature","chemistry"): build_battery()
elif visual in ("motor","energy","ac","dc","system","parts"): build_motor(); build_inverter()
else: build_car()

# A clean dark studio gives the 3D objects separation and premium contrast.
cube("Infinite floor",(0,0,-.12),(200,200,.12),floor,.0)
def area(name,loc,power,color,size):
    bpy.ops.object.light_add(type="AREA",location=loc); l=bpy.context.object; l.name=name
    l.data.energy=power; l.data.color=color; l.data.shape="DISK"; l.data.size=size
    l.rotation_euler=(Vector((0,0,.6))-l.location).to_track_quat("-Z","Y").to_euler()
area("Key softbox",(4,-5,7),1150,(.72,.86,1),5)
area("Cool rim",(-4,2,5),1500,(.12,.55,1),4)
area("Warm fill",(1,5,3),850,(.7,1,.35),3)
bpy.ops.object.camera_add(location=(4.8,-7.8,4.1)); cam=bpy.context.object
target=Vector((0,0,.75)); cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens=52; scene.camera=cam
cam.location.x=4.8; cam.keyframe_insert(data_path="location",frame=1)
cam.location.x=3.5; cam.keyframe_insert(data_path="location",frame=frames//2)
cam.location.x=4.8; cam.keyframe_insert(data_path="location",frame=frames)
for fc in cam.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation="BEZIER"
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
scene.camera.data.dof.use_dof=True; scene.camera.data.dof.focus_distance=9; scene.camera.data.dof.aperture_fstop=8
scene.frame_set(1)
bpy.ops.render.render(animation=True)
