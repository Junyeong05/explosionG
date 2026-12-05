"""palekh 후처리: 검은 옻칠 판 위 템페라 세밀화.

카드 컷
1. 템페라 결: 면마다 아주 옅은 붓 결 · 낟알
2. 금박 금선: 금빛 화소에 잔 반짝임 (금가루 결)
3. 옻칠 판: 둥근 네모 검은 판 (따뜻한 검정, 왼쪽 위 칠 광택 한 줄기 · 가장자리 깊은 그늘),
   바깥 가장자리 진사 붉은 줄 (상자 테 칠) + 아래 · 오른쪽 두께
4. 금 테 두 줄 (굵은 줄 + 가는 줄, 사이 금 점 줄) + 네 모서리 금 덩굴 (잎 · 소용돌이)
판 컷 (C11_CUT=board): 옻칠 판 없이 그림만. 안에 갇힌 틈은 옻칠 검정으로 메우고,
실루엣 둘레를 따라 아주 좁은 검정 + 금선 한 줄 (칠기 브로치 테).
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAQ = np.array([13, 10, 9], float) / 255
LAQ_W = np.array([34, 22, 16], float) / 255       # 칠 속 따뜻한 갈색 (광택 · 가장자리)
CIN = (178, 52, 30)                                 # 상자 테 진사
GOLD = np.array([214, 168, 76], float) / 255
GOLD_L = np.array([242, 210, 126], float) / 255
LIGHT = np.array([-0.70, -0.72])


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _dilate(a, r):
    r = max(1, int(round(r)))
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * r + 1))).astype(float) / 255


def _erode(a, r):
    r = max(1, int(round(r)))
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(2 * r + 1))).astype(float) / 255


def _disk_dilate(a, r):
    """둥근 넓히기 (네모 MaxFilter 대신 흐림 + 문턱)."""
    return (_blur(a, r * 0.55) > 0.08).astype(float) if r > 1 else _dilate(a, 1)


def _fill_holes(m):
    im = Image.fromarray(((m > 0.5) * 255).astype(np.uint8))
    im = im.copy()
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.maximum((m > 0.5).astype(float), (np.asarray(im) == 0).astype(float))


def _tempera(fc, fa, rnd, H, W):
    """템페라 겹칠 명암 + 붓 결 + 금박 반짝임."""
    # 금빛 화소 (금 · 밝은 금 둘 중 가까운 것)
    d = np.minimum(np.abs(fc - GOLD[None, None]).sum(-1), np.abs(fc - GOLD_L[None, None]).sum(-1))
    g = np.clip(1 - d / 0.22, 0, 1) * (fa > 0.05)
    # 겹칠 명암: 색 덩어리 가장자리 쪽은 밑칠이 비쳐 어둡고, 가운데는 겹칠이 두꺼워 밝음 (부드럽게)
    Lm = max(H, W)
    pc = fc * fa[..., None]
    gy = np.abs(np.diff(pc, axis=0, prepend=pc[:1])).sum(-1)
    gx = np.abs(np.diff(pc, axis=1, prepend=pc[:, :1])).sum(-1)
    ga = np.abs(np.diff(fa, axis=0, prepend=fa[:1])) + np.abs(np.diff(fa, axis=1, prepend=fa[:, :1]))
    edge = np.clip(((gx + gy) > 0.10).astype(float) + (ga > 0.2), 0, 1)
    near = np.clip(_blur(edge, Lm * 0.007) * 3.2, 0, 1)
    far = np.clip(_blur(edge, Lm * 0.020) * 4.0, 0, 1)
    shade = 1 - 0.20 * near + 0.06 * (1 - far)
    shade = shade * (1 - g) + g
    fc = np.clip(fc * shade[..., None], 0, 1)
    tex = (_noise((H, W), max(5, W // 70), rnd) - 0.5) * 0.07 + (_noise((H, W), 2, rnd) - 0.5) * 0.05
    fc = np.clip(fc * (1 + tex[..., None]), 0, 1)
    sp = _noise((H, W), 2, rnd)
    lo = _noise((H, W), max(6, W // 45), rnd)
    k = (sp - 0.5) * 0.55 + (lo - 0.5) * 0.30
    gold = np.clip(fc * (1 + k[..., None]) + np.clip(k, 0, 1)[..., None] * 0.18, 0, 1)
    return fc * (1 - g[..., None]) + gold * g[..., None]


def _rrect(x0, y0, x1, y1, r, size, ss=2):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((x0 * ss, y0 * ss, x1 * ss, y1 * ss), radius=r * ss, fill=255)
    return np.asarray(m.resize(size, Image.LANCZOS)).astype(float) / 255


def _corner(d, cx, cy, sx, sy, s, col):
    """모서리 금 덩굴: 모서리에서 안쪽으로 소용돌이 둘 + 잎 셋 + 점."""
    def P(x, y):
        return (cx + sx * x * s, cy + sy * y * s)
    w = max(1, int(s * 0.05))
    # 두 소용돌이 (가로 · 세로 변을 따라)
    for flip in (False, True):
        pts = []
        for i in range(40):
            t = i / 39
            a = 0.0 + t * 1.75 * math.pi
            r = 0.55 * (1 - 0.72 * t)
            x, y = 0.30 + 0.95 * t + r * math.cos(a + math.pi) * 0.55, 0.30 + r * math.sin(a + math.pi) * 0.55 + 0.12
            if flip:
                x, y = y, x
            pts.append(P(x, y))
        d.line(pts, fill=col, width=w, joint='curve')
    # 잎 셋 (모서리 대각선)
    for (lx, ly, ang, L) in ((0.34, 0.34, 45, 0.42), (0.86, 0.26, 20, 0.26), (0.26, 0.86, 70, 0.26)):
        a = math.radians(ang)
        tip = (lx + math.cos(a) * L, ly + math.sin(a) * L)
        nx, ny = -math.sin(a) * L * 0.28, math.cos(a) * L * 0.28
        mx, my = lx + math.cos(a) * L * 0.5, ly + math.sin(a) * L * 0.5
        d.polygon([P(lx, ly), P(mx + nx, my + ny), P(*tip), P(mx - nx, my - ny)], fill=col)
    r = s * 0.07
    x, y = P(0.14, 0.14)
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def _board(im):
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    Lm = max(W, H)
    m = int(Lm * 0.06)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    fc = _tempera(fc, fa, rnd, H3, W3)
    hard = (fa > 0.5).astype(float)
    # 덩어리: 좁은 틈 닫기 + 갇힌 구멍 메우기 (메운 곳은 옻칠 검정)
    rc = Lm * 0.018
    mass = _erode(_disk_dilate(hard, rc), rc * 0.9)
    mass = _fill_holes(np.maximum(mass, hard))
    r1 = Lm * 0.008     # 옻칠 검은 좁은 테
    r2 = Lm * 0.024     # 금선 바깥 끝
    in1 = _blur(_disk_dilate(mass, r1), 1.0)
    in2 = _blur(_disk_dilate(mass, r2), 1.0)
    gl = np.clip(in2 - in1, 0, 1)
    # 금선: 빛 쪽 (왼쪽 위) 밝게, 잔 반짝임
    yy, xx = np.mgrid[0:H3, 0:W3]
    lt = 1 - ((xx / W3) + (yy / H3)) * 0.5
    sp = _noise((H3, W3), 2, rnd)
    gcol = GOLD[None, None] * (0.85 + 0.25 * lt[..., None]) + (sp[..., None] - 0.5) * 0.16
    gcol = np.clip(gcol, 0, 1)
    out = np.zeros((H3, W3, 4))
    out[..., :3] = LAQ[None, None]
    out[..., 3] = in1
    out[..., :3] = out[..., :3] * (1 - gl[..., None]) + gcol * gl[..., None]
    out[..., 3] = np.maximum(out[..., 3], gl)
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    Lm = max(W, H)
    m = int(Lm * 0.13)
    th = max(3, int(Lm * 0.012))
    W3, H3 = W + 2 * m + th, H + 2 * m + th
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    fc = _tempera(fc, fa, rnd, H3, W3)

    ys, xs = np.nonzero(fa > 0.3)
    pad = Lm * 0.075
    x0, x1 = xs.min() - pad, xs.max() + pad
    y0, y1 = ys.min() - pad, ys.max() + pad
    rad = Lm * 0.045
    face = _rrect(x0, y0, x1, y1, rad, (W3, H3))
    thick = _rrect(x0 + th * 0.4, y0 + th, x1 + th * 0.4, y1 + th, rad, (W3, H3))
    # 칠 면: 따뜻한 검정 + 아주 옅은 결 + 가장자리 쪽 깊게 + 왼쪽 위 광택 한 줄기
    yy, xx = np.mgrid[0:H3, 0:W3]
    u = (xx - x0) / max(1, x1 - x0); v = (yy - y0) / max(1, y1 - y0)
    lo = _noise((H3, W3), max(10, W3 // 8), rnd) - 0.5
    lac = LAQ[None, None] * (1 + lo[..., None] * 0.35)
    inner = _blur(face, Lm * 0.03)
    lac = lac + LAQ_W[None, None] * (0.35 * np.clip(1 - inner * 1.6, 0, 1))[..., None]
    gl = np.exp(-((u * 0.9 + v * 1.1 - 0.42) / 0.10) ** 2) * np.clip(1.2 - u - v * 0.4, 0, 1)
    lac = lac + np.array([0.09, 0.085, 0.08])[None, None] * gl[..., None] * 0.6
    out = np.zeros((H3, W3, 4))
    out[..., :3] = np.array(CIN) / 255 * 0.55
    out[..., 3] = thick
    # 가장자리 진사 줄 (상자 테 칠)
    rim = np.clip(face - _erode(face, max(1, Lm * 0.004)), 0, 1)
    body = np.clip(lac, 0, 1)
    body = body * (1 - rim[..., None]) + (np.array(CIN) / 255)[None, None] * rim[..., None]
    out[..., :3] = out[..., :3] * (1 - face[..., None]) + body * face[..., None]
    out[..., 3] = np.maximum(out[..., 3], face)

    # 금 테 (두 줄 + 점 줄 + 모서리 덩굴)
    S = 2
    fr = Image.new('L', (W3 * S, H3 * S), 0)
    d = ImageDraw.Draw(fr)
    i1 = Lm * 0.020; i2 = Lm * 0.036
    w1 = max(1, int(Lm * 0.0055 * S)); w2 = max(1, int(Lm * 0.0028 * S))
    d.rounded_rectangle(((x0 + i1) * S, (y0 + i1) * S, (x1 - i1) * S, (y1 - i1) * S),
                        radius=(rad - i1 * 0.6) * S, outline=255, width=w1)
    d.rounded_rectangle(((x0 + i2) * S, (y0 + i2) * S, (x1 - i2) * S, (y1 - i2) * S),
                        radius=max(1, (rad - i2 * 0.7)) * S, outline=255, width=w2)
    im_ = (i1 + i2) / 2
    step = Lm * 0.016; rr = max(1.0, Lm * 0.0026 * S)
    cs = Lm * 0.07
    for (ax, ay, bx, by) in ((x0 + im_, y0 + im_, x1 - im_, y0 + im_), (x0 + im_, y1 - im_, x1 - im_, y1 - im_),
                             (x0 + im_, y0 + im_, x0 + im_, y1 - im_), (x1 - im_, y0 + im_, x1 - im_, y1 - im_)):
        L = math.hypot(bx - ax, by - ay)
        n = int((L - 2 * cs) / step)
        for k in range(n + 1):
            t = (cs + k * step) / L
            px, py = (ax + (bx - ax) * t) * S, (ay + (by - ay) * t) * S
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=255)
    cz = Lm * 0.085
    for (cx, cy, sx, sy) in ((x0 + i2, y0 + i2, 1, 1), (x1 - i2, y0 + i2, -1, 1),
                             (x0 + i2, y1 - i2, 1, -1), (x1 - i2, y1 - i2, -1, -1)):
        _corner(d, cx * S, cy * S, sx, sy, cz * S, 255)
    frm = np.asarray(fr.resize((W3, H3), Image.LANCZOS)).astype(float) / 255 * face
    sp = _noise((H3, W3), 2, rnd)
    gc = GOLD[None, None] * (0.9 + 0.25 * (1 - (u + v) * 0.5))[..., None] + (sp[..., None] - 0.5) * 0.14
    out[..., :3] = out[..., :3] * (1 - frm[..., None]) + np.clip(gc, 0, 1) * frm[..., None]

    # 그림 얹기 (아주 옅은 칠 위 그늘: 그림 아래 오른쪽으로 깊이)
    sh = _blur(np.roll(np.roll(fa, int(Lm * 0.004), 0), int(Lm * 0.003), 1), Lm * 0.004) * (1 - fa) * face
    out[..., :3] = out[..., :3] * (1 - 0.5 * sh[..., None])
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
