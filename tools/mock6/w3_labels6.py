# -*- coding: utf-8 -*-
"""모의고사 6 쓰기 3 그림에 이름표·간판 붙이기 — mock3 w3_labels 와 같은 꼴. 원본(글자 없는 그림)은 ~/짜오짜오/_보관/mock6_w3_이름표전_20261202/ 에서 읽어 img/ 에 쓴다. 쓰기: python3 tools/mock6/w3_labels6.py"""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parent.parent.parent
SRC = pathlib.Path.home() / '짜오짜오/_보관/mock6_w3_이름표전_20261202'
FONT = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
L = {1: [('Tiệm sách', 313, 125, 'sign'), ('Ông Sáu', 155, 335, 'tag'), ('Chị Kate', 250, 335, 'tag'), ('Anh Long', 340, 335, 'tag'), ('Anh Phúc', 480, 335, 'tag')],
     2: [('Trạm xăng', 288, 30, 'sign'), ('Anh Văn', 70, 355, 'tag'), ('Chị Hoa', 205, 355, 'tag'), ('Bé Bin', 310, 355, 'tag'), ('Anh Minh', 512, 355, 'tag')],
     3: [('Công viên Hòa Bình', 440, 35, 'sign'), ('Chị Mai', 120, 345, 'tag'), ('Anh Nam', 335, 330, 'tag'), ('Bé Na', 420, 330, 'tag'), ('Ông Sáu', 505, 330, 'tag')],
     4: [('Nhà thuốc', 288, 95, 'sign'), ('Chị Lan', 105, 360, 'tag'), ('Anh Đông', 250, 360, 'tag'), ('Chị Thư', 340, 360, 'tag'), ('Anh James', 470, 360, 'tag')],
     5: [('Trạm xe buýt', 284, 52, 'sign'), ('Anh Hùng', 204, 350, 'tag'), ('Chị Linh', 286, 350, 'tag'), ('Anh Tom', 399, 350, 'tag'), ('Chị Kim', 482, 350, 'tag')]}
def main():
    for n, labs in L.items():
        im = Image.open(SRC / f'mock6-{n}-w3.webp').convert('RGB')
        big = im.resize((im.width * 2, im.height * 2), Image.LANCZOS); d = ImageDraw.Draw(big)
        for t, x, y, k in labs:
            f = ImageFont.truetype(FONT, 26 if k == 'tag' else 30)
            w, h = d.textbbox((0, 0), t, font=f)[2:]
            cx, cy = x * 2, y * 2
            pad = 10; box = (cx - w / 2 - pad, cy - h / 2 - pad + 2, cx + w / 2 + pad, cy + h / 2 + pad + 2)
            if k == 'sign': d.rounded_rectangle(box, 10, fill=(40, 45, 60)); d.text((cx - w / 2, cy - h / 2), t, font=f, fill='white')
            else: d.rounded_rectangle(box, 12, fill='white', outline=(70, 90, 140), width=3); d.text((cx - w / 2, cy - h / 2), t, font=f, fill=(30, 40, 80))
        big.resize(im.size, Image.LANCZOS).save(R / f'img/mock6-{n}-w3.webp', 'WEBP', quality=88)
if __name__ == '__main__':
    main()
