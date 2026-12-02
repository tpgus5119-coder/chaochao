"""교재 글 아예 안 올리기 (2026-12-01 대표님 "아예 올리지마 · 모두 수정해") — 같이 쓰는 것.
교재 문장 = 맥에만 있는 tools/book_ex/pool.json(교재 OCR 전문) 의 문장 중 5낱말 이상. 이 목록 자체는 공개하지 않는다."""
import json, re, unicodedata, pathlib
R = pathlib.Path.home() / "짜오짜오/베트남어-어플"
N = lambda s: re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", unicodedata.normalize("NFC", s).lower())).strip()
def book_set(minw=5):
    out = set()
    for s in re.findall(r'"([^"]{8,})"', (R / "tools/book_ex/pool.json").read_text(encoding="utf-8")):
        for p in re.split(r"(?<=[.?!])\s+", s.replace("\\n", " ")):
            n = N(p)
            if len(n.split()) >= minw: out.add(n)
    return out
_BI = None
def book_index():
    global _BI
    if _BI is None:
        _BI = {}
        for x in book_set(): _BI.setdefault(" ".join(x.split()[:3]), set()).add(x)
    return _BI
def has_book(text):
    """글 안 어디에든 교재 문장(5낱말 이상)이 통째로 들어 있으면 그 문장(정규화)을 돌려준다"""
    bi = book_index(); t = N(text).split()
    for i in range(len(t) - 4):
        c = bi.get(" ".join(t[i:i + 3]))
        if c:
            for x in c:
                if " ".join(t[i:i + len(x.split())]) == x: return x
    return None
_NB = None
def near_book(vi, thr=0.6):
    """새 문장이 교재 문장과 너무 비슷한가 — 낱말 두 개짜리 묶음(bigram) 겹침 비율(큰 쪽 기준)이 thr 이상인 교재 문장"""
    global _NB
    if _NB is None:
        L = []; inv = {}
        for x in book_set():
            u = x.split(); xb = set(zip(u, u[1:]))
            if not xb: continue
            L.append((x, len(xb)))
            for b in xb: inv.setdefault(b, []).append(len(L) - 1)
        _NB = (L, inv)
    L, inv = _NB
    t = N(vi).split(); bg = set(zip(t, t[1:]))
    if not bg: return None
    cnt = {}
    for b in bg:
        for i in inv.get(b, ()): cnt[i] = cnt.get(i, 0) + 1
    best = (0, None)
    for i, c in cnt.items():
        r = c / max(len(bg), L[i][1])   # 큰 쪽 기준 — 짧은 흔한 문장(Tôi cũng là sinh viên)이 긴 교재 문장 일부와 겹쳐 걸리던 것 막음
        if r > best[0]: best = (r, L[i][0])
    return best if best[0] >= thr else None
APP_DATA = ["data/gybm.json", "data/days.json", "data/order.json", "data/daily22.json", "data/grammar.json", "data/_sense_ex.json", "data/_dict_ex.json"]
MOCKS = [f"data/mock1_1.json"] + [f"data/mock{k}_{i}.json" for k in (2, 3, 4, 5) for i in range(1, 6)]
