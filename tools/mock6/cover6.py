# -*- coding: utf-8 -*-
"""모의고사 6 다섯 벌이 범위 문법(2권 7·8과)과 과별 낱말을 고르게 쓰는지 센다 — 빈 칸이 있으면 그 벌에 그 문법이 없다는 뜻. 쓰기: python3 tools/mock6/cover6.py"""
import json, re, glob, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(R / 'tools/mock3'))
from gram_cover import units
PAT = {'7 các·những': r'\b([Cc]ác|[Nn]hững)\b', '7 mấy': r'\b[Mm]ấy\b', '7 cứ': r'\b[Cc]ứ\b', '7 hình như·dường như': r'\b([Hh]ình như|[Dd]ường như)\b',
       '7 đi thế nào·rẽ·đi thẳng': r'\b(đi thế nào|rẽ trái|rẽ phải|đi thẳng)\b', '7 cách (đây)': r'\bcách\b', '8 một ít·chút·số': r'\bmột (ít|chút|số)\b',
       '8 Ngoài…còn': r'\b[Nn]goài\b[^.?!]*\bcòn\b', '8 trừ': r'\b[Tt]rừ\b', '8 không được…lắm': r'\bkhông được \w+( \w+)? lắm\b', '8 không V được·không thể·không được V': r'\b(không thể|không được|được)\b',
       '8 mỗi·mọi': r'\b([Mm]ỗi|[Mm]ọi)\b', '8 không…gì/ai (cả)': r'\b([Kk]hông \w+( \w+)? (gì|ai)|[Kk]hông ai|chẳng)\b', '8 chứ': r'\bchứ\b', '8 hễ…là': r'\b[Hh]ễ\b', '8 cảm thấy': r'\bcảm thấy\b'}
def main():
    rows = {}
    for f in sorted(glob.glob(str(R / 'data/mock6_*.json'))):
        U = units(json.load(open(f, encoding='utf-8'))['q'])
        rows[f[-6]] = {k: sum(1 for u in U if re.search(p, u)) for k, p in PAT.items()}
    print('문법'.ljust(30), '  '.join(f'{k}벌' for k in rows), '  차이')
    for k in PAT:
        v = [rows[s][k] for s in rows]; print(k.ljust(30), '  '.join(str(x).rjust(3) for x in v), '  ', max(v) - min(v))
    W = json.load(open(R / 'tools/mock6/ch120_words.json', encoding='utf-8'))
    for b in (19, 20):
        ws = [re.compile(r'(?<!\w)' + re.escape(x[1].lower()) + r'(?!\w)') for x in W if x[0] == b]
        v = []
        for f in sorted(glob.glob(str(R / 'data/mock6_*.json'))):
            t = ' '.join(units(json.load(open(f, encoding='utf-8'))['q'])).lower(); v.append(sum(1 for w in ws if w.search(t)))
        print(f'과 {b} 낱말 종류'.ljust(30), '  '.join(str(x).rjust(3) for x in v), '  ', max(v) - min(v))
if __name__ == '__main__':
    main()
