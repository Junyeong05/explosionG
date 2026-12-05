"""persian 후처리: 필사본 한 장.

카드 컷
1. 금박: 금빛 화소 (하늘 · 장식) 에 금박 조각 결 (네모 조각마다 살짝 다른 밝기 · 이음매) + 잔 반짝임
2. 안료 결: 아주 옅은 종이 낟알
3. 여백 종이: 그림 칸 (색 줄 테 포함) 을 둘러싼 물들인 종이 (옅은 청록 회색) 에 금가루 (자르 아프샨),
   종이 끝 가는 선 · 살짝 바랜 가장자리. 무기가 테를 뚫고 나온 자리도 여백 위에 그대로 얹힘

판 컷 (C11_CUT=board): 그림만, 둘레를 금박 테가 따라가고 그 밖에 먹 가는 선 + 청금석 빛살 (샴사 메달리온의 '티그')
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GOLDS = [np.array([201, 157, 66], float), np.array([210, 168, 69], float), np.array([201, 154, 60], float)]
MARGIN = np.array([204, 214, 204], float) / 255     # 물들인 종이 (옅은 청록 회색)
LEAF = np.array([214, 170, 76], float) / 255
INK = np.array([42, 26, 18], float) / 255
LAPIS = np.array([29, 58, 138], float) / 255


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _dilate(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * int(r) + 1))).astype(float) / 255


def _goldmask(rgb):
    """금빛 화소 (하늘 금박 · 장식 금 · 놋쇠)."""
    c = rgb * 255
    d = np.min([np.sqrt(((c - g) ** 2).sum(-1)) for g in GOLDS], axis=0)
    return np.clip((26 - d) / 10, 0, 1)


def _leaf(shape, Lm, rnd):
    """금박 결: 네모 조각 (조각마다 밝기 다름) + 이음매 + 잔 낟알 + 결 줄."""
    H, W = shape
    cs = max(8, int(Lm * 0.055))
    ny, nx = H // cs + 2, W // cs + 2
    ox, oy = rnd.integers(0, cs), rnd.integers(0, cs)
    tiles = rnd.normal(0, 1, (ny, nx))
    yy, xx = np.mgrid[0:H, 0:W]
    ty, tx = (yy + oy) // cs, (xx + ox) // cs
    t = tiles[ty, tx] * 0.045
    seam = ((((yy + oy) % cs) < 1) | (((xx + ox) % cs) < 1)).astype(float)
    seam = _blur(seam * (rnd.random((H, W)) > 0.35), 0.6)
    grain = (_noise((H, W), 2, rnd) - 0.5) * 0.06
    streak = (_noise((H, W), max(6, int(Lm * 0.03)), rnd) - 0.5) * 0.10
    return 1 + t + grain + streak - seam * 0.10


def _texture(rgb, al, Lm, rnd):
    H, W = al.shape
    gm = _goldmask(rgb) * (al > 0.5)
    lf = _leaf((H, W), Lm, rnd)
    rgb = rgb * (1 - gm[..., None]) + np.clip(rgb * lf[..., None], 0, 1) * gm[..., None]
    # 반짝임: 금 위 드문 밝은 점
    sp = (rnd.random((H, W)) > 0.9965).astype(float) * gm
    sp = _blur(sp, 0.8) * 2.2
    rgb = rgb + (1 - rgb) * np.clip(sp, 0, 0.7)[..., None]
    # 종이 낟알 (전부 아주 옅게)
    g = (_noise((H, W), 2, rnd) - 0.5) * 0.035 + (_noise((H, W), max(6, W // 50), rnd) - 0.5) * 0.04
    return np.clip(rgb * (1 + g[..., None]), 0, 1)


def _flecks(H, W, region, Lm, rnd, prnd, dens=1.0):
    """금가루: 들쭉날쭉한 작은 금박 부스러기."""
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    area = region.sum()
    n = int(area / (Lm * Lm) * 900 * dens)
    ys, xs = np.nonzero(region > 0.5)
    if len(xs) == 0:
        return np.zeros((H, W))
    idx = rnd.integers(0, len(xs), n)
    for i in idx:
        cx, cy = xs[i], ys[i]
        big = prnd.random() < 0.12
        r = Lm * (prnd.uniform(0.004, 0.009) if big else prnd.uniform(0.0015, 0.0035))
        k = prnd.randint(4, 6)
        a0 = prnd.random() * 6.28
        pts = [(cx + math.cos(a0 + 6.28 * j / k) * r * prnd.uniform(0.5, 1.3),
                cy + math.sin(a0 + 6.28 * j / k) * r * prnd.uniform(0.5, 1.3)) for j in range(k)]
        d.polygon(pts, fill=255)
    return np.asarray(im).astype(float) / 255


def _halo_spikes(halo, Lm, prnd, L, Ls, spacing, width):
    """테 바깥 둘레를 따라 바깥으로 뻗는 가는 빛살 (가늘어지는 세모)."""
    H, W = halo.shape
    sm = _blur(halo, max(2.0, Lm * 0.006))
    gy, gx = np.gradient(sm)
    edge = (halo > 0.5) & (_dilate((halo <= 0.5).astype(float), 1) > 0.5)
    ys, xs = np.nonzero(edge)
    order = list(range(len(xs)))
    prnd.shuffle(order)
    cell = spacing
    grid = {}
    pick = []
    for i in order:
        x, y = xs[i], ys[i]
        gxk, gyk = int(x // cell), int(y // cell)
        ok = True
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                for (px, py) in grid.get((gxk + ddx, gyk + ddy), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < spacing * spacing:
                        ok = False; break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault((gxk, gyk), []).append((x, y))
            pick.append((x, y))
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for k, (x, y) in enumerate(pick):
        nx, ny = -gx[y, x], -gy[y, x]
        n = math.hypot(nx, ny)
        if n < 1e-6:
            continue
        nx, ny = nx / n, ny / n
        ln = L if (int(x * 0.37 + y * 0.53) % 2 == 0) else Ls
        bx, by = x - nx * 1.0, y - ny * 1.0
        tx, ty = x + nx * ln, y + ny * ln
        d.polygon([(bx - ny * width, by + nx * width), (tx, ty), (bx + ny * width, by - nx * width)], fill=255)
    return np.asarray(im).astype(float) / 255


def _board(im):
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    prnd = random.Random(W * 13 + H)
    Lm = max(W, H)
    m = int(Lm * 0.10)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    fc = _texture(fc, fa, Lm, rnd)
    # 금박 테: 그림을 넓혀 매끈하게, 둘러싸인 틈은 메움
    hard = (fa > 0.5).astype(float)
    r = Lm * 0.019
    sm = _blur(_dilate(hard, r), r * 0.7)
    halo = (sm > 0.42)
    hm = Image.fromarray((halo * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(hm, (0, 0), 128)
    halo = np.maximum(halo.astype(float), (np.asarray(hm) == 0).astype(float))
    halo = _blur(halo, 0.8)
    lf = _leaf((H3, W3), Lm, rnd)
    gold = np.clip(LEAF[None, None, :] * lf[..., None], 0, 1)
    # 먹 가는 선 (테 바깥 끝) + 청금석 빛살
    hb = (halo > 0.5).astype(float)
    rim = np.clip(_blur(_dilate(hb, max(1, Lm * 0.0035)), 0.7) - hb, 0, 1)
    sp = _halo_spikes(hb, Lm, prnd, L=Lm * 0.040, Ls=Lm * 0.024, spacing=Lm * 0.016, width=max(1.2, Lm * 0.0042))
    sp = _blur(sp, 0.5) * (1 - hb)
    out = np.zeros((H3, W3, 4))
    out[..., :3] = LAPIS[None, None, :]
    out[..., 3] = sp
    out[..., :3] = out[..., :3] * (1 - rim[..., None]) + INK[None, None, :] * rim[..., None]
    out[..., 3] = np.maximum(out[..., 3], rim)
    out[..., :3] = out[..., :3] * (1 - halo[..., None]) + gold * halo[..., None]
    out[..., 3] = np.maximum(out[..., 3], halo)
    # 그림과 금박 사이 먹 한 줄 (그림 윤곽이 금 위에서 서도록)
    inner = np.clip(_blur(_dilate(hard, max(1, Lm * 0.002)), 0.6) - hard, 0, 1) * halo
    out[..., :3] = out[..., :3] * (1 - 0.7 * inner[..., None]) + INK[None, None, :] * 0.7 * inner[..., None]
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    prnd = random.Random(W * 13 + H * 7)
    Lm = max(W, H)
    # 그림 칸 (색 줄 테 포함) = 불투명한 큰 네모: 행 · 열마다 칠해진 비율로 찾음
    al = a[..., 3]
    rows = (al > 0.5).mean(1)
    cols = (al > 0.5).mean(0)
    rr = np.nonzero(rows > 0.6)[0]
    cc = np.nonzero(cols > 0.6)[0]
    y0, y1 = (rr.min(), rr.max()) if len(rr) else (0, H - 1)
    x0, x1 = (cc.min(), cc.max()) if len(cc) else (0, W - 1)
    mg = int(Lm * 0.06)
    # 여백: 그림 칸 둘레 + 뚫고 나온 것까지 감싸게
    ys, xs = np.nonzero(al > 0.3)
    px0, px1 = min(x0 - mg, xs.min() - mg // 2), max(x1 + mg, xs.max() + mg // 2)
    py0, py1 = min(y0 - mg, ys.min() - mg // 2), max(y1 + mg, ys.max() + mg // 2)
    off_x, off_y = -px0, -py0
    W3, H3 = px1 - px0 + 1, py1 - py0 + 1
    fa = np.zeros((H3, W3)); fc = np.zeros((H3, W3, 3))
    sx0, sy0 = max(0, px0), max(0, py0)
    sx1, sy1 = min(W, px1 + 1), min(H, py1 + 1)
    fa[sy0 + off_y:sy1 + off_y, sx0 + off_x:sx1 + off_x] = al[sy0:sy1, sx0:sx1]
    fc[sy0 + off_y:sy1 + off_y, sx0 + off_x:sx1 + off_x] = a[sy0:sy1, sx0:sx1, :3]
    fc = _texture(fc, fa, Lm, rnd)
    # 종이
    lo = _noise((H3, W3), max(10, W3 // 6), rnd) - 0.5
    sp = _noise((H3, W3), 2, rnd) - 0.5
    fib = _noise((H3, W3), max(3, W3 // 120), rnd) - 0.5
    paper = np.clip(MARGIN[None, None, :] * (1 + lo[..., None] * 0.06 + sp[..., None] * 0.035 + fib[..., None] * 0.03),
                    0, 1)
    # 가장자리 살짝 바램 (누렇게)
    yy, xx = np.mgrid[0:H3, 0:W3]
    de = np.minimum(np.minimum(xx, W3 - 1 - xx), np.minimum(yy, H3 - 1 - yy)) / (Lm * 0.05)
    age = np.clip(1 - de, 0, 1) ** 2 * 0.25
    paper = paper * (1 - age[..., None]) + np.array([0.80, 0.72, 0.55])[None, None, :] * age[..., None]
    # 금가루 (그림 칸 밖 여백에만)
    region = np.ones((H3, W3))
    region[off_y + y0:off_y + y1 + 1, off_x + x0:off_x + x1 + 1] = 0
    fl = _flecks(H3, W3, region, Lm, rnd, prnd, dens=1.0)
    lf = _leaf((H3, W3), Lm, rnd)
    paper = paper * (1 - fl[..., None]) + np.clip(LEAF[None, None, :] * lf[..., None] * 1.02, 0, 1) * fl[..., None]
    # 종이 끝 가는 금 선 한 줄 (안쪽으로 조금)
    ins = int(Lm * 0.018)
    edge = np.zeros((H3, W3))
    t = max(1, int(Lm * 0.0025))
    edge[ins:ins + t, ins:W3 - ins] = 1; edge[H3 - ins - t:H3 - ins, ins:W3 - ins] = 1
    edge[ins:H3 - ins, ins:ins + t] = 1; edge[ins:H3 - ins, W3 - ins - t:W3 - ins] = 1
    edge = _blur(edge, 0.5)
    paper = paper * (1 - edge[..., None]) + LEAF[None, None, :] * edge[..., None]
    out = np.zeros((H3, W3, 4))
    out[..., :3] = paper
    out[..., 3] = 1.0
    # 종이 끝 먹 선 (아주 가늘게)
    bd = np.zeros((H3, W3)); bd[0, :] = bd[-1, :] = 1; bd[:, 0] = bd[:, -1] = 1
    bd = _blur(_dilate(bd, 1), 0.5)
    out[..., :3] = out[..., :3] * (1 - 0.45 * bd[..., None])
    # 그림 얹기
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
