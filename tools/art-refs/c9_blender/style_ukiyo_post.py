"""ukiyo 후처리: 목판으로 찍은 듯하게.

1) 먹판 / 색판 나누기: 먹(SUMI) 가까운 화소 = 먹판, 나머지 = 색판
2) 색판 어긋남: 색판을 오른쪽 아래로 조금 밀어 찍음 -> 한쪽은 종이가 드러나고 한쪽은 선 밖으로 색이 샘
   (안쪽 바탕은 종이색: 어긋난 틈에 종이가 보이게)
3) 판목 결 (가로 나뭇결 줄무늬) · 바렌 얼룩 (큰 얼룩) · 종이 섬유 (가는 섬유) 를 색판에 곱함
4) 먹판은 그대로 위에 (가장자리에 약간의 거침)
스티커 테 없음: 알파는 실루엣 그대로.
"""
import numpy as np
from PIL import Image, ImageFilter

SUMI = np.array((27, 23, 18), np.float32)
PAPER = np.array((239, 228, 200), np.float32)
SHIFT = 0.0045         # 색판 어긋남 / 긴 변
RNG = np.random.default_rng(7)

def _noise(h, w, scale, rng, octaves=3):
    out = np.zeros((h, w), np.float32)
    amp = 1.0; tot = 0.0
    for o in range(octaves):
        s = max(2, int(max(h, w) / scale * (2 ** o)))
        small = rng.random((max(2, int(h * s / max(h, w))) + 1, s + 1)).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255 * amp
        tot += amp; amp *= 0.5
    return out / tot

def _box(a, r):
    """numpy 상자 흐림 (가로 · 세로 누적합)."""
    def one(x, ax):
        p = np.pad(x, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode='edge')
        c = np.cumsum(p, axis=ax, dtype=np.float64)
        n = x.shape[ax]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
        lo = np.take(c, np.arange(0, n), axis=ax)
        return ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return one(one(a.astype(np.float32), 0), 1)

def _fill_holes(rgb, known, it=6):
    """먹판 밑 색판 메우기: 주변 색으로 번지게."""
    rgb = rgb.copy(); k = known.astype(np.float32)
    for r in (2, 4, 8, 16, 32)[:it]:
        num = np.stack([_box(rgb[..., c] * k, r) for c in range(3)], -1)
        den = _box(k, r)
        ok = (den > 0.02) & (k < 0.5)
        rgb[ok] = num[ok] / den[ok, None]
        k = np.where(ok, 1.0, k)
    return rgb

def post(im):
    a = np.asarray(im.convert('RGBA'), np.float32)
    h, w = a.shape[:2]
    rgb, al = a[..., :3], a[..., 3] / 255.0
    L = max(w, h)
    # 1) 먹판
    d = np.sqrt(((rgb - SUMI) ** 2).sum(-1))
    ink = (d < 48) & (al > 0.3)
    inkf = np.clip((70 - d) / 30, 0, 1) * al
    # 2) 색판 (먹 밑은 주변 색으로)
    col = _fill_holes(rgb, (~ink) & (al > 0.5))
    # 판목 결 · 바렌 얼룩 · 섬유
    yy = np.arange(h, dtype=np.float32)[:, None]
    xx = np.arange(w, dtype=np.float32)[None, :]
    warp = _noise(h, w, L / 3, RNG, 2) * 40
    grain = np.sin((yy + warp) / L * 2 * np.pi * 38) * 0.5 + 0.5
    grain = (grain > 0.9).astype(np.float32) * 0.03
    baren = (_noise(h, w, L / 6, RNG, 3) - 0.5) * 0.14
    fib = (_noise(h, w, L / 140, RNG, 1) - 0.5) * 0.08
    mul = 1.0 - grain + baren + fib
    col = np.clip(col * mul[..., None], 0, 255)
    # 어긋남: 색판을 dx, dy 밀기
    s = max(2, int(round(L * SHIFT)))
    sh = np.zeros_like(col); sa = np.zeros_like(al)
    sh[s:, s:] = col[:-s, :-s]
    colmask = ((al > 0.5) & ~ink).astype(np.float32)
    colmask = np.asarray(Image.fromarray(colmask * 255).convert('L').filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    colmask = np.minimum(colmask, al)  # 먹판 안 메운 데까지 색 (실루엣 안)
    full = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)), np.float32) / 255
    sa[s:, s:] = full[:-s, :-s]
    # 바탕 종이 (원래 실루엣 안) -> 밀린 색판 -> 먹판
    out = np.zeros((h, w, 4), np.float32)
    paper = PAPER * (1 + fib[..., None] * 0.6)
    base_a = al
    out[..., :3] = paper
    out[..., 3] = base_a
    ca = sa * 0.97
    out[..., :3] = out[..., :3] * (1 - ca[..., None]) + sh * ca[..., None]
    out[..., 3] = np.maximum(out[..., 3], ca)
    # 먹판: 거친 가장자리 (잡음 문턱)
    rough = _noise(h, w, L / 90, RNG, 1)
    ik = np.clip(inkf * (0.85 + rough * 0.3), 0, 1)
    sumi = SUMI * (1 + (rough[..., None] - 0.5) * 0.25)
    out[..., :3] = out[..., :3] * (1 - ik[..., None]) + sumi * ik[..., None]
    out[..., 3] = np.maximum(out[..., 3], ik)
    out[..., 3] *= 255
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    return _cartouche(res) if CARTOUCHE else res

