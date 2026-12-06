import httpx, json, re
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
def get(u, t=12.0):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True)

print("="*80)
print("A. HACKATHON ENDED — cek flag winners_announced")
print("="*80)

candidates = []
for page in [1, 2, 3]:
    try:
        d = get(f"https://devpost.com/api/hackathons?status[]=ended&page={page}").json()
        for h in d.get("hackathons", []):
            wa = h.get("winners_announced")
            print(f"  [{'YA ' if wa else '---'}] {str(h.get('title'))[:44]:<44} prizes={h.get('prizes_counts')}")
            if wa:
                candidates.append(h)
    except Exception as e:
        print(f"  page {page} ERR {str(e)[:50]}")

print(f"\n>>> {len(candidates)} hackathon DENGAN pemenang diumumkan")

if candidates:
    h = candidates[0]
    print("\n" + "="*80)
    print(f"B. BEDAH GALERI: {h.get('title')}")
    print("="*80)
    print(f"  themes : {json.dumps(h.get('themes'), ensure_ascii=False)[:200]}")
    print(f"  gallery: {h.get('submission_gallery_url')}")
    print(f"  prizes : {json.dumps(h.get('prizes_counts'), ensure_ascii=False)[:150]}")

    gurl = h.get("submission_gallery_url") or (h.get("url","").rstrip("/") + "/project-gallery")
    try:
        r = get(gurl)
        html = r.text
        print(f"\n  HTTP {r.status_code}, {len(html)} bytes")

        print("\n  --- Cari penanda pemenang di HTML ---")
        for pat in ["winner", "Winner", "WINNER", "prize", "Prize", "1st", "first-place", "grand"]:
            n = len(re.findall(pat, html))
            if n:
                print(f"    '{pat}' muncul {n}x")
                m = re.search(r".{80}" + pat + r".{120}", html, re.DOTALL)
                if m:
                    snippet = re.sub(r"\s+", " ", m.group(0))
                    print(f"      konteks: {snippet[:200]}")

        print("\n  --- Link proyek di galeri ---")
        links = re.findall(r'href="(https?://[^"]*devpost\.com/software/[^"]+)"', html)
        uniq = list(dict.fromkeys(links))
        print(f"    {len(uniq)} link proyek unik")
        for l in uniq[:6]:
            print(f"      {l}")

        print("\n  --- Apakah ada JSON tertanam? ---")
        for pat in [r'window\.__\w+\s*=\s*(\{.{0,200})', r'data-react-props="([^"]{0,200})']:
            m = re.findall(pat, html)
            if m:
                print(f"    ditemukan {len(m)} blob, contoh: {str(m[0])[:180]}")
    except Exception as e:
        print(f"  ERR {str(e)[:80]}")

    print("\n" + "="*80)
    print("C. UJI SOFTWARE SEARCH DI SUBDOMAIN (varian path)")
    print("="*80)
    base = re.match(r"(https?://[^/]+)", h.get("url","")).group(1)
    for path in ["/software/search?query=", "/api/software", "/project-gallery.json"]:
        try:
            rr = get(base + path, t=8.0)
            ct = rr.headers.get("content-type","?")[:28]
            print(f"  [{path}] {rr.status_code} {ct} {len(rr.content)}B")
            if rr.status_code == 200 and "json" in ct:
                dd = rr.json()
                if isinstance(dd, dict) and "software" in dd:
                    items = dd["software"]
                    w = [i for i in items if i.get("winner")]
                    print(f"     total={dd.get('total_count')} WINNER={len(w)}/{len(items)}")
                    if w:
                        print(f"     >>> {json.dumps(w[0], ensure_ascii=False)[:300]}")
        except Exception as e:
            print(f"  [{path}] ERR {str(e)[:45]}")
else:
    print("\nTidak ada hackathon dengan winners_announced=true di 3 halaman pertama.")
    print("Perlu perluas pagination atau cek field lain.")
