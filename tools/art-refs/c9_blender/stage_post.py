"""시스템 파이썬: raw 렌더 -> stage/ PNG (적: 자르고 3% 여백 · 긴 변 128/256, 바닥: 그을음 · 윗 HUD 가라앉힘 · 밝기 맞춤)
+ 대조표 _sheet.png (지금 격자 · mid · full 세 판을 실제 크기로, DPR 2).

  py -3 -I stage_post.py --raw DIR --out DIR [--sheet PATH]
"""
import os, sys, math, argparse, random, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
WEAPONS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'docs', 'design', 'concept-art', 'c9', 'blender'))
KINDS = {  # 반지름 (논리), 게임 색, 모양
    'normal': (11, '#ff4d6d', 'square'), 'explosive': (12, '#ff9a3c', 'octagon'), 'rusher': (9, '#ffe14d', 'triangle'),
    'armored': (13, '#4d7cff', 'square'), 'shielded': (12, '#3cf0e0', 'diamond'),
    'splitter': (14, '#b05cff', 'hexagon'), 'splitling': (7, '#d49cff', 'triangle'), 'boss': (30, '#a8243c', 'octagon'),
}
TARGET = (0x1a, 0x1d, 0x25)

def trim(im, pad=0.03, size=128):
    a = im.split()[3].point(lambda v: 255 if v > 8 else 0)
    im = im.crop(a.getbbox())
    w, h = im.size
    p = int(round(max(w, h) * pad))
    out = Image.new('RGBA', (w + 2 * p, h + 2 * p), (0, 0, 0, 0))
    out.paste(im, (p, p))
    s = size / max(out.size)
    return out.resize((max(1, round(out.size[0] * s)), max(1, round(out.size[1] * s))), Image.LANCZOS)

# ---------------------------------------------------------------- 바닥 다듬기
def value_noise(h, w, cell, seed):
    rng = np.random.default_rng(seed)
    gh, gw = h // cell + 3, w // cell + 3
    g = rng.random((gh, gw))
    ys = np.arange(h) / cell; xs = np.arange(w) / cell
    y0 = ys.astype(int); x0 = xs.astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def scorch(arr, spots, seed=3):
    """그을음: 노이즈로 흔든 둥근 자국을 두 단으로 끊어 곱함 (돌 이음은 그대로 비침)."""
    h, w = arr.shape[:2]
    nz = value_noise(h, w, 18, seed) * 0.6 + value_noise(h, w, 7, seed + 1) * 0.4
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mul = np.ones((h, w), np.float32)
    for (x, y, r, k) in spots:
        d = np.sqrt((xx - x) ** 2 + ((yy - y) * 1.1) ** 2) / r
        d = d + (nz - 0.5) * 0.7
        m = np.where(d < 0.55, 1 - 0.30 * k, np.where(d < 1.0, 1 - 0.16 * k, 1.0))
        # 바깥으로 튄 줄 (폭발 방사)
        mul = np.minimum(mul, m)
    arr[..., :3] *= mul[..., None]
    return arr

def grade(path_in, path_out, spots):
    im = Image.open(path_in).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    if spots:
        a = scorch(a, spots)
    h = a.shape[0]
    # 윗 HUD (140 px) 가라앉히기: 0.80 -> 1.0 (140~220)
    y = np.arange(h, dtype=np.float32)
    k = np.clip((y - 140) / 80, 0, 1)
    k = 0.80 + 0.20 * (k * k * (3 - 2 * k))
    a *= k[:, None, None]
    # 땅 평균을 #1a1d25 에 맞춤 (밝기만, 색 비는 렌더 그대로)
    g = a[140:1100]
    lum = lambda c: 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    tl = 0.2126 * TARGET[0] + 0.7152 * TARGET[1] + 0.0722 * TARGET[2]
    gain = tl / lum(g).mean()
    a *= gain
    a = np.clip(a, 0, 255)
    Image.fromarray(a.round().astype(np.uint8), 'RGB').save(path_out)
    return gain

