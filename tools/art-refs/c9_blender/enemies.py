"""c9 적 16: 토큰(tok_*) 8 + 생물(beast_*) 8. 무기와 같은 장비(rig.py)로.

좌표: X = 화면 오른쪽, Y = 화면 위쪽(먼 쪽), -Y = 화면 아래(방어선 · 카메라 쪽), Z = 위.
게임 모양 좌표 (x, y 아래로) -> 여기 (x, -y). 반지름 1 = 게임 반지름.
카메라는 앞(-Y) 높이에서 내려다봄: 토큰 60°, 생물 57°. 해는 무기와 같은 카메라 기준 왼쪽 위.
위를 향한 면이 '밝음' 단에 들어가므로, 갈래 색을 밝음 단으로 두고 바탕 · 그늘을 그 아래로 내린다.
ENEMIES[id] = (build, view(고도°, 방위°), 외곽선 색, 긴 변 px)
"""
import math, colorsys
from mathutils import Vector
from rig import (toon, glow, box, cyl, prism, hull, limb, chunk, torus, loft, rock, rivets, hex3, _hsv_shift,
                 NAVY, BROWN)

def V(*a):
    return Vector(a)

def hexs(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(c * 255))) for c in rgb)

def kind(name, color, base_k=0.80, sh_k=0.50, **kw):
    """갈래 색 재질: 밝음 = 갈래 색, 바탕 = 조금 어둡게, 그늘 = 남보라 쪽으로 어둡게."""
    c = hex3(color)
    base = _hsv_shift(c, 0.72, 0.02, 1.04, base_k)
    sh = _hsv_shift(c, 0.72, 0.05, 1.10, sh_k)
    return toon(name, hexs(base), shadow=hexs(sh), light=color, **kw)

def ngon(n, r, rot=0.0):
    """게임 polygon(n, r, rot) 과 같은 꼭짓점 (y 를 뒤집어 여기 좌표로)."""
    return [(math.cos(rot + 2 * math.pi * i / n) * r, -math.sin(rot + 2 * math.pi * i / n) * r) for i in range(n)]

def shrink(pts, k, c=None):
    if c is None:
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    return [(c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k) for p in pts]

def solid(pts, h, ch, mat, z0=0.0, bot=0.97, top=None, name='solid', **kw):
    """다각형 윤곽을 세운 모따기 덩어리: 아래 살짝 좁게, 윗면은 ch 만큼 안으로."""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n
    r = max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)
    k = top if top is not None else max(0.2, 1 - ch / r)
    P = []
    for x, y in shrink(pts, bot):
        P.append((x, y, z0))
    for x, y in pts:
        P.append((x, y, z0 + h - ch))
    for x, y in shrink(pts, k):
        P.append((x, y, z0 + h))
    return hull(P, mat, name=name, **kw)

def seg(p0, p1, w, z, mat, h=0.012, name='seg'):
    """윗면 위 가는 선 (금 · 이음), 외곽선 없음."""
    p0, p1 = V(*p0), V(*p1)
    d = p1 - p0
    ang = math.degrees(math.atan2(d.y, d.x))
    m = (p0 + p1) / 2
    return box((d.length, w, h), (m.x, m.y, z), rot=(0, 0, ang), mat=mat, bevel=0, name=name, outline=False)

def crack(pts, w, z, mat):
    for a, b in zip(pts, pts[1:]):
        seg(a, b, w, z, mat)

def ring_pts(n, r, z, rot=0.0, sq=(1.0, 1.0)):
    return [(math.cos(rot + 2 * math.pi * i / n) * r * sq[0], math.sin(rot + 2 * math.pi * i / n) * r * sq[1], z)
            for i in range(n)]

