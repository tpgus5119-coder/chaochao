# -*- coding: utf-8 -*-
"""22기 B반 12/2 단어 시험(대표님 출제 — 종이 시험지 b반/b34.docx, tools/daily22/make_b34.py) — 2026-12-02 대표님 "앱에 넣어야지..".
낱말 40·뜻은 시험지 그대로. 문장 10은 시험지가 교재 문법 예문 원문이라(공개 안 함, 2026-12-01 "아예 올리지마") 앱에는 같은 문형으로 새로 지은 문장을 넣는다
(8과 ngoài…cũng·ngoài ra…còn·trừ 둘·không được…lắm 둘, 7과 cứ·hình như·mấy, 5과 được). 쓰기: python3 tools/daily22/add34.py"""
import json, pathlib, sys, unicodedata as U
K, V = 'to_ko', 'to_vi'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_b34 import P1, P2
P3 = [('이 가게는 커피 말고도 밀크티도 팔아요.', 'Ngoài cà phê, quán này cũng bán trà sữa.'),
      ('저는 회사에서 일해요. 그 외에 한국어도 가르쳐요.', 'Tôi làm việc ở công ty. Ngoài ra, tôi còn dạy tiếng Hàn nữa.'),
      ('민만 빼고 반 전체가 소풍을 가요.', 'Cả lớp đều đi dã ngoại, trừ Minh.'),
      ('소고기 말고는 우리 아이는 뭐든 잘 먹어요.', 'Trừ thịt bò, con tôi ăn được mọi thứ.'),
      ('이 호텔 방은 그다지 깨끗하지 않아요.', 'Phòng khách sạn này không được sạch lắm.'),
      ('오늘 날씨는 그다지 좋지 않아요.', 'Hôm nay thời tiết không được đẹp lắm.'),
      ('그냥 여기 앉아서 기다리세요, 제가 물 가져올게요.', 'Chị cứ ngồi đây chờ, tôi đi lấy nước.'),
      ('곧 비가 올 것 같아요.', 'Hình như trời sắp mưa.'),
      ('집에 침실이 몇 개 있어요?', 'Nhà chị có mấy phòng ngủ?'),
      ('란은 일을 다 끝내서 오늘 일찍 퇴근할 수 있었어요.', 'Hôm nay Lan được về sớm vì làm xong việc rồi.')]
B34 = [(vi, ko, K, []) for vi, ko in P1] + [(vi.split(' (')[0], ko, V, [vi.split(' (')[1].rstrip(')')] if ' (' in vi else []) for ko, vi in P2]
S = {'b34': [(i + 1, V, vi, ko, '') for i, (ko, vi) in enumerate(P3)]}
IMG = {}
EX = {}
R = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(R / 'tools'))
from vi_kr import word as vi_kr
N = lambda s: U.normalize('NFC', s).lower().strip()
def main():
    C = json.loads((R / 'data/cohort22.json').read_text(encoding='utf-8'))
    found = {}
    def put(w):
        k = N(w.get('vi', ''))
        if k and k not in found: found[k] = w
    for d in C['days']:
        for w in d['words']: put(w)
    for s in json.loads((R / 'data/gybm.json').read_text(encoding='utf-8'))['sources']:
        for l in s['lessons']:
            for w in l['words']: put(w)
    for d in json.loads((R / 'data/days.json').read_text(encoding='utf-8'))['days']:
        for w in d['words']: put(w)
    for v in json.loads((R / 'data/order.json').read_text(encoding='utf-8'))['vols']:
        for t in v.get('tracks', []):
            for ch in t.get('chapters', []):
                for l in ch.get('lessons', []):
                    for w in l.get('words', []): put(w)
    for key, label, W in (('b34', 'B반 12/2 단어 시험', B34),):
     if any(d.get('label') == label for d in C['days']): print(key, '이미 들어 있음'); continue
     if True:
        words = []
        for vi, ko, dr, alt in W:
            ex = img = None
            img = IMG.get(vi)
            old = found.get(N(vi))
            if img: assert (R / 'img' / img).exists(), ('그림 없음', img)
            img = img or (old.get('img') if old else None)   # 그림이 아직 없는 낱말은 그림 없이 (대표님 2026-10-19 "일단 이미지 없이 올려줘") — 그림은 뒤에 붙인다
            if ex is None and old:
                oe = old.get('ex'); ex = (oe['vi'], oe.get('ko', '')) if isinstance(oe, dict) and oe.get('vi') else None
            if vi in EX: ex = EX[vi]
            kr = (old and (old.get('kr_read') or old.get('kr'))) or vi_kr(vi)
            w = {'vi': vi, 'ko': ko, 'kr_read': kr, 'dir': dr}
            if img: w['img'] = img
            if ex: w['ex'] = {'vi': ex[0], 'ko': ex[1]}
            if alt: w['alt'] = alt
            words.append(w)
        assert len({(N(w['vi']), w['dir']) for w in words}) == len(words), '낱말 겹침(같은 방향)'   # 10/29 는 같은 낱말이 두 방향으로 나온다
        C['days'].append({'no': max(d['no'] for d in C['days']) + 1, 'label': label, 'key': key, 'words': words})   # key 를 적는다 — A반 21회가 없어 차례로 세면 a21 이 된다
        print(key, '낱말', len(words), '· 뜻→베', sum(w['dir'] == 'to_vi' for w in words), '· 예문 없음', [w['vi'] for w in words if 'ex' not in w])
    (R / 'data/cohort22.json').write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding='utf-8')
    tsv = R / 'tools/daily22/문장.tsv'; txt = tsv.read_text(encoding='utf-8')
    for k2, rows in S.items():
        if f'\n{k2}\t' in txt: continue
        txt = txt.rstrip('\n') + '\n' + '\n'.join('\t'.join([k2, str(n), d, vi, ko, alt, '시험지']) for n, d, vi, ko, alt in rows) + '\n'
    tsv.write_text(txt, encoding='utf-8')
    bp = R / 'tools/daily22/build.py'; s = bp.read_text(encoding='utf-8')
    if "'12/2'" not in s:
        s = s.replace("'11/18', '12/1']", "'11/18', '12/1', '12/2']", 1); assert "'12/2'" in s
    bp.write_text(s, encoding='utf-8'); print('문장.tsv · build.py ok')
if __name__ == '__main__':
    main()
