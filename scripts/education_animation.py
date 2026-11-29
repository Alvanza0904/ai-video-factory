#!/usr/bin/env python3
"""Free-first Indonesian 2D educational animation renderer."""
import json, math, os, shutil, subprocess, sys, urllib.parse, urllib.request, urllib.error, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path.cwd()
WORK = ROOT / "education-work"
OUT = ROOT / "ai-video-factory-final.mp4"
W, H, FPS = 540, 960, 24
MODEL = Path(os.environ.get("PIPER_MODEL", "models/id_ID-news_tts-medium.onnx"))
ACTIVE_BRAND = "JAECOO"
VEHICLE_IMAGE = None
BLENDER_FRAME_DIR = None
# Render a small set of 3D keyframes and reuse them across the full timeline.
# This preserves the procedural 3D look without hundreds of slow CPU renders.
BLENDER_RENDER_FRAMES = 24
BLENDER_FRAME_COUNT = 0
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

TOPICS = {
 "regenerative braking": [
  ("Bayangin, saat mobil listrik melambat, sebagian energi geraknya ternyata masih bisa dimanfaatkan lagi. Kok bisa?", "car", "ENERGI SAAT REM, KE MANA?"),
  ("Di sinilah regenerative braking bekerja. Begitu kamu lepas pedal gas atau mulai mengerem, motor listrik bisa berubah tugas jadi generator.", "motor", "MOTOR JADI GENERATOR"),
  ("Roda yang masih berputar memutar motor. Proses ini menghasilkan energi listrik, bukan sekadar membuang energi menjadi panas.", "energy", "GERAK JADI LISTRIK"),
  ("Listrik yang dihasilkan kemudian diatur sistem kendaraan, lalu dialirkan kembali untuk mengisi baterai.", "battery", "KEMBALI KE BATERAI"),
  ("Efeknya terasa saat perjalanan stop-and-go, karena sebagian energi yang biasanya terbuang bisa dipulihkan.", "car", "MEMBANTU EFISIENSI"),
  ("Tapi ingat, energi tidak kembali seratus persen. Tetap ada kehilangan karena panas dan hambatan.", "temperature", "BUKAN ENERGI GRATIS"),
  ("Jumlah energi yang pulih dipengaruhi kecepatan, kondisi baterai, jalan, dan pengaturan pengereman.", "chart", "HASILNYA BISA BERBEDA"),
  ("Jadi, regenerative braking membantu efisiensi dan memberi deselerasi yang bisa diatur. Menarik, kan?", "energy", "SEKARANG KAMU TAHU")
 ],
 "baterai lfp": [
  ("Sering dengar istilah baterai LFP, tapi masih bingung maksudnya? Santai, kita bahas pelan-pelan.", "battery", "KENAPA BATERAI LFP?"),
  ("LFP adalah singkatan lithium iron phosphate. Material utamanya terdiri dari lithium, besi, dan fosfat.", "chemistry", "LITHIUM • BESI • FOSFAT"),
  ("Salah satu karakter menariknya adalah stabilitas termal yang baik. Ini penting untuk pengelolaan panas baterai.", "temperature", "STABILITAS TERMAL"),
  ("LFP juga dikenal punya potensi umur siklus yang panjang, tergantung desain sel dan cara penggunaannya.", "chart", "UMUR SIKLUS"),
  ("Di sisi lain, kepadatan energinya umumnya lebih rendah dibanding beberapa kimia baterai lain. Jadi bobot dan ukuran perlu dihitung.", "battery", "ADA PLUS DAN MINUS"),
  ("Kinerja baterai tetap dipengaruhi suhu, sistem pendingin, pola pengisian, dan battery management system.", "charging", "BMS IKUT BERPERAN"),
  ("Karena itu, jangan menilai mobil listrik dari jenis baterainya saja. Lihat kapasitas, garansi, jarak tempuh, dan spesifikasi resminya.", "checklist", "CEK MENYELURUH"),
  ("Nah, sekarang kamu punya gambaran dasar tentang LFP. Simpan video ini kalau penjelasannya bermanfaat.", "question", "PAHAM LFP LEBIH MUDAH")
 ],
 "bev hev phev": [
  ("BEV, HEV, PHEV. Namanya mirip banget, ya? Tapi jangan ketuker, karena cara kerjanya beda.", "threecars", "TIGA JENIS, TIGA CARA"),
  ("Kita mulai dari BEV. Ini mobil listrik murni: motor listrik menggerakkan roda dan baterai jadi sumber energi utama.", "battery", "BEV • LISTRIK MURNI"),
  ("Karena tidak memakai mesin bensin sebagai penggerak, BEV perlu diisi dari sumber listrik eksternal.", "charging", "BEV DIISI DARI LUAR"),
  ("Berikutnya HEV. Mobil ini menggabungkan mesin bensin dan motor listrik. Baterainya umumnya terisi saat berkendara dan mengerem.", "hybrid", "HEV • HYBRID"),
  ("Nah, PHEV juga menggabungkan mesin dan motor listrik. Bedanya, baterainya bisa diisi dari colokan listrik.", "charging", "PHEV • PLUG-IN HYBRID"),
  ("Cara gampang mengingatnya: BEV listrik murni, HEV hybrid, dan PHEV hybrid yang bisa di-charge dari luar.", "threecars", "INGAT PERBEDAANNYA"),
  ("Pilihan terbaik bergantung pada rutinitas, akses charging, dan jarak perjalanan harian kamu.", "chart", "SESUAIKAN RUTINITAS"),
  ("Jadi, jangan cuma lihat namanya. Pahami sistem tenaga dan cek spesifikasi model yang ingin kamu pilih.", "checklist", "PILIH DENGAN PAHAM")
 ],
 "ac dc charging": [
  ("Mau nge-charge mobil listrik? Eits, AC dan DC itu beda, lho. Yuk, lihat bedanya biar nggak salah pilih.", "charging", "AC VS DC CHARGING"),
  ("AC adalah arus bolak-balik. Listrik masuk ke mobil, lalu onboard charger mengubahnya menjadi arus searah untuk baterai.", "ac", "AC • KONVERSI DI MOBIL"),
  ("Karena konversi dilakukan di dalam kendaraan, kecepatan AC dibatasi kemampuan onboard charger.", "battery", "BATAS ONBOARD CHARGER"),
  ("Pada DC, konversi utama sudah dilakukan di stasiun pengisian. Listrik searah kemudian disalurkan ke baterai.", "dc", "DC • KONVERSI DI STASIUN"),
  ("Itulah sebabnya DC fast charging umumnya menawarkan daya lebih tinggi dan waktu pengisian lebih singkat.", "charging", "DC FAST CHARGING"),
  ("Tapi mobil tidak selalu menerima daya maksimum. Suhu baterai dan persentase isi ikut berpengaruh.", "temperature", "DAYA BISA BERUBAH"),
  ("Jadi, cek kemampuan AC dan DC mobil, konektor, serta batas daya yang didukung sebelum mengisi.", "checklist", "CEK KOMPATIBILITAS"),
  ("Sekarang bedanya lebih jelas, kan? AC dan DC sama-sama berguna, tinggal sesuaikan dengan kebutuhan.", "question", "PILIH SESUAI KEBUTUHAN")
 ],
 "motor listrik": [
  ("Pernah kepikiran nggak, mobil listrik bisa jalan tanpa mesin bensin? Terus, siapa yang muterin rodanya? Nah, kita ikuti alurnya!", "car", "RAHASIA DI BALIK RODA"),
  ("Pertama, ada baterai. Anggap saja ini tempat menyimpan energi. Listrik yang keluar berbentuk arus searah alias DC.", "battery", "1 • BATERAI MENYIMPAN"),
  ("Begitu pedal gas kamu injak, sistem kontrol langsung membaca: mobil butuh tenaga seberapa besar, nih?", "system", "2 • KONTROL DAYA"),
  ("Lalu listrik masuk ke inverter. Tugasnya mengatur aliran listrik supaya cocok dengan kebutuhan motor. Jadi, bukan asal kirim, ya.", "motor", "3 • INVERTER MENGATUR ARUS"),
  ("Nah, ini bagian serunya! Motor mengubah energi listrik jadi putaran. Putaran itu menghasilkan torsi yang nantinya bikin roda bergerak.", "energy", "4 • MOTOR MEMUTAR RODA"),
  ("Putaran motor diteruskan ke roda lewat sistem reduksi gear. Makanya, respons awal mobil listrik bisa terasa spontan.", "car", "5 • RODA BERGERAK"),
  ("Terus ada bonusnya. Saat mobil melambat, motor bisa berubah fungsi jadi generator dan mengirim sebagian energi kembali ke baterai.", "energy", "BONUS • ENERGI DIPULIHKAN"),
  ("Jadi gampangnya: baterai, kontrol daya, inverter, motor, lalu roda. Sekarang kebayang, kan, gimana mobil listrik bisa melaju?", "checklist", "BATERAI → RODA")
 ]
}

