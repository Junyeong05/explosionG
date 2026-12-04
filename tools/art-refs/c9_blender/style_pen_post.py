"""c11 `pen` 후처리: Blender 가 보낸 값 지도 -> 펜 · 흑연 삽화.

들어오는 통로 (style_pen 참고): R = 펜 선 덮임, G = 밝기, B = 표지 (0.25 마른 피 · 0.5 먹 · 1 흰 점)
만드는 것
- 해칭 다발: 화면을 불규칙한 조각(셀)으로 나누고, 조각마다 형태를 따라가는 방향(밝기 등고선 방향)으로
  평행한 획을 긋는다. 어두울수록 획이 굵고, 두 번째 · 세 번째 방향이 겹친다 (교차 해칭)
- 흑연 문지름: 어두운 데에 번진 회색 + 종이 결
- 가는 떨리는 윤곽 (Blender Freestyle) 과 먹 튐 · 흘림
- 뒤에 흑연을 문지른 흐린 얼룩 (그림자 쪽 아래로 치우침): 어두운 판에서 그림자 쪽 윤곽이 묻히지 않게
"""
import os
import numpy as np
from PIL import Image

PAPER = np.array([0.86, 0.845, 0.80])
INK = np.array([0.075, 0.068, 0.062])
BLOOD = np.array([0.30, 0.15, 0.11])
MIST = np.array([0.36, 0.355, 0.35])
MIST_K = 0.0
SEED = 5


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _box1(a, r, axis):
    if r < 1:
        return a
    p = [(0, 0)] * a.ndim
    p[axis] = (r + 1, r)
    s = np.pad(a, p, mode='edge').cumsum(axis)
    k = 2 * r + 1
    hi = np.take(s, np.arange(k, s.shape[axis]), axis=axis)
    lo = np.take(s, np.arange(0, s.shape[axis] - k), axis=axis)
    return (hi - lo) / k


def blur(a, sigma):
    """세 번 상자 흐림 = 가우스 근사."""
    r = max(1, int(round(sigma * 0.95)))
    if sigma < 0.6:
        return a
    for _ in range(3):
        a = _box1(_box1(a, r, 0), r, 1)
    return a


