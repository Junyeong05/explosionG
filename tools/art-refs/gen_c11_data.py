# c11 그림체별 대표 무기를 미리보기 데이터로: py -3 -I tools/art-refs/gen_c11_data.py → tools/showcase/pages/c11-data.ts
# 카드 컷 docs/design/concept-art/c11/<그림체>/<id>.png (받침 매체 포함) · 판 컷 c11board/<그림체>/<id>.png (대상만)
# 무엇을 굽나는 tools/art-refs/c11_page/showcase.json (그림체마다 넷)
import base64, io, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ART = os.path.join(ROOT, 'docs', 'design', 'concept-art')
SHOW = json.load(open(os.path.join(ROOT, 'tools', 'art-refs', 'c11_page', 'showcase.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'tools', 'showcase', 'pages', 'c11-data.ts')


def pack(path, px, size=256):
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert('RGBA')
    k = size / max(im.size)
    if k < 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.NEAREST if px else Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=88, method=6, lossless=px)
    return {'w': im.width, 'h': im.height, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()}


out = []
miss = []
for style, items in SHOW.items():
    px = style == 'pixel'
    for it in items:
        card = pack(os.path.join(ART, 'c11', style, it['id'] + '.png'), px)
        board = pack(os.path.join(ART, 'c11board', style, it['id'] + '.png'), px, 192)
        if not card or not board:
            miss.append(f"{style}/{it['id']}{'' if card else ' 카드'}{'' if board else ' 판'}")
        if card or board:
            out.append({'style': style, 'id': it['id'], 'name': it['name'], 'cat': it['catLabel'], 'desc': it.get('desc', ''),
                        'card': card, 'board': board})
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/art-refs/gen_c11_data.py (손으로 고치지 않는다)\n')
    f.write('export interface C11Img { w: number; h: number; src: string }\n')
    f.write('export interface C11Pic { style: string; id: string; name: string; cat: string; desc: string; card: C11Img | null; board: C11Img | null }\n')
    f.write('export const C11_SHOW: C11Pic[] = ' + json.dumps(out, ensure_ascii=False) + ';\n')
print('pics', len(out), 'missing', miss, os.path.getsize(OUT), 'bytes')
