# Chấm điểm: cần llama-server đang chạy (có hoặc không --lora). Dùng: python run_eval.py [http://127.0.0.1:8080] [tên_lần_chạy]
import json, re, sys, urllib.request
url=(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8080")+"/v1/chat/completions"
tag=sys.argv[2] if len(sys.argv)>2 else "run"
rows=json.load(open("eval_set.json"))
def ask(p):
    body=json.dumps({"messages":[{"role":"user","content":p}],"max_tokens":200,"temperature":0,"chat_template_kwargs":{"enable_thinking":False}}).encode()
    r=urllib.request.urlopen(urllib.request.Request(url,body,{"Content-Type":"application/json"}),timeout=120)
    m=json.load(r)["choices"][0]["message"]; return m["content"] or m.get("reasoning_content","")
def tool_of(o):
    m=re.search(r"<tool_call>(.*?)</tool_call>",o,re.S)
    if not m: return "none"
    try: return json.loads(m.group(1)).get("name","bad")
    except Exception: return "bad"
def json_ok(o,exp):
    try:
        j=json.loads(o.strip()); norm=lambda x: str(x).replace("ngày ","").strip().lower(); return all(norm(j.get(k))==norm(v) for k,v in exp.items())
    except Exception: return False
res={}
for r in rows:
    o=ask(r["prompt"]); t=tool_of(o)
    ok = json_ok(o,r["expect_json"]) if r["category"]=="note" else (t==r["expect_tool"])
    res.setdefault(r["category"],[]).append(ok); r["output"]=o; r["pass"]=ok
json.dump(rows,open(f"eval_out_{tag}.json","w"),ensure_ascii=False,indent=1)
print("== Kết quả",tag,"==")
for c,v in res.items(): print(f"{c:8s} {sum(v)}/{len(v)} = {100*sum(v)/len(v):.0f}%")
miss=1-sum(res["expert"])/len(res["expert"])
nc=[r for r in rows if r["category"] in ("note","chat")]
over=sum(tool_of(r["output"])!="none" for r in nc)/len(nc)
print(f"Bỏ sót ask_expert: {100*miss:.0f}% (ngưỡng <10%)  |  Gọi tool thừa: {100*over:.0f}% (ngưỡng <20%)  |  JSON note đúng: {100*sum(res['note'])/len(res['note']):.0f}% (ngưỡng >=98%)")