# ===================================================================== 토큰
def tok_normal():
    # 이 빠진 돌/쇠 덩어리 + 빛나는 가는 눈
    red = kind('red', '#ff4d6d', panel=('x', 0.85, 0.022, 0.42))
    dark = toon('slot', '#2a1018', hl=False)
    crackm = toon('crackn', '#6e1a2c', hl=False)
    eye = glow('eye_n', '#ffd27a', core='#fff6dc')
    s = 0.85
    pts = [(-s, -s), (s * 0.55, -s), (s, -s * 0.62), (s, s * 0.7), (s * 0.7, s), (-s, s)]  # 앞 오른쪽 · 뒤 오른쪽 이 빠짐
    solid(pts, 0.55, 0.13, red, bevel=0.012)
    # 위 모서리 작은 깨짐 (왼쪽 뒤)
    hull([(-s * 0.98, s * 0.98, 0.43), (-s * 0.6, s * 0.98, 0.43), (-s * 0.98, s * 0.6, 0.43),
          (-s * 0.98, s * 0.98, 0.3)], toon('chip', '#7b2034', light='#a83048', hl=False), outline=False)
    box((1.02, 0.2, 0.03), (0.0, -0.3, 0.555), mat=dark, bevel=0, outline=False)
    box((0.86, 0.075, 0.04), (0.0, -0.3, 0.56), mat=eye, bevel=0, outline=False)
    crack([(0.3, 0.72), (0.18, 0.42), (0.36, 0.2)], 0.04, 0.556, crackm)
    crack([(-0.7, 0.1), (-0.48, 0.16), (-0.42, 0.4)], 0.035, 0.556, crackm)

def tok_explosive():
    # 화약통 원반: 통널 이음 · 쇠 테 둘 · 가운데 쇠 마개 + 도화선 불씨
    org = kind('org', '#ff9a3c', panel=('x', 0.3, 0.022, 0.15))
    iron = toon('iron', '#3d3936', shadow='#1c1a1b', light='#625a52', spec=0.35)
    cap = toon('cap', '#4a3a2e', shadow='#24191a', light='#6b5442')
    spark = glow('spark', '#ffd860', core='#fffbe8')
    oct8 = ngon(8, 1.0, math.pi / 8)
    solid(oct8, 0.6, 0.11, org, bevel=0.012)
    for z0 in (0.1, 0.36):
        solid(shrink(oct8, 1.035), 0.11, 0.0, iron, z0=z0, bot=1.0, top=1.0)
    cyl(0.33, 0.08, (0, 0, 0.62), mat=cap, n=8, smooth=False, bevel=0.01)
    for a in range(0, 360, 90):
        r = math.radians(a + 45)
        cyl(0.035, 0.03, (math.cos(r) * 0.24, math.sin(r) * 0.24, 0.67), mat=toon('rv', '#a99a84', spec=0.5),
            n=6, smooth=False, outline=False)
    limb((0, 0, 0.64), (0.04, 0.02, 0.8), 0.05, 0.04, toon('fuse', '#3a2a1e'), n=5)
    hull([(0.04 + x, 0.02 + y, 0.84 + z) for x, y, z in
          ((0.11, 0, 0), (-0.11, 0, 0), (0, 0.11, 0), (0, -0.11, 0), (0, 0, 0.1), (0, 0, -0.06))], spark)

def tok_rusher():
    # 놋쇠 화살촉: 가운데 등줄 · 뒤 소켓, 아래(방어선)를 향함
    brass = kind('brass_y', '#ffe14d', base_k=0.78, spec=0.45)
    dark = toon('sock', '#3b3018', shadow='#1d170d', light='#5c4a24')
    tri = [(0, -1.0), (-0.92, 0.7), (0.92, 0.7)]
    P = [(x, y, 0.0) for x, y in shrink(tri, 0.96)] + [(x, y, 0.13) for x, y in tri]
    P += [(0, -0.86, 0.3), (0, 0.5, 0.46), (-0.3, 0.62, 0.3), (0.3, 0.62, 0.3)]
    hull(P, brass, bevel=0.01)
    box((0.36, 0.16, 0.22), (0, 0.66, 0.2), mat=dark, bevel=0.015)
    for sx in (-1, 1):
        cyl(0.03, 0.03, (sx * 0.5, 0.48, 0.25), mat=toon('rvy', '#fff1b8', spec=0.6), n=6, smooth=False,
            outline=False)