CARTOUCHE = True

def _cartouche(im):
    """판화 제목 칸 (노란 세로 칸 + 먹 글씨 획) + 붉은 낙관: 그림 안 빈 구석이 있을 때만."""
    from PIL import ImageDraw
    a = np.asarray(im.split()[3], np.float32) / 255
    bb = im.split()[3].point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bb:
        return im
    x0, y0, x1, y1 = bb
    Lb = max(x1 - x0, y1 - y0)
    cw, ch = int(Lb * 0.075), int(Lb * 0.2)
    m = int(Lb * 0.012)
    best = None
    for cx, cy in ((x0 + m, y0 + m), (x1 - m - cw, y0 + m), (x0 + m, y1 - m - ch), (x1 - m - cw, y1 - m - ch)):
        g = int(Lb * 0.02)
        reg = a[max(0, cy - g):cy + ch + g, max(0, cx - g):cx + cw + g]
        sc = reg.mean() if reg.size else 1
        if best is None or sc < best[0]:
            best = (sc, cx, cy)
    if best[0] > 0.015:
        return im
    _, cx, cy = best
    S = 4
    W, H = cw * S, ch * S
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    bw = max(2, int(W * 0.09))
    d.rectangle((0, 0, W - 1, H - 1), fill=(27, 23, 18, 255))
    d.rectangle((bw, bw, W - 1 - bw, H - 1 - bw), fill=(232, 205, 112, 255))
    # 글씨: 세로 쓰기 '連鎖爆發' (이 게임 이름) 명조체
    from PIL import ImageFont
    font = None
    for fp in ('C:/Windows/Fonts/msmincho.ttc', 'C:/Windows/Fonts/yumin.ttf', 'C:/Windows/Fonts/batang.ttc'):
        try:
            font = ImageFont.truetype(fp, int((W - 2 * bw) * 0.86)); break
        except Exception:
            pass
    if font is not None:
        txt = '連鎖爆發'
        gh = (H - 2 * bw) / len(txt)
        for k, ch_ in enumerate(txt):
            d.text((W / 2, bw + gh * (k + 0.5)), ch_, font=font, fill=(27, 23, 18, 255), anchor='mm')
    c = c.resize((cw, ch), Image.LANCZOS)
    im = im.copy()
    im.alpha_composite(c, (cx, cy))
    # 낙관 (붉은 네모, 제목 칸 옆 아래)
    sz = int(Lb * 0.042)
    sl = Image.new('RGBA', (sz * S, sz * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(sl)
    d.rounded_rectangle((0, 0, sz * S - 1, sz * S - 1), radius=sz, fill=(184, 52, 38, 255))
    if font is not None:
        f2 = ImageFont.truetype(font.path, int(sz * S * 0.78))
        d.text((sz * S / 2, sz * S / 2), '爆', font=f2, fill=(240, 226, 196, 255), anchor='mm')
    sl = sl.resize((sz, sz), Image.LANCZOS)
    left = cx < (x0 + x1) / 2
    sx = cx + cw + int(Lb * 0.008) if left else cx - sz - int(Lb * 0.008)
    im.alpha_composite(sl, (sx, cy + ch - sz))
    return im
