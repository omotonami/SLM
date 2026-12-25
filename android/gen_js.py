"""Xuất biểu thức chính quy + prompt từ bản Python (stage3) sang JS, để hai bản luôn cùng một luật."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stage3"))
import vn_time as v, slm_core as c, kb, slm_app
def js(p):
    p = p.replace("(?P<", "(?<")
    out, i, cls = "", 0, False
    while i < len(p):                       # \w của Python hiểu tiếng Việt, của JS thì không
        if p[i] == "\\":
            t = p[i:i+2]; i += 2
            out += ({"\\w": r"\p{L}\p{N}_"} if cls else {"\\w": r"[\p{L}\p{N}_]", "\\-": "-"}).get(t, t); continue
        if p[i] == "[": cls = True
        elif p[i] == "]": cls = False
        out += p[i]; i += 1
    return out
P = {"DATE": rf"(?<!\w){v.DATE}", "TIME": v.TIME, "PART0": rf"^{v.PART}", "PARTZ": rf"({v.PART})\s(?:lúc\s)?\x00",
     "Q": c.Q, "LEAD": c.LEAD, "KEEP": c.KEEP, "FACT": rf"(?:{kb.FACT})", "NOT": rf"(?<!\w)(?:{kb.NOT})"}
D = {"rx": {k: [js(p), js(v.strip(p))] for k, p in P.items()}, "system": c.SYSTEM, "shots": c.SHOTS, "stop": sorted(slm_app.STOP), "kbstop": sorted(kb.STOP), "kbsys": kb.SYS, "tone": kb._T}
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "data.js"), "w").write("globalThis.D0=" + json.dumps(D, ensure_ascii=False) + ";\nif(typeof module!='undefined')module.exports=globalThis.D0;\n")
