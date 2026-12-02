# -*- coding: utf-8 -*-
"""B반 12/1(b33) 새 낱말 그림 9장 — Draw Things FLUX schnell 4단계(gen_word_img 설정 그대로). 뜻 이름 해시(w-…) — '인도'는 나라 그림(타지마할)과 겹치니 '인도(보도)'.
주차장은 있는 그림을 같이 씀. 쓰기: python3 tools/daily22/img33.py (있는 그림은 건너뜀 — 다시 그리려면 그 파일을 치우고 돌린다)"""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from gen_word_img import name_of, seed_of, make
# 11-? 첫 판에서 글자가 든 상자(FEVER·가짜 글자)와 머리 없는 사람이 나와 검사·해열제·진통제 셋은 사람·장면으로 다시 씀
STYLE = ', Flat vector illustration, bold black outlines, flat pastel fill, one centered subject, plain white background'
P = {
 '검사': 'A nurse holding up a small blood sample tube beside a seated patient with a bandage on the arm, hospital room',
 '해열제': 'A sick child in bed with a flushed face holding a single white pill and a glass of water, a red thermometer beside',
 '다리 골절': 'A man sitting with his leg in a white plaster cast, holding crutches',
 '육교': 'A pedestrian overpass bridge with stairs crossing above a busy road with cars',
 '인도(보도)': 'A city sidewalk beside a road, people walking on the paved footpath, trees along the curb',
 '귀 통증': 'A man holding his ear with a pained face, red pain lines around the ear',
 '진통제': 'A woman holding her aching head with one hand and taking a white pill with a glass of water in the other',
 '주유하다': 'A man filling a motorbike tank with fuel from a gas station pump nozzle',
 '계단': 'A staircase of wooden steps going up with a handrail',
}
def main():
    from PIL import Image
    alt = {}
    for k, p in P.items():
        fn = name_of(k); out = pathlib.Path(__file__).resolve().parent.parent.parent / 'img' / fn
        if out.exists() and k not in alt: continue
        sd = seed_of(fn) + int(alt.get(k, 0))
        im = Image.open(io.BytesIO(make(p + STYLE, sd))).convert('RGB').resize((384, 384), Image.LANCZOS)
        im.save(out, 'WEBP', quality=82, method=6); print(k, fn, flush=True)
if __name__ == '__main__':
    main()
