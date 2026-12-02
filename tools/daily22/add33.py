# -*- coding: utf-8 -*-
"""22기 B반 12/1 단어 시험(대표님이 준 ~/Downloads/12.1.pdf — 문제지 2쪽 + 정답지 2쪽) — 2026-12-01 대표님 "다운로드에 있는 12.1 파일 단어시험 넣어주라. b반".
add32.py 와 같은 길. 낱말·뜻·문장은 정답지 그대로(뜻 '열 (발열)'은 '열'로). 쓰기: python3 tools/daily22/add33.py"""
import json, pathlib, sys, unicodedata as U
K, V = 'to_ko', 'to_vi'
P1 = [('sổ mũi', '콧물'), ('chóng mặt', '어지러움'), ('buồn nôn', '메스꺼움'), ('huyết áp', '혈압'), ('xét nghiệm', '검사'),
      ('phẫu thuật', '수술'), ('đơn thuốc', '처방전'), ('thuốc hạ sốt', '해열제'), ('gãy chân', '다리 골절'), ('cầu vượt', '육교'),
      ('bùng binh', '로터리'), ('vỉa hè', '인도'), ('đồn công an', '경찰서'), ('giờ cao điểm', '러시아워'), ('tiền thừa', '거스름돈'),
      ('đột nhiên', '갑자기'), ('mắc cỡ', '부끄러워하다'), ('ban công', '발코니'), ('kẹt xe', '교통체증'), ('hành lý', '수하물')]
P2 = [('기침', 'ho'), ('열', 'sốt'), ('감기', 'cảm'), ('목이 아프다', 'đau họng'), ('허리 통증', 'đau lưng'), ('귀 통증', 'đau tai'),
      ('주사', 'tiêm'), ('진통제', 'thuốc giảm đau'), ('안심하다', 'yên tâm'), ('신호등', 'đèn giao thông'), ('횡단보도', 'lối sang đường'),
      ('삼거리', 'ngã ba'), ('사거리', 'ngã tư'), ('주차장', 'bãi đỗ xe'), ('주유하다', 'đổ xăng'), ('왼쪽', 'bên trái'), ('오른쪽', 'bên phải'),
      ('계단', 'cầu thang'), ('거실', 'phòng khách'), ('진료실', 'phòng khám')]
P3 = [('나 배가 아파.', 'Anh bị đau bụng.'), ('열 있어?', 'Em có sốt không?'), ('약 먹었어?', 'Em uống thuốc chưa?'),
      ('병원에 데려다줄게.', 'Anh đưa em đến bệnh viện nhé.'), ('직진하면 도착해요.', 'Đi thẳng là đến.'), ('우리 육교로 건너자.', 'Mình đi qua cầu vượt nhé.'),
      ('나 지갑 잃어버렸어.', 'Anh bị mất ví rồi.'), ('내가 낼게.', 'Để anh trả tiền nhé.'), ('안심해, 가벼운 병이야.', 'Em yên tâm nhé, bệnh nhẹ thôi.'),
      ('갑자기 네가 보고 싶었어.', 'Đột nhiên anh nhớ em.')]
B33 = [(vi, ko, K, []) for vi, ko in P1] + [(vi, ko, V, []) for ko, vi in P2]
S = {'b33': [(i + 1, V, vi, ko, '') for i, (ko, vi) in enumerate(P3)]}
IMG = {'xét nghiệm': 'w-de0accd0c8.webp', 'thuốc hạ sốt': 'w-bb40f28d7e.webp', 'gãy chân': 'w-9a0098a3df.webp', 'cầu vượt': 'w-901a521665.webp',
       'vỉa hè': 'w-d41af10200.webp', 'đau tai': 'w-afe884b665.webp', 'thuốc giảm đau': 'w-1e8535a16a.webp', 'bãi đỗ xe': 'w-00d7eb2fb2.webp',
       'đổ xăng': 'w-c4ca3f9996.webp', 'cầu thang': 'w-5fe512f2d4.webp'}   # 앱에 없던 열 낱말 — tools/daily22/img33.py 로 구움(주차장은 있던 그림)
# 앱에 없던 열 낱말의 예문 — 교재 1권에는 없음. gãy chân·bãi đỗ xe·cầu thang 은 앱 예문 모음(_examples.json)에 있던 문장, 나머지 일곱은 새로 지음(5순위)
EX = {'xét nghiệm': ('Bác sĩ bảo tôi đi xét nghiệm máu.', '의사 선생님이 저에게 피 검사를 받으라고 했어요.'),
      'thuốc hạ sốt': ('Em bị sốt thì uống thuốc hạ sốt đi.', '열이 나면 해열제를 먹어.'),
      'gãy chân': ('Anh ấy bị gãy chân.', '그는 다리가 부러졌다.'),
      'cầu vượt': ('Trường học ở bên kia cầu vượt.', '학교는 육교 건너편에 있어요.'),
      'vỉa hè': ('Ở Hà Nội, nhiều người bán hàng trên vỉa hè.', '하노이에서는 많은 사람이 인도에서 물건을 팔아요.'),
      'đau tai': ('Em bé bị đau tai từ tối qua.', '아기가 어젯밤부터 귀가 아파요.'),
      'thuốc giảm đau': ('Nếu đau quá thì chị uống thuốc giảm đau nhé.', '너무 아프면 진통제를 드세요.'),
      'bãi đỗ xe': ('Bãi đỗ xe ở ngay bên kia.', '주차장은 바로 저 건너편이에요.'),
      'đổ xăng': ('Xe sắp hết xăng, mình phải đi đổ xăng.', '차 기름이 거의 떨어져서 주유하러 가야 해.'),
      'cầu thang': ('Tôi đi xuống cầu thang.', '나는 계단으로 내려간다.')}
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
    for key, label, W in (('b33', 'B반 12/1 단어 시험', B33),):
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
    if "'12/1'" not in s:
        s = s.replace("'10/30', '11/18']", "'10/30', '11/18', '12/1']", 1); assert "'12/1'" in s
    bp.write_text(s, encoding='utf-8'); print('문장.tsv · build.py ok')
if __name__ == '__main__':
    main()
