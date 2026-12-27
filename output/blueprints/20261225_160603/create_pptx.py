from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# ---------- Palette ----------
DARK   = RGBColor(0x0F, 0x17, 0x2A)
PRIMARY= RGBColor(0x25, 0x63, 0xEB)
ACCENT = RGBColor(0xDC, 0x26, 0x26)
LIGHT  = RGBColor(0xF8, 0xFA, 0xFC)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
GREY   = RGBColor(0x47, 0x55, 0x69)
GREEN  = RGBColor(0x16, 0xA3, 0x4A)

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def add_slide(bg=WHITE):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s

def textbox(slide, left, top, width, height, text, size=18, color=DARK, bold=False, align=PP_ALIGN.LEFT, font='Inter', line_spacing=1.0):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = text.split('\n') if isinstance(text, str) else text
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run(); run.text = line
        run.font.size = Pt(size); run.font.bold = bold; run.font.color.rgb = color
        run.font.name = font
    return tb

def add_bullets(slide, left, top, width, height, items, size=16, color=DARK, font='Inter', spacing=1.15):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, (lvl, txt, bold) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = lvl
        p.line_spacing = spacing
        p.space_after = Pt(6)
        run = p.add_run()
        marker = '▸ ' if lvl == 0 else '– '
        run.text = marker + txt
        run.font.size = Pt(size); run.font.color.rgb = color; run.font.bold = bold; run.font.name = font
    return tb

def footer(slide, page_num):
    textbox(slide, Inches(0.5), Inches(7.05), Inches(12.333), Inches(0.35),
            'Historical Metric Viewer  |  Demo Pitch', size=10, color=GREY, align=PP_ALIGN.LEFT)
    textbox(slide, Inches(12.3), Inches(7.05), Inches(0.5), Inches(0.35),
            str(page_num), size=10, color=GREY, align=PP_ALIGN.RIGHT)

def header(slide, kicker, title, sub=None):
    textbox(slide, Inches(0.6), Inches(0.45), Inches(12), Inches(0.4), kicker, size=13, color=PRIMARY, bold=True)
    textbox(slide, Inches(0.6), Inches(0.85), Inches(12), Inches(0.9), title, size=34, color=DARK, bold=True)
    if sub:
        textbox(slide, Inches(0.6), Inches(1.75), Inches(12), Inches(0.5), sub, size=16, color=GREY)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(2.35), Inches(1.2), Inches(0.06))
    line.fill.solid(); line.fill.fore_color.rgb = ACCENT; line.line.fill.background(); line.shadow.inherit = False

# =========================================================
# SLIDE 1 — TITLE
# =========================================================
s = add_slide(bg=DARK)
box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(2.2), prs.slide_width, Inches(4.6))
box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0x11,0x18,0x27); box.line.fill.background(); box.shadow.inherit = False
textbox(s, Inches(0.9), Inches(0.8), Inches(11.5), Inches(0.5), 'DEMO PITCH', size=20, color=PRIMARY, bold=True)
textbox(s, Inches(0.9), Inches(2.6), Inches(11.5), Inches(1.6), 'HISTORICAL METRIC VIEWER', size=54, color=WHITE, bold=True)
textbox(s, Inches(0.9), Inches(4.1), Inches(11.5), Inches(0.8), 'Deteksi Anomali Metrik Historis yang Memaksa Tim Operasi Tidak Lagi Panik', size=22, color=RGBColor(0xC7,0xD2,0xFE))
textbox(s, Inches(0.9), Inches(5.0), Inches(11.5), Inches(0.5), 'CPU  •  Memory  •  Disk I/O  •  90–365 Hari Data  •  Rule-Based Anomaly Detection', size=15, color=RGBColor(0x94,0xA3,0xB8))
textbox(s, Inches(0.9), Inches(6.3), Inches(11.5), Inches(0.5), 'Siap Demo: http://localhost:3000  |  API: http://127.0.0.1:8000', size=14, color=PRIMARY, bold=True)
footer(s, 1)

