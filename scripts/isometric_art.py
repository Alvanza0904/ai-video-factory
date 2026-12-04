"""Isometric motion-graphic scenes for automotive explainers."""
import math
from PIL import ImageDraw

INK="#263746"; MUTED="#65777A"; TEAL="#229E8D"; MINT="#B8DDD0"; PAPER="#F3F0E4"
GOLD="#E9C65D"; BLUE="#79B8CA"; WHITE="#FFFDF5"; DARK="#334B54"

def poly(d, pts, fill, outline=None, width=2):
    d.polygon(pts, fill=fill)
    if outline: d.line(pts+[pts[0]], fill=outline, width=width, joint="curve")

def iso_box(d,x,y,w,depth,h,top="#E5EBDD",left="#BFD6CC",right="#D2E2D8"):
    # x,y is top-face centre; isometric footprint.
    a=(x,y-depth*.5); b=(x+w*.5,y); c=(x,y+depth*.5); e=(x-w*.5,y)
    poly(d,[e,c,(c[0],c[1]+h),(e[0],e[1]+h)],left,INK,2)
    poly(d,[c,b,(b[0],b[1]+h),(c[0],c[1]+h)],right,INK,2)
    poly(d,[a,b,c,e],top,INK,2)

def iso_car(d,cx,cy,s=1.0,color="#E7ECE8",phase=0.0):
    # Low-detail three-quarter SUV with wheels, glass and a strong roof silhouette.
    w=220*s; dep=112*s; x=cx+math.sin(phase*math.pi*2)*18*s; y=cy+math.sin(phase*math.pi*4)*4*s
    d.ellipse((x-w*.52,y+dep*.25,x+w*.52,y+dep*.72),fill="#C9D5CE")
    # wheels first so the body occludes their upper halves
    for wx,wy in ((x-w*.29,y+dep*.22),(x+w*.28,y+dep*.22)):
        d.ellipse((wx-18*s,wy-2*s,wx+18*s,wy+35*s),fill="#26343A",outline="#F9F5E9",width=max(1,int(3*s)))
        d.ellipse((wx-7*s,wy+9*s,wx+7*s,wy+23*s),fill="#AFC5C2")\n        angle=phase*math.pi*8\n        for spoke in range(5):\n            a=angle+spoke*math.pi*2/5\n            d.line((wx,wy+15*s,wx+math.cos(a)*12*s,wy+15*s+math.sin(a)*12*s),fill=WHITE,width=max(1,int(2*s)))
    poly(d,[(x-w*.48,y+dep*.18),(x-w*.26,y-dep*.16),(x+w*.18,y-dep*.20),(x+w*.48,y+dep*.02),(x+w*.45,y+dep*.34),(x-w*.42,y+dep*.37)],color,INK,3)
    poly(d,[(x-w*.24,y-dep*.13),(x-w*.10,y-dep*.39),(x+w*.15,y-dep*.37),(x+w*.35,y+.0*dep)],"#8EBBC4",INK,2)
    d.line((x-w*.05,y-dep*.36,x-w*.02,y+dep*.04),fill="#EAF4EE",width=max(1,int(3*s)))
    d.line((x+w*.16,y-dep*.33,x+w*.31,y+dep*.03),fill="#EAF4EE",width=max(1,int(3*s)))
    d.ellipse((x+w*.38,y+dep*.08,x+w*.46,y+dep*.16),fill="#F6E5A5")
    d.line((x-w*.43,y+dep*.26,x+w*.43,y+dep*.26),fill="#FFFFFF",width=max(1,int(3*s)))

def charging_scene(d,p):
    # Isometric forecourt with a vehicle and charger; animated energy travels along cable.
    iso_box(d,270,520,390,230,24,"#E6EBDD","#C7D8CB","#D8E2D5")
    iso_car(d,250,475,.82,"#E9ECE7",p)
    iso_box(d,420,350,62,52,185,"#F8F5E9","#B9D5C9","#D4E4DB")
    d.rounded_rectangle((397,337,444,382),radius=7,fill="#244B52",outline=WHITE,width=3)
    d.rectangle((406,346,435,369),fill="#9DE0CB")
    d.text((412,350),"DC",fill=INK)
    d.line((421,382,443,420,400,458),fill=INK,width=7)
    for k in range(4):
        q=(p*1.7+k*.25)%1
        px=421+int(18*q); py=382+int(76*q)
        d.ellipse((px-5,py-5,px+5,py+5),fill=GOLD,outline=WHITE,width=1)

