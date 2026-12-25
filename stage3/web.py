"""Tra Wikipedia trực tuyến (API chính thức, không cần khóa). Dùng để so với kho offline."""
import json, urllib.parse, urllib.request
import kb
UA = {"User-Agent": "SLM-Viet/0.6 (https://github.com/omotonami/SLM)"}
def wiki(q, n=5):
    kw = [w for w in kb.tok(q) if w not in kb.STOP]; seen, out = set(), []
    for s in (q, " ".join(kw), " OR ".join(kw)):
        u = "https://vi.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", formatversion=2, generator="search", gsrsearch=s, gsrlimit=n, prop="extracts", exintro=1, explaintext=1, exlimit=n))
        P = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15)).get("query", {}).get("pages", [])
        for p in sorted(P, key=lambda p: p["index"]):
            if p["title"] not in seen and p.get("extract"): seen.add(p["title"]); out.append(p)
        if len(out) >= n: break
    return out[:8]
def search(q, k=3, n=700):
    return kb.rank(q, [(i, p["title"], 0, 0, p["extract"][:4000]) for i, p in enumerate(wiki(q))], {}, k, n)