# =========================================================
# SLIDE 2 — THE PROBLEM
# =========================================================
s = add_slide()
header(s, 'THE PAIN', 'Pagi Hari, Paging Nyaring. Dashboard Kosong.', 'Masalah yang dihadapi tim SRE & DevOps setiap hari')
cards = [
    ('DATA TANPA KONTEKS', 'Angka metrik ada, tapi tidak tahu apakah 95% CPU itu normal atau kecelakaan. Tidak ada baseline.'),
    ('INCIDEN "TIBA-TIBA"', 'Gangguan terdeteksi setelah user komplain, bukan sebelum. Tim selalu reaktif, tidak proaktif.'),
    ('DATA BASI', 'Analisis dengan data mingguan lalu adalah berjudi, bukan ilmu data. Keputusan salah berbiaya mahal.'),
    ('TIDAK ADA SUMBER KEBENARAN', 'Screenshot lama, versi data bervariasi di Slack dan Jira. Tim lihat realitas yang berbeda.'),
]
y = 3.0
for i, (t, d) in enumerate(cards):
    x = 0.6 + (i % 2) * 6.2
    yy = y + (i // 2) * 1.75
    card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(yy), Inches(6.0), Inches(1.55))
    card.fill.solid(); card.fill.fore_color.rgb = LIGHT; card.line.color.rgb = RGBColor(0xE2,0xE8,0xF0); card.shadow.inherit = False
    tf = card.text_frame; tf.word_wrap = True
    tf.margin_left=Inches(0.25); tf.margin_top=Inches(0.15); tf.margin_right=Inches(0.2); tf.margin_bottom=Inches(0.15)
    p = tf.paragraphs[0]; run=p.add_run(); run.text=t; run.font.size=Pt(14); run.font.bold=True; run.font.color.rgb=ACCENT; run.font.name='Inter'
    p2 = tf.add_paragraph(); run2=p2.add_run(); run2.text=d; run2.font.size=Pt(12.5); run2.font.color.rgb=DARK; run2.font.name='Inter'; p2.line_spacing=1.05
    nb = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x+5.35), Inches(yy+0.25), Inches(0.45), Inches(0.45))
    nb.fill.solid(); nb.fill.fore_color.rgb = ACCENT; nb.line.fill.background(); nb.shadow.inherit=False
    ntf = nb.text_frame; ntf.margin_left=0; ntf.margin_right=0; ntf.margin_top=0; ntf.margin_bottom=0
    np_ = ntf.paragraphs[0]; np_.alignment=PP_ALIGN.CENTER
    nr = np_.add_run(); nr.text=str(i+1); nr.font.size=Pt(16); nr.font.bold=True; nr.font.color.rgb=WHITE; nr.font.name='Inter'
footer(s, 2)

# =========================================================
# SLIDE 3 — SOLUTION
# =========================================================
s = add_slide()
header(s, 'THE SOLUTION', 'Deteksi Anomali Otomatis, Tidak Tebakan', 'Historical Metric Viewer mengubah data historis menjadi wawasan tindakan')
items = [
    (0, 'Validasi input otomatis: rentang 90–365 hari, metrik diallowlist, tolak data yang tidak valid sebelum analisis.', False),
    (0, 'Deteksi anomali berbasis aturan: baseline median & p95, deviasi standar 2×, dan pelanggaran p95.', False),
    (0, 'Freshness guard: data >30 hari diblokir analisis. Tidak ada keputusan berbasis data basi.', False),
    (0, 'Visualisasi anomali: titik merah pada grafik, daftar anomali lengkap dengan tanggal & aturan deteksi.', False),
    (0, 'Shareable dalam satu klik: URL menyimpan semua parameter, tim lihat halaman identik.', False),
]
add_bullets(s, Inches(0.8), Inches(3.0), Inches(11.8), Inches(3.2), items, size=17, spacing=1.3)
stat = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.6), Inches(11.8), Inches(1.1))
stat.fill.solid(); stat.fill.fore_color.rgb = LIGHT; stat.line.color.rgb=PRIMARY; stat.shadow.inherit=False
tf = stat.text_frame; tf.word_wrap=True; tf.margin_left=Inches(0.3); tf.margin_top=Inches(0.15)
p = tf.paragraphs[0]
r = p.add_run(); r.text='✓ Hasil: Deteksi anomali yang bisa diandalkan, dalam hitungan detik, untuk tiap metrik yang anda pantau.'
r.font.size=Pt(16); r.font.bold=True; r.font.color.rgb=DARK; r.font.name='Inter'
footer(s, 3)

