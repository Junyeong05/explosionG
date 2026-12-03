# c9 무대 그림을 미리보기 데이터로: python -I tools/art-refs/gen_c9_stage.py → tools/showcase/pages/c9-stage-data.ts
# c9/stage/bg_<결>.png (720×1280 판 한 장) · tok_<종류>.png (모양 그대로 다듬은 토큰) · beast_<종류>.png (생물) 를 webp data URI 로
import base64, glob, io, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ST = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c9', 'stage')
OUT = os.path.join(ROOT, 'tools', 'showcase', 'pages', 'c9-stage-data.ts')


def pack(path, longest, q, mode='RGBA'):
    im = Image.open(path).convert(mode)
    k = longest / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6)
    return {'w': im.width, 'h': im.height, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()}


data = {'bg': {}, 'tok': {}, 'beast': {}}
for p in sorted(glob.glob(os.path.join(ST, 'bg_*.png'))):
    data['bg'][os.path.basename(p)[3:-4]] = pack(p, 1280, 84, 'RGB')
for set_ in ('tok', 'beast'):
    for p in sorted(glob.glob(os.path.join(ST, set_ + '_*.png'))):
        kind = os.path.basename(p)[len(set_) + 1:-4]
        data[set_][kind] = pack(p, 192 if kind == 'boss' else 128, 90)

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('// 만든 파일: python -I tools/art-refs/gen_c9_stage.py (손으로 고치지 않는다)\n')
    f.write('export interface StagePic { w: number; h: number; src: string }\n')
    f.write('export const C9_STAGE: { bg: Record<string, StagePic>; tok: Record<string, StagePic>; beast: Record<string, StagePic> } = ')
    f.write(json.dumps(data) + ';\n')
print({k: list(v) for k, v in data.items()}, os.path.getsize(OUT), 'bytes')
