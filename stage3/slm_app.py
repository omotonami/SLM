"""App SLM tiếng Việt, chạy hoàn toàn trên máy. python3 slm_app.py  ->  http://127.0.0.1:7860
Ghi chú lưu ở ghi_chu.json. Chỉ mở cho chính máy này (127.0.0.1)."""
import json, os, re, subprocess, sys, threading, time, urllib.request, datetime, webbrowser, atexit, shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import slm_core, vn_time, kb
H = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(H, "..", "stage1", "models")
BASE = os.environ.get("SLM_MODEL", os.path.join(M, "qwen35_2b", "Qwen3.5-2B-Q4_K_M.gguf"))
EXP = os.environ.get("SLM_EXPERT", os.path.join(M, "qwen35_9b", "Qwen3.5-9B-Q4_K_M.gguf"))
DB = os.environ.get("SLM_NOTES", os.path.join(H, "ghi_chu.json")); PORT = int(os.environ.get("SLM_PORT", 7860))
BIN = shutil.which("llama-server") or "/opt/homebrew/bin/llama-server"
KB = kb.connect() if kb.ready() else None
procs, lock, history = {}, threading.Lock(), []

def server(name, model, port, ctx, np=1):
    """Bật llama-server nếu chưa chạy, đợi nạp xong model."""
    if not os.path.exists(model): raise RuntimeError("Không thấy file model: " + os.path.abspath(model))
    if name not in procs or procs[name].poll() is not None:
        log = open(os.path.join(H, f"log_{name}.txt"), "w")
        procs[name] = subprocess.Popen([BIN, "-m", model, "-c", str(ctx), "-np", str(np), "-ngl", "99", "--port", str(port),
                                        "--cache-ram", "0", "--ctx-checkpoints", "4"], stdout=log, stderr=log)
    for _ in range(240):
        if procs[name].poll() is not None: raise RuntimeError(f"llama-server tắt đột ngột, xem log_{name}.txt")
        try:
            if json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2)).get("status") == "ok": return f"http://127.0.0.1:{port}"
        except OSError: pass
        time.sleep(.5)
    raise RuntimeError("Nạp model quá lâu")

def stop(name=None):
    for n in [name] if name else list(procs):
        p = procs.pop(n, None)
        if p and p.poll() is None: p.terminate()
atexit.register(stop)

def load():
    return json.load(open(DB, encoding="utf-8")) if os.path.exists(DB) else []
def save(n):
    with open(DB + ".tmp", "w", encoding="utf-8") as f: json.dump(n, f, ensure_ascii=False, indent=1)
    os.replace(DB + ".tmp", DB)

STOP = set("minh tao tui toi em anh chi ban la gi nao dau may bao nhieu co khong chua nhi ay ve cua cho voi cai so ghi chu note tim xem lai luc giup gium dum da duoc thi ma o trong hom luu lich hen viec con phai lam nhung cac may gio khi ai ngay nay mai thu tuan thang sau toi truoc sang trua chieu nhac dat het di roi vay check coi mo hoi bua".split())
def words(s): return [w for w in re.findall(r"\w+", vn_time.strip(s).lower())]
def search(text, notes, today):
    """Tìm theo ngày + từ khóa (không phân biệt dấu). Dùng câu gốc nên không phụ thuộc model đoán từ khóa."""
    low = vn_time.strip(text).lower(); d = vn_time.parse(text, today)["date"]; rng = None
    yesterday = str(today - datetime.timedelta(1))
    if re.search(r"tuan (nay|sau|toi)|cuoi tuan", low) and not d:
        a = today - datetime.timedelta(today.weekday()) + datetime.timedelta(7 if re.search("tuan (sau|toi)", low) else 0)
        rng = (str(a + datetime.timedelta(5 if "cuoi tuan" in low else 0)), str(a + datetime.timedelta(6)))
    elif "thang nay" in low: rng = (str(today.replace(day=1)), str(today)[:8] + "31")
    kw = [w for w in words(text) if w not in STOP and len(w) > 1]
    if d or rng: kw = [w for w in kw if w not in ("hai", "ba", "tu", "nam", "sau", "bay", "nhat", "chu", "cuoi")]
    out = []
    for n in notes:
        if n.get("done") and "xong" not in low: continue
        if d and n.get("date") != d: continue
        if rng and not (n.get("date") and rng[0] <= n["date"] <= rng[1]): continue
        if "hom qua" in low and n["created"][:10] != yesterday: continue
        nw = set(words(n["raw"] + " " + n["title"])); s = sum(w in nw for w in kw)
        if kw and not s: continue
        out.append((s, n))
    if kw and out:
        top = max(s for s, _ in out); out = [x for x in out if x[0] >= max(1, top * .6)]
    out.sort(key=lambda x: (-x[0], x[1].get("date") or "9", (x[1].get("time") or "99:99").zfill(5)))
    return [n for _, n in out][:12]