# =========================================================
# SLIDE 4 — HOW IT WORKS (3 STEPS)
# =========================================================
s = add_slide()
header(s, 'CARA KERJA', 'Wizard 3 Langkah: Input → Analisis → Visual', 'Dari parameter hingga anomali terdeteksi, dalam hitungan detik')
steps = [
    ('STEP 1', 'INPUT', 'Pilih metrik (cpu_usage, mem_usage, disk_io) dan rentang waktu 90–365 hari. Sistem validasi otomatis.', PRIMARY),
    ('STEP 2', 'ANALISA', 'Progress checklist real-time: validasi → query rollup → baseline & anomali. Auto-transition ke hasil.', ACCENT),
    ('STEP 3', 'VISUAL', 'Grafik garis dengan titik anomali merah, daftar anomali lengkap, dan badge freshness data.', GREEN),
]
for i, (code, t, d, c) in enumerate(steps):
    x = 0.8 + i * 4.15
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(3.0), Inches(0.9), Inches(0.9))
    circ.fill.solid(); circ.fill.fore_color.rgb = c; circ.line.fill.background(); circ.shadow.inherit=False
    ctf = circ.text_frame; ctf.margin_left=0; ctf.margin_right=0; ctf.margin_top=0; ctf.margin_bottom=0
    cp = ctf.paragraphs[0]; cp.alignment=PP_ALIGN.CENTER
    cr = cp.add_run(); cr.text=code.split()[1]; cr.font.size=Pt(24); cr.font.bold=True; cr.font.color.rgb=WHITE; cr.font.name='Inter'
    textbox(s, Inches(x+1.15), Inches(3.05), Inches(2.8), Inches(0.5), t, size=20, color=DARK, bold=True)
    textbox(s, Inches(x+1.15), Inches(3.6), Inches(2.9), Inches(1.9), d, size=13.5, color=GREY, line_spacing=1.2)
    textbox(s, Inches(x), Inches(2.55), Inches(0.8), Inches(0.4), code, size=13, color=c, bold=True)
footer(s, 4)

# =========================================================
# SLIDE 5 — DEMO SCREEN 1 (Step 1)
# =========================================================
s = add_slide(bg=LIGHT)
header(s, 'LIVE DEMO — STEP 1', 'Input & Validasi', 'Pilih metrik dan rentang waktu. Sistem tolak rentang yang terlalu pendek.')
card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.0), Inches(11.7), Inches(3.6))
card.fill.solid(); card.fill.fore_color.rgb=WHITE; card.line.color.rgb=RGBColor(0xE2,0xE8,0xF0); card.shadow.inherit=False
textbox(s, Inches(1.1), Inches(3.25), Inches(11), Inches(0.4), 'Pilih Metrik:  cpu_usage  ▾', size=16, color=DARK, bold=True)
textbox(s, Inches(1.1), Inches(3.8), Inches(5.4), Inches(0.4), 'Tanggal Mulai:  2025-09-01', size=16, color=DARK)
textbox(s, Inches(6.6), Inches(3.8), Inches(5.4), Inches(0.4), 'Tanggal Akhir:  2025-12-30', size=16, color=DARK)
textbox(s, Inches(1.1), Inches(4.55), Inches(11), Inches(0.4), 'Analyze   [AKTIF]', size=16, color=PRIMARY, bold=True)
box2 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.1), Inches(11.7), Inches(1.6))
box2.fill.solid(); box2.fill.fore_color.rgb=RGBColor(0xFE,0xF2,0xF2); box2.line.color.rgb=ACCENT; box2.shadow.inherit=False
tf2 = box2.text_frame; tf2.word_wrap=True; tf2.margin_left=Inches(0.25); tf2.margin_top=Inches(0.12)
p2 = tf2.paragraphs[0]; r2=p2.add_run(); r2.text='⚠ Uji negatif: coba rentang 5 hari → sistem langsung menolak dan tombol Analyze menjadi nonaktif.'; r2.font.size=Pt(14); r2.font.bold=True; r2.font.color.rgb=ACCENT; r2.font.name='Inter'
p3 = tf2.add_paragraph(); r3=p3.add_run(); r3.text='Validasi bukan hiasan — jaminan analisis yang keluar adalah statistik yang valid, bukan tebakan.'; r3.font.size=Pt(12.5); r3.font.color.rgb=DARK; r3.font.name='Inter'
footer(s, 5)

