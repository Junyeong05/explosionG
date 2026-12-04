"""c11 dancheong 샘플: 승자총통 권총 · 민화 늑대 · 천장 용 (단청 · 민화).

모양 말 (form language)
- 총: 조선 승자총통 — 마디 고리가 줄지어 선 청동 통 + 둥근 약통 + 자루. 자루는 머리초 띠를 칠한 나무, 끝에 붉은 술
- 늑대: 민화 까치호랑이 다루듯 — 납작한 옆모습, 등 털은 불꽃 혀 (화염 갈기), 어깨 · 엉덩이에 털 소용돌이,
  흰 선으로 모양을 따라 그림. 이빨 드러낸 사나운 승냥이 (둥근 눈 · 큰 머리 없음)
- 용: 절 천장 용 — 날개 없는 긴 뱀 몸이 S 로 감김, 물고기 비늘 + 꼬인 줄 배 띠, 사슴뿔 · 수염 · 초록 갈기,
  매 발톱, 여의주, 둘레에 구름 문양
그림 (평면) 은 style_dancheong.Canvas 로 칠해 판으로 올리고, 둥근 것 (총열 · 용 몸) 만 3D.
"""
import math
import numpy as np
from style_dancheong import (C, PAL, Canvas, spline, spiral, poly, stroke, circle, ellipse, union, smooth,
                             fill_vgrad)

try:
    import bpy, bmesh
    from mathutils import Vector
    import rig
    from rig import NAVY
    from style_dancheong import to_plane, hwi, flat, texmat
except ImportError:
    bpy = None
    NAVY = '#0e1019'

# 흔한 띠: 먹선 -> 흰 선 -> 밝은 띠 (단청 테)
def edge(light, ink=0.006, white=0.009, lw=0.022):
    b = [(ink, 'ink'), (white, 'white')]
    if light:
        b.append((lw, light))
    return b


def P(pts, n=8, closed=True):
    return poly(spline(pts, n, closed))


# ===================================================================== 구름 문양
def cloud(cv, c, s, col='red', flip=False, tail=True):
    """단청 구름: 동그라미 셋이 뭉친 머리 + 꼬리, 겹 띠 (흰 -> 밝음 -> 바탕 -> 어둠 속) + 흰 소용돌이."""
    cx, cz = c
    fx = -1 if flip else 1
    fam = {'red': ('pink', 'red', 'red_d'), 'green': ('green_l', 'green', 'green_d'),
           'blue': ('blue_l', 'blue', 'blue_d'), 'ochre': ('ochre_l', 'ochre', 'ochre_d')}[col]
    blobs = [circle((cx, cz), 0.30 * s), circle((cx + fx * 0.34 * s, cz + 0.08 * s), 0.22 * s),
             circle((cx - fx * 0.30 * s, cz + 0.04 * s), 0.2 * s), circle((cx + fx * 0.05 * s, cz + 0.26 * s), 0.18 * s)]
    sh = union(*blobs, k=0.05 * s)
    if tail:
        tl = [(cx - fx * 0.3 * s, cz - 0.15 * s), (cx - fx * 0.62 * s, cz - 0.24 * s),
              (cx - fx * 0.95 * s, cz - 0.16 * s), (cx - fx * 1.2 * s, cz - 0.02 * s)]
        sh = smooth(sh, stroke(spline(tl, 6, False), 0.12 * s, 0.015 * s), 0.06 * s)
    w = s * 0.045
    cv.paint(sh, fam[2], bands=[(0.007, 'ink'), (w * 0.5, 'white'), (w, fam[0]), (w, fam[1])])
    # 소용돌이 (흰 선) 셋
    for (dx, dz, r, tn) in ((0, 0, 0.2, 1.4), (0.34, 0.08, 0.14, 1.2), (-0.30, 0.04, 0.12, 1.1)):
        sp = spiral((cx + fx * dx * s, cz + dz * s), r * s, 0.02 * s, 90 if fx > 0 else 90, -tn * fx, 50)
        cv.line(sp, 0.016 * s, 'white', 0.006 * s)


# ===================================================================== 불꽃 혀 (갈기 · 털)
def flame_pts(base, tip, w, bend=0.3, hook=0.25, n=14):
    """불꽃 혀 하나의 윤곽: 밑이 넓고, S 로 휘어 끝이 갈고리처럼 뾰족."""
    bx, bz = base; tx, tz = tip
    dx, dz = tx - bx, tz - bz
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    cen, wid = [], []
    for i in range(n + 1):
        t = i / n
        off = L * (bend * math.sin(math.pi * t) + hook * t ** 3)
        cen.append((bx + dx * t + nx * off, bz + dz * t + nz * off))
        wid.append(w * (1 - t) ** 0.9 * (1 + 0.35 * math.sin(math.pi * t * 0.9)))
    left, right = [], []
    for i in range(n + 1):
        a = cen[max(i - 1, 0)]; b = cen[min(i + 1, n)]
        tx_, tz_ = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx_, tz_) or 1
        px, pz = -tz_ / l, tx_ / l
        left.append((cen[i][0] + px * wid[i], cen[i][1] + pz * wid[i]))
        right.append((cen[i][0] - px * wid[i], cen[i][1] - pz * wid[i]))
    return left + right[::-1][1:]


def flame(base, tip, w, bend=0.3, hook=0.25):
    return poly(flame_pts(base, tip, w, bend, hook))