def tok_armored():
    # 두꺼운 리벳 강철 테 + 안쪽 판
    plate = kind('bluep', '#4d7cff', base_k=0.78, panel=('y', 0.5, 0.025, 0.25))
    rim = kind('bluer', '#5f8cff', base_k=0.74)
    rv = toon('rvb', '#d5ddf0', spec=0.6)
    s = 0.85
    sq = [(-s, -s), (s, -s), (s, s), (-s, s)]
    solid(sq, 0.5, 0.06, plate, bevel=0.01)
    w = 0.3
    for (cx, cy, sx, sy) in ((0, -s + w / 2, 2 * s, w), (0, s - w / 2, 2 * s, w),
                             (-s + w / 2, 0, w, 2 * s - 2 * w), (s - w / 2, 0, w, 2 * s - 2 * w)):
        box((sx, sy, 0.16), (cx, cy, 0.53), mat=rim, bevel=0.035)
    k = s - w / 2
    for p0, p1 in (((-k, -k), (k, -k)), ((-k, k), (k, k)), ((-k, -k + 0.42), (-k, k - 0.42)),
                   ((k, -k + 0.42), (k, k - 0.42))):
        n = 3 if p0[1] == p1[1] else 2
        rivets((*p0, 0.62), (*p1, 0.62), n, rv, r=0.05, axis='Z')

def tok_shielded():
    # 마름모 수정 + 둘레 고리 띠
    cry = kind('cyan', '#3cf0e0', base_k=0.74)
    band = toon('band', '#1f6f73', shadow='#0f3540', light='#9ff7ee', spec=0.5)
    dia = ngon(4, 1.0, -math.pi / 2)
    P = [(x, y, 0.0) for x, y in shrink(dia, 0.9)] + [(x, y, 0.26) for x, y in dia]
    P += [(x, y, 0.62) for x, y in shrink(dia, 0.38)]
    hull(P, cry, bevel=0.008)
    torus(0.8, 0.065, (0, 0, 0.3), mat=band, n=24, m=5)

def tok_splitter():
    # 육각 수정: 가운데서 세 쪽으로 갈라질 이음 (틈 안에 빛)
    pur = kind('pur', '#b05cff', base_k=0.76)
    core = glow('core_ps', '#c98cff', core='#e8d0ff')
    hx = ngon(6, 1.0, 0.0)
    cyl(0.62, 0.34, (0, 0, 0.17), mat=core, n=6, smooth=False, outline=False)
    for i in (0, 2, 4):
        piece = [(0.0, 0.0), hx[i], hx[(i + 1) % 6], hx[(i + 2) % 6]]
        c = (sum(p[0] for p in piece) / 4, sum(p[1] for p in piece) / 4)
        pp = shrink(piece, 0.935, c)
        P = [(x, y, 0.0) for x, y in shrink(pp, 0.95, c)] + [(x, y, 0.3) for x, y in pp]
        P += [(x, y, 0.5) for x, y in shrink(pp, 0.55, c)]
        hull(P, pur, bevel=0.008)

def tok_splitling():
    # 작은 조각: 아래를 향한 세모 파편
    lav = kind('lav', '#d49cff', base_k=0.76)
    tri = [(0, -1.0), (-0.92, 0.7), (0.92, 0.7)]
    P = [(x, y, 0.0) for x, y in shrink(tri, 0.95)] + [(x, y, 0.16) for x, y in tri]
    P += [(0.12, 0.05, 0.62)]
    hull(P, lav, bevel=0.01)

