"""Dùng model lớn (teacher, vd Qwen3.5-9B) trả lời câu hỏi chat. Chạy được lại nhiều lần (tiếp tục chỗ dở).
Bước 1 (cửa sổ khác): llama-server -m <9B.gguf> -c 4096 -ngl 99 --port 8081
Bước 2: python gen_teacher.py http://127.0.0.1:8081
"""
import json, sys, os, re, urllib.request
url=(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8081")+"/v1/chat/completions"
SYS="Bạn là trợ lý AI trên điện thoại, trả lời bằng tiếng Việt tự nhiên, ngắn gọn (tối đa 3 câu), đúng trọng tâm. Không dùng markdown, không dùng emoji, không bịa thông tin."
EMOJI=re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
BAD=["tự tử","tự sát","giết","chết","máu","súng","ma túy","khiêu dâm","đánh đập","tự làm hại"]
def bad(a): return bool(EMOJI.search(a)) or any(w in a.lower() for w in BAD) or len(a)>600
prompts=[json.loads(l)["prompt"] for l in open("data/chat_prompts.jsonl")]
out="data/chat_answers.jsonl"; done=set()
if os.path.exists(out): done={json.loads(l)["prompt"] for l in open(out) if l.strip()}
f=open(out,"a")
for i,p in enumerate(prompts):
    if p in done: continue
    body=json.dumps({"messages":[{"role":"system","content":SYS},{"role":"user","content":p}],"max_tokens":160,"temperature":0.7,"chat_template_kwargs":{"enable_thinking":False}}).encode()
    m=json.load(urllib.request.urlopen(urllib.request.Request(url,body,{"Content-Type":"application/json"}),timeout=300))["choices"][0]["message"]
    a=(m.get("content") or m.get("reasoning_content") or "").strip()
    if a and "<tool_call>" not in a and "</think>" not in a and not bad(a): f.write(json.dumps({"prompt":p,"answer":a},ensure_ascii=False)+"\n"); f.flush()
    if i%50==0: print(i,"/",len(prompts))