def flames(cv, roots, fam, s=1.0, core=True):
    """roots: [(밑, 끝, 굵기, 휨[, 갈고리])]. fam = (밝음, 바탕, 어둠): 겉 흰 선 -> 밝음 -> 바탕 -> 속 어둠."""
    sh = union(*[flame(r[0], r[1], r[2] * s, r[3], r[4] if len(r) > 4 else 0.25) for r in roots])
    cv.paint(sh, fam[2] if core else fam[1],
             bands=[(0.006, 'ink'), (0.009, 'white'), (0.018 * s, fam[0]), (0.026 * s, fam[1])])


def fur(cv, ctrl, body, col='ochre_d', every=3, L=0.055, slant=0.5, w=0.0065, closed=True, skip=None):
    """민화 범 털처럼 윤곽 안쪽으로 가는 붓 털을 촘촘히 (모양 따라)."""
    pts = spline(ctrl, 10, closed)
    clip = body.grow(-0.013)
    for i in range(0, len(pts), every):
        x, z = pts[i]
        if skip and skip(x, z):
            continue
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, tz) or 1
        tx, tz = tx / l, tz / l
        nx, nz = -tz, tx
        if body.f(np.array([[x + nx * 0.03]]), np.array([[z + nz * 0.03]]))[0, 0] > 0:
            nx, nz = -nx, -nz
        ll = L * (0.7 + 0.3 * math.sin(i * 1.7))
        p0 = (x + nx * 0.006, z + nz * 0.006)
        p1 = (x + nx * ll + tx * ll * slant, z + nz * ll + tz * ll * slant)
        cv.paint(stroke([p0, p1], w, 0.0012), col, clip=clip)


