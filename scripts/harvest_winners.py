"""
Panen pemenang hackathon NYATA dari Devpost JSON-LD.
Sumber: <script id="challenge-winners-json-ld"> di halaman project-gallery.
Tidak ada data sintetis. Setiap baris punya URL bukti yang bisa diklik.
"""
import httpx, json, re, sqlite3, time, uuid, argparse
from datetime import datetime, timezone

DB = "data/app.db"
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
DELAY = 1.5

def get(u, t=15.0):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True)

def init_db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS winner_patterns (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        url TEXT UNIQUE NOT NULL,
        award TEXT,
        tagline TEXT,
        hackathon_title TEXT,
        hackathon_url TEXT,
        themes TEXT,
        harvested_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS harvested_hackathons (
        url TEXT PRIMARY KEY, title TEXT, winner_count INTEGER, harvested_at TEXT
    )""")
    c.commit()
    return c

def extract_jsonld(html):
    m = re.search(r'<script[^>]*id="challenge-winners-json-ld"[^>]*>(.*?)</script>',
                  html, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(1).strip())
    except json.JSONDecodeError:
        return None

def parse_items(blob):
    """Ambil item pemenang dari struktur schema.org ItemList."""
    out = []
    if not isinstance(blob, dict):
        return out
    elems = blob.get("itemListElement") or blob.get("itemList") or []
    if isinstance(elems, dict):
        elems = [elems]
    for e in elems:
        if not isinstance(e, dict):
            continue
        item = e.get("item", e)
        if not isinstance(item, dict):
            continue
        url = item.get("url") or item.get("@id")
        name = item.get("name")
        if not url or not name:
            continue
        award = item.get("award")
        if isinstance(award, list):
            award = " | ".join(str(a) for a in award)
        out.append({
            "name": str(name).strip(),
            "url": str(url).strip(),
            "award": str(award) if award else None,
            "tagline": item.get("description") or item.get("abstract"),
        })
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=10, help="berapa halaman hackathon discan")
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args()

    conn = init_db()
    cur = conn.cursor()

    # --- VALIDASI pada hackathon yang sudah diketahui punya pemenang ---
    print("="*78)
    print("VALIDASI: ekstraksi JSON-LD dari DAISI (diketahui ada pemenang)")
    print("="*78)
    try:
        r = get("https://daisisg26.devpost.com/project-gallery")
        blob = extract_jsonld(r.text)
        if blob is None:
            print("GAGAL: blok JSON-LD tidak ditemukan. STOP.")
            return
        print(f"  @type : {blob.get('@type')}")
        print(f"  name  : {str(blob.get('name'))[:70]}")
        items = parse_items(blob)
        print(f"  item terparse: {len(items)}")
        for it in items:
            print(f"\n    nama  : {it['name']}")
            print(f"    award : {it['award']}")
            print(f"    url   : {it['url']}")
            print(f"    desc  : {str(it['tagline'])[:90]}")
        if not items:
            print("\nGAGAL: 0 item terparse. Struktur berbeda dari dugaan. STOP.")
            return
        print("\nVALIDASI LULUS — ekstraksi bekerja pada data nyata.")
    except Exception as e:
        print(f"GAGAL validasi: {e}")
        return

    if a.validate_only:
        return

    # --- PANEN ---
    print("\n" + "="*78)
    print(f"PANEN: scan {a.pages} halaman hackathon ended")
    print("="*78)
    scanned = flagged = new_winners = 0

    for page in range(1, a.pages + 1):
        try:
            d = get(f"https://devpost.com/api/hackathons?status[]=ended&page={page}").json()
            time.sleep(DELAY)
        except Exception as e:
            print(f"  page {page}: ERR {str(e)[:50]}")
            continue

        hs = d.get("hackathons", [])
        if not hs:
            print(f"  page {page}: kosong, stop.")
            break

        for h in hs:
            scanned += 1
            if not h.get("winners_announced"):
                continue
            hurl = h.get("url", "")
            cur.execute("SELECT 1 FROM harvested_hackathons WHERE url=?", (hurl,))
            if cur.fetchone():
                continue
            flagged += 1
            gurl = h.get("submission_gallery_url") or (hurl.rstrip("/") + "/project-gallery")
            themes = json.dumps([t.get("name") for t in (h.get("themes") or [])], ensure_ascii=False)
            try:
                gr = get(gurl)
                time.sleep(DELAY)
                items = parse_items(extract_jsonld(gr.text) or {})
            except Exception as e:
                print(f"  [{h.get('title','?')[:35]}] ERR {str(e)[:40]}")
                continue

            now = datetime.now(timezone.utc).isoformat()
            cnt = 0
            for it in items:
                try:
                    cur.execute("""INSERT OR IGNORE INTO winner_patterns
                        (id,name,url,award,tagline,hackathon_title,hackathon_url,themes,harvested_at)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                        (uuid.uuid4().hex, it["name"], it["url"], it["award"], it["tagline"],
                         h.get("title"), hurl, themes, now))
                    if cur.rowcount:
                        cnt += 1
                        new_winners += 1
                except Exception:
                    pass
            cur.execute("INSERT OR REPLACE INTO harvested_hackathons VALUES (?,?,?,?)",
                        (hurl, h.get("title"), cnt, now))
            conn.commit()
            print(f"  +{cnt} pemenang | {str(h.get('title'))[:45]} | themes={themes[:60]}")

        print(f"  ...halaman {page} selesai (discan={scanned}, berflag={flagged})")

    print("\n" + "="*78)
    print(f"HASIL: discan {scanned} hackathon | {flagged} punya pemenang | {new_winners} pemenang BARU")
    cur.execute("SELECT COUNT(*) FROM winner_patterns")
    print(f"Total winner_patterns di DB: {cur.fetchone()[0]}")
    conn.close()

if __name__ == "__main__":
    main()
