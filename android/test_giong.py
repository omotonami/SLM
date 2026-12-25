"""Bản JS phải cho kết quả giống hệt bản Python."""
import json, subprocess, sys, datetime, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../stage3")
import slm_core as c, kb, eval_kb, slm_app, vn_time
T = datetime.date(2026, 12, 25)
P = [r["prompt"] for f in ("eval_v2", "eval_final") for r in json.load(open(f"{H}/../stage3/{f}.json"))] + [q for q, _ in eval_kb.Q]
P += [json.loads(l)["messages"][0]["content"] for l in open(H + "/../stage2/data/train.jsonl")][:3000]
P += ["gặp Mai lúc 10h", "12h đêm nay xem bóng đá", "11 giờ đêm thứ bảy", "30/2 họp", "29/2 họp", "31 tháng 12 tiệc 🎉 8h tối", "nhớ 😀 mai 7h kém 5 chạy", "CN tuần sau 9:05 lễ", "note", "", "Thứ 2 tới 7g30 tối họp", "tuần này tao bận gì", "tháng này có gì", "hôm qua mình note gì"]
O = ['<tool_call>{"name":"search_notes","arguments":{"query":"x y"}}', '<tool_call>{"name":"ask_expert"', '<tool_call>{"name":"search_web","arguments":{"query":"x y"}}', '{"type":"event","title":"x"}', '"Chào **bạn**"']
notes = [{**{k: v for k, v in c.note(p, T).items() if k != "route"}, "id": i, "done": i % 5 == 0, "created": f"2026-12-2{i%6}T10:00:00"} for i, p in enumerate(P[:12] + P[144:164])]
py = [[c.interpret(p, o, T) for o in O] + [kb.is_fact(p), [n["id"] for n in slm_app.search(p, notes, T)] if p else []] for p in P]
js = subprocess.run(["node", "-e", """
const C=require(process.argv[1]+'/assets/core.js');let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const{P,O,notes}=JSON.parse(s),T=new Date(2026,11,25);
console.log(JSON.stringify(P.map(p=>[...O.map(o=>C.interpret(p,o,T)),C.isFact(p),p?C.search(p,notes,T).map(n=>n.id):[]])))})""", H], input=json.dumps({"P": P, "O": O, "notes": notes}), capture_output=True, text=True)
if js.returncode: sys.exit(js.stderr[:1500])
js = json.loads(js.stdout); bad = [(p, a, b) for p, a, b in zip(P, py, js) if a != b]
for p, a, b in bad[:6]:
    for x, y in zip(a, b):
        if x != y: print(repr(p), "\n PY", x, "\n JS", y)
print(f"{len(P)-len(bad)}/{len(P)} câu giống nhau"); sys.exit(bool(bad))
