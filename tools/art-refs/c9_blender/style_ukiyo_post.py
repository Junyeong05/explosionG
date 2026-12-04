"""ukiyo v2 후처리: 색판 렌더 + 먹판 패스 -> 화지 한 장에 찍은 니시키에.

1) 먹판: Freestyle 패스 (style_ukiyo.after_finish 가 따로 쓴 파일) + 색판에서 먹(SUMI) 색인 가는 획을 떼어 합침.
   살짝 흔들고 (손으로 판 칼선), 흐림 + 잔 잡음 문턱으로 '날카롭지만 고르지 않은' 가장자리
2) 색판: 먹 밑은 주변 색으로 메우고, 물감을 바래게 (종이 쪽으로 · 채도 조금 뺌), 바렌 얼룩 · 판목 결,
   종이 섬유가 물감 속에 비침, 가장자리는 섬유 따라 조금 번짐, 먹판과 어긋나게 찍음 (판 맞춤 틀어짐)
3) 화지: 사각 (가장자리 조금 들쭉날쭉) 또는 부채 (우치와에). 색 바랜 미색 · 섬유 · 얼룩 · 가장자리 바램
4) 바탕 판: 이치몬지 보카시 (위에서 내려오는 쪽빛) · 하늘 물빠짐 · 달 (안 찍은 종이 원) · 가라즈리 (민 무늬 누름)
5) 제목 칸 (세로 단자쿠 + 작은 칸) · 서명 + 붉은 도장 · 검인 (極)
설정은 PNG 메타데이터 'Note' (style_ukiyo.CFG).

이 파일은 Blender 안에서도 무늬 타일 (PATTERNS) 때문에 읽히므로 위에서는 numpy 만 쓴다 (PIL 은 함수 안에서).
"""
import json, math, os
import numpy as np

SUMI = np.array([28, 25, 21], np.float32) / 255
PAPER = np.array([233, 222, 196], np.float32) / 255


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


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
    from PIL import Image
    h, w = shape
    cx, cy = max(2.0, cell * sx), max(2.0, cell)
    gw, gh = int(w / cx) + 3, int(h / cy) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray(g, 'F').resize((int(gw * cx), int(gh * cy)), Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w]


def fbm(shape, cell, rng, oct=4, sx=1.0):
    acc = np.zeros(shape, np.float32); amp = 1.0; tot = 0.0
    for _ in range(oct):
        acc += vnoise(shape, cell, rng, sx) * amp
        tot += amp; amp *= 0.5; cell = max(2, cell / 2)
    return acc / tot


def warp(a, dx, dy):
    H, W = a.shape[:2]
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    xs = np.clip(X + dx, 0, W - 1.001); ys = np.clip(Y + dy, 0, H - 1.001)
    x0 = xs.astype(np.int32); y0 = ys.astype(np.int32); fx = xs - x0; fy = ys - y0
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
            + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def shift(a, dx, dy):
    out = np.zeros_like(a)
    H, W = a.shape[:2]
    xs0, xd0 = (0, dx) if dx >= 0 else (-dx, 0)
    ys0, yd0 = (0, dy) if dy >= 0 else (-dy, 0)
    w, h = W - abs(dx), H - abs(dy)
    out[yd0:yd0 + h, xd0:xd0 + w] = a[ys0:ys0 + h, xs0:xs0 + w]
    return out


# ------------------------------------------------------------------ 무늬 타일 (Blender 쪽 style_ukiyo 도 씀)
def _grid(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return (x + 0.5) / n, (y + 0.5) / n


def _stack(X, Y):
    best = np.full(X.shape, -1e9, np.float32); dist = np.zeros_like(X)
    for j in range(-2, 5):
        cy = j * 0.5
        for i in range(-2, 3):
            cx = i * 2.0 + (1.0 if j % 2 else 0.0)
            d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
            take = (d < 1.0) & (cy > best)
            best = np.where(take, cy, best); dist = np.where(take, d, dist)
    return best, dist


def pat_seigaiha(n, rings=4, line=0.24):
    x, y = _grid(n)
    best, dist = _stack(x * 2.0, y * 1.0)
    f = (dist * rings) % 1.0
    return ((f > 1 - line) | (dist > 0.96)).astype(np.float32)


def _seg(px, py, ax, ay, bx, by, w):
    vx, vy = bx - ax, by - ay
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy), 0, 1)
    return np.hypot(px - ax - t * vx, py - ay - t * vy) < w