def run(cmd, **kwargs):
    print("+", " ".join(map(str, cmd[:8])), flush=True)
    subprocess.run(cmd, check=True, **kwargs)

def fetch_manifest():
    job = os.environ["JOB_ID"]
    query = urllib.parse.urlencode({"job_id": job, "run_id": os.environ["GITHUB_RUN_ID"]})
    req = urllib.request.Request(os.environ["MANIFEST_URL"] + "?" + query,
        headers={
            "Authorization": "Bearer " + os.environ["OIDC_TOKEN"],
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.8127.88 Safari/537.36",
            "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
            "Cache-Control": "no-cache",
        })
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:1200]
        print("MANIFEST HTTP ERROR:", error.code, dict(error.headers), detail, file=sys.stderr, flush=True)
        raise

def choose_script(topic, duration):
    key = topic.lower()
    if "regenerative" in key or "pengereman" in key or "rem" in key:
        scenes = TOPICS["regenerative braking"]
    elif "lfp" in key or "baterai" in key:
        scenes = TOPICS["baterai lfp"]
    elif "bev" in key or "phev" in key or "hev" in key or "hybrid" in key:
        scenes = TOPICS["bev hev phev"]
    elif "ac" in key or "dc" in key or "charging" in key or "pengisian" in key or "charger" in key:
        scenes = TOPICS["ac dc charging"]
    elif "motor" in key or "inverter" in key:
        scenes = TOPICS["motor listrik"]
    else:
        scenes = [
          ("Pernah penasaran bagaimana " + topic + " bekerja? Ada hal menarik yang sering terlewat. Yuk, kita lihat.", "question", "ADA YANG MENARIK DI SINI"),
          ("Pertama, kenali dulu komponen utama. Setiap bagian punya tugas yang berbeda.", "parts", "KENALI KOMPONENNYA"),
          ("Setelah itu, lihat bagaimana energi atau informasi mengalir dari satu bagian ke bagian berikutnya.", "system", "IKUTI ALURNYA"),
          ("Perhatikan hubungan antarbagian. Satu komponen memberi masukan, bagian lain merespons.", "motor", "SEMUA SALING TERHUBUNG"),
          ("Dalam penggunaan nyata, hasilnya dipengaruhi desain, kondisi, dan spesifikasi kendaraan.", "car", "KONDISI MENENTUKAN"),
          ("Ada juga batasan yang perlu dipahami. Tidak semua teknologi bekerja maksimal di setiap situasi.", "chart", "ADA FAKTOR PEMBATAS"),
          ("Jadi, periksa cara kerja dan spesifikasi dari sumber resmi sebelum mengambil kesimpulan.", "checklist", "PERIKSA SUMBER RESMI"),
          ("Sekarang kamu punya gambaran dasar tentang " + topic + ". Simpan video ini untuk mengingat penjelasannya.", "question", "SEKARANG SUDAH TAHU")
        ]
    if duration == 30:
        scenes = [scenes[i] for i in (0, 1, 3, 5, 7) if i < len(scenes)]
    elif duration == 45:
        scenes = scenes[:7]
    return [{"narration": x[0], "visual": x[1], "title": x[2]} for x in scenes]

def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def centered(draw, text, y, fnt, fill, maxw=470, max_lines=2):
    """Wrap, shrink and clamp every label so text never spills into nearby UI."""
    words = str(text).split()
    # Initialize before the loop: callers may pass a font smaller than 12px.
    # In that case the old code skipped the loop and referenced undefined lines.
    size = max(12, int(fnt.size))
    fitted = font(size, getattr(fnt, "path", "") == BOLD)
    lines, line = [], ""
    while size >= 12:
        fitted = font(size, getattr(fnt, "path", "") == BOLD)
        lines, line = [], ""
        for word in words:
            test = (line + " " + word).strip()
            if draw.textbbox((0,0), test, font=fitted)[2] <= maxw:
                line = test
            else:
                if line: lines.append(line)
                line = word
        if line: lines.append(line)
        if len(lines) <= max_lines:
            break
        size -= 1
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textbbox((0,0), last+"…", font=fitted)[2] > maxw:
            last = last[:-1]
        lines[-1] = last.rstrip()+"…"
    for ln in lines:
        box = draw.textbbox((0,0), ln, font=fitted)
        draw.text(((W-(box[2]-box[0]))/2, y), ln, font=fitted, fill=fill)
        y += fitted.size + 5
    return y

