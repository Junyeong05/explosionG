# 무기 307 전부 그림체 25 로: py -3 -I tools/art-refs/c11_page/gallery.py → docs/design/concept-art/c11/all.html
# 그림: 카드 컷 docs/design/concept-art/c11/<키>/<id>.png · 판 컷 c11board/<키>/<id>.png (BAKE_ALL.md)
import ast, base64, io, json, os, re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ART = os.path.join(ROOT, 'docs', 'design', 'concept-art')
OUT = os.path.join(ART, 'c11', 'all.html')

# 16종 이름 · 결: build.py 의 TRADS (파일을 실행하지 않고 그 목록만 읽는다)
src = open(os.path.join(HERE, 'build.py'), encoding='utf-8').read()
TRADS = ast.literal_eval(re.search(r'TRADS = (\[.*?\n\])', src, re.S).group(1))
STY = {k: {'key': k, 'tag': tag, 'name': name, 'look': cues} for k, tag, name, desc, cues in TRADS}
for s in json.load(open(os.path.join(HERE, 'showcase-c12.json'), encoding='utf-8'))['styles']:
    STY[s['key']] = {'key': s['key'], 'tag': s['key'].upper(), 'name': s['name'], 'look': s['look'], 'new': True}
STY.pop('flat', None)

MAP = json.load(open(os.path.join(HERE, 'style-map.json'), encoding='utf-8'))


def pack(path, side, q):
    im = Image.open(path).convert('RGBA')
    k = side / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=q, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


order = [k for k in STY if any(m['style'] == k for m in MAP)]
styles, done = [], [0, 0]
for k in order:
    ws = []
    for m in (x for x in MAP if x['style'] == k):
        c = os.path.join(ART, 'c11', k, m['id'] + '.png')
        b = os.path.join(ART, 'c11board', k, m['id'] + '.png')
        w = {'id': m['id'], 'name': m['name'], 'cat': m.get('catLabel', ''), 'from': m.get('from', ''), 'what': m.get('why', '').split('=')[0].strip()}
        if os.path.exists(c):
            w['card'] = pack(c, 176, 82); done[0] += 1
        if os.path.exists(b):
            w['board'] = pack(b, 64, 90); done[1] += 1
        ws.append(w)
    styles.append({**STY[k], 'weapons': ws})

data = {'styles': styles, 'names': {k: STY[k]['name'] for k in STY}, 'total': len(MAP), 'done': done}
tpl = open(os.path.join(HERE, 'gallery.tpl.html'), encoding='utf-8').read()
html = tpl.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'))
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('styles', len(styles), 'card', done[0], 'board', done[1], '/', len(MAP), os.path.getsize(OUT), 'bytes')
