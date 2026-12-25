"""Chấm eval v2. Cần llama-server đang chạy.
python run_eval_v2.py TAG [--split dev|test|all] [--url http://127.0.0.1:8080] [--limit-sec N]
Chạy lại cùng TAG sẽ tiếp tục chỗ dở. Kết quả: out/eval_TAG.json"""
import json,re,sys,os,time,argparse,urllib.request,unicodedata
a=argparse.ArgumentParser();a.add_argument("tag");a.add_argument("--split",default="all");a.add_argument("--url",default="http://127.0.0.1:8080");a.add_argument("--limit-sec",type=float,default=1e9);a.add_argument("--core",action="store_true",help="chấm cả hệ thống slm_core");a.add_argument("--set",default="eval_v2.json");a.add_argument("--system",help="file system prompt");a=a.parse_args()
H=os.path.dirname(os.path.abspath(__file__))
rows=[r for r in json.load(open(H+"/"+a.set)) if a.split in("all",r["split"])]
SYS=[{"role":"system","content":open(a.system).read().strip()}] if a.system else []
def ask(p):
    if a.core:
        import slm_core; slm_core.URL=a.url; r=slm_core.respond(p)
        if r["route"]=="note": return json.dumps({k:r[k] for k in("type","title","time","date_text")},ensure_ascii=False)
        if r["route"]=="chat": return r["answer"]
        if r["route"]=="web": return "<tool_call>"+json.dumps({"name":"search_web","arguments":{"query":r["query"]}},ensure_ascii=False)+"</tool_call>"
        n,k,v=("ask_expert","question",r["question"]) if r["route"]=="expert" else ("search_notes","query",r["query"])
        return "<tool_call>"+json.dumps({"name":n,"arguments":{k:v}},ensure_ascii=False)+"</tool_call>"
    b=json.dumps({"messages":SYS+[{"role":"user","content":p}],"max_tokens":160,"temperature":0,"chat_template_kwargs":{"enable_thinking":False}}).encode()
    m=json.load(urllib.request.urlopen(urllib.request.Request(a.url+"/v1/chat/completions",b,{"Content-Type":"application/json"}),timeout=170))["choices"][0]["message"]
    o=m.get("content") or ""
    for t in m.get("tool_calls") or []: o+="<tool_call>"+json.dumps({"name":t["function"]["name"],"arguments":t["function"]["arguments"]})+"</tool_call>"
    return o.strip()
def route(o):
    """-> note | expert | search | chat | broken"""
    if "<tool_call>" in o:
        m=re.search(r"<tool_call>(.*?)</tool_call>",o,re.S)
        try: return {"ask_expert":"expert","search_notes":"search","search_web":"web"}.get(json.loads(m.group(1))["name"],"broken")
        except Exception: return "broken"
    if o.startswith("{"):
        try: return "note" if json.loads(o).get("type") in("event","reminder","todo") else "broken"
        except Exception: return "broken"
    return "chat"
def nd(x):
    x=re.sub(r"\s+"," ",str(x or "").lower().strip()); x=re.sub(r"^(ngày|vào|trước) ","",x)
    return re.sub(r"^(sáng|trưa|chiều|tối|đêm|sang|trua|chieu|toi) (?=thứ|chủ nhật|mai|nay)","",x)
def nt(x): return None if x in(None,"","null") else re.sub(r"^0(\d:)",r"\1",str(x))
def fields(o,r):
    j=json.loads(o); return (nt(j.get("time"))==r["time"], r["date_text"]=="*" or nd(j.get("date_text"))==nd(r["date_text"]))
os.makedirs(H+"/out",exist_ok=True);fn=f"{H}/out/eval_{a.tag}.json"
done={x["id"]:x["output"] for x in json.load(open(fn))} if os.path.exists(fn) else {}
t0=time.time();res=[]
for r in rows:
    if r["id"] not in done:
        if time.time()-t0>a.limit_sec: break
        done[r["id"]]=ask(r["prompt"])
for r in json.load(open(H+"/"+a.set)):
    if r["id"] in done:
        r["output"]=done[r["id"]];r["got"]=route(r["output"]);r["route_ok"]=r["got"]==r["category"] or r["got"]=="web" and r["category"] in("chat","expert")
        if r["category"]=="note": r["time_ok"],r["date_ok"]=fields(r["output"],r) if r["got"]=="note" else (False,False)
        r["pass"]=r["route_ok"] and (r["category"]!="note" or(r["time_ok"] and r["date_ok"]));res.append(r)
json.dump(res,open(fn,"w"),ensure_ascii=False,indent=1)
left=sum(r["id"] not in done for r in rows)
if left: print("CÒN",left);sys.exit(3)
for sp in("dev","test","final"):
    R=[r for r in res if r["split"]==sp]
    if not R or a.split not in("all",sp): continue
    s=[]
    for c in("note","search","expert","chat"):
        q=[r for r in R if r["category"]==c];s.append(f"{c} {sum(r['pass'] for r in q)}/{len(q)}")
    print(f"[{a.tag}] {sp}: "+" | ".join(s)+f" | TỔNG {sum(r['pass'] for r in R)}/{len(R)} = {100*sum(r['pass'] for r in R)/len(R):.0f}% | vỡ {sum(r['got']=='broken' for r in R)}")