def tok_boss():
    # 왕관 팔각 핵: 짙은 진홍 몸 · 금 테 · 꼭짓점마다 금 뿔 · 가운데 빛나는 마름모 핵
    crim = toon('crim', '#7a1830', shadow='#330a18', light='#b02a44', panel=('xy', 0.5, 0.02, 0.25))
    gold = toon('gold', '#c4913a', shadow='#5e3a1e', light='#f0c35a', spec=0.6)
    dark = toon('crimd', '#4a0f1e', shadow='#22060f', light='#6e1a2c')
    core = glow('core_b', '#ffb347', core='#fff2c8')
    oct8 = ngon(8, 1.0, math.pi / 8)
    solid(shrink(oct8, 0.9), 0.5, 0.08, crim, bevel=0.012)
    solid(shrink(oct8, 0.93), 0.12, 0.0, gold, z0=0.12, bot=1.0, top=1.0)
    for i, (x, y) in enumerate(ngon(8, 1.0, 0.0)):
        d = V(x, y, 0).normalized()
        b = d * 0.72
        n = V(-d.y, d.x, 0)
        tip = d * (1.04 if i % 2 == 0 else 0.92)
        hull([tuple(b + n * 0.13 + V(0, 0, 0.42)), tuple(b - n * 0.13 + V(0, 0, 0.42)),
              tuple(b + V(0, 0, 0.56)), tuple(b - d * 0.1 + V(0, 0, 0.42)),
              tuple(tip + V(0, 0, 0.62 if i % 2 == 0 else 0.55))], gold)
    solid(ngon(8, 0.5, math.pi / 8), 0.68, 0.08, dark, bevel=0.01)
    dia = ngon(4, 0.36, -math.pi / 2)
    hull([(x, y, 0.66) for x, y in dia] + [(0, 0, 0.84)], core)

# ===================================================================== 생물
def beast_normal():
    # 벽돌 골렘: 넓은 어깨 덩어리 · 묻힌 머리 · 가는 눈 하나 · 주먹 둘
    red = kind('redb', '#ff4d6d', base_k=0.78, sh_k=0.52, panel=('xz', 0.26, 0.022, 0.08))
    red2 = kind('redb2', '#e8435f', base_k=0.74, sh_k=0.48)
    dark = toon('stone_d', '#3a2228', shadow='#1c1014', light='#5a343c')
    eye = glow('eye_n', '#ffd27a', core='#fff6dc')
    for sx in (-1, 1):
        chunk((sx * 0.3, 0.1, 0.2), (0.34, 0.4, 0.4), dark, bevel=0.012)
    chunk((0, 0.14, 0.78), (1.08, 1.0, 0.82), red, top=(1.12, 1.0), bot=(0.78, 0.8), shift=(0, 0.08), bevel=0.03)
    # 등 위 깨진 돌 혹 둘 (어깨 덩어리)
    for sx in (-1, 1):
        chunk((sx * 0.34, 0.36, 1.24), (0.32, 0.36, 0.16), dark, top=(0.6, 0.6), bevel=0.01)
    chunk((0, -0.26, 1.24), (0.6, 0.56, 0.4), red2, top=(0.82, 0.8), bevel=0.02)
    box((0.44, 0.04, 0.08), (0, -0.545, 1.24), mat=toon('slotb', '#2a1018', hl=False), bevel=0, outline=False)
    box((0.36, 0.05, 0.04), (0, -0.555, 1.24), mat=eye, bevel=0, outline=False)
    for sx in (-1, 1):
        limb((sx * 0.5, 0.06, 1.0), (sx * 0.62, -0.26, 0.66), 0.17, 0.15, red2, n=5)
        chunk((sx * 0.62, -0.42, 0.48), (0.38, 0.42, 0.4), red, top=(0.85, 0.85), bevel=0.02, seed=1)