def battery_scene(d,p,thermal=False):
    iso_box(d,270,520,390,220,26,"#E4EDE4","#C4D8CE","#D5E3D8")
    for row in range(2):
        for col in range(4):
            x=165+col*54+row*24; y=450+row*45
            pulse=5*math.sin((p*2+col*.25+row*.4)*math.pi*2)
            iso_box(d,x,y,44,34,65+int(pulse), "#E7C968" if not thermal else ("#E99B72" if (row+col)%2 else "#78BFA8"),"#B9A96C","#D8C17A")
    d.rounded_rectangle((65,675,475,718),radius=12,fill=WHITE,outline="#B8CFC6",width=2)
    d.text((88,687),"BMS  •  PEMANTAUAN SEL",fill=INK)

def drivetrain_scene(d,p):
    iso_box(d,270,535,400,220,22,"#E7EEE5","#C5D8CC","#D4E2D7")
    positions=[(112,465,"BATERAI"),(270,465,"INVERTER"),(430,465,"MOTOR")]
    for x,y,label in positions:
        iso_box(d,x,y,112,72,75,WHITE,"#BDD3C8","#D5E4D9")
        d.text((x-40,y+4),label,fill=INK)
    for x in (190,348):
        d.line((x,480,x+45,480),fill=TEAL,width=7)
        q=(p*46)%42
        d.ellipse((x+q,472,x+q+14,486),fill=GOLD)
    # Rotor
    cx,cy=270,665
    d.ellipse((cx-66,cy-48,cx+66,cy+48),fill=DARK,outline=WHITE,width=4)
    d.ellipse((cx-42,cy-30,cx+42,cy+30),outline="#8DD3C1",width=8)
    angle=p*math.pi*4
    for k in range(6):
        a=angle+k*math.pi/3
        d.line((cx,cy,cx+math.cos(a)*48,cy+math.sin(a)*34),fill=GOLD,width=6)

def comparison_scene(d,p):
    iso_box(d,270,545,410,230,22,"#E7EEE5","#C5D8CC","#D4E2D7")
    for x,col,label in ((155,"#D7E5DF","SUV BENSIN"),(385,"#DCE9E8","SUV LISTRIK")):
        iso_car(d,x,480,.55,col,p)
        d.rounded_rectangle((x-75,600,x+75,654),radius=12,fill=WHITE,outline="#C4D8CE",width=2)
        d.text((x-57,618),label,fill=INK)
    d.line((270,410,270,670),fill="#B9CBC1",width=3)
    # moving balance marker
    yy=430+int(24*math.sin(p*math.pi*2))
    d.ellipse((260,yy-10,280,yy+10),fill=GOLD,outline=INK,width=2)

def city_scene(d,p):
    # Pale graph-paper ground, layered city blocks and a moving SUV.
    for k in range(-2,9):
        x=k*90-int(p*28)%90
        d.line((270,310,x,805),fill="#DCE5D9",width=2)
    for k in range(8):
        y=360+k*52
        d.line((0,y,540,y),fill="#DCE5D9",width=1)
    for i in range(5):
        x=35+i*112; h=75+(i*31)%75
        iso_box(d,x+35,380,74,58,h,"#E8EEE5","#C6D9D0","#D7E4D9")
    iso_box(d,270,650,450,250,18,"#E0E8DE","#C3D5CB","#D3E0D5")
    iso_car(d,270+int(math.sin(p*math.pi*2)*26),580,.9,"#E9ECE7",p)

def chart_scene(d,p,check=False):
    iso_box(d,270,540,400,230,20,WHITE,"#C7D9CF","#DCE8DF")
    if check:
        items=("KEBUTUHAN","SPESIFIKASI","BIAYA","TEST DRIVE")
        for i,label in enumerate(items):
            y=430+i*65-int(8*math.sin(p*math.pi*2+i))
            d.ellipse((110,y,142,y+32),fill=TEAL)
            d.line((118,y+16,126,y+24,137,y+8),fill=WHITE,width=3)
            d.text((160,y+7),label,fill=INK)
    else:
        for i,(label,val,col) in enumerate((("VALUE",.78,TEAL),("PRAKTIS",.62,"#6CAFC0"),("BIAYA",.48,GOLD))):
            y=425+i*82
            d.text((92,y),label,fill=INK)
            d.rounded_rectangle((92,y+27,450,y+48),radius=8,fill="#E7EEE8")
            d.rounded_rectangle((92,y+27,92+int(358*val*(.72+.28*p)),y+48),radius=8,fill=col)

def draw_isometric_stage(d,scene,p):
    d.rectangle((0,165,540,808),fill="#E9EEE4")
    # Subtle drafting grid keeps every scene in the same visual world.
    for x in range(-540,1080,42):
        d.line((x,165,x+320,808),fill="#DFE7DC",width=1)
    for x in range(-540,1080,42):
        d.line((x,165,x-320,808),fill="#DFE7DC",width=1)
    visual=scene.get("visual","")
    if visual in ("charging","ac","dc"):
        charging_scene(d,p)
    elif visual in ("battery","chemistry","temperature"):
        battery_scene(d,p,visual=="temperature")
    elif visual in ("motor","energy","system","parts"):
        drivetrain_scene(d,p)
    elif visual in ("chart","checklist"):
        chart_scene(d,p,visual=="checklist")
    elif visual in ("threecars","hybrid"):
        comparison_scene(d,p)
    else:
        city_scene(d,p)
    draw_story_overlay(d,scene,p)

