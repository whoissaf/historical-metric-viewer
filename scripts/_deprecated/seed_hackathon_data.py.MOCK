import sqlite3
import uuid
import json
from datetime import datetime, timezone

# Koneksi ke database
DB_PATH = "data/app.db"
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Data pain points yang dirancang khusus untuk 5 domain pemenang hackathon
# Gaya data ini meniru insight dari Product Hunt, Failory, dan Exploding Topics
hackathon_pain_points = [
    # 1. FinTech / DeFi (Ekonomi)
    {
        "source": "failory_mock", "source_id": "fintech_01", "segment": "middle", "domain": "finance", "subdomain": "micro_lending",
        "title": "UMKM dan pekerja informal tidak memiliki riwayat kredit perbankan, sehingga ditolak pinjaman tradisional.",
        "body": "Banyak pekerja gig dan UMKM di negara berkembang tidak memiliki slip gaji atau rekening bank yang memadai. Skor kredit tradisional gagal menangkap potensi mereka, menyebabkan mereka terjebak dalam pinjaman rentenir dengan bunga tinggi. Solusi yang menang biasanya menggunakan alternatif data (riwayat transaksi e-wallet, utilitas) untuk AI credit scoring.",
        "themes": ["financial inclusion", "alternative credit scoring", "AI underwriting", "gig economy"],
        "sentiment_score": -0.7, "urgency": "high", "confidence": 0.9
    },
    # 2. Cybersecurity / TrustTech (Keamanan)
    {
        "source": "exploding_topics_mock", "source_id": "trust_01", "segment": "elite", "domain": "security", "subdomain": "identity",
        "title": "Penipuan deepfake suara dan video semakin canggih, menipu verifikasi identitas tradisional.",
        "body": "Serangan social engineering kini menggunakan AI untuk meniru suara keluarga atau eksekutif perusahaan. Metode verifikasi 2FA berbasis SMS atau email sudah tidak cukup. Pasar membutuhkan solusi Zero-Knowledge Proof (ZKP) atau deteksi deepfake real-time di level perangkat untuk memverifikasi keaslian manusia tanpa membocorkan data biometrik mentah.",
        "themes": ["deepfake detection", "zero-knowledge identity", "social engineering", "verifiable AI"],
        "sentiment_score": -0.8, "urgency": "high", "confidence": 0.95
    },
    # 3. HealthTech / Assistive Tech (Sosial)
    {
        "source": "product_hunt_mock", "source_id": "health_01", "segment": "middle", "domain": "healthcare", "subdomain": "accessibility",
        "title": "Penyandang disabilitas visual kesulitan menavigasi lingkungan publik yang dinamis secara mandiri.",
        "body": "Aplikasi navigasi standar (seperti Google Maps) tidak memberi tahu pengguna tunanetra tentang hambatan sementara (konstruksi, sepeda yang diparkir sembarangan). Solusi assistive tech yang menang menggabungkan computer vision di smartphone dengan audio feedback real-time untuk mendeskripsikan lingkungan secara kontekstual, bukan hanya arah mata angin.",
        "themes": ["assistive technology", "computer vision", "accessibility", "real-time audio feedback"],
        "sentiment_score": -0.6, "urgency": "medium", "confidence": 0.85
    },
    # 4. GreenTech / AgriTech (Lingkungan)
    {
        "source": "capterra_mock", "source_id": "green_01", "segment": "middle", "domain": "environment", "subdomain": "food_waste",
        "title": "Restoran dan supermarket membuang ton makanan layak konsumsi setiap hari karena ketidakcocokan logistik dengan panti sosial.",
        "body": "Masalahnya bukan pada produksi makanan, melainkan pada 'last-mile distribution'. Restoran tidak punya waktu untuk menelepon panti sosial, dan panti sosial tidak punya logistik untuk mengambilnya. Platform pemenang hackathon di bidang ini biasanya menggunakan algoritma pencocokan real-time (seperti Uber untuk makanan sisa) dengan insentif pajak atau tokenisasi untuk donor.",
        "themes": ["food waste reduction", "real-time matching", "circular economy", "logistics optimization"],
        "sentiment_score": -0.5, "urgency": "medium", "confidence": 0.8
    },
    # 5. DevTools / Future of Work (Produktivitas)
    {
        "source": "hackernews_mock", "source_id": "dev_01", "segment": "elite", "domain": "technology", "subdomain": "developer_tools",
        "title": "Developer menghabiskan 40% waktu hanya untuk menulis boilerplate code dan testing integrasi API secara manual.",
        "body": "AI coding assistant saat ini hanya baik di level fungsi tunggal. Masalah yang belum terpecahkan adalah 'Multi-Agent Orchestration': di mana satu agen meriset dokumentasi API, agen kedua menulis kode integrasi, dan agen ketiga menjalankan test suite secara otonom. DevTools yang memenangkan hackathon adalah yang mengotomatisasi alur kerja end-to-end, bukan sekadar autocomplete.",
        "themes": ["multi-agent orchestration", "autonomous testing", "developer productivity", "API integration"],
        "sentiment_score": -0.4, "urgency": "high", "confidence": 0.9
    }
]

print("🌱 Menyuntikkan data Hackathon Winning Themes ke database...")

inserted_count = 0
for pp in hackathon_pain_points:
    # Cek duplikasi berdasarkan source_id
    cursor.execute("SELECT id FROM pain_points WHERE source_id = ?", (pp["source_id"],))
    if cursor.fetchone() is None:
        pp_id = str(uuid.uuid4().hex)
        dedup_hash = str(uuid.uuid4().hex) # Simplified for seed
        now = datetime.now(timezone.utc).isoformat()
        
        cursor.execute("""
            INSERT INTO pain_points 
            (id, source_id, source, segment, domain, subdomain, title, body, dedup_hash, llm_status, metadata, sentiment_score, category, urgency, confidence, themes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            pp_id, pp["source"], pp["source"], pp["segment"], pp["domain"], pp["subdomain"],
            pp["title"], pp["body"], dedup_hash, "completed", "{}", 
            pp["sentiment_score"], pp["themes"][0], pp["urgency"], str(pp["confidence"]),
            json.dumps(pp["themes"]), now, now
        ))
        inserted_count += 1
        print(f"  ✅ Added: {pp['title'][:60]}...")

conn.commit()
conn.close()

print(f"\n🎉 Selesai! {inserted_count} pain points hackathon berhasil ditambahkan.")
print("💡 Sekarang Anda bisa menggunakan Bot Telegram dengan tema berikut:")
print("   1. /generate financial inclusion")
print("   2. /generate deepfake detection")
print("   3. /generate assistive technology")
print("   4. /generate food waste reduction")
print("   5. /generate multi-agent orchestration")
