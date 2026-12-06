import httpx, json

H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
def get(u, t=10.0):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True)

print("="*80)
print("1. DEVPOST — isi field 'winner' (PENENTU GROUND TRUTH)")
print("="*80)
try:
    d = get("https://devpost.com/software/search?query=winner").json()
    print(f"total_count = {d.get('total_count')}")
    for i, it in enumerate(d.get("software", [])[:3], 1):
        print(f"\n--- Item {i} ---")
        print(f"  name   : {it.get('name')}")
        print(f"  winner : {json.dumps(it.get('winner'), ensure_ascii=False)}")
        print(f"  tags   : {it.get('tags')}")
        print(f"  url    : {it.get('url')}")
        print(f"  likes  : {it.get('like_count')}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n" + "="*80)
print("2. DEVPOST — apakah pagination jalan? (page=2)")
print("="*80)
try:
    d2 = get("https://devpost.com/software/search?query=winner&page=2").json()
    s2 = d2.get("software", [])
    print(f"  page=2 jumlah item: {len(s2)}")
    if s2:
        print(f"  item pertama page2: {s2[0].get('name')}")
        print(f"  winner: {json.dumps(s2[0].get('winner'), ensure_ascii=False)}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n" + "="*80)
print("3. DEVPOST — query kosong (semua proyek), cek sebaran 'winner')")
print("="*80)
try:
    d3 = get("https://devpost.com/software/search?query=&order_by=trending").json()
    items = d3.get("software", [])
    print(f"  total_count = {d3.get('total_count')}, item di halaman ini = {len(items)}")
    truthy = sum(1 for it in items if it.get("winner"))
    print(f"  item dengan 'winner' truthy: {truthy}/{len(items)}")
    for it in items:
        w = it.get("winner")
        mark = "WINNER" if w else "------"
        print(f"    [{mark}] {str(it.get('name'))[:45]:<45} winner={json.dumps(w, ensure_ascii=False)[:60]}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n" + "="*80)
print("4. STACKEXCHANGE — kenapa cuma 67 bytes?")
print("="*80)
try:
    r = get("https://api.stackexchange.com/2.3/questions?order=desc&sort=votes&tagged=api&site=stackoverflow&pagesize=5")
    print(f"  RAW BODY: {r.text[:400]}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n" + "="*80)
print("5. STACKEXCHANGE — coba tanpa filter 'tagged'")
print("="*80)
try:
    r = get("https://api.stackexchange.com/2.3/questions?order=desc&sort=activity&site=stackoverflow&pagesize=3")
    d = r.json()
    print(f"  keys: {list(d.keys())}")
    items = d.get("items", [])
    print(f"  jumlah items: {len(items)}")
    if items:
        print(f"  item keys: {list(items[0].keys())[:14]}")
        print(f"  contoh title: {items[0].get('title')}")
        print(f"  contoh link : {items[0].get('link')}")
    print(f"  quota_remaining: {d.get('quota_remaining')}")
except Exception as e:
    print(f"ERROR: {e}")

print("\n" + "="*80)
print("6. HN ASK HN — struktur pain point manusia asli")
print("="*80)
try:
    d = get("https://hn.algolia.com/api/v1/search?tags=ask_hn&hitsPerPage=5").json()
    hits = d.get("hits", [])
    print(f"  nbHits total: {d.get('nbHits')}, diambil: {len(hits)}")
    for h in hits[:4]:
        print(f"\n  title : {str(h.get('title'))[:90]}")
        print(f"  points: {h.get('points')} | comments: {h.get('num_comments')}")
        print(f"  url   : https://news.ycombinator.com/item?id={h.get('objectID')}")
        txt = h.get('story_text') or ''
        print(f"  body  : {len(txt)} char — {txt[:120]}")
except Exception as e:
    print(f"ERROR: {e}")
