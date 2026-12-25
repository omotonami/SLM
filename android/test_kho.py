"""Tìm kiếm trong kho: bản JS + Java phải giống bản Python. Dùng: python3 test_kho.py KHO.db"""
import json, math, os, subprocess, sys, tempfile, zlib, struct
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../stage3"); import kb, eval_kb
con = kb.connect(sys.argv[1]); Q = [q for q, _ in eval_kb.Q + eval_kb.Q2] + ["ai phat minh ra bong den", "cầu rồng dài bao nhiêu mét", "la gi", "Sông Hương chảy qua đâu?"]
T = json.loads(subprocess.run(["node", "-e", "const C=require(process.argv[1]+'/assets/core.js');console.log(JSON.stringify(JSON.parse(process.argv[2]).map(C.terms)))", H, json.dumps(Q)], capture_output=True, text=True, check=True).stdout)
assert T == [kb.terms(q) for q in Q], "terms khác nhau"
N = con.execute("SELECT v FROM meta WHERE k='n'").fetchone()[0]; W = tempfile.mkdtemp()
open(W + "/T.java", "w").write('package vn.slm; import java.io.*; public class T { public static void main(String[] a) throws Exception { DataInputStream d = new DataInputStream(new BufferedInputStream(System.in)); int n = d.readInt(), q = d.readInt(); while (q-- > 0) { Rank r = new Rank(n); int t = d.readInt(); while (t-- > 0) { double f = d.readDouble(); byte[] b = new byte[d.readInt()]; d.readFully(b); r.add(b, f); } StringBuilder s = new StringBuilder(); for (int x : r.top(120)) s.append(x).append(" "); System.out.println(s); } } }')
subprocess.run(["javac", "-d", W, H + "/src/vn/slm/Rank.java", W + "/T.java"], check=True, stderr=subprocess.DEVNULL); buf = struct.pack(">ii", N, len(Q))
for ts in T:
    R = [r for r in (con.execute("SELECT df,p FROM term WHERE t=?", (t,)).fetchone() for t in ts) if r]
    buf += struct.pack(">i", len(R)) + b"".join(struct.pack(">di", math.log(1 + N / df), len(p)) + p for df, p in R)
J = [list(map(int, l.split())) for l in subprocess.run(["java", "-cp", W, "vn.slm.T"], input=buf, capture_output=True, check=True).stdout.decode().splitlines()]
assert J == [kb.candidates(q, con, 120) for q in Q], "Java khác Python"
D = [[dict(id=i, title=t, part=p, links=l, body=zlib.decompress(b).decode()) for i in ids for t, p, l, b in con.execute("SELECT title,part,links,body FROM doc WHERE id=?", (i,))] for ids in J]
I = []
for q in Q: w = {}; kb.candidates(q, con, 1, w); I.append(w)
js = json.loads(subprocess.run(["node", "-e", "const C=require(process.argv[1]+'/assets/core.js');let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const[Q,D,I]=JSON.parse(s);console.log(JSON.stringify(Q.map((q,i)=>C.rank(q,{idf:I[i],docs:D[i]},3,600))))})", H], input=json.dumps([Q, D, I]), capture_output=True, text=True, check=True).stdout)
py = [kb.search(q, con, 3, 600) for q in Q]
bad = [q for q, a, b in zip(Q, js, py) if [(x["title"], x["text"]) for x in a] != [(x["title"], x["text"]) for x in b]]
print(f"Kho: {len(Q)-len(bad)}/{len(Q)} câu giống nhau", bad[:5]); sys.exit(bool(bad))
