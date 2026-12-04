#!/usr/bin/env python3
"""NVIDIA-planned Indonesian explainer renderer with procedural 3D scenes and precise narration sync."""
import json, math, os, shutil, subprocess, sys, urllib.parse, urllib.request, urllib.error, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from editorial_brain import build_script as build_editorial_script
from isometric_art import draw_isometric_stage

ROOT = Path.cwd()
WORK = ROOT / "education-work"
OUT = ROOT / "ai-video-factory-final.mp4"
W, H, FPS = 540, 960, 30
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
  ("Setiap kali mobil listrik melambat, ada energi gerak yang sebenarnya belum habis. Tapi ke mana energi itu pergi? Ternyata, sebagian bisa diambil kembali.", "car", "ENERGI SAAT REM, KE MANA?"),
  ("Coba bayangkan roda masih berputar, sementara kamu mulai melepas pedal gas atau mengerem. Di momen inilah motor listrik bisa berganti peran.", "motor", "MOTOR JADI GENERATOR"),
  ("Alih-alih hanya memakai listrik untuk memutar roda, motor kini bekerja seperti generator. Putaran roda mendorong motor dan menghasilkan energi listrik.", "energy", "GERAK JADI LISTRIK"),
  ("Listrik yang dihasilkan tidak asal dimasukkan ke baterai. Inverter dan sistem kontrol mengatur arusnya, lalu baterai menerima energi sesuai kondisi yang diizinkan.", "battery", "KEMBALI KE BATERAI"),
  ("Karena itu, efeknya bisa terasa saat lalu lintas stop-and-go. Mobil sering melambat, dan sistem punya lebih banyak kesempatan memulihkan sebagian energi.", "car", "MEMBANTU EFISIENSI"),
  ("Tapi jangan salah paham: energi tidak kembali seratus persen. Sebagian tetap hilang sebagai panas dan hambatan. Regenerative braking bukan energi gratis.", "temperature", "BUKAN ENERGI GRATIS"),
  ("Lalu, seberapa banyak yang bisa pulih? Itu dipengaruhi kecepatan, suhu, kondisi baterai, kemiringan jalan, dan setelan pengereman. Jadi hasilnya tidak selalu sama.", "chart", "HASILNYA BISA BERBEDA"),
  ("Lain kali saat mobil listrik melambat, ingat: sebagian geraknya bisa berubah menjadi listrik. Teknologi EV apa lagi yang masih bikin kamu penasaran? Tulis di komentar, kita bedah berikutnya.", "energy", "SEKARANG KAMU TAHU")
 ],
 "baterai lfp": [
  ("Dua mobil sama-sama listrik, tapi karakter baterainya bisa berbeda. Salah satu nama yang sering muncul adalah LFP. Apa yang membuatnya menarik?", "battery", "KENAPA BATERAI LFP?"),
  ("Pertama, LFP bukan nama merek. Ini jenis kimia baterai, singkatan dari lithium iron phosphate: lithium, besi, dan fosfat.", "chemistry", "LITHIUM • BESI • FOSFAT"),
  ("Susunan kimia ini dikenal punya stabilitas termal yang baik. Ini membantu dari sisi pengelolaan panas, meski baterai tetap membutuhkan sistem pemantauan dan perlindungan.", "temperature", "STABILITAS TERMAL"),
  ("LFP juga punya potensi umur siklus yang panjang. Namun hasil nyatanya bergantung pada desain sel, BMS, suhu kerja, dan kebiasaan pengisian.", "chart", "UMUR SIKLUS"),
  ("Ada komprominya. Kepadatan energi LFP umumnya lebih rendah dibanding beberapa kimia lain. Artinya, ukuran dan bobot paket baterai perlu diperhitungkan.", "battery", "ADA PLUS DAN MINUS"),
  ("Di sinilah BMS dan sistem pendingin berperan. Keduanya membantu memantau tegangan dan suhu agar sel bekerja dalam batas yang dirancang.", "charging", "BMS IKUT BERPERAN"),
  ("Jadi, jangan memilih mobil hanya dari tulisan LFP. Periksa kapasitas kWh, garansi, jarak tempuh, kemampuan charging, dan dukungan purna jualnya.", "checklist", "CEK MENYELURUH"),
  ("Kalau harus memilih, mana yang paling penting buat kamu: jarak tempuh, umur baterai, atau kecepatan charging? Tulis pilihanmu dan alasannya. Itu yang layak kita bandingkan.", "question", "PAHAM LFP LEBIH MUDAH")
 ],
 "bev hev phev": [
  ("BEV, HEV, PHEV—kedengarannya cuma beda satu huruf. Tapi kalau tertukar, kita bisa salah memahami cara mobil itu bergerak. Yuk, bedah satu per satu.", "threecars", "TIGA JENIS, TIGA CARA"),
  ("Kita mulai dari BEV. Ini mobil listrik murni: motor listrik menggerakkan roda, sementara baterai menjadi sumber energi utamanya.", "battery", "BEV • LISTRIK MURNI"),
  ("Karena tidak mengandalkan mesin bensin, energi BEV diisi dari luar melalui charger. Jadi, akses pengisian menjadi bagian penting dari rutinitas pemiliknya.", "charging", "BEV DIISI DARI LUAR"),
  ("Berikutnya HEV. Mesin bensin dan motor listrik bekerja bersama. Baterainya umumnya mendapat energi dari mesin dan pengereman regeneratif, bukan diisi lewat colokan.", "hybrid", "HEV • HYBRID"),
  ("Nah, PHEV juga punya mesin dan motor listrik. Bedanya, baterainya bisa diisi dari colokan, sehingga perjalanan tertentu bisa dilakukan dengan tenaga listrik saja.", "charging", "PHEV • PLUG-IN HYBRID"),
  ("Cara cepat mengingatnya begini: BEV listrik murni, HEV hybrid yang mengisi baterai sendiri, sedangkan PHEV hybrid yang bisa di-charge dari luar.", "threecars", "INGAT PERBEDAANNYA"),
  ("Jadi, pilihan tidak bisa disamaratakan. Pertimbangkan jarak harian, akses charger di rumah, dan seberapa sering kamu bepergian jauh.", "chart", "SESUAIKAN RUTINITAS"),
  ("Sekarang coba cek mobil yang sedang kamu incar: bisa di-charge dari colokan, atau baterainya mengisi sendiri? Tulis BEV, HEV, atau PHEV di komentar kalau sudah bisa membedakannya.", "checklist", "PILIH DENGAN PAHAM")
 ],
 "ac dc charging": [
  ("Dua colokan, sama-sama untuk mobil listrik. Tapi kenapa satu prosesnya bisa jauh lebih cepat? Kuncinya ada pada perbedaan charging AC dan DC.", "charging", "AC VS DC CHARGING"),
  ("Pada charging AC, listrik bolak-balik masuk ke mobil lebih dulu. Onboard charger di dalam kendaraan kemudian mengubahnya menjadi arus searah yang bisa disimpan baterai.", "ac", "AC • KONVERSI DI MOBIL"),
  ("Karena proses konversinya terjadi di dalam mobil, kecepatan AC ikut dibatasi kemampuan onboard charger. Jadi, bukan cuma wall charger yang menentukan.", "battery", "BATAS ONBOARD CHARGER"),
  ("Pada charging DC, konversi utamanya sudah dilakukan di stasiun pengisian. Arus searah kemudian dikirim ke baterai, sehingga pengisian berdaya tinggi lebih memungkinkan.", "dc", "DC • KONVERSI DI STASIUN"),
  ("Itulah alasan DC fast charging umumnya bisa menawarkan daya lebih tinggi. Tapi cepat atau lambatnya tetap mengikuti batas kemampuan mobil dan stasiun.", "charging", "DC FAST CHARGING"),
  ("Ada satu hal yang sering terlewat: mobil tidak selalu menerima daya puncak sepanjang pengisian. Suhu baterai dan persentase kapasitas ikut mengubah kecepatannya.", "temperature", "DAYA BISA BERUBAH"),
  ("Sebelum memilih tempat charging, cek tiga hal: kemampuan AC mobil, batas DC yang didukung, dan konektor yang digunakan. Jangan hanya terpaku angka di mesin charger.", "checklist", "CEK KOMPATIBILITAS"),
  ("Sekarang coba tebak: kalau kamu mengisi mobil semalaman di rumah, mana yang lebih masuk akal? Tulis AC atau DC, lalu ceritakan alasannya.", "question", "PILIH SESUAI KEBUTUHAN")
 ],
 "motor listrik": [
  ("Mobil listrik tidak punya suara mesin seperti mobil bensin. Tapi dari mana tenaga untuk memutar rodanya berasal? Jawabannya ada pada rangkaian komponen yang bekerja berurutan.", "car", "RAHASIA DI BALIK RODA"),
  ("Kita mulai dari baterai. Anggap ini sebagai tempat penyimpanan energi. Dari sinilah listrik arus searah atau DC disuplai ke sistem penggerak.", "battery", "1 • BATERAI MENYIMPAN"),
  ("Sekarang pedal gas ditekan. Sensor membaca permintaan pengemudi, lalu controller menentukan seberapa besar tenaga yang perlu dikirim ke motor.", "system", "2 • KONTROL DAYA"),
  ("Berikutnya inverter mengambil peran penting. Komponen ini mengubah dan mengatur listrik agar motor mendapat suplai yang sesuai dengan kecepatan dan torsi yang diminta.", "motor", "3 • INVERTER MENGATUR ARUS"),
  ("Sekarang kita sampai ke motor. Energi listrik diubah menjadi putaran elektromagnetik. Dari putaran inilah torsi terbentuk dan siap menggerakkan roda.", "energy", "4 • MOTOR MEMUTAR RODA"),
  ("Putaran itu diteruskan melalui reduksi gear ke roda. Karena motor listrik bisa menghasilkan torsi sejak putaran rendah, respons awalnya dapat terasa spontan.", "car", "5 • RODA BERGERAK"),
  ("Dan alurnya tidak berhenti di situ. Saat mobil melambat, motor bisa bekerja sebagai generator. Sebagian energi gerak diubah lagi menjadi listrik untuk baterai.", "energy", "BONUS • ENERGI DIPULIHKAN"),
  ("Sekarang coba urutkan lagi: baterai, controller, inverter, motor, lalu roda. Kalau satu bagian ini menarik buat dibahas lebih dalam, tulis di komentar. Kita bongkar cara kerjanya di video berikutnya.", "checklist", "BATERAI → RODA")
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
    # Route intent-driven topics through the editorial brain before legacy explainer templates.
    editorial = build_editorial_script(topic, ACTIVE_BRAND, duration)
    if editorial:
        return editorial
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
          ("Pernah bertanya-tanya bagaimana " + topic + " bekerja? Daripada cuma menebak, yuk kita lihat prosesnya satu per satu.", "question", "ADA YANG MENARIK DI SINI"),
          ("Pertama, kita kenali dulu bagian-bagian utamanya. Masing-masing punya tugas, dan semuanya saling terhubung.", "parts", "KENALI KOMPONENNYA"),
          ("Sekarang ikuti alurnya. Perhatikan bagaimana energi atau sinyal berpindah dari satu komponen ke komponen berikutnya.", "system", "IKUTI ALURNYA"),
          ("Menariknya, satu bagian tidak bekerja sendirian. Ada yang memberi masukan, lalu komponen lain merespons sesuai kebutuhan.", "motor", "SEMUA SALING TERHUBUNG"),
          ("Saat digunakan sehari-hari, hasilnya bisa berbeda tergantung desain sistem, kondisi kendaraan, dan spesifikasinya.", "car", "KONDISI MENENTUKAN"),
          ("Tentu ada batasannya juga. Tidak semua teknologi selalu bekerja di kondisi paling ideal.", "chart", "ADA FAKTOR PEMBATAS"),
          ("Jadi, jangan berhenti di istilahnya saja. Pahami cara kerjanya dan cek spesifikasi resmi sebelum membandingkan.", "checklist", "PERIKSA SUMBER RESMI"),
          ("Sekarang kamu sudah melihat alurnya dari awal sampai akhir. Bagian mana yang ingin kamu lihat lebih dekat? Tulis di komentar, kita lanjutkan pembahasannya.", "question", "BAGIAN MANA LAGI?")
        ]
    if duration == 30:
        scenes = [scenes[i] for i in (0, 1, 3, 5, 7) if i < len(scenes)]
    elif duration == 45:
        scenes = scenes[:6] + [scenes[-1]]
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

