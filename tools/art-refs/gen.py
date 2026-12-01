# 그림체 레퍼런스 페이지 만들기: python3 gen.py → art-styles.html (Artifact 로 올리는 판, 이미지는 webp data URI)
import base64, html, io, json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from styles import GROUPS, S

HERE = os.path.dirname(os.path.abspath(__file__))
steam = json.load(open(os.path.join(HERE, 'steam.json')))
wiki = json.load(open(os.path.join(HERE, 'wiki.json'))) if os.path.exists(os.path.join(HERE, 'wiki.json')) else {}
WIKI_NAME = {
  'hokusai': ('가쓰시카 호쿠사이 「가나가와 해변의 높은 파도 아래」', '1831경'),
  'kuniyoshi': ('우타가와 쿠니요시 「요괴 해골과 다키야샤 공주」', '1844경'),
  'tohaku': ('하세가와 도하쿠 「송림도 병풍」', '16세기'),
  'sotatsu': ('다와라야 소타츠 「풍신뇌신도」', '17세기'),
  'rembrandt': ('렘브란트 「야경」', '1642'),
  'durer': ('알브레히트 뒤러 「코뿔소」 목판화', '1515'),
  'mucha': ('알폰스 무하', '1896'),
  'berry': ('「베리 공의 매우 호화로운 기도서」 10월', '15세기'),
  'monet': ('클로드 모네 「인상, 해돋이」', '1872'),
  'bruegel': ('피터르 브뤼헐 「죽음의 승리」', '1562경'),
  'qingming': ('장택단 「청명상하도」', '12세기'),
  'jakhodo': ('작자 미상 「작호도(까치와 호랑이)」', '조선 후기'),
}
e = html.escape


def data_uri(path: str, w: int) -> str:
    im = Image.open(path).convert('RGB')
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=72, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def img(ref: str, big: bool):
    kind, key = ref.split(':')
    if kind == 'steam':
        app, n = key.split('_')
        meta = steam.get(app)
        p = os.path.join(HERE, 'steam', f'{key}.jpg')
        if not meta or not os.path.exists(p):
            return None
        dev = ((meta.get('dev') or [''])[0]).replace(', Inc.', '').replace(' Co., Ltd.', '').replace(', Ltd.', '').replace('Inc.', '').strip()
        year = (meta.get('date') or '')[-4:]
        cap = f"{meta['name'].replace('™','').replace('®','')} · {dev}{' · ' + year if year.isdigit() else ''}"
        return dict(src=data_uri(p, 560 if big else 360), cap=cap, href=f'https://store.steampowered.com/app/{app}/', alt=f"{meta['name']} 게임 화면")
    p = os.path.join(HERE, 'wiki', f'{key}.jpg')
    if key not in wiki or not os.path.exists(p):
        return None
    name, year = WIKI_NAME.get(key, (key, ''))
    return dict(src=data_uri(p, 560 if big else 360), cap=f'{name} · {year} · 원본 작품', href=wiki[key]['page'], alt=name)


MARK = {'○': ('good', '잘 읽힘'), '△': ('mid', '손봐야 함'), '×': ('bad', '안 읽힘')}


def card(s):
    imgs = [x for x in (img(r, i == 0) for i, r in enumerate(s['imgs'])) if x]
    small, board, cost = s['fit']
    fig = ''.join(
        f'<figure class="{"main" if i == 0 else "sub"}"><img src="{x["src"]}" alt="{e(x["alt"])}" loading="lazy">'
        f'<figcaption><a href="{x["href"]}" target="_blank" rel="noopener">{e(x["cap"])}</a></figcaption></figure>'
        for i, x in enumerate(imgs))
    def chip(label, v):
        cls, word = MARK.get(v, ('mid', v))
        return f'<span class="chip {cls}"><b>{e(label)}</b> {e(v)}<span class="sr"> ({word})</span></span>'
    if not imgs:
        # 위키미디어가 요청을 막아 그림을 못 받았을 때: 작품 이름 + 찾아보기 링크
        names = [WIKI_NAME.get(r.split(':')[1], (r, ''))[0] for r in s['imgs'] if r.startswith('wiki:')]
        q = '+'.join(n.replace(' ', '+') for n in names[:1])
        fig = (f'<div class="nofig"><p>{e(" · ".join(names))}</p>'
               f'<a href="https://commons.wikimedia.org/w/index.php?search={e(q)}" target="_blank" rel="noopener">위키미디어에서 보기</a></div>')
    return (f'<article class="style">'
            f'<div class="figs n{min(max(len(imgs), 1), 3)}">{fig}</div>'
            f'<div class="body"><h3>{e(s["name"])}</h3><p class="line">{e(s["line"])}</p>'
            f'<div class="chips">{chip("판 위", small)}{chip("받침 · 카드", board)}<span class="chip cost"><b>품</b> {e(cost)}</span></div>'
            f'<p class="cats"><b>어울리는 곳</b> {e(s["cats"])}</p>'
            f'<p class="note">{e(s["note"])}</p></div></article>')


