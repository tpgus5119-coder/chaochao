#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기사 하나를 **카드뉴스 두 장**으로 만든다 → img/card/<날짜>-<n>-{1,2}.webp

대표님 지시 (2026-08-30):
  "각 기사마다 2개씩 카드가 나오는거임. 총 10개의 카드가 나오는거지."
  "글이 너무 많으면 안 된다. 가독성 좋아야하고 심플하고 간결하고 쉬워야한다."
  "손은 넣지 않도록 미리 세팅"

만드는 법 — **글자는 확산 모델로 그리지 않는다.**
  확산 모델은 글자를 제대로 못 쓴다. 그래서 배경 그림만 FLUX 로 굽고,
  제목·요약·낱말은 파이썬(PIL)이 얹는다. 그래야 글자가 정확하다.
  카드 크기는 **1080×1350 (4:5)** — 요즘 SNS 표준이고 세로라 글자리가 넉넉하다.

  ① 첫 장 = 갈래표 + 제목 + **10줄 요약**(tools/news_sum5.py, 2026-09-15에 6줄→10줄) + 배경 그림
  ② 둘째 장 = 그 기사에서 뽑은 낱말 여섯 개 (베트남어 · 발음 · 뜻)

쓰기: python3 tools/card_news.py [--day 2026-08-28] [--limit 5]
"""
import argparse, hashlib, io, json, pathlib, re, sys, unicodedata as U, urllib.request

R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
import vi_kr
from PIL import Image, ImageDraw, ImageFont

OUT = R / "img" / "card"
API = "http://127.0.0.1:7860/sdapi/v1/txt2img"
W, H = 1080, 1080          # 정사각형 (대표님 지시 2026-08-31)

# ── 글자 세팅 (가독성) ────────────────────────────────────────────────
# 자간(letter-spacing): 큰 제목은 **좁히고**, 본문은 **살짝 벌린다.**
#   큰 글씨는 글자 사이가 넓어 보이고, 작은 글씨는 붙어 보이는 착시를 되잡는 것이다.
# 행간(line-height): 한글 본문은 글자 크기의 1.6~1.7배가 읽기 좋다.
#   제목은 덩어리로 읽으므로 1.25~1.35배로 붙인다.
# 장평(가로 폭)은 **건드리지 않는다** — 글꼴을 늘리거나 줄이면 획 굵기가 망가진다.
LS_TITLE, LH_TITLE = -0.022, 1.30      # 자간 -2.2% · 행간 1.30
LS_BODY,  LH_BODY   = 0.010, 1.66      # 자간 +1.0% · 행간 1.66
LS_SMALL, LH_SMALL  = 0.015, 1.45
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"          # 한국어
# 베트남어는 한국어 글꼴에 성조 글자가 없다 — 'công' 이 'c□ng' 으로 나왔다 (2026-08-30).
# 그런데 글자를 **가졌다고 제대로 그리는 것은 아니다**: Avenir 는 U+1EA5(ấ) 를 그릴 때
# 성조를 오른쪽으로 밀어 'xuât́' 처럼 만든다. 눈으로 다섯 글꼴을 나란히 그려 보고 골랐다.
# Helvetica·Arial·Verdana 는 제자리에 찍는다.
FONT_VI, FONT_VI_IDX = "/System/Library/Fonts/Helvetica.ttc", 1   # index 1 = Bold
# 갈래마다 색을 달리한다. **색만으로 가르지 않는다** — 글자로도 갈래를 적는다(색각 배려)
CAT_COLOR = {"일자리": (33, 90, 160), "공장·산업": (120, 60, 20), "경제": (20, 90, 70),
             "사회": (130, 40, 90), "정치": (60, 60, 60), "문화·생활": (150, 90, 20)}
BG, FG, DIM = (250, 249, 246), (24, 26, 30), (110, 115, 125)


def font(sz, weight=0, vi=False):
    path = FONT_VI if vi else FONT
    for idx in ((FONT_VI_IDX, 0) if vi else (weight, 0)):
        try: return ImageFont.truetype(path, sz, index=idx)
        except Exception: pass
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", sz)


# PIL 은 **분해형(NFD) 글자의 성조를 합쳐 그리지 못한다** — 'sản xuất' 이 'sản xuât' 로 나왔다.
# 그리기 전에 반드시 NFC 로 모은다 (2026-08-30 검수).
nfc = lambda s: U.normalize("NFC", str(s))


def tw(dr, text, f, ls=0.0):
    """자간을 넣은 글줄의 실제 폭."""
    if not text: return 0
    return dr.textlength(text, font=f) + ls * f.size * (len(text) - 1)


class Rec:
    """그린 글자·선·도형을 **좌표째 기록**하는 ImageDraw 겉옷.
    2026-10-15 대표님 지적: 파워포인트에서 글자가 겹쳤다 — card_ppt.py 가 카드와 다른 고정 좌표에
    글상자를 놓고(제목 140px·본문 330px·대화 100px 간격) 글이 길면 아랫상자를 덮었다.
    그래서 카드를 구울 때 글자마다 **실제 찍힌 자리**를 img/card/bg/<ts>-<i>.json 에 남기고,
    파워포인트는 그 자리에 한 줄 한 상자로 얹는다 — 좌표가 카드와 같으니 겹칠 수가 없다."""
    def __init__(self, dr):
        self.dr, self.rec, self.mute = dr, [], False
    def __getattr__(self, k):
        return getattr(self.dr, k)
    def text(self, xy, text, font=None, fill=None, **kw):
        if not self.mute:
            self.rec.append({"k": "text", "x": xy[0], "y": xy[1], "t": text, "sz": font.size,
                             "idx": getattr(font, "index", 0), "vi": font.path == FONT_VI,
                             "fill": list(fill) if isinstance(fill, tuple) else fill, "ls": 0.0})
        self.dr.text(xy, text, font=font, fill=fill, **kw)
    def line(self, xy, fill=None, width=1):
        self.rec.append({"k": "line", "xy": list(xy), "fill": list(fill), "w": width}); self.dr.line(xy, fill=fill, width=width)
    def ellipse(self, xy, fill=None, **kw):
        self.rec.append({"k": "ellipse", "xy": list(xy), "fill": list(fill)}); self.dr.ellipse(xy, fill=fill, **kw)
    def rounded_rectangle(self, xy, radius=0, fill=None, **kw):
        self.rec.append({"k": "rrect", "xy": list(xy), "r": radius, "fill": list(fill)}); self.dr.rounded_rectangle(xy, radius, fill=fill, **kw)


def dtext(dr, xy, text, f, fill, ls=0.0):
    """자간을 넣어 그린다. 자간이 0이면 한 번에 그린다(글꼴의 커닝을 살린다).

    자간을 줄 때는 글자를 하나씩 찍는다. **베트남어에는 쓰지 마라** — 성조가 붙은
    글자를 낱자로 쪼개면 부호가 어긋난다. 한국어·숫자에만 쓴다."""
    if not ls:
        dr.text(xy, text, font=f, fill=fill); return
    rec = getattr(dr, "rec", None)          # 자간 글줄은 낱자로 찍으므로 **한 줄로** 기록한다
    if rec is not None:
        rec.append({"k": "text", "x": xy[0], "y": xy[1], "t": text, "sz": f.size,
                    "idx": getattr(f, "index", 0), "vi": f.path == FONT_VI,
                    "fill": list(fill) if isinstance(fill, tuple) else fill, "ls": ls})
        dr.mute = True
    x, y = xy
    step = ls * f.size
    for ch in text:
        dr.text((x, y), ch, font=f, fill=fill)
        x += dr.textlength(ch, font=f) + step
    if rec is not None:
        dr.mute = False


def wrap_balanced(dr, text, f, width, ls=0.0):
    """줄을 **고르게** 나눈다.

    그냥 나누면 마지막 줄에 서너 글자만 남는 일이 잦다('…바랍니다' 다음 줄에 '.' 하나).
    줄 수를 그대로 둔 채 폭을 조금씩 좁혀 보고, 마지막 줄이 가장 긴 나눔을 고른다.
    글꼴을 줄이지 않고도 외톨이 줄이 사라져 **큰 글씨를 유지**할 수 있다."""
    base = wrap(dr, text, f, width, ls)
    if len(base) < 2:
        return base
    best = base
    for k in range(95, 74, -3):                     # 폭을 95% → 76% 로 좁혀 본다
        got = wrap(dr, text, f, width * k / 100, ls)
        if len(got) != len(base):                   # 줄 수가 늘면 그만
            break
        if len(got[-1].strip()) > len(best[-1].strip()):
            best = got
    return best


# 우리말에서 **앞말에 붙어야 뜻이 이어지는 말**들.
# 이런 말 앞에서 줄을 끊으면 '좁은 집에 / 머무는' 처럼 읽는 흐름이 끊긴다.
STICKY = ('것', '수', '때', '중', '뒤', '앞', '후', '전', '등', '및', '더', '못',
          '있어요', '있죠', '있다', '없어요', '없다', '해요', '돼요', '거예요',
          '한다', '된다', '위해', '통해', '대해', '따라', '보다', '만큼', '동안')


def _stick(prev, word):
    """앞 낱말과 붙여 두어야 읽기 좋은가"""
    w = word.strip()
    if not w:
        return False
    if w in STICKY or (len(w) <= 2 and w[-1] in "은는이가을를의에도만"):
        return True
    # 숫자 뒤의 단위 (5억 / 달러 처럼 끊기지 않게)
    if prev and prev[-1].isdigit() and w[0] in "억만천원동명개년월일":
        return True
    return False


def wrap(dr, text, f, width, ls=0.0):
    """글자 폭을 재서 줄을 나눈다.

    **띄어쓰기에서 끊는 것이 먼저다.** 글자 단위로만 끊으면 '늘었습니 / 다.' 처럼
    낱말 한가운데가 갈라진다 (2026-09-02 실측, 카드에 그대로 찍혀 나갔다).
    한 어절이 통째로 한 줄보다 길 때만 글자 단위로 쪼갠다."""
    out, line = [], ""
    ws2 = str(text).split(" ")
    for wi, word in enumerate(ws2):
        cand = (line + " " + word) if line else word
        if tw(dr, cand, f, ls) <= width:
            line = cand; continue
        # 다음 낱말이 앞말에 붙어야 하면, 앞 낱말까지 함께 다음 줄로 내린다
        if line and _stick(line.split(" ")[-1], word) and " " in line:
            head, _, tail = line.rpartition(" ")
            out.append(head); line = (tail + " " + word).strip(); continue
        if line:
            out.append(line); line = ""
        # 어절 하나가 한 줄보다 길면 그때만 글자로 쪼갠다
        if tw(dr, word, f, ls) <= width:
            line = word; continue
        for ch in word:
            t = line + ch
            if tw(dr, t, f, ls) > width and line:
                out.append(line); line = ch
            else:
                line = t
    if line: out.append(line)
    return out


def wrap_title(dr, text, f, width, ls=0.0):
    """제목은 **뜻이 끊기는 곳**에서 나눈다 (대표님 지적 2026-09-02).

    나쁨:  베트남 커피시장, 작년 시장 규모 5.5억
           달러…2035년 10.3억 달러 연평균 6.5% 성장 전망
    좋음:  베트남 커피시장, 작년 시장 규모 5.5억 달러…
           2035년 10.3억 달러 연평균 6.5% 성장 전망

    '…'·','·'·' 뒤가 끊어 읽는 자리다. 거기서 먼저 나눠 보고,
    그래도 안 들어가면 그때 낱말 단위로 접는다."""
    import re as _r
    txt = str(text).strip()
    # 끊는 자리는 '…'·'·' 뒤, 그리고 **뒤에 띄어쓰기가 오는** ',' 뒤다.
    # 2026-09-23: 예전에는 모든 쉼표 뒤에서 끊고 조각을 " " 로 이어 붙여서, 숫자 속 쉼표가
    # 갈라져 '2,928대' 가 카드에 '2, 928대' 로 찍혔고 '…' 뒤에도 없던 띄어쓰기가 생겼다.
    # 이제 원문의 띄어쓰기를 그대로 두고 자른다(붙여 쓴 '…올해' 는 붙어 있는 채로).
    parts = [x for x in _r.split(r"(?<=[…·])|(?<=,)(?=\s)", txt) if x.strip()]
    out, line = [], ""
    for pt in parts:
        cand = (line + pt) if line else pt.lstrip()
        if tw(dr, cand, f, ls) <= width:
            line = cand
        else:
            if line:
                out.append(line.rstrip())
            pt = pt.lstrip()
            if tw(dr, pt, f, ls) <= width:
                line = pt
            else:
                got = wrap(dr, pt, f, width, ls)
                out += got[:-1]; line = got[-1] if got else ""
    if line:
        out.append(line.rstrip())
    return out or [""]


def wrap_sent(dr, text, f, width, ls=0.0):
    """**한 줄에 한 문장만.** 두 문장이 한 줄을 나눠 쓰면 어디서 끊어 읽을지 헷갈린다
    (대표님 지시 2026-09-02: "가급적 2문장이 1줄을 공유하지 않도록").
    문장이 한 줄에 안 들어갈 때만 그 문장 안에서 접는다."""
    import re as _r
    out = []
    for sent in [x for x in _r.split(r"(?<=[.!?…])\s+", str(text)) if x.strip()]:
        out += wrap(dr, sent.strip(), f, width, ls)
    return out or [""]


def bg_image(prompt, seed):
    """배경 그림 — 사람·손·글자가 안 나오게 **긍정문으로만** 적는다."""
    body = json.dumps({"prompt": prompt, "steps": 4, "shift": 1, "cfg_scale": 1,
                       "width": 768, "height": 768, "seed": seed,
                       "sampler_name": "Euler A Trailing"}).encode()
    r = urllib.request.urlopen(urllib.request.Request(API, body, {"Content-Type": "application/json"}), timeout=300)
    import base64
    return Image.open(io.BytesIO(base64.b64decode(json.loads(r.read())["images"][0]))).convert("RGB")


# 기사 출처 — 카드 아래에 **반드시** 적는다 (대표님 지시 2026-09-01 "출처는 아래에 표시해줘 무조건").
# 출처를 밝힌다고 남의 글을 쓸 권리가 생기는 것은 아니다. 다만 우리는 사실만 가져와
# 새로 쓰므로, 어디서 온 사실인지 밝히는 것이 정당한 인용의 요건에 가깝고 예의이기도 하다.
SRC_NAME = {
    "insidevina.com": "인사이드비나",
    # 2026-09-23: 아래 셋이 이름표에 없어 카드 아래에 'vietnamkoreatimes.com' 주소가 그대로 찍혔다
    "vietnamkoreatimes.com": "베트남코리아타임즈",
    "chaovietnam.co.kr": "씬짜오베트남",
    # 2026-10-26: 한국 본사 언론 보충(2026-10-19~)이 이름표에 없어 'yna.co.kr'·'fnnews.com' 주소가 찍혔다
    "yna.co.kr": "연합뉴스", "fnnews.com": "파이낸셜뉴스", "ajunews.com": "아주경제", "mt.co.kr": "머니투데이",
    "asiatoday.co.kr": "아시아투데이", "hankyung.com": "한국경제", "mk.co.kr": "매일경제", "stock.mk.co.kr": "매일경제", "biz.chosun.com": "조선비즈",
    "edaily.co.kr": "이데일리", "sedaily.com": "서울경제", "biz.heraldcorp.com": "헤럴드경제", "heraldk.com": "헤럴드경제", "newspim.com": "뉴스핌",
    "goodmorningvietnam.co.kr": "굿모닝베트남미디어",
    "vnexpress.net": "VnExpress",
    "tuoitre.vn": "Tuổi Trẻ",
    "thanhnien.vn": "Thanh Niên",
    "vietnamnews.vn": "Vietnam News",
    "vietnamplus.vn": "VietnamPlus",
    # **한글로 적는다.** 아래 줄은 한국어 글꼴로 그려서 성조 글자가 깨진다
    # ('Dân Trí' 가 'D□n Tr□' 로 찍혔다, 2026-09-02 실측)
    "dantri.com.vn": "전찌(Dan Tri)",
    "e.vnexpress.net": "VnExpress",
    "vnexpress.net": "VnExpress",
    "tuoitre.vn": "뚜오이째(Tuoi Tre)",
    "thanhnien.vn": "타인니엔(Thanh Nien)",
    "laodong.vn": "라오동(Lao Dong)",
}


def source_of(d):
    """기사 주소에서 매체 이름을 뽑는다. 모르는 곳이면 주소 그대로 적는다."""
    import urllib.parse
    host = urllib.parse.urlparse(d.get("u") or "").netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    return SRC_NAME.get(host, host)


def foot(dr, d, f, pad):
    """카드 아래 한 줄 — 만든 곳 · 날짜 · 출처"""
    src = source_of(d)
    # 날짜는 **기사 날짜가 아니라 카드를 펴낸 날**이다 (대표님 지시 2026-09-01
    # "날짜는 오늘 날짜로 하고"). 아침에 도는 일은 전날 기사로 오늘 카드를 만든다 —
    # 기사 사이트는 낮에 올리므로 아침에 완성돼 있는 것은 어제 하루치뿐이다.
    t = "짜오짜오 · " + (d.get("pub") or d.get("ts", "")) + ("  ·  출처 " + src if src else "")
    dtext(dr, (pad, H - 56), t, f, DIM, LS_SMALL)



def card1(d, bg, bgsave=None, force_sz=None, sizeonly=False):
    """첫 장 — 본문이 **카드를 가득** 채운다. 그림은 뒤에서 은은히 받쳐 주는 바탕이다.

    대표님 지시 (2026-08-31): "글자는 화면 가득 채워줘야지. 8줄 내외로.
                              배경에 글이 가려지지 않도록 잘해봐. 글배경을 넣든가"
    그래서 그림 위에 **카드 전체를 덮는 밝은 막**(92%)을 씌운다. 그림은 무늬처럼만 남고
    글은 어디에 놓이든 또렷하다 — 글이 그림에 걸려 안 읽히는 일이 아예 생기지 않는다.
    줄 간격은 남는 자리를 나눠 갖도록 **늘려서** 마지막 줄이 카드 아래에 닿게 한다."""
    im = Image.new("RGB", (W, H), BG)
    f_cat, f_t, f_s = font(30, 1), font(50, 1), font(24)
    PAD = 62
    TOP_TITLE = 152
    BOTTOM = H - 96                      # 만든이 줄 위까지가 글자리

    probe = ImageDraw.Draw(im)
    # 카드에 얹을 제목 — 원문이 카드에 안 들어갈 만큼 길 때만 tools/card_title.py 가
    # 다듬어 둔 것을 쓴다. 없으면 원문 그대로다 (제목은 저작물성이 낮아 그대로 써도 된다).
    title = d.get("title_card") or d["title"]
    t_lines = wrap_title(probe, nfc(title), f_t, W - PAD * 2, LS_TITLE)[:3]
    lh_t = int(f_t.size * LH_TITLE)
    y_body = TOP_TITLE + len(t_lines) * lh_t + 30
    room = BOTTOM - y_body

    # 본문 글꼴을 **자리에 맞춰 키운다** — 남는 자리를 줄 간격으로만 늘리면
    # 글자는 작은데 줄만 띄엄띄엄해져 오히려 허전하다. 들어가는 한 가장 큰 글꼴을 쓴다.
    # 10줄 요약이 없으면 **카드를 만들지 않는다.** intro 로 때우면
    # 두세 줄짜리 빈약한 카드가 나간다 (대표님 지적 2026-09-02).
    body = d.get("sum5") or []
    if len(body) < 7:  # 2026-09-15: 4→7 (10줄 기준으로 맞춤)
        return None
    def lay(sz):
        fb = font(sz)
        lines, orphan = [], False
        for para in body:
            got = wrap_sent(probe, nfc(para), fb, W - PAD * 2, LS_BODY)
            # 외톨이 줄 — 마지막 조각이 서너 글자뿐이면 보기 흉하다('…바랍니다' 다음 줄에 '.' 하나)
            if len(got) > 1 and len(got[-1].strip()) <= 5: orphan = True
            # (줄, 이어지는 줄인가) — 이어지는 줄은 들여써야 새 문장으로 안 읽힌다
            lines += [(ln, i > 0) for i, ln in enumerate(got)]
        return fb, lines, orphan, len(lines) * int(sz * LH_BODY) <= room

    # **하루치 카드는 모두 같은 글자 크기여야 한다** (대표님 지적 2026-09-02
    # "글자 크기가 카드뉴스마다 다른데?"). main 이 먼저 열두 편을 재서 가장 작은 크기를
    # 정하고, 그 크기로 다시 굽는다. force_sz 가 그 크기다.
    SIZES = (force_sz,) if force_sz else (38, 36, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24)
    cands = [lay(sz) for sz in SIZES]
    # ① **한 문장이 한 줄에 들어가는** 것 중 가장 큰 글꼴을 먼저 고른다
    #    (대표님 지시 2026-09-02 "2문장이 1줄을 공유하지 않도록" — 뒤집으면
    #     한 문장이 두 줄로 접히는 것도 읽기 나쁘다. 54줄 중 48줄이 접혔다)
    body_n = len([x for x in body if str(x).strip()])
    pick = next((c for c in cands if c[3] and len(c[1]) == body_n), None)
    # ② 그것이 없으면 자리에 들어가고 외톨이 줄도 없는 것
    pick = pick or next((c for c in cands if c[3] and not c[2]), None)
    # ③ 없으면 자리에 들어가기만 하는 것 중 가장 큰 것
    pick = pick or next((c for c in cands if c[3]), None)
    # ③ 그것도 없으면 가장 작은 글꼴로 넣고 넘치는 줄은 자른다
    if not pick:
        fb, lines, _, _ = cands[-1]
        pick = (fb, lines[:max(1, int(room / (fb.size * LH_BODY)))], False, True)
    f_b, b_lines = pick[0], pick[1]
    if sizeonly:            # 재기만 하고 굽지 않는다
        return f_b.size
    # 그러고도 남는 자리는 줄 사이에 고루 나눈다 (너무 벌어지지 않게 상한 1.95배)
    lh_b = int(room / max(1, len(b_lines)))
    lh_b = max(int(f_b.size * LH_BODY), min(lh_b, int(f_b.size * 2.45)))

    if bg:
        im.paste(bg.resize((W, H)), (0, 0))
        # 카드 전체를 덮는 밝은 막 — 그림은 무늬로 남고 글은 어디서나 읽힌다
        veil = Image.new("RGB", (W, H), BG)
        # 막을 조금 걷어 그림이 보이게 (대표님 지시 2026-09-02 '너무 희미함')
        im.paste(veil, (0, 0), Image.new("L", (W, H), 205))
        # 아래쪽은 조금 더 걷어 그림이 살아 있게 둔다 (막이 옅어지는 만큼 글도 아래에서 끝난다)
        g = Image.new("L", (1, H), 0)
        for y in range(H):
            g.putpixel((0, y), 0 if y < BOTTOM - 40 else min(60, (y - (BOTTOM - 40))))
        im.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), g.resize((W, H)))

    # 글자를 얹기 **직전** 모습을 남긴다 — 파워포인트가 이것을 깔고 글은 글상자로 얹는다
    # (PPT 는 webp 를 못 읽어서 png 로 쓴다). tools/card_ppt.py 참고
    if bgsave:
        bgsave.parent.mkdir(parents=True, exist_ok=True)
        im.save(bgsave, "PNG")

    dr = Rec(ImageDraw.Draw(im))             # 파워포인트용으로 글자 자리를 기록한다
    im.layout = dr.rec
    cat = d.get("cat") or "소식"
    c = CAT_COLOR.get(cat, (60, 60, 60))
    cw = tw(dr, nfc(cat), f_cat, LS_SMALL)
    dr.rounded_rectangle([PAD, 58, PAD + cw + 48, 114], 28, fill=c)
    dtext(dr, (PAD + 24, 68), nfc(cat), f_cat, (255, 255, 255), LS_SMALL)
    y = TOP_TITLE
    for ln in t_lines:
        dtext(dr, (PAD, y), nfc(ln), f_t, FG, LS_TITLE); y += lh_t
    # 줄 간격 상한에 걸려 남은 자리는 위아래로 나눈다 — 아래가 텅 비는 것을 막는다
    y = y_body + max(0, (room - lh_b * len(b_lines))) // 3   # 남는 자리는 아래에 더 준다
    # 2026-10-08 대표님 지적(빈그룹 지하철 카드): 배경 그림의 노란 선이 마지막 줄 글자 밑에 밑줄처럼 비쳤다.
    # 막을 전체로 더 올리면 그림이 '너무 희미'해지므로(2026-09-02), 본문 **글자 모양대로만** 번지는
    # 연한 후광을 글자 밑에 깐다. 그림은 글 밖에서 그대로 살아 있다.
    if bg:
        from PIL import ImageFilter
        mk = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mk); hy = y
        for ln, cont in b_lines:
            dtext(md, (PAD + (26 if cont else 0), hy), nfc(ln), f_b, 255, LS_BODY); hy += lh_b
        mk = mk.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.85))
        im.paste(Image.new("RGB", (W, H), BG), (0, 0), mk)
    for ln, cont in b_lines:
        dtext(dr, (PAD + (26 if cont else 0), y), nfc(ln), f_b, (38, 42, 50), LS_BODY); y += lh_b
    foot(dr, d, f_s, PAD)
    return im


USED_W = set()      # 오늘 이미 카드에 실은 낱말 (기사끼리 겹치지 않게)
USED_BG = set()     # 오늘 이미 쓴 배경 그림 씨앗


def card2(d):
    """둘째 장 — 낱말 여섯 + **그 기사의 대화 두 줄.**

    대표님 지시 (2026-09-01): "단어 6개 밑에 문장 2개 넣어봐. 대화가 되는 문장으로.
    (대화만 봐도 어떤 기사 내용이구나를 대충 알 수 있도록)"
    대화는 news_lesson.py 가 기사마다 만들어 둔 것을 그대로 쓴다.

    쏠림도 고쳤다 — 오른쪽 칸 뜻이 짧아 오른쪽이 휑했다. 좌우 여백을 키우고
    두 칸을 안쪽으로 모아 덩어리가 가운데 오게 했다."""
    im = Image.new("RGB", (W, H), BG)
    dr = Rec(ImageDraw.Draw(im))             # 파워포인트용으로 글자 자리를 기록한다
    im.layout = dr.rec
    f_h, f_vi, f_kr, f_ko, f_s = font(34, 1), font(44, vi=True), font(25), font(29), font(24)
    f_dvi, f_dko, f_who = font(29, vi=True), font(26), font(23, 1)
    f_dkr = font(23)          # 문장 아래 한글 발음
    PAD, GAP = 84, 56                       # 여백을 키워 덩어리를 가운데로
    COL = (W - PAD * 2 - GAP) // 2

    # '이 기사에서 배울 말' 제목은 2026-09-01에 뺐었는데, 2026-09-16에 다시 넣었다
    # (대표님 지적: "문장 아래에 빈 공간이 많다 — 단어 위에 제목 한 줄 넣어라").
    dtext(dr, (PAD, 18), "이 기사에 나오는 단어", font(29, 1), FG, LS_TITLE)

    # 다른 기사에 이미 쓴 낱말은 **뒤로 민다** (대표님 지시 2026-09-02:
    # "다른 기사와 낱말·문장·그림이 가급적 겹치지 않게"). 모자라면 그냥 쓴다 — 필수는 아니다.
    ws = list(d.get("words") or [])
    ws.sort(key=lambda w: 1 if nfc(w.get("vi", "")).lower() in USED_W else 0)
    words = ws[:6]        # 카드에는 여섯 개만 (대표님 지시)
    for w in words:
        USED_W.add(nfc(w.get("vi", "")).lower())
    # **낱말은 위쪽에 모아 붙이고, 남는 자리는 문장에 준다**
    # (대표님 지적 2026-09-02 "단어는 널널한데 문장은 너무 좁다").
    ROW = 158
    WORDS_TOP = 76                          # 위에 넣은 제목 줄만큼 아래로 민다
    for i, w in enumerate(words):
        cx = PAD + (i % 2) * (COL + GAP)
        cy = WORDS_TOP + (i // 2) * ROW
        vi = nfc(w["vi"])
        fv = f_vi
        for sz in (44, 40, 36, 32, 28):
            fv = font(sz, vi=True)
            if dr.textlength(vi, font=fv) <= COL: break
        dr.text((cx, cy), vi, font=fv, fill=FG)
        # **발음은 늘 우리 도구가 만든다.** AI 가 준 kr_read 는 쓰지 않는다 —
        # 한글이기만 하면 통과돼 điện→[디에트]·sản xuất→[산 수트] 가 카드에 찍혔다
        # (2026-09-02 실측). 같은 글자면 늘 같은 결과라야 검산이 된다.
        kr = vi_kr.word(w["vi"]) or (w.get("kr_read") or "")
        dtext(dr, (cx, cy + fv.size + 8), "[" + kr + "]", f_kr, DIM, LS_SMALL)
        for j2, ln in enumerate(wrap(dr, nfc(w["ko"]), f_ko, COL, LS_BODY)[:1]):
            dtext(dr, (cx, cy + fv.size + 48), ln, f_ko, (48, 52, 60), LS_BODY)

    # ── 대화 두 줄 — 이것만 봐도 무슨 기사인지 안다.
    #    자리가 모자라면 **글씨를 줄여서라도 발밑 출처와 겹치지 않게** 한다
    #    (전에는 마지막 한글 줄이 출처 줄에 붙어 찍혔다, 2026-09-02 실측).
    lines = ((d.get("dialog") or {}).get("lines") or [])[:2]
    if lines:
        TOP = WORDS_TOP + ((len(words) + 1) // 2) * ROW + 26      # 낱말 아래
        BOT = H - 108                                       # 출처 줄 위

        def draw_dialog(scale, do_draw, y0=TOP):
            """대화를 그린다(또는 재기만 한다). 끝난 y 를 돌려준다."""
            fv2 = font(int(29 * scale), vi=True)
            fk2 = font(int(23 * scale))
            fo2 = font(int(26 * scale))
            fw2 = font(int(23 * scale), 1)
            fh2 = font(int(34 * scale), 1)
            lv, lk, lo = int(38 * scale), int(30 * scale), int(34 * scale)
            y = y0
            if do_draw:
                dr.line([PAD, y - 22, W - PAD, y - 22], fill=(226, 226, 222), width=3)
                dtext(dr, (PAD, y), "이 기사로 나누는 말", fh2, FG, LS_TITLE)
            y += int(62 * scale)
            for ln in lines:
                who = (ln.get("who") or "").strip() or "A"
                tx, vw = PAD + 54, W - (PAD + 54) - PAD
                if do_draw:
                    cw = dr.textlength(who, font=fw2)
                    dr.ellipse([PAD, y + 2, PAD + 38, y + 40], fill=(226, 228, 233))
                    dr.text((PAD + 19 - cw / 2, y + 9), who, font=fw2, fill=(70, 74, 82))
                vl = wrap(dr, nfc(ln.get("vi") or ""), fv2, vw)[:2]
                if do_draw:
                    for k, t in enumerate(vl):
                        dr.text((tx, y + 6 + k * lv), t, font=fv2, fill=FG)
                # 2026-10-08: 성조가 겹겹이 붙은 글자(Rồi·nhiều)의 부호가 윗줄에 닿을 듯해 위 6px·아래 6px 더 띄운다
                yy = y + len(vl) * lv + 10
                kr = vi_kr.word(nfc(ln.get("vi") or "")) or ""
                if kr:
                    kl = wrap(dr, "[" + kr + "]", fk2, vw, LS_SMALL)[:2]
                    if do_draw:
                        for k, t in enumerate(kl):
                            dtext(dr, (tx, yy + k * lk), t, fk2, DIM, LS_SMALL)
                    yy += lk * len(kl) + 2
                kol = wrap(dr, nfc(ln.get("ko") or ""), fo2, vw, LS_BODY)[:2]
                if do_draw:
                    for k, t in enumerate(kol):
                        dtext(dr, (tx, yy + k * lo), t, fo2, (78, 82, 90), LS_BODY)
                y = yy + lo * max(1, len(kol)) + int(30 * scale)
            return y

        sc = next((x for x in (1.0, 0.94, 0.88, 0.82, 0.76, 0.7)
                   if draw_dialog(x, False) <= BOT), 0.7)
        # 2026-09-16: 늘 TOP 에 붙여 그려서 **문장 아래에 빈 공간이 많다**는 지적이
        # 나왔다(대표님) — 남는 자리(slack)의 절반만큼 아래로 밀어 위아래 가운데로 둔다.
        end_y = draw_dialog(sc, False)
        slack = max(0, BOT - end_y)
        draw_dialog(sc, True, y0=TOP + slack // 2)

    foot(dr, d, f_s, PAD)
    return im


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--day", default=""); a.add_argument("--limit", type=int, default=10)  # 2026-09-16: 5→10 (하루 목표 7건 근거로 상향)
    a.add_argument("--nobg", action="store_true")
    a.add_argument("--pub", default="")      # 카드에 찍을 '펴낸 날'. 안 주면 오늘
    # 2026-09-30: 펴낸 날 하나가 ts 여러 날(예: 월요일=금+주말)을 묶을 때, --day 를
    # ts 별로 나눠 여러 번 돌리면 **그때마다 DAY_SZ(글자 크기)를 따로 재서** 같은 날
    #카드끼리 글자 크기가 달라질 수 있다. --select-pub 은 ts 상관없이 '펴낸 날'
    # 하나로 한 번에 걸러 한 번만 돈다 — 크기가 한 번에 통일된다.
    a.add_argument("--select-pub", default="")
    a = a.parse_args()
    D = json.loads((R / "data" / "news_days.json").read_text(encoding="utf-8"))["days"]
    if a.select_pub:
        D = [d for d in D if (d.get("pub") or "") == a.select_pub]
    elif a.day:
        D = [d for d in D if d.get("ts") == a.day]
    else:
        last = max((d.get("ts") or "") for d in D)
        D = [d for d in D if d.get("ts") == last]
    # 2026-09-16: "이미 pub 있는 것만 남긴다"던 줄을 없앴다 — card_pick.py(별도 재선정
    # 도구)가 살아있던 시절엔 그게 "일부러 고른 것만 펴낸다"는 뜻이었지만, 지금 실제
    # 파이프라인은 card_news.py 가 첫 처리 때 스스로 pub 을 찍는다. 그래서 같은 날
    # 기사를 나눠 여러 번 돌리면(예: 열 줄 풀이가 일부만 먼저 끝났을 때) **먼저 pub
    # 찍힌 것만 남고 방금 준비된 나머지가 통째로 빠지는** 사고가 났다(실측 확인 —
    # 환율상승·전기차만 남고 출장준비·도시개발·공장수출이 빠짐). ts 로 이미 그 날로
    # 좁혔으니 더 거를 이유가 없다.
    D = D[:a.limit]
    from datetime import datetime, timezone, timedelta
    # 자료에 이미 찍힌 펴낸날을 그대로 쓴다 (card_pick 이 찍는다).
    # --pub 을 주면 그것이 이긴다.
    pub = a.pub or a.select_pub or (D[0].get("pub") if D and D[0].get("pub") else
                    datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d"))
    for d in D:
        d["pub"] = d.get("pub") or pub                        # 내보내기·파워포인트도 같은 날짜를 쓴다
    # 펴낸 날을 자료에 적어 둔다 — card_export.py 가 이 날짜로 폴더를 만든다
    _f = R / "data" / "news_days.json"
    _j = json.loads(_f.read_text(encoding="utf-8"))
    _by = {(x.get("ts"), x.get("title")): i for i, x in enumerate(D, 1)}
    for x in _j["days"]:
        if (x.get("ts"), x.get("title")) in _by:
            x["pub"] = pub
            # 그림 번호를 적어 둔다(2026-10-19) — news-bot 이 날마다 주제순으로 다시 정렬해서
            # 목록 자리로 세면 앱·내보내기가 다른 기사 그림을 붙였다. 앱(cardNo)·card_export·card_ppt 가 이 번호를 쓴다.
            x["card"] = _by[(x.get("ts"), x.get("title"))]
    _f.write_text(json.dumps(_j, ensure_ascii=False, indent=1), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"카드뉴스 {len(D)}편 × 2장", flush=True)
    # ── 먼저 열두 편을 **재기만** 한다. 가장 작은 크기가 오늘의 크기다.
    szs = [z for z in (card1(d, None, None, sizeonly=True) for d in D) if isinstance(z, int)]
    DAY_SZ = min(szs) if szs else 30
    print(f"오늘의 본문 글자 크기: {DAY_SZ} (잰 값 {sorted(set(szs))})", flush=True)
    made = []
    for i, d in enumerate(D, 1):
        bg = None
        if not a.nobg:
            # 배경은 **사람·손·글자 없는 장면**만. 갈래에 맞춘 사물 풍경으로.
            # 갈래마다 장면을 **여럿** 두고 기사별로 고른다.
            #   2026-08-31: 장면과 씨앗을 갈래 이름 하나로만 정해서, 같은 갈래 기사 둘이
            #   **완전히 똑같은 그림**을 썼다(삼성전자 카드와 나이키 카드의 배경이 한 장이었다).
            #   씨앗도 기사(제목)에서 뽑아 같은 장면이라도 다른 그림이 나오게 한다.
            # **소재를 먼저 본다.** 갈래로만 고르면 커피 기사에 은행 건물이 깔린다
            # (대표님 지적 2026-09-02 "커피 기사의 뒷 배경그림은 안 맞는 듯").
            # 2026-09-23: 아래 여덟 줄을 맨 위에 더했다. 5일치를 손으로 만들며 그림이 글과 안 맞는
            # 것을 잡았다 — 폭우 기사에 아파트, 화재 기사에 아파트, 차량호출 기사에 조립 공장이
            # 깔렸다. 위에 놓아야 아래의 넓은 낱말('주택'·'전기차')보다 먼저 걸린다.
            SUBJECT = [
                # 2026-12-14 보탬: 센트럴 리테일·태국 배당·수협 선원은 갈래 기본, 주택개발사 빚은 '금융'에 걸려 동전, 사파 창업·떤손녓 자동심사는 '관광'에 걸려 바닷가, 푸꾸옥 공사는 APEC 회의장, 생선요리는 항구가 될 판이었다
                (["센트럴 리테일"], "a bright supermarket aisle with shelves of groceries and a cart"),
                (["배당"], "a tall glass of golden beer with foam on a wooden bar counter"),
                (["선원"], "a small fishing boat at sea with crew working on deck under a clear sky"),
                (["주택개발"], "high-rise apartment buildings under construction with tower cranes"),
                (["사파"], "misty green terraced rice fields in the mountains at sunrise"),
                (["자동출입국"], "a bright modern airport arrival hall with glass gates and travelers walking"),
                (["푸꾸옥 공항"], "a modern glass airport terminal under construction with cranes near the sea"),
                (["직장인 건강"], "an office desk with a laptop and an ergonomic chair beside a sunny window"),
                (["생선요리"], "a sizzling pan of yellow turmeric grilled fish with fresh dill and herbs"),
                # 2026-12-11 보탬: 마산 고용주상·테크페스트·신설 법인·총리 투자 방향·출국금지는 갈래 기본, 야근 설문은 '중소기업'에 걸려 작업장, 은행 이익 목표는 증시와 같은 동전 장면이 될 판이었다
                (["야근"], "a modern open office at night with desk lamps glowing over empty desks"),
                (["올해의 고용주"], "a group of smiling young office workers in a bright modern meeting room"),
                (["테크페스트"], "a lively outdoor tech fair with white tents along a lakeside walking street"),
                (["신설 법인"], "a newly opened small office with boxes and fresh plants near a sunny window"),
                (["고부가가치", "투자 방향"], "a clean high tech factory floor with robotic arms and soft blue light"),
                (["출국금지"], "an airport departure hall with rows of seats and large windows at dawn"),
                (["이익 목표"], "a calculator and a small stack of coins beside a potted plant on a wooden desk"),
                # 2026-12-10 보탬: 외국인 근로자·라오스 전력·공시지가·하노이 더위는 갈래 기본, 삼성메디슨 취업기는 '캄보디아'에 걸려 국경 트럭, 대학 강사·영어학원은 둘 다 같은 교실, 무역협정·수출은 둘 다 같은 항구가 될 판이었다
                (["외국인 근로자"], "rows of sewing machines in an empty garment factory under bright lights"),
                (["삼성메디슨"], "a modern ultrasound machine in a clean bright hospital room"),
                (["외국인 강사"], "a large university lecture hall with empty seats and warm lights"),
                (["공시지가"], "a quiet residential neighborhood with small houses and green trees seen from above"),
                (["라오스 전력"], "power lines and an electric pylon crossing green mountains under a clear sky"),
                (["이상 고온", "34도"], "a blazing sun over hazy city rooftops on a hot afternoon"),
                (["상호무역협정"], "two large cargo ships passing on a calm sea under a wide blue sky"),
                # 2026-12-09 보탬: 물리학자 귀국·호치민 세입·부가세·타이어코드 공장은 갈래 기본, 문화산업은 '키우기'의 '우기'에 걸려 빗길 장면, 요구불예금은 증시와 같은 동전 장면이 될 판이었다
                (["물리학자", "인재 영입"], "a physics laboratory with a laser optics table and lab equipment in soft light"),
                (["세입"], "an aerial view of a dense modern city skyline along a river at sunset"),
                (["부가가치세"], "a shopping basket full of groceries on a bright kitchen counter"),
                (["타이어코드", "타이어"], "large spools of strong white fiber cord in a clean textile factory"),
                (["문화산업"], "a traditional water puppet stage with colorful puppets on a calm pond"),
                (["요구불예금"], "a bank card beside a smartphone and a few coins on a wooden table"),
                # 2026-12-08 보탬: 관광비자 불법취업·닌빈 공항은 '관광'에 걸려 해변이, 소매판매·디지털광고·트럼프타워·억만장자는 갈래 기본, 다낭 항공부품 공장은 카메라 모듈 장면이 될 판이었다
                (["관광비자", "불법취업"], "a small travel suitcase beside an office desk with a laptop near a bright window"),  # 여권·서류 장면은 가짜 글자가 그려졌다
                (["닌빈 국제공항", "international airport"], "a passenger airplane flying over green limestone mountains and a calm river"),
                (["소매판매", "소매 판매"], "a shopping cart in a bright supermarket aisle with colorful shelves"),
                (["디지털광고", "디지털 광고"], "a smartphone on a small tripod with a ring light beside a laptop on a desk"),
                (["트럼프타워", "초고층"], "a tall glass skyscraper rising beside a calm lake under a blue sky"),
                (["억만장자"], "a leather armchair and a wooden desk by a large window overlooking a city skyline"),
                (["항공부품", "항공 부품"], "polished metal aircraft parts on a clean factory workbench"),
                # 2026-12-07 보탬: 위성 인터넷·임대 공장·기업공개·인수합병·면허세·K팝 축제·태국 추격은 갈래 기본, 건설 채용 두 편은 같은 아파트 장면, 데이터센터는 로봇 팔 장면이 될 판이었다
                (["스타링크", "위성 인터넷"], "a white satellite dish antenna on a rooftop under a clear blue sky"),
                (["임대 공장", "기성 공장"], "a row of new empty warehouse factory buildings in a quiet industrial park"),
                (["기업공개"], "stacked coins and a rising line chart on a plain table"),
                (["인수합병"], "two businesspeople shaking hands across a meeting table in a bright office"),
                (["면허세"], "a calculator and stacks of coins on a wooden desk"),
                (["K팝 축제", "음악 축제"], "an outdoor concert stage with colorful lights and a cheering crowd at night"),
                (["태국 경제"], "a container port with cranes and cargo ships at sunrise"),
                (["빈콘스"], "construction workers in yellow helmets on a building site with tower cranes"),
                (["인력난"], "an engineer in a helmet looking at a bridge under construction"),
                (["데이터센터"], "rows of server racks with blue lights in a data center hall"),
                # 2026-12-04 보탬: 외자유치·설 상여금·영어 교사·점안제·달러 환율·신발 공장 태양광이 갈래 기본/겹친 장면으로 떨어졌다
                (["외자유치", "외국인 직접투자", "외국인직접투자"], "a new industrial park with modern factory buildings and cranes under a blue sky"),
                (["상여금"], "red lucky money envelopes beside peach blossom branches on a wooden table"),
                (["영어 교사", "영어 필수"], "a bright primary school classroom with small desks and colorful backpacks"),
                (["점안제"], "rows of small eye drop bottles on a clean pharmaceutical production line"),
                (["달러 환율"], "a glass jar of coins next to a small globe on a wooden desk"),
                (["신발 공장"], "a footwear factory floor with sewing stations and rows of sneakers"),
              # 2026-12-03 새벽(예약 작업): 버크셔 고용 기사가 원문 제목의 '화학'에 걸려 화학 공장이, 무형유산·밀린 사업·
              # 블록체인·텅스텐·억만장자 기사는 기본 배경이 될 판이었다. 글자를 부르는 장면(간판·화면)은 피했다.
              (["엔지니어"], "engineers working at computer desks in a bright open office"),
              (["므엉"], "a traditional wooden stilt house in a green mountain valley with morning mist"),
              (["밀린 사업"], "a construction site with tall cranes beside a city river"),
              (["블록체인"], "glowing network nodes connected by thin lines in dark blue space"),
              (["텅스텐"], "an open-pit mine with excavators under a cloudy sky"),
              (["팜녓브엉"], "a modern city skyline of tall towers at dusk"),
              # 2026-12-02 새벽(예약 작업): 호찌민 성장 기사가 'opportunity' 속 'port' 에 걸려 항구가, 카지노·노동허가·
              # 제조업 PMI·방산전시회가 기본 배경이 될 판이었다. 중국차 수입은 빈패스트 조립 라인과 겹쳐 따로 뒀다.
              (["두 자릿수 성장"], "shopping bags and wrapped gift boxes on a table under warm string lights"),
              (["카지노"], "a roulette wheel and stacks of colored chips on a green table"),
              (["노동허가"], "an engineer working on a laptop at a desk in a bright modern office"),
              (["제조업 PMI"], "workers in safety vests on a busy factory floor with machines"),
              (["방산"], "a military tank parked on an airfield under a clear sky"),
              (["중국차"], "rows of new cars parked in a large open lot under a blue sky"),
              # 2026-11-27 새벽(예약 작업): AI 기판 공장이 기본 배경, 은행 사칭 사기가 동전 차트, 전자신원이 회로 기판,
              # 빈그룹 인도 주택·호텔과 야간 관광열차가 해변에 걸릴 판이었다. 글자를 부르는 화면·간판은 넣지 않았다.
              (["전자신원"], "a fingerprint scanner device on a clean white desk in soft light"),
              (["사칭 사기"], "a smartphone with a blank glowing screen on a dark table beside a small metal padlock"),
              (["회로 기판", "AI 기판"], "green printed circuit boards stacked on a clean factory workbench"),
              (["인도 진출"], "a large housing construction site with tower cranes under a clear sky"),
              (["관광열차", "야간열차"], "a sleeper train passing through green terraced mountains at dusk"),
              # 2026-11-26 새벽(예약 작업): 국제금융센터 기사가 '회원사'의 '원사'에 걸려 직물 공장이, 체육단지 기사가
              # '선그룹'에 걸려 수영장이 깔릴 판이었다. 짱안은 맞는 줄이 없었고, 은행 기사 둘·건설사가 같은 장면에 몰렸다.
              (["배터리 저장"], "rows of large white energy storage containers beside solar panels on open land"),
              (["금융센터"], "a modern glass financial district skyline at dusk"),
              (["경기장", "체육단지"], "an empty large football stadium with a green pitch under evening floodlights"),
              (["짱안", "지질유산"], "limestone karst mountains rising from a calm river with small wooden boats"),
              (["경영진", "최고경영자"], "an empty boardroom with leather chairs around a long polished table"),
              (["부실채권"], "a heavy steel bank vault door slightly open in a quiet room"),
              (["호아빈 건설"], "a construction site with tall cranes and steel frames at sunrise"),
              # 2026-11-25 새벽(예약 작업): 원전 기사가 '철수'에 걸려 조립 라인이, 식당 폭발 기사가 '식당'에 걸려
              # 쌀국수 그릇이 깔릴 판이었다. 뗏 위로금·중소기업법·전기요금·이마트는 맞는 줄이 없었다.
              (["원전", "원자력"], "a nuclear power plant with cooling towers by the sea under a clear sky"),
              (["폭발"], "a quiet city street at dawn with fire trucks and flashing emergency lights"),
              (["위로금", "뗏 상여금"], "yellow apricot blossoms and a basket of fruit on a wooden table"),
              (["중소기업"], "a small tidy workshop with shelves and a wooden workbench"),
              (["전기요금", "전력법"], "power lines and an electric pylon against an evening sky"),
              (["이마트", "K-브랜드"], "a shopping cart in a bright supermarket aisle with colorful shelves"),
              # 2026-11-24 새벽(예약 작업): 목재칩이 '칩'에 걸려 회로기판이, 스마트건설이 '무역'(무역협회)에 걸려 항구가,
              # 레고 태양광이 '배터리'에 걸려 재활용통이 깔릴 판이었다. 보험사·단기 임대·AI 세미나·노무관리는 맞는 줄이 없었다.
              (["목재칩", "펠릿"], "piles of wood chips and stacked logs at a timber yard"),
              (["재생에너지", "태양광"], "rows of solar panels on a large factory roof under a blue sky"),
              (["스마트건설", "투티엠"], "a construction site with tower cranes and a concrete building frame at dawn"),
              (["AI 도입", "인공지능"], "a laptop beside a small white robot arm on a bright office desk"),
              (["생명보험", "보험사"], "a modern glass office tower against a blue sky"),
              (["단기 임대", "숙박용"], "a cozy furnished apartment bedroom with a suitcase by the bed"),
              (["안전보건", "노무관리"], "yellow safety helmets and reflective vests hanging on a factory wall"),
              (["부품 공장", "카메라 모듈"], "tiny camera modules and electronic parts on a clean factory bench"),
              # 2026-11-23 새벽(예약 작업): 화장품 수출상담·과일 수출이 '수출'에 걸려 항구가, 치과 의료관광·호텔 기사가 '관광'에
              # 걸려 해변이 깔릴 판이었고, 채용·방치 토지·금값·보석·스마트폰·APEC·출산율은 맞는 줄이 없었다.
              # 장면 문구엔 글자를 부르는 낱말을 넣지 않는다(11/20 'tax forms' 에서 TAX 글자가 그려졌다).
              (["선그룹"], "resort staff in white uniforms carrying towels beside a pool with palm trees"),  # 로비 장면은 가짜 간판 글자를 그렸다
              (["GS리테일", "K뷰티"], "skincare bottles and cosmetic jars neatly arranged on a shelf"),
              (["방치 토지", "놀리는 땅"], "an empty overgrown plot of land beside new buildings"),
              (["금값", "금괴"], "shiny gold bars stacked on a dark velvet cloth"),
              (["과일·채소", "두리안"], "a pile of durians, mangoes and dragon fruits at a market"),
              (["PNJ", "귀금속"], "a jewelry store display case with rings and necklaces"),
              (["스마트폰"], "several smartphones lying on a wooden desk"),
              (["호텔신라", "신라모노그램"], "a modern luxury hotel lobby with a lake view"),
              (["APEC"], "a large summit conference hall with rows of national flags"),
              (["출산율"], "a young mother holding a baby's hand in a sunny park"),
              (["임플란트", "치과"], "a clean modern dental clinic room with a dental chair"),
              # 2026-11-20 새벽(예약 작업): 일하기 좋은 기업 기사가 '오리온'에 걸려 과자 공장이, 박람회 기사가 '수출'에 걸려
              # 항구가 깔릴 판이었고, 세금 벌금·임대료 거리·식음료 시장·냉연강판·외국인 거주 신고는 맞는 줄이 없었다.
              (["일하기 좋은"], "a bright modern office with desks, plants and large windows"),
              (["세무번호", "세금 벌금"], "tax forms, a calculator and a pen on a wooden desk"),
              (["동커이", "임대료 세계"], "an elegant shopping street with boutique storefronts and trees"),
              (["박람회"], "exhibition booths with product displays in a bright hall"),
              (["식음료"], "coffee beans, rice and tropical fruits arranged on a wooden table"),
              (["냉연강판"], "rolls of steel coils stacked in a steel mill warehouse"),
              (["임시거주"], "a quiet apartment doorway with shoes and a small suitcase"),
              # 2026-11-13 새벽(예약 작업): K팝 시상식·로봇·LNG 발전·계절근로자 기사는 아무 줄에도 안 걸려 기본 배경이,
              # 정유 기사는 '화학'에, 호텔 예약 기술은 '여행' 해변에, 은행 자본금·부산은행은 증시와 같은 동전 그림에 걸릴 판이었다.
              (["골든디스크", "시상식"], "a concert stage with colorful lights over an empty arena"),
              (["로봇"], "industrial robot arms on a modern assembly line"),
              (["LNG"], "an LNG power plant with round gas tanks by the sea at dusk"),
              (["계절근로"], "green farm fields with a small greenhouse in the countryside"),
              (["정유"], "an oil refinery with distillation towers at sunset"),
              (["호텔 예약"], "a hotel lobby reception desk with a laptop and a bell"),
              (["자본금"], "a bank building facade with tall columns"),
              (["부산은행"], "a modern bank branch entrance on a city street"),
              # 2026-11-12 새벽(예약 작업): 사무실 임대가 '금융'에 걸려 동전 그림이, 라면 공장·마트 미국산·KFC 인수·
              # 화학단지·첨단 산업단지 기사는 아무 줄에도 안 걸려 갈래 기본 배경이 깔릴 판이었다.
              (["사무실", "오피스"], "a modern glass office tower against a clear sky"),
              (["라면"], "bowls of instant noodles on a factory packing line"),
              (["쇠고기", "미국산"], "a supermarket aisle with fresh produce and meat counters"),
              (["KFC", "피자헛"], "a fast food counter with fried chicken and pizza boxes"),
              (["화학"], "a chemical plant with storage tanks and pipes"),
              (["산업단지"], "rows of new factory buildings in an industrial park"),
              # 2026-11-11 새벽(예약 작업): 불꽃놀이 기사가 '문화의 날'에 걸려 미술관이, 오토바이 기사가 '택시'에 걸려
              # 전기차 충전소가, 호텔 AI 가전 기사가 '호텔'에 걸려 바닷가가, 가전 유통이 '전자'에 걸려 회로기판이 깔릴 판이었다.
              (["불꽃놀이"], "colorful fireworks over a river at night"),
              (["오토바이 기사", "오토바이 택시"], "a motorbike parked on a winding mountain road"),
              (["해상풍력", "풍력"], "offshore wind turbines in a calm blue sea"),
              (["가전 체험", "ai 가전"], "a modern hotel room with a smart TV and a refrigerator"),
              (["가전 유통"], "a home appliance store aisle with TVs and washing machines"),
              (["디지털경제", "디지털 경제"], "a laptop and a smartphone with shopping bags on a desk"),
              (["달러 정기 매입", "달러 매입"], "US dollar banknotes and Vietnamese dong notes on a table"),
              (["투자동아리"], "an empty university lecture hall with desks and a laptop"),
              # 2026-11-10 새벽(예약 작업): 공휴일 기사가 '상이군인'의 '군'에 걸려 전투기가, 취업박람회·한국어 교육·
              # 제조기업 포럼이 '무역(관·협회)'에 걸려 항구가, 증권 사기 기사가 '증권'에 걸려 동전 차트가 깔릴 판이었다.
              # 철강·과자 공장·텀블러·외국인 가족 생활비는 맞는 줄이 없어 갈래 기본이 깔릴 판이었다. 아홉을 맨 위에.
              (("취업박람회", "채용박람회"),
               "a job fair hall with company booths, empty chairs and small interview tables"),
              (("실무 한국어", "한국어 전공"),
               "a bright university classroom with desks, a whiteboard and open textbooks"),
              (("공휴일",),
               "a quiet sunny holiday street decorated with red flags and lanterns"),
              (("공장 규제", "제조기업 포럼"),
               "a factory floor with fire extinguishers, safety signs and yellow floor markings"),
              (("가짜 증권", "투자 사기", "사기 의혹"),
               "a laptop showing a trading website and several smartphones on a dark desk"),
              (("스테인리스", "철강", "강철"),
               "rolls of shiny stainless steel coils in a steel mill warehouse"),
              (("쌀과자", "과자 공장", "오리온"),
               "a snack factory line with packaged rice crackers on a conveyor belt"),
              (("텀블러",),
               "colorful insulated tumblers neatly displayed on shelves in a bright store"),
              (("미국인 가족", "생활비"),
               "a bright serviced apartment living room overlooking a city skyline"),
              # 2026-11-09 새벽(예약 작업): 한국 기업 잔류 기사가 '경영 지속 의사'의 '의사'에 걸려 병원 복도가,
              # 비상물자 기사는 맞는 줄이 없어 사회 기본(거리)이 깔릴 판이었다. 두리안은 항구 대신 과일로.
              (("철수", "잔류"),
               "a busy factory production line with workers in uniforms"),
              (("비상물자", "생필품"),
               "bottled water and canned food neatly stacked on a pantry shelf"),
              (("두리안",),
               "a pile of spiky durian fruits at a market stall"),
              # 2026-11-06 새벽(예약 작업): 대출금리 기사가 제목의 '엄포 '가 '포 '에 걸려 쌀국수가 깔렸다.
              (("대출금리", "예금금리"),
               "a ceramic piggy bank beside a small stack of coins on a plain table"),
              # 2026-10-27: K-콘텐츠 엑스포 기사가 맞는 줄이 없어 문화·생활 기본(쌀국수)이 깔렸다.
              (("콘텐츠", "엑스포", "웹툰", "애니메이션"),
               "an exhibition hall with colorful display booths, large screens and cartoon character standees"),
              # 2026-10-26 새벽(예약 작업): 한·베 교역액 기사는 맞는 줄이 없어 경제 기본이, 주차난 기사는 생활 기본(쌀국수)이,
              # 삼성 스마트공장 기사는 '삼성'에 걸려 회로기판이 깔릴 판이었다. 셋을 맨 위에.
              (("교역액", "교역,", "교역 "),
               "container ships and stacked cargo containers at a busy seaport at sunrise"),
              (("주차", "parking"),
               "rows of parked cars filling an open-air lot beside office towers in the early morning"),
              (("스마트공장", "스마트 공장", "smart factory"),
               "a clean modern factory floor with robotic arms and screens showing production charts"),
              # 2026-10-21 새벽(예약 작업): 송금·전자상거래·귀국 노동자·카펫 공장·대기질·보행교 기사는 맞는 줄이
              # 없어 갈래 기본(경제 동전·일자리·공장 안전모·사회·생활 좌판)이 깔릴 판이었다. 여섯을 맨 위에.
              (("송금", "kiều hối", "remittance"),
               "a smartphone showing a money transfer screen beside a passport and dollar banknotes on a desk"),
              (("전자상거래", "이커머스", "아마존", "amazon", "e-commerce"),
               "cardboard parcels on a packing table beside a laptop showing an online shop"),
              (("귀국 노동자", "해외 노동자", "guest worker", "해외 취업"),
               "a packed suitcase and a passport by an apartment window overlooking a city at dusk"),
              (("카펫", "원사", "carpet"),
               "large rolls of carpet and spools of yarn inside a bright modern textile factory"),
              (("대기질", "대기오염", "미세먼지", "배출가스", "air quality"),
               "a hazy city skyline over a wide road full of motorbikes at dawn"),
              (("보행교", "pedestrian bridge", "사이공강"),
               "a modern arched pedestrian bridge over a wide river with a city skyline at sunset"),
              # 2026-10-19: 하노이 지하철 노선 계약 기사에 버스 정류장이 깔렸다(맞는 줄이 없어 교통 기본 장면).
              (("지하철", "도시철도", "tàu điện ngầm", "metro"),
               "an empty modern subway station platform with a train arriving"),
              # 2026-10-16 새벽(예약 작업): 편의점 기사에 은행 건물이, 바닷모래 산업단지 기사에 아파트가, 데이터센터
              # 기사에 서류 더미가, 마이스 기사에 시장 좌판이 깔렸다. 넷을 맨 위에.
              (("편의점", "convenience store", "minimart"),
               "a bright convenience store interior with shelves of snacks and drinks"),
              (("바닷모래", "강모래", "cát biển"),
               "a wide flat construction site with piles of sand and excavators"),
              (("데이터센터", "data center"),
               "rows of server racks in a data center with soft blue lights"),
              (("마이스", "컨벤션"),
               "a large empty convention hall with exhibition booths"),
              # 2026-10-15 새벽(예약 작업): 숙련 인재 채용 설문 기사는 맞는 줄이 없었고, 마이크로소프트 감원 기사는
              # '해고'의 근로계약서가, IBK 법인 출범 기사는 '은행' 이 없어 동전 그림이 깔렸다. 셋을 맨 위에.
              (("숙련 인재", "인재 채용", "맨파워", "채용 어렵"),
               "a bright job interview room with two chairs across a wooden desk"),
              (("마이크로소프트", "microsoft", "연구개발 인력", "감원"),
               "an open-plan tech office with rows of empty desks and monitors"),
              (("기업은행", "은행 법인", "현지법인", "ibk"),
               "a modern bank branch entrance with glass doors on a city street"),
              # 2026-10-14 새벽(예약 작업): 항공사 신규 노선 기사가 원제의 'tourism'에 걸려 해변이, 졸업생 역량
              # 기사가 'report'의 'port'에 걸려 컨테이너가 깔렸고, 셋방공주(월세방) 기사는 맞는 줄이 없었다. 셋을 맨 위에.
              (("항공사", "국제노선", "직항", "airline", "carrier"),
               "a passenger airplane taking off from a runway at sunrise"),
              (("졸업생", "신입", "graduate", "역량"),
               "a bright office desk with a laptop, a notebook and a stack of documents"),
              (("셋방", "월세방", "월세", "phòng trọ"),
               "a small tidy rented room with a bed, a desk and a window"),
              # 2026-10-13 아침: 원전 기사가 '수출'에 걸려 컨테이너가, VNeID·코참 기사가 '증권'·'금융'에 걸려
              # 동전 그림이, IT 취업상담회·폭스콘 채용·고속열차는 맞는 줄이 없었다. 일곱 줄을 맨 위에 둔다.
              (("원전", "원자력"),
               "a nuclear power plant with cooling towers beside the sea under a clear sky"),
              (("vneid", "전자신분증"),
               "a smartphone and a blank plastic card on a desk"),
              (("코참", "한인상공인"),
               "an empty meeting room with a long table and chairs"),
              (("취업상담회", "면접"),
               "rows of laptops on desks in a bright exhibition hall"),
              (("폭스콘", "생산직"),
               "a large electronics factory floor with assembly workstations"),
              (("고속열차", "현대로템"),
               "a sleek high-speed train at a modern station platform"),
              (("신차", "수입차"),
               "new cars parked in a bright showroom"),
              # 2026-10-12 새벽(예약 작업): 홍콩 사채 기사가 '포 '(체포 )에 걸려 쌀국수가, 인천공항 기사가
              # 'airport'의 'port'에 걸려 컨테이너가, 유학생 실습·AI 손글씨 둘 다 '학생'에 걸려 같은 교실이,
              # 세금·조종사·밤문화 기사는 맞는 줄이 없어 갈래 기본 그림이 깔릴 판이었다. 여덟 줄을 맨 위에 둔다.
              # 같은 날 다시 짤 때(베트남 기사만으로 바꿈) 넷 더: 콘서트·감·심장학회·암병원.
              (("빅뱅", "콘서트", "concert"),
               "a concert stage with colorful spotlights over an empty stadium at night"),
              (("초콜릿 감", "persimmon"),
               "a wooden crate of ripe orange persimmons at a fruit market"),
              (("심장학회", "의료진 교육"),
               "a hospital training room with a heart model and medical monitors"),
              (("암병원", "방사선 치료"),
               "a long hospital corridor with rows of empty waiting chairs at dawn"),
              (("사채", "홍콩달러", "loan shark"),
               "stacks of banknotes and a pair of handcuffs on a dark wooden table"),
              (("인천공항", "출국 이용료"),
               "an airport departure hall with empty check-in counters and large windows"),
              (("유학생 취업", "졸업 뒤"),
               "a graduation cap on a stack of books beside an open laptop"),
              (("손글씨", "진료 기록"),
               "a smartphone scanning a handwritten paper record on a desk"),
              (("조종사", "pilot"),
               "an airplane cockpit with instrument panels and a runway ahead"),
              (("세금 정책", "이중과세"),
               "a calculator, a pen and blank sheets of paper on an office desk"),
              (("밤문화", "맥주 거리", "nightlife"),
               "an old quarter street at night with small plastic stools and glasses of beer"),
              (("골목 주택", "호찌민 집값"),
               "narrow tube houses along a quiet alley under a clear sky"),
              # 2026-10-11 새벽(예약 작업): 하노이 투자·캄보디아 교역·오픈AI·문 매너 기사는 맞는 줄이 없어 갈래 기본
              # 그림이, 유학생 알바·영어 교사는 둘 다 '학생·교육'에 걸려 같은 교실이, 다낭 우기 기사는 '관광'에 걸려
              # 맑은 해변이 깔릴 판이었다. 여섯 줄을 맨 위에 둔다.
              (("우기", "장맛비", "monsoon"),
               "a winding coastal mountain road in heavy rain with dark clouds over the sea"),
              (("순환도로", "핵심 사업"),
               "a wide ring road with an overpass and new buildings under a clear sky"),
              (("캄보디아", "cambodia"),
               "cargo trucks waiting at a border gate checkpoint under a clear sky"),
              (("아르바이트", "알바", "part-time"),
               "a cafe counter with an apron hanging beside a coffee machine"),
              (("오픈ai", "openai"),
               "rows of server racks with blue lights in a data center"),
              (("문 매너", "문을 잡아"),
               "a glass door at a building entrance with a brass handle"),
              # 2026-10-09 새벽(예약 작업): 롱탄 공항 기사는 'airport'의 'port'가 아래 수출 줄에 먼저 걸려 컨테이너가,
              # 출퇴근 기사는 '고향'에 걸려 침실이 깔릴 판이었다. 후추·부동산 사기·소득 기사는 맞는 줄이 없거나
              # 같은 날 '부동산' 그림과 겹쳤다. 다섯 줄을 맨 위에 둔다.
              (("롱탄", "신공항"),
               "an airport terminal window with a plane outside"),
              (("출퇴근", "commute"),
               "a country road leading toward a distant city skyline at sunrise"),
              (("후추", "pepper"),
               "black peppercorns in a wooden bowl on a table"),
              (("부동산 사기", "사기 주의", "사기 수법"),
               "a house key on top of signed contract papers on a desk"),
              (("월평균 소득", "근로자 소득"),
               "an envelope of banknotes and a payslip on a desk"),
              (("영화", "극장", "시네마", "cgv"),
               "an empty cinema hall with red seats facing a big screen"),
              (("화재", "소방"),
               "a red fire truck parked beside a narrow alley at dawn"),
              (("폭우", "홍수", "침수", "산사태"),
               "a flooded country road with rice fields under gray rain clouds"),
              (("차량호출", "택시", "그랩"),
               "small electric cars parked in a row at a charging station"),
              # 2026-10-08 새벽(예약 작업): 물가·5G 기사는 맞는 줄이 없어 경제 기본(동전) 그림이, 가짜뉴스 기사는
              # 사회 기본(거리) 그림이 깔릴 판이었다. 빈그룹 지하철 열차 생산 기사는 '지하철'이 아래 버스 줄에 먼저
              # 걸려 버스가, 미쉐린 기사는 '식당'에 걸려 쌀국수가 깔릴 판이었다. 다섯 줄을 위에 둔다.
              (("소비자물가", "물가 상승", "고물가"),
               "a shopping basket with vegetables and a paper receipt on a market table"),
              (("5g", "통신망", "모바일 인터넷"),
               "a tall telecom tower with antennas against a clear blue sky"),
              (("가짜뉴스", "허위정보", "신상공개"),
               "a smartphone and a laptop on a desk, a large red exclamation mark icon on the phone screen"),
              (("지하철 열차", "열차 생산", "열차 제작"),
               "a metro train car being assembled inside a bright factory workshop"),
              (("미쉐린", "michelin"),
               "an elegant restaurant table with a white tablecloth, wine glasses and a plated seafood dish"),
              # 2026-10-07 아침(10/7 펴낼 카드): 게임사 기사는 '결제'에 걸려 카드 단말기가, 세계은행 기사는
              # '은행'에 걸려 동전 그림이 깔렸다. 암호화폐·산업생산·바이오 원료·희토류·메트로는 맞는 줄이 없어
              # 갈래 기본 그림이 깔렸다('지하철' 줄은 제목에 '메트로'만 있어 못 걸렸다). 일곱 줄을 위에 둔다.
              # 10-06 줄의 '결제'보다 먼저 걸려야 해서 그 묶음보다 위에 둔다.
              (("게임사", "게임 개발"),
               "a game developer desk with two monitors showing colorful game screens and a controller"),
              (("세계은행", "성장률 전망"),
               "a world map and a rising bar chart on a large wall screen in an empty meeting room"),
              (("암호화폐", "가상자산"),
               "a golden crypto coin beside a laptop showing a price chart on a dark desk"),
              (("산업생산",),
               "a manufacturing floor with robotic arms and conveyor belts"),
              (("바이오 원료", "사탕수수", "스판덱스"),
               "sugarcane stalks in front of a modern chemical plant with steel tanks"),
              (("희토류", "사마륨"),
               "shiny metal ingots and round magnets on a laboratory bench"),
              (("메트로", "도시철도 노선"),
               "an elevated metro train crossing a viaduct over a city at dawn"),
              # 2026-10-06 아침(예약 작업): 공항 공사 기사 제목의 'airport' 가 아래 '수출' 줄의 'port' 에
              # 걸려 항만 그림(이미 쓰임)→공장 기본 그림이 깔렸다. QR 결제는 '관광'에 걸려 해변이,
              # 노동법은 갈래 기본(안전모)이 깔렸다. 셋을 위에 둔다.
              (("공항 공사", "새 터미널", "공항 확장"),
               "a large airport terminal under construction with cranes and a curved steel roof"),
              (("qr", "결제"),
               "a card payment terminal and a smartphone on a small shop counter"),
              (("노동법", "해고", "근로계약"),
               "a signed employment contract and a pen on a wooden desk"),
              # 2026-10-04: '에어버스'가 아래 '버스'에 걸리지 않게 버스 줄보다 먼저 둔다.
              (("항공기", "비엣젯", "에어버스"),
               "a passenger airplane parked at an airport gate under a clear sky"),
              (("버스", "지하철", "도시철도", "승차권", "환승"),
               "a modern city bus at an empty bus stop"),
              # 2026-09-29: '고속철도'가 키워드에 없어 빈스피드·지멘스 기사에 은행 건물이 깔렸다.
              (("고속철도", "고속철", "기관차", "철도"),
               "a sleek high-speed train on elevated tracks under a clear sky"),
              # 2026-09-30 밤(예약 작업): 눈으로 보니 도로 기사에 아파트('건설'에 걸림), 전자담배 기사에
              # 회로기판('전자'에 걸림), 게임 대회 기사에 시장 좌판(문화·생활 기본)이 깔렸다. 넷을 위에 둔다.
              # '고속도로'를 '도로'보다 먼저 — 같은 날 둘 다 있으면 다른 그림이 나오게.
              (("고속도로", "expressway"),
               "an empty expressway with green fields on both sides under a clear sky"),
              (("도로", "나들목", "교량", "고가"),
               "a wide city road and a long bridge under a clear sky"),
              (("전자담배", "담배", "흡연"),
               "a no-smoking sign on a plain wall beside a green plant"),
              (("pc방", "게임", "e스포츠", "pubg", "배틀그라운드"),
               "a row of empty gaming desks with glowing monitors and headsets in a dark room"),
              # 2026-10-01 아침(예약 작업): 화물선은 키워드가 없어 갈래 기본(공장)으로, 궁전 복원은
              # 제목엔 걸릴 말이 없어 시장 좌판으로, 보잉 항공 훈련은 '학생'에 걸려 교실로 갈 판이었다.
              # '항공 기술'을 '학생'(학교 줄)보다 먼저 두려고 여기 올린다.
              (("화물선", "조선소", "선박"),
               "a large cargo ship docked at a shipyard under a clear sky"),
              # 2026-10-02 아침(예약 작업): 키워드가 없어 통조림·간 이식·이온·패스트푸드 기사가 갈래 기본
              # 그림으로, 민속 마을은 '관광'에 걸려 해변으로, 배터리 재활용은 '전기차'에 걸려 조립 공장으로 갈 판이었다.
              # 2026-10-02 다시 짠 묶음: 디지털 노마드·AI 센터 기사는 갈래 기본(일자리) 그림만 깔릴 판이었다.
              # 2026-10-04(예약 작업): 비엣젯 기사가 '에어버스'의 '버스'에 걸려 버스 그림이, 발전소·뗏 연휴·
              # 체류 서류·생성형 AI 기사는 키워드가 없어 갈래 기본 그림이 깔렸다.
              (("발전소", "가스터빈"),
               "a gas power plant with cooling towers and steam under a clear sky"),
              (("뗏 연휴", "tet break"),
               "red lucky envelopes and a peach blossom branch beside a desk calendar"),
              (("불법체류", "체류 서류"),
               "a passport and stamped visa documents on a desk"),
              (("디지털노마드", "디지털 노마드", "원격 근무"),
               "a laptop and an iced coffee on a cafe table by a sunny window"),
              (("ai 우수센터", "인공지능", "생성형 ai"),
               "a glowing computer chip on a circuit board in a modern lab"),
              (("배터리", "재활용"),
               "stacked battery packs beside a green recycling bin"),
              (("통조림", "돼지열병", "오염육"),
               "rows of canned food tins on a plain factory shelf"),
              (("간 이식", "간 기증", "장기 기증", "liver"),
               "an empty hospital operating room with round surgical lights"),
              (("슈퍼마켓", "쇼핑몰", "aeon"),
               "a bright supermarket aisle with shelves of groceries and a cart"),
              (("패스트푸드", "버거", "치킨"),
               "a burger, fried chicken and a cola on a tray"),
              (("민속촌", "전통 문화 마을", "헤리티지"),
               "a traditional Vietnamese village with tiled-roof houses beside a lotus pond"),
              (("황성", "궁전", "유적"),
               "an ancient palace hall with a curved tiled roof and stone dragon stairs"),
              (("항공 기술", "항공 직업", "항공 인력"),
               "an airplane parked in a clean maintenance hangar"),
              (("노인", "돌봄", "요양"),
               "a quiet garden courtyard with benches and potted plants"),
              (("페이스북", "메신저", "facebook"),
               "a smartphone lying beside colorful shopping bags and a parcel box on a table"),
              (("휘발유", "주유소", "유가", "유류세"),
               "a gas station with fuel pumps under a clear morning sky"),
              (("증시", "주식", "증권", "환율"),
               "stacked coins and a rising line chart on a plain table"),
              (("문화의 날",),
               "a quiet museum hall with framed paintings and a bench"),
              (("커피", "cà phê", "coffee", "로부스타", "아라비카"),
               "coffee beans and a coffee cup on a wooden table"),
              (("쌀국수", "포 ", "phở", "pho ", "국수", "식당", "먹거리", "맛집"),
               "a bowl of pho and chopsticks on a wooden table"),
              (("해변", "관광", "여행", "리조트", "호텔", "beach", "touris", "du lịch"),
               "a quiet tropical beach with palm trees and a boat"),
              (("전기차", "자동차", "도요타", "toyota", "vinfast", "ô tô", "car ", "완성차"),
               "a car on an assembly line in a bright plant"),
              (("오토바이", "이륜", "xe máy", "motorbike", "스쿠터"),
               "parked motorbikes on a city street"),
              (("반도체", "칩", "전자", "삼성", "samsung", "electronic", "휴대폰", "아이폰"),
               "circuit boards and electronic parts on a clean bench"),
              (("은행", "금융", "대출", "ngân hàng", "bank", "크레딧", "보험"),
               "stacked coins and a rising line chart on a plain table"),
              (("수출", "항만", "물류", "컨테이너", "무역", "xuất khẩu", "export", "port"),
               "shipping containers stacked at a port at dawn"),
              (("학교", "대학", "학생", "교육", "졸업", "trường", "school", "student"),
               "an empty classroom with desks and a blackboard"),
              (("병원", "의사", "의대", "환자", "건강", "bệnh viện", "hospital", "doctor"),
               "a hospital corridor with empty chairs"),
              (("아파트", "부동산", "주택", "집값", "건설", "bất động sản", "apartment"),
               "apartment buildings under a clear sky"),
              (("공항", "항공", "비행", "sân bay", "airport", "airline"),
               "an airport terminal window with a plane outside"),
              (("쌀", "농업", "농가", "커피 농장", "과일", "두리안", "nông", "farm", "rice"),
               "green rice fields with a farmer hat on a fence"),
              (("새우", "수산", "어업", "틸라피아", "생선", "thủy sản", "seafood"),
               "fishing boats moored at a quiet harbor"),
              (("가구", "목재", "furniture", "nội thất", "인테리어"),
               "wooden furniture pieces in a bright showroom"),
              (("의류", "섬유", "봉제", "신발", "dệt may", "textile", "garment"),
               "rolls of fabric stacked in a bright warehouse"),
              (("전투기", "군", "국방", "미사일", "무기", "military", "quân sự"),
               "a fighter jet silhouette on an empty runway"),
              (("임금", "월급", "최저임금", "급여", "lương", "wage", "salary"),
               "an envelope of banknotes and a payslip on a desk"),
              # '방'·'설' 한 글자는 '방문'·'설립'·'설명'에도 걸려 부실채권 기사에 침실이 깔렸다 (2026-09-23)
              (("기숙사", "숙소", "이사", "고향", "설날", "명절", "tết"),
               "a small tidy room with a bed and a suitcase"),
            ]
            SCENES = {
              "일자리": ["an empty office desk with a chair by a window",
                       "a row of lockers in a quiet workplace hallway",
                       "a hard hat and gloves resting on a workbench"],
              "공장·산업": ["a factory building with tall chimneys at sunrise",
                        "rolls of fabric stacked in a bright warehouse",
                        "a conveyor belt with cardboard boxes in a plant",
                        "shipping containers stacked at a port at dawn"],
              "경제": ["stacked coins and a rising line chart on a plain table",
                     "a bank building facade with tall columns",
                     "a calculator and paper documents on a desk"],
              "사회": ["a quiet city street with traffic lights",
                     "a modern city bus at an empty bus stop",
                     "a pedestrian crossing on a wide avenue"],
              "정치": ["a government building with flags",
                     "an empty conference table with microphones"],
              "문화·생활": ["a bowl of pho and chopsticks on a wooden table",
                        "a street food cart under lanterns at dusk",
                        "a traditional market stall with fresh produce"],
            }
            hay = " ".join(str(d.get(k) or "") for k in
                           ("title", "title_card", "theme", "intro")).lower()
            hit = next((sc for keys, sc in SUBJECT if any(k.lower() in hay for k in keys)), None)
            opts = ([hit] if hit else []) + SCENES.get(d.get("cat"), ["a calm city skyline at dawn"])
            key = (d.get("title") or "") + (d.get("ts") or "")
            hv = int(hashlib.sha1(key.encode()).hexdigest(), 16)
            if hit:
                hv = 0      # 소재가 맞으면 그것을 **먼저** 쓴다 (겹치면 다음 것으로 밀린다)
            # 오늘 이미 쓴 장면은 피한다 (기사끼리 배경이 겹치지 않게)
            scene = opts[hv % len(opts)]
            for k in range(len(opts)):
                cand_s = opts[(hv + k) % len(opts)]
                if cand_s not in USED_BG:
                    scene = cand_s; break
            USED_BG.add(scene)
            pr = scene + ". Flat vector illustration, bold black outlines, flat pastel fill, plain background"
            try: bg = bg_image(pr, hv % 10 ** 8)
            except Exception as e: print("  배경 못 구움:", type(e).__name__)
        base = f"{d.get('ts','x')}-{i}"
        bgp = OUT / "bg" / f"{d.get('ts','x')}-{i}.png"
        c1 = card1(d, bg, bgp, force_sz=DAY_SZ)
        if c1 is None:      # 10줄 요약이 없는 기사는 카드를 안 만든다
            print(f"  건너뜀(풀이 없음): {(d.get('title') or '')[:26]}", flush=True)
            continue
        c2 = card2(d)
        for n, im in ((1, c1), (2, c2)):
            p = OUT / f"{base}-{n}.webp"
            im.save(p, "WEBP", quality=88, method=6)
            made.append(p.name)
        # 글자 자리 기록 — card_ppt.py 가 이 좌표에 그대로 글상자를 놓는다 (겹침 방지, 2026-10-15)
        (OUT / "bg").mkdir(parents=True, exist_ok=True)
        (OUT / "bg" / f"{base}.json").write_text(json.dumps(
            {"1": getattr(c1, "layout", []), "2": getattr(c2, "layout", [])}, ensure_ascii=False))
        print(f"  {i}/{len(D)} {d.get('theme','')}", flush=True)
    print("만든 카드:", len(made), "→", OUT)


if __name__ == "__main__":
    main()