def draw_reference_stage(d, scene, p):
    """Flat side-scrolling 2D scenes inspired by the supplied reference video."""
    navy="#263746"; teal="#26A58F"; lime="#F0D45B"; red="#E85C55"; blue="#55A9C9"
    v=scene.get("visual","")
    # Every family gets a different set: city road, charging plaza, battery lab, drivetrain or chart.
    if v in ("car","threecars","hybrid","question","promo"):
        d.rectangle((0,165,W,650),fill="#DCECF0")
        # Parallax clouds drift at a slower speed than the skyline.
        for ci in range(4):
            cx=(ci*178-int(p*95))%700-80; cy=218+(ci%2)*55
            d.ellipse((cx,cy,cx+58,cy+19),fill="#F7FBF7")
            d.ellipse((cx+17,cy-12,cx+45,cy+18),fill="#F7FBF7")
        for i in range(9):
            x=i*72-int(p*52)%72; h=130+(i*37)%115
            d.rectangle((x,650-h,x+58,650),fill=["#C3D8DD","#B8D0D5","#D0E0DF"][i%3])
            for wy in range(650-h+15,630,25):
                for wx in range(x+9,x+53,17): d.rectangle((wx,wy,wx+7,wy+9),fill="#F4F2DF")
        d.rectangle((0,650,W,808),fill="#59636A")
        for i in range(8):
            x=(i*100-int(p*420))%720-100
            d.rounded_rectangle((x,724,x+54,731),radius=3,fill="#F7F3DD")
        def car(cx,cy,color,s):
            x=int(cx-75*s); y=int(cy-26*s)
            d.rounded_rectangle((x,y+17*s,x+150*s,y+53*s),radius=12,fill=color,outline=navy,width=2)
            d.polygon([(x+25*s,y+18*s),(x+48*s,y-5*s),(x+111*s,y-5*s),(x+132*s,y+18*s)],fill="#F5F1DF",outline=navy)
            d.polygon([(x+52*s,y),(x+68*s,y),(x+68*s,y+15*s),(x+38*s,y+15*s)],fill="#8EC4D0")
            d.polygon([(x+75*s,y),(x+108*s,y),(x+124*s,y+15*s),(x+75*s,y+15*s)],fill="#8EC4D0")
            for wx in (x+35*s,x+116*s):
                d.ellipse((wx-14*s,y+46*s,wx+14*s,y+74*s),fill="#202A32",outline="#F6F0DE",width=2)
                d.ellipse((wx-5*s,y+55*s,wx+5*s,y+65*s),fill="#AFC5C8")
                wheel_angle=p*math.pi*8
                for spoke in range(4):
                    ang=wheel_angle+spoke*math.pi/2
                    d.line((wx,y+60*s,wx+math.cos(ang)*10*s,y+60*s+math.sin(ang)*10*s),fill="#FFFFFF",width=max(1,int(2*s)))
        # Speed streaks and suspension bounce give the vehicles visible momentum.
        for streak in range(7):
            sx=(streak*103-int(p*760))%650-60; sy=680+(streak%3)*28
            d.line((sx,sy,sx+28+(streak%3)*14,sy),fill="#E7F1E8",width=3)
        car(95+(p*360)%560,715+int(math.sin(p*math.pi*8)*4),red,.92)
        if v in ("threecars","hybrid"): car(430-(p*230)%480,675+int(math.sin(p*math.pi*6+1)*4),"#35A99A",.78)
        if v=="promo": car(270,550+int(math.sin(p*math.pi*4)*8),"#35A99A",1.45)
    elif v in ("charging","ac","dc"):
        d.rectangle((0,165,W,808),fill="#E5F0E9")
        for x,col,label in [(92,"#27A78F","AC"),(350,"#287FB4","DC")]:
            d.rounded_rectangle((x,420,x+92,670),radius=13,fill=col,outline=navy,width=3)
            d.rounded_rectangle((x+17,445,x+75,500),radius=6,fill="#DDF4E9")
            d.text((x+28,463),label,font=font(19,True),fill=navy)
            d.line((x+90,510,x+126,545,x+126,632),fill=navy,width=6)
        d.rectangle((0,680,W,808),fill="#626C70")
        # Small electric pulses travel down the charging cable.
        for pulse in range(4):
            q=(p*1.8+pulse*.25)%1
            px=92+int(34*q); py=510+int(122*q)
            d.ellipse((px-6,py-6,px+6,py+6),fill="#F5D96B",outline="#FFFFFF",width=2)
        for k in range(6):
            x=(k*110-int(p*260))%650; d.line((x,748,x+48,748),fill="#F6F0D8",width=4)
        x=32 if v=="ac" else 286
        d.rounded_rectangle((x,220,x+220,355),radius=18,fill="#FFFFFF",outline=teal,width=3)
        centered(d,"AC • DI MOBIL" if v=="ac" else "DC • DI STASIUN",244,font(20,True),navy,200)
        centered(d,"KONVERSI" if v=="ac" else "ARUS LANGSUNG",292,font(17,True),teal,190)
    elif v in ("battery","chemistry","temperature"):
        d.rectangle((0,165,W,808),fill="#E9F0E7")
        d.rounded_rectangle((38,300,502,660),radius=28,fill="#FFFFFF",outline="#B8CFC6",width=4)
        d.text((68,330),"MODUL BATERAI",font=font(22,True),fill=navy)
        for row in range(2):
            for col in range(6):
                x=70+col*68; y=395+row*105
                fill="#E8D66A" if v!="temperature" else ("#E88D65" if (col+row)%3==0 else "#6ABCA5")
                pulse=int(9+5*(.5+.5*math.sin((p*2+col*.28+row*.5)*math.pi*2)))
                d.rounded_rectangle((x,y-pulse//2,x+50,y+76+pulse//2),radius=9,fill=fill,outline="#344B50",width=2)
                d.rectangle((x+17,y-7-pulse//2,x+33,y+2-pulse//2),fill="#344B50")
                if v=="chemistry": d.ellipse((x+17,y+25,x+33,y+41),fill="#FFFFFF")
        if v=="temperature":
            d.rounded_rectangle((90,690,450,745),radius=15,fill="#FFFFFF",outline="#C5D6CE",width=2)
            d.rounded_rectangle((110,710,110+int(300*(.3+.6*p)),725),radius=6,fill="#E98A60")
    elif v in ("motor","energy","system","parts"):
        d.rectangle((0,165,W,808),fill="#E6F0F2")
        for label,x in [("BATERAI",45),("INVERTER",205),("MOTOR",370)]:
            d.rounded_rectangle((x,360,x+125,490),radius=18,fill="#FFFFFF",outline="#7DBAB3",width=3)
            centered(d,label,405,font(17,True),navy,110,1)
        for x in (170,330):
            d.line((x,425,x+28,425),fill=teal,width=7)
            d.polygon([(x+28,425),(x+14,415),(x+14,435)],fill=teal)
            px=x+int((p*45)%28); d.ellipse((px,414,px+16,430),fill=lime,outline=navy,width=1)
        cx,cy=270,640
        d.ellipse((cx-100,cy-100,cx+100,cy+100),fill="#2E4856",outline="#FFFFFF",width=5)
        d.ellipse((cx-68,cy-68,cx+68,cy+68),outline="#8DD3C1",width=13)
        angle=p*math.pi*4
        for k in range(8):
            a=angle+k*math.pi/4
            d.line((cx+math.cos(a)*20,cy+math.sin(a)*20,cx+math.cos(a)*82,cy+math.sin(a)*82),fill=lime,width=9)
        d.ellipse((cx-20,cy-20,cx+20,cy+20),fill="#E9F0E7")
    elif v in ("chart","checklist"):
        d.rectangle((0,165,W,808),fill="#E7F0ED")
        d.rounded_rectangle((34,225,506,735),radius=24,fill="#FFFFFF",outline="#C5D9D0",width=3)
        if v=="chart":
            d.text((65,260),"PERBANDINGAN",font=font(21,True),fill=navy)
            for i,(label,color,val) in enumerate([("EFISIENSI",teal,.78),("DAYA",blue,.58),("SUHU","#E6A35B",.38)]):
                y=365+i*105; d.text((65,y),label,font=font(16,True),fill=navy)
                d.rounded_rectangle((65,y+34,455,y+62),radius=9,fill="#E8EFEC")
                d.rounded_rectangle((65,y+34,65+int(390*val*(.75+.25*p)),y+62),radius=9,fill=color)
        else:
            for i,label in enumerate(("KENALI KEBUTUHAN","CEK SPESIFIKASI","BANDINGKAN OPSI")):
                y=315+i*125-int(16*math.sin(p*math.pi*2+i))
                d.ellipse((75,y,125,y+50),fill=teal)
                d.line((88,y+25,101,y+38,116,y+12),fill="#FFFFFF",width=5)
                d.text((150,y+10),label,font=font(16,True),fill=navy)
    else:
        d.rectangle((0,165,W,808),fill="#EAF1EC")
        d.rounded_rectangle((42,300,498,620),radius=28,fill="#FFFFFF",outline="#BBD2C8",width=3)
        centered(d,scene.get("title","YUK, KITA BAHAS"),365,font(27,True),navy,410)

def camera_focus(scene, p):
    """A deliberate wide-to-detail-to-wide camera move for every explainer beat."""
    visual=scene.get("visual","")
    anchors={
      "car":(.53,.84),"threecars":(.50,.82),"hybrid":(.52,.82),"question":(.50,.72),"promo":(.52,.72),
      "charging":(.29,.55),"ac":(.29,.55),"dc":(.72,.55),
      "battery":(.50,.50),"chemistry":(.50,.50),"temperature":(.50,.56),
      "motor":(.50,.74),"energy":(.50,.74),"system":(.50,.55),"parts":(.50,.55),
      "chart":(.50,.52),"checklist":(.50,.52)
    }
    ax,ay=anchors.get(visual,(.50,.55))
    smooth=lambda x:max(0.0,min(1.0,x))**2*(3-2*max(0.0,min(1.0,x)))
    if p<.18: zoom=1.0
    elif p<.48: zoom=1.0+.62*smooth((p-.18)/.30)
    elif p<.68: zoom=1.62
    elif p<.94: zoom=1.0+.62*(1.0-smooth((p-.68)/.26))
    else: zoom=1.0
    # Slightly move the camera target during the close-up, as if following the detail.
    drift_x=math.sin(p*math.pi*2)*.025
    drift_y=math.sin(p*math.pi*2+.7)*.018
    return zoom,max(0.0,min(1.0,ax+drift_x)),max(0.0,min(1.0,ay+drift_y))


def draw_kinetic_text(d, scene, p):
    """Use TTS word timestamps when available; otherwise estimate a speech-paced rhythm."""
    import re
    words=scene.get("narration","").strip().split()
    if not words: return
    beats=[words[i:i+3] for i in range(0,len(words),3)]
    speech=float(scene.get("_voice_duration",max(1.0,len(words)/2.8)))
    cursor=p*speech
    timings=scene.get("_word_timings")
    active=0; local=0.0
    if timings and len(timings)==len(words):
        for i,beat in enumerate(beats):
            lo=i*3; hi=min(len(words),lo+len(beat))
            begin=float(timings[lo]["start"]); finish=float(timings[hi-1]["end"])
            if cursor < finish+.12 or i==len(beats)-1:
                active=i
                local=max(0,min(1,(cursor-begin)/max(.12,finish-begin)))
                break
    else:
        def syllables(word):
            groups=re.findall(r"[aiueoàèìòùáéíóúâêîôû]+",re.sub(r"[^a-zA-ZÀ-ÿ]","",word.lower()))
            return max(1,len(groups))
        weights=[]
        for beat in beats:
            last=beat[-1]
            pause=.22 if last.endswith((".", "?", "!")) else (.10 if last.endswith(",") else 0)
            weights.append(sum(syllables(w) for w in beat)/4.7+pause)
        elapsed=min(cursor,max(0.0,sum(weights)-.001)); acc=0
        for i,weight in enumerate(weights):
            if elapsed<acc+weight: active=i; break
            acc+=weight
        local=max(0,min(1,(elapsed-acc)/max(.12,weights[active])))
    phrase=" ".join(beats[active]).strip(" ,;:")
    fs=31 if len(phrase)<17 else (27 if len(phrase)<25 else 23)
    fnt=font(fs,True); box=d.textbbox((0,0),phrase,font=fnt); tw=box[2]-box[0]
    while tw>440 and fs>18:
        fs-=1; fnt=font(fs,True); box=d.textbbox((0,0),phrase,font=fnt); tw=box[2]-box[0]
    ease=max(0,min(1,local/.13)); ease=1-(1-ease)**3
    exit_q=max(0,min(1,(local-.88)/.11))
    y0=565+(active%3)*58
    y=int(y0+(1-ease)*42-exit_q*20)
    x=int((W-tw)/2+(1-ease)*(-54 if active%2==0 else 54))
    pad=13; card=(x-pad,y-pad,x+tw+pad,y+fs+pad)
    d.rounded_rectangle((card[0]+4,card[1]+6,card[2]+4,card[3]+6),radius=12,fill="#B9CFC5")
    d.rounded_rectangle(card,radius=12,fill="#214D50",outline="#FFFDF4",width=2)
    d.rounded_rectangle((card[0]+8,card[1]+8,card[0]+14,card[3]-8),radius=3,fill="#E8C85E")
    d.text((x,y),phrase,font=fnt,fill="#FFFDF4")
    line_w=int((tw+12)*max(0,min(1,local/.32)))
    if line_w>0: d.rounded_rectangle((x,y+fs+5,x+line_w,y+fs+9),radius=2,fill="#E8C85E")

def draw_frame(scene, idx, total):
    p=idx/max(1,total-1)
    img=Image.new("RGB",(W,H),"#F3F3E9")
    d=ImageDraw.Draw(img)
    navy="#173746"; ink="#173746"; teal="#1C9D8C"; lime="#E7C65B"
    # A light editorial header like the reference: compact brand cue, animated scene headline.
    d.rectangle((0,0,W,165),fill="#F7F5EA")
    rr(d,(22,18,198,46),9,"#E6E1CD")
    d.text((34,24),"CERITA TEKNOLOGI  /  "+ACTIVE_BRAND,font=font(10,True),fill="#5C665F")
    title=scene.get("title","")
    title_words=title.split()
    title_progress=min(1.0,max(0.0,p/.20))
    visible=max(1,min(len(title_words),int(math.ceil(len(title_words)*title_progress))))
    headline=" ".join(title_words[:visible])
    title_size=30 if len(headline)<25 else 26
    centered(d,headline,72+int((1-title_progress)*15),font(title_size,True),navy,492,max_lines=2)
    # Draw the full illustrated scene on its own layer, then physically move the camera into it.
    stage=Image.new("RGB",(W,H),"#E5EEE9")
    if BLENDER_FRAME_DIR is not None:
        frame_path=BLENDER_FRAME_DIR/f"frame_{idx+1:04d}.png"
        if frame_path.exists():
            with Image.open(frame_path) as rendered:
                stage=rendered.convert("RGB").resize((W,H),Image.Resampling.LANCZOS)
        else:
            sd=ImageDraw.Draw(stage)
            draw_isometric_stage(sd,scene,p)
    else:
        sd=ImageDraw.Draw(stage)
        draw_isometric_stage(sd,scene,p)
    # Use the rendered 3D composition as-is. No automatic punch-in/pull-out crop.
    img.paste(stage.crop((0,165,W,808)),(0,165))
    d=ImageDraw.Draw(img)
    # Short phrases from the spoken story appear as kinetic typography over the scene.
    draw_kinetic_text(d,scene,p)
    # A subtle animated chapter marker replaces the old subtitle/progress panel.
    d.rounded_rectangle((24,944,516,950),radius=3,fill="#D8DED6")
    marker_x=24+int(492*p)
    d.ellipse((marker_x-5,941,marker_x+5,953),fill=teal,outline="#FFFFFF",width=2)
    return img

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
    import base64, re
    clips=[]; durations=[]; all_word_timings=[]
    api_key=os.environ.get("ELEVENLABS_API_KEY","").strip()
    voice_id=os.environ.get("ELEVENLABS_VOICE_ID","eESTQeTcGUli0jYysKtx")
    model_id=os.environ.get("ELEVENLABS_MODEL_ID","eleven_multilingual_v2")
    edge_voice=os.environ.get("EDGE_TTS_VOICE","id-ID-ArdiNeural")
    provider="ElevenLabs "+voice_id if api_key else "Microsoft Edge Neural Indonesian"
    if os.environ.get("AVF_REQUIRE_ELEVENLABS") == "1" and not api_key:
        raise RuntimeError("ElevenLabs wajib digunakan, tetapi ELEVENLABS_API_KEY belum tersedia pada workflow.")
    for index,text in enumerate(scene_texts,1):
        mp3=WORK/f"voice-{index:02d}.mp3"; wav=WORK/f"voice-{index:02d}.wav"
        alignment=None
        if api_key:
            payload=json.dumps({"text":text,"model_id":model_id,"voice_settings":{"stability":0.42,"similarity_boost":0.82,"style":0.28,"use_speaker_boost":True}}).encode("utf-8")
            req=urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128",
                data=payload,headers={"xi-api-key":api_key,"Content-Type":"application/json","Accept":"application/json"},method="POST")
            try:
                with urllib.request.urlopen(req,timeout=180) as response: result=json.loads(response.read().decode("utf-8"))
                mp3.write_bytes(base64.b64decode(result["audio_base64"]))
                alignment=result.get("normalized_alignment") or result.get("alignment")
                if mp3.stat().st_size<1000: raise RuntimeError("ElevenLabs mengembalikan audio kosong.")
            except urllib.error.HTTPError as error:
                detail=error.read().decode("utf-8",errors="replace")[:1200]
                try: api_error=json.loads(detail).get("detail",{})
                except (ValueError,AttributeError): api_error={}
                if error.code in (401,402,403):
                    message=f"ElevenLabs TTS ditolak (HTTP {error.code}; {api_error.get('code','akses/kuota/voice tidak diizinkan')})."
                    if os.environ.get("AVF_REQUIRE_ELEVENLABS") == "1":
                        raise RuntimeError(message+" Perbaiki paket/akses API ElevenLabs; sistem tidak akan mengganti suara ke provider lain.") from None
                    print("WARNING: "+message+" Beralih ke Microsoft Edge Indonesian Neural.",flush=True)
                    provider="Microsoft Edge Neural (fallback: ElevenLabs unavailable)"
                    proc=subprocess.run([sys.executable,"-m","edge_tts","--voice",edge_voice,"--rate=+9%","--pitch=+2Hz","--text",text,"--write-media",str(mp3)],capture_output=True,text=True,timeout=180)
                    if proc.returncode or not mp3.exists() or mp3.stat().st_size<1000: raise RuntimeError("Fallback Edge TTS gagal: "+proc.stderr[-500:])
                else: raise RuntimeError(f"ElevenLabs TTS HTTP {error.code}: {detail}") from None
            except (KeyError,ValueError,TypeError) as error:
                raise RuntimeError("Respons ElevenLabs timestamp tidak valid: "+str(error)) from None
        else:
            provider="Microsoft Edge Neural"
            proc=subprocess.run([sys.executable,"-m","edge_tts","--voice",edge_voice,"--rate=+9%","--pitch=+2Hz","--text",text,"--write-media",str(mp3)],capture_output=True,text=True,timeout=180)
            if proc.returncode or not mp3.exists() or mp3.stat().st_size<1000: raise RuntimeError("Neural TTS gagal: "+proc.stderr[-500:])
        word_timing=[]
        if alignment:
            starts=alignment.get("character_start_times_seconds",[]); ends=alignment.get("character_end_times_seconds",[])
            if len(starts)==len(ends):
                for match in re.finditer(r"\S+",text):
                    lo,hi=match.start(),match.end()
                    if hi<=len(starts) and hi>lo:
                        word_timing.append({"word":match.group(),"start":min(starts[lo:hi]),"end":max(ends[lo:hi])})
        all_word_timings.append(word_timing or None)
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(mp3),"-ar","48000","-ac","1","-c:a","pcm_s16le",str(wav)])
        probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(wav)]))
        durations.append(float(probe["format"]["duration"])); clips.append(wav)
    output=WORK/"narration.wav"
    with wave.open(str(clips[0]),"rb") as first: params=first.getparams()
    silence=b"\\x00"*(int(params.framerate*.24)*params.nchannels*params.sampwidth)
    with wave.open(str(output),"wb") as combined:
        combined.setparams(params)
        for i,clip in enumerate(clips):
            with wave.open(str(clip),"rb") as part: combined.writeframes(part.readframes(part.getnframes()))
            if i<len(clips)-1: combined.writeframes(silence)
    os.environ["AVF_TTS_PROVIDER"]=provider
    return output,durations,all_word_timings