# =========================================================
# SLIDE 6 — DEMO SCREEN 2 (Step 3)
# =========================================================
s = add_slide(bg=LIGHT)
header(s, 'LIVE DEMO — STEP 3', 'Hasil Analisis & Deteksi Anomali', 'Grafik, baseline, dan daftar anomali dalam satu layar')
card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.0), Inches(11.7), Inches(3.7))
card.fill.solid(); card.fill.fore_color.rgb=WHITE; card.line.color.rgb=RGBColor(0xE2,0xE8,0xF0); card.shadow.inherit=False
textbox(s, Inches(1.1), Inches(3.2), Inches(6), Inches(0.4), 'cpu_usage  ·  2025-09-01 → 2025-12-30  ·  121 bucket', size=15, color=DARK, bold=True)
textbox(s, Inches(1.1), Inches(3.7), Inches(5.5), Inches(0.5), 'Baseline: median 62%  ·  p95 62%  ·  3 Anomaly', size=15, color=DARK)
tf = card.text_frame; tf.word_wrap=True; tf.margin_left=Inches(0.3); tf.margin_top=Inches(0.45)
p = tf.paragraphs[0]; r=p.add_run(); r.text='📉 Grafik garis: 3 titik merah (anomali) pada 2025-10-01, 2025-10-31, 2025-11-30'; r.font.size=Pt(14); r.font.color.rgb=DARK; r.font.name='Inter'
p2=tf.add_paragraph(); r2=p2.add_run(); r2.text='📋 Daftar anomali: tanggal, nilai, dan aturan (p95_exceeded / stddev_2x)'; r2.font.size=Pt(14); r2.font.color.rgb=DARK; r2.font.name='Inter'
p3=tf.add_paragraph(); r3=p3.add_run(); r3.text='🛡️ Freshness Badge: Fresh · 2 hari lalu (hijau) — data masih segar, aman untuk diandalkan'; r3.font.size=Pt(14); r3.font.color.rgb=DARK; r3.font.name='Inter'
for i, (dx, label) in enumerate([(3.4,'1 Oct'),(6.6,'31 Oct'),(9.8,'30 Nov')]):
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(dx), Inches(4.55), Inches(0.28), Inches(0.28))
    dot.fill.solid(); dot.fill.fore_color.rgb=ACCENT; dot.line.fill.background(); dot.shadow.inherit=False
    tfd = dot.text_frame; tfd.margin_left=0;tfd.margin_right=0;tfd.margin_top=0;tfd.margin_bottom=0
    pd = tfd.paragraphs[0]; pd.alignment=PP_ALIGN.CENTER
    rd = pd.add_run(); rd.text='●'; rd.font.size=Pt(14); rd.font.color.rgb=WHITE; rd.font.bold=True; rd.font.name='Inter'
footer(s, 6)

