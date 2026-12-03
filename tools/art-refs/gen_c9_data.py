# c9 그림을 미리보기 데이터로: python -I tools/art-refs/gen_c9_data.py → tools/showcase/pages/c9-data.ts
# c9/ai/<id>.png · c9/blender/<id>.png (고른 한 장) 를 webp data URI 로 묶는다
import base64, io, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
C9 = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c9')
OUT = os.path.join(ROOT, 'tools', 'showcase', 'pages', 'c9-data.ts')

# 무기 id → (갈래, 이름, 보는 쪽: 옆모습 오른쪽 = 1)
W = [
  ('arm_shotgun', 'gun', '산탄총'), ('arm_sniper', 'gun', '저격총'), ('arm_minigun', 'gun', '미니건'),
  ('arm_rocket', 'gun', '로켓 런처'), ('arm_crossbow', 'gun', '석궁'),
  ('arm_a_bomber', 'air', '폭격기'), ('arm_satellite', 'air', '위성 레이저'), ('arm_volcano', 'air', '화산'),
  ('arm_eagle', 'air', '독수리'), ('arm_a_anchor', 'air', '닻 낙하'),
  ('arm_knight', 'charge', '기사단'), ('arm_rhino', 'charge', '코뿔소'), ('arm_train', 'charge', '폭주 기관차'),
  ('arm_c_bikers', 'charge', '폭주족'), ('arm_c_dozer', 'charge', '불도저'),
  ('arm_robot', 'summon', '전투 로봇'), ('arm_bear', 'summon', '전투 곰'), ('arm_su_wolf', 'summon', '늑대 무리'),
  ('arm_su_crab', 'summon', '강철 게'), ('arm_su_kangaroo', 'summon', '파쇄 골렘'),
]


def pack(path):
    im = Image.open(path).convert('RGBA')
    k = 256 / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=88, method=6)
    return im.size, 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def collect(kind):
    out = []
    for wid, cat, name in W:
        p = os.path.join(C9, kind, wid + '.png')
        if not os.path.exists(p):
            continue
        (w, h), src = pack(p)
        out.append({'id': wid, 'cat': cat, 'name': name, 'w': w, 'h': h, 'face': 1, 'src': src})
    return out


ai, bl = collect('ai'), collect('blender')
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('// 만든 파일: python -I tools/art-refs/gen_c9_data.py (손으로 고치지 않는다)\n')
    f.write("import type { Art } from './themes-art';\n")
    f.write('export type C9Art = Art & { name: string };\n')
    f.write('export const C9_WEAPONS: readonly [string, string, string][] = ' + json.dumps(W, ensure_ascii=False) + ';\n')
    f.write('export const C9_AI: C9Art[] = ' + json.dumps(ai, ensure_ascii=False) + ';\n')
    f.write('export const C9_BLENDER: C9Art[] = ' + json.dumps(bl, ensure_ascii=False) + ';\n')
print('ai', len(ai), 'blender', len(bl), os.path.getsize(OUT), 'bytes')