def vnoise(shape, cell, rng):
    """부드러운 값 잡음 (낮은 해상도 무작위 -> 키움)."""
    H, W = shape
    h, w = max(2, H // cell + 2), max(2, W // cell + 2)
    small = rng.random((h, w)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w * cell, h * cell), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:H, :W] / 255


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hatch(T, mask, rng, S=50, sp=10.0):
    """T: 밝기 0..1, mask: 그림 안. 반환: 먹 덮임 0..1."""
    H, W = T.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # --- 방향장: 밝기 등고선 방향 (구조 텐서), 평평한 데는 기본 사선
    Tb = blur(T, 5)
    gy, gx = np.gradient(Tb)
    m = blur(mask.astype(np.float32), 3)
    gx *= m; gy *= m
    Jxx = blur(gx * gx, 14); Jxy = blur(gx * gy, 14); Jyy = blur(gy * gy, 14)
    # 기본 방향 (획이 '/' 로: 화면 위가 -y) -> 기울기 방향은 그 수직
    base = np.radians(-58.0)
    bg = base + np.pi / 2
    eps = 2.5e-5
    Jxx = Jxx + eps * np.cos(bg) ** 2; Jxy = Jxy + eps * np.cos(bg) * np.sin(bg); Jyy = Jyy + eps * np.sin(bg) ** 2
    phi = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)        # 기울기 방향
    psi = phi + np.pi / 2                              # 획 방향 (등고선)
    # --- 셀: 흔든 격자 씨앗, 경계는 잡음으로 일렁
    ny, nx = H // S + 2, W // S + 2
    sy = (np.arange(ny)[:, None] + 0.15 + 0.7 * rng.random((ny, nx))) * S
    sx = (np.arange(nx)[None, :] + 0.15 + 0.7 * rng.random((ny, nx))) * S
    dx_n = (vnoise((H, W), 24, rng) - 0.5) * S * 0.7
    dy_n = (vnoise((H, W), 24, rng) - 0.5) * S * 0.7
    px, py = xx + dx_n, yy + dy_n
    cy0 = np.clip((py // S).astype(int), 0, ny - 1)
    cx0 = np.clip((px // S).astype(int), 0, nx - 1)
    best = np.full((H, W), 1e9, np.float32)
    cid_y = np.zeros((H, W), int); cid_x = np.zeros((H, W), int)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cy = np.clip(cy0 + oy, 0, ny - 1); cx = np.clip(cx0 + ox, 0, nx - 1)
            d = (px - sx[cy, cx]) ** 2 + (py - sy[cy, cx]) ** 2
            k = d < best
            best = np.where(k, d, best); cid_y = np.where(k, cy, cid_y); cid_x = np.where(k, cx, cid_x)
    cid = cid_y * nx + cid_x
    # 셀마다 방향 = 씨앗 자리의 방향 (밖이면 가장 가까운 안쪽 값 대신 기본)
    sYi = np.clip(sy.astype(int), 0, H - 1); sXi = np.clip(sx.astype(int), 0, W - 1)
    cell_psi = psi[sYi, sXi].ravel()
    cell_rnd = rng.random((ny * nx, 8)).astype(np.float32)
    ang = cell_psi[cid] + (cell_rnd[cid, 0] - 0.5) * 0.35
    spc = sp * (0.88 + 0.24 * cell_rnd[cid, 1])
    D = 1.0 - T
    ink = np.zeros((H, W), np.float32)
    # 층: (각 더함, 시작 어둠, 굵기 최대 비율, 위상 열)
    layers = ((0.0, 0.22, 0.42, 2), (1.15, 0.48, 0.38, 3), (-0.62, 0.68, 0.34, 4), (0.5, 0.84, 0.42, 5))
    seed_x = sx.ravel()[cid]; seed_y = sy.ravel()[cid]
    for li, (da, t0, wmax, col) in enumerate(layers):
        a = ang + da
        ca, sa = np.cos(a), np.sin(a)
        # 획에 수직 좌표 s (획 번호) · 획 따라 좌표 t
        rx, ry = xx - seed_x, yy - seed_y
        t = rx * ca + ry * sa
        s = (-rx * sa + ry * ca)
        wob = 0.9 * np.sin(t / (13.0 + 6 * cell_rnd[cid, 6]) + cell_rnd[cid, 7] * 6.28)
        s = s + wob
        u = s / spc + cell_rnd[cid, col]
        k = np.floor(u + 0.5)
        dist = np.abs(u - k) * spc
        # 획마다 길이 · 가운데 어긋남 (끝이 고르지 않게)
        h1 = (np.sin(k * 12.9898 + cid * 78.233 + li * 3.1) * 43758.5453) % 1.0
        h2 = (np.sin(k * 39.346 + cid * 11.135 + li * 7.7) * 24634.6345) % 1.0
        L = S * (0.8 + 0.9 * h1)
        c = (h2 - 0.5) * S * 0.5
        along = np.clip(1.0 - np.abs(t - c) / (L * 0.5), 0, 1)
        taper = along ** 0.35
        dk = smoothstep(t0, t0 + 0.28, D)
        w = spc * wmax * dk * taper * (0.75 + 0.5 * h2)
        line = np.clip(w * 0.5 - dist + 0.6, 0, 1) * (w > 0.35)
        ink = np.maximum(ink, line)
    return ink


def post(im):
    rng = np.random.default_rng(SEED)
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    # 여백: 얼룩 · 튐이 들어갈 자리
    P = int(max(H0, W0) * 0.06)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    A = a[..., 3]
    R, G, B = lin(a[..., 0]), lin(a[..., 1]), lin(a[..., 2])
    line = np.clip(R, 0, 1)
    MIST_ON = MIST_K > 0
    keep = np.clip(1 - line, 0.02, 1)
    tone = np.clip(G / keep, 0, 1)
    flag = np.clip(B / keep, 0, 1)
    gnd = (flag > 0.62) & (flag < 0.88) & (A > 0.02)
    # 땅: 그늘진 곳만 가로 해칭으로, 나머지는 투명
    g_sh = smoothstep(0.32, 0.12, tone) * gnd
    A = np.where(gnd, 0.0, A)
    solid = A > 0.5
    # 선 밑 밝기 메우기 (주변 평균)
    w = (1 - line) * (A > 0.5)
    tf = blur(tone * w, 3) / np.maximum(blur(w, 3), 1e-3)
    tone = np.where(line > 0.5, tf, tone)
    # --- 값 곡선: 종이 쪽으로 밝게, 그늘은 깊게
    T = np.clip((tone - 0.035) / 0.6, 0, 1) ** 0.95
    # 흑연 얼룩 (값을 조금 흔듦)
    T = np.clip(T + (vnoise((H, W), 60, rng) - 0.5) * 0.16 + (vnoise((H, W), 9, rng) - 0.5) * 0.06, 0, 1)
    ink_f = (flag > 0.38) & (flag <= 0.62)
    white = flag >= 0.88
    blood = (flag > 0.12) & (flag <= 0.38)
    T = np.where(ink_f, 0.0, T)
    if BOARD():
        return _board(rgb_in=None, T=T, A=A, solid=solid, line=line, ink_f=ink_f, white=white, blood=blood, rng=rng)
    hk = hatch(T, solid, rng)
    # --- 흑연 문지름: 어두운 데 번진 회색 + 종이 결
    D = 1 - T
    wash = blur(smoothstep(0.35, 1.0, D), 4) * 0.42
    grain = vnoise((H, W), 3, rng)
    wash = wash * (0.8 + 0.4 * grain)
    base = PAPER[None, None, :] * (1 - wash[..., None]) + INK[None, None, :] * wash[..., None] * 0.6
    # 가장 어두운 데 먹 채움 (번진 가장자리)
    deep = smoothstep(0.9, 0.98, blur(D, 1.5))
    # 가장 어두운 덩어리는 먹이 아니라 짙은 흑연 (판과 섞이지 않게 조금 밝게, 결 있음)
    GRAPH = np.array([0.2, 0.198, 0.195]) * (0.85 + 0.3 * grain)[..., None]
    base = base * (1 - deep[..., None]) + GRAPH * deep[..., None]
    k = np.maximum(hk, ink_f.astype(np.float32))
    inkc = np.where(blood[..., None], (BLOOD * 0.55 + INK * 0.45)[None, None, :], INK[None, None, :])
    rgb = base * (1 - k[..., None]) + inkc * k[..., None]
    # 마른 피: 바탕도 살짝 갈색으로
    bl = blur(blood.astype(np.float32), 2)[..., None]
    rgb = rgb * (1 - bl * 0.14) + BLOOD[None, None, :] * bl * 0.14
    # 흰 점 (눈빛)
    rgb = np.where(white[..., None], np.array([0.97, 0.96, 0.93])[None, None, :], rgb)
    # 펜 윤곽
    rgb = rgb * (1 - line[..., None]) + INK[None, None, :] * line[..., None]
    # --- 먹 튐 · 흘림 (그림 안 / 얼룩 위만)
    sp_a = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    ys, xs = np.nonzero(A > 0.5)
    if len(ys):
        for i in range(int(14 + 10 * rng.random())):
            j = rng.integers(len(ys))
            cy, cx = ys[j] + rng.normal(0, 30), xs[j] + rng.normal(0, 30)
            r0 = rng.uniform(2.0, 6.5)
            n = rng.integers(1, 5)
            for q in range(n):
                oy, ox = rng.normal(0, r0 * 2.2), rng.normal(0, r0 * 2.2)
                rr = r0 if q == 0 else rng.uniform(0.8, r0 * 0.55)
                y0, x0 = int(cy + oy), int(cx + ox)
                if not (rr < y0 < H - rr and rr < x0 < W - rr):
                    continue
                sl = (slice(max(0, int(y0 - rr - 2)), int(y0 + rr + 3)), slice(max(0, int(x0 - rr - 2)), int(x0 + rr + 3)))
                d = np.sqrt((yy[sl] - y0) ** 2 + (xx[sl] - x0) ** 2)
                sp_a[sl] = np.maximum(sp_a[sl], np.clip(rr - d + 0.5, 0, 1))
    # 흘림: 아래쪽 가장자리 몇 곳에서 가는 줄
    bottom = np.argmax(np.cumsum(A[::-1] > 0.5, 0) > 0, 0)
    cols = np.nonzero(A.max(0) > 0.5)[0]
    for i in range(3):
        if not len(cols):
            break
        x0 = int(cols[rng.integers(len(cols))])
        yb = H - 1 - bottom[x0]
        Ld = rng.uniform(18, 46)
        for yv in range(int(yb - 4), int(min(H - 4, yb + Ld))):
            ww = 1.6 * (1 - (yv - yb) / Ld) + 0.6
            sl = (yv, slice(max(0, int(x0 - ww - 1)), int(x0 + ww + 2)))
            d = np.abs(xx[sl] - x0)
            sp_a[sl] = np.maximum(sp_a[sl], np.clip(ww - d + 0.5, 0, 1))
        r = 3.0
        sl = (slice(int(yb + Ld - 4), int(yb + Ld + 4)), slice(int(x0 - 4), int(x0 + 5)))
        d = np.sqrt((yy[sl] - (yb + Ld)) ** 2 + (xx[sl] - x0) ** 2)
        sp_a[sl] = np.maximum(sp_a[sl], np.clip(r - d + 0.5, 0, 1))
    # --- 땅 그림자: 가로 펜 획 (끊기고 흔들림)
    g_a = np.zeros((H, W), np.float32)
    if g_sh.any():
        gs = blur(g_sh.astype(np.float32), 2.5)
        u = (yy + xx * 0.06 + (vnoise((H, W), 30, rng) - 0.5) * 4) / 6.0
        dist = np.abs(u - np.floor(u + 0.5)) * 6.0
        dash = vnoise((H, W), 14, rng) > 0.32
        g_a = np.clip(gs * 2.2 * 1.3 - dist + 0.3, 0, 1) * dash * (gs > 0.05)
    # --- 뒤 흑연 얼룩: 넓고 흐린 문지름 (그림자 쪽 아래로 치우침, 테두리처럼 붙지 않게)
    if MIST_ON:
        sh = np.roll(np.roll(A, int(W * 0.03), 1), int(H * 0.05), 0)
        cloud = blur(np.maximum(A * 0.6, sh), 26)
        cloud = smoothstep(0.03, 0.4, cloud * (0.55 + 0.9 * vnoise((H, W), 70, rng)))
        rub = (np.sin((xx * 0.8 - yy * 0.6) * 0.35 + vnoise((H, W), 16, rng) * 9) * 0.5 + 0.5)
        mist_a = cloud * (0.55 + 0.45 * rub) * MIST_K
        mist_a = np.where(mist_a < 0.05, 0, mist_a)
    else:
        mist_a = np.zeros((H, W), np.float32)
    mist_rgb = MIST[None, None, :] * (0.85 + 0.25 * vnoise((H, W), 7, rng))[..., None]
    mist_rgb = mist_rgb * (1 - g_a[..., None]) + INK[None, None, :] * 1.6 * g_a[..., None]
    mist_a = np.maximum(mist_a, g_a * 0.9)
    # 합치기: 얼룩 위에 그림, 그 위에 튐
    out_a = A + mist_a * (1 - A)
    out_rgb = (rgb * A[..., None] + mist_rgb * (mist_a * (1 - A))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    sp_a = sp_a * (out_a > 0.3)
    out_rgb = out_rgb * (1 - sp_a[..., None]) + INK[None, None, :] * sp_a[..., None]
    out_a = np.maximum(out_a, sp_a)
    out = np.dstack([np.clip(out_rgb, 0, 1), np.clip(out_a, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')


def BOARD():
    return os.environ.get('C11_CUT') == 'board'


def _board(rgb_in, T, A, solid, line, ink_f, white, blood, rng):
    """판 컷: 해칭을 굵은 값 덩어리 셋으로 (종이 · 굵은 한 방향 해칭 · 굵은 교차 해칭) + 굵은 펜 윤곽.
    먹 튐 · 흘림 · 땅 · 흑연 번짐은 뺌 (28px 에서 잿빛 뭉개짐이 되던 것들)."""
    H, W = T.shape
    # 값을 크게 뭉쳐 셋으로 (잔 잡음 · 결은 지움)
    Tb = blur(T, 7)
    Tq = np.where(Tb > 0.5, 1.0, np.where(Tb > 0.2, 0.5, 0.1))
    Tq = blur(Tq, 1.5)
    Tq = np.where(ink_f, 0.0, Tq)
    hk = hatch(Tq, solid, rng, S=150, sp=30.0)
    D = 1 - Tq
    # 가장 어두운 덩어리: 짙은 흑연 바탕 (판보다 밝게 남아 실루엣이 안 묻힘)
    deep = smoothstep(0.75, 0.9, D)[..., None]
    base = PAPER[None, None, :] * (1 - deep) + np.array([0.42, 0.41, 0.395])[None, None, :] * deep
    k = np.maximum(hk * 0.92, ink_f.astype(np.float32))
    inkc = np.where(blood[..., None], (BLOOD * 0.55 + INK * 0.45)[None, None, :], INK[None, None, :])
    rgb = base * (1 - k[..., None]) + inkc * k[..., None]
    bl = blur(blood.astype(np.float32), 3)[..., None]
    rgb = rgb * (1 - bl * 0.3) + BLOOD[None, None, :] * bl * 0.3
    rgb = np.where(white[..., None], np.array([0.98, 0.97, 0.94])[None, None, :], rgb)
    rgb = rgb * (1 - line[..., None]) + INK[None, None, :] * line[..., None]
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(A, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
