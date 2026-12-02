"""2차 일감(jobs2.json) 검사 — python3 check2.py <나온.jsonl>. 줄마다 {"id","new","ko"}.
문장(kind=sentence·list-item): 쓰인 곳 낱말이 들어 있음·한글 번역. 모두: 교재 문장 통째로 없음·문장마다 교재와 비슷함 60% 미만."""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import R, N, has_book, near_book
from check import has_word
J = {j["id"]: j for j in json.loads((R / "tools/copyfree/jobs2.json").read_text(encoding="utf-8"))}
bad = []; n = 0; seen = set()
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    o = json.loads(line); j = J.get(o.get("id")); n += 1
    if not j: bad.append((o.get("id"), "없는 id")); continue
    seen.add(j["id"]); t = o.get("new", "")
    if not t: bad.append((j["id"], "빈칸")); continue
    if j["kind"] in ("sentence", "list-item"):
        if not re.search(r"[가-힣]", o.get("ko", "")) and j["kind"] == "sentence": bad.append((j["id"], "번역 없음"))
        for c in j["ctx"]:
            if c.get("word") and not has_word(t, c["word"]): bad.append((j["id"], "낱말 없음: " + c["word"]))
    h = has_book(t)
    if h: bad.append((j["id"], "교재 문장 그대로: " + h))
    for p in re.split(r"(?<=[.?!])\s+|[\"“”()<>]|—", re.sub(r"<[^>]+>", "", t)):
        if len(N(p).split()) >= 5 and not re.search(r"[가-힣]", p):
            nb = near_book(p)
            if nb: bad.append((j["id"], f"비슷함 {nb[0]:.0%}: {p[:60]} ≈ {nb[1][:60]}"))
for b in bad: print("\t".join(b))
print(f"검사 {n}줄 · 빠짐 {len(set(J) - seen)} · 걸림 {len(bad)}", file=sys.stderr)
