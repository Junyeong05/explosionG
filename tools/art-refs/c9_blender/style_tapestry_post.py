"""tapestry 후처리: 키 색 평면 렌더 -> 아마 천 위 양모 자수.

1. 키 색을 실 이름으로 (style_tapestry.WOOL), 가장자리를 살짝 흔들어 손 땀처럼
2. 놓고 누르기 (laid and couched): 조각마다 긴 축 방향으로 깐 실 (실마다 밝기 다름 · 꼰 결)
   + 그 위를 가로지른 누름 실 줄 (도드라짐 · 한쪽 그늘)
3. 줄기 땀 (stem): 선 방향을 따라 비스듬한 짧은 땀이 겹친 밧줄 결
4. 아마 천: 가는 평직 (씨실 · 날실 굵기 고르지 않음) + 옅은 얼룩, 양모 아래 살짝 그늘 (실이 도드라짐)
카드 컷: 천 띠 조각 (위아래 띠 = 줄기 땀 두 줄 사이 비스듬한 막대 · 잎 가지, 양옆 올 풀린 끝)
판 컷 (C11_CUT=board): 그림 둘레를 따라 오린 천 조각 + 홈질 땀 테 (테라코타), 올 풀린 가장자리
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    from style_tapestry import WOOL
except Exception:   # 같은 폴더가 sys.path 에 없을 때
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from style_tapestry import WOOL

NAMES = list(WOOL)
IDX = {n: i for i, n in enumerate(NAMES)}


def _hex(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


KEYS = np.array([_hex(WOOL[n][0]) for n in NAMES], float)
OUTS = np.array([_hex(WOOL[n][1]) for n in NAMES], float) / 255
KIND = np.array([{'linen': 0, 'laid': 1, 'stem': 2}[WOOL[n][2]] for n in NAMES])
LINEN = IDX['LINEN']


# ------------------------------------------------------------------ 도구
def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, int(h // cell) + 2), max(2, int(w // cell) + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    if r <= 0:
        return a
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _blurf(a, r):
    """float 그대로 흐림 (구조 텐서용): 상자 흐림 세 번 (가우스 근사)."""
    k = max(1, int(round(r * 0.9)))

    def box(x, ax):
        x = np.moveaxis(x, ax, 0)
        p = np.concatenate([np.repeat(x[:1], k + 1, 0), x, np.repeat(x[-1:], k, 0)], 0)
        c = np.cumsum(p, 0)
        y = (c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)
        return np.moveaxis(y, 0, ax)

    b = a.astype(float)
    for _ in range(3):
        b = box(box(b, 0), 1)
    return b


def _dilate(a, r):
    r = max(1, int(round(r)))
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * r + 1))).astype(float) / 255


def _erode(a, r):
    r = max(1, int(round(r)))
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(2 * r + 1))).astype(float) / 255


def _hash(a, b):
    v = np.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - np.floor(v)


def quantize(im):
    """raw RGBA -> 실 번호 (-1 = 빈 곳)."""
    a = np.asarray(im.convert('RGBA')).astype(float)
    rgb, al = a[..., :3], a[..., 3]
    d = ((rgb[..., None, :] - KEYS[None, None, :, :]) ** 2).sum(-1)
    lab = d.argmin(-1).astype(np.int16)
    lab[al < 128] = -1
    return lab


def _warp(lab, amp, cell, rnd):
    """가장자리 흔들기 (가장 가까운 화소로 다시 뽑음)."""
    H, W = lab.shape
    dx = (_noise((H, W), cell, rnd) - 0.5) * 2 * amp + (_noise((H, W), cell * 0.35, rnd) - 0.5) * amp * 0.8
    dy = (_noise((H, W), cell, rnd) - 0.5) * 2 * amp + (_noise((H, W), cell * 0.35, rnd) - 0.5) * amp * 0.8
    yy, xx = np.mgrid[0:H, 0:W]
    xs = np.clip(np.round(xx + dx), 0, W - 1).astype(int)
    ys = np.clip(np.round(yy + dy), 0, H - 1).astype(int)
    return lab[ys, xs]


def _components(mask, minpx):
    """이어진 조각들 (PIL 채우기로). 반환 [(ys, xs)]."""
    H, W = mask.shape
    im = Image.fromarray((mask * 255).astype(np.uint8))
    out = []
    while True:
        arr = np.asarray(im)
        idx = np.flatnonzero(arr == 255)
        if idx.size == 0:
            break
        y, x = divmod(int(idx[0]), W)
        ImageDraw.floodfill(im, (x, y), 7)
        arr2 = np.asarray(im)
        ys, xs = np.nonzero(arr2 == 7)
        im.paste(0, mask=Image.fromarray(((arr2 == 7) * 255).astype(np.uint8)))
        if ys.size >= minpx:
            out.append((ys, xs))
    return out


# ------------------------------------------------------------------ 자수
def embroider(lab, s, seed):
    """실 번호 지도 -> (색 HxWx3, 불투명 HxW). s = 실 굵기 (화소)."""
    H, W = lab.shape
    rnd = np.random.default_rng(seed)
    prnd = random.Random(seed)
    valid = lab >= 0
    L = np.where(valid, lab, LINEN)
    kind = np.where(valid, KIND[L], -1)
    base = OUTS[L]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    tex = np.ones((H, W))

    # --- 놓고 누르기: 조각마다 방향
    laid = kind == 1
    theta = np.zeros((H, W))
    cid = np.zeros((H, W))
    k = 0
    for li in np.unique(L[laid]):
        for ys, xs in _components((L == li) & laid, 12):
            k += 1
            n = ys.size
            th = prnd.uniform(0, math.pi)
            if n > (3 * s) ** 2:
                cy, cx = ys.mean(), xs.mean()
                c00 = ((xs - cx) ** 2).mean(); c11 = ((ys - cy) ** 2).mean(); c01 = ((xs - cx) * (ys - cy)).mean()
                ev = np.linalg.eigh(np.array([[c00, c01], [c01, c11]]))
                lam, vec = ev
                if lam[1] > lam[0] * 1.6:
                    th = math.atan2(vec[1, 1], vec[0, 1])
                else:          # 둥근 조각: 바이외처럼 거의 가로 · 세로 · 비스듬 중 하나
                    th = prnd.choice((0.0, math.pi / 2, math.pi / 4, -math.pi / 4)) + prnd.uniform(-0.15, 0.15)
            theta[ys, xs] = th
            cid[ys, xs] = k
    ct, st_ = np.cos(theta), np.sin(theta)
    u = (-xx * st_ + yy * ct) / s + cid * 0.37          # 실 가로 좌표
    v = (xx * ct + yy * st_) / s                         # 실 길이 좌표
    ti = np.floor(u)
    f = u - ti
    hb = _hash(ti, cid)
    prof = 0.70 + 0.30 * np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))
    twist = 1 + 0.07 * np.sin(2 * math.pi * (v / 1.1 + f * 0.9))
    lt = prof * twist * (0.91 + 0.15 * hb)
    # 누름 실: 실을 가로지르는 줄 (조금 물결), 주기 P
    P = 5.2
    vv = v + 0.55 * np.sin(u / 5.0 + cid) + cid * 1.7
    g = vv / P - np.floor(vv / P)
    q = (g - 0.5) * P            # 줄 가운데에서 거리 (실 굵기 단위)
    bw = 0.55
    bar = np.abs(q) < bw
    bprof = 1.10 - 0.30 * (q / bw) ** 2
    bfib = 1 + 0.07 * np.sin(2 * math.pi * u / 0.75)
    shadow = (q > bw) & (q < bw + 0.45)
    lt = np.where(bar, bprof * bfib * (0.96 + 0.06 * hb), lt)
    lt = np.where(shadow & ~bar, lt * 0.74, lt)
    # 누름 실을 묶는 작은 땀 (줄 위 몇 실마다)
    tie = bar & (np.abs(f - 0.5) < 0.35) & (np.mod(ti + np.floor(vv / P) * 2, 4) == 0) & (np.abs(q) < bw * 0.6)
    lt = np.where(tie, lt * 0.82, lt)
    tex = np.where(laid, lt, tex)

    # --- 줄기 땀: 선 방향 (구조 텐서)
    stem = (kind == 2).astype(float)
    if stem.any():
        sm = _blur(stem, s * 0.45)
        gy, gx = np.gradient(sm)
        jxx = _blurf(gx * gx, s * 1.3); jyy = _blurf(gy * gy, s * 1.3); jxy = _blurf(gx * gy, s * 1.3)
        tn = 0.5 * np.arctan2(2 * jxy, jxx - jyy)      # 법선
        tt = tn + math.pi / 2
        t = (xx * np.cos(tt) + yy * np.sin(tt)) / s
        nn = (xx * np.cos(tn) + yy * np.sin(tn)) / s
        qq = (t + nn * 1.35) / 1.7
        fi = np.floor(qq)
        ff = qq - fi
        sp = 0.66 + 0.34 * np.sqrt(np.clip(1 - (2 * ff - 1) ** 2, 0, 1))
        sp *= 0.92 + 0.14 * _hash(fi, np.round(nn / 3))
        sp *= 1 + 0.06 * np.sin(2 * math.pi * (t * 1.6 - nn * 0.8))
        # 선 가장자리는 둥글게 어둡게
        core = _blur(stem, s * 0.6)
        sp *= 0.80 + 0.20 * np.clip(core * 1.6, 0, 1)
        tex = np.where(kind == 2, sp, tex)

    # --- 아마 천
    p = max(2.2, s * 0.42)
    wx = np.abs(2 * (xx / p - np.floor(xx / p)) - 1)
    wy = np.abs(2 * (yy / p - np.floor(yy / p)) - 1)
    chk = np.mod(np.floor(xx / p) + np.floor(yy / p), 2)
    weave = 1 - 0.07 * np.where(chk > 0, wx, wy) ** 2
    rows = _hash(np.floor(yy / p), 3.1)
    cols = _hash(np.floor(xx / p), 7.7)
    weave *= 1 + (rows - 0.5) * 0.06 + (cols - 0.5) * 0.045
    slub = (_noise((H, W), s * 6, rnd) - 0.5) * 0.05
    weave *= 1 + slub
    lin = kind == 0
    tex = np.where(lin | ~valid, weave, tex)

    # --- 실이 도드라짐: 천 위에 실 그늘 (오른쪽 아래)
    wool = ((kind == 1) | (kind == 2)).astype(float)
    sh = np.zeros_like(wool)
    o = max(1, int(round(s * 0.35)))
    sh[o:, o:] = wool[:-o, :-o]
    sh = _blur(sh, s * 0.35) * (1 - wool)
    tex = tex * (1 - 0.32 * sh)
    # 실 조각 가장자리 살짝 어둡게 (실이 천 속으로 들어감)
    rim = np.clip(wool - _erode(wool, max(1, s * 0.3)), 0, 1)
    tex = tex * (1 - 0.10 * rim)

    col = base * tex[..., None]
    # 오래된 양모: 아주 옅은 얼룩 · 바램
    stain = (_noise((H, W), s * 25, rnd) - 0.5)
    col = col * (1 + stain[..., None] * np.array([0.05, 0.04, 0.02]))
    fuzz = (_noise((H, W), 1.3, rnd) - 0.5) * 0.06
    col = col * (1 + fuzz[..., None] * wool[..., None])
    return np.clip(col, 0, 1)


# ------------------------------------------------------------------ 띠 (카드 컷)
def _border(d, x0, x1, y0, h, s, rnd, flip=False):
    """바이외 위아래 띠: 줄기 땀 두 줄 사이에 비스듬한 막대 (색 돌림) + 칸마다 잎 가지."""
    lw = max(2, int(s * 1.6))
    sn, = [IDX['S_NAVY']]
    d.rectangle((x0, y0, x1, y0 + lw), fill=sn)
    d.rectangle((x0, y0 + h - lw, x1, y0 + h), fill=sn)
    cols = [IDX[c] for c in ('TERRA', 'OCHRE', 'OLIVE', 'BLUE', 'SAGE', 'TEAL')]
    step = h * 1.9
    bw = s * 2.6
    lean = h * 0.55 * (-1 if flip else 1)
    x = x0 + rnd.uniform(0, step * 0.5)
    k = rnd.randrange(6)
    while x < x1 + step:
        yt, yb = y0 + lw, y0 + h - lw
        pts = [(x - lean / 2, yt), (x - lean / 2 + bw, yt), (x + lean / 2 + bw, yb), (x + lean / 2, yb)]
        d.polygon([(max(x0, min(x1, px)), py) for px, py in pts], fill=sn)
        inner = [(x - lean / 2 + s * 0.6, yt), (x - lean / 2 + bw - s * 0.6, yt),
                 (x + lean / 2 + bw - s * 0.6, yb), (x + lean / 2 + s * 0.6, yb)]
        d.polygon([(max(x0, min(x1, px)), py) for px, py in inner], fill=cols[k % 6])
        # 칸 가운데 잎 가지 (줄기 + 잎 둘)
        cx = x + bw / 2 + step / 2
        if x0 + s * 3 < cx < x1 - s * 3:
            cy = y0 + h / 2
            hh = (h - 2 * lw) * 0.36
            d.line((cx, cy + hh, cx, cy - hh), fill=IDX['S_OLIVE'], width=max(1, int(s * 1.1)))
            lc = cols[(k + 2) % 6]
            for sx in (-1, 1):
                ex, ey = cx + sx * hh * 0.75, cy - hh * 0.15
                d.ellipse((ex - hh * 0.45, ey - hh * 0.28, ex + hh * 0.45, ey + hh * 0.28), fill=IDX['S_NAVY'])
                ins = min(s * 0.6, hh * 0.12)
                d.ellipse((ex - hh * 0.45 + ins, ey - hh * 0.28 + ins, ex + hh * 0.45 - ins,
                           ey + hh * 0.28 - ins), fill=lc)
        x += step
        k += 1


def _card(im):
    lab0 = quantize(im)
    H, W = lab0.shape
    Lm = max(W, H)
    s = Lm * 0.0105     # 카드는 그림이 커서 실을 굵게 (256 에서 실 결이 보이게)
    seed = W * 7 + H
    rnd = random.Random(seed)
    nrnd = np.random.default_rng(seed)
    ys, xs = np.nonzero(lab0 >= 0)
    fx0, fx1, fy0, fy1 = xs.min(), xs.max(), ys.min(), ys.max()
    padx = Lm * 0.07
    bh = Lm * 0.085
    gap_t, gap_b = Lm * 0.035, Lm * 0.012
    fray = Lm * 0.03
    pw = (fx1 - fx0) + 2 * padx
    ph = bh + gap_t + (fy1 - fy0) + gap_b + bh
    m = int(Lm * 0.05)
    W2, H2 = int(pw + 2 * fray + 2 * m), int(ph + 2 * m)
    px0, py0 = m + fray, m
    px1, py1 = px0 + pw, py0 + ph
    # 라벨 캔버스
    canvas = Image.new('I', (W2, H2), -1)
    d = ImageDraw.Draw(canvas)
    d.rectangle((px0, py0, px1, py1), fill=LINEN)
    _border(d, px0, px1, py0, bh, s, rnd)
    _border(d, px0, px1, py1 - bh, bh, s, rnd, flip=True)
    lab = np.asarray(canvas).astype(np.int16).copy()
    ox = int(px0 + padx - fx0)
    oy = int(py0 + bh + gap_t - fy0)
    sub = lab[oy:oy + H, ox:ox + W]
    sub[lab0 >= 0] = lab0[lab0 >= 0]
    # 천 양옆: 올 풀린 끝 (씨실 몇 가닥이 삐져나옴)
    yy = np.arange(H2)
    for side in (0, 1):
        edge = px0 if side == 0 else px1
        jit = (_noise((H2, 1), max(3, s * 2), nrnd)[:, 0] - 0.5) * fray * 0.5
        for y in range(int(py0), int(py1)):
            e = edge + jit[y]
            if side == 0:
                lab[y, int(px0):int(max(px0, e))] = -1
            else:
                lab[y, int(min(px1, e)):int(px1) + 1] = -1
        # 삐져나온 실
        y = py0 + bh * 1.1
        while y < py1 - bh * 1.1:
            ln = rnd.uniform(0.3, 1.0) * fray
            th = max(1, int(s * 0.45))
            yi = int(y)
            if side == 0:
                xa = int(edge + jit[yi] - ln); xb = int(edge + jit[yi]) + 1
            else:
                xa = int(edge + jit[yi]); xb = int(edge + jit[yi] + ln)
            lab[yi:yi + th, max(0, xa):min(W2, xb)] = LINEN
            y += rnd.uniform(0.6, 1.8) * s
    lab = _warp(lab, s * 0.35, s * 3, nrnd)
    col = embroider(lab, s, seed)
    al = (lab >= 0).astype(float)
    al = _blur(al, 0.6)
    # 천 그늘 (카드 위에 놓인 천 조각)
    shd = np.zeros_like(al)
    o = int(Lm * 0.008)
    shd[o:, o:] = al[:-o, :-o]
    shd = _blur(shd, Lm * 0.008) * 0.35
    out = np.zeros((H2, W2, 4))
    out[..., :3] = col * al[..., None]
    out[..., 3] = al + shd * (1 - al)
    out[..., :3] = np.where(out[..., 3:4] > 1e-4, out[..., :3] / np.maximum(out[..., 3:4], 1e-4), 0)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------ 판 컷
HALO = 0.034     # 천 조각 둘레 (긴 변 비율)


def _board(im):
    lab0 = quantize(im)
    H, W = lab0.shape
    Lm = max(W, H)
    s = Lm * 0.0085
    seed = W * 7 + H
    nrnd = np.random.default_rng(seed)
    m = int(Lm * 0.09)
    W3, H3 = W + 2 * m, H + 2 * m
    lab = np.full((H3, W3), -1, np.int16)
    lab[m:m + H, m:m + W] = lab0
    fig = (lab >= 0).astype(float)
    # 오린 천 조각: 넓히고 흔들고 막힌 틈은 메움
    r = Lm * HALO
    smv = _blur(_dilate(fig, r), r * 0.7)
    wob = _noise((H3, W3), max(5, int(Lm * 0.02)), nrnd) - 0.5
    wob2 = _noise((H3, W3), max(12, int(Lm * 0.06)), nrnd) - 0.5
    patch = (np.clip((smv - 0.45 + wob * 0.16 + wob2 * 0.22) / 0.05, 0, 1) > 0.5)
    pm = Image.fromarray((patch * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(pm, (0, 0), 128)
    patch = np.maximum(patch.astype(float), (np.asarray(pm) == 0).astype(float))
    patch = np.maximum(patch, fig)
    # 홈질 땀 테: 가장자리 안쪽 한 줄, 끊어진 땀
    e1 = _erode(patch, s * 1.6)
    e2 = _erode(patch, s * 3.0)
    band = np.clip(e1 - e2, 0, 1) * (1 - _dilate(fig, s * 1.0))
    sm = _blur(band, s * 0.8)
    gy, gx = np.gradient(sm)
    jxx = _blurf(gx * gx, s * 2); jyy = _blurf(gy * gy, s * 2); jxy = _blurf(gx * gy, s * 2)
    tn = 0.5 * np.arctan2(2 * jxy, jxx - jyy)
    tt = tn + math.pi / 2
    yy, xx = np.mgrid[0:H3, 0:W3].astype(float)
    t = (xx * np.cos(tt) + yy * np.sin(tt)) / (s * 4.2)
    dash = (t - np.floor(t)) < 0.62
    lab = np.where((lab < 0) & (patch > 0.5), LINEN, lab).astype(np.int16)
    lab = np.where((band > 0.5) & dash & (lab == LINEN), IDX['S_TERRA'], lab).astype(np.int16)
    # 올 풀린 가장자리: 바깥으로 짧은 실 몇 가닥 (가장자리 흔들기로)
    lab = _warp(lab, s * 0.45, s * 2.5, nrnd)
    col = embroider(lab, s, seed)
    al = (lab >= 0).astype(float)
    # 가장자리 보풀: 바깥 한 겹을 반투명 잔털로
    fz = np.clip(_dilate(al, s * 0.5) - al, 0, 1) * (_noise((H3, W3), 1.2, nrnd) > 0.55)
    col = np.where(fz[..., None] > 0, OUTS[LINEN] * 0.92, col)
    al = np.maximum(al, fz * 0.6)
    al = _blur(al, 0.5)
    out = np.zeros((H3, W3, 4))
    out[..., :3] = col
    out[..., 3] = al
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    return _card(im)