# ===================================================================== 늑대 (민화)
def draw_wolf(cv):
    # -- 꼬리: 엉덩이에서 위 · 뒤로 부챗살처럼 뻗는 불꽃 털 다발 (민화 사자 · 범 꼬리 다루듯)
    tb = (-0.56, 0.80)
    tails = []
    for k, (ang, L, w) in enumerate(((150, 0.62, 0.10), (132, 0.80, 0.12), (114, 0.92, 0.12), (98, 0.80, 0.10),
                                     (166, 0.46, 0.08))):
        a = math.radians(ang)
        tails.append((tb, (tb[0] + math.cos(a) * L, tb[1] + math.sin(a) * L), w, -0.22, -0.30))
    flames(cv, tails, ('ochre_l', 'ochre', 'ochre_d'))
    flames(cv, [(tb, (tb[0] - 0.30, tb[1] + 0.74), 0.05, -0.22, -0.3), (tb, (tb[0] - 0.02, tb[1] + 0.72), 0.045,
                                                                         -0.22, -0.3)],
           ('pink', 'red', 'red_d'))
    # -- 갈기: 목덜미 · 어깨 위로 곤두선 불꽃 혀 (주홍, 속은 초록) — 몸 뒤에 깔아 밑동을 가림
    flames(cv, [((0.56, 0.80), (0.42, 1.30), 0.09, -0.18, -0.25), ((0.40, 0.84), (0.14, 1.22), 0.085, -0.18, -0.25),
                ((0.66, 0.78), (0.70, 1.22), 0.07, -0.15, -0.25), ((0.22, 0.86), (-0.08, 1.12), 0.075, -0.2, -0.25),
                ((0.04, 0.84), (-0.26, 1.02), 0.06, -0.2, -0.25)],
           ('pink', 'red', 'red_d'))
    flames(cv, [((0.50, 0.80), (0.34, 1.12), 0.05, -0.18, -0.2), ((0.62, 0.78), (0.58, 1.12), 0.045, -0.15, -0.2),
                ((0.30, 0.84), (0.10, 1.06), 0.045, -0.2, -0.2)],
           ('green_l', 'green', 'green_d'))
    # -- 먼 쪽 다리 (어두운 칠)
    far = dict(fill='ochre_d', bands=edge('ochre', lw=0.016))
    cv.paint(union(stroke(spline([(0.30, 0.56), (0.40, 0.30), (0.54, 0.08)], 6, False), 0.105, 0.06),
                   ellipse((0.60, 0.045), 0.1, 0.05)), **far)
    cv.paint(union(stroke(spline([(-0.50, 0.60), (-0.76, 0.32), (-0.78, 0.08)], 6, False), 0.11, 0.06),
                   ellipse((-0.73, 0.045), 0.1, 0.05)), **far)
    # -- 몸 (몸통 + 목 + 머리 + 가까운 다리 한 덩어리)
    torso_c = [(-0.66, 0.78), (-0.46, 0.88), (-0.18, 0.86), (0.08, 0.93), (0.30, 1.00), (0.55, 0.96), (0.70, 0.78),
               (0.64, 0.46), (0.42, 0.30), (0.15, 0.35), (-0.10, 0.43), (-0.35, 0.44), (-0.56, 0.42), (-0.72, 0.58)]
    head_c = [(0.50, 0.96), (0.68, 0.94), (0.84, 0.92), (0.97, 0.84), (1.10, 0.77), (1.24, 0.71), (1.32, 0.685),
              (1.335, 0.64), (1.28, 0.605), (1.16, 0.585), (1.04, 0.56), (0.94, 0.53), (0.82, 0.48), (0.64, 0.54)]
    torso, head = P(torso_c, 8), P(head_c, 8)
    jaw = P([(0.92, 0.535), (1.06, 0.49), (1.21, 0.45), (1.245, 0.42), (1.14, 0.395), (0.98, 0.415),
             (0.84, 0.465)], 8)
    fleg = union(stroke(spline([(0.48, 0.58), (0.56, 0.34), (0.72, 0.12), (0.78, 0.07)], 6, False), 0.135, 0.07),
                 ellipse((0.85, 0.05), 0.115, 0.055))
    hleg = union(ellipse((-0.42, 0.64), 0.27, 0.23, -15),
                 stroke(spline([(-0.32, 0.50), (-0.20, 0.34), (-0.56, 0.18), (-0.54, 0.07)], 6, False), 0.125, 0.065),
                 ellipse((-0.48, 0.05), 0.115, 0.055))
    cv.paint(P([(0.90, 0.545), (1.30, 0.62), (1.27, 0.43), (0.96, 0.455)], 6), 'red_d', bands=[(0.018, 'red')])
    body = union(torso, head, fleg, hleg, k=0.05)
    cv.paint(body, 'ochre', bands=edge('ochre_l'))
    cv.paint(jaw, 'ochre', bands=edge('ochre_l'))
    inner = body.grow(-0.016)
    # 배 · 가슴 · 목 아래: 흰 털 (위 끝이 불꽃 톱니)
    belly = P([(0.76, 0.80), (0.66, 0.40), (0.30, 0.24), (-0.1, 0.38), (-0.42, 0.34), (-0.34, 0.46),
               (-0.22, 0.44), (-0.14, 0.52), (-0.02, 0.47), (0.08, 0.55), (0.18, 0.49), (0.28, 0.59),
               (0.38, 0.53), (0.48, 0.68), (0.56, 0.62)], 6)
    cv.paint(belly, 'cream', bands=[(0.009, 'white')], clip=inner)
    # 등에서 흘러내리는 짙은 불꽃 줄무늬 (민화 범 줄무늬를 불꽃 혀로)
    stripes = [((-0.50, 0.90), (-0.64, 0.60), 0.065, 0.2, 0.15), ((-0.26, 0.90), (-0.38, 0.58), 0.065, 0.2, 0.15),
               ((-0.02, 0.92), (-0.14, 0.60), 0.065, 0.2, 0.15), ((0.20, 0.98), (0.08, 0.66), 0.065, 0.2, 0.15),
               ((0.40, 1.02), (0.30, 0.76), 0.055, 0.2, 0.15)]
    cv.paint(union(*[flame(*r) for r in stripes]), 'ochre_d', bands=[(0.009, 'white')], clip=inner)
    # 털 소용돌이: 어깨 · 엉덩이
    for c, r, tn in (((0.42, 0.64), 0.11, 1.6), ((-0.42, 0.64), 0.13, 1.7)):
        cv.paint(circle(c, r), 'ochre', bands=[(0.009, 'white'), (0.024, 'ochre_l')], clip=inner)
        cv.line(spiral(c, r * 0.8, 0.01, 100, -tn, 60), 0.013, 'ochre_d', 0.005)
    # 민화 털: 등 · 엉덩이 · 목덜미 · 머리 윤곽 안쪽으로 가는 붓 털
    fur(cv, torso_c, body, every=1, L=0.075, slant=-0.9, w=0.0048, skip=lambda x, z: z < 0.62 or x > 0.62)
    fur(cv, head_c, body, every=1, L=0.05, slant=-0.9, w=0.0042, skip=lambda x, z: z < 0.66 or x > 1.2)
    fur(cv, torso_c, body, col='ochre', every=1, L=0.05, slant=0.9, w=0.0042, skip=lambda x, z: z > 0.5 or x < -0.45)
    # 다리 가르는 흰 선 · 발톱
    cv.line(spline([(0.46, 0.62), (0.48, 0.42), (0.56, 0.26)], 6, False), 0.006, 'white', 0.003)
    cv.line(spline([(-0.18, 0.56), (-0.10, 0.42), (-0.16, 0.32)], 6, False), 0.006, 'white', 0.003)
    for x0 in (0.88, -0.46):
        for k in range(3):
            cv.paint(poly([(x0 + k * 0.042, 0.04), (x0 + k * 0.042 + 0.024, 0.035), (x0 + k * 0.042 + 0.07, -0.025)]),
                     'white')
    # -- 귀 (뒤로 젖힌 뾰족 귀)
    cv.paint(P([(0.60, 0.90), (0.44, 1.12), (0.80, 0.92)], 4), 'ochre', bands=edge('ochre_l'))
    cv.paint(P([(0.63, 0.93), (0.50, 1.07), (0.75, 0.93)], 4), 'red_d')
    # -- 얼굴: 이빨 · 코 · 콧등 주름 · 눈 · 눈썹
    for x, l in ((1.08, 0.095), (1.23, 0.075)):
        cv.paint(poly([(x - 0.034, 0.585), (x + 0.028, 0.59), (x + 0.004, 0.585 - l)]), 'white')
    for x, l in ((1.04, 0.075), (1.17, 0.06)):
        cv.paint(poly([(x - 0.028, 0.46), (x + 0.026, 0.445), (x + 0.008, 0.455 + l)]), 'white')
    cv.paint(ellipse((1.33, 0.66), 0.04, 0.034), 'ink', bands=[(0.009, 'red_d')])
    for k in range(3):
        x = 1.02 + k * 0.06
        cv.line(spline([(x, 0.79 - k * 0.022), (x + 0.035, 0.755 - k * 0.022), (x + 0.02, 0.72 - k * 0.022)], 4,
                       False), 0.01, 'ochre_d', 0.004)
    eye = P([(0.82, 0.765), (0.89, 0.80), (0.99, 0.785), (0.90, 0.745)], 6)
    cv.paint(eye, 'ochre_l', bands=[(0.01, 'ink'), (0.008, 'red')])
    cv.paint(ellipse((0.915, 0.776), 0.011, 0.017), 'ink')
    cv.line([(0.78, 0.82), (0.88, 0.83), (1.02, 0.79)], 0.018, 'green_d', 0.007)
    cv.line([(0.79, 0.85), (0.89, 0.855), (1.00, 0.82)], 0.006, 'white', 0.003)


