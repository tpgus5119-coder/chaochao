"""모의고사 종이 시험지용 그림 — data/mockR_*.json 이 쓰는 webp 를 png 로(Word 는 webp 를 못 읽음). 쓰기: python3 tools/mock_docx_img.py 6 <png 폴더>"""
import json, glob, pathlib, sys
from PIL import Image
R = pathlib.Path(__file__).resolve().parent.parent
def main():
    rnd, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); n = 0
    for f in sorted(glob.glob(str(R / f'data/mock{rnd}_*.json'))):
        for x in json.load(open(f, encoding='utf-8'))['q']:
            for im in ([x['img']] if x.get('img') else []) + ([o for o in x.get('opts', []) if isinstance(o, str) and o.endswith('.webp')]):
                p = out / im.replace('.webp', '.png')
                if not p.exists(): Image.open(R / 'img' / im).convert('RGB').save(p); n += 1
    print('png', n)
if __name__ == '__main__':
    main()
