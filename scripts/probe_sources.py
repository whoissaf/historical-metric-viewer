import httpx, json

HEADERS = {"User-Agent": "GCIS-Research/1.0 (hackathon pain point research)"}

SOURCES = [
    ("producthunt_rss",   "https://www.producthunt.com/feed"),
    ("reddit_startups",   "https://www.reddit.com/r/startups/top.json?t=month&limit=10"),
    ("reddit_entrepreneur","https://www.reddit.com/r/Entrepreneur/top.json?t=month&limit=10"),
    ("reddit_smallbiz",   "https://www.reddit.com/r/smallbusiness/top.json?t=month&limit=10"),
    ("reddit_disability", "https://www.reddit.com/r/disability/top.json?t=month&limit=10"),
    ("devpost_winners",   "https://devpost.com/software/search?query=winner"),
    ("dorahacks_buidl",   "https://dorahacks.io/api/buidl/?page=1&page_size=10"),
    ("failory_rss",       "https://www.failory.com/blog/rss.xml"),
    ("failory_feed",      "https://www.failory.com/feed"),
    ("indiehackers_rss",  "https://www.indiehackers.com/feed.xml"),
    ("yc_rfs",            "https://www.ycombinator.com/rfs"),
    ("hn_algolia_control","https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=5"),
]

print(f"{'SOURCE':<22} {'HTTP':<6} {'TYPE':<28} {'BYTES':<9} VERDICT")
print("-" * 95)

usable = []
for name, url in SOURCES:
    try:
        r = httpx.get(url, headers=HEADERS, timeout=8.0, follow_redirects=True)
        ctype = r.headers.get("content-type", "?")[:26]
        size = len(r.content)
        body = r.text[:120].lower()

        if r.status_code != 200:
            verdict = "MATI / BLOCKED"
        elif "json" in ctype:
            verdict = "OK JSON"
            usable.append((name, url, "json"))
        elif any(k in ctype for k in ("xml", "rss", "atom")) or body.strip().startswith(("<?xml", "<rss", "<feed")):
            verdict = "OK RSS"
            usable.append((name, url, "rss"))
        elif "html" in ctype:
            verdict = "HTML (perlu parser)"
            usable.append((name, url, "html"))
        else:
            verdict = "UNKNOWN"

        print(f"{name:<22} {r.status_code:<6} {ctype:<28} {size:<9} {verdict}")
    except Exception as e:
        print(f"{name:<22} {'ERR':<6} {type(e).__name__[:26]:<28} {0:<9} {str(e)[:30]}")

print("\n=== SUMBER YANG BISA DIPAKAI ===")
for n, u, k in usable:
    print(f"  [{k:4}] {n}")

with open("data/probe_result.json", "w") as f:
    json.dump([{"name": n, "url": u, "kind": k} for n, u, k in usable], f, indent=2)
print(f"\nHasil disimpan: data/probe_result.json ({len(usable)} sumber hidup)")