def handle(text):
    today = datetime.date.today()
    with lock:
        r = slm_core.respond(text, history, today, slot=0); notes = load()
        # Câu ngắn bị đẩy lên chuyên gia nhưng khớp trọn từ khóa với ghi chú đã lưu -> trả ghi chú
        if r["route"] == "expert" and len(text) < 70:
            kw = {w for w in words(text) if w not in STOP and len(w) > 1}
            hit = [n for n in search(text, notes, today) if len(kw) >= 2 and kw <= set(words(n["raw"]))]
            if hit: r = {"route": "search", "query": text, "results": hit}
        # Câu hỏi kiến thức: đọc kho offline rồi mới trả lời; không có nguồn thì nói rõ
        if r["route"] in ("chat", "expert") and kb.is_fact(text):
            a, src = kb.answer(text, kb.search(text, KB), slot=1) if KB else (None, [])
            if a: r = {"route": "chat", "answer": a, "sources": src}
            elif r["route"] == "chat": r["unsourced"] = True
        if r["route"] == "note":
            if r["time"] and not r["date"] and not r["date_text"]:      # có giờ mà không nói ngày: hôm nay, hoặc mai nếu đã qua
                h, m = map(int, r["time"].split(":")); r["date"] = str(today + datetime.timedelta((h, m) <= (datetime.datetime.now().hour, datetime.datetime.now().minute)))
            n = {"id": max([x["id"] for x in notes], default=0) + 1, "created": datetime.datetime.now().isoformat(timespec="seconds"), "done": False,
                 **{k: r[k] for k in ("type", "title", "time", "date_text", "date", "raw")}}
            notes.append(n); save(notes); r["note"] = n
        elif r["route"] == "search": r["results"] = search(text, notes, today)
        elif r["route"] == "chat":
            history.append((text, r["answer"])); del history[:-3]
        elif not os.path.exists(EXP): r["missing"] = True
    return r

def expert(q):
    with lock:
        url = server("chuyen_gia", EXP, 8091, 2048)
        msg = [{"role": "system", "content": "Bạn là chuyên gia. Trả lời bằng tiếng Việt, chính xác, có cấu trúc, nêu rõ chỗ không chắc chắn. Không bịa số liệu hay điều luật."}, {"role": "user", "content": q}]
        try: return slm_core.complete(msg, url, 1300, .3, 600)
        finally: stop("chuyen_gia")          # trả lại RAM ngay

class W(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, b, t="application/json; charset=utf-8", c=200):
        b = b if isinstance(b, bytes) else json.dumps(b, ensure_ascii=False).encode()
        self.send_response(c); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def ok(self):  # chặn trang web khác gọi lén vào app
        return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost") and self.headers.get("Origin", f"http://127.0.0.1:{PORT}") in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}")
    def do_GET(self):
        if not self.ok(): return self.out({"error": "từ chối"}, c=403)
        if self.path == "/notes": return self.out(load())
        if self.path == "/": return self.out(open(os.path.join(H, "app.html"), "rb").read(), "text/html; charset=utf-8")
        self.out({"error": "không có"}, c=404)
    def do_POST(self):
        if not self.ok() or "json" not in self.headers.get("Content-Type", ""): return self.out({"error": "từ chối"}, c=403)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if self.path == "/chat": return self.out(handle(str(d["text"]).strip()[:4000]))
            if self.path == "/expert": return self.out({"answer": expert(str(d["text"])[:4000])})
            if self.path in ("/done", "/delete"):
                with lock:
                    n = load()
                    if self.path == "/delete": n = [x for x in n if x["id"] != d["id"]]
                    else:
                        for x in n:
                            if x["id"] == d["id"]: x["done"] = not x["done"]
                    save(n)
                return self.out(n)
            self.out({"error": "không có"}, c=404)
        except Exception as e: self.out({"error": str(e)}, c=500)

if __name__ == "__main__":
    print("Đang nạp SLM...", flush=True)
    try: slm_core.URL = os.environ.get("SLM_URL") or server("slm", BASE, 8090, 8192, 2)
    except Exception as e: sys.exit(f"LỖI: {e}")
    if not os.environ.get("SLM_URL"):
        try: slm_core.respond("chào", slot=0)            # làm nóng cache system prompt
        except Exception as e: sys.exit(f"LỖI: {e}")
    u = f"http://127.0.0.1:{PORT}"; print("Sẵn sàng:", u, "(Ctrl+C để tắt)", flush=True)
    if not os.environ.get("SLM_URL"): webbrowser.open(u)
    try: ThreadingHTTPServer(("127.0.0.1", PORT), W).serve_forever()
    except KeyboardInterrupt: print("\nĐã tắt.")
