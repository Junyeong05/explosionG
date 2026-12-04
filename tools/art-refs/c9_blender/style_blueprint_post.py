"""c11 `blueprint` 후처리: Blender 값 지도 + 주석 메타데이터 -> 청사진 종이 조각 위 기술 도면.

들어오는 통로 (style_blueprint 참고): R = 선 덮임, G = 밝기, B = 표지 (0.25 단면 · 0.5 어둠 · 1 밝음)
PNG 'Note' = {'title', 'no', 'ann': [중심선 · 치수 · 번호 · 빨간 연필 (화면 비율 좌표)], 'wh'}
만드는 것
- 받침: 프러시안 파랑 청사진 종이 조각 (얼룩진 감광 · 옅은 모눈 · 접힌 금 · 한쪽 찢긴 가장자리에 흰 종이 속살
  · 접힌 귀퉁이). 판에서 뜨는 건 이 종이 조각 자체 (고른 스티커 테 없음)
- 물건: 세 단 파랑 면 (밝음 · 바탕 · 그늘) + 흰 하늘빛 선 (굵은 바깥 / 가는 안 / 점선 숨은 선), 단면 빗금
- 주석: 일점쇄선 중심선 · 화살표 치수 · 번호 동그라미 · 표제란, 빨간 연필 한 군데
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAPER = np.array([0.075, 0.235, 0.47])
PAPER_DK = np.array([0.05, 0.17, 0.37])
FILL = [np.array([0.2, 0.45, 0.76]), np.array([0.33, 0.6, 0.88]), np.array([0.53, 0.77, 0.96])]
DARK = np.array([0.035, 0.11, 0.26])
LIGHT = np.array([0.82, 0.95, 1.0])
INKC = np.array([0.9, 0.97, 1.0])
ANN = (225, 243, 255)
REDC = (236, 74, 58)
FONT_DIR = 'C:/Windows/Fonts'
SEED = 7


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
    r = max(1, int(round(sigma * 0.95)))
    if sigma < 0.6:
        return a
    for _ in range(3):
        a = _box1(_box1(a, r, 0), r, 1)
    return a


def vnoise(shape, cell, rng):
    H, W = shape
    h, w = max(2, H // cell + 2), max(2, W // cell + 2)
    small = rng.random((h, w)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w * cell, h * cell), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:H, :W] / 255


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def font(name, size):
    for n in (name, 'arial.ttf'):
        try:
            return ImageFont.truetype(os.path.join(FONT_DIR, n), size)
        except Exception:
            pass
    return ImageFont.load_default()


# ------------------------------------------------------------------ 주석 그리기 (S 배 크게 그려 줄임)
class Pen:
    def __init__(self, W, H, S=2):
        self.S = S
        self.im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.red = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
        self.rd = ImageDraw.Draw(self.red)
        self.pts = []          # 주석이 차지한 자리 (종이 크기 정하기)

    def _p(self, p):
        self.pts.append((p[0], p[1]))
        return (p[0] * self.S, p[1] * self.S)

    def line(self, a, b, w=2.0, col=ANN, alpha=230, red=False):
        d = self.rd if red else self.d
        d.line([self._p(a), self._p(b)], fill=col + (alpha,), width=max(1, int(round(w * self.S))))

    def poly(self, pts, col=ANN, alpha=230, red=False):
        d = self.rd if red else self.d
        d.polygon([self._p(p) for p in pts], fill=col + (alpha,))

    def circle(self, c, r, w=2.0, col=ANN, alpha=230, fill=None):
        self._p((c[0] - r, c[1] - r)); self._p((c[0] + r, c[1] + r))
        S = self.S
        self.d.ellipse((c[0] * S - r * S, c[1] * S - r * S, c[0] * S + r * S, c[1] * S + r * S),
                       outline=col + (alpha,), width=max(1, int(round(w * S))), fill=fill)

    def text(self, c, s, size, col=ANN, alpha=235, ang=0.0, fname='ARIALNI.TTF', red=False, maxw=None):
        f = font(fname, int(size * self.S))
        bb = f.getbbox(s)
        if maxw and bb[2] - bb[0] > maxw * self.S:
            f = font(fname, max(6, int(size * self.S * maxw * self.S / (bb[2] - bb[0]))))
            bb = f.getbbox(s)
        tw, th = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
        t = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((4 - bb[0], 4 - bb[1]), s, font=f, fill=col + (alpha,))
        if ang:
            t = t.rotate(ang, resample=Image.BICUBIC, expand=True)
        x, y = c[0] * self.S - t.size[0] / 2, c[1] * self.S - t.size[1] / 2
        self._p((x / self.S, y / self.S)); self._p(((x + t.size[0]) / self.S, (y + t.size[1]) / self.S))
        (self.red if red else self.im).alpha_composite(t, (int(x), int(y)))

    def dashed(self, a, b, pat, w=2.0, alpha=200):
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        if L < 1:
            return
        u = (b - a) / L
        t, k = 0.0, 0
        while t < L:
            seg = pat[k % len(pat)]
            if k % 2 == 0:
                e = min(L, t + seg)
                if seg <= 2.5:      # 점: 짧은 획
                    e = min(L, t + 3.0)
                self.line(tuple(a + u * t), tuple(a + u * e), w, alpha=alpha)
            t += seg; k += 1

    def arrow(self, tip, u, L=17, wd=5.5, alpha=235):
        tip = np.array(tip, float); u = np.array(u, float)
        n = np.array([-u[1], u[0]])
        base = tip - u * L
        self.poly([tuple(tip), tuple(base + n * wd), tuple(base - n * wd)], alpha=alpha)

    def pencil(self, pts, w=5.0, rng=None, alpha=225):
        """빨간 연필 획: 굵기 · 진하기가 흔들리는 폴리라인."""
        for i in range(len(pts) - 1):
            a = alpha * (0.75 + 0.25 * (rng.random() if rng is not None else 1))
            self.line(pts[i], pts[i + 1], w * (0.8 + 0.4 * (rng.random() if rng is not None else 0.5)), col=REDC,
                      alpha=int(a), red=True)

    def out(self, W, H):
        return (self.im.resize((W, H), Image.LANCZOS), self.red.resize((W, H), Image.LANCZOS))


def draw_ann(pen, anns, off, W0, H0, L0, mask, rng):
    ox, oy = off

    def P(p):
        return np.array([ox + p[0] * W0, oy + p[1] * H0])

    DD = [30, 7, 4, 7]      # 일점쇄선: 긴 획 · 틈 · 점 · 틈
    for d in anns:
        k = d['kind']
        if k == 'cl':
            a, b = P(d['p'][0]), P(d['p'][1])
            u = b - a
            e = d.get('ext', 0.08)
            pen.dashed(a - u * e, b + u * e, DD, w=1.8, alpha=190)
        elif k == 'cx':
            c = P(d['p'][0])
            r = d.get('rr', 0.05) * W0 * 1.18
            pen.dashed(c - (r, 0), c + (r, 0), DD, w=1.8, alpha=190)
            pen.dashed(c - (0, r), c + (0, r), DD, w=1.8, alpha=190)
        elif k == 'dim':
            a, b = P(d['p'][0]), P(d['p'][1])
            u = (b - a) / max(1e-3, np.linalg.norm(b - a))
            if u[0] < -0.01:
                a, b, u = b, a, -u
            n = np.array([u[1], -u[0]])
            o = d.get('off', 0.07) * L0
            sg = 1 if o >= 0 else -1
            a2, b2 = a + n * o, b + n * o
            for p, p2 in ((a, a2), (b, b2)):
                pen.line(tuple(p + n * sg * 8), tuple(p2 + n * sg * 10), 1.6, alpha=200)
            pen.line(tuple(a2), tuple(b2), 1.8, alpha=225)
            pen.arrow(a2, -u); pen.arrow(b2, u)
            ang = math.degrees(math.atan2(-u[1], u[0]))
            mid = (a2 + b2) / 2 + n * 17 * (1 if sg > 0 else -1) * (1 if True else 1)
            if sg < 0:
                mid = (a2 + b2) / 2 + n * -17
            pen.text(tuple(mid), d['label'], 26, ang=ang)
        elif k == 'co':
            p = P(d['p'][0])
            u = np.array(d['d'], float); u /= np.linalg.norm(u)
            rc = 0.027 * L0
            e = p + u * d.get('L', 0.1) * L0
            c = e + u * rc
            pen.circle(tuple(p), 4.0, w=1, fill=ANN + (240,))
            pen.line(tuple(p), tuple(e), 1.8, alpha=225)
            pen.circle(tuple(c), rc, w=2.4, alpha=235)
            pen.text(tuple(c + (0, 1)), str(d['n']), rc * 1.25, fname='ARIALN.TTF')
        elif k == 'red':
            p = P(d['p'][0])
            r = d.get('r', 0.06) * L0
            pts = []
            a0 = rng.uniform(0, 6.28)
            for i in range(44):
                t = i / 43 * 2 * math.pi * 1.18
                rr = r * (1 + 0.08 * math.sin(t * 3 + a0) + 0.06 * (i / 43))
                pts.append((p[0] + math.cos(a0 + t) * rr * 1.25, p[1] + math.sin(a0 + t) * rr * 0.85))
            pen.pencil(pts, 5.0, rng)
            if d.get('text'):
                u = np.array(d.get('d', (1, -1)), float); u /= np.linalg.norm(u)
                q = p + u * (r * 1.45 + 34)
                pen.text(tuple(q), d['text'], 34, col=REDC, alpha=235, ang=6, fname='Inkfree.ttf', red=True)
        elif k == 'fl':
            pts = [P(q) for q in d['p']]
            acc = 0.0
            pat, kk, rest = [14, 8], 0, 14.0
            for a, b in zip(pts, pts[1:]):
                L = np.linalg.norm(b - a)
                t = 0.0
                while t < L:
                    seg = min(rest, L - t)
                    if kk % 2 == 0:
                        pen.line(tuple(a + (b - a) * (t / L)), tuple(a + (b - a) * ((t + seg) / L)), 1.8, alpha=200)
                    t += seg
                    rest -= seg
                    if rest <= 1e-6:
                        kk += 1
                        rest = pat[kk % 2]
            m = len(pts) // 2
            u = pts[m + 1] - pts[m - 1]
            u /= max(1e-3, np.linalg.norm(u))
            pen.arrow(pts[m] + u * 6, u, L=14, wd=5, alpha=220)
        elif k == 'tx':
            pen.text(tuple(P(d['p'][0])), d['text'], 30, fname='ARIALNB.TTF')
        elif k == 'ang':
            c, a, b = P(d['p'][0]), P(d['p'][1]), P(d['p'][2])
            r = np.linalg.norm(a - c)
            t0 = math.atan2(a[1] - c[1], a[0] - c[0]); t1 = math.atan2(b[1] - c[1], b[0] - c[0])
            pen.dashed(c, c + (a - c) * 1.15, [16, 7], w=1.6, alpha=170)
            pts = [(c[0] + math.cos(t0 + (t1 - t0) * s / 20) * r, c[1] + math.sin(t0 + (t1 - t0) * s / 20) * r)
                   for s in range(21)]
            pen.pencil(pts, 4.6, rng)
            # 화살촉 (연필로 두 번 그음)
            tip = np.array(pts[-1]); prev = np.array(pts[-3])
            u = (tip - prev) / np.linalg.norm(tip - prev); n = np.array([-u[1], u[0]])
            pen.pencil([tuple(tip - u * 18 + n * 9), tuple(tip), tuple(tip - u * 18 - n * 9)], 4.6, rng)
            tm = (t0 + t1) / 2
            q = c + np.array([math.cos(tm), math.sin(tm)]) * (r + 34)
            pen.text(tuple(q), d['text'], 36, col=REDC, alpha=240, ang=4, fname='Inkfree.ttf', red=True)


# ------------------------------------------------------------------ 종이 조각
def card_shape(x0, y0, x1, y1, W, H, rng, S=3):
    """찢긴 가장자리(아래 · 오른쪽) + 접힌 귀퉁이(오른쪽 위). 반환: 덮임, 찢긴 속살 띠, 접힌 날개, 접힌 그늘."""
    w, h = x1 - x0, y1 - y0
    fold = min(w, h) * 0.13

    def jag(p, q, amp, n):
        p, q = np.array(p, float), np.array(q, float)
        u = q - p; L = np.linalg.norm(u); u /= L
        nn = np.array([-u[1], u[0]])
        out = []
        v = 0.0
        for i in range(n + 1):
            t = i / n
            v = v * 0.55 + rng.normal(0, 1) * 0.6
            o = (v + 0.6 * math.sin(t * 7.3 + 1.1)) * amp
            if i in (0, n):
                o = 0
            out.append(tuple(p + u * L * t + nn * o))
        return out
    amp = max(w, h) * 0.006
    tl = (x0, y0)
    tr_a = (x1 - fold, y0)
    tr_b = (x1, y0 + fold)
    br = (x1, y1)
    bl = (x0, y1)
    poly = [tl, tr_a, tr_b] + jag(tr_b, br, amp, 60)[1:] + jag(br, bl, amp * 1.3, 80)[1:] + [bl]
    flap = [tr_a, tr_b, (x1 - fold, y0 + fold)]
    img = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(img).polygon([(x * S, y * S) for x, y in poly], fill=255)
    m = np.asarray(img.resize((W, H), Image.BOX), np.float32) / 255
    fi = Image.new('L', (W * S, H * S), 0)
    ImageDraw.Draw(fi).polygon([(x * S, y * S) for x, y in flap], fill=255)
    fm = np.asarray(fi.resize((W, H), Image.BOX), np.float32) / 255
    # 찢긴 속살: 찢긴 두 변 안쪽 가는 흰 띠 (잡음 폭)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    inside = m > 0.5
    er = blur(m, 2.2)
    edge = np.clip((1 - er) * 2.2, 0, 1) * m
    torn_side = ((xx > x1 - w * 0.02) & (yy > y0 + fold)) | (yy > y1 - h * 0.02)
    fib = edge * torn_side * (0.55 + 0.6 * vnoise((H, W), 4, rng))
    return m, np.clip(fib, 0, 1), fm


BOARD_FILL = [np.array([0.07, 0.22, 0.48]), np.array([0.12, 0.33, 0.64]), np.array([0.22, 0.47, 0.8])]


def _object_fill(tone, flag, L0, bands=None):
    H, W = tone.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tb = blur(tone, 1.0)
    band = np.where(tb < 0.33, 0, np.where(tb < 0.62, 1, 2))
    fill = np.choose(band[..., None].repeat(3, -1), [np.broadcast_to(c, (H, W, 3)) for c in (bands or FILL)])
    dk = (flag > 0.38) & (flag <= 0.75)
    lt = flag > 0.75
    sc = (flag > 0.12) & (flag <= 0.38)
    fill = np.where(dk[..., None], DARK * (0.85 + 0.3 * (tb[..., None])), fill)
    fill = np.where(lt[..., None], LIGHT, fill)
    sp = L0 * 0.0115 * (2.2 if bands is not None else 1.0)
    u = (xx + yy) / sp
    hd = np.abs(u - np.round(u)) * sp
    hk = np.clip(1.4 - hd, 0, 1) * sc
    return fill * (1 - hk[..., None] * 0.85) + INKC * hk[..., None] * 0.85


def _board(a, A, line, tone, flag, fill_a, L0, rng):
    """판 컷: 종이 · 주석 없이 물건만. 흰 하늘빛 선 + 세 단 파랑 면, 둘레에 물건을 따라가는 옅은 청사진 파랑
    번짐 (안에 옅은 모눈) 이 어두운 판에서 띄움. 고른 스티커 테 없음."""
    H, W = A.shape
    obj = (A > 0.3).astype(np.float32)
    near = blur(obj, L0 * 0.016)
    halo = np.clip(near * 2.6, 0, 1) ** 1.2 * 0.8
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = L0 * 0.03
    dxl = np.abs(xx / g - np.round(xx / g)) * g
    dyl = np.abs(yy / g - np.round(yy / g)) * g
    gridk = np.maximum(np.clip(1.6 - dxl, 0, 1), np.clip(1.6 - dyl, 0, 1)) * 0.25
    paper = PAPER[None, None] * (1 - gridk[..., None]) + np.array([0.55, 0.75, 0.95])[None, None] * gridk[..., None]
    # 판 컷 면은 더 짙은 세 단 (흰 선이 또렷하게)
    fill = _object_fill(tone, flag, L0, BOARD_FILL)
    rgb = paper * (1 - fill_a[..., None]) + fill * fill_a[..., None]
    rgb = rgb * (1 - line[..., None]) + INKC * line[..., None]
    alpha = np.maximum(halo, np.maximum(fill_a, line) * (A > 0.02))
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')


def post(im):
    try:
        cfg = json.loads(im.info.get('Note') or im.info.get('note') or '{}')
        if 'file' in cfg:
            with open(cfg['file'], encoding='utf-8') as f:
                cfg = json.load(f)
    except Exception:
        cfg = {}
    rng = np.random.default_rng(cfg.get('seed', SEED))
    a = np.asarray(im.convert('RGBA'), np.float32) / 255
    H0, W0 = a.shape[:2]
    L0 = max(H0, W0)
    P = int(L0 * 0.2)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    A = a[..., 3]
    R, G, B = lin(a[..., 0]), lin(a[..., 1]), lin(a[..., 2])
    line = np.clip(R * A, 0, 1)
    keep = np.clip(1 - R, 0.02, 1)
    tone = np.clip(G / keep, 0, 1)
    flag = np.clip(B / keep, 0, 1)
    body = (A > 0.5) & (line < 0.5)
    # 선 밑 값 메우기
    wgt = body.astype(np.float32)
    tf = blur(tone * wgt, 3) / np.maximum(blur(wgt, 3), 1e-3)
    ff = blur(flag * wgt, 2) / np.maximum(blur(wgt, 2), 1e-3)
    tone = np.where(body, tone, tf)
    flag = np.where(body, flag, ff)
    solid = np.clip(A - 0.0, 0, 1)                   # 물건 덮임 (선 포함)
    fill_a = np.clip((A - line) / np.maximum(1 - line, 1e-3), 0, 1) * (A > 0.02)
    fill_a = np.maximum(fill_a, blur((A > 0.5).astype(np.float32), 1.2) * (A > 0.02))

    if os.environ.get('C11_CUT') == 'board':
        return _board(a, A, line, tone, flag, fill_a, L0, rng)

    # --- 주석 (먼저 그려 자리를 잼)
    pen = Pen(W, H)
    draw_ann(pen, cfg.get('ann', []), (P, P), W0, H0, L0, A > 0.5, rng)
    ys, xs = np.nonzero(A > 0.05)
    px = np.array(pen.pts) if pen.pts else np.zeros((0, 2))
    allx = np.concatenate([xs, px[:, 0]]) if len(px) else xs
    ally = np.concatenate([ys, px[:, 1]]) if len(px) else ys
    mg = L0 * 0.026
    x0, x1 = max(2, allx.min() - mg), min(W - 3, allx.max() + mg)
    y0, y1 = max(2, ally.min() - mg), min(H - 3, ally.max() + mg)
    # 표제란 자리: 네 귀퉁이 중 물건이 덜 덮는 곳
    tbw, tbh = (x1 - x0) * 0.3, (y1 - y0) * 0.075
    tbh = max(tbh, L0 * 0.044)
    parts = cfg.get('parts', [])
    prh = tbh * 0.42
    ph = prh * len(parts)
    tbh_all = tbh + ph
    occ = (A > 0.05) | (np.asarray(pen.im.resize((W, H)).split()[3]) > 20)
    best = None
    for cx_, cy_ in (('r', 'b'), ('l', 'b'), ('l', 't'), ('r', 't')):
        bx0 = x1 - mg * 0.5 - tbw if cx_ == 'r' else x0 + mg * 0.5
        by0 = y1 - mg * 0.5 - tbh_all if cy_ == 'b' else y0 + mg * 0.5
        if cx_ == 'r' and cy_ == 't':
            bx0 -= (x1 - x0) * 0.13
        s = occ[int(by0):int(by0 + tbh_all), int(bx0):int(bx0 + tbw)].mean()
        if best is None or s < best[0] - 1e-6:
            best = (s, bx0, by0)
    _, bx0, by0 = best
    if (y1 - y0) > (x1 - x0) * 1.25 and parts:
        # 세로로 긴 도면: 종이를 오른쪽으로 늘려 표제란 자리를 만듦 (카드가 덜 길쭉해짐)
        x1 = min(W - 3, x1 + tbw + mg * 0.4)
        by0 = y1 - mg * 0.5 - tbh_all
        bx0 = x1 - mg * 0.5 - tbw
    elif best[0] > 0.04:
        # 덮이면 종이를 아래로 늘려 표제란 자리를 만듦
        y1 = min(H - 3, y1 + tbh_all + mg * 0.4)
        by0 = y1 - mg * 0.5 - tbh_all
        bx0 = x1 - mg * 0.5 - tbw
    S = pen.S
    d = pen.d
    lw = int(1.6 * S)
    # 부품표: 표제란 바로 위 칸들 (번호 | 이름)
    for i, (n_, name_) in enumerate(parts):
        ry = by0 + i * prh
        d.rectangle((bx0 * S, ry * S, (bx0 + tbw) * S, (ry + prh) * S), outline=ANN + (190,), width=max(1, lw // 2))
        d.line(((bx0 + tbw * 0.14) * S, ry * S, (bx0 + tbw * 0.14) * S, (ry + prh) * S), fill=ANN + (190,),
               width=max(1, lw // 2))
        pen.text((bx0 + tbw * 0.07, ry + prh * 0.5), str(n_), prh * 0.62, fname='ARIALNB.TTF', alpha=220)
        pen.text((bx0 + tbw * 0.15 + tbw * 0.4, ry + prh * 0.5), name_, prh * 0.6, fname='ARIALN.TTF', alpha=215,
                 maxw=tbw * 0.8)
    by0 += ph
    d.rectangle((bx0 * S, by0 * S, (bx0 + tbw) * S, (by0 + tbh) * S), outline=ANN + (215,), width=lw)
    d.line(((bx0 + tbw * 0.68) * S, by0 * S, (bx0 + tbw * 0.68) * S, (by0 + tbh) * S), fill=ANN + (215,), width=lw)
    d.line((bx0 * S, (by0 + tbh * 0.5) * S, (bx0 + tbw * 0.68) * S, (by0 + tbh * 0.5) * S), fill=ANN + (180,),
           width=lw)
    pen.text((bx0 + tbw * 0.34, by0 + tbh * 0.26), cfg.get('title', ''), tbh * 0.33, fname='ARIALN.TTF', maxw=tbw * 0.62)
    pen.text((bx0 + tbw * 0.34, by0 + tbh * 0.74), 'SCALE 1:20  ·  SHEET 1/1', tbh * 0.26, alpha=190, maxw=tbw * 0.62)
    pen.text((bx0 + tbw * 0.84, by0 + tbh * 0.5), cfg.get('no', ''), tbh * 0.3, fname='ARIALNB.TTF', maxw=tbw * 0.28)
    ann_im, red_im = pen.out(W, H)

    # --- 종이
    card, fib, flap = card_shape(x0, y0, x1, y1, W, H, rng)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mott = vnoise((H, W), 90, rng) * 0.6 + vnoise((H, W), 22, rng) * 0.3 + vnoise((H, W), 3, rng) * 0.1
    ex = np.minimum.reduce([xx - x0, x1 - xx, yy - y0, y1 - yy]) / L0
    vig = smoothstep(0.0, 0.12, ex)
    paper = PAPER[None, None] * (0.86 + 0.26 * mott[..., None])
    paper = paper * (0.82 + 0.18 * vig[..., None])
    # 모눈 (가는 칸 · 다섯 칸마다 굵게), 물건 기준으로 맞춤
    g = L0 * 0.03
    gx = (xx - x0) / g; gy = (yy - y0) / g
    dxl = np.abs(gx - np.round(gx)) * g; dyl = np.abs(gy - np.round(gy)) * g
    minor = np.maximum(np.clip(1.0 - dxl, 0, 1), np.clip(1.0 - dyl, 0, 1))
    mx_ = (np.abs(np.round(gx)) % 5 == 0) & (dxl < 1.6); my_ = (np.abs(np.round(gy)) % 5 == 0) & (dyl < 1.6)
    major = np.maximum(mx_ * np.clip(1.6 - dxl, 0, 1), my_ * np.clip(1.6 - dyl, 0, 1))
    gridk = np.maximum(minor * 0.09, major * 0.17)
    paper = paper * (1 - gridk[..., None]) + np.array([0.55, 0.75, 0.95])[None, None] * gridk[..., None]
    # 접힌 금 하나 (세로, 가운데 조금 오른쪽): 밝은 줄 + 그늘 줄
    fx = x0 + (x1 - x0) * 0.62
    crease = np.exp(-((xx - fx) / 2.0) ** 2) * 0.16 - np.exp(-((xx - fx - 4) / 3.5) ** 2) * 0.1
    paper = paper * (1 + crease[..., None])
    # 물건 둘레 종이를 조금 짙게 (감광 번짐): 작게 봐도 밝은 물건이 뜨게
    near = blur((A > 0.3).astype(np.float32), L0 * 0.012)
    halo = np.clip(near * 2.2, 0, 1) * (1 - (A > 0.3))
    paper = paper * (1 - 0.45 * halo[..., None])
    rgb = paper

    # --- 물건 면: 세 단
    tb = blur(tone, 1.0)
    band = np.where(tb < 0.33, 0, np.where(tb < 0.62, 1, 2))
    fill = np.choose(band[..., None].repeat(3, -1), [np.broadcast_to(c, (H, W, 3)) for c in FILL])
    dk = (flag > 0.38) & (flag <= 0.75)
    lt = flag > 0.75
    sc = (flag > 0.12) & (flag <= 0.38)
    fill = np.where(dk[..., None], DARK * (0.85 + 0.3 * (tb[..., None])), fill)
    fill = np.where(lt[..., None], LIGHT, fill)
    # 단면 빗금 (45 도)
    sp = L0 * 0.0115
    u = (xx + yy) / sp
    hd = np.abs(u - np.round(u)) * sp
    hk = np.clip(1.4 - hd, 0, 1) * sc
    fill = fill * (1 - hk[..., None] * 0.85) + INKC * hk[..., None] * 0.85
    rgb = rgb * (1 - fill_a[..., None]) + fill * fill_a[..., None]
    # 선
    rgb = rgb * (1 - line[..., None]) + INKC * line[..., None]
    # 주석 · 빨간 연필
    an = np.asarray(ann_im, np.float32) / 255
    ak = an[..., 3:4]
    rgb = rgb * (1 - ak) + an[..., :3] * ak
    rd = np.asarray(red_im, np.float32) / 255
    grain = (0.7 + 0.5 * vnoise((H, W), 2, rng))[..., None]
    rk = np.clip(rd[..., 3:4] * grain, 0, 1)
    rgb = rgb * (1 - rk) + rd[..., :3] * rk
    # 접힌 귀퉁이 날개 (뒷면 = 바랜 파랑) + 그 그늘
    back = np.array([0.36, 0.52, 0.7]) * (0.9 + 0.2 * mott[..., None])
    fsh = blur(flap, 5) * (1 - flap) * card
    rgb = rgb * (1 - fsh[..., None] * 0.45)
    rgb = rgb * (1 - flap[..., None]) + back * flap[..., None]
    out_a = np.maximum(card, flap)
    # 찢긴 속살 (흰 종이 섬유)
    rgb = rgb * (1 - fib[..., None]) + np.array([0.9, 0.93, 0.95])[None, None] * fib[..., None]
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(out_a, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
