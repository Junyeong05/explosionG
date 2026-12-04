"""c11 `poster` 후처리: 포스터 판 위에 올리기.

1. 뒤 판 (구성주의 도형): 빨간 원 · 크림 빛살 쐐기 · 검정 막대 (글자 대신 추상 막대). 무기마다 배치는
   렌더 PNG 메타데이터 'Note' (samples_poster 가 rig.POSTER_NOTE 로 넣음), 없으면 기본 배치
2. 판 위로 떨어지는 단단한 검정 그림자 (물건 모양을 오른쪽 아래로 민 것, 판 위에만)
3. 인쇄 어긋남: 물건의 빨강 판만 몇 px 밀려 찍힘 (한쪽은 종이 틈, 한쪽은 넘침)
4. 석판 결: 넓은 잉크 면에 잉크 빠진 얼룩 조금 + 아주 옅은 결

Note 문법 (단위: 렌더 긴 변 = 1, 원점 = 물건 가운데, x 오른쪽 y 아래). ';' 로 나눈 명령을 적힌 순서대로 그림
  disc:<잉크>:cx,cy,r · ring:<잉크>:cx,cy,r,굵기 · poly:<잉크>:x,y,x,y,... · bar:<잉크>:x,y,w,h,도
  fan:<잉크>:ox,oy,길이,반각:각,각,... (한 점에서 퍼지는 쐐기들, 각 자리에 '기준|+더할,..' 도)
  lines:<잉크>:ox,oy,d0,굵기,틈,길이,길이..:각 (글자 대신 막대 줄) · 설정 shadow=dx,dy · pad=여백
  잉크 = red · black · cream · ochre. 좌표 자리에 '@이름' 을 쓰면 style_poster 가 3D 기준점을 화면에 찍어 바꿔 넣음

판 컷 (환경변수 C11_CUT=board, 12-05 4차): 뒤 판 없이 대상만. Note 에 도형이 있으면 작은 꾸밈으로만 그림
(빛 쐐기 조각 등). 어두운 판에서 떠 보이게 하는 것은 '크림 판 어긋남' 하나: 물건 실루엣을 크림 잉크로
왼쪽 아래로 살짝 밀어 먼저 찍은 것 (실크스크린 판이 어긋난 결, 한쪽으로만 보이는 크림 초승달).
  설정 under=dx,dy (렌더 긴 변 = 1, 기본 -0.012,0.014) · under=0 이면 끔
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RED = np.array([0xcf, 0x2a, 0x1e], float) / 255
BLACK = np.array([0x17, 0x13, 0x0f], float) / 255
CREAM = np.array([0xec, 0xe1, 0xc6], float) / 255
OCHRE = np.array([0xc9, 0x93, 0x32], float) / 255
DEFAULT = 'disc:red:0.08,-0.04,0.40;shadow=0.022,0.026'


def _parse(note):
    """'shadow=dx,dy' 같은 설정과 도형 명령 (순서대로 그림) 을 나눔."""
    cfg, cmds = {}, []
    for part in (note or '').split(';'):
        part = part.strip()
        if not part:
            continue
        if '=' in part:
            k, v = part.split('=', 1)
            cfg[k.strip()] = v.strip()
        elif ':' in part:
            f = part.split(':')
            cmds.append((f[0], f[1], f[2:]))
    return cfg, cmds


def _nums(s):
    return [float(x) for x in s.split(',')]


def _shift(a, dx, dy):
    return np.roll(np.roll(a, int(round(dy)), 0), int(round(dx)), 1)


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _angs(s):
    """'a,b,c' 또는 '기준|더할,더할' (기준은 '@a>b' 로 채운 화면 각)."""
    if '|' in s:
        b, offs = s.split('|')
        return [float(b) + float(o) for o in offs.split(',')]
    return [float(t) for t in s.split(',')]


INKS = {'red': RED, 'black': BLACK, 'cream': CREAM, 'ochre': OCHRE}


def _graphic(S, ox, oy, L, cmds):
    """뒤 판을 2배로 그려 줄임 -> (rgb, alpha) float. 명령은 적힌 순서대로."""
    k = 2
    im = Image.new('RGBA', (S * k, S * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x, y):
        return ((ox + x * L) * k, (oy + y * L) * k)

    for kind, inkn, args in cmds:
        col = tuple(int(v * 255) for v in INKS[inkn]) + (255,)
        if kind == 'disc':
            cx, cy, r = _nums(args[0])
            (x0, y0), (x1, y1) = P(cx - r, cy - r), P(cx + r, cy + r)
            d.ellipse((x0, y0, x1, y1), fill=col)
        elif kind == 'ring':
            cx, cy, r, w = _nums(args[0])
            (x0, y0), (x1, y1) = P(cx - r, cy - r), P(cx + r, cy + r)
            d.ellipse((x0, y0, x1, y1), outline=col, width=max(1, int(w * L * k)))
        elif kind == 'poly':
            v = _nums(args[0])
            d.polygon([P(v[i], v[i + 1]) for i in range(0, len(v), 2)], fill=col)
        elif kind == 'bar':
            x, y, w, h, deg = _nums(args[0])
            a = math.radians(deg)
            ca, sa = math.cos(a), math.sin(a)
            d.polygon([P(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((0, 0), (w, 0), (w, h), (0, h))],
                      fill=col)
        elif kind == 'lines':
            # 글자 대신 막대 줄: 원점에서 각 쪽으로 d0 떨어진 곳부터, 줄마다 길이 다름
            v = _nums(args[0])
            x0, y0, d0, th, gap = v[:5]
            a = math.radians(_angs(args[1])[0])
            ux, uy, nx, ny = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
            n = len(v) - 5
            for i, ln in enumerate(v[5:]):
                o = (i - (n - 1) / 2) * (th + gap)
                bx, by = x0 + ux * d0 + nx * o, y0 + uy * d0 + ny * o
                q = [(bx - nx * th / 2, by - ny * th / 2), (bx + ux * ln - nx * th / 2, by + uy * ln - ny * th / 2),
                     (bx + ux * ln + nx * th / 2, by + uy * ln + ny * th / 2), (bx + nx * th / 2, by + ny * th / 2)]
                d.polygon([P(*t) for t in q], fill=col)
        elif kind == 'fan':
            x0, y0, ln, half = _nums(args[0])
            for a in _angs(args[1]):
                a1, a2 = math.radians(a - half), math.radians(a + half)
                d.polygon([P(x0, y0), P(x0 + math.cos(a1) * ln, y0 + math.sin(a1) * ln),
                           P(x0 + math.cos(a2) * ln, y0 + math.sin(a2) * ln)], fill=col)
    im = im.resize((S, S), Image.LANCZOS)
    g = np.asarray(im).astype(float) / 255
    return g[..., :3], g[..., 3]


def post(im):
    board = os.environ.get('C11_CUT') == 'board'
    meta = im.info.get('Note') or im.info.get('note') or ''
    cfg, cmds = _parse(meta)
    if not cmds and not board:
        cfg, cmds = _parse(DEFAULT)
    a = np.asarray(im.convert('RGBA'), dtype=float) / 255
    H0, W0 = a.shape[:2]
    L = float(max(H0, W0))
    pad = float(cfg.get('pad', '0.12' if board else '0.30'))
    S = int(L * (1 + 2 * pad))
    ox, oy = S / 2, S / 2               # 물건 가운데 = 판 가운데
    x0, y0 = int(ox - W0 / 2), int(oy - H0 / 2)
    obj = np.zeros((S, S, 4))
    obj[y0:y0 + H0, x0:x0 + W0] = a
    A = obj[..., 3]
    rgb = obj[..., :3].copy()
    k = L / 1024.0
    rnd = np.random.default_rng(7)
    # 3) 인쇄 어긋남: 빨강 판만 밀림
    dr = np.abs(rgb - RED[None, None, :]).sum(-1)
    red = ((dr < 0.25) & (A > 0.5)).astype(float)
    mx, my = 5.0 * k, -4.0 * k
    red_s = _shift(red, mx, my) * (A > 0.5)
    blackish = (np.abs(rgb - BLACK[None, None, :]).sum(-1) < 0.2)
    gap = (red > 0) & (red_s == 0)
    rgb[gap] = CREAM
    over = (red_s > 0) & ~blackish
    rgb[over] = RED
    # 4) 석판 결: 넓은 면 잉크 빠짐 얼룩 + 옅은 결
    n1 = _noise((S, S), max(3, int(7 * k)), rnd)
    n2 = _noise((S, S), max(2, int(2.5 * k)), rnd)
    void = ((n1 > 0.78) & (n2 > 0.6)).astype(float) * 0.22
    lum = rgb.mean(-1)
    paper_tint = np.where(lum[..., None] < 0.5, CREAM[None, None, :], BLACK[None, None, :])
    rgb = rgb * (1 - void[..., None] * 0.6) + paper_tint * (void[..., None] * 0.6)
    rgb = rgb * (0.96 + 0.06 * n2[..., None])
    # 1) 뒤 판 (판 컷: 크림 판 어긋남 + 작은 꾸밈만)
    g_rgb, g_a = _graphic(S, ox, oy, L, cmds)
    if board and cfg.get('under', '') != '0':
        udx, udy = _nums(cfg.get('under', '-0.012,0.014'))
        und = _shift((A > 0.5).astype(float), udx * L, udy * L)
        und = np.asarray(Image.fromarray((und * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6 * k)),
                         float) / 255
        und = und * (1 - 0.35 * ((n1 > 0.7) & (n2 > 0.55)))       # 석판 빠짐
        na = g_a + und * (1 - g_a)
        g_rgb = (g_rgb * g_a[..., None] + CREAM[None, None, :] * (und * (1 - g_a))[..., None]) /             np.maximum(na, 1e-4)[..., None]
        g_a0, g_a = g_a, na
    else:
        g_a0 = g_a
    g_rgb = g_rgb * (0.97 + 0.05 * n1[..., None])
    # 2) 단단한 그림자 (판 위에만)
    sdx, sdy = _nums(cfg.get('shadow', '0.022,0.026'))
    sh = _shift((A > 0.5).astype(float), sdx * L, sdy * L)
    sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8 * k)),
                    float) / 255
    sh = sh * g_a0
    base_rgb = g_rgb * (1 - sh[..., None]) + BLACK[None, None, :] * sh[..., None]
    base_a = g_a
    # 합치기
    out_a = A + base_a * (1 - A)
    out_rgb = (rgb * A[..., None] + base_rgb * (base_a * (1 - A))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    out = np.dstack([np.clip(out_rgb, 0, 1), np.clip(out_a, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
