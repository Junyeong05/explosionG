# c10 갈래별 그림체 샘플을 미리보기 데이터로: python -I tools/art-refs/gen_c10_data.py → tools/showcase/pages/c10-data.ts
# docs/design/concept-art/c10/<그림체>/<무기 id>.png 를 webp data URI 로 (갈래 · 이름은 페이지가 ARMS 에서 읽는다)
import base64, glob, io, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
C10 = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c10')
OUT = os.path.join(ROOT, 'tools', 'showcase', 'pages', 'c10-data.ts')


def pack(path):
    im = Image.open(path).convert('RGBA')
    k = 256 / max(im.size)
    if k < 1:
        # 픽셀 그림은 뭉개지지 않게 가장 가까운 점으로
        im = im.resize((round(im.width * k), round(im.height * k)), Image.NEAREST if '\\pixel\\' in path or '/pixel/' in path else Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=90, method=6, lossless='/pixel/' in path.replace('\\', '/'))
    return im.size, 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


out = []
for d in sorted(glob.glob(os.path.join(C10, '*'))):
    if not os.path.isdir(d):
        continue
    style = os.path.basename(d)
    for p in sorted(glob.glob(os.path.join(d, 'arm_*.png'))):
        (w, h), src = pack(p)
        out.append({'id': os.path.basename(p)[:-4], 'style': style, 'w': w, 'h': h, 'src': src})
# 비교용 지금 그림 (c9 Blender) 이 있으면 같이
before = []
for a in out:
    p = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c9', 'blender', a['id'] + '.png')
    if os.path.exists(p) and not any(b['id'] == a['id'] for b in before):
        (w, h), src = pack(p)
        before.append({'id': a['id'], 'style': 'c9', 'w': w, 'h': h, 'src': src})
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: python -I tools/art-refs/gen_c10_data.py (손으로 고치지 않는다)\n')
    f.write('export interface C10Pic { id: string; style: string; w: number; h: number; src: string }\n')
    f.write('export const C10_ART: C10Pic[] = ' + json.dumps(out) + ';\n')
    f.write('export const C10_BEFORE: C10Pic[] = ' + json.dumps(before) + ';\n')
print('art', len(out), 'before', len(before), sorted({a['style'] for a in out}), os.path.getsize(OUT), 'bytes')
