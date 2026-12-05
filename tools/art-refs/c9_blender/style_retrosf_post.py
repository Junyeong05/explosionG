"""retrosf 후처리: Blender 크롬 · 칠 그림 -> 70년대 SF 페이퍼백 에어브러시.

1. 테 빛: 실루엣 안쪽 가장자리에 빛 쪽 (왼쪽 위) 은 청백, 반대쪽은 마젠타 반사광 (선 대신 빛으로 떼어 냄)
2. 번짐: 빛나는 곳 · 흰 반사를 두 겹으로 부드럽게 (에어브러시 글로)
3. 별빛 반짝: 가장 밝은 반사 몇 곳에 네 갈래 십자 (가늘고 긴 가로 · 세로 + 짧은 사선)
4. 에어브러시 결: 아주 고운 분사 알갱이
카드 컷: 받침 매체 = 표지 그림 한 장 (남보라 우주 그러데이션 + 성운 띠 + 별 + 행성 가장자리 청록 빛 + 가장자리 어둡게)
판 컷 (C11_CUT=board): 대상만. 바깥에 남보라 · 청록 빛 번짐을 두껍게 둘러 어두운 판에서 뜨게
"""
import os
import numpy as np
from PIL import Image

RIM_LIT = np.array([0.80, 0.97, 1.00], np.float32)
RIM_BACK = np.array([1.00, 0.36, 0.76], np.float32)
HALO = np.array([0.50, 0.45, 1.00], np.float32)


def blur(a, s):
    if s < 0.3:
        return a
    p = int(3 * s) + 2
    A = np.pad(a, p)
    F = np.fft.rfft2(A)
    fy = np.fft.fftfreq(A.shape[0])[:, None]
    fx = np.fft.rfftfreq(A.shape[1])[None, :]
    G = np.exp(-2 * np.pi ** 2 * s * s * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(F * G, A.shape)[p:-p, p:-p].astype(np.float32)


def blur3(c, s):
    return np.stack([blur(c[..., i], s) for i in range(3)], -1)


def noise(h, w, scale, seed):
    """부드러운 값 잡음 (0..1)."""
    rnd = np.random.RandomState(seed)
    gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
    sm = Image.fromarray((rnd.rand(gh, gw) * 255).astype(np.uint8))
    big = sm.resize((w, h), Image.BICUBIC)
    return np.asarray(big).astype(np.float32) / 255


def fbm(h, w, scale, seed, oct=4):
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        acc += noise(h, w, scale / 2 ** o, seed + o * 17) * amp
        tot += amp; amp *= 0.5
    return acc / tot


def star(H, W, cx, cy, Ls, wd, diag=0.35):
    """네 갈래 십자 빛 (0..1)."""
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = X - cx, Y - cy
    def ray(u, v, Lr):
        return np.exp(-(v / wd) ** 2) * np.exp(-np.abs(u) / (Lr / 3.2))
    s = ray(dx, dy, Ls) + ray(dy, dx, Ls)
    if diag:
        a, b = (dx + dy) * 0.7071, (dx - dy) * 0.7071
        s += 0.55 * (ray(a, b, Ls * diag) + ray(b, a, Ls * diag))
    r2 = dx * dx + dy * dy
    s += 0.9 * np.exp(-r2 / (2 * (wd * 3.2) ** 2))
    return np.clip(s, 0, 1)


def _over(dst_rgb, dst_a, src_rgb, src_a):
    a = src_a + dst_a * (1 - src_a)
    rgb = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]) / np.maximum(a, 1e-5)[..., None]
    return rgb, a


def _screen(rgb, add):
    return 1 - (1 - rgb) * (1 - np.clip(add, 0, 1))


