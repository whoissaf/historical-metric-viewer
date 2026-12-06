import httpx, json

H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}

def get(url, timeout=8.0):
    return httpx.get(url, headers=H, timeout=timeout, follow_redirects=True)

print("=" * 80)
print("BAGIAN A — INSPEKSI ISI SUMBER YANG SUDAH 200 OK")
print("=" * 80)

# A1. Devpost — INI YANG PALING PENTING
print("\n[A1] DEVPOST — apakah benar ada data pemenang?")
try:
    r = get("https://devpost.com/software/search?query=winner")
    print(f"  HTTP {r.status_code}, {len(r.content)} bytes")
    try:
        d = r.json()
        print(f"  Top-level keys: {list(d.keys())}")
        for k, v in d.items():
            if isinstance(v, list):
                print(f"  '{k}' = list, panjang {len(v)}")
                if v:
                    print(f"  Contoh item keys: {list(v[0].keys())[:12]}")
                    print(f"  Contoh isi: {json.dumps(v[0], ensure_ascii=False)[:400]}")
            else:
                print(f"  '{k}' = {str(v)[:120]}")
    except Exception:
        print(f"  BUKAN JSON VALID. 300 char pertama:\n  {r.text[:300]}")
except Exception as e:
    print(f"  ERROR: {e}")

# A2. Product Hunt Atom — cek struktur entry
print("\n[A2] PRODUCT HUNT ATOM — struktur entry")
try:
    r = get("https://www.producthunt.com/feed")
    import re
    entries = re.findall(r"<entry>(.*?)</entry>", r.text, re.DOTALL)
    print(f"  Jumlah <entry>: {len(entries)}")
    if entries:
        e = entries[0]
        title = re.search(r"<title[^>]*>(.*?)</title>", e, re.DOTALL)
        link  = re.search(r'<link[^>]*href="([^"]+)"', e)
        cont  = re.search(r"<content[^>]*>(.*?)</content>", e, re.DOTALL)
        print(f"  Title : {title.group(1)[:100] if title else 'N/A'}")
        print(f"  Link  : {link.group(1)[:100] if link else 'N/A'}")
        print(f"  Content panjang: {len(cont.group(1)) if cont else 0} char")
        print(f"  Content preview: {(cont.group(1)[:200] if cont else 'N/A')}")
except Exception as e:
    print(f"  ERROR: {e}")

# A3. YC RFS — cek apakah ada teks ide yang bisa diparse
print("\n[A3] YC REQUESTS FOR STARTUPS — struktur HTML")
try:
    r = get("https://www.ycombinator.com/rfs")
    import re
    heads = re.findall(r"<h[23][^>]*>(.*?)</h[23]>", r.text, re.DOTALL)
    clean = [re.sub(r"<[^>]+>", "", h).strip() for h in heads]
    clean = [c for c in clean if 5 < len(c) < 150]
    print(f"  Jumlah heading kandidat: {len(clean)}")
    for c in clean[:12]:
        print(f"    - {c}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n" + "=" * 80)
print("BAGIAN B — PROBE KANDIDAT TAMBAHAN (pengganti Reddit yang diblokir)")
print("=" * 80)

CAND = [
    ("stackexchange_api", "https://api.stackexchange.com/2.3/questions?order=desc&sort=votes&tagged=api&site=stackoverflow&pagesize=5"),
    ("hn_ask_hn",         "https://hn.algolia.com/api/v1/search?tags=ask_hn&hitsPerPage=5"),
    ("devpost_trending",  "https://devpost.com/software/search?query=&order_by=trending"),
    ("dorahacks_html",    "https://dorahacks.io/buidl"),
    ("reddit_rss",        "https://www.reddit.com/r/startups/top/.rss?t=month&limit=5"),
    ("old_reddit_json",   "https://old.reddit.com/r/startups/top.json?t=month&limit=5"),
    ("github_trending",   "https://github.com/trending"),
    ("pubmed_assistive",  "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=assistive+technology&retmax=5&retmode=json"),
]

print(f"\n{'SOURCE':<20} {'HTTP':<6} {'TYPE':<26} {'BYTES':<9} VERDICT")
print("-" * 88)
alive = []
for name, url in CAND:
    try:
        r = get(url)
        ct = r.headers.get("content-type", "?")[:24]
        body = r.text[:100].lower()
        if r.status_code != 200:
            v = "MATI"
        elif "json" in ct:
            v = "OK JSON"; alive.append((name, url, "json"))
        elif any(k in ct for k in ("xml","rss","atom")) or body.strip().startswith(("<?xml","<rss","<feed")):
            v = "OK RSS"; alive.append((name, url, "rss"))
        elif "html" in ct:
            v = "HTML"; alive.append((name, url, "html"))
        else:
            v = "?"
        print(f"{name:<20} {r.status_code:<6} {ct:<26} {len(r.content):<9} {v}")
    except Exception as e:
        print(f"{name:<20} {'ERR':<6} {type(e).__name__[:24]:<26} {0:<9} {str(e)[:22]}")

print("\n=== TAMBAHAN YANG HIDUP ===")
for n,u,k in alive:
    print(f"  [{k:4}] {n}")
