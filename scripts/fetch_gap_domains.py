import httpx, json, re, sqlite3, time, uuid, html
from datetime import datetime, timezone
DB="data/app.db"; H={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) GCIS-Research/1.0"}
def get(u,t=15.0,**kw): return httpx.get(u,headers=H,timeout=t,follow_redirects=True,**kw)
def clean(t):
    if not t: return ""
    return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",html.unescape(t))).strip()

def ins(conn,*,source,sid,title,body,url,etype,eng,seg,domain,themes):
    cur=conn.cursor()
    cur.execute("SELECT 1 FROM pain_points WHERE source=? AND source_id=?",(source,sid))
    if cur.fetchone(): return 0
    now=datetime.now(timezone.utc).isoformat()
    cur.execute("""INSERT INTO pain_points
      (id,source_id,source,segment,domain,subdomain,title,body,dedup_hash,llm_status,
       metadata,themes,created_at,updated_at,source_url,evidence_type,engagement)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (uuid.uuid4().hex,sid,source,seg,domain,"",title[:500],body[:8000],uuid.uuid4().hex,
       "pending","{}",json.dumps(themes,ensure_ascii=False),now,now,url,etype,eng))
    return 1

conn=sqlite3.connect(DB)
GAPS={
 "environment":(["agriculture","farming","compost","carbon footprint","solar","irrigation",
                 "supply chain","grocery","energy bill","deforestation"],"middle",10),
 "finance":    (["small business loan","invoice","payday","bank account","insurance claim",
                 "freelancer payment","credit card debt","savings"],"middle",10),
}
print("=== HN: keyword diperluas, threshold 10 ===")
tot=0
for dom,(kws,seg,thr) in GAPS.items():
    for kw in kws:
        try:
            d=get("https://hn.algolia.com/api/v1/search",
                  params={"tags":"ask_hn","query":kw,"hitsPerPage":10}).json()
            time.sleep(1.2); n=0
            for h in d.get("hits",[]):
                pts=h.get("points") or 0
                if pts<thr: continue
                n+=ins(conn,source="hn_ask",sid=str(h.get("objectID")),
                       title=clean(h.get("title")),
                       body=clean(h.get("story_text")) or clean(h.get("title")),
                       url=f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                       etype="human_complaint",eng=pts+(h.get("num_comments") or 0),
                       seg=seg,domain=dom,themes=[kw])
            tot+=n; print(f"  [{kw:<22}] nbHits={d.get('nbHits'):<6} +{n}")
        except Exception as e: print(f"  [{kw}] ERR {str(e)[:40]}")
conn.commit()

print("\n=== StackExchange: tag tambahan ===")
SE_TAGS=[("iot","environment"),("raspberry-pi","environment"),("stripe","finance"),
         ("paypal","finance"),("excel","finance")]
for tag,dom in SE_TAGS:
    try:
        d=get("https://api.stackexchange.com/2.3/questions",
              params={"order":"desc","sort":"activity","tagged":tag,
                      "site":"stackoverflow","pagesize":15}).json()
        time.sleep(1.2); n=0
        for q in d.get("items",[]):
            sc=q.get("score") or 0; vw=q.get("view_count") or 0
            if sc<2 and vw<300: continue
            n+=ins(conn,source="stackoverflow",sid=str(q.get("question_id")),
                   title=clean(q.get("title")),
                   body=clean(q.get("title"))+" | tags: "+", ".join(q.get("tags",[])),
                   url=q.get("link"),etype="human_complaint",
                   eng=sc*10+min(vw//100,50),seg="middle",domain=dom,
                   themes=[tag]+q.get("tags",[])[:4])
        tot+=n; print(f"  [{tag:<15}] items={len(d.get('items',[])):<3} +{n}")
    except Exception as e: print(f"  [{tag}] ERR {str(e)[:40]}")
conn.commit()

# Tandai data RSS lama sebagai evidence terlemah
conn.execute("UPDATE pain_points SET evidence_type='news', engagement=0 WHERE evidence_type IS NULL")
conn.commit()

print(f"\n=== TOTAL BARU: {tot} ===")
print("\n=== SEBARAN DOMAIN (semua sumber nyata) ===")
for r in conn.execute("""SELECT domain, COUNT(*), SUM(engagement) FROM pain_points
                         WHERE source != 'elite_rss' GROUP BY domain ORDER BY COUNT(*) DESC"""):
    print(f"  {str(r[0]):<14} n={r[1]:<5} engagement={r[2]}")
conn.close()