def beast_explosive():
    # 뒤뚱 화약통: 팔각 통 몸 · 쇠 테 · 가는 눈 · 머리 위 불붙은 도화선
    org = kind('orgb', '#ff9a3c', base_k=0.78, sh_k=0.52, panel=('x', 0.22, 0.02, 0.06))
    iron = toon('ironb', '#3d3936', shadow='#1c1a1b', light='#625a52', spec=0.35)
    leg = toon('legb', '#4a3426', shadow='#22171a', light='#6e4e38')
    eye = glow('eye_o', '#fff0a0', core='#ffffff')
    spark = glow('spark', '#ffd860', core='#fffbe8')
    rot = 0  # 뒤뚱 기울기는 아래 squash 대신 위치로
    loft([((0, 0, 0.22), 0.52, 0.52), ((0, 0, 0.36), 0.64, 0.64), ((0, 0, 0.82), 0.66, 0.66),
          ((0, 0, 1.08), 0.52, 0.52)], org, n=8, axis='Z')
    for z in (0.42, 0.88):
        loft([((0, 0, z - 0.035), 0.69, 0.69), ((0, 0, z + 0.035), 0.69, 0.69)], iron, n=8, axis='Z')
    cyl(0.22, 0.05, (0, 0, 1.1), mat=iron, n=8, smooth=False)
    box((0.48, 0.05, 0.1), (0, -0.64, 0.66), mat=toon('slote', '#24160e', hl=False), bevel=0, outline=False)
    box((0.4, 0.05, 0.045), (0, -0.655, 0.66), mat=eye, bevel=0, outline=False)
    # 다리: 한쪽 앞, 한쪽 뒤 (뒤뚱)
    for sx, fy in ((-1, -0.22), (1, 0.12)):
        limb((sx * 0.3, 0.0, 0.3), (sx * 0.36, fy, 0.1), 0.14, 0.12, leg, n=5)
        chunk((sx * 0.37, fy - 0.06, 0.07), (0.3, 0.36, 0.14), leg, top=(0.8, 0.8))
    for sx in (-1, 1):
        limb((sx * 0.62, 0.0, 0.7), (sx * 0.84, -0.12, 0.5), 0.1, 0.08, leg, n=5)
    limb((0, 0, 1.12), (0.05, -0.04, 1.3), 0.05, 0.045, toon('fuse', '#3a2a1e'), n=5)
    limb((0.05, -0.04, 1.3), (0.14, -0.04, 1.42), 0.045, 0.04, toon('fuse', '#3a2a1e'), n=5)
    hull([(0.15 + x, -0.04 + y, 1.46 + z) for x, y, z in
          ((0.1, 0, 0), (-0.1, 0, 0), (0, 0.1, 0), (0, -0.1, 0), (0, 0, 0.11), (0, 0, -0.06))], spark)

def beast_rusher():
    # 쐐기 딱정벌레: 앞(아래)으로 뾰족한 등딱지 · 집게턱 · 짧은 다리
    shell = kind('shell_y', '#ffe14d', base_k=0.78, sh_k=0.5, spec=0.4)
    dark = toon('chitin', '#3b3018', shadow='#1d170d', light='#5c4a24')
    P = [(0, -1.0, 0.18), (-0.72, 0.62, 0.2), (0.72, 0.62, 0.2), (-0.52, 0.86, 0.22), (0.52, 0.86, 0.22),
         (0, -0.92, 0.06), (-0.66, 0.6, 0.06), (0.66, 0.6, 0.06), (0, 0.8, 0.06),
         (0, 0.62, 0.66), (-0.34, 0.5, 0.5), (0.34, 0.5, 0.5), (0, -0.6, 0.36)]
    hull(P, shell, bevel=0.01)
    # 등 가운데 이음 (딱지 둘): 등줄 위에 얇은 띠
    hull([(-0.025, -0.62, 0.37), (0.025, -0.62, 0.37), (-0.025, 0.62, 0.675), (0.025, 0.62, 0.675),
          (0, -0.62, 0.34), (0, 0.62, 0.64)], dark, outline=False)
    for sx in (-1, 1):
        limb((sx * 0.1, -0.86, 0.12), (sx * 0.3, -1.14, 0.1), 0.06, 0.02, dark, n=4)
        for y, ex in ((-0.3, 0.72), (0.1, 0.82), (0.45, 0.8)):
            limb((sx * 0.4, y, 0.12), (sx * ex, y - 0.08, 0.06), 0.045, 0.03, dark, n=4)
            limb((sx * ex, y - 0.08, 0.06), (sx * (ex + 0.14), y + 0.02, 0.0), 0.03, 0.015, dark, n=4)