def pat_asanoha(n, line=0.03):
    """삼잎: 정삼각 격자의 변 + 꼭짓점에서 무게중심으로. 타일 1 x sqrt3."""
    x, y = _grid(n)
    s3 = math.sqrt(3)
    X, Y = x * 1.0, y * s3
    m = np.zeros_like(X, dtype=bool)
    h = s3 / 2
    for row in range(-1, 3):
        off = 0.5 if row % 2 else 0.0
        by0 = row * h
        for i in range(-2, 3):
            bx0 = i + off
            for (a, b, c) in (((bx0, by0), (bx0 + 1, by0), (bx0 + 0.5, by0 + h)),
                              ((bx0 + 0.5, by0 + h), (bx0 + 1.5, by0 + h), (bx0 + 1, by0))):
                gx, gy = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
                for p, q in ((a, b), (b, c), (c, a)):
                    m |= _seg(X, Y, p[0], p[1], q[0], q[1], line)
                for p in (a, b, c):
                    m |= _seg(X, Y, p[0], p[1], gx, gy, line * 0.75)
    return m.astype(np.float32)


# ------------------------------------------------------------------ 화지 모양
def ground_mask(H, W, box, shape, rng, k):
    """box = (x0, y0, x1, y1). 사각: 가장자리 조금 흔들림 + 둥근 모서리 살짝. 부채: 우치와 모양."""
    x0, y0, x1, y1 = box
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
    if shape == 'fan':
        u = (X - cx) / hw; v = (Y - cy) / hh
        # 위는 넓고 둥글게, 아래로 갈수록 좁아짐 (손잡이 쪽)
        narrow = 1.0 - 0.16 * np.clip(v, 0, 1) ** 1.5
        uu = u / narrow
        pw = np.where(v < 0, 2.3, 2.0)
        d = (np.abs(uu) ** pw + np.abs(v) ** pw) ** (1 / pw)
        sd = (d - 1.0) * min(hw, hh)           # 대략 화소 거리
    else:
        r = 5 * k
        qx = np.abs(X - cx) - (hw - r); qy = np.abs(Y - cy) - (hh - r)
        sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    edge = (fbm((H, W), 40 * k, rng, 3) - 0.5) * 5 * k + (fbm((H, W), 4 * k, rng, 2) - 0.5) * 2.2 * k
    m = np.clip(0.5 - (sd + edge) / 1.2, 0, 1)
    return m, sd


def paper(H, W, rng, k, sd):
    """바랜 화지: 얼룩 · 섬유 · 가장자리 바램 · 작은 녹 얼룩."""
    from PIL import Image, ImageDraw
    mott = fbm((H, W), 120 * k, rng, 4)
    fine = fbm((H, W), 3 * k, rng, 2)
    tone = 1 + (mott - 0.5) * 0.07 + (fine - 0.5) * 0.035
    # 닥 섬유: 가늘고 긴 굽은 실 (밝고 어두운)
    fl = Image.new('L', (W, H), 128); d = ImageDraw.Draw(fl)
    n = int(W * H / (2600 * k * k))
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.uniform(0, math.pi * 2); L = rng.uniform(10, 46) * k; c = rng.uniform(-0.06, 0.06)
        pts = []
        for i in range(8):
            pts.append((x, y)); a += c * rng.uniform(0.5, 1.5); x += math.cos(a) * L / 8; y += math.sin(a) * L / 8
        d.line(pts, fill=int(128 + rng.choice([-1, 1]) * rng.uniform(18, 40)), width=max(1, int(round(0.9 * k))))
    fib = (np.asarray(fl, np.float32) - 128) / 128
    fib = blur(fib, 0.5 * k)
    tone = tone + fib * 0.09
    # 가장자리 바램 (안쪽으로 조금 누렇고 어둡게)
    age = sstep(-sd, 0, 28 * k)
    tone = tone - (1 - age) * 0.07
    col = PAPER[None, None, :] * tone[..., None]
    col = col * (1 - (1 - age)[..., None] * 0.0) + (1 - age)[..., None] * np.array([-0.01, -0.02, -0.05], np.float32)
    # 녹 얼룩 (foxing) 몇 점
    fox = np.zeros((H, W), np.float32)
    for _ in range(int(rng.integers(3, 7))):
        fx, fy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 7) * k
        Y, X = np.ogrid[0:H, 0:W]
        fox = np.maximum(fox, np.exp(-((X - fx) ** 2 + (Y - fy) ** 2) / (2 * r * r)) * rng.uniform(0.15, 0.35))
    col = col * (1 - fox[..., None]) + np.array([0.62, 0.48, 0.3], np.float32) * fox[..., None]
    return np.clip(col, 0, 1), fib, fine


