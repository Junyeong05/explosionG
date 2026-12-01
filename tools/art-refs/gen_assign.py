# 무기 × 그림체 배정 페이지: python3 gen_assign.py → art-assign.html (샘플 그림은 art-styles 와 같은 출처, webp data URI)
# 필요: steam.json · steam/ · wiki.json · wiki/ (gen.py 와 같은 폴더), arms.json (npx tsx tools/art-refs/arms-dump.ts)
import base64, html, io, json, os, sys
from collections import Counter, defaultdict
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from styles import GROUPS, S
from assign import A

e = html.escape
steam = json.load(open(os.path.join(HERE, 'steam.json')))
wiki = json.load(open(os.path.join(HERE, 'wiki.json')))
arms = {x['id'].replace('arm_', ''): x for x in json.load(open(os.path.join(HERE, 'arms.json')))}
CAT_ORDER = ['손공격', '총', '포격', '소환수', '주문', '함정', '공중', '돌격', '음파', '회전체', '장판', '광선', '투척', '떼', '정령', '방벽']
style_of = {s['name']: s for s in S}
assign = {a[0]: a for a in A}


def data_uri(path, w):
    im = Image.open(path).convert('RGB')
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=72, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def first_img(s):
    for r in s['imgs']:
        kind, key = r.split(':')
        if kind == 'steam':
            p = os.path.join(HERE, 'steam', f'{key}.jpg')
            app = key.split('_')[0]
            if os.path.exists(p):
                return data_uri(p, 520), steam[app]['name'].replace('™', '').replace('®', ''), f'https://store.steampowered.com/app/{app}/'
        else:
            p = os.path.join(HERE, 'wiki', f'{key}.jpg')
            if key in wiki and os.path.exists(p):
                return data_uri(p, 520), '원본 작품', wiki[key]['page']
    return None, '', ''


cards = []
by_cat = defaultdict(Counter)
for gid, gname, _ in GROUPS:
    group_cards = []
    for s in [x for x in S if x['g'] == gid]:
        if s['name'] not in assign:
            continue
        _, theme, desc, ids = assign[s['name']]
        src, cap, href = first_img(s)
        cats = defaultdict(list)
        for i in ids:
            w = arms[i]
            cats[w['catName']].append(w['name'])
            by_cat[w['catName']][s['name']] += 1
        rows = ''.join(
            f'<div class="crow"><span class="cat">{e(c)}</span><span class="ws">{"".join(f"<span class=w>{e(n)}</span>" for n in cats[c])}</span></div>'
            for c in CAT_ORDER if c in cats)
        small, board, _ = s['fit']
        fig = (f'<figure><img src="{src}" alt="{e(cap)} 화면" loading="lazy"><figcaption><a href="{href}" target="_blank" rel="noopener">{e(cap)}</a></figcaption></figure>'
               if src else '<div class="nofig">샘플 없음</div>')
        group_cards.append(
            f'<article class="card" data-names="{e(" ".join(arms[i]["name"] for i in ids))}">{fig}'
            f'<div class="body"><p class="style">{e(s["name"])} <span class="fit">판 위 {e(small)} · 카드 {e(board)}</span></p>'
            f'<h3>{e(theme)} <span class="n">{len(ids)}</span></h3><p class="desc">{e(desc)}</p>{rows}</div></article>')
    cards.append(f'<section id="{gid}"><h2>{e(gname)}</h2><div class="grid">{"".join(group_cards)}</div></section>')

# 갈래별로 거꾸로: 갈래 → 그림체(무기 수)
cat_rows = ''.join(
    f'<tr><th scope="row">{e(c)} <span class="n">{sum(by_cat[c].values())}</span></th><td>'
    + ' · '.join(f'{e(st)} <b>{n}</b>' for st, n in by_cat[c].most_common()) + '</td></tr>'
    for c in CAT_ORDER if c in by_cat)
nav = ''.join(f'<a href="#{g}">{e(n)}</a>' for g, n, _ in GROUPS) + '<a href="#bycat">갈래별로</a>'
total = sum(len(a[3]) for a in A)