def caption_lines(text, fnt, max_width=460):
    probe=ImageDraw.Draw(Image.new("RGB",(1,1)))
    words=text.split(); lines=[]; line=""
    for word in words:
        candidate=(line+" "+word).strip()
        if probe.textbbox((0,0),candidate,font=fnt)[2]<=max_width:
            line=candidate
        else:
            if line: lines.append(line)
            line=word
    if line: lines.append(line)
    if len(lines)>2:
        lines=lines[:2]
        last=lines[-1]
        while last and probe.textbbox((0,1),last+"…",font=fnt)[2]>max_width:
            last=last[:-1]
        lines[-1]=last.rstrip()+"…"
    return lines


def rr(draw, box, radius, fill, outline=None, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def draw_car(d, cx, cy, scale=1.0, accent="#B8F36A", phase=0.0):
    bw, bh = int(260*scale), int(94*scale)
    x, y = int(cx-bw/2), int(cy-bh/2)
    # Premium SUV silhouette: upright cabin, tall shoulder, signature grille and LED light bar.
    d.rounded_rectangle((x,y+25*scale,x+bw,y+bh), radius=int(19*scale), fill="#DCE8F2", outline="#FFFFFF", width=3)
    d.polygon([(x+34*scale,y+29*scale),(x+78*scale,y-5*scale),(x+190*scale,y-5*scale),(x+230*scale,y+29*scale)], fill="#9DC8E4")
    d.line([(x+78*scale,y),(x+78*scale,y+30*scale),(x+190*scale,y+30*scale),(x+190*scale,y)], fill="#4D657A", width=3)
    # Brand-inspired front fascia, intentionally illustrative rather than a false exact model render.
    grille_x=x+bw*.43
    d.rounded_rectangle((grille_x,y+43*scale,grille_x+42*scale,y+76*scale),radius=5,fill="#263B4C",outline="#8FA7B7",width=2)
    if ACTIVE_BRAND.upper().startswith("OMODA"):
        for gy in range(0,4):
            d.line((grille_x+6*scale,y+(49+gy*7)*scale,grille_x+36*scale,y+(49+gy*7)*scale),fill="#C6F36A",width=2)
    else:
        for gx in range(0,4):
            d.line((grille_x+(8+gx*8)*scale,y+47*scale,grille_x+(8+gx*8)*scale,y+72*scale),fill="#B8CBD6",width=2)
    d.line((x+18*scale,y+39*scale,x+76*scale,y+39*scale),fill="#FFFFFF",width=max(2,int(5*scale)))
    d.line((x+bw-76*scale,y+39*scale,x+bw-18*scale,y+39*scale),fill="#FFFFFF",width=max(2,int(5*scale)))
    for wx in (x+58*scale,x+202*scale):
        d.ellipse((wx-22*scale,y+bh-8*scale,wx+22*scale,y+bh+36*scale), fill="#172334", outline="#9AAABD", width=4)
        d.ellipse((wx-8*scale,y+bh+6*scale,wx+8*scale,y+bh+22*scale), fill=accent)
        for spoke in range(4):
            angle=phase*math.pi*2+spoke*math.pi/2
            sx=wx+math.cos(angle)*13*scale; sy=y+bh+14*scale+math.sin(angle)*13*scale
            d.line((wx,y+bh+14*scale,sx,sy),fill="#D8E6EF",width=max(1,int(2*scale)))
    d.rounded_rectangle((x+8*scale,y+48*scale,x+30*scale,y+65*scale), radius=5, fill="#FFE8A3")
    d.rounded_rectangle((x+bw-30*scale,y+48*scale,x+bw-8*scale,y+65*scale), radius=5, fill="#FF7A72")

def draw_battery(d, cx, cy, progress, accent="#B8F36A"):
    x,y=cx-115,cy-95
    rr(d,(x,y,x+230,y+190),24,"#E8F0F5","#FFFFFF",4)
    rr(d,(x+230,y+62,x+252,y+128),8,"#E8F0F5")
    fill=max(0.08,min(.92,progress))
    d.rounded_rectangle((x+18,y+18,x+18+194*fill,y+172),radius=15,fill=accent)
    d.text((cx,y+90),"",font=font(20),fill="#172334")

def draw_person(d, cx, cy, phase):
    d.ellipse((cx-55,cy-130,cx+55,cy-20),fill="#F0C5A4",outline="#FFFFFF",width=3)
    d.arc((cx-62,cy-145,cx+62,cy-8),180,355,fill="#26364B",width=22)
    d.rounded_rectangle((cx-85,cy-10,cx+85,cy+190),radius=48,fill="#B8F36A",outline="#FFFFFF",width=3)
    arm_y=cy+45+int(math.sin(phase*math.pi*2)*12)
    d.line((cx-75,cy+20,cx-145,arm_y),fill="#F0C5A4",width=22)
    d.line((cx+75,cy+20,cx+145,arm_y-25),fill="#F0C5A4",width=22)
    d.ellipse((cx-22,cy-75,cx-8,cy-61),fill="#243044")
    d.ellipse((cx+8,cy-75,cx+22,cy-61),fill="#243044")
    d.arc((cx-18,cy-65,cx+18,cy-38),0,180,fill="#8E5148",width=3)

def draw_frame(scene, idx, total):
    p=idx/max(1,total-1); ease=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
    img=Image.new("RGB",(W,H),"#EAF2EF"); d=ImageDraw.Draw(img)
    navy="#122B3A"; ink="#173746"; teal="#18A6A0"; lime="#C6F36A"; blue="#59C7E8"
    for j in range(8):
        x=(j*105-int(p*145))%720-90
        d.polygon([(x,0),(x+48,0),(x-95,960),(x-143,960)],fill="#E2ECE8")
    d.rectangle((0,0,W,165),fill=navy)
    rr(d,(25,22,515,57),12,"#234657")
    d.text((42,31),"EXPLAINER LAB  /  "+ACTIVE_BRAND,font=font(12,True),fill=lime)
    title_y=78+int(12*(1-ease(p*3)))
    centered(d,scene["title"],title_y,font(23,True),"#FFFFFF",460,max_lines=2)
    v=scene["visual"]
    def pill(box,label,fill=teal,fg="#FFFFFF",fs=15):
        rr(d,box,16,fill); x1,y1,x2,y2=box
        centered(d,label,y1+(y2-y1-fs)//2,font(fs,True),fg,x2-x1-14)
    def particles(x1,y1,x2,y2,count=9,phase=0):
        for k in range(count):
            q=(p*1.7+k/count+phase)%1; x=int(x1+(x2-x1)*q); y=int(y1+(y2-y1)*q); r=3+k%3
            d.ellipse((x-r,y-r,x+r,y+r),fill=teal,outline="#FFFFFF")
    def arrow(x1,y1,x2,y2,color=teal,width=7):
        d.line((x1,y1,x2,y2),fill=color,width=width)
        ang=math.atan2(y2-y1,x2-x1)
        d.polygon([(x2,y2),(x2+18*math.cos(ang+2.5),y2+18*math.sin(ang+2.5)),(x2+18*math.cos(ang-2.5),y2+18*math.sin(ang-2.5))],fill=color)
    def motor(cx,cy,r=110):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=navy,outline=blue,width=10)
        d.ellipse((cx-r+22,cy-r+22,cx+r-22,cy+r-22),outline="#D4E7E7",width=8)
        angle=p*math.pi*10
        for k in range(8):
            a=angle+k*math.pi/4
            d.line((cx+math.cos(a)*25,cy+math.sin(a)*25,cx+math.cos(a)*(r-30),cy+math.sin(a)*(r-30)),fill=lime if k%2==0 else blue,width=12)
        d.ellipse((cx-25,cy-25,cx+25,cy+25),fill=lime,outline="#FFFFFF",width=4)
        st=int(p*300); d.arc((cx-r-22,cy-r-22,cx+r+22,cy+r+22),st,st+120,fill=teal,width=9)
    # Each visual family gets its own composition and continuous action.
    if v in ("car","threecars","hybrid"):
        d.rectangle((0,640,W,735),fill="#C5D3D0")
        for k in range(8):
            x=(k*105-int(p*340))%680-70; d.rounded_rectangle((x,680,x+55,689),radius=4,fill="#FFFFFF")
        shift=int(-100+200*ease(p)); bounce=int(5*math.sin(p*math.pi*8))
        if VEHICLE_IMAGE is not None and v == "car":
            ref=VEHICLE_IMAGE.copy(); ref.thumbnail((440,300))
            mask=Image.new("L",ref.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,ref.width,ref.height),radius=22,fill=255)
            x=(W-ref.width)//2; y=390+int((1-ease(p))*25)
            d.rounded_rectangle((x-8,y-8,x+ref.width+8,y+ref.height+8),radius=28,fill="#FFFFFF",outline=teal,width=5)
            img.paste(ref,(x,y),mask)
            pill((65,735,475,790),ACTIVE_BRAND+" • FOTO KENDARAAN",navy,lime,16)
        else:
            draw_car(d,270+shift,520+bounce,1.22,lime,p*11)
        for k in range(6):
            x=25+k*23+int(p*100)%30; d.line((x,475,x+18,475),fill=teal,width=4)
        if v=="threecars":
            for j,label in enumerate(("BEV","HEV","PHEV")): pill((28+j*165,735,178+j*165,790),label,teal,"#FFFFFF",17)
        else:
            pill((65,735,475,790),"TORSI  •  AKSELERASI  •  GERAK",navy,lime,16)
        if v=="hybrid": particles(70,700,470,700,12)
    elif v in ("battery","charging","temperature","chemistry"):
        bx,by=85,340; rr(d,(bx,by,bx+370,by+235),30,navy,outline="#FFFFFF",width=6)
        rr(d,(bx+370,by+75,bx+397,by+160),10,navy)
        for k in range(7):
            cx=bx+18+k*48; lit=ease(p*1.35-k*.13)>0.12
            rr(d,(cx,by+20,cx+39,by+215),10,lime if lit else "#365A63")
            if lit: d.ellipse((cx+12,by+70,cx+27,by+85),fill="#FFFFFF")
        if v=="charging":
            arrow(30,455,bx-5,455,blue,10); pill((95,640,445,700),"DAYA MASUK KE BATERAI",teal)
        elif v=="temperature":
            for k in range(5):
                yy=660-k*25-int(16*math.sin(p*math.pi*4+k)); d.arc((185+k*7,yy,355-k*7,yy+55),190,350,fill="#F08C65",width=7)
            pill((95,740,445,800),"PANTAU SUHU SEL",navy,lime)
        else: pill((85,640,455,700),"ENERGI TERSIMPAN DI DALAM SEL",navy,lime,15)
    elif v in ("motor","energy","ac","dc","system","parts"):
        y=330
        for box,label,sub in [((22,y,164,y+115),"BATERAI","ARUS DC"),((177,y,363,y+115),"INVERTER","KONTROL"),((376,y,518,y+115),"MOTOR","PUTARAN")]:
            pill(box,label,navy,lime,15); x1,y1,x2,y2=box; centered(d,sub,y1+68,font(12,True),"#D6E6E5",x2-x1-12)
        particles(164,y+55,177,y+55,5); particles(363,y+55,376,y+55,5,.4); arrow(165,y+140,375,y+140)
        if v in ("motor","energy"):
            motor(270,650); pill((72,735,468,790),"ROTOR BERPUTAR  •  TORSI",navy,lime,16)
        elif v=="ac":
            for k in range(3):
                pts=[(xx,620+k*48+int(math.sin(xx/475*math.pi*5-p*math.pi*9)*22)) for xx in range(35,510,4)]
                d.line(pts,fill=teal if k==0 else blue,width=5)
            pill((100,735,440,790),"ARUS BOLAK-BALIK",navy,lime,16)
        elif v=="dc":
            for k in range(9):
                xx=42+k*54; h=45+int(70*ease(p*1.5-k*.09)); d.rounded_rectangle((xx,790-h,xx+27,790),radius=6,fill=teal)
            pill((85,735,455,790),"ARUS SEARAH",navy,lime,16)
        else: pill((80,620,460,690),"KONTROL DAYA MENYESUAIKAN TENAGA",navy,lime,14)
    elif v=="question":
        draw_person(d,270,440,p); pulse=int(8*math.sin(p*math.pi*5))
        rr(d,(40,675+pulse,500,770+pulse),26,navy,outline=teal,width=4)
        centered(d,"KOK BISA?  •  YUK, KITA BEDAH!",705+pulse,font(19,True),lime,430)
    elif v=="chart":
        for j,label in enumerate(("ENERGI","EFISIENSI","KONDISI")):
            x=65+j*145; base=740; h=int(55+145*ease(p*1.6-j*.18))
            rr(d,(x,base-h,x+80,base),12,teal if j==1 else navy); centered(d,label,base+17,font(12,True),ink,100)
        centered(d,"FAKTOR YANG MEMPENGARUHI",765,font(16,True),ink,450)
    elif v=="checklist":
        for j,label in enumerate(("KENALI TEKNOLOGINYA","CEK SPESIFIKASI","PAHAMI KEBUTUHAN")):
            y=355+j*135; slide=int(70*(1-ease(p*4-j*.12)))
            rr(d,(50+slide,y,490+slide,y+82),20,navy,outline=teal,width=3)
            d.ellipse((72+slide,y+23,116+slide,y+59),fill=lime)
            d.line((82+slide,y+41,92+slide,y+50,108+slide,y+31),fill=navy,width=5)
            d.text((137+slide,y+29),label,font=font(15,True),fill="#FFFFFF")
    elif v=="promo":
        # High-energy branded end card with SUV, animated light streaks and confetti.
        d.rectangle((0,250,W,790),fill="#102B3B")
        for k in range(14):
            q=(p*1.6+k/14)%1
            xx=int(q*W); yy=285+(k*37)%430
            rr(d,(xx,yy,xx+5,yy+5),3,lime if k%3 else blue)
        for k in range(5):
            yy=300+k*78+int(math.sin(p*math.pi*3+k)*10)
            d.line((18,yy,95,yy-18),fill=blue,width=3)
            d.line((445,yy+22,520,yy+4),fill=teal,width=3)
        if VEHICLE_IMAGE is not None:
            ref=VEHICLE_IMAGE.copy(); ref.thumbnail((420,235))
            mask=Image.new("L",ref.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,ref.width,ref.height),radius=20,fill=255)
            x=(W-ref.width)//2; y=420
            d.rounded_rectangle((x-8,y-8,x+ref.width+8,y+ref.height+8),radius=28,fill="#FFFFFF",outline=teal,width=5)
            img.paste(ref,(x,y),mask)
        else:
            draw_car(d,270,535,1.20,lime,p*9)
        pill((48,292,492,350),"ALVAN  •  SALES JAECOO PALEMBANG",navy,lime,16)
        centered(d,"JAECOO  +  OMODA",650,font(26,True),"#FFFFFF",450)
        rr(d,(48,704,492,770),18,lime)
        centered(d,"KUNJUNGI WEBSITE RESMI",718,font(14,True),navy,420)
        centered(d,"jaecoopalembang.web.id",741,font(17,True),navy,420)
    else: draw_person(d,270,440,p)
    # Keep the selected real vehicle visible in every explainer scene, not only the car scene.
    if VEHICLE_IMAGE is not None and v not in ("car","promo"):
        ref=VEHICLE_IMAGE.copy(); ref.thumbnail((132,92))
        mask=Image.new("L",ref.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,ref.width,ref.height),radius=12,fill=255)
        x=W-ref.width-22; y=188
        d.rounded_rectangle((x-5,y-5,x+ref.width+5,y+ref.height+5),radius=16,fill="#FFFFFF",outline=teal,width=3)
        img.paste(ref,(x,y),mask)
        rr(d,(x-2,y+ref.height+8,x+ref.width+2,y+ref.height+34),8,navy)
        centered(d,"UNIT PILIHAN",y+ref.height+12,font(10,True),lime,ref.width-8,max_lines=1)
    words=scene.get("narration","").split()
    chunks=[" ".join(words[i:i+5]) for i in range(0,len(words),5)] or [""]
    weights=[max(1,sum(len(w) for w in chunk.split())) for chunk in chunks]
    total_weight=sum(weights); target=p*total_weight; acc=0; active_chunk=0
    for ci,weight in enumerate(weights):
        if target < acc+weight:
            active_chunk=ci; break
        acc+=weight
    cap=caption_lines(chunks[active_chunk],font(17,True),444)
    panel_y=832; rr(d,(22,808,518,940),18,"#FFFFFF",outline="#C7DAD6",width=2)
    for line in cap:
        centered(d,line,panel_y,font(17,True),ink,444,max_lines=1); panel_y+=28
    d.rounded_rectangle((25,950,515,958),radius=4,fill="#C8D8D4")
    d.rounded_rectangle((25,950,25+int(490*p),958),radius=4,fill=teal)
    # Blend a real-time rendered 3D Blender scene beneath the typography and captions.
    if BLENDER_FRAME_DIR is not None:
        render_index = min(BLENDER_FRAME_COUNT, max(1, idx + 1))
        background_path=Path(BLENDER_FRAME_DIR)/f"frame_{render_index:04d}.png"
        if background_path.exists():
            with Image.open(background_path) as source:
                bg=source.convert("RGB").resize((W,H),Image.Resampling.LANCZOS)
            region=(0,165,W,808)
            img.paste(bg.crop(region),region[:2])
    push=0.018+0.026*math.sin(p*math.pi)**1.4
    zoom=1+push; nw,nh=int(W*zoom),int(H*zoom)
    img=img.resize((nw,nh),Image.Resampling.LANCZOS); ox=(nw-W)//2+int(8*math.sin(p*math.pi*2)); oy=(nh-H)//2+int(3*math.sin(p*math.pi))
    return img.crop((max(0,ox),max(0,oy),max(0,ox)+W,max(0,oy)+H))

