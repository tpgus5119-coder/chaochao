# -*- coding: utf-8 -*-
"""22기 B반 12/3 단어 시험(대표님 출제 — 종이 시험지 b반/b35.docx, tools/daily22/make_b35.py) — 2026-12-03 대표님 "앱에도 넣어줘".
낱말 40·뜻은 시험지 그대로. 문장 10은 시험지가 교재 문법 예문 원문이라(공개 안 함, 2026-12-01 "아예 올리지마") 앱에는 같은 문형으로 새로 지은 문장을 넣는다
(2권 9과 hãy·rồi hãy·khi nào…hãy·gì…cũng·cả…lẫn·…rồi hãy ký tên, 7과 những·các…đều·mấy, 8과 chỉ…khi…thôi). 쓰기: python3 tools/daily22/add35.py"""
import json, pathlib, sys, unicodedata as U
K, V = 'to_ko', 'to_vi'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_b35 import P1, P2
P3 = [('여러분, 이 글을 크게 읽으세요!', 'Các em hãy đọc to bài này!'),
      ('아침을 먹고 나서 약을 드세요!', 'Anh ăn sáng rồi hãy uống thuốc nhé!'),
      ('비가 그치면 그때 가세요.', 'Khi nào trời hết mưa thì chị hãy đi.'),
      ('너는 뭘 입어도 다 예뻐.', 'Em mặc gì cũng đẹp.'),
      ('저는 커피와 차 둘 다 좋아해요.', 'Tôi thích cả cà phê lẫn trà.'),
      ('계약서를 꼼꼼히 읽고 나서 서명하세요!', 'Anh đọc kỹ hợp đồng rồi hãy ký tên nhé!'),
      ('이 파란 셔츠들은 정말 예뻐요.', 'Những chiếc áo sơ mi màu xanh này đẹp quá.'),
      ('여기 가게들은 모두 밤 10시까지 문을 열어요.', 'Các cửa hàng ở đây đều mở cửa đến mười giờ tối.'),
      ('저는 몇천 동밖에 없어요.', 'Tôi chỉ có mấy nghìn đồng thôi.'),
      ('저는 피곤할 때만 커피를 마셔요.', 'Tôi chỉ uống cà phê khi thấy mệt thôi.')]
B35 = [(vi, ko, K, []) for vi, ko in P1] + [(vi.split(' (')[0], ko, V, [vi.split(' (')[1].rstrip(')')] if ' (' in vi else []) for ko, vi in P2]
S = {'b35': [(i + 1, V, vi, ko, '') for i, (ko, vi) in enumerate(P3)]}
IMG = {'hiền': 'w-fca3bc6566.webp', 'áp dụng': 'w-da6f70fd71.webp', 'giật mình': 'w-be02afbf92.webp', 'làm lành': 'w-f9e25cb28e.webp',
       'khao': 'w-72242c93c4.webp', 'mưa to': 'w-711a145d70.webp', 'trận bão': 'w-cc3ccae81f.webp', 'thở dài': 'w-44c70a83c5.webp',
       'sương mù': 'w-254e8d3705.webp'}   # 앱에 없던 아홉 낱말 — tools/daily22/img35.py 로 구움
# 앱에 없던 아홉 낱말의 예문 — 새로 지음(5순위)
EX = {'hiền': ('Cô giáo của tôi rất hiền.', '우리 선생님은 아주 착하세요.'),
      'áp dụng': ('Công ty sẽ áp dụng giờ làm mới từ tháng sau.', '회사는 다음 달부터 새 근무 시간을 적용할 거예요.'),
      'giật mình': ('Tôi giật mình vì tiếng điện thoại.', '저는 전화 소리에 깜짝 놀랐어요.'),
      'làm lành': ('Hai người đã làm lành với nhau rồi.', '두 사람은 벌써 서로 화해했어요.'),
      'khao': ('Hôm nay tôi được thưởng nên tôi khao cả nhóm.', '오늘 보너스를 받아서 제가 팀 모두에게 한턱내요.'),
      'mưa to': ('Hôm qua trời mưa to nên tôi ở nhà.', '어제 비가 많이 와서 저는 집에 있었어요.'),
      'trận bão': ('Trận bão làm đổ nhiều cây trên đường.', '폭풍 때문에 길가의 나무가 많이 쓰러졌어요.'),
      'thở dài': ('Nghe tin đó, anh ấy thở dài.', '그 소식을 듣고 그는 한숨을 쉬었어요.'),
      'sương mù': ('Sáng nay có sương mù nên lái xe phải cẩn thận.', '오늘 아침에 안개가 껴서 운전을 조심해야 해요.')}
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
    for key, label, W in (('b35', 'B반 12/3 단어 시험', B35),):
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
    if "'12/3'" not in s:
        s = s.replace("'12/1', '12/2']", "'12/1', '12/2', '12/3']", 1); assert "'12/3'" in s
    bp.write_text(s, encoding='utf-8'); print('문장.tsv · build.py ok')
if __name__ == '__main__':
    main()