def stats(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    out = {}
    for name, (y0, y1) in (('hud', (0, 140)), ('ground', (140, 1100)), ('wall', (1100, 1140)), ('deck', (1140, 1280))):
        s = a[y0:y1].reshape(-1, 3)
        mx = s.max(1); mn = s.min(1)
        L = (mx + mn) / 2
        sat = np.where(mx - mn > 1e-6, (mx - mn) / np.maximum(1e-6, 1 - np.abs(2 * L - 1)), 0)
        mean = s.mean(0)
        out[name] = dict(mean='#%02x%02x%02x' % tuple((mean * 255).round().astype(int)), Lmean=L.mean(),
                         Lp2=np.percentile(L, 2), Lp98=np.percentile(L, 98), Lmax=L.max(),
                         sat98=np.percentile(sat * (L > 0.06), 98))
    return out

# ---------------------------------------------------------------- 대조표
def font(sz):
    for f in ('malgun.ttf', 'arial.ttf'):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            pass
    return ImageFont.load_default()

def shape_pts(shape, r):
    if shape == 'square':
        s = r * 0.85
        return [(-s, -s), (s, -s), (s, s), (-s, s)]
    if shape == 'triangle':
        return [(0, r), (-r * 0.92, -r * 0.7), (r * 0.92, -r * 0.7)]
    n, rot = {'octagon': (8, math.pi / 8), 'diamond': (4, -math.pi / 2), 'hexagon': (6, 0)}[shape]
    return [(math.cos(rot + 2 * math.pi * i / n) * r, math.sin(rot + 2 * math.pi * i / n) * r) for i in range(n)]

def shade_hex(hx, k):
    c = [int(hx[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(int(v * k) for v in c)

def now_bg():
    S = 4
    im = Image.new('RGBA', (720 * S // 2, 1280 * S // 2), (0x1a, 0x1d, 0x25, 255))
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(0, 361, 30):
        d.line((x * 2 * S // 2, 0, x * 2 * S // 2, 560 * S), fill=(255, 255, 255, 9), width=S // 2 * 1 or 1)
    for y in range(0, 561, 30):
        d.line((0, y * S, 360 * S, y * S), fill=(255, 255, 255, 9), width=2)
    im.alpha_composite(ov)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 560 * S, 360 * S, 640 * S), fill=(0x12, 0x14, 0x1a, 255))
    return im.resize((720, 1280), Image.LANCZOS)

def flat_enemy(kind):
    r, col, shape = KINDS[kind]
    S = 8
    R = r * 2 * S
    im = Image.new('RGBA', (int(R * 2 + 8 * S), int(R * 2 + 8 * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = im.size[0] / 2
    pts = [(c + x * 2 * S, c + y * 2 * S) for x, y in shape_pts(shape, r)]
    cc = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
    edge = shade_hex(col, 0.38)
    d.polygon(pts, fill=cc + (235,), outline=edge + (255,), width=int((3.4 if kind == 'armored' else 2) * 2 * S))
    if kind == 'explosive':
        d.ellipse((c - r * 0.32 * 2 * S, c - r * 0.32 * 2 * S, c + r * 0.32 * 2 * S, c + r * 0.32 * 2 * S),
                  fill=edge + (255,))
    if kind == 'boss':
        d2 = [(c + x * 2 * S, c + y * 2 * S) for x, y in shape_pts('diamond', r * 0.55)]
        d.polygon(d2, outline=edge + (255,), width=2 * 2 * S)
    if kind == 'shielded':
        d.ellipse((c - (r + 3) * 2 * S, c - (r + 3) * 2 * S, c + (r + 3) * 2 * S, c + (r + 3) * 2 * S),
                  outline=(160, 250, 245, 150), width=2 * S)
    return im.resize((im.size[0] // S, im.size[1] // S), Image.LANCZOS)

def sprite_at(im, kind):
    r = KINDS[kind][0]
    px = r * 2 * 2
    s = px / max(im.size)
    return im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)

def paste_c(dst, im, cx, cy):
    dst.alpha_composite(im, (int(round(cx - im.size[0] / 2)), int(round(cy - im.size[1] / 2))))

def pedestal(wim, d=56):
    S = 4
    c = Image.new('RGBA', (d * S, d * S), (0, 0, 0, 0))
    g = ImageDraw.Draw(c)
    g.ellipse((0, 0, d * S - 1, d * S - 1), fill=(201, 165, 74, 255))
    g.ellipse((4 * S, 4 * S, (d - 4) * S - 1, (d - 4) * S - 1), fill=(38, 42, 54, 255))
    c = c.resize((d, d), Image.LANCZOS)
    if wim is not None:
        s = (d - 10) / max(wim.size)
        w2 = wim.resize((round(wim.size[0] * s), round(wim.size[1] * s)), Image.LANCZOS)
        paste_c(c, w2, d / 2, d / 2)
    return c

WAVE = [  # (갈래, x, y) 논리 좌표: 한 웨이브 한 장면
    ('boss', 180, 175),
    ('normal', 60, 120), ('normal', 96, 132), ('normal', 262, 118), ('normal', 300, 140), ('explosive', 130, 110),
    ('armored', 230, 105), ('shielded', 330, 196), ('normal', 36, 214), ('splitter', 90, 238),
    ('normal', 272, 232), ('explosive', 304, 268), ('normal', 140, 286), ('normal', 168, 312),
    ('armored', 214, 296), ('shielded', 52, 318), ('normal', 250, 336), ('rusher', 110, 372),
    ('splitling', 70, 392), ('splitling', 84, 408), ('splitling', 56, 410), ('normal', 196, 378),
    ('explosive', 232, 404), ('normal', 300, 380), ('splitter', 320, 440), ('normal', 140, 444),
    ('armored', 36, 470), ('shielded', 186, 470), ('rusher', 262, 488), ('normal', 96, 516),
    ('rusher', 214, 528), ('normal', 330, 520), ('normal', 150, 538), ('explosive', 60, 548),
]

def hud(im):
    d = ImageDraw.Draw(im)
    f = font(22)
    for i in range(3):
        x = 30 + i * 30
        d.polygon([(x, 30), (x + 11, 41), (x, 52), (x - 11, 41)], fill=(255, 77, 109, 255))
    d.text((300, 28), 'Lv 7', fill=(230, 232, 240, 255), font=f)
    d.text((150, 28), 'WAVE 12', fill=(230, 232, 240, 255), font=f)
    d.rounded_rectangle((24, 84, 696, 100), radius=8, fill=(46, 40, 70, 255))
    d.rounded_rectangle((24, 84, 430, 100), radius=8, fill=(150, 90, 255, 255))

def panel(bg, sprites, label, weapons):
    im = bg.copy().convert('RGBA')
    for kind, x, y in WAVE:
        paste_c(im, sprites[kind], x * 2, y * 2)
    xs = [72, 144, 216, 288]
    for i, x in enumerate(xs):
        paste_c(im, pedestal(weapons[i] if i < len(weapons) else None), x * 2, 595 * 2)
    hud(im)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 1240, 160, 1280), fill=(0, 0, 0, 160))
    d.text((10, 1246), label, fill=(255, 255, 255, 255), font=font(24))
    return im

def kind_strip(bgs, toks, beasts, flats):
    """갈래마다: 지금 | 토큰 | 생물 을 실제 크기와 3배로, mid · full 바닥 위."""
    kinds = list(KINDS)
    cw, chh = 270, 150
    im = Image.new('RGBA', (cw * len(kinds), chh * 2 + 30), (14, 15, 20, 255))
    d = ImageDraw.Draw(im)
    f = font(18)
    for i, k in enumerate(kinds):
        x0 = i * cw
        for row, (bg, sp) in enumerate(((bgs['mid'], toks), (bgs['full'], beasts))):
            y0 = 30 + row * chh
            tile = bg.crop((300, 500, 300 + cw, 500 + chh)).convert('RGBA')
            a = flats[k] if row == 0 else None
            real = sprite_at(sp[k], k)
            big = real.resize((real.size[0] * 3, real.size[1] * 3), Image.NEAREST)
            if big.size[1] > chh - 8:
                s = (chh - 8) / big.size[1]
                big = big.resize((round(big.size[0] * s), round(big.size[1] * s)), Image.NEAREST)
            if a is not None:
                paste_c(tile, a, 34, chh / 2)
            paste_c(tile, real, 90, chh / 2)
            paste_c(tile, big, 195, chh / 2)
            im.alpha_composite(tile, (x0, y0))
        d.text((x0 + 8, 5), k, fill=(220, 224, 232, 255), font=f)
    return im

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sheet')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    toks, beasts = {}, {}
    for k in KINDS:
        for pre, dst in (('tok_', toks), ('beast_', beasts)):
            p = os.path.join(a.raw, pre + k + '.png')
            if not os.path.exists(p):
                print('missing', p); continue
            im = trim(Image.open(p).convert('RGBA'), size=256 if k == 'boss' else 128)
            im.save(os.path.join(a.out, pre + k + '.png'))
            dst[k] = im
            print(f'{pre + k:18s} {im.size[0]}x{im.size[1]}  aspect {im.size[0] / im.size[1]:.2f}')
    rnd = random.Random(5)
    spots_full = [(70, 330, 46, 1.0), (640, 560, 58, 1.0), (420, 860, 40, 0.8), (110, 980, 52, 0.9),
                  (600, 260, 36, 0.7), (300, 470, 30, 0.6)]
    spots_mid = []
    for name, spots in (('bg_mid', spots_mid), ('bg_full', spots_full)):
        p = os.path.join(a.raw, name + '.png')
        if os.path.exists(p):
            gain = grade(p, os.path.join(a.out, name + '.png'), spots)
            st = stats(os.path.join(a.out, name + '.png'))
            print(name, 'gain %.3f' % gain)
            for z, s in st.items():
                print('   %-6s mean %s  L %.3f  p2 %.3f  p98 %.3f  max %.3f  sat98 %.2f' %
                      (z, s['mean'], s['Lmean'], s['Lp2'], s['Lp98'], s['Lmax'], s['sat98']))
    if a.sheet:
        bgs = {'now': now_bg(), 'mid': Image.open(os.path.join(a.out, 'bg_mid.png')).convert('RGBA'),
               'full': Image.open(os.path.join(a.out, 'bg_full.png')).convert('RGBA')}
        flats = {k: flat_enemy(k) for k in KINDS}
        weapons = []
        for w in ('arm_robot', 'arm_minigun', 'arm_su_crab', 'arm_rocket'):
            p = os.path.join(WEAPONS, w + '.png')
            weapons.append(Image.open(p).convert('RGBA') if os.path.exists(p) else None)
        P = [panel(bgs['now'], flats, 'now', weapons),
             panel(bgs['mid'], {k: sprite_at(v, k) for k, v in toks.items()}, 'mid', weapons),
             panel(bgs['full'], {k: sprite_at(v, k) for k, v in beasts.items()}, 'full', weapons)]
        strip = kind_strip(bgs, toks, beasts, flats)
        gap = 16
        Wd = max(720 * 3 + gap * 2, strip.size[0])
        sh = Image.new('RGBA', (Wd, 1280 + gap + strip.size[1]), (8, 9, 12, 255))
        for i, p in enumerate(P):
            sh.alpha_composite(p, (i * (720 + gap), 0))
        sh.alpha_composite(strip, (0, 1280 + gap))
        sh.convert('RGB').save(a.sheet)
        print('sheet', a.sheet, sh.size)

if __name__ == '__main__':
    main()
