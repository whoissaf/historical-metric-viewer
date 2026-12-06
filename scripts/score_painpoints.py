"""
Winner Pattern Match Score (0-100).
Basis: 2.023 pemenang nyata Devpost + 259 pain point nyata.
Setiap komponen transparan. Setiap pain point menyimpan URL pemenang pembanding.
BUKAN 'win rate' statistik - ini skor kemiripan pola + kekuatan bukti.
"""
import sqlite3, json, re, math
from collections import Counter

DB = "data/app.db"

# Tema yang merupakan ATRIBUT hackathon, bukan kategori solusi -> dibuang
EXCLUDE_THEMES = {"Beginner Friendly", "Open Ended"}

DOMAIN_THEMES = {
    "finance":     {"Fintech", "E-commerce/Retail", "Enterprise"},
    "security":    {"Cybersecurity", "Blockchain"},
    "healthcare":  {"Health", "Social Good", "Education"},
    "environment": {"Social Good", "IoT"},
    "technology":  {"Machine Learning/AI", "Productivity", "DevOps",
                    "Databases", "Web", "Low/No Code", "Communication"},
}

STOP = set("""the a an and or but for with without from into onto that this these those
is are was were be been being have has had do does did will would should could can may
might must shall not no nor so than then there here what which who whom whose when where
why how all any both each few more most other some such only own same too very just about
above after again against because before below between during further once if in of on
at by to up out off over under as it its it's i me my we our you your he she they them
their am ask hn show tell please help using use used new need want get got make made
like know think really something anything way things thing much many also even still""".split())

POPULATION = ["blind","deaf","disab","elderly","senior","caregiver","autis","wheelchair",
    "farmer","grower","unbanked","underbanked","freelancer","gig worker","informal",
    "student","teacher","nurse","patient","developer","engineer","small business",
    "smb","umkm","migrant","refugee","low income","rural","veteran","parent"]

SOCIAL = ["accessib","disab","unbanked","poverty","waste","climate","equity","inclusion",
    "sustainab","carbon","emission","hunger","food secur","affordab","underserv",
    "marginal","social good","impact","nonprofit","charity"]

BUSINESS = ["revenue","subscription","cost","save","fee","pricing","monetiz","b2b","saas",
    "margin","churn","retention","invoice","payroll","billing","profit","roi","ltv","cac"]

HARDWARE = ["arduino","raspberry","sensor","drone","robot","hardware","wearable","solder",
    "pcb","3d print","firmware","embedded","circuit","actuator"]

REGULATORY = ["fda","clinical trial","hipaa","certification","approval","license",
    "gdpr compliance","medical device","prescription","diagnos","phi","kyc regulation"]

DATASET = ["dataset","training data","labeled","annotation","corpus","collect data",
    "ground truth","benchmark data"]

def toks(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower()) if w not in STOP}

def infer_domain(title, body, themes, current):
    t = (title + " " + body + " " + " ".join(themes)).lower()
    scores = {
        "healthcare": sum(t.count(k) for k in ["blind","disab","caregiver","elderly","patient","health","accessib","medic"]),
        "security":   sum(t.count(k) for k in ["deepfake","phishing","authentication","identity","fraud","scam","security","auth"]),
        "finance":    sum(t.count(k) for k in ["loan","credit","bank","invoice","payment","payday","insurance","savings","fintech","stripe","paypal"]),
        "environment":sum(t.count(k) for k in ["farm","agricultur","compost","solar","irrigation","carbon","waste","grocery","energy","climate","iot"]),
        "technology": sum(t.count(k) for k in ["code","api","testing","developer","boilerplate","deploy","database","repo","framework"]),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] >= 2 else (current or "technology")

