"""다시 쓴 모의고사 묶음 검사 — python3 check_mock.py <나온.jsonl> <일감.json>
줄마다 {"id": 묶음 id, "items": [{"idx", "item"}, …]} — 일감의 묶음과 같은 문항(idx)을 모두 담아야 한다.
검사: 문항 꼴(k·sec·열쇠) 그대로 · 답 번호가 보기 안 · 그림 보기(pick)의 그림·낱말 그대로 · 낱말 배열 조각 = 문장 · 빈칸(____)과 답이 들은 말 안에 ·
고치기 문항(dung/fix) 짝 · 같은 묶음의 글/들은 말/보기 목록 같음 · 교재 문장 없음 · 교재 문장과 비슷함 60% 미만 · 풀이(exp)에 한글."""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import R, N, has_book, near_book
src = {g["id"]: g for g in json.loads(open(sys.argv[2], encoding="utf-8").read())}
bad = []; n = 0
def strs(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strs(v)
    elif isinstance(o, list):
        for v in o: yield from strs(v)
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip(): continue
    try: g = json.loads(line)
    except Exception: bad.append(("?", "JSON 아님", line[:60])); continue
    s = src.get(g.get("id"))
    if not s: bad.append((g.get("id"), "없는 묶음", "")); continue
    n += 1
    old = {x["idx"]: x["item"] for x in s["items"]}; new = {x.get("idx"): x.get("item") for x in g.get("items", [])}
    if set(old) != set(new): bad.append((g["id"], "문항 번호가 다름", f"{sorted(old)} → {sorted(new)}")); continue
    shared = {}
    for i, it in new.items():
        o = old[i]; tag = f"{g['id']}#{i}"
        if not isinstance(it, dict): bad.append((tag, "문항이 객체 아님", "")); continue
        if it.get("k") != o.get("k") or it.get("sec") != o.get("sec"): bad.append((tag, "k/sec 바뀜", ""))
        miss = set(o) - set(it) - {"alts"}
        if miss: bad.append((tag, "빠진 열쇠", ",".join(sorted(miss))))
        if "opts" in o:
            if not isinstance(it.get("opts"), list) or len(it["opts"]) != len(o["opts"]): bad.append((tag, "보기 수 바뀜", ""))
        if "ans" in o and type(it.get("ans")) != type(o["ans"]): bad.append((tag, "답 꼴 바뀜", ""))
        if isinstance(it.get("ans"), int) and not isinstance(it.get("ans"), bool) and isinstance(it.get("opts"), list) and not (0 <= it["ans"] < len(it["opts"])): bad.append((tag, "답 번호가 보기 밖", ""))
        if o.get("k") == "pick":
            if it.get("opts") != o.get("opts") or it.get("words") != o.get("words"): bad.append((tag, "그림 보기·낱말은 그대로 둬야 함", ""))
        if o.get("k") == "puzzle":
            a = sorted(N(" ".join(it.get("tiles", []))).split()); b = sorted(N(it.get("vi", "")).split())
            if a != b: bad.append((tag, "조각을 이으면 문장과 다름", it.get("vi", "")))
        if o.get("k") == "type" and "audio" in o:
            if "____" not in it.get("prompt", ""): bad.append((tag, "빈칸 ____ 없음", it.get("prompt", "")))
            if not any(N(a) and N(a) in N(it.get("audio", "")) for a in it.get("acc", [])): bad.append((tag, "답이 들은 말에 없음", ""))
        if "dung" in o:
            if bool(it.get("dung")) != bool(o["dung"]): bad.append((tag, "dung 표시 바뀜", ""))
            if it.get("fix") not in it.get("acc", []): bad.append((tag, "fix 가 acc 에 없음", ""))
            # dung 은 'Đúng' 단추를 보이라는 표시일 뿐(모든 고치기 문항에 붙음) — 맞는 문장/틀린 문장 여부는 원래 문항(prompt=fix?)을 따른다
            if (N(o.get("prompt", "")) == N(o.get("fix", ""))) != (N(it.get("prompt", "")) == N(it.get("fix", ""))): bad.append((tag, "원래 맞는/틀린 문장이었는데 바뀜", it.get("prompt", "")))
        if "exp" in o and not re.search(r"[가-힣]", it.get("exp", "")): bad.append((tag, "풀이에 한글 없음", ""))
        for key in ("text", "audio"):
            if it.get(key) and o.get(key) and o.get(key) in [old[j].get(key) for j in old if j != i]:
                shared.setdefault((key, o[key]), set()).add(it[key])
        if isinstance(o.get("opts"), list) and len(o["opts"]) >= 5 and o.get("k") != "pick":
            shared.setdefault(("opts", json.dumps(o["opts"], ensure_ascii=False)), set()).add(json.dumps(it.get("opts"), ensure_ascii=False))
        gram_strs = set(strs(it.get("gram"))) if it.get("k") == "free" else set()   # 그림 쓰기 채점용 짧은 말(받아 주는 꼴) — 통째 교재 문장만 막고 비슷함은 안 본다
        for t in strs(it):
            hb = has_book(t)
            if hb: bad.append((tag, "교재 문장 그대로", hb)); continue
            for p in re.split(r"(?<=[.?!])\s+|\n", t):
                if t not in gram_strs and len(N(p).split()) >= 5 and not re.search(r"[가-힣]", p):
                    nb = near_book(p)
                    if nb: bad.append((tag, f"교재 문장과 비슷함 {nb[0]:.0%}", p[:80] + " ≈ " + nb[1][:80]))
    for k, v in shared.items():
        if len(v) > 1: bad.append((g["id"], f"같이 쓰는 {k[0]} 이 문항마다 다름", ""))
for b in bad: print("\t".join(map(str, b)))
print(f"묶음 {n} · 걸림 {len(bad)}", file=sys.stderr)