def backdrop(H, W, box, L, seed=3):
    """표지 그림 한 장 (rgb, a)."""
    x0, y0, x1, y1 = box
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (X - x0) / max(1, x1 - x0)
    v = (Y - y0) / max(1, y1 - y0)
    inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    # 하늘: 위 깊은 남색 -> 아래로 남보라 -> 지평선 마젠타 빛
    stops = [(0.0, (0.03, 0.03, 0.12)), (0.45, (0.10, 0.07, 0.30)), (0.78, (0.32, 0.11, 0.42)),
             (1.0, (0.78, 0.25, 0.52))]
    rgb = np.zeros((H, W, 3), np.float32)
    vv = np.clip(v, 0, 1)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        t = np.clip((vv - p0) / (p1 - p0), 0, 1)
        m = (vv >= p0) & (vv <= p1)
        t = t * t * (3 - 2 * t)
        for i in range(3):
            rgb[..., i] = np.where(m, c0[i] + (c1[i] - c0[i]) * t, rgb[..., i])
    # 성운 띠: 왼쪽 아래 -> 오른쪽 위 비스듬한 띠 안에서 잡음
    n1 = fbm(H, W, L * 0.35, seed)
    n2 = fbm(H, W, L * 0.18, seed + 50)
    d = (u - 0.5) * 0.55 + (v - 0.45) * 0.9 - (n1 - 0.5) * 0.5
    band = np.exp(-(d / 0.20) ** 2)
    neb = np.clip((n2 - 0.35) * 1.8, 0, 1) * band
    rgb = _screen(rgb, neb[..., None] * np.array([0.55, 0.12, 0.50]) * 0.9)
    rgb = _screen(rgb, (np.clip(n1 - 0.5, 0, 1) * 2 * band)[..., None] * np.array([0.05, 0.45, 0.55]) * 0.55)
    # 행성: 오른쪽 아래 큰 원의 가장자리, 청록 대기 빛
    pw = max(1, x1 - x0); ph = max(1, y1 - y0)
    pr = max(pw, ph) * 1.7
    pcx, pcy = x0 + pw * 0.72, y1 - ph * 0.20 + pr
    pd = np.sqrt((X - pcx) ** 2 + (Y - pcy) ** 2) - pr
    body = np.clip(-pd / (L * 0.004), 0, 1)
    shade = np.clip(1 + pd / (L * 0.35), 0, 1)       # 가장자리에서 안쪽으로 어두워짐
    pcol = np.stack([0.05 + 0.20 * shade, 0.05 + 0.16 * shade, 0.16 + 0.30 * shade], -1)
    rgb = rgb * (1 - body[..., None]) + pcol * body[..., None]
    rim = np.exp(-(pd / (L * 0.006)) ** 2)
    atm = np.exp(-np.clip(pd, 0, None) / (L * 0.03)) * (pd > 0)
    rgb = _screen(rgb, rim[..., None] * np.array([0.75, 1.0, 1.0]) * 0.9)
    rgb = _screen(rgb, atm[..., None] * np.array([0.15, 0.55, 0.75]) * 0.6)
    # 별
    rnd = np.random.RandomState(seed + 7)
    n = int(pw * ph / (L * L) * 520)
    sky = np.zeros((H, W), np.float32)
    for _ in range(n):
        sx, sy = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = L * rnd.choice([0.0016, 0.0022, 0.003, 0.0045], p=[0.5, 0.3, 0.15, 0.05])
        b = rnd.uniform(0.35, 1.0)
        ix0, ix1 = int(max(0, sx - 3 * r - 1)), int(min(W, sx + 3 * r + 2))
        iy0, iy1 = int(max(0, sy - 3 * r - 1)), int(min(H, sy + 3 * r + 2))
        yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
        sky[iy0:iy1, ix0:ix1] = np.maximum(sky[iy0:iy1, ix0:ix1],
                                           b * np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / (2 * r * r)))
    sky *= (body < 0.5)
    rgb = _screen(rgb, sky[..., None] * np.array([0.95, 0.95, 1.0]))
    for k in range(3):
        sx, sy = rnd.uniform(x0 + pw * 0.05, x1 - pw * 0.05), rnd.uniform(y0 + ph * 0.05, y0 + ph * 0.5)
        rgb = _screen(rgb, star(H, W, sx, sy, L * rnd.uniform(0.04, 0.07), L * 0.0018)[..., None] * 0.9)
    # 가장자리 어둡게 (에어브러시 비네트)
    e = np.minimum(np.minimum(u, 1 - u) * pw, np.minimum(v, 1 - v) * ph) / (L * 0.08)
    rgb = rgb * (0.55 + 0.45 * np.clip(e, 0, 1))[..., None]
    # 고운 분사 알갱이
    rgb = rgb + (rnd.rand(H, W, 1).astype(np.float32) - 0.5) * 0.025
    # 가장자리: 살짝 둥근 모서리
    rc = L * 0.012
    cx = np.clip(X, x0 + rc, x1 - rc); cy = np.clip(Y, y0 + rc, y1 - rc)
    dd = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) - rc
    a = np.clip(0.5 - dd, 0, 1)
    return np.clip(rgb, 0, 1), a


