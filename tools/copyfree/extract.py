"""앱 자료(모의고사 밖)에서 교재 문장을 모아 새로 쓸 일감으로 — 문장마다 쓰인 곳(어느 낱말의 예문·어느 문형의 예문·시험 문장)을 붙인다.
나가는 것: tools/copyfree/jobs.json (교재 문장이 들어 있어 공개 안 됨 — make_commit 이 거른다)"""
import json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import R, N, book_set, APP_DATA
BK = book_set()
SENSES = json.loads((R / "data/_senses.json").read_text(encoding="utf-8"))
jobs = {}
def add(vi, ko, ctx):
    k = N(vi); j = jobs.setdefault(k, {"vi": vi, "ko": ko or "", "ctx": []})
    if ko and not j["ko"]: j["ko"] = ko
    if ctx not in j["ctx"]: j["ctx"].append(ctx)
def walk(o, anc, f):
    if isinstance(o, dict):
        for key, v in o.items():
            if isinstance(v, str) and key in ("vi", "snd") and N(v) in BK:
                ctx = {"file": f.split("/")[-1]}
                w = next((a for a in reversed(anc) if isinstance(a, dict) and isinstance(a.get("vi"), str) and isinstance(a.get("ko"), str) and a is not o), None)
                if w and N(w["vi"]) != N(v): ctx["word"] = w["vi"]; ctx["word_ko"] = w["ko"]
                g = next((a for a in reversed(anc) if isinstance(a, dict) and "t" in a and "k" in a and "b" in a), None)
                if g: ctx["gram"] = g["t"]
                if "dir" in o and "gram" in o: ctx["test"] = True                       # 단어 시험 문장
                if "dir" in o and "gram" not in o and "no" in o: ctx["test"] = True
                add(v, o.get("ko") if isinstance(o.get("ko"), str) else "", ctx)
            else: walk(v, anc + [o], f)
    elif isinstance(o, list):
        for v in o: walk(v, anc + [o], f)
for f in APP_DATA:
    j = json.loads((R / f).read_text(encoding="utf-8"))
    if f.endswith("_sense_ex.json"):
        for w, senses in j.items():
            for si, exs in enumerate(senses or []):
                for p in exs or []:
                    if N(p[0]) in BK:
                        sl = SENSES.get(w) or []
                        add(p[0], p[1], {"file": "_sense_ex.json", "word": w, "word_ko": sl[si] if si < len(sl) else ""})
        continue
    if f.endswith("_dict_ex.json"):
        for w, exs in j.items():
            for p in exs:
                if N(p[0]) in BK: add(p[0], p[1] if len(p) > 1 else "", {"file": "_dict_ex.json", "word": w})
        continue
    walk(j, [], f)
out = [dict(id=f"c{i:04d}", **v) for i, v in enumerate(sorted(jobs.values(), key=lambda x: x["vi"]))]
(R / "tools/copyfree/jobs.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
from collections import Counter
print(len(out), Counter(c["file"] for j in out for c in j["ctx"]))
print("낱말 없는 것", sum(1 for j in out if not any("word" in c or "gram" in c or "test" in c for c in j["ctx"])))