def make_sound_design(scenes, scene_durations, total_duration):
    """Adaptive music bed plus scene-synced procedural and AI Foley."""
    import random, struct
    rate=24000; count=int(total_duration*rate)
    fx=[0.0]*count; music=[0.0]*count; rng=random.Random(91)
    chords=[(110.0,138.59,164.81),(98.0,123.47,146.83),(123.47,155.56,185.0),(110.0,138.59,164.81)]
    for i in range(count):
        t=i/rate; chord=chords[int(t/5.5)%len(chords)]
        beat=60.0/112.0
        phase=(t%beat)/beat
        beat_index=int(t/beat)
        # Original upbeat electronic bed: punchy kick, clap on 2/4, bright hats and moving bass.
        kick=math.exp(-phase*18)*math.sin(2*math.pi*(48+34*math.exp(-phase*22))*t)*.48
        clap_phase=((t%(beat*2))/(beat*2))
        clap=(rng.random()*2-1)*math.exp(-((clap_phase-.5)/.035)**2)*.12
        hat_phase=(t%(beat/2))/(beat/2)
        hat=(rng.random()*2-1)*math.exp(-hat_phase*34)*.035
        bass=math.sin(2*math.pi*chord[0]*t)*(.11+.04*math.sin(2*math.pi*.13*t))
        pluck=math.sin(2*math.pi*chord[(beat_index//4)%3]*2*t)*math.exp(-phase*5)*.055
        music[i]=kick+clap+hat+bass+pluck
    cue_map={"car":("whoosh",.15,.42),"battery":("energy",.16,.48),"charging":("electric",.13,.42),
      "temperature":("whoosh",.10,.34),"chemistry":("energy",.10,.38),"motor":("motor",.16,.58),
      "energy":("motor",.13,.50),"ac":("electric",.11,.40),"dc":("electric",.11,.40),
      "system":("whoosh",.09,.34),"checklist":("click",.08,.16),"chart":("click",.07,.16),
      "question":("whoosh",.12,.40),"threecars":("whoosh",.10,.38),"hybrid":("energy",.10,.38),"parts":("click",.07,.16),"promo":("whoosh",.18,.62)}
    cursor=0.0; events=[]
    for scene_index,(scene,duration) in enumerate(zip(scenes,scene_durations)):
        # A dedicated whoosh lands just before every scene cut, not only on selected visual types.
        if scene_index:
            events.append(("whoosh",max(0.0,cursor-0.12)))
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
                    filters.append(f"[{input_index}:a]volume=.48,afade=t=in:st=0:d=0.025,afade=t=out:st=0.72:d=0.28,adelay={delay}|{delay},atrim=duration={total_duration:.3f}[g{n}]")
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
    # Each topic already ends with a topic-specific audience CTA; avoid appending the same sales outro to every video.
    print("Narration:", " ".join(x["narration"] for x in scenes),flush=True)
    audio,spoken,word_timings=neural_voice([x["narration"] for x in scenes])
    clip_durations=[d+.48 for d in spoken]
    total_video=sum(clip_durations)-.30*(len(clip_durations)-1)
    print(f"Neural voice {sum(spoken):.2f}s; edited video {total_video:.2f}s",flush=True)
    clips=[]
    global BLENDER_FRAME_DIR, BLENDER_RENDER_FRAMES, BLENDER_FRAME_COUNT
    blender_bin=shutil.which("blender") if os.environ.get("AVF_DISABLE_BLENDER")!="1" else None
    blender_script=Path(__file__).with_name("blender_3d_scene.py")
    for n,(scene,seconds) in enumerate(zip(scenes,clip_durations),1):
        scene["_voice_duration"]=spoken[n-1]
        scene["_word_timings"]=word_timings[n-1]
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
    transition_duration=0.24
    # Keep transitions fluid: gentle dissolves, soft directional movement and restrained circular reveals.
    transitions=["fade","smoothleft","dissolve","smoothup","fade","smoothright","circleopen","smoothdown","dissolve","circleclose"]
    for i in range(1,len(clips)):
        out=f"[v{i}]"; filters.append(f"{current}[{i}:v]xfade=transition={transitions[(i-1)%len(transitions)]}:duration={transition_duration:.2f}:offset={accumulated-transition_duration:.3f}{out}")
        current=out; accumulated+=clip_durations[i]-transition_duration
    edited=WORK/"edited-video.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y",*inputs,"-filter_complex",";".join(filters),"-map",current,"-an","-r","30","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",str(edited)])
    sfx,music=make_sound_design(scenes,spoken,total_video)
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(edited),"-i",str(audio),"-i",str(music),"-i",str(sfx),"-filter_complex",
         "[1:a]highpass=f=80,lowpass=f=10500,equalizer=f=180:t=q:w=1:g=1.2,equalizer=f=3200:t=q:w=1:g=1.4,volume=1.05,acompressor=threshold=-22dB:ratio=2.4:attack=12:release=260:makeup=1.4,asplit=3[voice][musicctrl][fxctrl];[2:a]lowpass=f=5200,volume=.20[bedin];[bedin][musicctrl]sidechaincompress=threshold=0.018:ratio=10:attack=18:release=520[bed];[3:a]lowpass=f=7800,highpass=f=100,volume=.52[fxin];[fxin][fxctrl]sidechaincompress=threshold=0.025:ratio=5:attack=8:release=260[fx];[voice][bed][fx]amix=inputs=3:duration=longest:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=.90[a]",
         "-map","0:v:0","-map","[a]","-t",f"{total_video:.2f}","-r","30","-c:v","copy","-c:a","aac","-b:a","192k","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT)])
    final=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height","-of","json",str(OUT)]))
    video=next((x for x in final["streams"] if x.get("codec_name")=="h264"),None)
    if not video or video.get("width")!=1080 or video.get("height")!=1920: raise RuntimeError("Output bukan H.264 1080x1920.")
    if OUT.stat().st_size<100000: raise RuntimeError("File MP4 terlalu kecil.")
    blueprint={"brand":brand,"topic":topic,"duration":float(final["format"]["duration"]),"style":"NVIDIA-planned explainer, scene-specific procedural 3D animation, narration-synchronized kinetic captions and layered sound design","editorial_provider":os.environ.get("AVF_EDITORIAL_PROVIDER","unknown"),"renderer":"Blender procedural 3D" if BLENDER_FRAME_DIR is not None else "2D fallback","voice":os.environ.get("AVF_TTS_PROVIDER",("ElevenLabs "+os.environ.get("ELEVENLABS_VOICE_ID","UFHqTMrq8xJwvZqvLPBv")) if os.environ.get("ELEVENLABS_API_KEY") else ("Microsoft neural Indonesian "+os.environ.get("EDGE_TTS_VOICE","id-ID-ArdiNeural"))),"scene_audio_durations":spoken,"scenes":scenes}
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
