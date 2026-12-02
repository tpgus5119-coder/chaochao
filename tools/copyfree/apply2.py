"""2차(jobs2 → out2.jsonl): 긴 글 안에 끼어 있던 교재 문장 108건을 글째 바꾼다 — python3 apply2.py
문장(sentence·list-item)은 같은 글이 있는 자리를 바꾸고 옆 ko·kr·krs·kr_read 도 다시. 설명글(explanation)은 글째 바꾼다."""
import json, re, sys, pathlib


def main():
    sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
    from common import R
    import vi_kr
    kr = lambda v, s=False: vi_kr.word(re.sub(r"[.,!?;:…\"“”]", " ", v).strip(), south=s)
    J = {j["id"]: j for j in json.loads((R / "tools/copyfree/jobs2.json").read_text(encoding="utf-8"))}
    M = {}
    for line in (R / "tools/copyfree/out2.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            o = json.loads(line); j = J[o["id"]]; M[j["text"]] = (o["new"], o.get("ko", ""), j["kind"])
    cnt = {}
    def walk(o, f):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, str) and v in M:
                    nv, nk, kind = M[v]; o[k] = nv; cnt[f] = cnt.get(f, 0) + 1
                    if k == "vi" and kind in ("sentence", "list-item"):
                        if nk and isinstance(o.get("ko"), str): o["ko"] = nk
                        for kk, s in (("kr", False), ("krs", True), ("kr_read", False)):
                            if kk in o: o[kk] = kr(nv, s)
                        o.pop("where", None)
                        if o.get("src") in ("main_book",): o["src"] = "claude_new"
                else: walk(v, f)
        elif isinstance(o, list):
            if len(o) >= 2 and isinstance(o[0], str) and o[0] in M and isinstance(o[1], str):
                nv, nk, _ = M[o[0]]; o[0] = nv
                if nk: o[1] = nk
                cnt[f] = cnt.get(f, 0) + 1; return
            for i, v in enumerate(o):
                if isinstance(v, str) and v in M: o[i] = M[v][0]; cnt[f] = cnt.get(f, 0) + 1
                else: walk(v, f)
    for p in sorted((R / "data").glob("*.json")):
        if p.name in ("audio_index.json", "realbook.json", "_seg.json") or p.name.startswith("mock"): continue
        t = p.read_text(encoding="utf-8")
        if not any(k in t for k in [json.dumps(x, ensure_ascii=False)[1:-1] for x in list(M)[:0]] + ["\""]): continue
        j = json.loads(t); b = cnt.get(p.name, 0); walk(j, p.name)
        if cnt.get(p.name, 0) != b:
            ind = 1 if t.startswith("{\n ") or t.startswith("[\n ") else None
            p.write_text(json.dumps(j, ensure_ascii=False, indent=ind), encoding="utf-8")
    for k, v in cnt.items(): print(k, v)
    new = sorted({v[0] for v in M.values() if v[2] in ("sentence", "list-item")})
    (R / "tools/copyfree/new_audio2.json").write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    print("새 소리 만들 문장", len(new))


if __name__ == "__main__":
    main()
