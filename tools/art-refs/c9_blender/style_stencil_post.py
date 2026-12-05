"""stencil 후처리: 오린 판에 뿌린 스프레이 + 콘크리트 벽.

1. 판 색으로 딱 끊음 (검정 · 회색 · 흰색 · 형광, 섞인 화소 없음) — 칼로 오린 가장자리
2. 다리 (bridge): 검정 판을 가로지르는 가는 틈 몇 줄 (오린 판의 섬을 붙들던 자리)
3. 스프레이 결: 칠 안 옅은 얼룩 · 낟알, 바깥 가장자리 미세 분사 번짐 (점 + 옅은 안개)
4. 흘러내린 방울 하나 (아래 가장자리에서 아래로, 끝에 맺힌 방울)
5. 카드 컷: 콘크리트 벽 조각 (얼룩 · 빗물 자국 · 거푸집 이음 · 폼타이 구멍 · 기공, 아래 · 오른쪽 두께)
   칠도 벽 결을 조금 먹음 (기공에 칠이 안 들어감)
   판 컷 (C11_CUT=board): 벽 없이, 실루엣 바로 바깥에 형광 분사 안개 (벽에서 떼어 낸 스프레이 실루엣)
6. 두 판 어긋남 (12-05): 형광 판을 실루엣 통째로 한 번 더 뿌리고 검정 판을 오른쪽 아래로 어긋나게 얹은 꼴
   → 왼쪽 위로 형광 테가 비죽 나옴 (여러 장 스텐실을 손으로 맞춘 티). 검정 + 빨강 그림체 (포스터 · 느와르) 와 갈림
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BLACK = np.array([18, 18, 18], float) / 255
GREY = np.array([111, 110, 106], float) / 255
WHITE = np.array([236, 235, 228], float) / 255
SPOTS = {'cyan': np.array([20, 212, 255], float) / 255, 'lime': np.array([184, 255, 20], float) / 255,
         'magenta': np.array([255, 31, 200], float) / 255}
WALL = np.array([166, 163, 155], float) / 255


def BOARD():
    return os.environ.get('C11_CUT') == 'board'


def _blur(a, r):
    if r <= 0:
        return a
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _blurf(a, r):
    """float 그대로 흐림 (색 평균용: 채널별 8비트지만 0..1 값이라 충분)."""
    return _blur(a, r)


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, int(h // cell) + 2), max(2, int(w // cell) + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _dots(shape, px, rnd):
    """px 크기 네모 점의 균일 난수 (가까이 nearest 로 키움)."""
    h, w = shape
    s = max(1, int(round(px)))
    sm = rnd.random((h // s + 1, w // s + 1))
    return np.kron(sm, np.ones((s, s)))[:h, :w]


def _jag(p, q, amp, depth, rnd, out):
    if depth == 0:
        out.append(p); return
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    s = rnd.uniform(-1.0, 1.0) * amp * L
    m = (m[0] - dy / L * s, m[1] + dx / L * s)
    _jag(p, m, amp * 0.8, depth - 1, rnd, out)
    _jag(m, q, amp * 0.8, depth - 1, rnd, out)


def _poly_mask(poly, W, H):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    return np.asarray(m).astype(float) / 255


def _which_spot(rgb, M):
    best, bn = 'cyan', -1
    for k, c in SPOTS.items():
        n = int(((np.abs(rgb - c).max(-1) < 0.12) & M).sum())
        if n > bn:
            best, bn = k, n
    return best


def _quantize(rgb, pal):
    d = np.stack([((rgb - c) ** 2).sum(-1) for c in pal], -1)
    return d.argmin(-1)


def _bridges(rgb, Mb, k, rnd, col):
    """검정 판을 가로지르는 가는 틈 (짧은 곧은 줄, 검정 판 안에서만)."""
    H, W = Mb.shape
    inner = _blur(Mb.astype(float), 7 * k) > 0.9
    ys, xs = np.nonzero(inner)
    if len(ys) < 50:
        return rgb
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    n = int(np.clip(len(ys) / (9000 * k * k), 2, 5))
    used = []
    for _ in range(n * 6):
        if len(used) >= n:
            break
        i = rnd.integers(len(ys))
        y, x = ys[i], xs[i]
        if any(math.hypot(x - u, y - v) < 140 * k for u, v in used):
            continue
        used.append((x, y))
        a = rnd.uniform(0, math.pi)
        L = rnd.uniform(40, 80) * k
        d.line((x - math.cos(a) * L, y - math.sin(a) * L, x + math.cos(a) * L, y + math.sin(a) * L),
               fill=255, width=max(2, int(round(4.5 * k))))
    br = (np.asarray(im) > 127) & Mb
    rgb[br] = col
    return rgb


def _drip(rgb, M, Mlayer, colr, k, rnd, short=False):
    """아래 가장자리에서 흘러내린 방울 하나: 위가 굵고 아래로 가늘다가 끝에 맺힘."""
    H, W = M.shape
    Mlayer = Mlayer & (_blur(Mlayer.astype(float), 8 * k) > 0.3)   # 작은 조각 (불똥) 에서는 안 떨어짐
    below = np.zeros_like(M)
    below[:-1] = M[1:]
    edge = Mlayer & ~below
    ys, xs = np.nonzero(edge)
    if not len(ys):
        return rgb, M
    oy, ox = np.nonzero(M)
    y0, y1, x0, x1 = oy.min(), oy.max(), ox.min(), ox.max()
    hh = y1 - y0
    # 아래쪽 절반 · 가운데 쪽 가장자리 (뚜렷한 아래 면에서 떨어짐)
    ok = (ys > y0 + 0.45 * hh) & (xs > x0 + 0.15 * (x1 - x0)) & (xs < x1 - 0.15 * (x1 - x0))
    if ok.sum() < 5:
        ok = ys > y0 + 0.3 * hh
    if ok.sum() < 1:
        ok = np.ones_like(ys, bool)
    i = rnd.choice(np.nonzero(ok)[0])
    y, x = int(ys[i]), int(xs[i])
    L = max(0.16 * max(hh, 0.5 * (x1 - x0)), 70 * k) * (0.55 if short else 1.0)
    w0, w1 = 13 * k, 7 * k
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    pts_l, pts_r = [], []
    steps = 24
    wob = rnd.uniform(-1, 1) * 3 * k
    for s in range(steps + 1):
        t = s / steps
        yy = y - 4 * k + t * L
        xx = x + wob * math.sin(t * 3.0)
        ww = (w0 + (w1 - w0) * min(1, t * 1.6)) / 2
        if t < 0.08:   # 가장자리에서 칠이 고여 넓게 시작
            ww *= 1.0 + (0.08 - t) * 9
        pts_l.append((xx - ww, yy)); pts_r.append((xx + ww, yy))
    d.polygon(pts_l + pts_r[::-1], fill=255)
    bx, by = pts_l[-1][0] + w1 / 2, y - 4 * k + L
    r = w1 * 0.95
    d.ellipse((bx - r, by - r * 0.8, bx + r, by + r * 1.2), fill=255)
    dm = (np.asarray(im) > 127) & ~M
    rgb[dm] = colr
    return rgb, M | dm


def post(im):
    rnd = np.random.default_rng(11)
    a = np.asarray(im.convert('RGBA'), dtype=float) / 255
    H0, W0 = a.shape[:2]
    k = max(H0, W0) / 1024.0
    P = int(max(H0, W0) * 0.16)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    M = a[..., 3] > 0.5
    rgb = a[..., :3].copy()
    skey = _which_spot(rgb, M)
    SPOT = SPOTS[skey]
    pal = [BLACK, GREY, WHITE, SPOT]
    q = _quantize(rgb, pal)
    rgb = np.array(pal)[q]
    board = BOARD()

    # 6. 두 판 어긋남: 형광 밑판 (실루엣 통째) 이 왼쪽 위로 비죽 나옴. 밑판에도 다리 틈 (판 컷은 굵게)
    dx, dy = int(round(-15 * k)), int(round(-12 * k))
    Mo = np.zeros_like(M)
    Mo[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = M[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    under = Mo & ~M
    if under.any():
        gap = np.zeros((H, W), bool)
        gy = np.nonzero(under.any(1))[0]
        if len(gy):
            span = gy.max() - gy.min()
            bw = max(2, int(round((7 if board else 5) * k)))
            for f in (0.33, 0.7):
                y = int(gy.min() + f * span)
                gap[y:y + bw] = True
        under &= ~gap
        rgb[under] = SPOT
        q = np.where(under, 3, q)
        M = M | under

    # 2. 다리 (카드 컷만: 판 컷 28px 에서는 안 보임)
    if not board:
        rgb = _bridges(rgb, M & (q == 0), k, rnd, WHITE * 0.92)

    # 4. 방울: 형광 판에서 떨어지면 제일 잘 보임, 없으면 검정
    Ms = M & (q == 3)
    lay, colr = (Ms, SPOT) if Ms.sum() > 400 * k * k else (M & (q == 0), BLACK)
    rgb, M = _drip(rgb, M, lay, colr, k, rnd, short=board)

    # 3. 칠 결: 분사 농도 얼룩 + 낟알
    Mf = M.astype(float)
    uneven = (_noise((H, W), 40 * k, rnd) - 0.5) * 0.07
    grain = (_dots((H, W), 2 * k, rnd) - 0.5) * 0.07
    rgb = np.clip(rgb * (1 + uneven + grain)[..., None], 0, 1)

    # 3. 바깥 분사 번짐: 가까운 칠 색의 잔 점 + 옅은 안개
    R = 9 * k
    fall = _blur(Mf, R)
    band = np.clip((fall - 0.015) / 0.5, 0, 1) * (1 - Mf)
    num = np.stack([_blurf(rgb[..., c] * Mf, 2.2 * R) for c in range(3)], -1)
    den = _blurf(Mf, 2.2 * R)[..., None]
    near = np.clip(num / np.maximum(den, 1e-3), 0, 1)
    spk = ((_dots((H, W), 2.5 * k, rnd) < band ** 1.6 * 0.5) & (band > 0)).astype(float)
    fog = band ** 2 * 0.36

    if board:
        # 판 컷: 실루엣 바로 바깥 형광 분사 안개 (덩어리 하나로 떠 보이게)
        R2 = 15 * k
        f2 = _blur((_blur(Mf, 4 * k) > 0.05).astype(float), R2)
        b2 = np.clip(f2 * 2.0, 0, 1) * (1 - Mf)
        patch = 0.55 + 0.9 * _noise((H, W), 60 * k, rnd)          # 분사가 고르지 않게 (짙은 곳 · 옅은 곳)
        mist = (_dots((H, W), 3 * k, rnd) < b2 ** 1.3 * 0.8 * patch).astype(float)
        fog2 = np.clip(b2 ** 1.6 * 0.5 * patch, 0, 1)
        outA = np.maximum(np.maximum(mist, fog2), np.maximum(spk, fog))
        outC = SPOT[None, None, :] * np.ones((H, W, 1))
        # 칠 색 점은 형광 안개 위에
        outC = np.where(spk[..., None] > 0, near, outC)
        A = np.maximum(Mf, outA * (1 - Mf))
        C = np.where(Mf[..., None] > 0, rgb, outC)
        out = np.dstack([C, A])
        return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')

    # 5. 카드 컷: 콘크리트 벽
    oy, ox = np.nonzero(fall > 0.1)
    y0, y1, x0, x1 = oy.min(), oy.max(), ox.min(), ox.max()
    m = 0.07 * max(y1 - y0, x1 - x0)
    wx0, wy0, wx1, wy1 = x0 - m, y0 - m, x1 + m, y1 + m
    th = 10 * k            # 두께 (아래 · 오른쪽)
    # 벽 조각 윤곽: 곧은 변 + 깨진 모서리 하나
    cs = [(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)]
    brk = int(rnd.integers(4))
    poly = []
    for i, c in enumerate(cs):
        if i == brk:
            s = 0.09 * min(wx1 - wx0, wy1 - wy0)
            prv, nxt = cs[i - 1], cs[(i + 1) % 4]
            def tw(p, q_, dd):
                LL = math.hypot(q_[0] - p[0], q_[1] - p[1]) or 1
                return (p[0] + (q_[0] - p[0]) / LL * dd, p[1] + (q_[1] - p[1]) / LL * dd)
            poly += [tw(c, prv, s * rnd.uniform(0.8, 1.4)), tw(c, nxt, s * rnd.uniform(0.8, 1.4))]
        else:
            poly.append(c)
    jag = []
    import random as _r
    rr = _r.Random(5)
    for i in range(len(poly)):
        p, q2 = poly[i], poly[(i + 1) % len(poly)]
        straight = abs(p[0] - q2[0]) < 1 or abs(p[1] - q2[1]) < 1
        _jag(p, q2, 0.006 if straight else 0.05, 5, rr, jag)
    # 캔버스를 두께만큼 넓힘
    ex = int(th + 4)
    pad = ((0, ex), (0, ex))
    rgb = np.pad(rgb, pad + ((0, 0),)); M = np.pad(M, pad); Mf = np.pad(Mf, pad)
    spk = np.pad(spk, pad); fog = np.pad(fog, pad); near = np.pad(near, pad + ((0, 0),))
    H, W = M.shape
    face = _poly_mask(jag, W, H)
    side = _poly_mask([(x + th, y + th) for x, y in jag], W, H) * (1 - face)
    # 벽 결
    n1 = (_noise((H, W), 70 * k, rnd) - 0.5) * 0.16
    n2 = (_noise((H, W), 14 * k, rnd) - 0.5) * 0.07
    st = rnd.random((max(2, int(H // (220 * k)) + 2), max(2, int(W // (9 * k)) + 2)))
    streak = np.asarray(Image.fromarray((st * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(float) / 255
    streak = np.clip(streak - 0.6, 0, 1) * -0.25
    yy = np.mgrid[0:H, 0:W][0]
    dirt = np.clip((yy - (wy0 + 0.55 * (wy1 - wy0))) / (wy1 - wy0), 0, 1) * -0.08
    lum = 1 + n1 + n2 + streak + dirt + (_dots((H, W), 1.5 * k, rnd) - 0.5) * 0.06
    pores = _dots((H, W), 2.5 * k, rnd) < 0.006
    wall = WALL[None, None, :] * lum[..., None]
    wall[pores] *= 0.55
    # 거푸집 이음 (가로 하나, 아래 밝은 모따기) + 폼타이 구멍 넷
    wimg = Image.fromarray((np.clip(wall, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(wimg)
    sy = wy0 + (wy1 - wy0) * rnd.uniform(0.38, 0.62)
    d.line((wx0, sy, wx1, sy), fill=(104, 102, 97), width=max(2, int(3 * k)))
    d.line((wx0, sy + 3 * k, wx1, sy + 3 * k), fill=(190, 187, 180), width=max(1, int(1.5 * k)))
    for fx in (0.17, 0.83):
        for fy in (0.24, 0.76):
            cx, cy = wx0 + fx * (wx1 - wx0), wy0 + fy * (wy1 - wy0)
            r = 11 * k
            d.ellipse((cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5), fill=(150, 147, 140))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(62, 60, 57))
            d.ellipse((cx - r * 0.5 + 2 * k, cy - r * 0.5 + 2 * k, cx + r * 0.5, cy + r * 0.5), fill=(40, 39, 37))
    wall = np.asarray(wimg).astype(float) / 255
    # 칠은 벽 결을 조금 먹고, 기공에는 안 들어감
    paint = rgb * (1 + (n1 + n2) * 0.35)[..., None]
    holes = (_dots((H, W), 2.5 * k, rnd) < 0.012) & M
    paint[holes] = wall[holes] * 0.8
    # 바깥 분사 (벽 위에만)
    sprayed = wall * (1 - fog[..., None]) + near * fog[..., None]
    sprayed = np.where(spk[..., None] > 0, near, sprayed)
    C = np.where(M[..., None], paint, sprayed)
    C = C * face[..., None] + (WALL * 0.48)[None, None, :] * side[..., None]
    A = np.clip(face + side, 0, 1)
    # 벽 밖으로 나간 방울은 벽 끝에서 잘림 (벽에 칠한 것이므로)
    out = np.dstack([np.clip(C, 0, 1), A])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
