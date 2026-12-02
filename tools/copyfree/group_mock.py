"""모의고사 일감을 묶음으로 — 같은 글(text)·같은 들은 말(audio)·같은 보기 목록(opts 5개 이상)을 쓰는 문항은 같이 다시 써야 서로 맞는다.
교재 문장이 없는 문항이라도 같은 묶음이면 넣는다. 나가는 것: tools/copyfree/mock_in/m<n>.json"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import R
J = json.loads((R / "tools/copyfree/mock_jobs.json").read_text(encoding="utf-8"))
groups = []
for f in sorted({o["file"] for o in J}):
    q = json.loads((R / f).read_text(encoding="utf-8"))["q"]
    hit = {o["idx"] for o in J if o["file"] == f}
    par = list(range(len(q)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    keyof = {}
    for i, it in enumerate(q):
        ks = []
        if it.get("text"): ks.append(("t", it["text"]))
        if it.get("audio") and it.get("k") != "pick": ks.append(("a", it["audio"]))
        if isinstance(it.get("opts"), list) and len(it["opts"]) >= 5 and it.get("k") != "pick": ks.append(("o", json.dumps(it["opts"], ensure_ascii=False)))
        for k in ks:
            if k in keyof: par[find(i)] = find(keyof[k])
            else: keyof[k] = i
    comp = {}
    for i in range(len(q)): comp.setdefault(find(i), []).append(i)
    for c in comp.values():
        if hit & set(c): groups.append({"id": f"{pathlib.Path(f).stem}@{c[0]}", "file": f, "items": [{"idx": i, "item": q[i]} for i in c]})
n = 4; per = [[] for _ in range(n)]; size = [0] * n
for g in sorted(groups, key=lambda g: -len(g["items"])):
    k = size.index(min(size)); per[k].append(g); size[k] += len(g["items"])
(R / "tools/copyfree/mock_in").mkdir(exist_ok=True)
for k in range(n):
    (R / f"tools/copyfree/mock_in/m{k}.json").write_text(json.dumps(sorted(per[k], key=lambda g: g["id"]), ensure_ascii=False, indent=0), encoding="utf-8")
print("묶음", len(groups), "문항", sum(size), size)
