# c8 그리는 몫 파일: python3 tools/art-refs/brief_v2.py <몫 이름> <scratch> <refs 폴더> <slug...>
# → docs/design/concept-art/c8/tasks/<몫 이름>.md (공통 문법은 c8/brief.md, 화풍을 게임으로 옮기는 법은 game_styles.py)
# <scratch>: 점검판을 둘 임시 폴더 (v1 점검판은 <scratch>/v1check/<slug>.png 에 미리 만들어 둔다)
# <refs 폴더>: 그림체 레퍼런스에서 받은 steam/ · wiki/ (저장소에 넣지 않는 그림)
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from styles import S
from game_styles import G, EXTRA

name, scratch, refs, slugs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
P = {p[0]: p for p in json.load(open(os.path.join(ROOT, 'docs/design/concept-art/c7/pick.json')))['P']}
STY = {s['name']: s for s in S}


def ref_paths(style, slug):
    out = []
    for r in EXTRA.get(slug, []) + style['imgs']:
        kind, key = r.split(':')
        p = os.path.join(refs, kind, f'{key}.jpg')
        if os.path.exists(p):
            out.append(p)
    return out


lines = [f'# 몫 {name}', '',
         '공통 문법 · 그리는 법 · 점검표는 `docs/design/concept-art/c8/brief.md` — 먼저 읽는다. 아래는 화풍마다 기준 게임, 게임으로 옮기는 법, 그릴 무기.', '',
         f'- 임시 폴더 (점검판): `{scratch}`', f'- 그림 넣는 곳: `docs/design/concept-art/c8/<slug>/<무기 id>.svg`', '']
for slug in slugs:
    _, sname, ws = P[slug]
    st = STY[sname]
    game, how = G[slug]
    rp = ref_paths(st, slug)
    lines += [f'## {sname} — slug `{slug}`', '',
              f'- 기준: {game}',
              f'- 게임으로 옮기는 법: {how}',
              f'- 화풍 (원래 뜻): {st["line"]}',
              f'- 기준 게임 스크린샷 (Read 로 본다, 점검판 `--ref` 로도): ' + ' · '.join(f'`{p}`' for p in rp),
              f'- v1 점검판 (이걸 넘어서야 한다): `{scratch}/v1check/{slug}.png`', '',
              '| 무기 id | 이름 (갈래) | 무엇을 하나 | 게임에서 | 그릴 것 |', '| --- | --- | --- | --- | --- |']
    for wid, d, catName, nm, desc, kind, show in ws:
        draw = f'{nm} (v1 은 지난 테마 그림 — 점검판에서 보고 이 화풍 · 게임 문법으로 새로)' if d == 'R' else d
        lines.append(f'| `{wid}` | {nm} ({catName}) | {desc} | {show} | {draw} |')
    lines.append('')
out = os.path.join(ROOT, 'docs/design/concept-art/c8/tasks', f'{name}.md')
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w').write('\n'.join(lines) + '\n')
print(out)