def preview_wolf(path):
    cv = Canvas(-1.2, -0.1, 1.45, 2.0, ppu=300)
    draw_wolf(cv)
    cv.save(path)


# ===================================================================== 무늬 그림 (UV 용, numpy)
def _grid(W, H):
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    return np.meshgrid(u, v)          # 행 = v (0 = 아래)


def _put(img, mask, col):
    m = np.clip(mask.astype(np.float32), 0, 1)[..., None]
    img[...] = img * (1 - m) + C(col) * m


def scale_tex(W=512, H=512, cols=4, v0=0.075, v1=0.70, rows=2.6):
    """용 몸 무늬: v 0 = 등 (갈기 쪽) -> 1 = 배. 등 줄 · 물고기 비늘 (흰 테) · 초록 줄 · 꼬인 줄 · 배 비늘."""
    U, V = _grid(W, H)
    img = np.zeros((H, W, 3), np.float32) + C('sky')
    # 등 줄: 짙은 초록 + 흰 선
    _put(img, (V < 0.05), 'green_d')
    _put(img, (V >= 0.05) & (V < 0.075), 'white')
    # 비늘: 머리 쪽 비늘이 위 (낮은 u 가 마지막에 칠해짐) -> 흰 테 호가 꼬리 쪽을 봄
    xs = U * cols
    pitch = (v1 - v0) / rows
    ys = (V - v0) / pitch
    R = 0.98
    band = (V >= v0) & (V < v1)
    cen = []
    for j in range(-1, int(math.ceil(rows)) + 2):
        for i in range(-2, cols + 3):
            cen.append((i + 0.5 * (j % 2), j + 0.5))
    cen.sort(key=lambda c: -c[0])
    sc = np.zeros((H, W, 3), np.float32) + C('sky_d')
    for cx, cy in cen:
        d = np.hypot(xs - cx, ys - cy) / R
        m = d < 1
        if not m.any():
            continue
        c = np.where((d < 0.55)[..., None], C('sky_d'),
             np.where((d < 0.76)[..., None], C('sky'),
             np.where((d < 0.87)[..., None], C('sky_l'), C('white'))))
        sc = np.where(m[..., None], c, sc)
    img = np.where(band[..., None], sc, img)
    # 초록 줄 · 꼬인 줄 (주홍/흰 사선) · 배 비늘 (석황 + 주홍 가로줄)
    _put(img, (V >= v1) & (V < v1 + 0.035), 'green')
    r0, r1 = v1 + 0.035, v1 + 0.11
    rope = (V >= r0) & (V < r1)
    f = np.mod(U * cols * 2 + (V - r0) / (r1 - r0) * 0.9, 1.0)
    rc = np.where((f < 0.5)[..., None], C('red'), C('white'))
    rc = np.where(((f < 0.07) | ((f > 0.5) & (f < 0.57)))[..., None], C('red_d'), rc)
    img = np.where(rope[..., None], rc, img)
    _put(img, (V >= r1) & (V < r1 + 0.02), 'ink')
    bel = V >= r1 + 0.02
    fb = np.mod(U * cols * 1.5, 1.0)
    bc = np.where((fb < 0.12)[..., None], C('red_d'), np.where((fb < 0.22)[..., None], C('ochre_l'), C('ochre')))
    img = np.where(bel[..., None], bc, img)
    return np.concatenate([img, np.ones((H, W, 1), np.float32)], -1)


def handle_tex(W=512, H=128):
    """총 자루: 머리초 띠 (휘: 같은 색을 밝음 -> 어둠 으로 줄지어) + 가운데 뇌록 몸 + 흰 선 마름모."""
    U, V = _grid(W, H)
    img = np.zeros((H, W, 3), np.float32) + C('green')
    seq = [(0.10, 'red_d'), (0.12, 'white'), (0.135, 'blue_p'), (0.15, 'blue_l'), (0.175, 'blue'), (0.20, 'blue_d'),
           (0.215, 'white'), (0.23, 'pink'), (0.25, 'red'), (0.275, 'red_d'), (0.29, 'white'), (0.305, 'green_p'),
           (0.32, 'green_l'), (0.345, 'green'), (0.36, 'green_d'), (0.375, 'white')]

    def bands(Uc):
        out = img.copy()
        lo = 0.0
        for hi, c in seq:
            _put(out, (Uc >= lo) & (Uc < hi), c)
            lo = hi
        return out, Uc < seq[-1][0]
    a, ma = bands(U)
    b, mb = bands(1 - U + 0.06)
    # 가운데: 뇌록 바탕 + 흰 선 마름모 (금문)
    f1 = np.mod(U * 9 + V * 1.2, 1.0); f2 = np.mod(U * 9 - V * 1.2, 1.0)
    lat = (np.minimum(np.minimum(f1, 1 - f1), np.minimum(f2, 1 - f2)) < 0.06)
    body = np.zeros_like(img) + C('green')
    _put(body, (np.abs(V - 0.5) > 0.36), 'green_d')
    _put(body, lat & (np.abs(V - 0.5) < 0.34), 'green_p')
    img = np.where(ma[..., None], a, np.where(mb[..., None], b, body))
    _put(img, U < 0.10, 'bronze')
    _put(img, U > 0.96, 'bronze')
    return np.concatenate([img, np.ones((H, W, 1), np.float32)], -1)


