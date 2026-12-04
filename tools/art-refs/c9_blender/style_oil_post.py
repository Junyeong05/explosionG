"""c11 `oil` 후처리 (2차): 붓 획으로 다시 칠하기.

1차는 쿠와하라 한 번 (고른 뭉갬 -> 찰흙). 2차는 화가처럼 큰 붓 -> 작은 붓 순서로 획을 긋는다:
1. 후광: 실루엣 뒤에 연기 같은 어두운 따뜻한 물감 + 역광 쪽(오른쪽 위)은 금빛으로 번짐 (테두리 선 대신)
2. 방향장: 구조 텐서 (명도 + 실루엣) 로 '모양을 따라가는 결' — 비늘 줄 · 털 결 · 쇠 모서리를 따라
3. 붓 세 벌 (Hertzmann 식): 큰 붓으로 전체를 덮고, 원본과 많이 다른 곳 (세부 · 경계) 만 중간 · 작은 붓으로
   획은 방향장을 따라 휘어 가며 색이 바뀌는 곳(경계)에서 멈춤 -> 경계는 살고 넓은 면은 큰 획
4. 붓털 줄 (결 따라 늘인 잡음) + 획마다 물감 높이 (임파스토, 왼쪽 위 빛으로 돋움)
5. 경계를 지키는 선명하게 (넘침 없는 언샵: 이웃 최소 · 최대로 자름)
6. 색: 바니시 조금 · 캔버스 결

4차: 두 컷 (환경변수 C11_CUT)
- 카드 (기본): 대상 뒤에 칠한 바탕 한 판 (카드 그림처럼): 어두운 흙빛 땅 + 빛 쪽 (왼쪽 위) 에 밝은 빛 웅덩이,
  가장자리는 붓 자국으로 들쭉날쭉 사라짐. 대상이 파란 쪽이면 (마법사) 폭풍 하늘빛 바탕
- 판 (board): 바탕 없이 대상 + 얇은 연기 · 역광 쪽 금빛 번짐만 (어두운 판에서 뜨는 최소한)
"""
import os
import numpy as np
from PIL import Image, ImageDraw

LUM = np.array([0.3, 0.59, 0.11], np.float32)


def _boxf(a, r, axis):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode='edge')
    s = p.cumsum(axis, dtype=np.float64)
    k = 2 * r + 1
    hi = np.take(s, np.arange(k, s.shape[axis]), axis=axis)
    lo = np.take(s, np.arange(0, s.shape[axis] - k), axis=axis)
    return ((hi - lo) / k).astype(np.float32)


def blur(a, sigma):
    r = max(1, int(round(sigma * 0.85)))
    for _ in range(3):
        a = _boxf(a, r, 0)
        a = _boxf(a, r, 1)
    return a


