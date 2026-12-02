"""새로 쓴 문장 검사 — python3 check.py <나온.jsonl> [<일감.json>]
줄마다 {"id","vi","ko"}. 검사: 일감에 있는 id · 낱말(쓰인 곳의 낱말)이 그대로 들어 있음 · 문형 예문이면 그 문형 규칙(_gram_tok 정규식)에 걸림 ·
교재 문장 통째로 없음 · 교재 문장과 낱말 두 개 묶음 겹침 60% 미만 · 한국어 번역이 한글 · 문장 끝 부호."""
import json, re, sys, unicodedata, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import R, N, has_book, near_book
jobs = {j["id"]: j for j in json.loads((R / (sys.argv[2] if len(sys.argv) > 2 else "tools/copyfree/jobs.json")).read_text(encoding="utf-8"))}
TOK = {x["t"]: [re.compile(r, re.I) for r in x.get("re") or []] for x in json.loads((R / "data/_gram_tok.json").read_text(encoding="utf-8"))["items"]}
def has_word(vi, w):
    w = unicodedata.normalize("NFC", w).lower().strip()
    w = re.sub(r"\s*\(.*?\)\s*", " ", w).strip()            # 'đi (xe)' 같은 괄호 풀이
    alts = [a.strip() for a in re.split(r"\s*[/,]\s*", w) if a.strip()]
    v = unicodedata.normalize("NFC", vi).lower()
    return any(re.search(r"(?<!\w)" + re.escape(a).replace(r"\ ", r"\s+").replace("…", ".*").replace(r"\.\.\.", ".*") + r"(?!\w)", v) for a in alts)
bad, n = [], 0
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.strip()
    if not line: continue
    try: o = json.loads(line)
    except Exception: bad.append(("?", "JSON 아님", line[:80])); continue
    n += 1; j = jobs.get(o.get("id"))
    if not j: bad.append((o.get("id"), "없는 id", "")); continue
    vi, ko = (o.get("vi") or "").strip(), (o.get("ko") or "").strip()
    if not vi or not ko: bad.append((j["id"], "빈칸", "")); continue
    if not re.search(r"[.?!…]$", vi): bad.append((j["id"], "끝 부호 없음", vi))
    if not re.search(r"[가-힣]", ko): bad.append((j["id"], "번역이 한글 아님", ko))
    for c in j["ctx"]:
        if c.get("word") and "…" not in c["word"] and "..." not in c["word"] and not has_word(vi, c["word"]): bad.append((j["id"], "낱말 없음: " + c["word"], vi))
        for rx in TOK.get(c.get("gram"), []) [:1]:
            if not any(r.search(vi) for r in TOK[c["gram"]]): bad.append((j["id"], "문형 안 걸림: " + c["gram"], vi)); break
    hb = has_book(vi)
    if hb: bad.append((j["id"], "교재 문장 그대로 들어 있음", hb))
    nb = near_book(vi)
    if nb: bad.append((j["id"], f"교재 문장과 비슷함 {nb[0]:.0%}", nb[1]))
seen = {}
for b in bad: seen.setdefault((b[0], b[1]), b)
for b in seen.values(): print("\t".join(map(str, b)))
print(f"검사 {n}줄 · 걸림 {len(seen)}", file=sys.stderr)