def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    # ---- Muang pemenang nyata ----
    winners = []
    for r in conn.execute("SELECT name,url,award,themes,hackathon_title FROM winner_patterns"):
        try: th = set(json.loads(r["themes"] or "[]"))
        except Exception: th = set()
        th -= EXCLUDE_THEMES
        winners.append({"name": r["name"], "url": r["url"], "award": r["award"] or "",
                        "themes": th, "hack": r["hackathon_title"],
                        "toks": toks(r["name"] + " " + (r["award"] or ""))})
    print(f"Pemenang dimuat: {len(winners)}")

    # IDF: token langka lebih bermakna
    freq = Counter()
    for w in winners: freq.update(w["toks"])
    def weight(t): return 1.0 / math.log(2 + freq.get(t, 0))

    # ---- Skor setiap pain point ----
    rows = list(conn.execute("""SELECT id,title,body,domain,themes,source,evidence_type,
                                engagement,source_url FROM pain_points"""))
    print(f"Pain point dinilai: {len(rows)}\n")

    results = []
    for r in rows:
        try: themes = json.loads(r["themes"] or "[]")
        except Exception: themes = []
        title, body = r["title"] or "", r["body"] or ""
        text = (title + " " + body).lower()
        dom = infer_domain(title, body, themes, r["domain"])
        pt = toks(title + " " + body)

        # --- 1. DOMAIN PATTERN MATCH (30) ---
        want = DOMAIN_THEMES.get(dom, DOMAIN_THEMES["technology"])
        cand = [w for w in winners if w["themes"] & want]
        sims = []
        for w in cand:
            shared = pt & w["toks"]
            if not shared: continue
            s = sum(weight(t) for t in shared) / math.sqrt(len(w["toks"]) or 1)
            sims.append((s, w))
        sims.sort(key=lambda x: -x[0])
        top = sims[:3]
        avg = sum(s for s, _ in top) / len(top) if top else 0.0
        d_score = (10 if cand else 0) + min(20, round(avg * 22))
        d_score = min(30, d_score)

        # --- 2. EVIDENCE STRENGTH (25) ---
        et, eng = r["evidence_type"], r["engagement"] or 0
        if et == "human_complaint":   e_score = 15 + min(10, round(eng / 300))
        elif et == "curated_request": e_score = 22
        elif et == "trending_product":e_score = 12
        else:                         e_score = 5
        e_score = min(25, e_score)

        # --- 3. SPECIFICITY (20) ---
        s_score = 0
        if any(k in text for k in POPULATION): s_score += 5
        if len(body) > 300: s_score += 5
        if re.search(r"\d", text): s_score += 4
        if re.search(r"\b(i'm|i am|my |how do|how can|struggle|can't|cannot|unable)\b", text): s_score += 4
        if 6 <= len(title.split()) <= 22: s_score += 2
        s_score = min(20, s_score)

        # --- 4. DEMO FEASIBILITY 48H (15) ---
        f_score = 15
        if any(k in text for k in HARDWARE):   f_score -= 6
        if any(k in text for k in REGULATORY): f_score -= 6
        if any(k in text for k in DATASET):    f_score -= 4
        f_score = max(0, f_score)

        # --- 5. IMPACT / BUSINESS CLARITY (10) ---
        i_score = 0
        if any(k in text for k in SOCIAL):   i_score += 5
        if any(k in text for k in BUSINESS): i_score += 5

        total = d_score + e_score + s_score + f_score + i_score
        bd = {
            "domain": dom,
            "domain_pattern": d_score, "evidence": e_score, "specificity": s_score,
            "feasibility_48h": f_score, "impact_business": i_score,
            "corpus_compared": len(cand),
            "matched_winners": [{"name": w["name"], "award": w["award"],
                                 "url": w["url"], "hackathon": w["hack"]} for _, w in top],
        }
        results.append((total, json.dumps(bd, ensure_ascii=False), dom, r["id"]))

    # ---- Simpan ----
    for total, bd, dom, pid in results:
        conn.execute("""UPDATE pain_points SET match_score=?, score_breakdown=?,
                        domain=?, curated=? WHERE id=?""",
                     (total, bd, dom, 1 if total >= 80 else 0, pid))
    conn.commit()

    # ---- Distribusi (untuk kalibrasi threshold) ----
    print("=== DISTRIBUSI SKOR ===")
    buckets = [(90,100),(80,89),(70,79),(60,69),(50,59),(0,49)]
    for lo, hi in buckets:
        n = sum(1 for t,_,_,_ in results if lo <= t <= hi)
        pct = 100*n/len(results)
        print(f"  {lo:>3}-{hi:<3} : {n:>4}  {'#'*int(pct/2)} {pct:.1f}%")

    print("\n=== PER DOMAIN: lolos >=80 ===")
    for d in DOMAIN_THEMES:
        tot = sum(1 for _,_,dd,_ in results if dd == d)
        ok  = sum(1 for t,_,dd,_ in results if dd == d and t >= 80)
        print(f"  {d:<13} {ok:>3}/{tot:<4}")

    print("\n=== TOP 12 (dengan bukti) ===")
    results.sort(key=lambda x: -x[0])
    for total, bd, dom, pid in results[:12]:
        b = json.loads(bd)
        row = conn.execute("SELECT title,source_url,source FROM pain_points WHERE id=?", (pid,)).fetchone()
        print(f"\n  [{total}] ({dom}) {str(row['title'])[:72]}")
        print(f"      bukti   : {row['source_url']}")
        print(f"      rincian : dom={b['domain_pattern']} ev={b['evidence']} spec={b['specificity']} feas={b['feasibility_48h']} impact={b['impact_business']}")
        if b["matched_winners"]:
            mw = b["matched_winners"][0]
            print(f"      pembanding: {mw['name'][:40]} | {str(mw['award'])[:45]}")
            print(f"                  {mw['url']}")
    conn.close()

if __name__ == "__main__":
    main()
