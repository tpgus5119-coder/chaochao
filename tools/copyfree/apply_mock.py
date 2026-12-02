"""다시 쓴 모의고사 문항(mock_out/m*.jsonl)을 data/mock*.json 에 넣는다 — python3 apply_mock.py [--dry]
검사(check_mock.py)를 통과한 묶음만 넣는다. 새 소리가 필요한 글(audio 줄·say/puzzle 문장·fix·보기 문장)은 tools/copyfree/new_audio_mock.json 으로."""
import json, sys, re, pathlib, subprocess


def main():
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from common import R
    dry = "--dry" in sys.argv
    srcs = {}
    for f in sorted((R / "tools/copyfree/mock_in").glob("m*.json")):
        for g in json.loads(f.read_text(encoding="utf-8")): srcs[g["id"]] = (f, g)
    bad_ids = set()
    outs = sorted((R / "tools/copyfree/mock_out").glob("m*.jsonl"))
    for o in outs:
        r = subprocess.run([sys.executable, str(R / "tools/copyfree/check_mock.py"), str(o), str(R / "tools/copyfree/mock_in" / (o.stem + ".json"))], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            bad_ids.add(line.split("\t")[0].split("#")[0])
    files, texts, n, skipped = {}, set(), 0, []
    for o in outs:
        for line in o.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            g = json.loads(line)
            if g["id"] in bad_ids or g["id"] not in srcs: skipped.append(g["id"]); continue
            fn = srcs[g["id"]][1]["file"]
            if fn not in files: files[fn] = json.loads((R / fn).read_text(encoding="utf-8"))
            for x in g["items"]:
                files[fn]["q"][x["idx"]] = x["item"]; n += 1
                it = x["item"]
                for k in ("audio", "vi", "fix"):
                    if isinstance(it.get(k), str): texts.update(t.strip() for t in it[k].split("\n") if t.strip())
                if isinstance(it.get("opts"), list) and it.get("k") != "pick":
                    texts.update(t for t in it["opts"] if isinstance(t, str) and len(t.split()) >= 2)
                for t in it.get("model") or []: texts.add(t)
    print("넣은 문항", n, "· 검사에 걸려 안 넣은 묶음", len(skipped), skipped[:20])
    if not dry:
        for fn, j in files.items(): (R / fn).write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")
        (R / "tools/copyfree/new_audio_mock.json").write_text(json.dumps(sorted(texts), ensure_ascii=False), encoding="utf-8")
    print("소리 만들 글", len(texts))


if __name__ == "__main__":
    main()
