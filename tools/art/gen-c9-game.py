# c9 그림을 게임 번들로: python -I tools/art/gen-c9-game.py → src/render/art/c9.ts
# 디자인 브랜치 tools/art-refs/gen_c9_data.py · gen_c9_stage.py 를 게임용으로 합친 것.
#   docs/design/concept-art/c9/blender/<무기 id>.png  (Blender 무기 20)
#   docs/design/concept-art/c9/stage/bg_<결>.png      (720×1280 판 한 장: mid · full)
#   docs/design/concept-art/c9/stage/tok_<종류>.png · beast_<종류>.png (적: 중간 · 전부)
# 를 webp data URI 로 묶는다 (플레이 빌드가 HTML 한 파일이라). 합쳐 1MB 아래로.
import base64, glob, io, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
C9 = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c9')
OUT = os.path.join(ROOT, 'src', 'render', 'art', 'c9.ts')

# 무기 id → 갈래 (옆모습, 보는 쪽 오른쪽 = 1)
W = [
  ('arm_shotgun', 'gun'), ('arm_sniper', 'gun'), ('arm_minigun', 'gun'), ('arm_rocket', 'gun'), ('arm_crossbow', 'gun'),
  ('arm_a_bomber', 'air'), ('arm_satellite', 'air'), ('arm_volcano', 'air'), ('arm_eagle', 'air'), ('arm_a_anchor', 'air'),
  ('arm_knight', 'charge'), ('arm_rhino', 'charge'), ('arm_train', 'charge'), ('arm_c_bikers', 'charge'), ('arm_c_dozer', 'charge'),
  ('arm_robot', 'summon'), ('arm_bear', 'summon'), ('arm_su_wolf', 'summon'), ('arm_su_crab', 'summon'), ('arm_su_kangaroo', 'summon'),
  # 12-04 시작 무기 24 (판마다 처음 카드에 나와서 가장 자주 보인다. 폭탄 탭 · 번개 손은 받침이 없어 뺌)
  ('arm_pistol', 'gun'), ('arm_smg', 'gun'), ('arm_tesla', 'ray'), ('arm_s_guitar', 'sound'), ('arm_s_howl', 'sound'),
  ('arm_c_tractor', 'charge'), ('arm_a_chili', 'air'), ('arm_meteor', 'air'),
  ('arm_soldier', 'summon'), ('arm_sheep', 'summon'), ('arm_cat', 'throw'), ('arm_sw_mosquito', 'swarm'),
  ('arm_sw_sparrows', 'swarm'), ('arm_sl_fairy', 'spirit'), ('arm_sl_ghost', 'spirit'), ('arm_mine', 'hand'),
  ('arm_tr_mines', 'trap'), ('arm_tr_spikes', 'trap'), ('arm_sp_boomerang', 'spinner'), ('arm_sp_disc', 'spinner'),
  ('arm_f_lava', 'field'), ('arm_f_holy', 'field'), ('arm_th_volley', 'throw'), ('arm_th_pinata', 'throw'),
]


def pack(path, longest, q, mode='RGBA'):
    im = Image.open(path).convert(mode)
    k = longest / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6)
    return {'w': im.width, 'h': im.height, 'src': 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()}


weapons = []
for wid, cat in W:
    p = os.path.join(C9, 'blender', wid + '.png')
    if not os.path.exists(p):
        continue
    # 받침 그림은 판에서 30~45px 안팎 → 160px 이면 DPR 3 에서도 넉넉하다
    d = pack(p, 160, 86)
    weapons.append({'id': wid, 'cat': cat, 'face': 1, **d})

stage = {'bg': {}, 'tok': {}, 'beast': {}}
for p in sorted(glob.glob(os.path.join(C9, 'stage', 'bg_*.png'))):
    stage['bg'][os.path.basename(p)[3:-4]] = pack(p, 1280, 84, 'RGB')
for set_ in ('tok', 'beast'):
    for p in sorted(glob.glob(os.path.join(C9, 'stage', set_ + '_*.png'))):
        kind = os.path.basename(p)[len(set_) + 1:-4]
        stage[set_][kind] = pack(p, 192 if kind == 'boss' else 128, 90)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: python -I tools/art/gen-c9-game.py (손으로 고치지 않는다)\n')
    f.write('export interface C9Pic { w: number; h: number; src: string }\n')
    f.write('export interface C9Weapon extends C9Pic { id: string; cat: string; face: 1 | -1 }\n')
    f.write('export const C9_WEAPONS: C9Weapon[] = ' + json.dumps(weapons) + ';\n')
    f.write('export const C9_STAGE: { bg: Record<string, C9Pic>; tok: Record<string, C9Pic>; beast: Record<string, C9Pic> } = ')
    f.write(json.dumps(stage) + ';\n')
print('weapons', len(weapons), {k: list(v) for k, v in stage.items()}, os.path.getsize(OUT), 'bytes')
