# Sinh 500 mẫu SFT giả lập (note JSON + chat + tool-call/no-call) để thử pipeline, KHÔNG dùng cho bản thật.
import json, random
random.seed(1)
names=["Nam","Lan","Hùng","Mai","Tú"]; things=["báo giá","hợp đồng","demo","đào tạo","review code"]
def note():
    n,t,h=random.choice(names),random.choice(things),random.randint(7,18)
    d=random.choice(["mai","thứ Sáu","tuần sau"])
    u=f"Ghi chú: họp {h}h {d} với anh {n} về {t}"
    a=json.dumps({"type":"event","title":f"Họp với {n} về {t}","time":f"{h}:00","date_text":d},ensure_ascii=False)
    return u,a
def expert():
    u=random.choice(["Soạn điều khoản phạt vi phạm hợp đồng theo luật Việt Nam","Giải thích chi tiết thuế TNCN khi bán chứng khoán"])
    return u,'<tool_call>{"name":"ask_expert","arguments":{"question":"%s"}}</tool_call>'%u
def chat():
    return random.choice([("Chào bạn","Chào bạn! Mình giúp gì được cho bạn?"),("Nhắc mình uống nước nhé","Được rồi, mình sẽ nhắc bạn uống nước.")])
rows=[]
for _ in range(500):
    u,a=random.choices([note(),expert(),chat()],weights=[5,2,3])[0]
    rows.append({"messages":[{"role":"user","content":u},{"role":"assistant","content":a}]})
random.shuffle(rows)
import os; os.makedirs("data",exist_ok=True)
for name,sl in [("train",rows[:450]),("valid",rows[450:475]),("test",rows[475:])]:
    open(f"data/{name}.jsonl","w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in sl))
print("ok")
