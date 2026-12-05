# 다시 그린 것만 전/후: py -3 -I tools/art-refs/c11_page/redo_page.py <출력 html>
# 전 = 처음 다시 그리기 커밋 바로 앞 (git), 후 = 지금 파일
import base64, io, json, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
MAP = {m['id']: m for m in json.load(open(os.path.join(HERE, 'style-map.json'), encoding='utf-8'))}
# (첫 다시 그리기 커밋, 무기들). 거울은 두 번 고쳐서 처음 것을 전으로
ROUNDS = [
    ('0f089bc', ['arm_ninja', 'arm_quake', 'arm_r_mirror', 'arm_s_drum', 'arm_su_crab', 'arm_tr_lego']),
    ('7fb9fa1', ['arm_dragon', 'arm_tornado']),
    ('df360a7', ['arm_c_mammoth', 'arm_dino', 'arm_penguin', 'arm_su_pigs', 'arm_su_shark']),
]
NAMES = {'ukiyo': '우키요에', 'oil': '서양 판타지 유화', 'natural': '박물학 도판'}


def pack(im, side):
    im = im.convert('RGBA')
    im.thumbnail((side, side), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=85, method=4)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


def old(commit, path):
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{commit}^:{path}'], capture_output=True).stdout
    return Image.open(io.BytesIO(raw)) if raw else None


rows = []
for commit, ids in ROUNDS:
    for i in ids:
        st = MAP[i]['style']
        c, b = f'docs/design/concept-art/c11/{st}/{i}.png', f'docs/design/concept-art/c11board/{st}/{i}.png'
        oc, ob = old(commit, c), old(commit, b)
        rows.append({'id': i, 'name': MAP[i]['name'], 'style': NAMES.get(st, st), 'what': MAP[i]['why'].split('=')[0].strip(),
                     'oc': pack(oc, 300) if oc else '', 'ob': pack(ob, 64) if ob else '',
                     'nc': pack(Image.open(os.path.join(ROOT, c)), 300), 'nb': pack(Image.open(os.path.join(ROOT, b)), 64)})

esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
cards = ''.join(f'''<article><h2>{esc(r['name'])} <small>{esc(r['style'])} · {esc(r['what'])}</small></h2>
<div class="pair"><figure><figcaption>전</figcaption><div class="c"><img src="{r['oc']}" alt="{esc(r['name'])} 전"></div>
<div class="b"><img class="x1" src="{r['ob']}" alt=""><img class="x2" src="{r['ob']}" alt=""></div></figure>
<figure><figcaption>지금</figcaption><div class="c"><img src="{r['nc']}" alt="{esc(r['name'])} 지금"></div>
<div class="b"><img class="x1" src="{r['nb']}" alt=""><img class="x2" src="{r['nb']}" alt=""></div></figure></div></article>''' for r in rows)

html = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>다시 그린 무기</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;700&display=swap">
<style>
:root {{ color-scheme: dark; --bg: #121419; --board: #1a1d25; --panel: #191c23; --line: #2b2f39; --ink: #ebe7de; --mute: #9b978b; --gold: #e0a84a }}
* {{ box-sizing: border-box; min-width: 0 }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 "IBM Plex Sans KR", "Malgun Gothic", system-ui, sans-serif; overflow-x: clip }}
.wrap {{ max-width: 1100px; margin: 0 auto; padding: 28px max(16px, 3vw) 100px }}
h1 {{ font-size: clamp(28px, 4.4vw, 40px); line-height: 1.1; margin: 0 0 8px }}
.lead {{ color: var(--mute); margin: 0 0 20px }}
article {{ border-top: 1px solid var(--line); padding: 18px 0 }}
h2 {{ font-size: 20px; margin: 0 0 10px }} h2 small {{ font-size: 14px; color: var(--mute); font-weight: 400; margin-left: 6px }}
.pair {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px }}
figure {{ margin: 0; background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 10px }}
figure:last-child {{ border-color: #4a4232 }}
figcaption {{ font-size: 13px; color: var(--mute); margin-bottom: 6px }} figure:last-child figcaption {{ color: var(--gold) }}
.c {{ background: #0f1115; border-radius: 6px; display: grid; place-items: center; aspect-ratio: 4 / 3 }}
.c img {{ max-width: 100%; max-height: 100%; object-fit: contain }}
.b {{ display: flex; align-items: center; gap: 12px; background: var(--board); border-radius: 6px; padding: 8px; margin-top: 8px }}
.x1 {{ width: 28px; height: 28px; object-fit: contain }} .x2 {{ width: 56px; height: 56px; object-fit: contain }}
@media (max-width: 600px) {{ .pair {{ gap: 8px }} figure {{ padding: 6px }} }}
</style></head><body><div class="wrap">
<h1>다시 그린 무기 {len(rows)}</h1>
<p class="lead">왼쪽이 전, 오른쪽이 지금. 아래 남색 칸은 판 그림을 실제 게임 크기 (28px) 와 두 배로.</p>
{cards}
</div></body></html>'''
out = sys.argv[1]
open(out, 'w', encoding='utf-8', newline='\n').write(html)
print(len(rows), os.path.getsize(out))
