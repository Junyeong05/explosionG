# 그림체 배정 다시 + 헷갈리는 이름 고르기 페이지 (12-05)
# py -3 -I tools/meeting/remap-names/build.py <remap.md> <names.md> <디자인 저장소> <출력 html>
# 표 줄에 무기 id 가 있으면 "좋음 / 아님" 단추를 붙이고, 고른 건 db `pick/<표>-<id>` 에 남는다.
import base64, html, io, json, os, re, sys
from PIL import Image

remap_md, names_md, design, out = sys.argv[1:5]
ART = os.path.join(design, 'docs', 'design', 'concept-art')
MAP = {m['id']: m for m in json.load(open(os.path.join(design, 'tools', 'art-refs', 'c11_page', 'style-map.json'), encoding='utf-8'))}


def thumb(i):
    m = MAP.get(i)
    if not m:
        return ''
    p = os.path.join(ART, 'c11', m['style'], i + '.png')
    if not os.path.exists(p):
        return ''
    im = Image.open(p).convert('RGBA')
    im.thumbnail((96, 96), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=80, method=4)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s


def md(text, kind, pickable):
    """작은 마크다운 → HTML. pickable(cells) 가 참이면 그 표 줄에 고르기 단추."""
    out, lines, i, sec = [], text.splitlines(), 0, ''
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not re.fullmatch(r'-+', r[0].replace(':', '') or '-')]
            pick = any(pickable(sec, head, r) for r in body)
            t = ['<div class="scroll"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + ('<th>고르기</th>' if pick else '') + '</tr></thead><tbody>']
            for r in body:
                ids = re.findall(r'`((?:arm|fus)_[a-zA-Z0-9_]+)`', ' '.join(r))
                if len(r) > 1 and r[1] == '' and r[0].startswith('**'):
                    t.append(f'<tr class="grp"><td colspan="{len(head) + (1 if pick else 0)}">{inline(r[0])}</td></tr>')
                    continue
                cells = ''.join(f'<td>{inline(c)}</td>' for c in r)
                if kind == 'move' and ids:
                    src = thumb(ids[0])
                    if src:
                        cells = cells.replace('</td>', f'<img class="th" src="{src}" alt="지금 그림"></td>', 1)
                btn = ''
                if pick:
                    btn = f'<td class="pk" data-k="{kind}-{ids[0]}"><button data-v="ok">좋음</button><button data-v="no">아님</button></td>' if ids and pickable(sec, head, r) else '<td></td>'
                t.append(f'<tr>{cells}{btn}</tr>')
            out.append(''.join(t) + '</tbody></table></div>')
            continue
        m = re.match(r'(#+) (.*)', ln)
        if m:
            n = len(m.group(1))
            sec = m.group(2)
            if n == 1:
                pass  # 쪽 제목은 페이지가 따로 단다
            else:
                out.append(f'<h{n + 1}>{inline(m.group(2))}</h{n + 1}>')
        elif re.match(r'\s*(\d+\.|-) ', ln):
            items = []
            while i < len(lines) and re.match(r'\s*(\d+\.|-) ', lines[i]):
                items.append('<li>' + inline(re.sub(r'\s*(\d+\.|-) ', '', lines[i], 1)) + '</li>')
                i += 1
            out.append('<ul>' + ''.join(items) + '</ul>')
            continue
        elif ln.strip():
            out.append(f'<p>{inline(ln)}</p>')
        i += 1
    return '\n'.join(out)


rt = open(remap_md, encoding='utf-8').read()
nt = open(names_md, encoding='utf-8').read()
remap_html = md(rt, 'move', lambda sec, h, r: sec.startswith('옮긴 무기') and len(r) > 2 and '→' in r[2])
names_html = md(nt, 'name', lambda sec, h, r: '새 이름' in h and len(r) > h.index('새 이름') and r[h.index('새 이름')] not in ('그대로', ''))
n_moves = remap_html.count('data-k="move-')
n_names = names_html.count('data-k="name-')

tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.tpl.html'), encoding='utf-8').read()
page = tpl.replace('{{REMAP}}', remap_html).replace('{{NAMES}}', names_html).replace('{{NMOVES}}', str(n_moves)).replace('{{NNAMES}}', str(n_names))
open(out, 'w', encoding='utf-8', newline='\n').write(page)
print('moves', n_moves, 'names', n_names, os.path.getsize(out), 'bytes')