def post(im):
    board = os.environ.get('C11_CUT') == 'board'
    W0, H0 = im.size
    L = max(W0, H0)
    a0 = np.asarray(im.convert('RGBA')).astype(np.float32) / 255
    ys, xs = np.nonzero(a0[..., 3] > 0.05)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    if board:
        P = int(L * 0.10)
        mx = my = 0
    else:
        m = L * 0.08
        bw, bh = bx1 - bx0 + 2 * m, by1 - by0 + 2 * m
        if bh < bw * 0.66:
            my = (bw * 0.66 - bh) / 2
        else:
            my = 0
        if bw < bh * 0.66:
            mx = (bh * 0.66 - bw) / 2
        else:
            mx = 0
        P = int(max(m + my, m + mx)) + int(L * 0.03)
    H, W = H0 + 2 * P, W0 + 2 * P
    src = np.zeros((H, W, 4), np.float32)
    src[P:P + H0, P:P + W0] = a0
    rgb = src[..., :3]
    A = src[..., 3]
    rgb = np.where(A[..., None] > 1e-3, rgb, 0)
    # ---- 1. 테 빛
    s = L * 0.006
    Ab = blur(A, s)
    gy, gx = np.gradient(Ab)
    gl = np.sqrt(gx * gx + gy * gy) + 1e-6
    ox, oy = -gx / gl, -gy / gl                   # 바깥쪽 법선
    lit = np.clip(ox * -0.6 + oy * -0.8, 0, 1)    # 왼쪽 위를 향한 테
    back = np.clip(ox * 0.6 + oy * 0.8, 0, 1)
    inner = np.clip((A - blur(A, s * 1.6)) * 3.2, 0, 1) * A
    rimk = 0.95 if board else 0.8
    rgb = _screen(rgb, inner[..., None] * (lit[..., None] ** 0.8 * RIM_LIT + back[..., None] ** 0.8 * RIM_BACK * 0.85) * rimk)
    # ---- 4. 분사 알갱이 (번짐 전에)
    rnd = np.random.RandomState(9)
    rgb = rgb + (rnd.rand(H, W, 1).astype(np.float32) - 0.5) * 0.022 * A[..., None]
    rgb = np.clip(rgb, 0, 1)
    # ---- 2. 번짐: 밝은 곳만
    luma = rgb @ np.array([0.3, 0.55, 0.15], np.float32)
    src_b = rgb * (np.clip((luma - 0.72) / 0.25, 0, 1) * A)[..., None]
    g1 = blur3(src_b, L * 0.010)
    g2 = blur3(src_b, L * 0.035)
    glow = g1 * 0.55 + g2 * (0.9 if board else 0.7)
    # ---- 3. 별빛 반짝: 흰 반사 덩어리 중 가장 밝은 몇 곳
    hot = np.clip((rgb.min(-1) - 0.93) / 0.07, 0, 1) * (A > 0.9)
    hb = blur(hot, L * 0.006) - 0.9 * blur(hot, L * 0.03)   # 작게 뾰족한 반사만 (빔 · 큰 흰 면 말고)
    stars = np.zeros((H, W), np.float32)
    nstar = 2 if board else 3
    hb2 = hb.copy()
    for k in range(nstar):
        i = int(np.argmax(hb2))
        yy, xx = divmod(i, W)
        if hb2[yy, xx] < 0.08:
            break
        Ls = L * ((0.20 if k == 0 else 0.12) if board else (0.14 if k == 0 else 0.08))
        wd = L * (0.004 if board else 0.0024)
        stars = np.maximum(stars, star(H, W, xx, yy, Ls, wd) * (1.0 if k == 0 else 0.8))
        r = int(L * 0.12)
        hb2[max(0, yy - r):yy + r, max(0, xx - r):xx + r] = 0
    # ---- 합치기: 대상 + 번짐 (바깥은 빛으로) + 별
    out_rgb = rgb.copy()
    out_a = A.copy()
    gl_a = np.clip(glow.max(-1) * 1.4, 0, 1)
    gl_c = glow / np.maximum(glow.max(-1, keepdims=True), 1e-4)
    if board:
        halo_a = np.clip(blur(A, L * 0.022) * 1.1, 0, 1) * 0.55
        out_rgb, out_a = _over(HALO[None, None, :] * np.ones_like(out_rgb), halo_a * (1 - A), out_rgb, out_a)
    # 번짐은 안쪽엔 screen, 바깥엔 빛깔 알파로
    out_rgb = np.where(A[..., None] > 0, _screen(out_rgb, glow * 0.6), out_rgb)
    ga = gl_a * (1 - A)
    out_rgb, out_a = _over(out_rgb, out_a, gl_c, ga * 0.85)
    st = stars[..., None]
    out_rgb = _screen(out_rgb, st * np.array([1.0, 0.97, 1.0]))
    out_a = np.maximum(out_a, stars * 0.95)
    if not board:
        m = L * 0.08
        box = (P + bx0 - m - mx, P + by0 - m - my, P + bx1 + m + mx, P + by1 + m + my)
        brgb, ba = backdrop(H, W, box, L)
        # 대상이 받침 위로: 받침을 바닥에
        out_rgb, out_a = _over(brgb, ba, out_rgb, out_a)
        # 70년대 인쇄 결: 검정이 살짝 뜨고 전체가 조금 따뜻하게 바램
        out_rgb = out_rgb * 0.94 + np.array([0.035, 0.022, 0.02], np.float32)
    res = np.concatenate([np.clip(out_rgb, 0, 1), np.clip(out_a, 0, 1)[..., None]], -1)
    return Image.fromarray((res * 255 + 0.5).astype(np.uint8), 'RGBA')
