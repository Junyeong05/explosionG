# 공격 그림 (그림체로 구운 공격 조각) 을 게임 번들로: py -3 -I tools/art/gen-c11-atk.py [디자인 체크아웃] → src/render/art/c11atk.ts
# 12-07 유저: "그림체 정한 게 전혀 반영이 안 된 느낌. 이럴 거면 왜 그림체를 뽑았나. 싹 다 돌려 봐"
#
# 그림은 디자인 브랜치 체크아웃 (기본: 이 폴더 옆 <폴더>-design) 의 docs/design/concept-art/c11atk/<그림체>/<atk id>.png
# (samples_<그림체>.py 의 atk_* 모델, C11_CUT=board --set c11atk 로 구움). 128px webp data URI 로 묶는다.
import base64, io, json, os, sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DESIGN = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT + '-design'
DIR = os.path.join(DESIGN, 'docs', 'design', 'concept-art', 'c11atk')
OUT = os.path.join(ROOT, 'src', 'render', 'art', 'c11atk.ts')
SIZE = 128   # 장판 · 벽 조각은 판에서 60px 넘게도 펼친다
# 벽 조각: 이어 붙이면 그림체 후처리가 두른 테 (종이 번짐 · 보카시 · 금박 테) 가 40px 마다 세로선으로 보여서 좌 · 우 · 아래를 깎는다 (비율)
TRIM = {'atk_flood': (0.07, 0, 0.07, 0.1), 'atk_tsunami': (0.04, 0, 0.04, 0.05), 'atk_surf': (0.04, 0, 0.04, 0.07),
        'atk_avalanche': (0.04, 0, 0.04, 0.07), 'atk_dozer': (0.04, 0, 0.04, 0.06)}


def pack(path, px, size=SIZE, q=86, trim=None):
    im = Image.open(path).convert('RGBA')
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if trim:
        l, t, r, b = trim
        im = im.crop((round(im.width * l), round(im.height * t), round(im.width * (1 - r)), round(im.height * (1 - b))))
    k = size / max(im.size)
    if k < 1 and not px:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6, lossless=px)
    return {'w': im.width, 'h': im.height, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()}


pics = []
if os.path.isdir(DIR):
    for style in sorted(os.listdir(DIR)):
        d = os.path.join(DIR, style)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.startswith('atk_') and f.endswith('.png'):
                pics.append({'id': f[:-4], 'style': style, **pack(os.path.join(d, f), style == 'pixel', trim=TRIM.get(f[:-4]))})

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/art/gen-c11-atk.py (손으로 고치지 않는다)\n')
    f.write("import type { C11Weapon } from './c11';\n")
    f.write('/** 그림체로 구운 공격 조각 (atk_*): 벽 조각 · 날아가는 몸 · 장판 · 바닥 자국 */\n')
    f.write('export const C11_ATK: C11Weapon[] = ' + json.dumps(pics, ensure_ascii=False) + ';\n')
# 공통 연출 (그림체마다 탄 · 광선 · 폭발 · 연기 · 고리, 12-07 유저 "그것도 구워"): c11fx/<그림체>/fx_<종류>_<그림체>.png → c11fx.ts
FX_DIR = os.path.join(DESIGN, 'docs', 'design', 'concept-art', 'c11fx')
FX_OUT = os.path.join(ROOT, 'src', 'render', 'art', 'c11fx.ts')
FX_SIZE = {'shot': 56, 'beam': 112, 'boom': 112, 'smoke': 56, 'ring': 144}
FX_TRIM = {'beam': (0.06, 0, 0.06, 0)}   # 광선은 이어 붙이니 좌우 끝 테를 깎는다
fx = []
if os.path.isdir(FX_DIR):
    for style in sorted(os.listdir(FX_DIR)):
        d = os.path.join(FX_DIR, style)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not (f.startswith('fx_') and f.endswith('.png')):
                continue
            kind = f[3:-4].split('_')[0]
            if kind not in FX_SIZE:
                continue
            fx.append({'id': kind, 'style': style, **pack(os.path.join(d, f), style == 'pixel', FX_SIZE[kind], trim=FX_TRIM.get(kind))})
with open(FX_OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/art/gen-c11-atk.py (손으로 고치지 않는다)\n')
    f.write("import type { C11Weapon } from './c11';\n")
    f.write('/** 그림체마다 구운 공통 연출: id = 종류 (shot · beam · boom · smoke · ring), style = 그림체 */\n')
    f.write('export const C11_FX: C11Weapon[] = ' + json.dumps(fx, ensure_ascii=False) + ';\n')
print(f'fx {len(fx)} · {os.path.getsize(FX_OUT) // 1024} KB')
print(f'atk {len(pics)} · {os.path.getsize(OUT) // 1024} KB:', ' '.join(p["id"] for p in pics))
