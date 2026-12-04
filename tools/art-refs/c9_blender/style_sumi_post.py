"""sumi 후처리: Blender 의 먹 정보(R 농도 · G 붓결 · B 윤곽) → 화선지 위 수묵화.

1) 농도 + 윤곽 붓 누름 → 마른 붓 비백 (붓결 잡음이 문턱을 넘는 곳, 윤곽일수록 많이)
2) 농담 몇 단으로 끊고 (먹 번짐 자국: 단 경계가 조금 진함) 바깥으로 번짐
3) 먹 튀김 몇 점 · 구름(안개) 띠는 먹을 걷어 냄
4) 찢어 낸 화선지 조각 (불규칙한 섬유 가장자리 · 바랜 얼룩) 위에 얹고
5) 빈 자리에 글씨 같은 붓 자국 한 줄 + 붉은 낙관 하나 (색은 이것 하나)
설정은 PNG 메타데이터 'Note' (style_sumi.CFG) 에서.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

PAPER = np.array([216, 203, 170], np.float32) / 255
INK = np.array([20, 19, 19], np.float32) / 255
SEAL = np.array([182, 44, 34], np.float32) / 255


def s2l(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _box(a, k, axis):
    if k < 1:
        return a
    pad = [(0, 0), (0, 0)]
    pad[axis] = (k + 1, k)
    p = np.pad(a, pad, mode='edge')
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    out = c[2 * k + 1:] - c[:-2 * k - 1] if axis == 0 else c[:, 2 * k + 1:] - c[:, :-2 * k - 1]
    return (out / (2 * k + 1)).astype(np.float32)


def blur(a, s):
    k = int(round(s))
    if k < 1:
        return a
    for _ in range(3):
        a = _box(_box(a, k, 0), k, 1)
    return a


def vnoise(shape, cell, rng, sx=1.0):
    h, w = shape
    cx, cy = max(2, cell * sx), max(2, cell)
    gw, gh = int(w / cx) + 4, int(h / cy) + 4
    g = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray(g, 'F').resize((int(gw * cx), int(gh * cy)), Image.BICUBIC)
    return np.asarray(im, np.float32)[cy:cy + h, cx:cx + w] if False else np.asarray(im, np.float32)[:h, :w]


def fbm(shape, cell, rng, oct=4, sx=1.0):
    acc = np.zeros(shape, np.float32); amp = 1.0; tot = 0.0
    for _ in range(oct):
        acc += vnoise(shape, cell, rng, sx) * amp
        tot += amp; amp *= 0.5; cell = max(2, cell / 2)
    return acc / tot


def warp(a, dx, dy):
    """그림을 조금 흔들어 (손 떨림 · 종이 결) 기계 같은 곧은 선을 없앰."""
    H, W = a.shape
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    xs = np.clip(X + dx, 0, W - 1.001); ys = np.clip(Y + dy, 0, H - 1.001)
    x0 = xs.astype(np.int32); y0 = ys.astype(np.int32); fx = xs - x0; fy = ys - y0
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
            + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def dilate(m, r):
    return blur(m.astype(np.float32), r) > 0.02


# ------------------------------------------------------------------ 글씨 같은 붓 자국 · 낙관
def _bstroke(dr, pts, w, fill, tail=0.35):
    """붓 획: 점들을 따라 원 도장을 찍어 눌렀다 떼는 굵기로."""
    import math as _m
    seg = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(2, int(_m.hypot(x1 - x0, y1 - y0) / max(1, w * 0.25)))
        seg += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    seg.append(pts[-1])
    N = len(seg)
    for i, (x, y) in enumerate(seg):
        t = i / max(1, N - 1)
        r = w * 0.5 * (0.75 + 0.25 * min(1, t * 5)) * (1 - (1 - tail) * max(0, t - 0.6) / 0.4)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def _glyph(dr, x0, y0, c, rng, fill):
    """글자가 아닌, 붓으로 쓴 획 몇 개 (가로 · 세로 · 삐침 · 점)."""
    w = max(3, c * 0.16)
    n = rng.integers(3, 5)
    for _ in range(n):
        kind = rng.random()
        if kind < 0.4:      # 가로
            y = y0 + c * rng.uniform(0.15, 0.85)
            xa = x0 + c * rng.uniform(0.0, 0.25); xb = x0 + c * rng.uniform(0.7, 1.0)
            _bstroke(dr, [(xa, y), ((xa + xb) / 2, y - c * 0.05), (xb, y + c * 0.02)], w, fill)
        elif kind < 0.68:   # 세로
            x = x0 + c * rng.uniform(0.25, 0.75)
            ya = y0 + c * rng.uniform(0.0, 0.25); yb = y0 + c * rng.uniform(0.65, 1.0)
            _bstroke(dr, [(x, ya), (x + c * 0.03, yb)], w, fill, tail=0.15)
        elif kind < 0.88:   # 삐침
            xa = x0 + c * rng.uniform(0.35, 0.65); ya = y0 + c * rng.uniform(0.1, 0.4)
            sgn = rng.choice([-1, 1])
            _bstroke(dr, [(xa, ya), (xa - c * 0.15 * sgn, ya + c * 0.3), (xa - c * 0.35 * sgn, ya + c * 0.5)], w * 0.9, fill, 0.1)
        else:               # 점
            x = x0 + c * rng.uniform(0.2, 0.8); y = y0 + c * rng.uniform(0.1, 0.9)
            _bstroke(dr, [(x, y), (x + c * 0.08, y + c * 0.1)], w * 1.1, fill, 0.5)


def _place(free, scrap, bw, bh, inset, rng, prefer):
    H, W = free.shape
    best, bpos = 1e9, None
    step = max(4, int(min(bw, bh) / 3))
    ii = np.cumsum(np.cumsum(np.pad(free.astype(np.float32), ((1, 0), (1, 0))), 0), 1)
    ss = np.cumsum(np.cumsum(np.pad((scrap < 0.95).astype(np.float32), ((1, 0), (1, 0))), 0), 1)
    def rs(I, x, y):
        return (I[y + bh, x + bw] - I[y, x + bw] - I[y + bh, x] + I[y, x]) / (bw * bh)
    ys, xs = np.nonzero(scrap > 0.5)
    if len(xs) == 0:
        return None, 1e9
    x_lo, x_hi, y_lo, y_hi = xs.min() + inset, xs.max() - inset - bw, ys.min() + inset, ys.max() - inset - bh
    for y in range(int(y_lo), int(y_hi), step):
        for x in range(int(x_lo), int(x_hi), step):
            s = rs(ii, x, y) * 3 + rs(ss, x, y) * 6
            # 오른쪽 · 아래 가장자리 쪽을 조금 좋아함 (낙관 자리)
            fx = (x - x_lo) / max(1, x_hi - x_lo); fy = (y - y_lo) / max(1, y_hi - y_lo)
            s += 0.08 * ((1 - fx) if prefer[0] > 0 else fx) + 0.05 * ((1 - fy) if prefer[1] > 0 else fy)
            if s < best:
                best, bpos = s, (x, y)
    return bpos, best


# ------------------------------------------------------------------ 본체
def post(im):
    try:
        cfg = json.loads(im.info.get('Note') or im.info.get('note') or '{}')
    except Exception:
        cfg = {}
    rng = np.random.default_rng(cfg.get('seed', 1))
    a = np.asarray(im, np.float32) / 255
    h0, w0 = a.shape[:2]
    L = max(h0, w0)
    pad = int(L * 0.2)
    H, W = h0 + 2 * pad, w0 + 2 * pad
    def P(x):
        o = np.zeros((H, W), np.float32); o[pad:pad + h0, pad:pad + w0] = x; return o
    A = P(a[..., 3])
    D = P(s2l(a[..., 0])); S = P(s2l(a[..., 1])); E = P(s2l(a[..., 2]))
    k = L / 1024.0
    dx = (fbm((H, W), 34 * k, rng, 2) - 0.5) * 9 * k
    dy = (fbm((H, W), 34 * k, rng, 2) - 0.5) * 9 * k
    A, D, S, E = (warp(c_, dx, dy) for c_ in (A, D, S, E))
    # --- 1) 윤곽 붓 누름 + 마른 붓 비백
    D = np.clip(D + 0.22 * E ** 3, 0, 1)
    dry = 0.25 + 0.75 * E ** 2
    th = 0.70 - 0.26 * dry + 0.12 * (D - 0.5)
    gap = sstep(S, th - 0.025, th + 0.025)
    D = D * (1 - 0.9 * gap * (1 - 0.35 * D))
    # 가장자리 섬유: 알파를 붓결 · 잔 잡음으로 거칠게
    fine = fbm((H, W), 6 * k, rng, 3)
    Ar = sstep(blur(A, 1.2 * k) + (fine - 0.5) * 0.45, 0.42, 0.58) * A ** 0.3
    # --- 2) 농담 몇 단 (단마다 경계가 살짝 진함) + 번짐
    low = fbm((H, W), 90 * k, rng, 3)
    Dn = D + (low - 0.5) * 0.12
    q = np.zeros_like(D)
    for t in (0.14, 0.36, 0.6, 0.82):
        q += sstep(Dn, t - 0.03, t + 0.03)
    q = q / 4 * 0.97
    Dq = 0.55 * q + 0.45 * D
    Dq = np.clip(Dq + 0.6 * np.maximum(0, Dq - blur(Dq, 3 * k)), 0, 1)
    C = Dq * Ar
    halo = blur(C, 3 * k) * (0.25 + 0.6 * low)
    C = np.maximum(C, halo * 0.5)
    # --- 3) 안개 띠: 먹을 걷어 냄 (위치 = raw 높이 비율)
    yy = (np.arange(H, dtype=np.float32)[:, None] - pad) / h0
    xx = (np.arange(W, dtype=np.float32)[None, :] - pad) / w0
    for m in cfg.get('clouds', []):
        ccx, ccy, rx, ry, st = m
        lobes = int(cfg.get('lobes', 4))
        warpc = (fbm((H, W), 30 * k, rng, 3) - 0.5) * 0.35
        f = np.full((H, W), 9.0, np.float32)
        for j in range(lobes):
            lx = ccx - rx + 2 * rx * (j + 0.5) / lobes
            lr = ry * (0.75 + 0.5 * math.sin(j * 2.1 + 1.0) ** 2)
            ly = ccy + ry * 0.35 - lr * 0.6
            f = np.minimum(f, np.sqrt(((xx - lx) * w0 / h0) ** 2 + (yy - ly) ** 2) / lr)
        f = f + warpc
        inside = sstep(1.0 - f, -0.05, 0.3)
        C = C * (1 - st * inside)
        near = sstep(blur(C, 10 * k), 0.03, 0.2)    # 먹이 있던 자리 둘레에만 (빈 종이에 동그라미 자국 안 남게)
        C = np.maximum(C, (1 - inside) * sstep(1.8 - f, 0.0, 0.8) * 0.09 * (0.6 + 0.8 * low) * near)
    # 먹 튀김
    sp = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(sp)
    ys, xs = np.nonzero(dilate(C > 0.5, 14 * k) & ~dilate(C > 0.5, 5 * k))
    if len(xs):
        for _ in range(int(rng.integers(3, 7))):
            i = rng.integers(len(xs)); r = rng.uniform(1.5, 5.5) * k
            dr.ellipse([xs[i] - r, ys[i] - r, xs[i] + r, ys[i] + r], fill=int(rng.uniform(150, 235)))
    C = np.maximum(C, blur(np.asarray(sp, np.float32) / 255, 0.8 * k))
    if os.environ.get('C11_CUT') == 'board':
        return _board(C, A, D, fine, fbm((H, W), 3 * k, rng, 2), low, rng, k, H, W, cfg)
    # --- 4) 화선지 조각
    inkm = C > 0.06
    ys, xs = np.nonzero(inkm)
    mx, my = cfg.get('scrap', (0.08, 0.1))
    x0, x1 = xs.min() - mx * L, xs.max() + mx * L
    y0_, y1 = ys.min() - my * L, ys.max() + my * L
    cx, cy = (x0 + x1) / 2, (y0_ + y1) / 2
    ax_, ay_ = (x1 - x0) / 2, (y1 - y0_) / 2
    rot = math.radians(cfg.get('rot', rng.uniform(-2.5, 2.5)))
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    u = ((X - cx) * math.cos(rot) + (Y - cy) * math.sin(rot)) / ax_
    v = (-(X - cx) * math.sin(rot) + (Y - cy) * math.cos(rot)) / ay_
    pw = 5.0
    qd = (np.abs(u) ** pw + np.abs(v) ** pw) ** (1 / pw)
    ang = np.arctan2(v, u)
    # 가장자리 흔들림: 큰 굴곡(찢은 모양) + 섬유
    wob = np.zeros_like(qd)
    for f, amp in ((2, 0.045), (3, 0.03), (7, 0.014), (13, 0.008)):
        ph = rng.uniform(0, 6.28, 2)
        wob += amp * (np.sin(ang * f + ph[0]) * 0.6 + np.sin(ang * (f + 1) + ph[1]) * 0.4)
    torn = fbm((H, W), 24 * k, rng, 4)
    fib = fbm((H, W), 3 * k, rng, 2)
    edge = qd + wob + (torn - 0.5) * 0.05
    fib2 = fbm((H, W), 10 * k, rng, 2)
    scrapA = sstep(1 - edge + (fib2 - 0.5) * 0.035, 0.0, 0.02)
    # 종이 빛: 얼룩 · 섬유 · 가장자리 쪽 바램
    mott = fbm((H, W), 140 * k, rng, 4)
    tone = 1 + (mott - 0.5) * 0.16 - 0.12 * sstep(edge, 0.8, 1.0) - cfg.get('tone', 0.0)
    tone = tone + (fine - 0.5) * 0.04
    pap = PAPER[None, None, :] * tone[..., None]
    # --- 5) 글씨 자국 + 낙관 (빈 자리)
    free = dilate((C > 0.08) | (A > 0.5), 16 * k)   # 비워 둔 종이 (눈 덮인 봉우리) 위에도 낙관을 안 찍게
    c = int(36 * k)
    seal_s = int(54 * k)
    ncell = 3
    bw, bh = int(c * 1.05), int(ncell * c * 1.2 + seal_s + c * 0.4)
    pos, score = _place(free, scrapA, bw + int(c * 0.5), bh, int(26 * k), rng, cfg.get('prefer', (1, 1)))
    G = np.zeros((H, W), np.float32)
    seal = np.zeros((H, W), np.float32)
    sealw = np.zeros((H, W), np.float32)
    if pos is not None and score < 0.5:
        x, y = pos
        x = x + int(c * 0.25)
        gl = Image.new('L', (W, H), 0); dg = ImageDraw.Draw(gl)
        for i in range(ncell):
            _glyph(dg, x, y + i * c * 1.2, c, rng, 255)
        G = blur(np.asarray(gl, np.float32) / 255, 0.7 * k) * 0.78
        G = G * (1 - 0.6 * sstep(fine, 0.6, 0.7))
        sx, sy = x + (c - seal_s) // 2, int(y + ncell * c * 1.2 + c * 0.3)
        sm = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(sm)
        ds.rectangle([sx, sy, sx + seal_s, sy + seal_s], fill=255)
        seal = np.asarray(sm, np.float32) / 255
        seal = seal * (0.82 + 0.18 * sstep(fine, 0.35, 0.6)) * (1 - 0.5 * sstep(fib, 0.72, 0.8))
        sw = Image.new('L', (W, H), 0); dw = ImageDraw.Draw(sw)
        m_ = seal_s * 0.2
        ww = max(2, int(seal_s * 0.11))
        dw.line([(sx + m_, sy + m_ * 1.2), (sx + seal_s - m_, sy + m_ * 1.2)], fill=255, width=ww)
        dw.line([(sx + seal_s * 0.5, sy + m_ * 1.2), (sx + seal_s * 0.5, sy + seal_s - m_)], fill=255, width=ww)
        dw.line([(sx + m_, sy + seal_s * 0.62), (sx + seal_s * 0.38, sy + seal_s - m_)], fill=255, width=ww)
        dw.line([(sx + seal_s * 0.64, sy + seal_s * 0.6), (sx + seal_s - m_, sy + seal_s * 0.66)], fill=255, width=ww)
        sealw = np.asarray(sw, np.float32) / 255 * seal
    # --- 합치기
    Ct = np.clip(C * (0.93 + 0.07 * fib), 0, 1)
    Ct = np.maximum(Ct, G)
    rgb = pap * (1 - Ct[..., None]) + INK[None, None, :] * Ct[..., None]
    sc = SEAL[None, None, :] * (0.92 + 0.12 * fine[..., None])
    sealk = (seal * 0.95)[..., None]
    rgb = rgb * (1 - sealk) + (sc * 0.85 + rgb * 0.15) * sealk
    rgb = rgb * (1 - sealw[..., None]) + pap * sealw[..., None]
    alpha = np.maximum(scrapA, np.clip(C * 0.9, 0, 1))
    out = np.dstack([np.clip(rgb, 0, 1), alpha[..., None]])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------ 판 컷 (C11_CUT=board)
def _board(C, A, D, fine, fib, low, rng, k, H, W, cfg):
    """판 위 받침 · 유닛용: 화선지 조각 · 글씨 · 낙관 없이 먹 그림만.
    어두운 판에서 떠 보이게 하는 건 '그림 둘레로 아주 조금 번진 종이빛' 하나:
    그림 실루엣 안은 종이가 받치고 (흰 눈 · 비워 둔 자리가 종이색으로 남음),
    바깥으로는 먹이 번지듯 고르지 않게 조금 (섬유 결 · 굵기 들쭉날쭉) 사라진다. 일정한 테가 아님."""
    spread = cfg.get('bleed', 1.0)
    Am = np.maximum(A, np.clip(C * 1.5, 0, 1))
    torn = fbm((H, W), 18 * k, rng, 3)
    soft = blur(Am, 6 * k * spread)
    fill = blur(Am, 16 * k * spread)
    wide = blur(Am, 30 * k * spread)
    # 안쪽: 실루엣 + 틈 메움 (깃 사이 · 다리 사이도 종이가 받침) / 바깥: 고르지 않게 번져 사라짐
    bl = np.maximum(np.maximum(Am, soft * 1.6), fill * 2.0) + (torn - 0.5) * 0.5 * sstep(fill, 0.02, 0.5)
    edge = fbm((H, W), 4 * k, rng, 2)
    Pb = sstep(bl + (edge - 0.5) * 0.18, 0.3, 0.65)
    Pa = Pb * (0.72 + 0.24 * sstep(fill, 0.3, 0.7))
    # 더 바깥: 물이 먼저 번진 옅은 얼룩 (군데군데만)
    Pa = np.maximum(Pa, sstep(wide * (0.6 + 1.2 * (low - 0.5)), 0.1, 0.4) * 0.3)
    mott = fbm((H, W), 60 * k, rng, 3)
    tone = 1 + (mott - 0.5) * 0.14 + (fine - 0.5) * 0.05 - cfg.get('tone', 0.0) * 0.5
    # 번짐 끝의 물 자국 (조금 진한 테가 군데군데)
    ring = sstep(Pb, 0.05, 0.3) * (1 - sstep(Pb, 0.35, 0.75)) * sstep(low, 0.45, 0.65)
    tone = tone - 0.1 * ring
    pap = PAPER[None, None, :] * tone[..., None]
    Ct = np.clip(C * (0.93 + 0.07 * fib), 0, 1)
    rgb = pap * (1 - Ct[..., None]) + INK[None, None, :] * Ct[..., None]
    alpha = np.maximum(Pa, np.clip(Ct * 1.1, 0, 1))
    out = np.dstack([np.clip(rgb, 0, 1), alpha[..., None]])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