def make_subtitles(scenes, durations):
    cursor=0.0; lines=[]
    for i,(scene,duration) in enumerate(zip(scenes,durations),1):
        start=cursor; end=cursor+duration
        lines.append(f"{i}\n{stamp(start)} --> {stamp(max(start+0.45,end-0.04))}\n{scene['narration']}\n")
        cursor=end+0.24
    path=WORK/"captions.srt"
    path.write_text("\n".join(lines),encoding="utf-8")
    return path


def stamp(seconds):
    ms=int(max(0,seconds)*1000)
    h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def neural_voice(scene_texts):
    clips=[]; durations=[]
    api_key=os.environ.get("ELEVENLABS_API_KEY","").strip()
    voice_id=os.environ.get("ELEVENLABS_VOICE_ID","eESTQeTcGUli0jYysKtx")
    model_id=os.environ.get("ELEVENLABS_MODEL_ID","eleven_multilingual_v2")
    edge_voice=os.environ.get("EDGE_TTS_VOICE","id-ID-ArdiNeural")
    provider="ElevenLabs "+voice_id if api_key else "Microsoft Edge Neural Indonesian"
    for index,text in enumerate(scene_texts,1):
        mp3=WORK/f"voice-{index:02d}.mp3"; wav=WORK/f"voice-{index:02d}.wav"
        if api_key:
            payload=json.dumps({"text":text,"model_id":model_id,"voice_settings":{"stability":0.42,"similarity_boost":0.82,"style":0.28,"use_speaker_boost":True}}).encode("utf-8")
            req=urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                data=payload,
                headers={"xi-api-key":api_key,"Content-Type":"application/json","Accept":"audio/mpeg"},
                method="POST")
            try:
                with urllib.request.urlopen(req,timeout=180) as response:
                    mp3.write_bytes(response.read())
                if mp3.stat().st_size<1000:
                    raise RuntimeError("ElevenLabs mengembalikan audio kosong.")
            except urllib.error.HTTPError as error:
                detail=error.read().decode("utf-8",errors="replace")[:1200]
                try:
                    api_error=json.loads(detail).get("detail",{})
                except (ValueError,AttributeError):
                    api_error={}
                if error.code in (401, 402, 403):
                    print(f"WARNING: ElevenLabs TTS ditolak (HTTP {error.code}; {api_error.get('code', 'akses/kuota/voice tidak diizinkan')}). Beralih ke Microsoft Edge Indonesian Neural agar render tetap berjalan.", flush=True)
                    provider="Microsoft Edge Neural (fallback: ElevenLabs voice requires paid plan)"
                    proc=subprocess.run([sys.executable,"-m","edge_tts","--voice",edge_voice,"--rate=+0%","--pitch=+0Hz","--text",text,"--write-media",str(mp3)],capture_output=True,text=True,timeout=180)
                    if proc.returncode or not mp3.exists() or mp3.stat().st_size<1000:
                        raise RuntimeError("Fallback Edge TTS gagal: "+proc.stderr[-500:])
                else:
                    raise RuntimeError(f"ElevenLabs TTS HTTP {error.code}: {detail}") from None
        else:
            provider="Microsoft Edge Neural"
            proc=subprocess.run([sys.executable,"-m","edge_tts","--voice",edge_voice,"--rate=+5%","--pitch=+1Hz","--text",text,"--write-media",str(mp3)],capture_output=True,text=True,timeout=180)
            if proc.returncode or not mp3.exists() or mp3.stat().st_size<1000:
                raise RuntimeError("Neural TTS gagal: "+proc.stderr[-500:])
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(mp3),"-ar","48000","-ac","1","-c:a","pcm_s16le",str(wav)])
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(wav)]))
        durations.append(float(probe["format"]["duration"])); clips.append(wav)
    output=WORK/"narration.wav"
    with wave.open(str(clips[0]),"rb") as first: params=first.getparams()
    silence=b"\x00"*(int(params.framerate*.24)*params.nchannels*params.sampwidth)
    with wave.open(str(output),"wb") as combined:
        combined.setparams(params)
        for i,clip in enumerate(clips):
            with wave.open(str(clip),"rb") as part: combined.writeframes(part.readframes(part.getnframes()))
            if i<len(clips)-1: combined.writeframes(silence)
    os.environ["AVF_TTS_PROVIDER"]=provider
    return output,durations

