"""합성 그림 규칙 미리보기 (fuse-art) 에 쓸 카드 컷만 c11cards.ts 에서 뽑는다.
  py -3 -I tools/showcase/gen-fuse-art.py   → tools/showcase/pages/fuse-art-data.ts
(c11cards.ts 는 2.5MB 라 페이지에 통째로 넣지 않는다. 판 컷은 c11.ts 가 이미 runtime 에 들어 있다)
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
IDS = [
    'th_axe', 'tr_cheese', 'f_quicksand', 'sw_butterfly', 'pistol', 'dragon', 'su_wolf', 'f_lava',
    'bear', 'tr_ice', 'sp_compass', 'sw_bats', 's_guitar', 'sl_frost', 'laser', 'flamer',
]
src = (ROOT / 'src/render/art/c11cards.ts').read_text(encoding='utf8')
body = src[src.index('= [') + 2:src.rindex(']') + 1]
cards = {c['id']: c for c in json.loads(body)}
out = [cards['arm_' + i] for i in IDS]
txt = '// 만든 파일: py -3 -I tools/showcase/gen-fuse-art.py (손으로 고치지 않는다)\n'
txt += "import type { C11Weapon } from '../../../src/render/art/c11';\n"
txt += '/** 합성 그림 규칙 미리보기에 쓰는 카드 컷 (c11cards.ts 에서 뽑음) */\n'
txt += 'export const FA_CARDS: C11Weapon[] = ' + json.dumps(out, ensure_ascii=False) + ';\n'
(ROOT / 'tools/showcase/pages/fuse-art-data.ts').write_text(txt, encoding='utf8')
print(len(out), 'cards', len(txt) // 1024, 'KB')
