# c11 그림체 무기 (무기마다 그림체) 를 게임 번들로: py -3 -I tools/art/gen-c11-game.py [디자인 체크아웃] → src/render/art/c11.ts
# 12-05 유저: "실제 게임에 적용하게 다른 무기들도 다 똑같이 만들어서 실제로 적용해 봐 볼까?"
#
# 그림은 디자인 브랜치 체크아웃 (기본: 이 폴더 옆 <폴더>-design) 에 있다:
#   tools/art-refs/c11_page/style-map.json              무기 307 → 그림체
#   docs/design/concept-art/c11board/<그림체>/<id>.png  판 컷 (대상만: 받침 · 판 위 유닛)
# 판 컷을 96px · 카드 컷을 128px webp data URI 로 묶는다 (플레이 빌드가 HTML 한 파일이라). 픽셀 그림체는 점 그대로 (lossless).
# 아직 안 구운 무기는 그림 없이 그림체만 적는다 (연출 결은 그림체를 따르고, 그림은 c9 · 이모지로 대신).
import base64, io, json, os, sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DESIGN = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT + '-design'
MAP = os.path.join(DESIGN, 'tools', 'art-refs', 'c11_page', 'style-map.json')
BOARD = os.path.join(DESIGN, 'docs', 'design', 'concept-art', 'c11board')
CARD = os.path.join(DESIGN, 'docs', 'design', 'concept-art', 'c11')
OUT = os.path.join(ROOT, 'src', 'render', 'art', 'c11.ts')
OUT_CARD = os.path.join(ROOT, 'src', 'render', 'art', 'c11cards.ts')
SIZE = 96    # 판 컷: 판에서 28px 안팎, 폰 화면 3배까지
CARD_SIZE = 152   # 레벨 업 카드 그림 (화면 76px 의 두 배)


def pack(path, px, size=SIZE, q=86):
    im = Image.open(path).convert('RGBA')
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    k = size / max(im.size)
    if k < 1 and not px:   # 픽셀은 줄이면 점 크기가 들쭉날쭉해져서 그대로 (lossless 라 작다)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.NEAREST if px else Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6, lossless=px)
    return {'w': im.width, 'h': im.height, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()}


smap = json.load(open(MAP, encoding='utf-8'))
styles = {w['id']: w['style'] for w in smap}
pics = []
miss = []
for w in smap:
    p = os.path.join(BOARD, w['style'], w['id'] + '.png')
    if not os.path.exists(p):
        miss.append(w['id'])
        continue
    pics.append({'id': w['id'], 'style': w['style'], **pack(p, w['style'] == 'pixel')})

with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/art/gen-c11-game.py (손으로 고치지 않는다)\n')
    f.write('export interface C11Weapon { id: string; style: string; w: number; h: number; src: string }\n')
    f.write('/** 무기 id → 그림체 (무기 307 전부, 그림이 아직 없어도) */\n')
    f.write('export const C11_STYLE: Record<string, string> = ' + json.dumps(styles, ensure_ascii=False) + ';\n')
    f.write('/** 구운 판 컷 */\n')
    f.write('export const C11_WEAPONS: C11Weapon[] = ' + json.dumps(pics, ensure_ascii=False) + ';\n')
# 레벨 업 카드 그림: 판 컷을 크게 (12-05 유저 화면: 카드 컷은 그림체 바탕 (유화 붓 자국 등) 이 어두운 카드에서 털뭉치처럼 보여서 대상만)
cards = []
for w in smap:
    p = os.path.join(BOARD, w['style'], w['id'] + '.png')
    if os.path.exists(p):
        cards.append({'id': w['id'], 'style': w['style'], **pack(p, w['style'] == 'pixel', CARD_SIZE, 70)})
with open(OUT_CARD, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/art/gen-c11-game.py (손으로 고치지 않는다)\n')
    f.write("import type { C11Weapon } from './c11';\n")
    f.write('/** 카드 컷 (레벨 업 카드 · 도감) */\n')
    f.write('export const C11_CARDS: C11Weapon[] = ' + json.dumps(cards, ensure_ascii=False) + ';\n')
print(f'cards {len(cards)} · {os.path.getsize(OUT_CARD) // 1024} KB')
kb = os.path.getsize(OUT) // 1024
print(f'baked {len(pics)}/{len(smap)} · missing {len(miss)} · {kb} KB')
