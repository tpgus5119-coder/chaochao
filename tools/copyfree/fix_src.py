"""교재 표시 바로잡기 — python3 fix_src.py [--dry]
새 문장으로 바뀌었는데 ex_src / ex.src 가 아직 main_book 인 것을 claude_new 로 (앱이 '교재' 꼬리표를 잘못 달지 않게).
교재 원문 그대로인 짧은 문장(교재 글 목록에 정확히 있는 것)은 그대로 둔다."""
import json, sys, pathlib


def main():
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from common import R, N, book_set
    dry = "--dry" in sys.argv
    B = book_set(1)
    cnt = {}
    def walk(o, f):
        if isinstance(o, dict):
            ex = o.get("ex")
            if isinstance(ex, dict) and isinstance(ex.get("vi"), str) and N(ex["vi"]) not in B:
                if o.get("ex_src") == "main_book": o["ex_src"] = "claude_new"; o.pop("ex_pool", None); cnt[f] = cnt.get(f, 0) + 1
                if ex.get("src") == "main_book": ex["src"] = "claude_new"; ex.pop("where", None); cnt[f] = cnt.get(f, 0) + 1
            if o.get("src") == "main_book" and isinstance(o.get("vi"), str) and N(o["vi"]) not in B:
                o["src"] = "claude_new"; o.pop("where", None); cnt[f] = cnt.get(f, 0) + 1
            for v in o.values(): walk(v, f)
        elif isinstance(o, list):
            for v in o: walk(v, f)
    for p in sorted((R / "data").glob("*.json")):
        if p.name in ("audio_index.json", "realbook.json") or p.name.startswith("ko_"): continue
        t = p.read_text(encoding="utf-8")
        if "main_book" not in t: continue
        j = json.loads(t); before = cnt.get(p.name, 0); walk(j, p.name)
        if cnt.get(p.name, 0) != before and not dry:
            indent = 1 if "\n " in t[:2000] else (0 if "\n" in t[:2000] else None)
            p.write_text(json.dumps(j, ensure_ascii=False, indent=indent), encoding="utf-8")
    print(cnt)


if __name__ == "__main__":
    main()