def draw_story_overlay(d,scene,p):
    """Layered kinetic information: moving paths, particles, diagrams and contextual props."""
    v=scene.get("visual","")
    # Floating scene markers and a moving dotted path create depth beyond a single hero object.
    for i in range(9):
        q=(p*1.8+i/9)%1
        x=int(24+q*492); y=int(270+32*math.sin(q*math.pi*2+i*.4))
        r=2+(i%3)
        d.ellipse((x-r,y-r,x+r,y+r),fill=GOLD if i%2 else TEAL)
    # Dashed motion arcs and orbiting nodes animate around the point of explanation.
    cx,cy=270,520
    for j in range(3):
        phase=(p*math.pi*2+j*math.pi*2/3)
        ex=cx+int(math.cos(phase)*190); ey=cy+int(math.sin(phase)*95)
        d.ellipse((ex-7,ey-7,ex+7,ey+7),fill=GOLD,outline=WHITE,width=2)
    if v in ("car","threecars","hybrid","promo","question"):
        # Road lane sweeps and moving traffic trails.
        for i in range(5):
            q=(p*1.7+i*.21)%1
            x=int(-70+q*680)
            d.line((x,745,x+38,745),fill="#FFFDF2",width=4)
        # Dynamic HUD callouts: speed, clearance and route marker.
        d.ellipse((45,300,133,388),outline=TEAL,width=4)
        d.arc((45,300,133,388),-90,-90+int(300*p),fill=GOLD,width=7)
        d.text((65,333),"SUV",fill=INK)
        d.rounded_rectangle((370,300,510,352),radius=12,fill=WHITE,outline=TEAL,width=2)
        d.text((385,317),"ON THE MOVE",fill=INK)
    elif v in ("charging","ac","dc"):
        # Animated energy stream from charging unit into battery icon.
        for i in range(12):
            q=(p*2.5+i/12)%1
            x=int(110+q*310); y=int(430+28*math.sin(q*math.pi*2))
            r=3+(i%3)
            d.ellipse((x-r,y-r,x+r,y+r),fill=GOLD,outline=WHITE,width=1)
        d.rounded_rectangle((45,270,210,326),radius=12,fill=WHITE,outline=TEAL,width=2)
        d.text((60,288),"ENERGI MENGALIR",fill=INK)
    elif v in ("battery","chemistry","temperature"):
        # Cell activity visualization with a live pulse wave and thermal halo.
        for i in range(7):
            x=90+i*58; y=390+int(18*math.sin(p*math.pi*4+i*.65))
            d.ellipse((x-8,y-8,x+8,y+8),fill=GOLD,outline=WHITE,width=2)
        d.arc((78,350,462,720),int(p*220),int(p*220)+210,fill=TEAL,width=5)
        d.rounded_rectangle((340,280,500,334),radius=12,fill=WHITE,outline=TEAL,width=2)
        d.text((355,297),"CELL MONITOR",fill=INK)
    elif v in ("motor","energy","system","parts"):
        # Energy pulses travel through the drivetrain in sequence.
        for i,x0 in enumerate((130,270,410)):
            q=(p*2+i*.31)%1
            y=465+int(math.sin(q*math.pi*2)*16)
            d.ellipse((x0-10,y-10,x0+10,y+10),fill=GOLD,outline=WHITE,width=2)
        d.arc((120,570,420,760),int(p*360),int(p*360)+230,fill=TEAL,width=6)
        d.text((38,300),"POWER FLOW",fill=INK)
    elif v in ("chart","checklist"):
        # Numbers and data points animate in, one by one.
        for i in range(4):
            q=max(0,min(1,(p-i*.13)/.45))
            x=95+i*112; y=330-int(18*q)
            d.ellipse((x-15,y-15,x+15,y+15),fill=GOLD if i==0 else TEAL,outline=WHITE,width=2)
            d.text((x-5,y-8),str(i+1),fill=WHITE)
        d.line((90,375,450,375),fill="#A9C9BD",width=3)
    # Corner ticks and an animated focus reticle make the scene feel editorially directed.
    pulse=10+int(5*(.5+.5*math.sin(p*math.pi*4)))
    d.arc((cx-pulse*2,cy-pulse*2,cx+pulse*2,cy+pulse*2),int(p*360),int(p*360)+270,fill=TEAL,width=3)