# ------------------------------------------------------------------ 글씨 칸 · 도장
_FONTS = ('C:/Windows/Fonts/simsun.ttc', 'C:/Windows/Fonts/msmincho.ttc', 'C:/Windows/Fonts/batang.ttc')


def _font(sz):
    from PIL import ImageFont
    for fp in _FONTS:
        try:
            return ImageFont.truetype(fp, max(4, int(sz)))
        except Exception:
            pass
    return None


def _vtext(draw, x, y, w, h, txt, fill, scale=0.86):
    f = _font(min(w * scale, h / max(1, len(txt)) * 0.95))
    if f is None:
        return
    gh = h / len(txt)
    for i, ch in enumerate(txt):
        draw.text((x + w / 2, y + gh * (i + 0.5)), ch, font=f, fill=fill, anchor='mm')


# ------------------------------------------------------------------ 본체
def post(im):
    from PIL import Image, ImageDraw
    try:
        cfg = json.loads(im.info.get('Note') or im.info.get('note') or '{}')
        if 'cfg' in cfg:
            with open(cfg['cfg'], encoding='utf-8') as f:
                cfg = json.load(f)
    except Exception as e:
        print('ukiyo post: no cfg', e)
        cfg = {}
    rng = np.random.default_rng(cfg.get('seed', 5))
    a = np.asarray(im.convert('RGBA'), np.float32) / 255
    h0, w0 = a.shape[:2]
    L0 = max(h0, w0)
    k = L0 / 1024.0
    rgb, A = a[..., :3], a[..., 3]
    # --- 먹판 패스
    Kl = np.zeros((h0, w0), np.float32)
    lp = cfg.get('lines')
    if lp and os.path.exists(lp):
        li = np.asarray(Image.open(lp).convert('RGBA'), np.float32) / 255
        if li.shape[:2] == (h0, w0):
            Kl = li[..., 3]
    # 색판의 먹색 (털 결 · 주름 · 수염)
    d = np.sqrt(((rgb - SUMI) ** 2).sum(-1)) * 255
    Kc = np.clip((70 - d) / 40, 0, 1) * A
    K = np.maximum(Kl, Kc)
    if os.environ.get('C11_CUT') == 'board':
        return _board(rgb, A, K, cfg, rng, k)
    # --- 화지 상자: 그림 상자 + 여백 (긴 변 비율), 비율 맞춤
    ys, xs = np.nonzero((A > 0.05) | (K > 0.2))
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    S = max(bx1 - bx0, by1 - by0)
    ml, mt, mr, mb = cfg.get('margin', (0.06, 0.06, 0.06, 0.06))
    gx0, gy0, gx1, gy1 = bx0 - ml * S, by0 - mt * S, bx1 + mr * S, by1 + mb * S
    asp = cfg.get('aspect')
    if asp:
        gw, gh = gx1 - gx0, gy1 - gy0
        if gw / gh < asp:
            e = (gh * asp - gw) / 2; gx0 -= e; gx1 += e
        else:
            e = (gw / asp - gh) / 2; gy0 -= e; gy1 += e
    pad = int(0.03 * S)
    ox = int(max(0, -(gx0 - pad))); oy = int(max(0, -(gy0 - pad)))
    W = int(max(w0 + ox, gx1 + ox + pad)); H = int(max(h0 + oy, gy1 + oy + pad))
    gbox = (gx0 + ox, gy0 + oy, gx1 + ox, gy1 + oy)

    def P(x, fill=0.0):
        sh = (H, W) + x.shape[2:]
        o = np.full(sh, fill, np.float32); o[oy:oy + h0, ox:ox + w0] = x; return o
    rgb, A, K = P(rgb), P(A), P(K)
    G, sd = ground_mask(H, W, gbox, cfg.get('shape', 'rect'), rng, k)
    gx0, gy0, gx1, gy1 = gbox
    gw, gh = gx1 - gx0, gy1 - gy0
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    U = (X - gx0) / gw; V = (Y - gy0) / gh

    # --- 색판: 먹 밑 메우기
    known = (A > 0.6) & (K < 0.25)
    col = rgb.copy(); kk = known.astype(np.float32)
    for r in (2, 4, 8, 16, 32):
        num = np.stack([blur(col[..., c] * kk, r * 0.5) for c in range(3)], -1)
        den = blur(kk, r * 0.5)
        ok = (den > 0.02) & (kk < 0.5)
        col[ok] = num[ok] / den[ok, None]
        kk = np.where(ok, 1.0, kk)
    # 물감 바램: 종이 쪽으로 조금 · 채도 조금 뺌
    fade = cfg.get('fade', 0.1)
    lum = (col * np.array([0.3, 0.59, 0.11], np.float32)).sum(-1, keepdims=True)
    col = col * (1 - 0.12) + lum * 0.12
    col = col * (1 - fade) + PAPER * fade
    # 색판 알파: 실루엣 + 섬유 따라 조금 번짐
    fibn = fbm((H, W), 2.5 * k, rng, 2)
    Ab = np.clip(blur(A, 1.0 * k) * 1.15 + (fibn - 0.5) * 0.35, 0, 1)
    Ab = sstep(Ab, 0.35, 0.65)

    # --- 바탕 종이
    pap, fib, fine = paper(H, W, rng, k, sd)
    out = pap.copy()
    grain_y = (V + (fbm((H, W), 60 * k, rng, 2) - 0.5) * 0.04)
    woodg = np.sin(grain_y * gh / (5.5 * k) * 2 * math.pi + np.sin(U * 9.0) * 1.3)
    woodg = sstep(woodg, 0.8, 0.97) * sstep(fbm((H, W), 45 * k, rng, 3), 0.35, 0.7)   # 판목 결: 군데군데 가는 줄

    def press(base, colr, dens):
        """종이 위에 물감 한 판: 섬유가 비치고 결이 남게."""
        dens = np.clip(dens, 0, 1)
        texf = (1 + fib * 0.6 + (fine - 0.5) * 0.08)[..., None]
        c = np.clip(colr * texf, 0, 1)
        return base * (1 - dens[..., None]) + c * dens[..., None]

    # 하늘 물빠짐 · 이치몬지 보카시 (띠: v0 에서 a0 -> v1 에서 a1)
    moon = cfg.get('moon')
    mdisc = np.zeros((H, W), np.float32)
    if moon:
        mcx, mcy, mr = moon[:3]
        dd = np.hypot((U - mcx) * gw, (V - mcy) * gh) / (mr * gw)
        mdisc = sstep(1.0 - dd, -0.01, 0.012)
        mhalo = sstep(1.35 - dd, 0, 0.35) * (1 - mdisc)
    for band in cfg.get('sky', []):
        c = hexc(band[0]); v0, v1, a0, a1 = band[1:5]
        t = np.clip((V - v0) / (v1 - v0), 0, 1)
        t = t * t * (3 - 2 * t)
        dens = (a0 + (a1 - a0) * t) * ((V >= min(v0, v1) - 0.02) | (len(band) > 5)).astype(np.float32)
        dens = dens * (0.94 + 0.1 * (fbm((H, W), 70 * k, rng, 3) - 0.5)) * (1 - 0.07 * woodg)
        if moon:
            dens = dens * (1 - mdisc) * (1 - 0.45 * mhalo)
        out = press(out, c, dens * G)
    if moon:
        out = press(out, hexc(moon[3] if len(moon) > 3 else '#efe2b4'), mdisc * 0.55 * G)
    # 바탕 무늬판 (삼잎 등): ('asanoha', 색, 칸 크기 (화지 폭 비율), 진하기)
    gp = cfg.get('ground_pat')
    if gp:
        kind, gc, cellf, gamt = gp
        tile = {'asanoha': pat_asanoha, 'seigaiha': pat_seigaiha}[kind](256)
        cell = cellf * gw
        ry = 1.732 if kind == 'asanoha' else 0.5
        ty = ((Y - gy0) / (cell * ry) * 256).astype(np.int64) % 256
        tx = ((X - gx0) / cell * 256).astype(np.int64) % 256
        pm = blur(tile[ty, tx], 0.6 * k)
        out = press(out, hexc(gc), pm * gamt * G * (0.9 + 0.1 * fine) * (1 - 0.1 * woodg))
    # 가라즈리 (민 무늬 누름): 그림 밖 종이에만, 아주 옅게
    emb = cfg.get('emboss')
    if emb:
        cell = emb[1] * gw
        tile = pat_seigaiha(256)
        ty = ((Y - gy0) / (cell * 0.5) * 256).astype(np.int64) % 256
        tx = ((X - gx0) / cell * 256).astype(np.int64) % 256
        hgt = blur(tile[ty, tx], 1.2 * k)
        sh = hgt - shift(hgt, int(round(1.6 * k)), int(round(1.6 * k)))
        msk = G * (1 - blur(A, 3 * k))
        out = np.clip(out + (sh * emb[0] * msk)[..., None] * np.array([1, 0.97, 0.9], np.float32), 0, 1)

    # --- 제목 칸 · 서명 (색판 + 먹판 마스크에 그려 같은 찍기 처리를 받게)
    cpaint = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dcp = ImageDraw.Draw(cpaint)
    kpaint = Image.new('L', (W, H), 0); dkp = ImageDraw.Draw(kpaint)
    redp = Image.new('L', (W, H), 0); drp = ImageDraw.Draw(redp)
    m_in = 0.035 * min(gw, gh)
    lw = max(2, int(2.6 * k))
    t = cfg.get('title')
    if t:
        tw, th = t.get('w', 0.085) * gw, t.get('h', 0.34) * gh
        if t.get('pos', 'tr')[1] == 'r':
            tx0 = gx1 - m_in - tw
        else:
            tx0 = gx0 + m_in
        ty0 = gy0 + m_in if t.get('pos', 'tr')[0] == 't' else gy1 - m_in - th
        tx0 += t.get('dx', 0) * gw; ty0 += t.get('dy', 0) * gh
        fill = tuple(int(v * 255) for v in hexc(t.get('col', '#e2c56c'))) + (255,)
        dcp.rectangle((tx0, ty0, tx0 + tw, ty0 + th), fill=fill)
        dkp.rectangle((tx0, ty0, tx0 + tw, ty0 + th), outline=255, width=lw)
        dkp.rectangle((tx0 + lw * 1.8, ty0 + lw * 1.8, tx0 + tw - lw * 1.8, ty0 + th - lw * 1.8), outline=255,
                      width=max(1, lw // 2))
        _vtext(dkp, tx0 + lw * 2, ty0 + lw * 3, tw - lw * 4, th - lw * 6, t.get('text', '連鎖爆發'), 255)
        sub = t.get('sub')
        if sub:
            sw_, sh_ = tw * 0.95, tw * 0.95 * len(sub) * 0.92 + lw * 4
            sx0 = tx0 - sw_ - m_in * 0.35 if t.get('pos', 'tr')[1] == 'r' else tx0 + tw + m_in * 0.35
            sy0 = ty0
            sf = tuple(int(v * 255) for v in hexc(t.get('subcol', '#c9d6c8'))) + (255,)
            dcp.rectangle((sx0, sy0, sx0 + sw_, sy0 + sh_), fill=sf)
            dkp.rectangle((sx0, sy0, sx0 + sw_, sy0 + sh_), outline=255, width=max(1, lw - 1))
            _vtext(dkp, sx0 + lw * 2, sy0 + lw * 2, sw_ - lw * 4, sh_ - lw * 4, sub, 255)
    sg = cfg.get('sign')
    if sg:
        txt = sg.get('text', '爆斎画')
        sw_ = 0.042 * gw; sh_ = sw_ * len(txt) * 0.95
        sx0 = gx0 + m_in * 1.2 if sg.get('pos', 'bl')[1] == 'l' else gx1 - m_in * 1.2 - sw_
        sy0 = gy1 - m_in - sh_ - sw_ * 1.1 if sg.get('pos', 'bl')[0] == 'b' else gy0 + m_in
        sx0 += sg.get('dx', 0) * gw; sy0 += sg.get('dy', 0) * gh
        _vtext(dkp, sx0, sy0, sw_, sh_, txt, 255, 0.95)
        # 붉은 도장 (서명 아래)
        ss = sw_ * 0.95
        drp.rounded_rectangle((sx0, sy0 + sh_ + sw_ * 0.15, sx0 + ss, sy0 + sh_ + sw_ * 0.15 + ss * 1.25),
                              radius=ss * 0.35, fill=255)
        if sg.get('kiwame', True):
            kr = sw_ * 0.5
            kx = sx0 + sw_ * 0.5 + (sw_ * 1.6 if sg.get('pos', 'bl')[1] == 'l' else -sw_ * 1.6)
            ky = sy0 + sh_ + sw_ * 0.2 + ss * 0.6
            dkp.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), outline=255, width=max(1, lw // 2))
            f = _font(kr * 1.3)
            if f is not None:
                dkp.text((kx, ky), '極', font=f, fill=255, anchor='mm')
    cpa = np.asarray(cpaint, np.float32) / 255
    kpa = blur(np.asarray(kpaint, np.float32) / 255, 0.4 * k)
    rpa = np.asarray(redp, np.float32) / 255

    # --- 색판 찍기 (먹판과 어긋나게 · 조금 흔들어)
    L = max(H, W)
    sx, sy = cfg.get('shift', (0.0025, 0.002))
    dxp, dyp = int(round(sx * L)), int(round(sy * L))
    wx = (fbm((H, W), 90 * k, rng, 2) - 0.5) * 3 * k
    wy = (fbm((H, W), 90 * k, rng, 2) - 0.5) * 3 * k
    colS = shift(warp(col, wx, wy), dxp, dyp)
    AbS = shift(warp(Ab, wx, wy), dxp, dyp)
    mott = 0.9 + 0.1 * fbm((H, W), 50 * k, rng, 3)
    dens = AbS * mott * (1 - 0.08 * woodg) * G
    out = press(out, colS, dens)
    # 제목 칸 색
    cpS = shift(cpa, dxp, dyp)
    out = press(out, cpS[..., :3], cpS[..., 3] * 0.92 * mott)
    # 붉은 도장
    out = press(out, hexc('#b83a2c'), rpa * (0.85 + 0.15 * fine) * (1 - 0.4 * sstep(fib, 0.3, 0.5)))

    # --- 먹판 찍기: 칼로 판 선 (흔들림 + 날카롭고 고르지 않은 가장자리)
    Kall = np.maximum(K, kpa)
    kx = (fbm((H, W), 26 * k, rng, 2) - 0.5) * 2.4 * k
    ky = (fbm((H, W), 26 * k, rng, 2) - 0.5) * 2.4 * k
    Kw = warp(Kall, kx, ky)
    nib = fbm((H, W), 2.2 * k, rng, 2)
    tk = blur(Kw, 0.5 * k) * 1.2 + (nib - 0.5) * 0.14
    Kc = sstep(tk, 0.34, 0.5)
    inkd = Kc * (0.9 + 0.1 * fine) * (1 - 0.35 * sstep(fib, 0.35, 0.6))
    ink = SUMI * (1 + (fine[..., None] - 0.5) * 0.25)
    out = press(out, ink, inkd * np.maximum(G, 0.0))

    # 알파 = 화지 (그림은 화지 안)
    alpha = np.clip(G, 0, 1)
    res = np.dstack([np.clip(out, 0, 1), alpha[..., None]])
    return Image.fromarray((res * 255 + 0.5).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------ 판 컷 (C11_CUT=board)
def _board(rgb, A, K, cfg, rng, k):
    """판 위 받침 · 유닛용: 화지 · 하늘 · 제목 칸 · 도장 없이 색판 + 먹판만.
    어두운 판에서 떠 보이게 하는 건 판화 고유의 '보카시' 하나: 대상 둘레에 그 무기 빛깔
    (cfg['halo'] = (색, 세기)) 을 물 묻힌 판목으로 문질러 찍은 듯 두세 단으로 번져 사라지게.
    일정한 굵기의 테가 아니라, 대상에서 멀어질수록 단마다 옅어지고 판목 결 · 바렌 얼룩이 남는다."""
    from PIL import Image
    h0, w0 = A.shape
    L0 = max(h0, w0)
    pad = int(0.08 * L0)
    H, W = h0 + 2 * pad, w0 + 2 * pad

    def P(x):
        sh = (H, W) + x.shape[2:]
        o = np.zeros(sh, np.float32); o[pad:pad + h0, pad:pad + w0] = x; return o
    rgb, A, K = P(rgb), P(A), P(K)
    # 색판: 먹 밑 메우기 + 바램
    known = (A > 0.6) & (K < 0.25)
    col = rgb.copy(); kk = known.astype(np.float32)
    for r in (2, 4, 8, 16, 32):
        num = np.stack([blur(col[..., c] * kk, r * 0.5) for c in range(3)], -1)
        den = blur(kk, r * 0.5)
        ok = (den > 0.02) & (kk < 0.5)
        col[ok] = num[ok] / den[ok, None]
        kk = np.where(ok, 1.0, kk)
    fade = cfg.get('fade', 0.1) * 0.6
    lum = (col * np.array([0.3, 0.59, 0.11], np.float32)).sum(-1, keepdims=True)
    col = col * 0.9 + lum * 0.1
    col = col * (1 - fade) + PAPER * fade
    fibn = fbm((H, W), 2.5 * k, rng, 2)
    Ab = np.clip(blur(A, 1.0 * k) * 1.15 + (fibn - 0.5) * 0.35, 0, 1)
    Ab = sstep(Ab, 0.35, 0.65)
    fine = fbm((H, W), 3 * k, rng, 2)
    # 판목 결 (가로로 흐르는 가는 줄) · 바렌 얼룩
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    gy = Y / (5.5 * k) + (fbm((H, W), 60 * k, rng, 2) - 0.5) * 6
    woodg = sstep(np.sin(gy * 2 * math.pi + np.sin(X / (80 * k)) * 1.3), 0.8, 0.97) * \
        sstep(fbm((H, W), 45 * k, rng, 3), 0.35, 0.7)
    mott = 0.9 + 0.1 * fbm((H, W), 50 * k, rng, 3)
    # --- 보카시 둘레
    hc, hs = cfg.get('halo', ('#e9dec4', 0.8))
    hcol = hexc(hc)
    sil = np.maximum(A, K)
    reach = cfg.get('halo_r', 1.0)
    h1 = blur(sil, 7 * k * reach)
    h2 = blur(sil, 18 * k * reach)
    wob = fbm((H, W), 40 * k, rng, 3)
    hv = np.maximum(h1 * 1.6, h2 * 1.25) + (wob - 0.5) * 0.25
    # 두세 단 (판을 겹쳐 찍은 보카시): 단 경계는 조금 부드럽게
    steps = sstep(hv, 0.1, 0.16) * 0.38 + sstep(hv, 0.32, 0.38) * 0.32 + sstep(hv, 0.6, 0.66) * 0.3
    halo = steps * hs * (0.92 + 0.08 * fine) * (1 - 0.12 * woodg)
    # 합치기 (위에 찍을수록 덮음)
    out = np.zeros((H, W, 3), np.float32)
    al = np.zeros((H, W), np.float32)

    def lay(c, d):
        nonlocal out, al
        d = np.clip(d, 0, 1)
        na = al + d * (1 - al)
        out = (out * (al * (1 - d))[..., None] + c * d[..., None]) / np.maximum(na, 1e-5)[..., None]
        al = na
    texf = (1 + (fine - 0.5) * 0.1)[..., None]
    lay(np.clip(hcol * texf, 0, 1), halo)
    sx, sy = cfg.get('shift', (0.0025, 0.002))
    Lw = max(H, W)
    dxp, dyp = int(round(sx * Lw * 0.6)), int(round(sy * Lw * 0.6))
    wx = (fbm((H, W), 90 * k, rng, 2) - 0.5) * 3 * k
    wy = (fbm((H, W), 90 * k, rng, 2) - 0.5) * 3 * k
    colS = shift(warp(col, wx, wy), dxp, dyp)
    AbS = shift(warp(Ab, wx, wy), dxp, dyp)
    lay(np.clip(colS * texf, 0, 1), AbS * mott * (1 - 0.08 * woodg))
    # 먹판
    kx = (fbm((H, W), 26 * k, rng, 2) - 0.5) * 2.4 * k
    ky = (fbm((H, W), 26 * k, rng, 2) - 0.5) * 2.4 * k
    Kw = warp(K, kx, ky)
    nib = fbm((H, W), 2.2 * k, rng, 2)
    tk = blur(Kw, 0.5 * k) * 1.2 + (nib - 0.5) * 0.14
    Kc = sstep(tk, 0.34, 0.5)
    ink = SUMI * (1 + (fine[..., None] - 0.5) * 0.25)
    lay(ink, Kc * (0.92 + 0.08 * fine))
    res = np.dstack([np.clip(out, 0, 1), al[..., None]])
    return Image.fromarray((res * 255 + 0.5).astype(np.uint8), 'RGBA')