def make_sound_design(scenes, scene_durations, total_duration):
    """Adaptive music bed plus scene-synced procedural and AI Foley."""
    import random, struct
    rate=24000; count=int(total_duration*rate)
    fx=[0.0]*count; music=[0.0]*count; rng=random.Random(91)
    chords=[(110.0,138.59,164.81),(98.0,123.47,146.83),(123.47,155.56,185.0),(110.0,138.59,164.81)]
    for i in range(count):
        t=i/rate; chord=chords[int(t/5.5)%len(chords)]
        motion=.5+.5*math.sin(2*math.pi*.055*t)
        pad=sum(math.sin(2*math.pi*f*t+.10*math.sin(2*math.pi*.09*t)) for f in chord)/3
        octave=math.sin(2*math.pi*chord[0]*2*t)*.16
        air=math.sin(2*math.pi*660*t+.4*math.sin(2*math.pi*.17*t))*.035
        music[i]=(pad*.16+octave*.035+air)*(.72+.18*motion)
    cue_map={"car":("whoosh",.15,.42),"battery":("energy",.16,.48),"charging":("electric",.13,.42),
      "temperature":("whoosh",.10,.34),"chemistry":("energy",.10,.38),"motor":("motor",.16,.58),
      "energy":("motor",.13,.50),"ac":("electric",.11,.40),"dc":("electric",.11,.40),
      "system":("whoosh",.09,.34),"checklist":("click",.08,.16),"chart":("click",.07,.16),
      "question":("whoosh",.12,.40),"threecars":("whoosh",.10,.38),"hybrid":("energy",.10,.38),"parts":("click",.07,.16),"promo":("whoosh",.18,.62)}
    cursor=0.0; events=[]
    for scene,duration in zip(scenes,scene_durations):
        cue=cue_map.get(scene.get("visual",""))
        if cue:
            kind,level,length_s=cue; at=cursor+min(.42,max(.12,duration*.20))
            start=int(at*rate); length=int(length_s*rate)
            for j in range(length):
                pos=start+j
                if pos>=count: break
                t=j/rate; q=j/max(1,length); env=math.sin(math.pi*q)**1.4
                if kind=="whoosh":
                    noise=rng.random()*2-1
                    val=(noise*.35+math.sin(2*math.pi*(180+520*q)*t)*.65)*env
                elif kind=="energy": val=(math.sin(2*math.pi*(72+28*q)*t)+.28*math.sin(2*math.pi*144*t))*env
                elif kind=="electric":
                    freq=380+560*q; val=(math.sin(2*math.pi*freq*t)+.22*math.sin(2*math.pi*freq*1.51*t))*env
                elif kind=="motor":
                    freq=58+48*q+8*math.sin(2*math.pi*q)
                    val=(math.sin(2*math.pi*freq*t)+.24*math.sin(2*math.pi*freq*2*t))*env
                else: val=(rng.random()*2-1)*env*.35+math.sin(2*math.pi*1250*t)*env*.18
                fx[pos]+=val*level
            events.append((kind,at))
        cursor+=duration+.24
    sfx_path=WORK/"sound-effects.wav"; music_path=WORK/"music-bed.wav"
    def write_wav(path,data,scale):
        with wave.open(str(path),"wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate)
            chunk=bytearray()
            for value in data:
                sample=max(-32767,min(32767,int(value*scale*32767)))
                chunk.extend(struct.pack("<h",sample))
            wf.writeframes(chunk)
    write_wav(sfx_path,fx,.34); write_wav(music_path,music,.34)
    api_key=os.environ.get("ELEVENLABS_API_KEY","").strip()
    if api_key and events:
        prompts={
          "whoosh":"A short soft cinematic air whoosh transition, smooth rising sweep and gentle airy tail, clean studio sound, subtle, no music, no voice.",
          "energy":"A warm low electronic energy pulse powering up, restrained sub-bass swell with a clean resonant tail, subtle educational technology Foley, no music, no voice.",
          "electric":"A precise electric current activation sound, tiny bright electrical shimmer and a soft rising digital chirp, clean and understated, no music, no voice.",
          "motor":"A compact electric motor rotor spinning up smoothly, realistic low mechanical whirr with a brief pitch rise and soft stop, no harsh buzz, no music, no voice.",
          "click":"A quiet premium interface confirmation tick, crisp muted mechanical-glass click with a very short tail, no music, no voice."}
        generated={}
        for kind in sorted({event[0] for event in events}):
            try:
                payload=json.dumps({"text":prompts[kind],"model_id":"eleven_text_to_sound_v3","duration_seconds":1.0 if kind!="motor" else 1.35,"prompt_influence":0.58,"loop":False}).encode("utf-8")
                req=urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",data=payload,headers={"xi-api-key":api_key,"Content-Type":"application/json","Accept":"audio/mpeg"},method="POST")
                with urllib.request.urlopen(req,timeout=120) as response: raw=response.read()
                if len(raw)<1000: raise RuntimeError("audio response too small")
                mp3=WORK/f"sfx-ai-{kind}.mp3"; wav=WORK/f"sfx-ai-{kind}.wav"; mp3.write_bytes(raw)
                run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(mp3),"-af","highpass=f=100,lowpass=f=9500,loudnorm=I=-22:TP=-2:LRA=7","-ar",str(rate),"-ac","1","-c:a","pcm_s16le",str(wav)])
                generated[kind]=wav; print(f"ElevenLabs SFX generated: {kind}",flush=True)
            except urllib.error.HTTPError as error:
                detail=error.read().decode("utf-8",errors="replace")[:300]
                print(f"WARNING: ElevenLabs SFX {kind} unavailable (HTTP {error.code}); using procedural Foley. {detail}",flush=True)
            except Exception as error: print(f"WARNING: ElevenLabs SFX {kind} failed; using procedural Foley: {str(error)[:200]}",flush=True)
        if generated:
            cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(sfx_path)]
            active=[]; next_input=1
            for kind,at in events:
                if kind not in generated: continue
                cmd += ["-i",str(generated[kind])]; active.append((next_input,at)); next_input+=1
            if active:
                filters=["[0:a]volume=.72[base]"]; labels=["[base]"]
                for n,(input_index,at) in enumerate(active,1):
                    delay=max(0,int(at*1000))
                    filters.append(f"[{input_index}:a]volume=.48,afade=t=in:st=0:d=.025,afade=t=out:st=.72:d=.28,adelay={delay}|{delay},atrim=duration={total_duration:.3f}[g{n}]")
                    labels.append(f"[g{n}]")
                filters.append("".join(labels)+f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=.88[out]")
                mixed=WORK/"sound-effects-mixed.wav"
                try:
                    run(cmd+["-filter_complex",";".join(filters),"-map","[out]","-t",f"{total_duration:.3f}",str(mixed)])
                    mixed.replace(sfx_path)
                except Exception as error: print(f"WARNING: generated SFX mix failed; keeping procedural Foley: {str(error)[:200]}",flush=True)
    return sfx_path,music_path

def main():
    global ACTIVE_BRAND
    WORK.mkdir(exist_ok=True)
    manifest={"jobId":"smoke-test","userId":"smoke-test","expires":"0","signature":"0","brand":"JAECOO","topic":"regenerative braking","duration":30} if os.environ.get("SMOKE_TEST")=="1" else fetch_manifest()
    global VEHICLE_IMAGE
    ACTIVE_BRAND=manifest["brand"]; topic=manifest["topic"]; brand=manifest["brand"]; duration=int(manifest["duration"])
    VEHICLE_IMAGE = None
    if manifest.get("vehicleAssetKey") and os.environ.get("VEHICLE_ASSET_URL"):
        query=urllib.parse.urlencode({"job_id":manifest["jobId"],"user_id":manifest["userId"],"expires":manifest["expires"],"signature":manifest["signature"],"key":manifest["vehicleAssetKey"]})
        request=urllib.request.Request(os.environ["VEHICLE_ASSET_URL"]+"?"+query,headers={"User-Agent":"AI-Video-Factory-Renderer","Accept":"image/*"})
        try:
            with urllib.request.urlopen(request,timeout=45) as response:
                raw_image=response.read()
                if len(raw_image)<256: raise RuntimeError("Foto kendaraan kosong atau rusak.")
                suffix=".png" if "png" in response.headers.get("Content-Type","").lower() else ".jpg"
                image_path=WORK/("vehicle-reference"+suffix)
                image_path.write_bytes(raw_image)
            with Image.open(image_path) as source_image:
                source_image.verify()
            VEHICLE_IMAGE=Image.open(image_path).convert("RGB")
            print(f"Vehicle photo reference loaded for render: {manifest['vehicleAssetKey']}",flush=True)
        except urllib.error.HTTPError as error:
            detail=error.read().decode("utf-8",errors="replace")[:800]
            raise RuntimeError(f"Foto kendaraan gagal diambil (HTTP {error.code}): {detail}") from None
        except Exception as error:
            raise RuntimeError("Foto kendaraan gagal diproses: "+str(error)[:500]) from None
    scenes=choose_script(topic,duration)
    # Mandatory branded outro on every generated video.
    scenes.append({
        "narration":"Lagi cari mobil JAECOO atau OMODA di Palembang? Saya Alvan, Sales JAECOO Palembang. Yuk, lihat model dan info terbarunya di jaecoopalembang.web.id. Sampai ketemu!",
        "visual":"promo",
        "title":"MAU KENALAN DENGAN JAECOO & OMODA?"
    })
    print("Narration:", " ".join(x["narration"] for x in scenes),flush=True)
    audio,spoken=neural_voice([x["narration"] for x in scenes])
    clip_durations=[d+.48 for d in spoken]
    total_video=sum(clip_durations)-.36*(len(clip_durations)-1)
    print(f"Neural voice {sum(spoken):.2f}s; edited video {total_video:.2f}s",flush=True)
    make_subtitles(scenes,spoken)
    clips=[]
    global BLENDER_FRAME_DIR, BLENDER_RENDER_FRAMES, BLENDER_FRAME_COUNT
    blender_bin=shutil.which("blender") if os.environ.get("AVF_DISABLE_BLENDER")!="1" else None
    blender_script=Path(__file__).with_name("blender_3d_scene.py")
    for n,(scene,seconds) in enumerate(zip(scenes,clip_durations),1):
        frames=max(24,round(seconds*FPS)); folder=WORK/f"scene-{n:02d}"; folder.mkdir(exist_ok=True)
        BLENDER_FRAME_DIR=None
        if blender_bin and blender_script.exists():
            blender_dir=folder/"blender"; blender_dir.mkdir(exist_ok=True)
            print(f"Rendering procedural 3D scene {n}/{len(scenes)} ({scene['visual']}) with Blender...",flush=True)
            try:
                vehicle_model = "J5" if "j5" in topic.lower() else ("J8" if "j8" in topic.lower() else "J7")
                render_frames = min(frames, BLENDER_RENDER_FRAMES)
                subprocess.run([blender_bin,"-b","-t","2","--python",str(blender_script),"--",scene["visual"],str(render_frames),str(blender_dir/"frame_"),vehicle_model],check=True,timeout=180,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                if len(list(blender_dir.glob("frame_*.png")))>=render_frames:
                    # Motion-compensated interpolation converts the lightweight Blender keyframes
                    # into a full-rate background sequence. This avoids holding each 3D frame
                    # for many output frames (the source of the visible judder).
                    smooth_dir=folder/"blender-smooth"; smooth_dir.mkdir(exist_ok=True)
                    source_fps=render_frames/max(1.0,frames/FPS)
                    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate",f"{source_fps:.6f}","-i",str(blender_dir/"frame_%04d.png"),"-vf",f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1","-frames:v",str(frames),"-fps_mode","passthrough",str(smooth_dir/"frame_%04d.png")],check=True,timeout=120)
                    smooth_count=len(list(smooth_dir.glob("frame_*.png")))
                    if smooth_count < frames:
                        raise RuntimeError(f"Motion interpolation incomplete: {smooth_count}/{frames} frames")
                    BLENDER_FRAME_COUNT = frames
                    BLENDER_FRAME_DIR=smooth_dir
                    print(f"Blender 3D: {render_frames} keyframes motion-interpolated to {frames} smooth frames",flush=True)
                else:
                    print("WARNING: Blender output incomplete; using 2D fallback for this scene.",flush=True)
            except Exception as error:
                print(f"WARNING: Blender scene failed; using 2D fallback: {str(error)[:300]}",flush=True)
        else:
            print("Blender unavailable; using legacy 2D scene renderer.",flush=True)
        for frame in range(frames): draw_frame(scene,frame,frames).save(folder/f"frame-{frame:04d}.png",optimize=False)
        clip=WORK/f"scene-{n:02d}.mp4"
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate",str(FPS),"-i",str(folder/"frame-%04d.png"),"-vf","scale=1080:1920:flags=lanczos,fps=30,format=yuv420p","-an","-c:v","libx264","-preset","ultrafast","-crf","23","-movflags","+faststart",str(clip)])
        clips.append(clip)
    inputs=[]
    for clip in clips: inputs += ["-i",str(clip)]
    filters=[]; current="[0:v]"; accumulated=clip_durations[0]
    transition_duration=0.36
    transitions=["fade","smoothleft","fade","smoothright","wipeup","fadeblack","smoothleft"]
    for i in range(1,len(clips)):
        out=f"[v{i}]"; filters.append(f"{current}[{i}:v]xfade=transition={transitions[(i-1)%len(transitions)]}:duration={transition_duration:.2f}:offset={accumulated-transition_duration:.3f}{out}")
        current=out; accumulated+=clip_durations[i]-transition_duration
    edited=WORK/"edited-video.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y",*inputs,"-filter_complex",";".join(filters),"-map",current,"-an","-r","30","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",str(edited)])
    sfx,music=make_sound_design(scenes,[d+.24 for d in spoken],total_video)
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(edited),"-i",str(audio),"-i",str(music),"-i",str(sfx),"-filter_complex",
         "[1:a]highpass=f=80,lowpass=f=10500,equalizer=f=180:t=q:w=1:g=1.2,equalizer=f=3200:t=q:w=1:g=1.4,volume=1.05,acompressor=threshold=-22dB:ratio=2.4:attack=12:release=260:makeup=1.4,asplit=3[voice][musicctrl][fxctrl];[2:a]lowpass=f=5200,volume=.13[bedin];[bedin][musicctrl]sidechaincompress=threshold=0.018:ratio=10:attack=18:release=520[bed];[3:a]lowpass=f=7800,highpass=f=100,volume=.34[fxin];[fxin][fxctrl]sidechaincompress=threshold=0.025:ratio=5:attack=8:release=260[fx];[voice][bed][fx]amix=inputs=3:duration=longest:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=.90[a]",
         "-map","0:v:0","-map","[a]","-t",f"{total_video:.2f}","-r","30","-c:v","copy","-c:a","aac","-b:a","192k","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT)])
    final=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height","-of","json",str(OUT)]))
    video=next((x for x in final["streams"] if x.get("codec_name")=="h264"),None)
    if not video or video.get("width")!=1080 or video.get("height")!=1920: raise RuntimeError("Output bukan H.264 1080x1920.")
    if OUT.stat().st_size<100000: raise RuntimeError("File MP4 terlalu kecil.")
    blueprint={"brand":brand,"topic":topic,"duration":float(final["format"]["duration"]),"style":"brand-inspired JAECOO/OMODA SUV explainer, animated cinematic outro, kinetic captions and layered synchronized sound design","voice":os.environ.get("AVF_TTS_PROVIDER",("ElevenLabs "+os.environ.get("ELEVENLABS_VOICE_ID","UFHqTMrq8xJwvZqvLPBv")) if os.environ.get("ELEVENLABS_API_KEY") else ("Microsoft neural Indonesian "+os.environ.get("EDGE_TTS_VOICE","id-ID-ArdiNeural"))),"scene_audio_durations":spoken,"scenes":scenes}
    (WORK/"blueprint.json").write_text(json.dumps(blueprint,ensure_ascii=False,indent=2),encoding="utf-8")
    if os.environ.get("SMOKE_TEST")=="1":
        print(f"SMOKE PASS: {final['format']['duration']}s, {OUT.stat().st_size} bytes, neural narration + transitions + SFX.",flush=True); return
    params=urllib.parse.urlencode({"job_id":manifest["jobId"],"user_id":manifest["userId"],"expires":manifest["expires"],"signature":manifest["signature"],"run_id":os.environ["GITHUB_RUN_ID"]})
    req=urllib.request.Request(os.environ["OUTPUT_UPLOAD_BASE_URL"]+"?"+params,data=OUT.read_bytes(),headers={"Content-Type":"video/mp4","Content-Length":str(OUT.stat().st_size),"Authorization":"Bearer "+os.environ["OIDC_TOKEN"],"User-Agent":"Mozilla/5.0"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=300) as response:
            result=json.loads(response.read().decode())
            if not result.get("success"): raise RuntimeError("R2 tidak mengonfirmasi unggahan video.")
    except urllib.error.HTTPError as error: raise RuntimeError(f"Upload video gagal HTTP {error.code}: "+error.read().decode("utf-8",errors="replace")[:1200]) from None
    print(f"SUCCESS: {brand} '{topic}' — {final['format']['duration']} sec, {OUT.stat().st_size} bytes.",flush=True)

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print("EDUCATION ANIMATION FAILED:",str(exc),file=sys.stderr)
        sys.exit(1)
