"""
Ambil pain point NYATA dari 4 sumber terverifikasi.
Setiap baris punya source_url yang bisa diklik + evidence_type + engagement.
"""
import httpx, json, re, sqlite3, time, uuid, html
from datetime import datetime, timezone

DB = "data/app.db"
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
DELAY = 1.2

def get(u, t=15.0, **kw):
    return httpx.get(u, headers=H, timeout=t, follow_redirects=True, **kw)

def migrate(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(pain_points)")}
    add = {"source_url":"TEXT","evidence_type":"TEXT","engagement":"INTEGER DEFAULT 0",
           "match_score":"INTEGER DEFAULT 0","curated":"INTEGER DEFAULT 0","score_breakdown":"TEXT"}
    for c,t in add.items():
        if c not in cols:
            conn.execute(f"ALTER TABLE pain_points ADD COLUMN {c} {t}")
            print(f"  + kolom {c}")
    conn.commit()

def insert(conn,*,source,source_id,title,body,url,etype,engagement,segment,domain,themes):
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pain_points WHERE source=? AND source_id=?", (source,source_id))
    if cur.fetchone(): return 0
    now = datetime.now(timezone.utc).isoformat()
    cur.execute("""INSERT INTO pain_points
        (id,source_id,source,segment,domain,subdomain,title,body,dedup_hash,
         llm_status,metadata,themes,created_at,updated_at,source_url,evidence_type,engagement)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (uuid.uuid4().hex, source_id, source, segment, domain, "", title[:500], body[:8000],
         uuid.uuid4().hex, "pending", "{}", json.dumps(themes,ensure_ascii=False), now, now,
         url, etype, engagement))
    return 1

def clean(t):
    if not t: return ""
    return re.sub(r"\s+"," ", re.sub(r"<[^>]+>"," ", html.unescape(t))).strip()

HN_DOMAINS = {
    "finance":     (["unbanked","credit score","remittance","microfinance"],"middle"),
    "security":    (["deepfake","identity verification","phishing"],"elite"),
    "healthcare":  (["blind","disability","caregiver","elderly"],"middle"),
    "environment": (["food waste","crop disease","recycling"],"middle"),
    "technology":  (["boilerplate","code review","onboarding codebase"],"elite"),
}

def fetch_hn(conn):
    total=0
    for domain,(kws,seg) in HN_DOMAINS.items():
        for kw in kws:
            try:
                d=get("https://hn.algolia.com/api/v1/search",
                      params={"tags":"ask_hn","query":kw,"hitsPerPage":8}).json()
                time.sleep(DELAY); n=0
                for h in d.get("hits",[]):
                    pts=h.get("points") or 0
                    if pts<20: continue
                    title=clean(h.get("title")); body=clean(h.get("story_text")) or title
                    url=f"https://news.ycombinator.com/item?id={h.get('objectID')}"
                    n+=insert(conn,source="hn_ask",source_id=str(h.get("objectID")),
                              title=title,body=body,url=url,etype="human_complaint",
                              engagement=pts+(h.get("num_comments") or 0),
                              segment=seg,domain=domain,themes=[kw])
                total+=n
                print(f"  hn_ask [{kw:<22}] nbHits={d.get('nbHits'):<7} +{n}")
            except Exception as e:
                print(f"  hn_ask [{kw}] ERR {str(e)[:45]}")
    conn.commit(); return total

def fetch_se(conn):
    total=0
    for tag in ["accessibility","authentication","payment","testing","api"]:
        try:
            d=get("https://api.stackexchange.com/2.3/questions",
                  params={"order":"desc","sort":"activity","tagged":tag,
                          "site":"stackoverflow","pagesize":15}).json()
            time.sleep(DELAY); items=d.get("items",[]); n=0
            for q in items:
                sc=q.get("score") or 0; vw=q.get("view_count") or 0
                if sc<3 and vw<500: continue
                n+=insert(conn,source="stackoverflow",source_id=str(q.get("question_id")),
                          title=clean(q.get("title")),
                          body=clean(q.get("title"))+" | tags: "+", ".join(q.get("tags",[])),
                          url=q.get("link"),etype="human_complaint",
                          engagement=sc*10+min(vw//100,50),segment="elite",
                          domain="technology",themes=[tag]+q.get("tags",[])[:4])
            total+=n
            print(f"  stackoverflow [{tag:<15}] items={len(items):<3} +{n} quota={d.get('quota_remaining')}")
        except Exception as e:
            print(f"  stackoverflow [{tag}] ERR {str(e)[:45]}")
    conn.commit(); return total

def fetch_yc(conn):
    try:
        txt=get("https://www.ycombinator.com/rfs").text
        blocks=re.findall(r"<h[23][^>]*>(.*?)</h[23]>(.*?)(?=<h[23]|$)",txt,re.DOTALL)
        n=0
        for head,tail in blocks:
            title=clean(head)
            if not (8<len(title)<140): continue
            if title.lower().startswith(("winter","summer","apply","request")): continue
            body=clean(tail)[:2500]
            if len(body)<80: continue
            slug=re.sub(r"[^a-z0-9]+","-",title.lower())[:60]
            n+=insert(conn,source="yc_rfs",source_id=slug,title=title,body=body,
                      url="https://www.ycombinator.com/rfs",etype="curated_request",
                      engagement=500,segment="elite",domain="technology",themes=[title])
        conn.commit(); print(f"  yc_rfs: +{n} (dikurasi partner YC)"); return n
    except Exception as e:
        print(f"  yc_rfs ERR {str(e)[:60]}"); return 0

def fetch_ph(conn):
    try:
        txt=get("https://www.producthunt.com/feed").text
        entries=re.findall(r"<entry>(.*?)</entry>",txt,re.DOTALL); n=0
        for e in entries:
            tm=re.search(r"<title[^>]*>(.*?)</title>",e,re.DOTALL)
            lm=re.search(r'<link[^>]*href="([^"]+)"',e)
            cm=re.search(r"<content[^>]*>(.*?)</content>",e,re.DOTALL)
            im=re.search(r"<id>(.*?)</id>",e)
            if not (tm and lm): continue
            n+=insert(conn,source="producthunt",source_id=(im.group(1) if im else lm.group(1)),
                      title=clean(tm.group(1)),body=clean(cm.group(1)) if cm else clean(tm.group(1)),
                      url=lm.group(1),etype="trending_product",engagement=100,
                      segment="elite",domain="technology",themes=[clean(tm.group(1))])
        conn.commit(); print(f"  producthunt: +{n} dari {len(entries)} entry"); return n
    except Exception as e:
        print(f"  producthunt ERR {str(e)[:60]}"); return 0

if __name__=="__main__":
    conn=sqlite3.connect(DB)
    print("=== MIGRASI KOLOM ==="); migrate(conn)
    print("\n=== FETCH SUMBER NYATA ===")
    a=fetch_hn(conn); b=fetch_se(conn); c=fetch_yc(conn); d=fetch_ph(conn)
    print(f"\n=== TOTAL BARU: {a+b+c+d} ===")
    print("\n=== SEBARAN SUMBER DI DB ===")
    for r in conn.execute("""SELECT source,evidence_type,COUNT(*),SUM(engagement)
                             FROM pain_points GROUP BY source,evidence_type
                             ORDER BY COUNT(*) DESC"""):
        print(f"  {r[0]:<16} {str(r[1]):<18} n={r[2]:<5} engagement={r[3]}")
    conn.close()