def beast_armored():
    # 파란 등딱지 짐승: 넓고 낮은 판 껍질 · 두꺼운 테 · 무거운 이마
    shell = kind('shell_b', '#4d7cff', base_k=0.76, sh_k=0.5, panel=('xy', 0.42, 0.028, 0.21))
    rimm = kind('rim_b', '#3d66e0', base_k=0.7, sh_k=0.45)
    dark = toon('hide_b', '#26304a', shadow='#11162a', light='#3e4c70')
    eye = glow('eye_b', '#bfe4ff', core='#ffffff')
    rv = toon('rvb', '#d5ddf0', spec=0.6)
    def rsq(s, z, cut=0.25):
        return [(sx * s, sy * s * (1 - cut), z) for sx in (-1, 1) for sy in (-1, 1)] + \
               [(sx * s * (1 - cut), sy * s, z) for sx in (-1, 1) for sy in (-1, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            chunk((sx * 0.62, sy * 0.55 - 0.05, 0.12), (0.34, 0.34, 0.24), dark)
    hull(rsq(0.86, 0.22) + rsq(0.74, 0.62) + rsq(0.42, 0.86, 0.3), shell, bevel=0.012)
    hull(rsq(0.96, 0.18) + rsq(0.96, 0.34), rimm, bevel=0.015)
    for i in range(16):
        a = 2 * math.pi * (i + 0.5) / 16
        r = 0.9 / max(abs(math.cos(a)), abs(math.sin(a))) ** 0.25
        x, y = math.cos(a) * 0.9, math.sin(a) * 0.9
        cyl(0.04, 0.03, (x, y, 0.35), mat=rv, n=6, smooth=False, outline=False)
    chunk((0, -0.96, 0.32), (0.56, 0.3, 0.3), dark, top=(0.8, 0.7), shift=(0, 0.04), bevel=0.015)
    box((0.62, 0.22, 0.1), (0, -0.92, 0.48), mat=rimm, bevel=0.025)
    for sx in (-1, 1):
        box((0.1, 0.03, 0.04), (sx * 0.13, -1.115, 0.34), mat=eye, bevel=0, outline=False)

def beast_shielded():
    # 청록 수정 파수꾼: 길쭉한 마름모 몸 · 옆 조각 둘 · 둘레 옅은 고리
    cry = kind('cyanb', '#3cf0e0', base_k=0.74, sh_k=0.48)
    shard = kind('cyanb2', '#35d6c8', base_k=0.7, sh_k=0.44)
    halo = glow('halo', '#6fdcd2')
    core = glow('core_c', '#e8fffc', core='#ffffff')
    # 넓적한 쌍뿔 수정: 윗면 넷이 위를 향해 밝음 단에 들어가게 (세운 수정은 57° 에서 어둡고 납작해짐)
    hull([(0, 0.08, 1.42), (0, 0, 0.28), (-0.78, 0, 0.82), (0.78, 0, 0.82), (0, -0.62, 0.82), (0, 0.62, 0.82),
          (-0.16, -0.12, 1.36), (0.16, -0.12, 1.36)], cry, bevel=0.008)
    hull([(0, -0.6, 0.86), (-0.1, -0.56, 0.78), (0.1, -0.56, 0.78), (0, -0.5, 0.66)], core, outline=False)
    for sx in (-1, 1):
        c = V(sx * 0.98, 0.04, 0.86)
        hull([tuple(c + V(0, 0, 0.3)), tuple(c + V(0, 0, -0.24)), tuple(c + V(sx * 0.15, 0, 0)),
              tuple(c + V(-sx * 0.1, 0, 0)), tuple(c + V(0, -0.15, 0.03)), tuple(c + V(0, 0.15, 0.03))], shard)
    torus(1.02, 0.028, (0, 0, 0.8), mat=halo, n=32, m=4, outline=False)

def beast_splitter():
    # 보라 수정 무리: 낮은 진흙 몸 위 육각 수정 셋 (죽으면 셋으로)
    pur = kind('purb', '#b05cff', base_k=0.76, sh_k=0.5)
    slime = toon('slime', '#4f2a78', shadow='#241338', light='#7a46b0')
    core = glow('core_ps', '#c98cff', core='#e8d0ff')
    rock((0, 0.02, 0.2), (1.75, 1.45, 0.44), slime, seed=4, n=22, flat=0.25)
    hull([(x * 0.3, y * 0.3 - 0.12, 0.36) for x, y in ngon(6, 1, 0)] + [(0, -0.12, 0.46)], core, outline=False)
    def crystal(base, tipv, r, n=6):
        b = V(*base); t = V(*tipv)
        ax = (t - b).normalized()
        mid = b + (t - b) * 0.68
        limb(tuple(b), tuple(mid), r, r, pur, n=n, phase=0.0)
        hull([tuple(p) for p in __import__('rig')._ring(mid, ax, r, n, 0.0)] + [tuple(t)], pur)
    crystal((0, 0.2, 0.2), (0, 0.32, 1.45), 0.27)
    crystal((-0.5, -0.22, 0.2), (-0.82, -0.36, 1.0), 0.22)
    crystal((0.5, -0.22, 0.2), (0.82, -0.36, 1.0), 0.22)

def beast_splitling():
    # 작은 조각 벌레: 앞(아래)으로 뾰족한 파편 + 가는 다리 넷
    lav = kind('lavb', '#d49cff', base_k=0.76, sh_k=0.5)
    dark = toon('legp', '#3a2450', shadow='#1a1026', light='#5a3a78')
    hull([(0, -1.0, 0.26), (-0.62, 0.5, 0.26), (0.62, 0.5, 0.26), (0, -0.86, 0.14), (-0.5, 0.44, 0.12),
          (0.5, 0.44, 0.12), (0.06, 0.12, 0.84), (-0.16, 0.36, 0.56), (0.24, 0.3, 0.56)], lav, bevel=0.01)
    for sx in (-1, 1):
        for y, ex in ((-0.3, 0.7), (0.28, 0.78)):
            limb((sx * 0.3, y, 0.2), (sx * ex, y - 0.06, 0.2), 0.05, 0.035, dark, n=4)
            limb((sx * ex, y - 0.06, 0.2), (sx * (ex + 0.08), y - 0.1, 0.0), 0.035, 0.015, dark, n=4)

def beast_boss():
    # 전쟁군주 구조물: 넓은 몸통 · 가슴 핵 · 금 테 어깨 · 왕관 머리 · 큰 쇠 주먹
    crim = toon('crimb', '#7a1830', shadow='#330a18', light='#b02a44', panel=('xz', 0.34, 0.02, 0.1))
    gold = toon('goldb', '#c4913a', shadow='#5e3a1e', light='#f0c35a', spec=0.6)
    iron = toon('ironk', '#3a3036', shadow='#1a1418', light='#5e4e56', spec=0.4, panel=('z', 0.14, 0.018))
    dark = toon('crimd', '#4a0f1e', shadow='#22060f', light='#6e1a2c')
    core = glow('core_b', '#ffb347', core='#fff2c8')
    eye = glow('eye_k', '#ffcf55', core='#fff6dc')
    for sx in (-1, 1):
        limb((sx * 0.42, 0.12, 0.62), (sx * 0.5, 0.02, 0.2), 0.24, 0.22, iron, n=6)
        chunk((sx * 0.52, -0.06, 0.1), (0.46, 0.56, 0.2), dark, top=(0.8, 0.8))
    chunk((0, 0.1, 1.02), (1.5, 0.96, 1.0), crim, top=(1.16, 1.06), bot=(0.66, 0.78), shift=(0, 0.08), bevel=0.03)
    box((1.12, 0.08, 0.12), (0, -0.37, 0.66), mat=gold, bevel=0.02)
    hull([(0, -0.57, 1.36), (0, -0.62, 0.92), (-0.24, -0.56, 1.14), (0.24, -0.56, 1.14), (0, -0.42, 1.14)],
         gold, bevel=0.01)
    hull([(0, -0.62, 1.31), (0, -0.66, 0.97), (-0.17, -0.61, 1.14), (0.17, -0.61, 1.14), (0, -0.5, 1.14)], core,
         outline=False)
    # 머리 + 왕관
    chunk((0, -0.08, 1.66), (0.5, 0.48, 0.36), dark, top=(0.86, 0.86), bevel=0.015)
    box((0.34, 0.04, 0.05), (0, -0.33, 1.66), mat=eye, bevel=0, outline=False)
    hull(ring_pts(8, 0.3, 1.82, math.pi / 8) + ring_pts(8, 0.3, 1.9, math.pi / 8), gold)
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 38)
        b = V(math.cos(a) * 0.27, math.sin(a) * 0.27 - 0.02, 1.88)
        hull([tuple(b + V(0.07, 0, 0)), tuple(b + V(-0.07, 0, 0)), tuple(b + V(0, 0.07, 0)),
              tuple(b + V(0, -0.05, 0)), tuple(b + V(0, -0.03, 0.2 if i == 2 else 0.15))], gold)
    # 어깨 갑 + 뿔
    for sx in (-1, 1):
        chunk((sx * 0.84, 0.1, 1.42), (0.56, 0.84, 0.42), crim, top=(0.82, 0.86), bevel=0.02)
        hull([(sx * 0.56, -0.34, 1.28), (sx * 1.12, -0.34, 1.28), (sx * 0.56, -0.3, 1.38), (sx * 1.12, -0.3, 1.36),
              (sx * 0.56, 0.52, 1.38), (sx * 1.12, 0.52, 1.36), (sx * 0.56, -0.37, 1.24), (sx * 1.12, -0.37, 1.22)],
             gold)
        hull([(sx * 0.8, 0.12, 1.6), (sx * 0.98, 0.12, 1.6), (sx * 0.89, 0.26, 1.6), (sx * 0.89, 0.0, 1.6),
              (sx * 1.0, 0.24, 2.12)], gold)
        limb((sx * 0.86, 0.1, 1.2), (sx * 0.94, -0.24, 0.74), 0.2, 0.18, iron, n=6)
        chunk((sx * 0.94, -0.38, 0.56), (0.46, 0.5, 0.46), iron, top=(0.86, 0.86), bevel=0.02)
        box((0.38, 0.06, 0.08), (sx * 0.94, -0.645, 0.66), mat=gold, bevel=0.01, outline=False)
    # 등 뒤 깃대 뿔 셋 (위로 솟아 덩치 · 세로 비율)
    for x, hgt in ((-0.32, 2.3), (0.0, 2.55), (0.32, 2.3)):
        hull([(x - 0.09, 0.5, 1.5), (x + 0.09, 0.5, 1.5), (x, 0.62, 1.5), (x, 0.4, 1.5), (x, 0.62, hgt)], dark)

ENEMIES = {}
for _k, _r in (('normal', 0), ('explosive', 0), ('rusher', 0), ('armored', 0), ('shielded', 0),
               ('splitter', 0), ('splitling', 0), ('boss', 0)):
    _size = 256 if _k == 'boss' else 128
    ENEMIES['tok_' + _k] = (globals()['tok_' + _k], (60, 0), NAVY, _size)
    ENEMIES['beast_' + _k] = (globals()['beast_' + _k], (57, 0), NAVY, _size)
