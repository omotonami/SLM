"""Ghép dữ liệu programmatic + chat (đã có đáp án từ teacher) rồi chia train/valid/test cho mlx_lm. Chạy: python build_dataset.py"""
import json, random
random.seed(1)
rows=[json.loads(l) for l in open("data/programmatic.jsonl")]
chat=[json.loads(l) for l in open("data/chat_answers.jsonl")]
rows+=[{"messages":[{"role":"user","content":c["prompt"]},{"role":"assistant","content":c["answer"]}]} for c in chat]
random.shuffle(rows)
nv=max(100,int(len(rows)*.02))
for name,sl in [("train",rows[2*nv:]),("valid",rows[:nv]),("test",rows[nv:2*nv])]:
    open(f"data/{name}.jsonl","w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in sl))
print("tổng",len(rows),"| chat từ teacher:",len(chat),"| train",len(rows)-2*nv,"valid",nv,"test",nv)
