# -*- coding: utf-8 -*-
"""주간시험 6 모의고사 그림 — 듣기 2(scenes_a2.json, 다섯 벌 × 한 사람 다섯 장면)·쓰기 3(scenes_w3.json, 글자 없이 굽고 이름표는 w3_labels6.py). Draw Things FLUX schnell 4단계.
쓰기: python3 tools/mock6/gen_scenes.py [mock6-1-pa.webp ...] [--s1]   (이름을 주면 그것만, --s… 는 씨앗을 바꿔 다시 그림)"""
import base64, io, json, pathlib, sys, urllib.request
from PIL import Image
R = pathlib.Path(__file__).resolve().parent.parent.parent
H = pathlib.Path(__file__).resolve().parent
API = 'http://127.0.0.1:7860/sdapi/v1/txt2img'
KEEP = pathlib.Path.home() / '짜오짜오/_보관/mock6_w3_이름표전_20261202'
TAIL = 'Flat vector illustration, clean outlines, flat pastel colors, simple soft background, friendly modern Asian character, full clear view of the action, no text, no letters.'
WT = 'Flat vector illustration, clean outlines, flat pastel colors, wide scene, every person fully visible and separated from the others, plain walls, no text, no letters.'
def make(prompt, seed, w, h):
    body = json.dumps({'prompt': prompt, 'steps': 4, 'shift': 1, 'width': w, 'height': h, 'cfg_scale': 1, 'seed': seed, 'sampler_name': 'Euler A Trailing'}).encode()
    req = urllib.request.Request(API, body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=240) as r:
        return base64.b64decode(json.loads(r.read())['images'][0])
def main():
    P = {}
    for f in ('scenes_a2.json', 'scenes_w3.json'):
        if (H / f).exists(): P.update(json.loads((H / f).read_text(encoding='utf-8')))
    KEEP.mkdir(parents=True, exist_ok=True)
    want = [a for a in sys.argv[1:] if not a.startswith('--')] or list(P)
    bump = sum(ord(c) for c in ''.join(a for a in sys.argv[1:] if a.startswith('--s')))
    for k in want:
        wide = k.endswith('w3.webp')
        seed = (sum(ord(c) * (i + 3) for i, c in enumerate(k)) * 97 + bump) % 2000000
        png = make(P[k] + ' ' + (WT if wide else TAIL), seed, 768 if wide else 512, 512)
        im = Image.open(io.BytesIO(png)).convert('RGB')
        if wide:
            im = im.resize((576, 384), Image.LANCZOS); im.save(KEEP / k, 'WEBP', quality=90); im.save(R / 'img' / k, 'WEBP', quality=88)
        else:
            im.resize((384, 384), Image.LANCZOS).save(R / 'img' / k, 'WEBP', quality=86)
        print(k, flush=True)
if __name__ == '__main__':
    main()
