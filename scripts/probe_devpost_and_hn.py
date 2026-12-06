import httpx, json
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
def get(u, t=10.0):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True)

print("="*80)
print("A. DEVPOST — cari parameter yang memunculkan winner=true")
print("="*80)

VARIANTS = [
    ("order_by=most_liked", "https://devpost.com/software/search?query=&order_by=most_liked"),
    ("order_by=likes",      "https://devpost.com/software/search?query=&order_by=likes"),
    ("winner=true",         "https://devpost.com/software/search?query=&winner=true"),
    ("is_winner=true",      "https://devpost.com/software/search?query=&is_winner=true"),
    ("query=first+place",   "https://devpost.com/software/search?query=first%20place"),
    ("hackathons_api",      "https://devpost.com/api/hackathons?challenge_type[]=online&page=1"),
]

for name, url in VARIANTS:
    try:
        r = get(url)
        if r.status_code != 200:
            print(f"\n[{name}] HTTP {r.status_code} — MATI")
            continue
        d = r.json()
        if "software" in d:
            items = d["software"]
            w = [i for i in items if i.get("winner")]
            print(f"\n[{name}] total={d.get('total_count')} items={len(items)} WINNER={len(w)}")
            for i in items[:3]:
                print(f"    likes={i.get('like_count'):<5} winner={str(i.get('winner')):<6} {str(i.get('name'))[:45]}")
            if w:
                print(f"    >>> CONTOH PEMENANG: {json.dumps(w[0], ensure_ascii=False)[:300]}")
        else:
            print(f"\n[{name}] keys={list(d.keys())[:8]}")
            print(f"    preview: {json.dumps(d, ensure_ascii=False)[:250]}")
    except Exception as e:
        print(f"\n[{name}] ERROR {type(e).__name__}: {str(e)[:60]}")

print("\n" + "="*80)
print("B. HN ASK HN — pencarian keyword per 5 domain (bukti manusia nyata)")
print("="*80)

DOMAINS = {
    "FinTech":      "unbanked OR credit score OR lending",
    "TrustTech":    "deepfake OR identity verification OR scam",
    "HealthTech":   "blind OR disability OR accessibility",
    "GreenTech":    "food waste OR crop OR farming",
    "DevTools":     "boilerplate OR testing OR code review",
}

for dom, q in DOMAINS.items():
    try:
        u = f"https://hn.algolia.com/api/v1/search?tags=ask_hn&query={httpx.QueryParams({'q':q})['q']}&hitsPerPage=4"
        d = get(u).json()
        hits = d.get("hits", [])
        print(f"\n[{dom}] nbHits={d.get('nbHits')} diambil={len(hits)}")
        for h in hits[:3]:
            print(f"    pts={h.get('points'):<5} cmt={h.get('num_comments'):<4} {str(h.get('title'))[:70]}")
            print(f"          https://news.ycombinator.com/item?id={h.get('objectID')}")
    except Exception as e:
        print(f"\n[{dom}] ERROR {str(e)[:60]}")