# ===================================================================== 3D 관 (UV)
def tube_uv(path, radii, mat, n=20, side=(0, 1, 0), sq=1.0, ulen=None, name='tube', cap=True, ukr=1.0):
    """3D 점을 따라 굵기 바뀌는 관 + UV. v = (1 - cos a)/2 (화면에서 곧게), u: ulen 이면 길이/ulen,
    아니면 ∫ds/r (비늘 크기가 굵기 따라 줄어듦)."""
    bm = bmesh.new()
    Pp = [Vector(p) for p in path]
    S = Vector(side).normalized()
    rings, us = [], []
    u = 0.0
    for i, p in enumerate(Pp):
        if i:
            ds = (p - Pp[i - 1]).length
            u += ds / ulen if ulen else ds / max(0.5 * (radii[i] + radii[i - 1]), 1e-3) / ukr
        us.append(u)
        t = (Pp[min(i + 1, len(Pp) - 1)] - Pp[max(i - 1, 0)]).normalized()
        a_ = t.cross(S).normalized()
        w_ = t.cross(a_).normalized()
        r = radii[i]
        rings.append([bm.verts.new(p + a_ * math.cos(2 * math.pi * k / n) * r
                                   + w_ * math.sin(2 * math.pi * k / n) * r * sq) for k in range(n)])
    uvl = bm.loops.layers.uv.new('UVMap')
    vk = [(1 - math.cos(2 * math.pi * k / n)) / 2 for k in range(n + 1)]
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((A[k], A[j], B[j], B[k]))
            for lp, (uu, vv) in zip(f.loops, ((us[i], vk[k]), (us[i], vk[k + 1]), (us[i + 1], vk[k + 1]),
                                             (us[i + 1], vk[k]))):
                lp[uvl].uv = (uu, vv)
    if cap:
        for R_, uu in ((rings[0][::-1], us[0]), (rings[-1], us[-1])):
            f = bm.faces.new(R_)
            for lp in f.loops:
                lp[uvl].uv = (uu, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    return rig._link(bm, name, mat, outline=False)


# ===================================================================== 총통 (승자총통 권총)
def lotus_tex(W=256, H=256, n=2):
    """약통 무늬: 양 끝에서 가운데로 향한 연꽃잎 (분홍 -> 주홍 휘, 흰 테) 두 줄, 바탕 뇌록."""
    U, V = _grid(W, H)
    img = np.zeros((H, W, 3), np.float32) + C('green')
    for side in (0, 1):
        uu = U if side == 0 else 1 - U
        vv = np.mod(V * n + 0.5 * side, 1.0) - 0.5          # 꽃잎 가운데 0
        L = 0.48
        t = np.clip(uu / L, 0, 1)
        half = 0.46 * np.sqrt(np.clip(1 - t, 0, 1)) * (0.6 + 0.4 * np.sin(np.pi * np.clip(t * 1.3, 0, 1)))
        d = np.abs(vv) / np.maximum(half, 1e-3)              # 0 가운데 -> 1 테
        inside = (uu < L) & (d < 1)
        c = np.where((d < 0.45)[..., None], C('pink'),
             np.where((d < 0.72)[..., None], C('red'),
             np.where((d < 0.86)[..., None], C('red_d'), C('white'))))
        img = np.where(inside[..., None], c, img)
    _put(img, (U < 0.04) | (U > 0.96), 'white')
    return np.concatenate([img, np.ones((H, W, 1), np.float32)], -1)


def arm_pistol():
    bronze = hwi('bronze', ['cream', 'bronze_l', 'bronze', 'bronze_d'], edges=[0.04, 0.30, 0.70])
    ring = hwi('ring', ['white', 'ochre_l', 'bronze_l', 'bronze_d'], edges=[0.06, 0.30, 0.72])
    bore = flat('bore', 'ink', 1.0)
    red = hwi('cord', ['red_l', 'red', 'red_d'], edges=[0.35, 0.75])
    gold = hwi('gold', ['white', 'ochre_l', 'ochre', 'ochre_d'], edges=[0.06, 0.35, 0.75])
    X = lambda x: (x, 0, 0)
    # 통: 가는 청동 통 + 대나무 마디 같은 고리 줄
    rig.cyl(0.108, 1.0, X(0.5), axis='X', mat=bronze, n=24)
    for x in (0.17, 0.41, 0.65, 0.87):
        rig.cyl(0.134, 0.06, X(x), axis='X', mat=ring, n=24)
    rig.cyl(0.158, 0.12, X(0.97), axis='X', mat=ring, n=24)
    rig.cyl(0.072, 0.02, X(1.035), axis='X', mat=bore, n=16)
    # 약통 (불룩, 연꽃잎 칠) + 양 끝 고리
    lot = texmat('lotus', lotus_tex()[::-1], shade=0.9, rim='green_d', rim_at=0.86)
    secs = [(-0.52, 0.125), (-0.48, 0.16), (-0.39, 0.19), (-0.28, 0.2), (-0.17, 0.19), (-0.08, 0.16),
            (-0.04, 0.125)]
    tube_uv([(x, 0, 0) for x, r in secs], [r for x, r in secs], lot, n=24, side=(0, 0, 1), ulen=0.48,
            name='chamber')
    for x in (-0.52, -0.04):
        rig.cyl(0.142, 0.05, X(x), axis='X', mat=ring, n=24)
    # 불씨 구멍
    rig.cyl(0.034, 0.07, (-0.28, 0, 0.2), mat=ring, n=10)
    # 자루 꽂는 통 (뒤)
    rig.cyl(0.112, 0.26, X(-0.66), axis='X', mat=bronze, n=24, r2=0.104)
    for x in (-0.78, -0.57):
        rig.cyl(0.128, 0.045, X(x), axis='X', mat=ring, n=24)
    # 나무 자루: 머리초 칠 (휘 띠 + 뇌록 + 마름모), 아래로 꺾여 권총 손잡이
    hp2 = spline([(-0.74, 0.0), (-0.92, -0.05), (-1.06, -0.30), (-1.14, -0.68)], 6, False)
    hp = [(x, 0, z) for x, z in hp2]
    hl = sum(math.hypot(hp2[i + 1][0] - hp2[i][0], hp2[i + 1][1] - hp2[i][1]) for i in range(len(hp2) - 1))
    hr = [0.092 + 0.016 * (i / (len(hp) - 1)) ** 2 for i in range(len(hp))]
    tube_uv(hp, hr, texmat('handle', handle_tex()[::-1], shade=0.9), n=24, side=(0, 1, 0), ulen=hl, name='handle')
    # 자루 끝 쇠 + 매듭 + 붉은 술
    p1 = Vector(hp[-1])
    dvec = (p1 - Vector(hp[-2])).normalized()
    e0 = p1 - dvec * 0.02
    e1 = p1 + dvec * 0.07
    rig.limb(tuple(e0), tuple(e1), 0.112, 0.096, gold, n=20, smooth=True)
    knot = e1 + dvec * 0.05
    from weapons_a import ball
    ball(tuple(knot), 0.065, red, n=14, rings=8)
    rig.cyl(0.04, 0.05, tuple(knot + Vector((0, 0, -0.07))), mat=gold, n=14)
    top = knot + Vector((0, 0, -0.1))
    for k in range(7):
        a = math.radians(-36 + 12 * k)
        end = top + Vector((math.sin(a) * 0.15, -0.02 + 0.02 * (k % 2), -0.42 + abs(math.sin(a)) * 0.06))
        rig.limb(tuple(top), tuple(end), 0.03, 0.016, red, n=8, smooth=True)
    rig.cyl(0.066, 0.05, tuple(top + Vector((0, 0, -0.015))), mat=gold, n=16)


# ===================================================================== 용 (천장 그림)
D_PATH = [(0.50, 0.78), (0.12, 0.70), (-0.38, 0.52), (-0.60, 0.16), (-0.30, -0.10), (0.30, -0.12), (0.70, -0.36),
          (0.52, -0.72), (-0.06, -0.86), (-0.56, -0.74), (-0.80, -0.52)]


def d_radius(t):
    if t < 0.18:
        return 0.105 + (0.15 - 0.105) * t / 0.18
    if t < 0.55:
        return 0.15
    return 0.15 - (0.15 - 0.022) * ((t - 0.55) / 0.45) ** 1.2


def d_samples():
    pts = spline(D_PATH, 14, False)
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    L = sum(seg)
    cum = [0.0]
    for s_ in seg:
        cum.append(cum[-1] + s_)
    return pts, [c / L for c in cum]


def d_frame(pts, i):
    a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
    tx, tz = b[0] - a[0], b[1] - a[1]
    l = math.hypot(tx, tz) or 1
    tx, tz = tx / l, tz / l
    return (tx, tz), (tz, -tx)     # 접선, 등 쪽 (오른쪽 법선 = 관 v=0 쪽, side=-Y)


def H(o, s, pts):
    return [(o[0] + x * s, o[1] + z * s) for x, z in pts]


def leg(cv, pts, claw, ang, dark=False, grip=False):
    """가는 용 다리: 비늘 색 + 흰 테, 팔꿈치 주홍 불꽃, 매 발톱 넷."""
    fam = ('sky', 'sky_d') if not dark else ('sky_d', 'blue_d')
    sp = spline(pts, 8, False)
    ex, ez = pts[1]
    px, pz = pts[0]
    flames(cv, [((ex, ez), (ex + (ex - px) * 0.6 + 0.04, ez + (ez - pz) * 0.6 + 0.14), 0.04, 0.3, 0.3),
                ((ex, ez), (ex + (ex - px) * 0.8 - 0.02, ez + (ez - pz) * 0.8 + 0.02), 0.035, -0.3, -0.3)],
           ('red_l', 'red', 'red_d'))
    cv.paint(stroke(sp, 0.055, 0.035, 0.04), fam[0], bands=edge(None) + [(0.015, fam[1])])
    cx, cz = claw
    cv.paint(circle(claw, 0.045), fam[0], bands=edge(None))
    for k, da in enumerate((-55, -18, 18, 55)):
        a = math.radians(ang + da)
        L = 0.16 if abs(da) < 30 else 0.12
        mid = (cx + math.cos(a) * L * 0.55, cz + math.sin(a) * L * 0.55)
        a2 = a + math.radians(40 if grip else -25) * (1 if da >= 0 else -1) * (-1 if grip else 1)
        tip = (mid[0] + math.cos(a2) * L * 0.6, mid[1] + math.sin(a2) * L * 0.6)
        cv.paint(stroke(spline([claw, mid], 4, False), 0.026, 0.02), fam[0], bands=edge(None, white=0.007))
        cv.paint(stroke(spline([mid, tip], 3, False), 0.02, 0.003), 'white', bands=[(0.005, 'ink')])


def draw_dragon_back(cv):
    """뒤 판: 구름 · 먼 다리 · 등 지느러미 · 꼬리 불꽃."""
    cloud(cv, (-0.55, 1.02), 0.42, 'green', flip=True)
    cloud(cv, (1.00, -0.92), 0.40, 'red')
    cloud(cv, (1.10, 0.30), 0.30, 'blue', tail=False)
    pts, ts = d_samples()
    # 등 지느러미: 등 쪽 법선으로 뾰족한 주홍 불꽃 (꼬리로 갈수록 작게)
    fl = []
    for i in range(4, len(pts) - 6, 5):
        (tx, tz), (nx, nz) = d_frame(pts, i)
        r = d_radius(ts[i])
        b = (pts[i][0] + nx * r * 0.6, pts[i][1] + nz * r * 0.6)
        L = 0.10 + r * 0.6
        tip = (b[0] + nx * L + tx * L * 0.7, b[1] + nz * L + tz * L * 0.7)
        fl.append((b, tip, 0.03 + r * 0.25, 0.15, 0.2))
    flames(cv, fl, ('red_l', 'red', 'red_d'), core=False)
    e = pts[-1]
    flames(cv, [(e, (e[0] - 0.30, e[1] + 0.30), 0.06, 0.25, 0.3), (e, (e[0] - 0.36, e[1] + 0.02), 0.05, -0.2, -0.3),
                (e, (e[0] - 0.16, e[1] + 0.36), 0.045, 0.3, 0.3)], ('red_l', 'red', 'red_d'))
    leg(cv, [(-0.52, 0.30), (-0.86, 0.30), (-0.98, 0.04)], (-1.0, -0.02), -150, dark=True)
    leg(cv, [(0.02, -0.80), (-0.04, -1.08), (0.18, -1.20)], (0.24, -1.22), -40, dark=True)


def draw_dragon_front(cv):
    """앞 판: 머리 (갈기 · 뿔 · 수염 · 턱) · 가까운 다리 · 여의주."""
    pc = (0.30, 0.26)
    fl = []
    for k in range(6):
        a = math.radians(60 + k * 60)
        fl.append((pc, (pc[0] + math.cos(a) * 0.24 - math.sin(a) * 0.06, pc[1] + math.sin(a) * 0.24 + math.cos(a) * 0.06),
                   0.07, 0.25, 0.3))
    flames(cv, fl, ('ochre_l', 'orange', 'red'))
    cv.paint(circle(pc, 0.11), 'blue_p', bands=[(0.006, 'ink'), (0.012, 'white'), (0.025, 'blue_p'),
                                                 (0.02, 'blue_l')])
    cv.line(spiral(pc, 0.07, 0.0, 30, -1.1, 40), 0.012, 'white', 0.004)
    leg(cv, [(-0.36, 0.40), (-0.06, 0.40), (0.10, 0.20)], (0.20, 0.18), 10, grip=True)
    leg(cv, [(0.60, -0.26), (0.92, -0.14), (1.02, -0.36)], (1.06, -0.44), -60)
    # ----- 머리 (머리 기준점 o, 크기 s, 오른쪽을 봄)
    o, s = (0.42, 0.78), 0.70
    T = lambda pts: H(o, s, pts)
    mane = [((0.10, 0.20), (-0.75, 0.62), 0.16, 0.2, 0.2), ((0.05, 0.10), (-0.85, 0.20), 0.15, -0.15, -0.2),
            ((0.10, 0.0), (-0.60, -0.28), 0.12, -0.2, -0.25), ((0.20, 0.30), (-0.30, 0.86), 0.12, 0.25, 0.2),
            ((0.0, 0.05), (-0.40, -0.45), 0.09, -0.3, -0.3)]
    sh = union(*[flame(T([b])[0], T([t])[0], w * s, bd, hk) for b, t, w, bd, hk in mane])
    cv.paint(sh, 'green_d', bands=[(0.006, 'ink'), (0.016, 'red'), (0.008, 'white'), (0.03, 'green_l'),
                                   (0.035, 'green')])
    for dx, col in ((-0.10, 'cream'), (0.0, 'white')):
        beam = T([(0.30 + dx, 0.30), (0.18 + dx, 0.62), (-0.05 + dx, 0.90), (-0.30 + dx, 1.02)])
        t1 = T([(0.17 + dx, 0.64), (0.28 + dx, 0.92), (0.30 + dx, 1.06)])
        t2 = T([(-0.06 + dx, 0.90), (0.02 + dx, 1.10), (0.0 + dx, 1.22)])
        sh = union(stroke(spline(beam, 6, False), 0.045 * s, 0.014 * s, 0.035 * s),
                   stroke(spline(t1, 5, False), 0.03 * s, 0.01 * s), stroke(spline(t2, 5, False), 0.028 * s, 0.01 * s))
        cv.paint(sh, 'ochre_l', bands=[(0.006, 'ink'), (0.012, col)])
    cv.paint(P(T([(0.28, 0.03), (0.98, 0.13), (0.86, 0.02), (0.82, -0.10), (0.90, -0.24), (0.40, -0.13)]), 6),
             'red_d', bands=[(0.02, 'red')])
    cv.paint(stroke(spline(T([(0.45, -0.04), (0.80, -0.06), (1.08, -0.02), (1.18, 0.10), (1.12, 0.16)]), 8, False),
                    0.03 * s, 0.008 * s, 0.035 * s), 'red_l', bands=[(0.005, 'ink'), (0.008, 'pink')])
    jaw = P(T([(0.22, -0.02), (0.55, -0.10), (0.86, -0.20), (0.95, -0.27), (0.82, -0.32), (0.50, -0.26),
               (0.20, -0.14)]), 6)
    cv.paint(jaw, 'sky', bands=edge('sky_l'))
    beard = [((0.45, -0.24), (0.20, -0.62), 0.07, -0.2, -0.2), ((0.62, -0.28), (0.52, -0.66), 0.06, -0.25, -0.2),
             ((0.30, -0.16), (0.0, -0.50), 0.06, -0.2, -0.2)]
    sh = union(*[flame(T([b])[0], T([t])[0], w * s, bd, hk) for b, t, w, bd, hk in beard])
    cv.paint(sh, 'cream', bands=[(0.006, 'ink'), (0.012, 'white')])
    head = P(T([(-0.02, 0.05), (0.06, 0.30), (0.30, 0.40), (0.48, 0.32), (0.66, 0.27), (0.86, 0.25), (0.98, 0.33),
                (1.07, 0.27), (1.04, 0.12), (0.86, 0.08), (0.56, 0.05), (0.30, -0.02)]), 6)
    cv.paint(head, 'sky', bands=edge('sky_l'))
    for k in range(3):
        x = 0.58 + k * 0.1
        cv.line(spline(T([(x, 0.30), (x + 0.03, 0.22), (x + 0.0, 0.14)]), 4, False), 0.008, 'sky_d', 0.003)
    cv.paint(circle(T([(1.00, 0.24)])[0], 0.085 * s), 'red', bands=[(0.006, 'ink'), (0.01, 'white'), (0.02, 'red_l')])
    for x, l in ((0.55, 0.13), (0.88, 0.12)):
        cv.paint(poly(T([(x - 0.05, 0.065), (x + 0.04, 0.07), (x + 0.005, 0.065 - l)])), 'white',
                 bands=[(0.004, 'ink')])
    for x, l in ((0.50, 0.11), (0.80, 0.10)):
        cv.paint(poly(T([(x - 0.04, -0.10), (x + 0.04, -0.13), (x + 0.01, -0.10 + l)])), 'white',
                 bands=[(0.004, 'ink')])
    ec = T([(0.36, 0.25)])[0]
    cv.paint(circle(ec, 0.075 * s), 'white', bands=[(0.007, 'ink'), (0.01, 'red')])
    cv.paint(circle((ec[0] + 0.012, ec[1]), 0.034 * s), 'ink', bands=[(0.006, 'ochre')])
    brow = [((0.22, 0.32), (0.05, 0.56), 0.07, -0.25, -0.3), ((0.40, 0.36), (0.12, 0.62), 0.06, -0.25, -0.3)]
    sh = union(*[flame(T([b])[0], T([t])[0], w * s, bd, hk) for b, t, w, bd, hk in brow])
    cv.paint(sh, 'green', bands=[(0.006, 'ink'), (0.01, 'white'), (0.02, 'green_l')])
    cv.paint(stroke(spline(T([(0.95, 0.20), (1.18, 0.40), (1.05, 0.70), (0.70, 0.86), (0.30, 1.02)]), 8, False),
                    0.02, 0.004), 'white', bands=[(0.005, 'ink')])
    cv.paint(stroke(spline(T([(0.92, 0.10), (1.22, 0.02), (1.30, -0.22), (1.18, -0.50)]), 8, False), 0.018, 0.004),
             'white', bands=[(0.005, 'ink')])


def preview_dragon(path):
    cv = Canvas(-1.3, -1.45, 1.5, 1.6, ppu=260)
    draw_dragon_back(cv)
    pts, ts = d_samples()
    cv.paint(stroke(pts, 0.105, 0.022, 0.15), 'sky', bands=edge('sky_l'))
    draw_dragon_front(cv)
    cv.save(path)


def arm_dragon():
    cvb = Canvas(-1.4, -1.5, 1.6, 1.7)
    draw_dragon_back(cvb)
    to_plane(cvb, 0.6, 'dragon_back')
    pts, ts = d_samples()
    body = texmat('dragon_scales', scale_tex()[::-1], shade=1.0)
    tube_uv([(x, 0.0, z) for x, z in pts], [d_radius(t) for t in ts], body, n=24, sq=0.7, side=(0, -1, 0), ukr=2.2,
           name='dragon_body')
    cvf = Canvas(-1.4, -1.5, 1.6, 1.7)
    draw_dragon_front(cvf)
    to_plane(cvf, -0.6, 'dragon_front')


# ===================================================================== Blender 쪽
def arm_su_wolf():
    cv = Canvas(-1.2, -0.1, 1.45, 2.0)
    draw_wolf(cv)
    to_plane(cv, 0.0, 'wolf')


WEAPONS = {
    'arm_su_wolf': (arm_su_wolf, (0, 0), NAVY),
    'arm_dragon': (arm_dragon, (0, 0), NAVY),
    'arm_pistol': (arm_pistol, (8, 14), NAVY, 10),
}
