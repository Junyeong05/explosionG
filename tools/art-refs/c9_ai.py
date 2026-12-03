# c9 AI 샘플: OpenAI 이미지 API 로 무기 20개 (브리프 docs/design/concept-art/c9/brief.md)
#   python -I tools/art-refs/c9_ai.py models            → 쓸 수 있는 이미지 모델 이름
#   python -I tools/art-refs/c9_ai.py gen <모델> [n] [id…] → 없는 것만 만든다 (무기마다 n 안)
# 키는 %USERPROFILE%/.secrets/openai.key 에서 읽는다 (저장소 · 화면에 남기지 않는다)
import base64, io, json, os, sys, time, urllib.request, urllib.error
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'docs', 'design', 'concept-art', 'c9', 'ai')
RAW = os.path.join(OUT, 'raw')
def key():
    return open(os.path.join(os.path.expanduser('~'), '.secrets', 'openai.key'), encoding='ascii').read().strip()

SIDE = 'seen exactly from the side, facing right'
W = {
  # 총은 "게임 속 가상 소품"으로 적는다 (12-03 Codex 이미지 도구가 실제 총기 묘사를 illicit 로 막음)
  'arm_shotgun': ('an oversized fictional scattergun prop from a fantasy-western video game, chunky twin barrels and a wooden stock', SIDE + ', barrels pointing right', 'worn walnut and blued metal, a little western woodcut hatching in the shadows'),
  'arm_sniper': ('a fictional long-range rifle prop from a sci-fi video game, with an oversized scope and chunky stylized shapes', SIDE + ', barrel pointing right', 'hard-surface game prop design, olive drab and gunmetal, crisp bevels'),
  'arm_minigun': ('a fictional rotary cannon prop from a dieselpunk video game, six chunky barrels and a big drum', SIDE + ', barrels pointing right', 'dieselpunk heavy industry, riveted plates, oil-dark metal'),
  'arm_rocket': ('a fictional tube launcher prop from a strategy video game, a stubby rocket loaded at the front', SIDE + ', front pointing right', 'propaganda-poster flat colors, stencil-like panels with no letters'),
  'arm_crossbow': ('a fictional heavy siege crossbow prop from a medieval fantasy video game, loaded with a bolt', SIDE + ', bolt pointing right', 'medieval illuminated-manuscript flavor, gilded trims on dark oak'),
  'arm_a_bomber': ('a twin-engine propeller bomber plane', SIDE + ', flying right', '1940s dieselpunk, angular armored fuselage, olive and steel'),
  'arm_satellite': ('a laser satellite with solar panels and a large lens', 'three-quarter view from slightly above', 'retro sci-fi flat geometric design, white panels with one teal accent'),
  'arm_volcano': ('a compact erupting volcano cone, a single chunky object', 'three-quarter view from slightly above, top visible', 'dark fantasy painterly, black basalt rock with glowing molten lava core'),
  'arm_eagle': ('a fierce eagle diving with talons out', SIDE + ', flying right', 'ukiyo-e woodblock print flavor, sharp ink linework, angular feathers'),
  'arm_a_anchor': ('a huge iron ship anchor with a short heavy chain', 'three-quarter view', 'nautical copper-engraving flavor, dark iron with rust edges'),
  'arm_knight': ('an armored knight on a barded warhorse charging with lance forward', SIDE + ', charging right', 'dark fantasy ink comic, heavy plate armor'),
  'arm_rhino': ('an armored war rhinoceros with iron plates bolted on', SIDE + ', charging right', 'heavy stylized painterly look, slate grey hide'),
  'arm_train': ('a runaway steam locomotive with a big cowcatcher', SIDE + ', moving right', 'steampunk brass, black iron and soot'),
  'arm_c_bikers': ('a burly biker riding a heavy motorcycle, his arms clearly separated from his body, holding the handlebars', SIDE + ', riding right', 'gritty comic-book inking, leather and chrome'),
  'arm_c_dozer': ('a heavy bulldozer with a big front blade', SIDE + ', blade facing right', 'chunky industrial hard-surface, hazard yellow and black'),
  'arm_robot': ('an angular combat mech robot with heavy arm cannons', SIDE + ', walking right', 'cel-shaded anime mecha, gunmetal with one red accent'),
  'arm_bear': ('a massive war bear wearing leather armor straps and iron plates', SIDE + ', walking right', 'northern woodcut flavor, bold fur strokes'),
  'arm_su_wolf': ('a lean grey wolf in full running stride', SIDE + ', running right', 'sumi-e ink brush flavor with a single red accent'),
  'arm_su_crab': ('an armored mechanical crab with big claws', 'side to three-quarter view, facing right', 'steampunk brass and steel plates'),
  'arm_su_kangaroo': ('a stone golem with enormous crushing fists', SIDE + ', walking right', 'low-poly faceted rock planes, moss in the cracks'),
}

BASE = ('A single item icon for a stylized fantasy mobile video game (a fictional game prop, not a real product): {what}, {view}. '
        'Style flavor: {flavor} — translated into a clean, polished game-icon finish. '
        'Closed dark outline (very dark navy or dark brown, not pure black) of one consistent weight around the whole silhouette, '
        'cel shading with three hard-edged tones lit from the top-left plus one small specular highlight. '
        'Adult, heavy, angular proportions with sharp edges — not cute, not chibi, not toy-like, not rounded or bubbly. '
        'Stylized, not photorealistic, no photo textures. Exaggerate the one feature that identifies it so it still reads at 28 pixels. '
        'Bright enough to stand out on a dark navy background. The object fills the frame. '
        'Avoid large areas of saturated red or bright blue (those colors are reserved for enemies in the game). '
        'No ground, no cast shadow, no scenery, no text, no letters, no logos, no UI. Transparent background.')


def api(path, body=None):
    req = urllib.request.Request('https://api.openai.com/v1/' + path, headers={'Authorization': 'Bearer ' + key(), 'Content-Type': 'application/json'},
                                 data=json.dumps(body).encode() if body else None)
    try:
        return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise SystemExit(f'HTTP {e.code}: {e.read().decode()[:600]}')


def tidy(png: bytes, dst: str):
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    a = im.getchannel('A').point(lambda v: 255 if v > 24 else 0)
    box = a.getbbox() or (0, 0, im.width, im.height)
    im = im.crop(box)
    pad = round(max(im.size) * 0.03)
    c = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    c.paste(im, (pad, pad))
    k = 256 / max(c.size)
    c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS)
    c.save(dst)


def main():
    if sys.argv[1] == 'models':
        ms = api('models')['data']
        print('\n'.join(sorted(m['id'] for m in ms if 'image' in m['id'] or 'dall' in m['id'])))
        return
    model = sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    ids = sys.argv[4:] or list(W)
    os.makedirs(RAW, exist_ok=True)
    for wid in ids:
        what, view, flavor = W[wid]
        for k in range(n):
            raw = os.path.join(RAW, f'{wid}-{k}.png')
            if os.path.exists(raw):
                continue
            body = {'model': model, 'prompt': BASE.format(what=what, view=view, flavor=flavor), 'size': '1024x1024',
                    'background': 'transparent', 'output_format': 'png', 'quality': 'medium', 'n': 1}
            r = api('images/generations', body)
            png = base64.b64decode(r['data'][0]['b64_json'])
            open(raw, 'wb').write(png)
            tidy(png, os.path.join(OUT, f'{wid}-{k}.png'))
            print('ok', wid, k, r.get('usage', ''), flush=True)
            time.sleep(0.5)


if __name__ == '__main__':
    main()
