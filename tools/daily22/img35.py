# -*- coding: utf-8 -*-
"""B반 12/3(b35) 새 낱말 그림 9장 — Draw Things FLUX schnell 4단계(gen_word_img 설정 그대로). 뜻 이름 해시(w-…).
쓰기: python3 tools/daily22/img35.py (있는 그림은 건너뜀 — 다시 그리려면 그 파일을 치우고 돌리거나 ALT 에 씨앗 덧수를 적는다)"""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from gen_word_img import name_of, seed_of, make
STYLE = ', Flat vector illustration, bold black outlines, flat pastel fill, one centered subject, plain white background'
P = {
 '순하다': 'A gentle kind smiling grandmother softly stroking a small cat on her lap',
 '적용하다': 'A hand fitting the last puzzle piece into its matching place in a jigsaw puzzle, no letters',
 '깜짝 놀라다': 'A man jumping back in sudden fright with wide eyes and raised hands as a toy pops out of a box',
 '화해하다': 'Two boys who were angry now shaking hands and smiling, a small grey storm cloud fading above them',
 '한턱내다': 'A proud smiling man standing at a restaurant table holding up his wallet and pointing to himself while three friends cheer with raised glasses, plates of food',
 '비가 많이 오다': 'Heavy rain pouring down from dark clouds on a street, a person under an umbrella, big puddles',
 '폭풍': 'A violent storm with strong wind bending palm trees, dark swirling clouds and heavy rain',
 '한숨 쉬다': 'A tired woman sitting at a desk letting out a big sigh, a small puff of breath from her mouth, shoulders dropped',
 '안개': 'Thick white fog covering a quiet road and trees, everything faint and misty',
}
ALT = {'적용하다': 1, '화해하다': 1, '한턱내다': 1}   # 첫 판: 글자·로고 든 화이트보드, 하트(사랑처럼 보임), 누가 사는지 안 보임
def main():
    from PIL import Image
    for k, p in P.items():
        fn = name_of(k); out = pathlib.Path(__file__).resolve().parent.parent.parent / 'img' / fn
        if out.exists() and k not in ALT: continue
        sd = seed_of(fn) + int(ALT.get(k, 0))
        im = Image.open(io.BytesIO(make(p + STYLE, sd))).convert('RGB').resize((384, 384), Image.LANCZOS)
        im.save(out, 'WEBP', quality=82, method=6); print(k, fn, flush=True)
if __name__ == '__main__':
    main()