def _maxf(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out


def _minf(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out = np.minimum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out


def field(lum, al, s1=4.0, s2=22.0):
    """구조 텐서 -> 결 방향 (tx, ty), 결 뚜렷함 coh."""
    g = blur(lum + al * 0.6, 1.2)
    gy, gx = np.gradient(g)
    E = gx * gx; F = gx * gy; G = gy * gy
    E1, F1, G1 = blur(E, s1), blur(F, s1), blur(G, s1)
    E2, F2, G2 = blur(E, s2), blur(F, s2), blur(G, s2)
    E = E1 + 0.5 * E2; F = F1 + 0.5 * F2; G = G1 + 0.5 * G2
    th = 0.5 * np.arctan2(2 * F, E - G)
    tx, ty = -np.sin(th), np.cos(th)
    coh = np.sqrt((E - G) ** 2 + 4 * F * F) / (E + G + 1e-7)
    # 결이 흐린 넓은 면: 화가의 기본 붓 방향 (오른쪽 위로 비스듬)
    k = np.clip((coh - 0.08) / 0.25, 0, 1)
    dx, dy = 0.8, -0.6
    s = np.sign(tx * dx + ty * dy + 1e-6)
    tx = tx * s * k + dx * (1 - k); ty = ty * s * k + dy * (1 - k)
    n = np.sqrt(tx * tx + ty * ty) + 1e-6
    return (tx / n).astype(np.float32), (ty / n).astype(np.float32), coh


def paint_layer(canvas, hmap, ref, region, tx, ty, R, T, rng, first, alpha=0.92, maxlen=12, minlen=2):
    """Hertzmann 식 휜 획 한 벌. canvas (H,W,3) float 를 직접 고침."""
    H, W = ref.shape[:2]
    if first:
        err = np.ones((H, W), np.float32)
    else:
        err = np.sqrt(((canvas - ref) ** 2).sum(-1))
    err = err * region
    g = max(2, int(R))
    strokes = []
    for y0 in range(0, H, g):
        for x0 in range(0, W, g):
            cell = err[y0:y0 + g, x0:x0 + g]
            if cell.size == 0:
                continue
            if first:
                if region[y0:y0 + g, x0:x0 + g].max() < 0.5:
                    continue
                yy = y0 + int(rng.integers(0, cell.shape[0])); xx = x0 + int(rng.integers(0, cell.shape[1]))
                if region[yy, xx] < 0.5:
                    continue
            else:
                if cell.mean() < T:
                    continue
                k = int(np.argmax(cell))
                yy = y0 + k // cell.shape[1]; xx = x0 + k % cell.shape[1]
            strokes.append((xx, yy))
    order = rng.permutation(len(strokes))
    img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img, 'RGBA')
    hm = Image.fromarray(hmap, 'L')
    dh = ImageDraw.Draw(hm)
    step = max(1.0, R * 0.9)
    wid = max(1, int(round(R * 2)))
    for i in order:
        x, y = strokes[i]
        C = ref[y, x]
        pts = [(x, y)]
        px, py = 0.0, 0.0
        cx, cy = float(x), float(y)
        sg = 1.0 if rng.random() < 0.5 else -1.0
        for s in range(maxlen):
            ix, iy = int(cx), int(cy)
            dx, dy = tx[iy, ix] * sg, ty[iy, ix] * sg
            if px * dx + py * dy < 0:
                dx, dy = -dx, -dy
            if s > 0:  # 너무 꺾이지 않게
                dx, dy = 0.6 * dx + 0.4 * px, 0.6 * dy + 0.4 * py
                n = (dx * dx + dy * dy) ** 0.5 + 1e-6
                dx, dy = dx / n, dy / n
            nx, ny = cx + dx * step, cy + dy * step
            if not (0 <= nx < W - 1 and 0 <= ny < H - 1):
                break
            jx, jy = int(nx), int(ny)
            if region[jy, jx] < 0.5:
                break
            c2 = ref[jy, jx]
            if s >= minlen and (abs(c2[0] - C[0]) + abs(c2[1] - C[1]) + abs(c2[2] - C[2])) > 0.16 + 0.01 * R:
                break
            cx, cy, px, py = nx, ny, dx, dy
            pts.append((cx, cy))
        # 획 색: 원본 색 + 조금 흔들기 (물감 섞임)
        j = rng.normal(0, 0.028)
        col = np.clip(C * (1 + j) + rng.normal(0, 0.012, 3), 0, 1)
        rgba = tuple(int(v * 255) for v in col) + (int(alpha * 255),)
        hv = int(rng.integers(70, 200))
        w = max(1, int(round(wid * (0.8 + 0.3 * rng.random()))))
        if len(pts) == 1:
            r = w / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=rgba)
            dh.ellipse((x - r, y - r, x + r, y + r), fill=hv)
            continue
        d.line(pts, fill=rgba, width=w, joint='curve')
        dh.line(pts, fill=hv, width=w, joint='curve')
        r = w / 2 * 0.9
        for (ex, ey) in (pts[0], pts[-1]):
            d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=rgba)
            dh.ellipse((ex - r, ey - r, ex + r, ey + r), fill=hv)
    canvas[...] = np.asarray(img, np.float32) / 255
    hmap[...] = np.asarray(hm)
    return len(strokes)


def lic(nz, tx, ty, length, step=1.0):
    H, W = nz.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    acc = nz.copy(); ws = 1.0
    n = int(length / step)
    for sg in (-1, 1):
        x, y = xx.copy(), yy.copy()
        for s in range(1, n + 1):
            ix = np.clip(x, 0, W - 1).astype(np.int32); iy = np.clip(y, 0, H - 1).astype(np.int32)
            x = x + tx[iy, ix] * step * sg; y = y + ty[iy, ix] * step * sg
            ix = np.clip(x, 0, W - 1).astype(np.int32); iy = np.clip(y, 0, H - 1).astype(np.int32)
            w = 1.0 - s / (n + 1)
            acc += nz[iy, ix] * w; ws += w
    return acc / ws


