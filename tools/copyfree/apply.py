"""새로 쓴 문장(out/*.jsonl)을 앱 자료와 만드는 재료에 넣는다 — python3 apply.py [--dry]
- data/*.json(모의고사·소리 색인·realbook 밖): 'vi'·'snd' 글이 교재 문장이면 새 문장으로, 옆 'ko' 도 새 번역으로, 'kr'·'krs'·'kr_read' 는 vi_kr 로 다시.
  출처 표시(ex_src·src)는 claude_new, 교재 자리(where·ex_pool) 지움, 시험 문장의 다른 정답(alt)은 비움.
  [vi, ko] 짝 목록(_sense_ex·_dict_ex)도 같게. _ex_sense 는 열쇠(문장)를 바꾸고, _seg 는 옛 문장 열쇠를 지운다.
- 재료 파일(gram_main_data1·2.py, daily22/문장.tsv): 옛 문장이 있는 줄에서 vi·ko 를 글자 그대로 바꾼다 — 다시 빌드해도 교재 문장이 안 돌아오게.
- data/audio_index.json: 옛 문장 열쇠를 지운다(열쇠 자체가 교재 글). 새 문장 소리는 tools/copyfree/new_audio.json 목록으로 gen_audio_list 가 만든다."""
import json, sys, re, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from common import R, N
import vi_kr
dry = "--dry" in sys.argv
jobs = {}
for f in sorted((R / "tools/copyfree/in").glob("b*.json")):
    for j in json.loads(f.read_text(encoding="utf-8")): jobs[j["id"]] = j
M = {}
for f in sorted((R / "tools/copyfree/out").glob("b*.jsonl")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        o = json.loads(line); j = jobs.get(o["id"])
        if j and o.get("vi") and o.get("ko"): M[N(j["vi"])] = (o["vi"].strip(), o["ko"].strip(), j)
print("새 문장", len(M), "/ 일감", len(jobs))
kr = lambda v, s=False: vi_kr.word(re.sub(r"[.,!?;:…\"“”]", " ", v).strip(), south=s)
cnt = {}
new_texts = set()
def fix_dict(o, fname):
    ch = False
    for key in ("vi", "snd"):
        v = o.get(key)
        if isinstance(v, str) and N(v) in M:
            nv, nk, _ = M[N(v)]; o[key] = nv; ch = True; new_texts.add(nv)
            if key == "vi":
                if isinstance(o.get("ko"), str): o["ko"] = nk
                for kk, s in (("kr", False), ("krs", True), ("kr_read", False)):
                    if kk in o: o[kk] = kr(nv, s)
                if o.get("src") in ("main_book", "realbook", "교재"): o["src"] = "claude_new"
                o.pop("where", None)
                if "alt" in o: o["alt"] = []
    return ch
def walk(o, fname, parent=None):
    if isinstance(o, dict):
        if fix_dict(o, fname):
            cnt[fname] = cnt.get(fname, 0) + 1
            if parent is not None and isinstance(parent, dict) and "ex_src" in parent:
                parent["ex_src"] = "claude_new"; parent.pop("ex_pool", None)
        for v in list(o.values()): walk(v, fname, o)
    elif isinstance(o, list):
        if len(o) >= 2 and isinstance(o[0], str) and isinstance(o[1], str) and N(o[0]) in M and re.search(r"[가-힣]", o[1]):
            nv, nk, _ = M[N(o[0])]; o[0], o[1] = nv, nk; new_texts.add(nv); cnt[fname] = cnt.get(fname, 0) + 1; return
        for v in o: walk(v, fname, parent)
SKIP = {"audio_index.json", "realbook.json", "_seg.json", "_ex_sense.json"}
for p in sorted((R / "data").glob("*.json")):
    if p.name in SKIP or p.name.startswith("mock") or p.name.startswith("ko_"): continue
    t = p.read_text(encoding="utf-8")
    j = json.loads(t); before = dict(cnt); walk(j, p.name)
    if cnt.get(p.name, 0) != before.get(p.name, 0) and not dry:
        indent = 1 if "\n " in t[:2000] else (0 if "\n" in t[:2000] else None)
        p.write_text(json.dumps(j, ensure_ascii=False, indent=indent), encoding="utf-8")
# _ex_sense: {낱말: {문장: 뜻번호}}
p = R / "data/_ex_sense.json"; j = json.loads(p.read_text(encoding="utf-8")); n = 0
for w, d in j.items():
    for s in list(d):
        if N(s) in M: d[M[N(s)][0]] = d.pop(s); n += 1
cnt["_ex_sense.json"] = n
if not dry: p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
# _seg: 옛 문장 열쇠 지움
p = R / "data/_seg.json"; j = json.loads(p.read_text(encoding="utf-8")); gone = [s for s in j if N(s) in M]
for s in gone: del j[s]
cnt["_seg.json(지움)"] = len(gone)
if not dry: p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
# 소리 색인: 옛 문장 열쇠 지움
p = R / "data/audio_index.json"; j = json.loads(p.read_text(encoding="utf-8")); gone = [s for s in j if N(s) in M]
for s in gone: del j[s]
cnt["audio_index(지움)"] = len(gone)
if not dry: p.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
# 재료 파일: 줄 단위 글자 바꾸기
olds = {}
for k, (nv, nk, jb) in M.items(): olds[jb["vi"]] = (nv, jb["ko"], nk)
for src in ("tools/gram_main_data1.py", "tools/gram_main_data2.py", "tools/daily22/문장.tsv"):
    p = R / src; L = p.read_text(encoding="utf-8").split("\n"); n = 0
    for i, line in enumerate(L):
        for ov, (nv, ok, nk) in olds.items():
            if ov in line:
                line = line.replace(ov, nv)
                if ok and ok in line: line = line.replace(ok, nk)
                n += 1
        L[i] = line
    cnt[src] = n
    if not dry and n: p.write_text("\n".join(L), encoding="utf-8")
for k, v in cnt.items(): print(k, v)
if not dry:
    (R / "tools/copyfree/new_audio.json").write_text(json.dumps(sorted(new_texts), ensure_ascii=False), encoding="utf-8")
print("새 소리 만들 문장", len(new_texts))
