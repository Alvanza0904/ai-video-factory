#!/usr/bin/env python3
"""Scene-based 3D illustration renderer for everyday automotive explainers.
Every shot is staged in a coherent miniature city: roads, markings, buildings,
street furniture, traffic signals, trees and context-specific EV equipment.
"""
import bpy, math, sys
from mathutils import Vector

def args():
    return sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
a=args(); visual=a[0] if a else "car"; frames=int(a[1]) if len(a)>1 else 120
out=a[2] if len(a)>2 else "/tmp/avf3d/frame_"
vehicle_model=a[3] if len(a)>3 else "J7"
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
if hasattr(scene,"eevee"): scene.eevee.taa_render_samples=4
# CPU runner optimization: render at half resolution, then upscale in Pillow.
scene.render.resolution_x=540; scene.render.resolution_y=960; scene.render.resolution_percentage=50
scene.render.threads_mode="FIXED"; scene.render.threads=2
scene.render.use_persistent_data=True
scene.render.fps=24; scene.frame_start=1; scene.frame_end=frames
scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"; scene.render.filepath=out
scene.world.color=(.18,.23,.28)
scene.view_settings.view_transform="AgX" if hasattr(scene.view_settings,"view_transform") else "Standard"

def mat(name,color,metal=0,rough=.45,emission=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
 if emission:
  key="Emission Color" if "Emission Color" in bs.inputs else "Emission"
  bs.inputs[key].default_value=(*color,1); bs.inputs["Emission Strength"].default_value=emission
 return m
asphalt=mat("Warm asphalt",(.12,.15,.17),0,.9); concrete=mat("Sidewalk",(.48,.53,.54),0,.9)
white=mat("Road paint",(.92,.94,.88),0,.65,0.1); yellow=mat("Lane amber",(.98,.67,.12),0,.55,.15)
navy=mat("Deep blue vehicle",(.025,.12,.2),.65,.25); glass=mat("Blue glass",(.035,.19,.25),.5,.18)
rubber=mat("Tire rubber",(.012,.016,.02),0,.85); alloy=mat("Wheel alloy",(.55,.65,.68),.8,.22)
green=mat("Electric green",(.35,.9,.23),.25,.28,1.1); cyan=mat("Electric cyan",(.04,.65,.95),.25,.25,1.5)
red=mat("Signal red",(.95,.035,.025),0,.25,1.8); amber=mat("Signal amber",(1,.48,.02),0,.25,1.8)
blue=mat("Building blue",(.27,.43,.53),.05,.8); cream=mat("Building cream",(.78,.69,.53),0,.8)
leaf=mat("Tree foliage",(.12,.38,.2),0,.85); trunk=mat("Tree trunk",(.28,.15,.08),0,.9)
charger=mat("SPKLU white",(.88,.92,.92),.15,.3); dark=mat("Graphite",(.025,.045,.055),.4,.3)
metal=mat("Component alloy",(.48,.58,.62),.75,.25); floor=mat("Display plinth",(.18,.23,.25),.2,.55)

def cube(name,loc,scale,ma,bevel=.05):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if bevel:
  m=o.modifiers.new("Soft illustrated edges","BEVEL"); m.width=bevel; m.segments=2
  o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
 o.data.materials.append(ma); return o
def cyl(name,loc,r,depth,ma,rot=(0,0,0),verts=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
 o=bpy.context.object; o.name=name; o.data.materials.append(ma)
 b=o.modifiers.new("Rounded edges","BEVEL"); b.width=.025; b.segments=2
 return o
def sphere(name,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=loc); o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(ma); return o
def path(name,pts,ma,r=.025):
 c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=2
 sp=c.splines.new("POLY"); sp.points.add(len(pts)-1)
 for p,co in zip(sp.points,pts): p.co=(*co,1)
 o=bpy.data.objects.new(name,c); scene.collection.objects.link(o); o.data.materials.append(ma); return o
def keymove(o,prop,frames_values):
 for fr,val in frames_values:
  setattr(o,prop,val); o.keyframe_insert(data_path=prop,frame=fr)
def spin(o):
 o.rotation_euler[1]=0; o.keyframe_insert(data_path="rotation_euler",frame=1)
 o.rotation_euler[1]=math.tau; o.keyframe_insert(data_path="rotation_euler",frame=frames)

def building(x,y,h,ma):
 cube("City building",(x,y,h/2),(2.6,3.6,h),ma,.08)
 for z in range(1,int(h),2):
  for xx in (-.72,0,.72):
   cube("Lit building window",(x+xx,y-1.82,z),(.42,.035,.62),cyan if (int(x+z+xx*10)%4==0) else white,.015)
def tree(x,y):
 cyl("Tree trunk",(x,y,.8),.16,1.6,trunk)
 sphere("Tree crown",(x,y,2.0),(.85,.8,1.05),leaf)
def streetlight(x,y):
 cyl("Street lamp pole",(x,y,2.0),.055,4,metal)
 path("Lamp arm",[(x,y,3.85),(x+(.5 if x>0 else -.5),y,4.0),(x+(.8 if x>0 else -.8),y,4.0)],metal,.045)
 sphere("LED street lamp",(x+(.8 if x>0 else -.8),y,3.95),(.18,.16,.1),white)
def traffic_signal(x,y):
 cyl("Traffic signal post",(x,y,1.55),.07,3.1,dark)
 cube("Traffic signal housing",(x,y,3.2),(.48,.38,1.25),dark,.09)
 off=mat("Unlit traffic lens",(.035,.045,.05),0,.3)
 for z,ma in ((3.58,red),(3.2,off),(2.82,off)): sphere("Traffic light", (x,y-.205,z),(.12,.07,.12),ma)
def pedestrian(x,y,shirt):
 root=bpy.data.objects.new("Walking pedestrian",None); scene.collection.objects.link(root); root.location=(x,y,0)
 def part(o):
  o.parent=root; o.matrix_parent_inverse=root.matrix_world.inverted(); return o
 part(cyl("Pedestrian legs",(x,y,.48),.12,.85,dark))
 part(sphere("Pedestrian torso",(x,y,1.12),(.28,.22,.43),shirt))
 part(sphere("Pedestrian head",(x,y,1.68),(.2,.19,.2),cream))
 part(cube("Pedestrian backpack",(x+.22,y,1.18),(.16,.28,.38),navy,.04))
 keymove(root,"location",[(1,Vector((x,y,0))),(frames,Vector((x+(.8 if x<0 else -.8),y+1.2,0)))])
 return root
def city_road():
 cube("Wide city road",(0,0,-.12),(10,48,.24),asphalt,.02)
 cube("Left sidewalk",(-6.0,0,-.02),(2,48,.28),concrete,.04); cube("Right sidewalk",(6.0,0,-.02),(2,48,.28),concrete,.04)
 for x in (-3.15,3.15):
  for y in range(-22,24,4): cube("Dashed lane marking",(x,y,.015),(.10,1.7,.025),white,.005)
 for x in (-4.85,4.85): cube("Road edge line",(x,0,.02),(.12,48,.03),yellow,.005)
 # Crosswalk and stop line
 for i in range(7): cube("Zebra crossing",(i-3,5,.025),(.55,2.2,.035),white,.01)
 cube("Stop line",(0,3.65,.03),(9,.16,.04),white,.01)
 for y in (-16,-8,0,10,18):
  building(-8.2,y,7+(int(y)%3)*2,blue if y%2 else cream)
  building(8.2,y,8+(int(y)%4),cream if y%2 else blue)
 pedestrian(-5.6,4.5,green); pedestrian(5.6,5.0,blue)
 for y in (-17,-7,4,15):
  tree(-5.8,y); tree(5.8,y); streetlight(-4.8,y); streetlight(4.8,y)
 traffic_signal(-4.25,4.3)
 # distant cars, animated to make street feel lived-in
 for x,y,ma in ((-2,-10,cream),(2,13,blue)):
  v=vehicle((x,y,.15),.62,ma,vehicle_model)
  keymove(v,"location",[(1,v.location.copy()),(frames,Vector((x,y+5,.15)))])
def vehicle(pos=(0,0,.2),s=1,body=navy,model="J7"):
 x,y,z=pos
 # Stylized JAECOO lineup profiles: proportions and fascia are intentionally distinct.
 profiles={
  "J5":{"length":3.72,"width":2.18,"height":1.62,"wheelbase":2.34,"hood":1.02,"cabin":1.62,"roof":1.56,"wheel":.40,"grille":"closed","slats":0},
  "J7":{"length":4.12,"width":2.24,"height":1.76,"wheelbase":2.62,"hood":1.16,"cabin":1.78,"roof":1.70,"wheel":.44,"grille":"vertical","slats":7},
  "J8":{"length":4.48,"width":2.32,"height":1.82,"wheelbase":2.82,"hood":1.28,"cabin":1.88,"roof":1.78,"wheel":.46,"grille":"wide","slats":5}
 }
 p=profiles.get(str(model).upper(),profiles["J7"])
 length=p["length"]*s; width=p["width"]*s; height=p["height"]*s
 wheelbase=p["wheelbase"]*s; wheel_r=p["wheel"]*s
 root=bpy.data.objects.new("JAECOO "+str(model)+" procedural vehicle",None); scene.collection.objects.link(root); root.location=pos
 def parent(o):
  o.parent=root
  o.matrix_parent_inverse=root.matrix_world.inverted()
  return o
 parent(cube("JAECOO "+str(model)+" sculpted lower body",(x,y,z+.66*s),(width,length,.72*s),body,.24*s))
 hood_len=p["hood"]*s
 parent(cube("JAECOO bonnet",(x,y-length*.34,z+1.00*s),(width*.94,hood_len,.25*s),body,.11*s))
 cabin_len=p["cabin"]*s
 cabin_y=length*.12
 parent(cube("JAECOO panoramic cabin",(x,y+cabin_y,z+1.31*s),(width*.80,cabin_len,.76*s),glass,.19*s))
 parent(cube("JAECOO roof",(x,y+cabin_y,z+1.70*s),(width*.77,cabin_len*.88,.13*s),body,.065*s))
 # Upright model-specific front identity.
 front=y-length*.505
 parent(cube("JAECOO front fascia",(x,front,z+.73*s),(width*.82,.10*s,.48*s),dark,.055*s))
 if p["grille"]=="closed":
  parent(cube("J5 EV closed grille panel",(x,front-.058*s,z+.77*s),(width*.43,.035*s,.34*s),body,.035*s))
  for xx in (-.36,.36):
   parent(cube("J5 slim signature lamp",(x+xx*s,front-.08*s,z+.98*s),(.48*s,.055*s,.075*s),cyan,.025*s))
 else:
  gw=width*(.52 if p["grille"]=="vertical" else .62)
  parent(cube("JAECOO signature grille",(x,front-.065*s,z+.78*s),(gw,.045*s,.42*s),metal,.035*s))
  for k in range(p["slats"]):
   xx=(k-(p["slats"]-1)/2)*gw/max(1,p["slats"]-1)
   parent(cube("Grille vertical detail",(x+xx,front-.095*s,z+.78*s),(.025*s,.025*s,.34*s),alloy,.008*s))
  for xx in (-.70,.70):
   parent(cube("JAECOO LED headlamp",(x+xx*s,front-.08*s,z+1.00*s),(.34*s,.06*s,.09*s),cyan,.025*s))
 # Bumpers, wheel arches, mirrors and roof rails add SUV-specific silhouette.
 parent(cube("Front bumper",(x,front+.10*s,z+.42*s),(width*.91,.22*s,.20*s),dark,.055*s))
 for xx in (-1,1):
  parent(cube("Side mirror",(x+xx*width*.48,y-length*.12,z+1.24*s),(.20*s,.30*s,.16*s),body,.06*s))
  parent(cube("Roof rail",(x+xx*width*.34,y+cabin_y,z+1.80*s),(.055*s,cabin_len*.72,.055*s),alloy,.02*s))
  for yy in (-wheelbase/2,wheelbase/2):
   wheel_y=y+yy
   parent(sphere("SUV wheel arch trim",(x+xx*width*.48,wheel_y,z+.48*s),( .10*s,.58*s,.56*s),dark))
   w=parent(cyl("JAECOO rotating tire",(x+xx*width*.49,wheel_y,z+.47*s),wheel_r,.22*s,rubber,(0,math.pi/2,0)))
   parent(cyl("Alloy rim",(x+xx*width*.50,wheel_y,z+.47*s),wheel_r*.53,.24*s,alloy,(0,math.pi/2,0)))
   spin(w)
 return root
def charger_station(x,y):
 cube("SPKLU pedestal",(x,y,1.0),(.9,.75,2.0),charger,.12)
 cube("SPKLU screen",(x,y-.39,1.42),(.55,.035,.38),dark,.025)
 cube("Charging status screen",(x,y-.415,1.42),(.38,.018,.19),green,.01)
 path("Charging cable",[(x+.43,y-.12,1.55),(x+.9,y-.25,1.3),(x+.9,y-.45,.6),(x+.4,y-.55,.55)],dark,.055)
 path("Charging energy pulse",[(x+.9,y-.45,.6),(x+.4,y-.55,.55)],cyan,.025)
def battery_module(center=(0,0,1.2),s=1):
 x,y,z=center
 cube("Battery pack casing",(x,y,z),(3.5*s,2.0*s,.48*s),dark,.12)
 for r in range(3):
  for c in range(8):
   xx=x-1.42*s+c*.405*s; yy=y-.65*s+r*.65*s
   cell=cube("LFP battery cell",(xx,yy,z+.42*s),(.3*s,.42*s,.65*s),green if (r+c)%3==0 else metal,.045*s)
   keymove(cell,"location",[(1,cell.location.copy()),(frames//2,cell.location+Vector((0,0,.16*s))),(frames,cell.location.copy())])
 for xx in (-1.65,1.65): path("Battery busbar",[(x+xx*s,y-.75*s,z+.85*s),(x+xx*s,y+.75*s,z+.85*s)],cyan,.035*s)
def motor_unit(center=(0,0,1.2),s=1):
 x,y,z=center
 cyl("Electric motor stator",(x,y,z),.95*s,.75*s,metal,(math.pi/2,0,0))
 rotor=cyl("Electric motor rotor",(x,y-.43*s,z),.52*s,.24*s,green,(math.pi/2,0,0)); spin(rotor)
 for k in range(12):
  a=k*math.tau/12; cube("Copper stator winding",(x+math.cos(a)*.72*s,y-.42*s,z+math.sin(a)*.72*s),(.2*s,.16*s,.32*s),cyan,.035)
 cyl("Drive shaft",(x,y-.8*s,z),.14*s,1.0*s,alloy,(math.pi/2,0,0))
def technical_stage(kind):
 # A clean technical cutaway with components staged as a readable process, not a generic zoom target.
 city_road()
 cube("Technical explainer platform",(0,0,1.0),(5.8,4.6,.18),floor,.16)
 if kind in ("battery","chemistry","temperature"):
  battery_module((0,0,1.35),.9)
 elif kind=="energy":
  battery_module((-1.55,0,1.35),.62)
  motor_unit((1.55,0,1.7),.68)
  path("Regeneration route",[(1.0,-.55,2.2),(.45,-.55,2.2),(-.35,-.55,2.0),(-1.0,-.55,1.95)],cyan,.055)
  # Distinct moving energy packets travel from the motor toward the battery.
  for i in range(5):
   pulse=sphere("Regenerative energy packet",(1.05,-.55,2.2),(.11,.11,.11),green if i%2 else cyan)
   keymove(pulse,"location",[(1,Vector((1.05+i*.12,-.55,2.2))),(frames,Vector((-1.0+i*.12,-.55,1.95)))])
 elif kind in ("motor","system","parts","ac","dc"):
  motor_unit((0,0,1.7),.9)
 else:
  battery_module((0,-.8,1.45),.7); motor_unit((0,1.1,2.5),.65)
 # Directional routes remain visible as a diagram, while animated packets explain the flow.
 if kind!="energy":
  path("Energy flow left", [(-2.6,-1.4,2.0),(-2.9,0,2.6),(-2.6,1.5,2.8)],cyan,.045)
  path("Energy flow right",[(2.6,-1.4,2.0),(2.9,0,2.6),(2.6,1.5,2.8)],green,.045)
def charging_scene():
 city_road()
 # Pull-off charging bay and clear EV + SPKLU props.
 cube("Charging bay",(3.2,-1.0,.025),(3.2,8,.08),green,.02)
 for y in (-4,0,3): cube("Charging bay marking",(3.2,y,.08),(.12,1.1,.03),white,.01)
 charger_station(4.0,0)
 v=vehicle((2.3,-.3,.15),.72,navy,vehicle_model)
def driving_scene():
 city_road()
 v=vehicle((0,-2.5,.15),.88,navy,vehicle_model)
 keymove(v,"location",[(1,Vector((0,-4,.15))),(frames,Vector((0,4,.15)))])
 # Signal lights change through the shot.
def light(name,loc,power,color,size):
 bpy.ops.object.light_add(type="AREA",location=loc); l=bpy.context.object; l.name=name; l.data.energy=power; l.data.color=color; l.data.shape="DISK"; l.data.size=size
 l.rotation_euler=(Vector((0,0,1))-l.location).to_track_quat("-Z","Y").to_euler()

if visual in ("charging","ac","dc"): charging_scene()
elif visual in ("battery","chemistry","temperature","motor","energy","system","parts"): technical_stage(visual)
else: driving_scene()
# Additional traffic and city context on every frame; broad soft daylight.
light("Sunlit key",(2,-6,12),1800,(1.0,.86,.68),8)
light("Sky fill",(-8,2,9),1400,(.55,.75,1.0),7)
light("Street rim",(5,8,7),900,(.8,1.0,.75),5)
bpy.ops.object.camera_add(location=(10,-13,11)); cam=bpy.context.object
target=Vector((0,0,1.2)); cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens=42; scene.camera=cam
# Gentle cinematic tracking move and push-in, retaining the full street context.
cam.location.x=10; cam.keyframe_insert(data_path="location",frame=1)
cam.location.x=8.2; cam.keyframe_insert(data_path="location",frame=frames//2)
cam.location.x=9.2; cam.keyframe_insert(data_path="location",frame=frames)
scene.camera.data.dof.use_dof=False
scene.render.image_settings.file_format="PNG"; scene.render.film_transparent=False
scene.frame_set(1); bpy.ops.render.render(animation=True)
