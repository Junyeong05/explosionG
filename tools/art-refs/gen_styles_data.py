# 화풍별 스프라이트 PNG + 지난 테마 그림(다시 쓰는 것) → tools/showcase/pages/styles-data.ts
# python3 tools/art-refs/gen_styles_data.py <pick.json> <PNG 폴더>          → styles-data.ts (v1, c7: 지난 테마 그림을 다시 씀)
# python3 tools/art-refs/gen_styles_data.py <pick.json> <PNG 폴더> --v2     → styles-data2.ts (v2 게임 에셋, c8: 모두 새 그림, STYLE_ART2 만)
import base64, io, json, os, re, sys
from PIL import Image
pick, pngdir = sys.argv[1], sys.argv[2]
V2 = '--v2' in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = json.load(open(pick))['P']
# 다시 쓰는 그림: themes-data.ts 의 무기 id → (src, w, h, face)
td = open(os.path.join(ROOT, 'tools/showcase/pages/themes-data.ts')).read()
old = {}
for line in td.splitlines():
    line = line.strip().rstrip(',')
    if line.startswith('{"id"'):
        o = json.loads(line)
        old[o['id']] = o
cats = {x['id']: x['cat'] for x in json.load(open(os.path.join(ROOT, 'tools/art-refs/arms.json')))}
sys.path.insert(0, os.path.join(ROOT, 'tools/art-refs'))
from styles import S, GROUPS
from assign import A
STY = {x['name']: x for x in S}
ASG = {a[0]: a for a in A}
rows, styles, miss = [], [], []
for slug, name, ws in P:
    ids = []
    for wid, d, catName, nm, desc, kind, show in ws:
        aid = 'arm_' + wid
        if d == 'R' and not V2:
            o = old.get(aid)
            if not o:
                miss.append((slug, wid, '다시 쓸 그림 없음'))
                continue
            rows.append(dict(id=aid, style=slug, cat=o['cat'], name=nm, w=o['w'], h=o['h'], face=o['face'], src=o['src'], reused=True))
        else:
            p = os.path.join(pngdir, slug, f'{wid}.png')
            if not os.path.exists(p):
                miss.append((slug, wid, '그림 없음'))
                continue
            im = Image.open(p).convert('RGBA')
            bb = im.getbbox()
            if bb: im = im.crop(bb)
            im.thumbnail((128, 128), Image.LANCZOS)
            buf = io.BytesIO(); im.save(buf, 'WEBP', quality=88, method=6)
            rows.append(dict(id=aid, style=slug, cat=cats[aid], name=nm, w=im.width, h=im.height, face=1,
                             src='data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode(), reused=False))
        ids.append(aid)
    st = STY[name]
    styles.append(dict(slug=slug, name=name, group=st['g'], line=st['line'], fit=list(st['fit']), theme=ASG[name][1], how=ASG[name][2], ids=ids))
if V2:
    out = ['/** v2 게임 에셋 (c8): 화풍 34가지마다 무기 다섯쯤, 모두 새로 그림 (tools/art-refs/gen_styles_data.py --v2 가 만든다, 손으로 고치지 않는다) */',
           "import type { StyleArt } from './styles-data';",
           'export const STYLE_ART2: StyleArt[] = [']
    out += ['  ' + json.dumps(r, ensure_ascii=False) + ',' for r in rows]
    out.append('];')
    open(os.path.join(ROOT, 'tools/showcase/pages/styles-data2.ts'), 'w').write('\n'.join(out) + '\n')
    from game_styles import G as GAME
    def short(h):
        # 페이지용: 그리는 사람에게 준 기술 메모 (viewBox · rect · crispEdges …) 는 빼고 앞 두 문장만
        h = re.sub(r'\s*\([^()]*(?:viewBox|rect|crispEdges|radialGradient|v1)[^()]*\)', '', h)
        return ' '.join(re.split(r'(?<=[.다])\s+', h)[:2])
    how = {k: f'{g}처럼. {short(h)}' for k, (g, h) in GAME.items()}
    open(os.path.join(ROOT, 'tools/showcase/pages/styles-game.ts'), 'w').write(
        '/** 화풍을 게임 에셋으로 옮기는 법 (tools/art-refs/game_styles.py → gen_styles_data.py --v2, 손으로 고치지 않는다) */\n'
        'export const GAME_HOW: Record<string, string> = ' + json.dumps(how, ensure_ascii=False, indent=1) + ';\n')
    print('v2 art', len(rows), 'KB', round(sum(len(r['src']) for r in rows) / 1024), 'missing', miss)
    sys.exit(0)
out = ['/** 화풍 34가지마다 무기 다섯쯤의 그림 (tools/art-refs/gen_styles_data.py 가 만든다, 손으로 고치지 않는다). reused = 지난 테마 시안 그림 */',
       'export interface StyleArt { id: string; style: string; cat: string; name: string; w: number; h: number; face: 1 | -1; src: string; reused: boolean }',
       'export interface StylePick { slug: string; name: string; group: string; line: string; fit: string[]; theme: string; how: string; ids: string[] }',
       'export const STYLE_GROUPS: [string, string, string][] = ' + json.dumps([list(g) for g in GROUPS], ensure_ascii=False) + ';',
       'export const STYLE_PICKS: StylePick[] = ' + json.dumps(styles, ensure_ascii=False) + ';',
       'export const STYLE_ART: StyleArt[] = [']
out += ['  ' + json.dumps(r, ensure_ascii=False) + ',' for r in rows]
out.append('];')
open(os.path.join(ROOT, 'tools/showcase/pages/styles-data.ts'), 'w').write('\n'.join(out) + '\n')
print('art', len(rows), 'reused', sum(r['reused'] for r in rows), 'KB', round(sum(len(r['src']) for r in rows) / 1024), 'missing', miss)
