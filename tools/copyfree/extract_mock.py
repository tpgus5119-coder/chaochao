"""모의고사 1~5 에서 교재 문장이 든 문항을 통째로 일감으로 (문항째 다시 써야 물음·보기·답이 서로 맞는다).
나가는 것: tools/copyfree/mock_jobs.json — [{id: '<파일>#<번호>', file, idx, item}] (교재 문장 들어 있어 공개 안 됨)"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import R, has_book, MOCKS
out = []
for f in MOCKS:
    j = json.loads((R / f).read_text(encoding="utf-8"))
    for i, it in enumerate(j["q"]):
        hits = sorted({h for s in json.dumps(it, ensure_ascii=False).split('"') for h in [has_book(s)] if h})
        if hits: out.append({"id": f"{pathlib.Path(f).stem}#{i}", "file": f, "idx": i, "item": it, "book": hits})
(R / "tools/copyfree/mock_jobs.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
from collections import Counter
print(len(out), Counter(o["file"] for o in out)); print(Counter(o["item"].get("k") for o in out))