page = f'''<title>무기 그림체 배정</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>
/* 화풍 카드: 샘플 한 장 + 묶음 주제 + 그리는 법 + 갈래별 무기. 맨 아래 갈래별 거꾸로 보기 */
:root {{
  --bg: #f2f3f5; --card: #ffffff; --fg: #1b1d22; --mute: #5b606b; --line: #dcdfe5; --accent: #3446b8;
  --chip: #eef0f4; --hit: #ffe58a; --font: 'IBM Plex Sans KR', system-ui, sans-serif; color-scheme: light;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #121318; --card: #1b1d24; --fg: #eceef2; --mute: #a3a8b4; --line: #2e313b; --accent: #9aa8ff; --chip: #252833; --hit: #6b5a12; color-scheme: dark }} }}
:root[data-theme="dark"] {{ --bg: #121318; --card: #1b1d24; --fg: #eceef2; --mute: #a3a8b4; --line: #2e313b; --accent: #9aa8ff; --chip: #252833; --hit: #6b5a12; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--font); margin: 0 }}
body::before {{ content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--bg) }}
main {{ max-width: 1180px; margin: 0 auto; padding-block: 28px 64px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }}
h1 {{ font-size: 28px; margin: 0 0 6px; text-wrap: balance }}
.lead {{ color: var(--mute); margin: 0 0 14px; max-width: 74ch }}
.top {{ position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--bg); display: flex; flex-wrap: wrap; gap: 6px 16px; align-items: center; padding: 10px 0; border-bottom: 1px solid var(--line) }}
.top a {{ color: var(--fg); text-decoration: none; font-weight: 600; font-size: 14px }}
.top a:hover, .top a:focus-visible {{ color: var(--accent) }}
.find {{ margin-left: auto; display: flex; gap: 6px; align-items: center; font-size: 13px; color: var(--mute) }}
.find input {{ font: inherit; font-size: 14px; padding: 4px 10px; border: 1px solid var(--line); border-radius: 8px; background: var(--card); color: var(--fg); width: 11em }}
.find input:focus-visible, a:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px }}
h2 {{ font-size: 21px; margin: 32px 0 10px; padding-top: 10px; border-top: 2px solid var(--line); scroll-margin-top: 60px }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px }}
@media (max-width: 420px) {{ .grid {{ grid-template-columns: 1fr }} .find {{ margin-left: 0 }} }}
.card {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; overflow: hidden; min-width: 0 }}
.card[hidden] {{ display: none }}
figure {{ margin: 0; position: relative; background: #000 }}
figure img {{ display: block; width: 100%; aspect-ratio: 16 / 7; object-fit: cover; max-width: 100% }}
figcaption {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 12px 8px 4px; font-size: 11px; background: linear-gradient(transparent, rgba(0,0,0,.75)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }}
figcaption a {{ color: #f2f2f2; text-decoration: none }}
.nofig {{ aspect-ratio: 16 / 7; background: var(--chip); display: grid; place-items: center; color: var(--mute); font-size: 13px }}
.body {{ padding: 10px 14px 14px; display: flex; flex-direction: column; gap: 6px }}
.style {{ margin: 0; font-size: 12.5px; font-weight: 600; color: var(--accent); letter-spacing: .02em }}
.fit {{ color: var(--mute); font-weight: 500; margin-left: 4px }}
h3 {{ margin: 0; font-size: 18px }}
.n {{ color: var(--mute); font-weight: 500; font-size: 13px; font-variant-numeric: tabular-nums }}
.desc {{ margin: 0; font-size: 13.5px; color: var(--mute) }}
.crow {{ display: grid; grid-template-columns: 4.2em 1fr; gap: 6px; align-items: start }}
.cat {{ font-size: 12.5px; font-weight: 600; padding-top: 2px }}
.ws {{ display: flex; flex-wrap: wrap; gap: 4px }}
.w {{ font-size: 12.5px; background: var(--chip); border-radius: 6px; padding: 1px 7px }}
.w.hit {{ background: var(--hit); font-weight: 600 }}
.tablewrap {{ overflow-x: auto; border: 1px solid var(--line); border-radius: 10px; background: var(--card) }}
table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; min-width: 560px }}
th, td {{ text-align: left; vertical-align: top; padding: 7px 12px; border-bottom: 1px solid var(--line) }}
th {{ white-space: nowrap; font-weight: 600 }}
tr:last-child th, tr:last-child td {{ border-bottom: 0 }}
td b {{ font-variant-numeric: tabular-nums }}
.foot {{ margin-top: 32px; color: var(--mute); font-size: 12.5px; max-width: 80ch }}
</style>
<main>
<h1>무기 그림체 배정</h1>
<p class="lead">그림체 레퍼런스의 화풍 {len(A)}가지에 무기 {total}종(공격 무기 327 + 방벽 6)을 하나씩 배정했다. 기준은 무기가 무엇인가: 그 화풍의 주제와 맞는 무기끼리 묶었다 (요괴는 우키요에, 슬랩스틱 낙하물은 고무호스 카툰, 주문은 HD-2D …). 카드마다 샘플 한 장, 묶음 주제, 그리는 법, 갈래별 무기.</p>
<nav class="top" aria-label="묶음">{nav}<label class="find" for="q">무기 찾기 <input id="q" type="search" placeholder="예: 리볼버" autocomplete="off"></label></nav>
{''.join(cards)}
<section id="bycat"><h2>갈래별로 보기</h2><p class="lead">갈래마다 무기가 어느 그림체로 나뉘었나 (숫자 = 무기 수).</p>
<div class="tablewrap"><table><tbody>{cat_rows}</tbody></table></div></section>
<p class="foot">샘플은 그림체 레퍼런스와 같다 (스팀 상점 스크린샷 · 위키미디어 원본). 판 위 · 카드 표시는 그 화풍이 우리 판 20~30px · 큰 그림에서 읽히나 (○ · △ · ×). 배정은 첫 틀이라 갈래 안에서 그림체가 갈리는 것이 정상이다.</p>
</main>
<script>
(() => {{
  const q = document.getElementById('q');
  const cards = [...document.querySelectorAll('.card')];
  q.addEventListener('input', () => {{
    const t = q.value.trim();
    for (const c of cards) {{
      let any = !t;
      for (const w of c.querySelectorAll('.w')) {{
        const hit = !!t && w.textContent.includes(t);
        w.classList.toggle('hit', hit);
        if (hit) any = true;
      }}
      c.hidden = !any;
    }}
    for (const s of document.querySelectorAll('section[id]:not(#bycat)')) s.hidden = t !== '' && !s.querySelector('.card:not([hidden])');
  }});
}})();
</script>
'''
out = os.path.join(HERE, 'art-assign.html')
open(out, 'w').write(page)
print(out, round(len(page) / 1024), 'KB', total, 'weapons', len(A), 'styles')
