"""Editorial intelligence for automotive explainer scripts.

This is a deterministic editorial layer: it classifies what the user is asking,
chooses a narrative structure, and applies evidence/claim-safety rules before
the renderer turns scenes into animation.
"""
import re
import json
import os
import urllib.request

NVIDIA_BASE_URL = 'https://integrate.api.nvidia.com/v1'
NVIDIA_DEFAULT_MODEL = 'nvidia/nemotron-3.5-lightning-30b-a3b'
ALLOWED_VISUALS = {'car','threecars','hybrid','question','promo','charging','ac','dc','battery','chemistry','temperature','motor','energy','system','parts','chart','checklist'}

def _nvidia_script(topic, brand, duration):
    api_key = os.environ.get('NVIDIA_API_KEY', '').strip()
    if not api_key:
        return None
    model = os.environ.get('NVIDIA_MODEL', NVIDIA_DEFAULT_MODEL).strip()
    brief = {'brand': brand, 'topic': topic, 'duration_seconds': duration, 'language': 'Bahasa Indonesia natural untuk voice-over', 'requirements': ['Pahami topik bebas, jangan memaksakan template.', 'Buat hook kuat, penjelasan bertahap, secondary hook di tengah, dan CTA spesifik.', 'Objektif; jangan mengarang harga, spesifikasi, klaim nomor satu, hasil uji, atau perbandingan.', 'Jika fakta tidak tersedia, jelaskan konsep umum atau tandai perlu verifikasi.', 'Setiap scene punya satu gagasan visual yang bisa dianimasikan.', 'Judul singkat seperti headline, bukan subtitle.', 'Narasi per scene sekitar 18-38 kata.', 'Gunakan hanya visual yang diizinkan.'], 'allowed_visuals': sorted(ALLOWED_VISUALS), 'output_schema': {'scenes': [{'narration': 'string', 'visual': 'allowed visual', 'title': 'short headline'}]}}
    payload = {'model': model, 'messages': [{'role': 'system', 'content': 'Kamu senior automotive explainer showrunner dan storyboard director. Kembalikan JSON murni tanpa markdown.'}, {'role': 'user', 'content': json.dumps(brief, ensure_ascii=False)}], 'temperature': 0.65, 'top_p': 0.9, 'max_tokens': 2600, 'stream': False}
    req = urllib.request.Request(NVIDIA_BASE_URL + '/chat/completions', data=json.dumps(payload).encode(), headers={'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'AI-Video-Factory'}, method='POST')
    with urllib.request.urlopen(req, timeout=90) as response:
        result = json.loads(response.read().decode('utf-8'))
    content = result['choices'][0]['message']['content'].strip()
    if content.startswith('```'):
        content = content.split('\n', 1)[-1]
        if content.rstrip().endswith('```'):
            content = content.rstrip()[:-3].rstrip()
def _has(text, *terms):
    return any(term in text for term in terms)

def classify_intent(topic):
    t = topic.lower()
    if _has(t, "nomor 1", "nomor satu", "penjualan tertinggi", "terlaris", "best seller", "paling laku", "penjualan no 1"):
        return "sales_analysis"
    if _has(t, "vs", "versus", "dibanding", "perbandingan", "beda dengan", "lebih baik dari", "kompetitor"):
        return "comparison"
    if _has(t, "kenapa", "mengapa", "alasan", "mengapa harus", "mengapa memilih", "worth it", "layak dipilih"):
        return "why_choose"
    if _has(t, "kelebihan", "keunggulan", "fitur unggulan", "apa yang menarik"):
        return "benefits"
    if _has(t, "kekurangan", "minus", "kelemahan", "jujur", "review", "ulasan"):
        return "balanced_review"
    if _has(t, "cara kerja", "bagaimana cara", "bagaimana", "proses"):
        return "how_it_works"
    return "explainer"

def _scenes(lines):
    return [{"narration": n, "visual": v, "title": title} for n, v, title in lines]

def build_script(topic, brand, duration):
    try:
        generated = _nvidia_script(topic, brand, duration)
        if generated:
            print('Editorial planner: NVIDIA NIM (' + os.environ.get('NVIDIA_MODEL', NVIDIA_DEFAULT_MODEL) + ')', flush=True)
            return generated
    except Exception as error:
        print('NVIDIA planner unavailable; using local fallback: ' + str(error)[:400], flush=True)
    t = topic.lower()
    intent = classify_intent(topic)

    # A sales-rank question is an analysis of buyer decisions, not a vehicle walkaround.
    if intent == "sales_analysis" and _has(t, "j5"):
        scenes = [
            ("Kalau sebuah SUV listrik bisa menarik banyak pembeli, jawabannya belum tentu karena satu fitur paling canggih. Justru, biasanya ada beberapa alasan yang ketemu di waktu yang tepat.", "car", "BUKAN CUMA SOAL FITUR"),
            ("Pertama, lihat cara orang membeli mobil. Banyak keluarga mencari mobil yang terasa praktis setiap hari, punya posisi duduk SUV, dan tetap masuk akal saat menghitung anggaran.", "threecars", "APA YANG DICARI PEMBELI?"),
            ("Di sinilah JAECOO J5 EV mencoba mengambil posisi: format SUV listrik dengan ground clearance 200 milimeter. Jadi pembahasannya bukan sekadar desain, tetapi juga rasa percaya diri saat menghadapi jalan yang tidak selalu mulus.", "car", "FORMAT SUV, SIAP HARIAN"),
            ("Alasan berikutnya adalah value. Konsumen tidak menilai mobil dari harga saja. Mereka menimbang apa yang didapat, biaya penggunaan, fitur, garansi, dan apakah mobil itu cocok dengan rutinitas mereka.", "chart", "NILAI, BUKAN HARGA SAJA"),
            ("Lalu lihat pengalaman EV-nya. J5 memakai baterai LFP; pengisian AC hingga 7,7 kilowatt dan dukungan DC hingga 130 kilowatt menjadi angka yang perlu dibandingkan dengan kebutuhan harian. Kecepatan nyata tetap dipengaruhi suhu baterai, kondisi charger, dan batas daya yang diterima mobil.", "battery", "BATERAI DAN PENGISIAN"),
            ("Dibanding SUV bensin, J5 menawarkan karakter berkendara listrik dan tidak perlu mengisi bensin—tetapi pemilik perlu menyesuaikan kebiasaan charging. Dibanding EV lain, cek apakah ground clearance, daya DC, garansi, dan harga aktualnya memberi nilai lebih untuk kebutuhanmu.", "threecars", "APA PEMBEDA NYATANYA?"),
            ("Itulah alasan J5 bisa menarik bagi segmen pembeli tertentu: format SUV, ground clearance 200 milimeter, karakter EV, dan spesifikasi charging yang layak diperhitungkan. Tapi apakah benar nomor satu? Klaim itu tetap perlu data penjualan dengan wilayah, kategori, dan periode yang jelas.", "checklist", "ALASAN MENARIK, DATA TETAP WAJIB"),
            ("Sekarang pertanyaannya: kalau kamu memilih SUV listrik, mana yang paling menentukan—harga, desain SUV, fitur, atau biaya penggunaan? Tulis alasanmu. Kita bedah dengan data, bukan sekadar ikut tren.", "question", "APA YANG PALING PENTING?")
        ]
        return _fit_duration(scenes, duration)

    if intent == "comparison":
        scenes = [
            ("Dua mobil bisa terlihat sekelas, tapi belum tentu menawarkan hal yang sama. Jadi sebelum memilih, jangan mulai dari logo atau brosur—mulai dari kebutuhanmu.", "threecars", "JANGAN CUMA LIHAT LOGO"),
            ("Kita bandingkan dari hal pertama yang terasa: harga on-the-road dan apa saja yang sudah termasuk. Pastikan tahun model, varian, serta promo yang dibandingkan benar-benar setara.", "chart", "1 • HARGA YANG SETARA"),
            ("Berikutnya, lihat fitur yang benar-benar akan dipakai. Bukan berapa banyak fitur tertulis, tetapi apakah fitur itu membantu saat parkir, berkendara, mengisi daya, atau membawa keluarga.", "checklist", "2 • FITUR YANG TERPAKAI"),
            ("Untuk SUV, jangan lewatkan ruang kabin, bagasi, ground clearance, visibilitas, dan kenyamanan suspensi. Angka di brosur penting, tetapi pengalaman penggunaan juga menentukan.", "car", "3 • PRAKTIS DI HARIAN"),
            ("Kalau membandingkan mobil listrik, cek kapasitas baterai, standar jarak tempuh, kemampuan AC dan DC, garansi baterai, serta jaringan pengisian yang mudah kamu akses.", "battery", "4 • EKOSISTEM EV"),
            ("Lalu hitung biaya kepemilikan: energi, servis berkala, garansi, asuransi, dan nilai jual kembali. Jangan menyimpulkan lebih hemat hanya dari satu angka konsumsi.", "chart", "5 • BIAYA KEPEMILIKAN"),
            ("Tanpa data varian dan harga terbaru dari kedua model, kita tidak boleh asal menyebut satu mobil menang. Perbandingan yang adil harus memakai sumber dan periode yang sama.", "checklist", "KESIMPULAN HARUS ADIL"),
            ("Sebutkan dua model yang ingin kamu adu. Kita bisa bandingkan satu per satu dengan spesifikasi resmi dan harga terbaru, supaya keputusanmu tidak berdasarkan asumsi.", "question", "MODEL MANA YANG DIADU?")
        ]
        return _fit_duration(scenes, duration)

    if intent in ("why_choose", "benefits") and ("j5" in t or "jaecoo" in t or "omoda" in t):
        product = "JAECOO J5 EV" if "j5" in t else ("JAECOO" if "jaecoo" in t else "OMODA")
        scenes = [
            (f"Kalau sedang mempertimbangkan {product}, jangan berhenti di pertanyaan apa saja fiturnya. Pertanyaan yang lebih penting: fitur dan karakter mobil ini menyelesaikan kebutuhan siapa?", "question", "COCOK UNTUK SIAPA?"),
            ("Mulai dari bentuk dan fungsi. Apakah format SUV, ruang kabin, posisi duduk, serta ground clearance sesuai dengan jalan dan aktivitas sehari-hari?", "car", "1 • KARAKTER SUV"),
            ("Lalu masuk ke value. Cocokkan harga aktual dengan fitur keselamatan, kenyamanan, teknologi, garansi, dan perlengkapan yang benar-benar kamu dapatkan.", "chart", "2 • APA YANG DIDAPAT?"),
            ("Kalau ini mobil listrik, cek juga jarak tempuh berdasarkan standar pengujian yang disebutkan, kapasitas baterai, kemampuan charging, dan kebiasaan perjalananmu.", "battery", "3 • SESUAI RUTINITAS"),
            ("Jangan lupa sisi setelah pembelian: jadwal servis, dukungan dealer, garansi, dan kemudahan mendapatkan bantuan. Hal-hal ini sering baru terasa penting setelah mobil dipakai.", "checklist", "4 • SETELAH BELI"),
            ("Tetap ada hal yang perlu disesuaikan. Ukuran mobil, karakter suspensi, akses charger, dan preferensi berkendara tiap orang berbeda. Tidak ada satu mobil yang otomatis cocok untuk semua orang.", "threecars", "BUKAN UNTUK SEMUA ORANG"),
            ("Jadi, alasan memilih mobil yang tepat bukan karena semua orang menyukainya. Alasan terbaik adalah ketika spesifikasi, biaya, dan kebutuhanmu bertemu.", "car", "PILIH KARENA COCOK"),
            ("Kalau mau, tulis kebutuhanmu—dipakai dalam kota, perjalanan jauh, atau mobil keluarga. Dari situ kita bisa nilai apakah model ini memang masuk akal untukmu.", "question", "CERITAKAN KEBUTUHANMU")
        ]
        return _fit_duration(scenes, duration)

    if intent == "balanced_review":
        scenes = [
            ("Review yang berguna bukan cuma memuji. Kita perlu lihat apa yang benar-benar bagus, apa komprominya, dan siapa yang paling cocok memakai mobil ini.", "question", "REVIEW TANPA GIMMICK"),
            ("Mulai dari kelebihan yang bisa dibuktikan: spesifikasi, fitur, ruang, kenyamanan, performa, dan dukungan purna jual. Pisahkan angka resmi dari kesan saat mencoba.", "checklist", "YANG BISA DIBUKTIKAN"),
            ("Lalu lihat komprominya. Harga, ukuran, konsumsi energi, akses charging, karakter suspensi, atau fitur yang tidak tersedia bisa menjadi pertimbangan bagi sebagian orang.", "chart", "SETIAP PILIHAN ADA KOMPROMI"),
            ("Jangan menyebut kekurangan tanpa konteks. Sebuah fitur yang tidak penting bagi satu orang bisa sangat penting bagi pengguna lain.", "threecars", "KONTEKS ITU PENTING"),
            ("Bandingkan dengan alternatif yang benar-benar sekelas dan gunakan data tahun serta varian yang sama. Kalau datanya belum ada, lebih baik tandai sebagai hal yang perlu diuji.", "checklist", "BANDINGKAN DENGAN JUJUR"),
            ("Kesimpulannya bukan mobil ini sempurna atau buruk. Yang perlu dijawab adalah apakah kelebihannya relevan untuk kebutuhanmu dan apakah komprominya masih bisa diterima.", "car", "COCOK ATAU TIDAK?"),
            ("Sebelum memutuskan, lakukan test drive dan cek penawaran resmi terbaru. Brosur memberi angka, tetapi pengalaman langsung membantu menilai rasa berkendaranya.", "car", "UJI SEBELUM MEMILIH"),
            ("Bagian mana yang ingin kamu nilai lebih dalam—kenyamanan, fitur, biaya, atau performa? Tulis, dan kita bahas secara terbuka.", "question", "APA YANG MAU DIBEDAH?")
        ]
        return _fit_duration(scenes, duration)

    return None

def _fit_duration(scenes, duration):
    if duration == 30:
        indices = (0, 1, 3, 5, 7)
        scenes = [scenes[i] for i in indices]
    elif duration == 45:
        scenes = scenes[:6] + [scenes[-1]]
    return _scenes(scenes)
, '', content, flags=re.I)
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', content, flags=re.S)
        if not match: raise ValueError('NVIDIA tidak mengembalikan JSON valid.')
        parsed = json.loads(match.group(0))
    scenes = parsed.get('scenes') if isinstance(parsed, dict) else None
    if not isinstance(scenes, list) or not 4 <= len(scenes) <= 10:
        raise ValueError('Storyboard NVIDIA harus berisi 4-10 scene.')
    clean = []
    for scene in scenes:
        narration = str(scene.get('narration', '')).strip()
        visual = str(scene.get('visual', '')).strip().lower()
        title = str(scene.get('title', '')).strip()
        if not narration or visual not in ALLOWED_VISUALS or not title:
            raise ValueError('Scene NVIDIA kosong atau memakai visual tidak didukung.')
        clean.append({'narration': narration[:900], 'visual': visual, 'title': title[:52]})
    return clean[:5] if duration == 30 else (clean[:7] if duration == 45 else clean)


def _has(text, *terms):
    return any(term in text for term in terms)

def classify_intent(topic):
    t = topic.lower()
    if _has(t, "nomor 1", "nomor satu", "penjualan tertinggi", "terlaris", "best seller", "paling laku", "penjualan no 1"):
        return "sales_analysis"
    if _has(t, "vs", "versus", "dibanding", "perbandingan", "beda dengan", "lebih baik dari", "kompetitor"):
        return "comparison"
    if _has(t, "kenapa", "mengapa", "alasan", "mengapa harus", "mengapa memilih", "worth it", "layak dipilih"):
        return "why_choose"
    if _has(t, "kelebihan", "keunggulan", "fitur unggulan", "apa yang menarik"):
        return "benefits"
    if _has(t, "kekurangan", "minus", "kelemahan", "jujur", "review", "ulasan"):
        return "balanced_review"
    if _has(t, "cara kerja", "bagaimana cara", "bagaimana", "proses"):
        return "how_it_works"
    return "explainer"

def _scenes(lines):
    return [{"narration": n, "visual": v, "title": title} for n, v, title in lines]

def build_script(topic, brand, duration):
    t = topic.lower()
    intent = classify_intent(topic)

    # A sales-rank question is an analysis of buyer decisions, not a vehicle walkaround.
    if intent == "sales_analysis" and _has(t, "j5"):
        scenes = [
            ("Kalau sebuah SUV listrik bisa menarik banyak pembeli, jawabannya belum tentu karena satu fitur paling canggih. Justru, biasanya ada beberapa alasan yang ketemu di waktu yang tepat.", "car", "BUKAN CUMA SOAL FITUR"),
            ("Pertama, lihat cara orang membeli mobil. Banyak keluarga mencari mobil yang terasa praktis setiap hari, punya posisi duduk SUV, dan tetap masuk akal saat menghitung anggaran.", "threecars", "APA YANG DICARI PEMBELI?"),
            ("Di sinilah JAECOO J5 EV mencoba mengambil posisi: format SUV listrik dengan ground clearance 200 milimeter. Jadi pembahasannya bukan sekadar desain, tetapi juga rasa percaya diri saat menghadapi jalan yang tidak selalu mulus.", "car", "FORMAT SUV, SIAP HARIAN"),
            ("Alasan berikutnya adalah value. Konsumen tidak menilai mobil dari harga saja. Mereka menimbang apa yang didapat, biaya penggunaan, fitur, garansi, dan apakah mobil itu cocok dengan rutinitas mereka.", "chart", "NILAI, BUKAN HARGA SAJA"),
            ("Lalu lihat pengalaman EV-nya. J5 memakai baterai LFP; pengisian AC hingga 7,7 kilowatt dan dukungan DC hingga 130 kilowatt menjadi angka yang perlu dibandingkan dengan kebutuhan harian. Kecepatan nyata tetap dipengaruhi suhu baterai, kondisi charger, dan batas daya yang diterima mobil.", "battery", "BATERAI DAN PENGISIAN"),
            ("Dibanding SUV bensin, J5 menawarkan karakter berkendara listrik dan tidak perlu mengisi bensin—tetapi pemilik perlu menyesuaikan kebiasaan charging. Dibanding EV lain, cek apakah ground clearance, daya DC, garansi, dan harga aktualnya memberi nilai lebih untuk kebutuhanmu.", "threecars", "APA PEMBEDA NYATANYA?"),
            ("Itulah alasan J5 bisa menarik bagi segmen pembeli tertentu: format SUV, ground clearance 200 milimeter, karakter EV, dan spesifikasi charging yang layak diperhitungkan. Tapi apakah benar nomor satu? Klaim itu tetap perlu data penjualan dengan wilayah, kategori, dan periode yang jelas.", "checklist", "ALASAN MENARIK, DATA TETAP WAJIB"),
            ("Sekarang pertanyaannya: kalau kamu memilih SUV listrik, mana yang paling menentukan—harga, desain SUV, fitur, atau biaya penggunaan? Tulis alasanmu. Kita bedah dengan data, bukan sekadar ikut tren.", "question", "APA YANG PALING PENTING?")
        ]
        return _fit_duration(scenes, duration)

    if intent == "comparison":
        scenes = [
            ("Dua mobil bisa terlihat sekelas, tapi belum tentu menawarkan hal yang sama. Jadi sebelum memilih, jangan mulai dari logo atau brosur—mulai dari kebutuhanmu.", "threecars", "JANGAN CUMA LIHAT LOGO"),
            ("Kita bandingkan dari hal pertama yang terasa: harga on-the-road dan apa saja yang sudah termasuk. Pastikan tahun model, varian, serta promo yang dibandingkan benar-benar setara.", "chart", "1 • HARGA YANG SETARA"),
            ("Berikutnya, lihat fitur yang benar-benar akan dipakai. Bukan berapa banyak fitur tertulis, tetapi apakah fitur itu membantu saat parkir, berkendara, mengisi daya, atau membawa keluarga.", "checklist", "2 • FITUR YANG TERPAKAI"),
            ("Untuk SUV, jangan lewatkan ruang kabin, bagasi, ground clearance, visibilitas, dan kenyamanan suspensi. Angka di brosur penting, tetapi pengalaman penggunaan juga menentukan.", "car", "3 • PRAKTIS DI HARIAN"),
            ("Kalau membandingkan mobil listrik, cek kapasitas baterai, standar jarak tempuh, kemampuan AC dan DC, garansi baterai, serta jaringan pengisian yang mudah kamu akses.", "battery", "4 • EKOSISTEM EV"),
            ("Lalu hitung biaya kepemilikan: energi, servis berkala, garansi, asuransi, dan nilai jual kembali. Jangan menyimpulkan lebih hemat hanya dari satu angka konsumsi.", "chart", "5 • BIAYA KEPEMILIKAN"),
            ("Tanpa data varian dan harga terbaru dari kedua model, kita tidak boleh asal menyebut satu mobil menang. Perbandingan yang adil harus memakai sumber dan periode yang sama.", "checklist", "KESIMPULAN HARUS ADIL"),
            ("Sebutkan dua model yang ingin kamu adu. Kita bisa bandingkan satu per satu dengan spesifikasi resmi dan harga terbaru, supaya keputusanmu tidak berdasarkan asumsi.", "question", "MODEL MANA YANG DIADU?")
        ]
        return _fit_duration(scenes, duration)

    if intent in ("why_choose", "benefits") and ("j5" in t or "jaecoo" in t or "omoda" in t):
        product = "JAECOO J5 EV" if "j5" in t else ("JAECOO" if "jaecoo" in t else "OMODA")
        scenes = [
            (f"Kalau sedang mempertimbangkan {product}, jangan berhenti di pertanyaan apa saja fiturnya. Pertanyaan yang lebih penting: fitur dan karakter mobil ini menyelesaikan kebutuhan siapa?", "question", "COCOK UNTUK SIAPA?"),
            ("Mulai dari bentuk dan fungsi. Apakah format SUV, ruang kabin, posisi duduk, serta ground clearance sesuai dengan jalan dan aktivitas sehari-hari?", "car", "1 • KARAKTER SUV"),
            ("Lalu masuk ke value. Cocokkan harga aktual dengan fitur keselamatan, kenyamanan, teknologi, garansi, dan perlengkapan yang benar-benar kamu dapatkan.", "chart", "2 • APA YANG DIDAPAT?"),
            ("Kalau ini mobil listrik, cek juga jarak tempuh berdasarkan standar pengujian yang disebutkan, kapasitas baterai, kemampuan charging, dan kebiasaan perjalananmu.", "battery", "3 • SESUAI RUTINITAS"),
            ("Jangan lupa sisi setelah pembelian: jadwal servis, dukungan dealer, garansi, dan kemudahan mendapatkan bantuan. Hal-hal ini sering baru terasa penting setelah mobil dipakai.", "checklist", "4 • SETELAH BELI"),
            ("Tetap ada hal yang perlu disesuaikan. Ukuran mobil, karakter suspensi, akses charger, dan preferensi berkendara tiap orang berbeda. Tidak ada satu mobil yang otomatis cocok untuk semua orang.", "threecars", "BUKAN UNTUK SEMUA ORANG"),
            ("Jadi, alasan memilih mobil yang tepat bukan karena semua orang menyukainya. Alasan terbaik adalah ketika spesifikasi, biaya, dan kebutuhanmu bertemu.", "car", "PILIH KARENA COCOK"),
            ("Kalau mau, tulis kebutuhanmu—dipakai dalam kota, perjalanan jauh, atau mobil keluarga. Dari situ kita bisa nilai apakah model ini memang masuk akal untukmu.", "question", "CERITAKAN KEBUTUHANMU")
        ]
        return _fit_duration(scenes, duration)

    if intent == "balanced_review":
        scenes = [
            ("Review yang berguna bukan cuma memuji. Kita perlu lihat apa yang benar-benar bagus, apa komprominya, dan siapa yang paling cocok memakai mobil ini.", "question", "REVIEW TANPA GIMMICK"),
            ("Mulai dari kelebihan yang bisa dibuktikan: spesifikasi, fitur, ruang, kenyamanan, performa, dan dukungan purna jual. Pisahkan angka resmi dari kesan saat mencoba.", "checklist", "YANG BISA DIBUKTIKAN"),
            ("Lalu lihat komprominya. Harga, ukuran, konsumsi energi, akses charging, karakter suspensi, atau fitur yang tidak tersedia bisa menjadi pertimbangan bagi sebagian orang.", "chart", "SETIAP PILIHAN ADA KOMPROMI"),
            ("Jangan menyebut kekurangan tanpa konteks. Sebuah fitur yang tidak penting bagi satu orang bisa sangat penting bagi pengguna lain.", "threecars", "KONTEKS ITU PENTING"),
            ("Bandingkan dengan alternatif yang benar-benar sekelas dan gunakan data tahun serta varian yang sama. Kalau datanya belum ada, lebih baik tandai sebagai hal yang perlu diuji.", "checklist", "BANDINGKAN DENGAN JUJUR"),
            ("Kesimpulannya bukan mobil ini sempurna atau buruk. Yang perlu dijawab adalah apakah kelebihannya relevan untuk kebutuhanmu dan apakah komprominya masih bisa diterima.", "car", "COCOK ATAU TIDAK?"),
            ("Sebelum memutuskan, lakukan test drive dan cek penawaran resmi terbaru. Brosur memberi angka, tetapi pengalaman langsung membantu menilai rasa berkendaranya.", "car", "UJI SEBELUM MEMILIH"),
            ("Bagian mana yang ingin kamu nilai lebih dalam—kenyamanan, fitur, biaya, atau performa? Tulis, dan kita bahas secara terbuka.", "question", "APA YANG MAU DIBEDAH?")
        ]
        return _fit_duration(scenes, duration)

    return None

def _fit_duration(scenes, duration):
    if duration == 30:
        indices = (0, 1, 3, 5, 7)
        scenes = [scenes[i] for i in indices]
    elif duration == 45:
        scenes = scenes[:6] + [scenes[-1]]
    return _scenes(scenes)