sections = []
for gid, gname, glead in GROUPS:
    cards = ''.join(card(s) for s in S if s['g'] == gid)
    n = sum(1 for s in S if s['g'] == gid)
    sections.append(f'<section id="{gid}"><header class="ghead"><h2>{e(gname)}</h2><span class="count">{n}</span><p>{e(glead)}</p></header><div class="grid">{cards}</div></section>')
nav = ''.join(f'<a href="#{g}">{e(n)}</a>' for g, n, _ in GROUPS)

page = f'''<title>그림체 레퍼런스</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>
/* 화풍 카탈로그: 묶음마다 카드 격자, 카드 = 샘플 그림 + 특징 + 우리 게임에 넣을 때 */
:root {{
  --bg: #f2f3f5; --card: #ffffff; --fg: #1b1d22; --mute: #5b606b; --line: #dcdfe5;
  --accent: #3446b8; --good: #1d7a46; --mid: #9a6400; --bad: #b3261e; --chipbg: #eef0f4;
  --font: 'IBM Plex Sans KR', system-ui, sans-serif; color-scheme: light;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #121318; --card: #1b1d24; --fg: #eceef2; --mute: #a3a8b4; --line: #2e313b;
  --accent: #9aa8ff; --good: #6fd39b; --mid: #f0b85a; --bad: #ff8a80; --chipbg: #252833; color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #121318; --card: #1b1d24; --fg: #eceef2; --mute: #a3a8b4; --line: #2e313b;
  --accent: #9aa8ff; --good: #6fd39b; --mid: #f0b85a; --bad: #ff8a80; --chipbg: #252833; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--font); margin: 0 }}
body::before {{ content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--bg) }}
main {{ max-width: 1180px; margin: 0 auto; padding-block: 28px 64px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }}
h1 {{ font-size: 28px; margin: 0 0 6px; text-wrap: balance }}
.lead {{ color: var(--mute); margin: 0 0 18px; max-width: 72ch }}
.top {{ position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--bg); display: flex; flex-wrap: wrap; gap: 6px 16px; padding: 10px 0; border-bottom: 1px solid var(--line) }}
.top a {{ color: var(--fg); text-decoration: none; font-weight: 600; font-size: 14px }}
.top a:hover, .top a:focus-visible {{ color: var(--accent) }}
a:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px }}
.rules {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin: 16px 0 8px }}
.rule {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; min-width: 0 }}
.rule h3 {{ margin: 0 0 4px; font-size: 15px }}
.rule p, .rule li {{ margin: 0; color: var(--mute); font-size: 13.5px }}
.rule ul {{ margin: 0; padding-left: 18px }}
.ghead {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; margin: 36px 0 10px; padding-top: 10px; border-top: 2px solid var(--line); scroll-margin-top: 56px }}
.ghead h2 {{ margin: 0; font-size: 22px }}
.ghead .count {{ color: var(--mute); font-variant-numeric: tabular-nums; font-size: 14px }}
.ghead p {{ margin: 0; color: var(--mute); font-size: 14px; flex-basis: 100% }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px }}
@media (max-width: 420px) {{ .grid {{ grid-template-columns: 1fr }} }}
.style {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; overflow: hidden; min-width: 0; display: flex; flex-direction: column }}
.figs {{ display: grid; gap: 2px; background: var(--line) }}
.figs.n2 {{ grid-template-columns: 2fr 1fr }}
.figs.n3 {{ grid-template-columns: 2fr 1fr; grid-template-rows: auto auto }}
.figs.n3 .main {{ grid-row: span 2 }}
figure {{ margin: 0; position: relative; background: #000; min-width: 0 }}
figure img {{ display: block; width: 100%; height: 100%; object-fit: cover; aspect-ratio: 16 / 9; max-width: 100% }}
.figs.n3 .main img {{ aspect-ratio: auto; min-height: 100% }}
figcaption {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 14px 8px 5px; font-size: 11px; line-height: 1.3; background: linear-gradient(transparent, rgba(0,0,0,.78)) }}
figcaption a {{ color: #f2f2f2; text-decoration: none }}
.sub figcaption {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis }}
figcaption a:hover {{ text-decoration: underline }}
.body {{ padding: 12px 14px 14px; display: flex; flex-direction: column; gap: 6px }}
.body h3 {{ margin: 0; font-size: 17px }}
.line {{ margin: 0; font-size: 14px }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px }}
.chip {{ font-size: 12.5px; background: var(--chipbg); border-radius: 999px; padding: 1px 9px; white-space: nowrap }}
.chip b {{ font-weight: 600; color: var(--mute); margin-right: 2px }}
.chip.good {{ color: var(--good) }} .chip.mid {{ color: var(--mid) }} .chip.bad {{ color: var(--bad) }}
.cats, .note {{ margin: 0; font-size: 13px; color: var(--mute) }}
.cats b {{ color: var(--fg); font-weight: 600; margin-right: 4px }}
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0) }}

.nofig {{ aspect-ratio: 16 / 9; background: var(--chipbg); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; padding: 12px; text-align: center }}
.nofig p {{ margin: 0; font-size: 13.5px }}
.nofig a {{ color: var(--accent); font-size: 13px }}
.foot {{ margin-top: 40px; color: var(--mute); font-size: 12.5px; max-width: 80ch }}
</style>
<main>
<h1>그림체 레퍼런스</h1>
<p class="lead">무기마다 그림 자체의 느낌을 다르게 줄 수 있는 화풍 {len(S)}가지. 그 화풍을 쓴 실제 게임 화면과, 뿌리가 되는 원본 작품을 샘플로 붙였다. 카드마다 우리 게임(세로 390px, 어두운 판, 판 위 유닛 20~30px, 무기 327종)에 넣을 때를 적었다.</p>
<nav class="top" aria-label="묶음">{nav}</nav>
<div class="rules">
  <div class="rule"><h3>판 위 (20~30px, 어두운 바탕)</h3><p>굵은 윤곽 · 평면 색 · 강한 실루엣이 있는 화풍만 그림체가 남는다. 회화 · 실사 · 수채는 뭉개진다. <b>○</b> 잘 읽힘 · <b>△</b> 윤곽을 굵히는 등 손봐야 함 · <b>×</b> 안 읽힘.</p></div>
  <div class="rule"><h3>받침 · 카드 · 도감 (큰 그림)</h3><p>레벨 업 카드, 합성 순간, 도감처럼 크게 보는 자리는 어떤 화풍이든 된다. 무기의 "그림체 차이"를 가장 크게 보여 줄 수 있는 자리.</p></div>
  <div class="rule"><h3>품 (무기 327종을 만들 때)</h3><p>낮음: 픽셀 · 평면 · 로우폴리 · 플래시 카툰. 보통: 손그림 · 판화 · 동양화. 높음: 회화 · 실사 렌더 · 3D. 컵헤드식 손그림 애니는 매우 높음.</p></div>
  <div class="rule"><h3>그림체를 한 판에 섞는 법</h3><ul><li>같은 테두리 · 같은 받침 · 같은 크기 상한 (여러 작품 캐릭터를 한 게임에 모은 대전 게임처럼)</li><li>카드 틀로 묶기 (그림은 제각각이어도 틀이 같으면 한 게임: 슬레이 더 스파이어 · 카드 게임들)</li><li>섞이는 까닭을 세계관으로 (인스크립션)</li></ul></div>
</div>
{''.join(sections)}
<p class="foot">게임 화면은 각 게임의 스팀 상점 스크린샷, 원본 작품은 위키미디어 공용(저작권 끝난 작품)에서 가져왔다. 그림을 누르면 출처가 열린다. 내부 참고용.</p>
</main>
'''
out = os.path.join(HERE, 'art-styles.html')
open(out, 'w').write(page)
print(out, round(len(page) / 1024), 'KB', sum(1 for s in S), 'styles')
