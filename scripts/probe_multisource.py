import httpx, json, re
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
def get(u, t=12.0, **kw):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True, **kw)

print("="*80); print("A. DEVPOST HACKATHONS API — struktur lengkap"); print("="*80)
hack_url = None
try:
    d = get("https://devpost.com/api/hackathons?challenge_type[]=online&page=1").json()
    print(f"meta: {json.dumps(d.get('meta'), ensure_ascii=False)[:200]}")
    hs = d.get("hackathons", [])
    print(f"jumlah: {len(hs)}")
    if hs:
        print(f"KEYS: {list(hs[0].keys())}")
        for h in hs[:5]:
            print(f"\n  title : {h.get('title')}")
            print(f"  state : {h.get('open_state')} | prize: {str(h.get('prize_amount'))[:40]}")
            print(f"  url   : {h.get('url')}")
            if not hack_url and h.get('url'):
                hack_url = h['url']
except Exception as e:
    print(f"ERROR {e}")

print("\n" + "="*80); print("B. CARI HACKATHON YANG SUDAH SELESAI (punya pemenang)"); print("="*80)
ended_url = None
for params in ["status[]=ended", "open_state=ended", "status[]=closed"]:
    try:
        d = get(f"https://devpost.com/api/hackathons?{params}&page=1").json()
        hs = d.get("hackathons", [])
        states = [h.get('open_state') for h in hs]
        print(f"[{params}] n={len(hs)} states={set(states)}")
        if hs and any(s in ('ended','closed') for s in states):
            for h in hs:
                if h.get('open_state') in ('ended','closed'):
                    ended_url = h.get('url'); print(f"  >>> ENDED: {h.get('title')} | {ended_url}"); break
            if ended_url: break
    except Exception as e:
        print(f"[{params}] ERR {str(e)[:50]}")

print("\n" + "="*80); print("C. GALERI SUBDOMAIN HACKATHON — cari flag winner"); print("="*80)
target = ended_url or hack_url
if target:
    sub = re.match(r"(https?://[^/]+)", target)
    if sub:
        base = sub.group(1)
        for path in ["/software/search?query=", "/project-gallery"]:
            try:
                r = get(base + path)
                print(f"\n[{path}] HTTP {r.status_code} {len(r.content)}B ct={r.headers.get('content-type','?')[:30]}")
                if "json" in r.headers.get("content-type",""):
                    dd = r.json()
                    items = dd.get("software", [])
                    w = [i for i in items if i.get("winner")]
                    print(f"  total={dd.get('total_count')} items={len(items)} WINNER={len(w)}")
                    for i in items[:4]:
                        print(f"    winner={str(i.get('winner')):<6} likes={i.get('like_count'):<4} {str(i.get('name'))[:40]}")
                    if w: print(f"  >>> PEMENANG: {json.dumps(w[0], ensure_ascii=False)[:350]}")
                else:
                    hits = re.findall(r'[Ww]inner', r.text)
                    print(f"  kata 'winner' muncul {len(hits)}x di HTML")
            except Exception as e:
                print(f"  ERR {str(e)[:60]}")
else:
    print("Tidak ada URL hackathon untuk diuji")

print("\n" + "="*80); print("D. HN ALGOLIA — DIPERBAIKI (encoding benar, keyword tunggal)"); print("="*80)
for kw in ["blind", "unbanked", "deepfake", "waste", "boilerplate"]:
    try:
        r = get("https://hn.algolia.com/api/v1/search",
                params={"tags":"ask_hn","query":kw,"hitsPerPage":3})
        d = r.json()
        print(f"\n['{kw}'] nbHits={d.get('nbHits')}")
        for h in d.get("hits", [])[:2]:
            print(f"   pts={h.get('points'):<5} cmt={h.get('num_comments'):<4} {str(h.get('title'))[:65]}")
            print(f"   https://news.ycombinator.com/item?id={h.get('objectID')}")
    except Exception as e:
        print(f"['{kw}'] ERR {str(e)[:50]}")

print("\n" + "="*80); print("E. SUMBER PEMENANG ALTERNATIF"); print("="*80)
ALT = [
    ("devfolio_api",  "https://api.devfolio.co/api/hackathons"),
    ("ethglobal",     "https://ethglobal.com/api/projects"),
    ("dorahacks_api", "https://dorahacks.io/api/hackathon/list"),
    ("kaggle_comp",   "https://www.kaggle.com/api/v1/competitions/list"),
    ("ph_goldenkitty","https://www.producthunt.com/golden-kitty-awards"),
]
for name, url in ALT:
    try:
        r = get(url, t=8.0)
        ct = r.headers.get("content-type","?")[:26]
        print(f"{name:<16} {r.status_code:<5} {ct:<28} {len(r.content):<8}", end="")
        if r.status_code == 200 and "json" in ct:
            try:
                dd = r.json()
                print(f" keys={list(dd.keys())[:5] if isinstance(dd,dict) else 'list len '+str(len(dd))}")
            except: print(" (bukan json valid)")
        else:
            print()
    except Exception as e:
        print(f"{name:<16} ERR   {type(e).__name__[:26]:<28} {str(e)[:20]}")
