"""c12 `natural` 후처리: Blender 값 지도 -> 손으로 채색한 박물학 동판 도판.

들어오는 통로 (style_natural 참고): R = 윤곽 덮임, G = 조각선 먹, B = 수채 물감 번호
만드는 것
- 미색 종이 위 갈색 잉크 조각선 + 윤곽 (깔끔하게, 흑연 번짐 없음)
- 옅은 수채: 물감마다 투명하게 곱함, 가장자리 고임 · 고르지 않은 얼룩 · 입자, 칠이 선을 살짝 넘거나 덜 채움 (손 채색)
- 조각선이 짙은 곳 (그늘) 에 물감 한 겹 더
카드 컷: 도판 한 장 — 종이 (얼룩 · 바랜 가장자리) · 동판 눌린 자국 (plate mark) · 그림 번호 · 학명 · 도판 번호
판 컷 (C11_CUT=board): 종이빛 오린 둘레 (표본을 오려 붙인 듯) + 가위 자국 가장자리
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WASH = ['none', 'olive', 'ochre', 'verdigris', 'sepia', 'carmine', 'slate', 'rose', 'umber', 'gamboge', 'rust',
        'bone', 'violet']
WASH_RGB = {
    'olive': (143, 152, 88), 'ochre': (206, 160, 82), 'verdigris': (95, 156, 140), 'sepia': (150, 112, 78),
    'carmine': (196, 70, 58), 'slate': (138, 158, 182), 'rose': (215, 156, 134), 'umber': (104, 78, 60),
    'gamboge': (222, 196, 112), 'rust': (204, 100, 56), 'bone': (247, 242, 228),
    'violet': (140, 120, 190)}
OPAC = {'olive': 0.7, 'ochre': 0.62, 'verdigris': 0.6, 'sepia': 0.62, 'carmine': 0.78, 'slate': 0.5, 'rose': 0.6,
        'umber': 0.6, 'gamboge': 0.6, 'rust': 0.72, 'bone': 0.75, 'violet': 0.62}
PAPER = np.array([238, 228, 203], float) / 255
INK = np.array([46, 32, 22], float) / 255
FONTS = 'C:/Windows/Fonts/'


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _blur(a, r):
    if r < 0.3:
        return a
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _blurf(a, r):
    """float 그대로 흐림 (채널 하나): 0..1 을 16비트처럼 두 번에 나눠."""
    hi = _blur(a, r)
    return hi


def _dilate(a, r):
    r = int(round(r))
    if r < 1:
        return a
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * r + 1))).astype(float) / 255


def _noise(shape, cell, rng):
    H, W = shape
    h, w = max(2, H // cell + 2), max(2, W // cell + 2)
    sm = (rng.random((h, w)) * 255).astype(np.uint8)
    im = Image.fromarray(sm).resize((w * cell, h * cell), Image.BICUBIC)
    return np.asarray(im).astype(float)[:H, :W] / 255


def _font(name, size):
    try:
        return ImageFont.truetype(FONTS + name, max(6, int(size)))
    except Exception:
        return ImageFont.load_default()


def _paper(shape, rng, Lm, age=1.0):
    H, W = shape
    lo = _noise(shape, max(8, int(Lm * 0.12)), rng) - 0.5
    md = _noise(shape, max(3, int(Lm * 0.02)), rng) - 0.5
    fi = _noise(shape, 2, rng) - 0.5
    # 섬유: 가로로 늘인 잔 결
    fib = np.asarray(Image.fromarray((rng.random((H // 6 + 2, W // 2 + 2)) * 255).astype(np.uint8)).resize(
        (W, H), Image.BILINEAR)).astype(float) / 255 - 0.5
    v = 1 + lo * 0.05 * age + md * 0.025 + fi * 0.02 + fib * 0.025
    p = PAPER[None, None, :] * v[..., None]
    # 누렇게 바랜 쪽 (아래 오른쪽 조금 더)
    p = p * (1 - np.array([0.0, 0.02, 0.06]) * (lo[..., None] + 0.5) * age)
    return np.clip(p, 0, 1)


def decode(im):
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    A = a[..., 3]
    R, G, B = lin(a[..., 0]), lin(a[..., 1]), lin(a[..., 2])
    ink = np.clip(R + G, 0, 1) * (A > 0.004)
    code = B / np.maximum(1 - R, 0.05)
    idx = np.clip(np.floor(code * len(WASH)), 0, len(WASH) - 1).astype(int)
    valid = (R < 0.75) & (A > 0.5)
    idx = np.where(valid, idx, -1)
    # 윤곽 밑 (번호를 못 읽는 곳) 은 이웃 번호로 채움
    for _ in range(12):
        if not (idx < 0).any():
            break
        m = Image.fromarray((idx + 1).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
        nb = np.asarray(m).astype(int) - 1
        idx = np.where(idx < 0, nb, idx)
    idx = np.where(idx < 0, 0, idx)
    return A, ink, idx


def colour(A, ink, idx, rng, Lm, board=False):
    """수채 + 잉크 -> (rgb, alpha). 바탕 종이는 그림 안 (A) 에만."""
    H, W = A.shape
    paper = _paper((H, W), rng, Lm, age=0.6)
    hard = (A > 0.5).astype(float)
    # 손 채색: 칠 경계를 노이즈로 살짝 흔들고 · 조금 어긋나게
    sh = (int(round(Lm * 0.0025)), int(round(Lm * 0.002)))
    wob = (_noise((H, W), max(4, int(Lm * 0.03)), rng) - 0.5)
    gran = _noise((H, W), 2, rng) - 0.5
    blot = _noise((H, W), max(6, int(Lm * 0.06)), rng) - 0.5
    shade = _blur(np.clip(ink, 0, 1), Lm * 0.008)
    col = paper.copy()
    mul = np.ones((H, W, 3))
    add_w = np.zeros((H, W))
    add_c = np.zeros((H, W, 3))
    # 젖은 칠끼리 맞닿은 곳은 번져 섞임: 물감마다 흐린 덮임을 합으로 나눠 (그림 안은 빈틈없이)
    bodyw = (A > 0.5).astype(float)
    if not board:
        bodyw = np.roll(bodyw, sh, axis=(0, 1))
    rb = Lm * 0.0055
    tot = np.full((H, W), 1e-4)
    Ms_all = {}
    for i, name in enumerate(WASH):
        M = ((idx == i) & (A > 0.5)).astype(float)
        if M.sum() < 4:
            continue
        if not board:
            M = np.roll(M, sh, axis=(0, 1))
        Ms_all[i] = _blur(M, rb)
        tot = tot + Ms_all[i]
    bodys = _blur(bodyw, Lm * 0.0025)
    # 흔들린 경계: 덜 채우거나 살짝 넘침 (손 채색)
    Ob = np.clip((bodys - 0.5 + wob * 0.35) / 0.12 + 0.5, 0, 1)
    if board:
        Ob = Ob * hard
    for i, Ms in Ms_all.items():
        name = WASH[i]
        if name == 'none':
            continue
        frac = Ms / tot
        O = Ob * frac
        # 가장자리 물감 고임 (칠 바깥 끝)
        edge = np.clip(Ms - _blur(Ms, Lm * 0.01), 0, 1) * 2.2
        op = OPAC[name] * (1.12 if board else 1.0)
        dens = np.clip(op * (1 + blot * 0.35 + gran * 0.18 + edge * 0.55 + shade * 0.45), 0, 1) * O
        c = np.array(WASH_RGB[name], float) / 255
        if name == 'bone':
            add_w = np.maximum(add_w, dens)
            add_c = add_c + c[None, None, :] * dens[..., None]
        else:
            mul = mul * (1 - dens[..., None] * (1 - c[None, None, :]))
    col = col * mul
    bw = np.clip(add_w, 0, 1)[..., None]
    col = col * (1 - bw) + np.where(bw > 0, add_c / np.maximum(add_w[..., None], 1e-4), 0) * bw
    # 잉크 (조각선 · 윤곽): 갈색 잉크, 선 안쪽 아주 살짝 번짐 없이
    k = np.clip(ink * 1.05, 0, 1)[..., None] * 0.94
    col = col * (1 - k) + INK[None, None, :] * k
    return np.clip(col, 0, 1)


def _components(A, minfrac=0.04):
    """떨어져 있는 그림 (Fig. 1 · 2 · 3) 의 테두리 상자: 큰 것부터."""
    small = Image.fromarray(((A > 0.3) * 255).astype(np.uint8))
    s = 4
    w, h = small.size
    sm = np.asarray(small.resize((max(1, w // s), max(1, h // s)), Image.BOX).filter(ImageFilter.MaxFilter(9))) > 20
    lab = np.zeros(sm.shape, int)
    boxes = []
    n = 0
    H, W = sm.shape
    for y in range(H):
        for x in range(W):
            if sm[y, x] and lab[y, x] == 0:
                n += 1
                st = [(y, x)]; lab[y, x] = n
                ys, xs = [], []
                while st:
                    cy, cx = st.pop()
                    ys.append(cy); xs.append(cx)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = cy + dy, cx + dx
                        if 0 <= yy < H and 0 <= xx < W and sm[yy, xx] and lab[yy, xx] == 0:
                            lab[yy, xx] = n; st.append((yy, xx))
                boxes.append((len(ys), min(xs) * s, min(ys) * s, (max(xs) + 1) * s, (max(ys) + 1) * s))
    boxes.sort(reverse=True)
    if not boxes:
        return []
    big = boxes[0][0]
    return [b[1:] for b in boxes if b[0] >= big * minfrac]


def _card(im, A, ink, idx, rng, Lm, note):
    H, W = A.shape
    name, plate, figs = (note.split('|') + ['', '', ''])[:3]
    col = colour(A, ink, idx, rng, Lm)
    ml, mt, mb = int(Lm * 0.11), int(Lm * 0.13), int(Lm * 0.20)
    W2, H2 = W + 2 * ml, H + mt + mb
    sheet = _paper((H2, W2), rng, Lm, age=1.0)
    # 바랜 가장자리 · 얼룩 (foxing)
    yy, xx = np.mgrid[0:H2, 0:W2]
    de = np.minimum(np.minimum(xx, W2 - 1 - xx), np.minimum(yy, H2 - 1 - yy)) / (Lm * 0.05)
    tone = np.clip(1 - de, 0, 1) ** 1.6
    sheet = sheet * (1 - tone[..., None] * np.array([0.04, 0.09, 0.18]))
    fox = np.zeros((H2, W2))
    fx = Image.new('L', (W2, H2), 0)
    d = ImageDraw.Draw(fx)
    for _ in range(int(rng.integers(5, 10))):
        cx, cy = rng.uniform(0, W2), rng.uniform(0, H2)
        r = Lm * rng.uniform(0.003, 0.012)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(rng.uniform(40, 110)))
    fox = _blur(np.asarray(fx).astype(float) / 255, Lm * 0.003)
    sheet = sheet * (1 - fox[..., None] * np.array([0.12, 0.3, 0.5]))
    # 그림 얹기 (그림 안 종이는 같은 결이라 이어 보이게: 알파로 섞음)
    out = sheet.copy()
    out[mt:mt + H, ml:ml + W] = out[mt:mt + H, ml:ml + W] * (1 - A[..., None]) + col * A[..., None]
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(img)
    inkc = tuple(int(v * 255) for v in INK) + (235,)
    # 동판 눌린 자국 (plate mark): 안쪽 네모 한 줄 (그늘 + 밝은 날)
    pm = int(Lm * 0.035)
    lw = max(1, int(Lm * 0.0025))
    d.rectangle((pm, pm, W2 - 1 - pm, H2 - 1 - pm), outline=(176, 162, 128, 255), width=lw)
    d.rectangle((pm + lw, pm + lw, W2 - 1 - pm - lw, H2 - 1 - pm - lw), outline=(250, 244, 228, 200), width=lw)
    # 도판 번호 (위 오른쪽) · 학명 (아래 가운데, 기울임) · 그림 번호
    if plate:
        f = _font('times.ttf', Lm * 0.042)
        tw = d.textlength(plate, font=f)
        d.text((W2 - pm - Lm * 0.03 - tw, pm + Lm * 0.022), plate, font=f, fill=inkc)
    if name:
        f = _font('timesi.ttf', Lm * 0.062)
        tw = d.textlength(name, font=f)
        d.text(((W2 - tw) / 2, mt + H + mb * 0.30), name, font=f, fill=inkc)
    if figs:
        boxes = _components(A)
        if len(boxes) > 1:
            f = _font('timesi.ttf', Lm * 0.04)
            for k, (x0, y0, x1, y1) in enumerate(boxes[:3]):
                t = f'Fig. {k + 1}.' if k == 0 else f'{k + 1}.'
                tw = d.textlength(t, font=f)
                ty = min(mt + y1 + Lm * 0.008, mt + H + mb * 0.08)
                d.text((ml + (x0 + x1) / 2 - tw / 2, ty), t, font=f, fill=inkc)
    return img


def _board(A, ink, idx, rng, Lm):
    """판 컷: 그림 + 종이빛 오린 둘레 (가위로 각지게 오린 가장자리) + 붙인 종이 그늘 한 줄."""
    H, W = A.shape
    m = int(Lm * 0.07)
    H3, W3 = H + 2 * m, W + 2 * m
    Af = np.zeros((H3, W3)); Af[m:m + H, m:m + W] = A
    inkf = np.zeros((H3, W3)); inkf[m:m + H, m:m + W] = ink
    idxf = np.zeros((H3, W3), int); idxf[m:m + H, m:m + W] = idx
    col = colour(Af, inkf, idxf, rng, Lm, board=True)
    hard = (Af > 0.5).astype(float)
    r = Lm * 0.024
    # 가위 자국: 네모 넓힘과 마름모 넓힘의 겹 = 팔각 (짧은 곧은 면이 이어진 오린 가장자리)
    sq = _dilate(hard, r * 0.82)
    dm = hard > 0.5
    for _ in range(int(r * 1.05)):
        nb = dm.copy()
        nb[1:] |= dm[:-1]; nb[:-1] |= dm[1:]; nb[:, 1:] |= dm[:, :-1]; nb[:, :-1] |= dm[:, 1:]
        dm = nb
    cut = np.minimum(sq, dm.astype(float))
    # 둘러싸인 틈은 메움 (다리 사이)
    hm = Image.fromarray(((cut > 0.5) * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(hm, (0, 0), 128)
    cut = np.maximum((cut > 0.5).astype(float), (np.asarray(hm) == 0).astype(float))
    cut = _blur(cut, 0.8)
    paper = _paper((H3, W3), rng, Lm, age=0.5)
    # 오린 가장자리 한 줄 (종이 두께) 짙게
    inner = _blur(cut, Lm * 0.003)
    rim = np.clip(1 - (inner - 0.5) * 3.0, 0, 1) * cut
    paper = paper * (1 - 0.28 * rim[..., None])
    rgb = paper * (1 - Af[..., None]) + col * Af[..., None]
    a = np.maximum(cut, Af)
    # 붙인 종이 그늘 (오른쪽 아래)
    off = max(1, int(Lm * 0.008))
    shd = _blur(np.roll(np.roll(cut, off, 0), off, 1), Lm * 0.004) * 0.45
    out = np.zeros((H3, W3, 4))
    sa = shd * (1 - a)
    out[..., 3] = a + sa
    out[..., :3] = rgb * (a / np.maximum(out[..., 3], 1e-4))[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    note = im.info.get('Note', '') or im.info.get('note', '')
    W, H = im.size
    Lm = max(W, H)
    rng = np.random.default_rng(W * 7 + H * 3)
    A, ink, idx = decode(im)
    if os.environ.get('C11_CUT') == 'board':
        return _board(A, ink, idx, rng, Lm)
    return _card(im, A, ink, idx, rng, Lm, note)