# =========================================================
# SLIDE 7 — SHARE
# =========================================================
s = add_slide()
header(s, 'FITUR KRUSIAL', 'Shareable dalam Satu Klik', 'URL menyimpan semua parameter — tim lihat realitas yang sama')
textbox(s, Inches(0.8), Inches(3.0), Inches(6), Inches(0.5), 'Langkah:', size=18, color=DARK, bold=True)
add_bullets(s, Inches(0.8), Inches(3.5), Inches(5.8), Inches(2.2), [
    (0, 'Klik tombol Salin URL di halaman hasil analisis.', False),
    (0, 'Tempelkan ke Slack, Jira, atau email atasan.', False),
    (0, 'Peneruka membuka link → melihat grafik & anomali identik.', False),
], size=15, spacing=1.25)
urlbox = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(3.2), Inches(5.3), Inches(1.0))
urlbox.fill.solid(); urlbox.fill.fore_color.rgb=LIGHT; urlbox.line.color.rgb=PRIMARY; urlbox.shadow.inherit=False
tf = urlbox.text_frame; tf.word_wrap=True; tf.margin_left=Inches(0.2); tf.margin_top=Inches(0.15)
p = tf.paragraphs[0]; r=p.add_run(); r.text='http://localhost:3000/?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30'; r.font.size=Pt(12); r.font.color.rgb=PRIMARY; r.font.bold=True; r.font.name='JetBrains Mono'
tb2 = s.shapes.add_textbox(Inches(0.8), Inches(5.95), Inches(11.5), Inches(0.5))
tf2 = tb2.text_frame; tf2.word_wrap=True
p2 = tf2.paragraphs[0]; r2=p2.add_run(); r2.text='Satu sumber kebenaran. Tidak ada screenshot lama. Tidak ada "versi mana?"'; r2.font.size=Pt(15); r2.font.bold=True; r2.font.color.rgb=DARK; r2.font.name='Inter'
footer(s, 7)

# =========================================================
# SLIDE 8 — PITCH
# =========================================================
s = add_slide(bg=DARK)
box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(2.0), prs.slide_width, Inches(4.4))
box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0x11,0x18,0x27); box.line.fill.background(); box.shadow.inherit=False
textbox(s, Inches(0.9), Inches(0.8), Inches(11.5), Inches(0.5), 'PITCH KERAS', size=18, color=PRIMARY, bold=True)
textbox(s, Inches(0.9), Inches(1.35), Inches(11.5), Inches(0.8), 'Berapa Jam Engineering yang Buang Bulan Ini?', size=34, color=WHITE, bold=True)
add_bullets(s, Inches(0.9), Inches(2.5), Inches(11.5), Inches(3.6), [
    (0, 'Deteksi anomali bukan fitur mewah untuk enterprise — ini standar baru untuk setiap tim yang menjaga sistem nyala.', True),
    (0, 'Dari paging panik ke deteksi dini, sebelum user komplain.', False),
    (0, 'Validasi otomatis + freshness guard = keputusan berbasis data yang valid.', False),
    (0, 'Siap demo: http://localhost:3000', False),
], size=17, color=RGBColor(0xE2,0xE8,0xF0), spacing=1.3)
footer(s, 8)

# =========================================================
# SLIDE 9 — CTA
# =========================================================
s = add_slide(bg=PRIMARY)
box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.8), prs.slide_width, Inches(4.2))
box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0x1D,0x4E,0xD8); box.line.fill.background(); box.shadow.inherit=False
textbox(s, Inches(0.9), Inches(2.2), Inches(11.5), Inches(1.2), 'Siap Menjadikan Deteksi Anomali Sebagian Rutin Operasi, Bukan Reaksi Panik?', size=36, color=WHITE, bold=True)
textbox(s, Inches(0.9), Inches(3.7), Inches(11.5), Inches(0.6), 'Historical Metric Viewer  |  http://localhost:3000', size=20, color=WHITE, bold=True)
textbox(s, Inches(0.9), Inches(4.4), Inches(11.5), Inches(0.5), 'API Backend: http://127.0.0.1:8000  |  Uji demo sekarang', size=16, color=RGBColor(0xBF,0xDB,0xFE))
footer(s, 9)

out = 'Historical_Metric_Viewer_Demo_Pitch.pptx'
prs.save(out)
print('Saved:', out)