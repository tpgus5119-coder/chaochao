"""모의고사 2회 3벌 쓰기 3 그림을 새로 — 옛 그림(mock3-w3.webp 서점 30% 할인)이 실제 2차 시험 읽기 글과 같은 장면이라 바꿈 (2026-12-02).
새 장면: 시장 과일 가게(글자 없음). Draw Things FLUX schnell 4단계. 쓰기: python3 tools/copyfree/img_mock2_3_w3.py [씨앗]"""
import base64, io, json, pathlib, sys, urllib.request


def main():
    from PIL import Image
    R = pathlib.Path(__file__).resolve().parent.parent.parent
    P = ('A busy outdoor fruit stall at a Vietnamese market in the morning. An older Vietnamese woman seller in a conical hat sits behind piles of '
         'mangoes, bananas and oranges. A young Vietnamese man in a white shirt hands her money and holds a bag of mangoes. Beside him a young woman '
         'with a little girl is choosing oranges; the little girl holds a banana and smiles. No signs, no letters, no numbers anywhere. '
         'Flat vector illustration, clean outlines, flat pastel colors, wide scene, every person fully visible and separated from the others.')
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 271828
    body = json.dumps({'prompt': P, 'steps': 4, 'shift': 1, 'width': 768, 'height': 512, 'cfg_scale': 1, 'seed': seed, 'sampler_name': 'Euler A Trailing'}).encode()
    req = urllib.request.Request('http://127.0.0.1:7860/sdapi/v1/txt2img', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=240) as r:
        png = base64.b64decode(json.loads(r.read())['images'][0])
    Image.open(io.BytesIO(png)).convert('RGB').resize((576, 384), Image.LANCZOS).save(R / 'img/mock2-3-w3.webp', 'WEBP', quality=88)
    print('만듦 img/mock2-3-w3.webp', seed)


if __name__ == '__main__':
    main()