def post(im, seed=11):
    rng = np.random.default_rng(seed)
    board = os.environ.get('C11_CUT') == 'board'
    W0, H0 = im.size
    S = max(W0, H0) / 1024.0
    pad = int(40 * S)
    padx = pady = pad
    if not board:
        # 카드: 바탕 타원이 다 들어가게 (대상 크기에서 계산)
        bb = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox() or (0, 0, W0, H0)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        rr = max(bw, bh) / 2 + 70 * S
        rx = max(bw / 2 + 70 * S, rr * 0.8); ry = max(bh / 2 + 70 * S, rr * 0.8)
        padx = int(max(pad, rx * 1.2 - W0 / 2)); pady = int(max(pad, ry * 1.2 - H0 / 2))
    big = Image.new('RGBA', (W0 + 2 * padx, H0 + 2 * pady), (0, 0, 0, 0))
    big.paste(im, (padx, pady))
    a = np.asarray(big, dtype=np.float32) / 255
    H, W = a.shape[:2]
    A = a[..., 3]
    rgb = a[..., :3]
    # ---- 1. 후광 (연기 + 역광 쪽 금빛)
    Ab = blur(A, (5 if board else 9) * S); Ab2 = blur(A, 26 * S)
    gy, gx = np.gradient(blur(A, 14 * S))
    nrm = np.sqrt(gx * gx + gy * gy) + 1e-6
    face = (-(gx / nrm) * 0.78 + (gy / nrm) * 0.62)          # 바깥 방향 · 오른쪽 위
    glow_k = np.clip(face, 0, 1) ** 1.3
    smoke_n = blur(rng.random((H, W)).astype(np.float32), 10 * S)
    smoke_n = (smoke_n - smoke_n.mean()) / (smoke_n.std() + 1e-6)
    if board:
        halo_a = np.clip(Ab * 1.25, 0, 1)
        halo_a = np.clip(halo_a * (1 + 0.3 * smoke_n), 0, 1) * (0.28 + 0.4 * glow_k)
    else:
        halo_a = np.clip(Ab * 0.75 + Ab2 * 0.55, 0, 1)
        halo_a = np.clip(halo_a * (1 + 0.35 * smoke_n), 0, 1) * (0.45 + 0.25 * glow_k)
    smoke = np.array([0.17, 0.13, 0.12], np.float32)
    gold = np.array([0.86, 0.58, 0.30], np.float32)
    hk = np.clip(glow_k * np.clip(Ab * 1.6, 0, 1), 0, 1)[..., None]
    halo_c = smoke * (1 - hk) + gold * hk
    halo_c = halo_c * (1 + 0.12 * smoke_n[..., None])
    if not board:
        # ---- 카드: 칠한 바탕 한 판 (대상 둘레 타원, 가장자리 들쭉날쭉)
        ys, xs = np.nonzero(A > 0.5)
        cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        rx = (xs.max() - xs.min()) / 2 + 70 * S; ry = (ys.max() - ys.min()) / 2 + 70 * S
        rr = max(rx, ry); rx = max(rx, rr * 0.8); ry = max(ry, rr * 0.8)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        en = blur(rng.random((H, W)).astype(np.float32), 22 * S)
        en = (en - en.mean()) / (en.std() + 1e-6)
        en2 = blur(rng.random((H, W)).astype(np.float32), 5 * S)
        en2 = (en2 - en2.mean()) / (en2.std() + 1e-6)
        dn = d + 0.035 * en + 0.015 * en2
        back_a = np.clip((1.0 - dn) / 0.16, 0, 1)
        sel = A > 0.5
        mc = rgb[sel].mean(0) if sel.any() else np.array([0.5, 0.4, 0.3])
        cool = mc[2] > mc[0] * 1.05
        if cool:      # 폭풍 하늘: 짙은 남회색 + 번개빛 도는 밝은 구름
            ground = np.array([0.1, 0.12, 0.17], np.float32); far = np.array([0.05, 0.055, 0.08], np.float32)
            light = np.array([0.42, 0.5, 0.6], np.float32)
        else:         # 횃불 · 대장간: 짙은 흙빛 + 따뜻한 빛 웅덩이
            ground = np.array([0.13, 0.095, 0.075], np.float32); far = np.array([0.06, 0.05, 0.05], np.float32)
            light = np.array([0.46, 0.32, 0.19], np.float32)
        lx, ly = cx - rx * 0.28, cy - ry * 0.3
        pool = np.exp(-(((xx - lx) / (rx * 0.75)) ** 2 + ((yy - ly) / (ry * 0.75)) ** 2))
        vig = np.clip(d, 0, 1) ** 1.5
        bc = ground[None, None] * (1 - vig[..., None]) + far[None, None] * vig[..., None]
        bc = bc + (light - ground)[None, None] * (pool * 0.75)[..., None]
        bc = bc * (1 + 0.12 * en[..., None]) * (1 + 0.05 * en2[..., None])
        # 대상 바로 둘레는 조금 어둡게 (대상이 빛 웅덩이에서 떨어져 보이게)
        bc = bc * (1 - 0.25 * Ab2[..., None] * (1 - Ab[..., None]))
        halo_c = bc
        halo_a = np.maximum(back_a * 0.98, halo_a)
    # 그릴 원본: 물체를 후광 위에
    Aa = A[..., None]
    ref = rgb * Aa + halo_c * (1 - Aa)
    region = ((A > 0.02) | (halo_a > 0.03)).astype(np.float32)
    # ---- 2. 방향장
    lum = ref @ LUM
    tx, ty, coh = field(lum * np.maximum(A, 0.15), A, 4.0 * S, 22.0 * S)
    # ---- 3. 붓 세 벌
    canvas = ref.copy() * 0 + halo_c        # 바탕 (안 덮인 틈은 후광 색)
    canvas = np.where(Aa > 0.5, blur(ref, 6 * S), canvas)
    hmap = np.full((H, W), 128, np.uint8)
    n = 0
    for R, T, sig, ml in ((20 * S, 0.0, 0.5, 8), (9 * S, 0.055, 0.45, 9), (4 * S, 0.07, 0.4, 8),
                          (2.0 * S, 0.1, 0.3, 6)):
        refR = blur(ref, max(1.0, R * sig))
        n += paint_layer(canvas, hmap, refR, region, tx, ty, R, T, rng, first=(T == 0.0), maxlen=ml)
    # ---- 4. 붓털 줄 + 임파스토
    nz = rng.random((H, W)).astype(np.float32)
    nz = blur(nz, 0.8 * S)
    nz = (nz - nz.mean()) / (nz.std() + 1e-6)
    st = lic(nz, tx, ty, 9 * S, step=1.0)
    st = st / (st.std() + 1e-6)
    lum = canvas @ LUM
    midt = 0.45 + 0.55 * np.clip(1 - np.abs(lum - 0.45) * 2.0, 0, 1)
    canvas = np.clip(canvas * (1 + (st * 0.035 * midt)[..., None]), 0, 1)
    h = blur(hmap.astype(np.float32) / 255, 1.2 * S) + st * 0.025
    hy, hx = np.gradient(h)
    relief = np.clip(-(hx * 0.75 + hy * 0.65) * 6.0, -1, 1) * 0.07 * (0.35 + lum)
    canvas = np.clip(canvas + relief[..., None] * np.array([1.0, 0.95, 0.85], np.float32), 0, 1)
    # ---- 5. 경계를 지키는 선명하게
    sharp = canvas + (canvas - blur(canvas, 1.6 * S)) * 0.9
    lo = _minf(canvas, 1); hi = _maxf(canvas, 1)
    canvas = np.clip(sharp, lo, hi)
    # ---- 6. 색: 바니시 · 살짝 S 곡선 · 캔버스 결
    canvas = canvas * np.array([1.03, 1.0, 0.93], np.float32)
    canvas = np.clip(canvas, 0, 1)
    canvas = canvas + (canvas - canvas * canvas) * (canvas - 0.5) * 0.35
    yy, xx = np.mgrid[0:H, 0:W]
    cv = (np.sin(xx * 2 * np.pi / (6.0 * S)) * np.sin(yy * 2 * np.pi / (6.0 * S))) * 0.018
    canvas = np.clip(canvas * (1 + cv[..., None]), 0, 1)
    # ---- 알파: 물체는 원래 실루엣 (또렷한 모양) + 후광 (붓털 줄로 흔든 옅은 막)
    edge = np.clip(1 - np.abs(A - 0.5) * 2, 0, 1)
    Aout = np.clip(A + st * 0.035 * edge, 0, 1)
    ha = np.clip(halo_a * (1 + 0.25 * st), 0, 1)
    Aout = np.maximum(Aout, ha)
    Aout = np.where(Aout < 0.035, 0, Aout)
    o = np.concatenate([canvas, Aout[..., None]], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), 'RGBA')
