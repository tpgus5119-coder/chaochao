# -*- coding: utf-8 -*-
"""주간시험 6(교재 2권 7·8과 — 대표님 2026-12-02 "모의고사 시험범위 7~8로 해줘") 모의고사 공통 틀.
틀·검사는 주간시험 3 의 tools/mock3/common3.py 그대로(실제 2차 시험지 꼴). 다른 곳만 바꿔 실행한다: 낱말 범위 ch120_words.json(1권 1~12과 + 2권 1~6과 + 19·20=2권 7·8과) ·
파일 이름 mock6_N · 새 범위 낱말 몫 기준 19(2권 7과)부터 · 말하기(D)는 4회처럼 뺌(말하기 시험은 쌤과 실제 대화, 대표님 2026-11-07) → 71문항 · A30 B30 C20 · 90분.
다섯 벌은 처음부터 **자리마다 같은 문법·같은 과**로 쓴다(tools/mock6/sets_*.py — 대표님 "같은 회차 모의고사 사이에 차별점 두지 마라")."""
import pathlib
_R = pathlib.Path(__file__).resolve().parent.parent.parent
_s = (_R / 'tools/mock3/common3.py').read_text(encoding='utf-8')
for a, b in [("'ch110_words.json'", "'ch120_words.json'"), ("mock3_{other}", "mock6_{other}"), ("mock3_{no}", "mock6_{no}"), ("b >= 8", "b >= 19"), ("8~10과 낱말 몫", "새 범위 낱말 몫"),
             ('"pts": {"A": 30, "B": 30, "C": 20, "D": 20}', '"pts": {"A": 30, "B": 30, "C": 20}'),
             ('"note": f"주간시험 3 모의고사 {no} — 교재 1권 8~10과 범위(문법은 1~10과, 낱말은 8~10과 위주 — 대표님 2026-10-13 \'범위는 일단 8~10\').',
              '"note": f"주간시험 6 모의고사 {no} — 교재 2권 7·8과 범위(tools/mock6, 대표님 2026-12-02). 말하기는 뺌(쌤과 실제 대화).')]:
    assert a in _s, a
    _s = _s.replace(a, b)
exec(compile(_s, __file__, 'exec'), globals())
for _k in [k for k in SECN if k.startswith('D ')]: del SECN[_k]
NAMES |= {'james', 'phúc', 'thư', 'văn', 'đông', 'long', 'sáu', 'bin', 'na', 'kate', 'minh', 'hoa', 'kim'}
NAMES2 |= {'hòa bình', 'bến thành', 'vũng tàu', 'hà nội'}
