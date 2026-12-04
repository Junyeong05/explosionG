"""c11 nouveau 샘플: 빛 정령 (정령) · 독나방 떼 (떼) · 달빛 기둥 (공중) — 무하 석판화 · 라리크 보석.

좌표: X = 오른쪽, Z = 위. 모두 XZ 평면의 납작한 면 · 띠, 카메라는 정면 (0°, 0°).
층: y 가 작을수록 앞 (카메라는 -Y 에 있음). 후광 y=0.5 .. 0.47, 날개 0.3, 몸 0 .. -0.03, 손 선 -0.06.
점 목록의 (x, z, 1) 은 꺾인 점 (매끈하게 잇지 않음).
"""
import math
import bmesh
from rig import _link, NAVY
from style_nouveau import (C, LINE, GOLD, GOLD2, IVORY, CREAM, SAGE, SAGE_D, ROSE, ROSE_D, TEAL, TEAL_D, TEAL_L,
                           SKIN, HAIR, HAIR_D, MAUVE, NIGHT, NIGHT_D, OPAL)


# ------------------------------------------------------------------ 곡선 · 면 · 띠
def curve(pts, n=10, closed=False):
    """Hermite (Catmull-Rom) 로 이은 점들. 반환 [(x, z, u)] (u = 조절점 번호 + t)."""
    P = [(p[0], p[1]) for p in pts]
    cor = [len(p) > 2 and p[2] for p in pts]
    m = len(P)

    def tan(i):
        if cor[i]:
            return (0.0, 0.0)
        if closed:
            a, b = P[(i - 1) % m], P[(i + 1) % m]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, m - 1)]
        return ((b[0] - a[0]) * 0.5, (b[1] - a[1]) * 0.5)

    segs = m if closed else m - 1
    out = []
    for i in range(segs):
        j = (i + 1) % m
        p0, p1, m0, m1 = P[i], P[j], tan(i), tan(j)
        for k in range(n):
            t = k / n
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
            out.append((h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0],
                        h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1], i + t))
    if not closed:
        out.append((P[-1][0], P[-1][1], float(m - 1)))
    return out


def fill(pts, col, y=0.0, n=8, name='fig'):
    """닫힌 윤곽 -> 납작한 면 하나 (col = hex)."""
    c = curve(pts, n, closed=True)
    bm = bmesh.new()
    vs = []
    last = None
    for x, z, _ in c:
        if last and abs(last[0] - x) + abs(last[1] - z) < 1e-5:
            continue
        vs.append(bm.verts.new((x, y, z))); last = (x, z)
    bm.faces.new(vs)
    return _link(bm, name, C(col), outline=False)


def _wid(w, u):
    if isinstance(w, (int, float)):
        return w
    i = min(int(u), len(w) - 2)
    t = u - i
    return w[i] * (1 - t) + w[i + 1] * t


def strip(pts, w, col, y=0.0, n=8, closed=False, name='strip'):
    """가운데 선 + 굵기 (숫자 또는 조절점마다) -> 띠 (머리 타래 · 덩굴 · 손 선)."""
    c = curve(pts, n, closed)
    if closed:
        c = c + [c[0]]
    bm = bmesh.new()
    Ls, Rs = [], []
    k = len(c)
    for i in range(k):
        a = c[max(i - 1, 0)] if not closed else c[(i - 1) % (k - 1)]
        b = c[min(i + 1, k - 1)] if not closed else c[(i + 1) % (k - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / d, dx / d
        hw = _wid(w, c[i][2]) / 2
        Ls.append(bm.verts.new((c[i][0] + nx * hw, y, c[i][1] + nz * hw)))
        Rs.append(bm.verts.new((c[i][0] - nx * hw, y, c[i][1] - nz * hw)))
    for i in range(k - 1):
        bm.faces.new((Ls[i], Ls[i + 1], Rs[i + 1], Rs[i]))
    return _link(bm, name, C(col), outline=False)


def ink(pts, w, y=-0.06, n=8):
    """손으로 그은 갈색 선 (끝이 가늘게)."""
    return strip(pts, w, LINE, y=y, n=n, name='ink')


def disc(c, r, col, y=0.0, n=40, sq=1.0, name='disc'):
    bm = bmesh.new()
    vs = [bm.verts.new((c[0] + math.cos(2 * math.pi * i / n) * r * sq, y, c[1] + math.sin(2 * math.pi * i / n) * r))
          for i in range(n)]
    bm.faces.new(vs)
    return _link(bm, name, C(col), outline=False)


def poly(pts, col, y=0.0, name='poly'):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((p[0], y, p[1])) for p in pts])
    return _link(bm, name, C(col), outline=False)


def arcband(c, r0, r1, a0, a1, col, y=0.0, n=8, name='tile'):
    """고리 조각 (각도 a0..a1 도, 반지름 r0..r1)."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((c[0] + math.cos(a) * r1, c[1] + math.sin(a) * r1))
    for i in range(n, -1, -1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((c[0] + math.cos(a) * r0, c[1] + math.sin(a) * r0))
    return poly(pts, col, y, name)


def leaf(p0, p1, wd, col, y=0.0, bend=0.0, name='leaf'):
    """잎: p0 (밑) -> p1 (끝), 너비 wd, bend 로 한쪽으로 휨. 가운데 잎맥 손 선."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    Ln = math.hypot(dx, dz) or 1
    ux, uz = dx / Ln, dz / Ln
    nx, nz = -uz, ux
    def P(t, s):
        b = bend * math.sin(math.pi * t) * Ln
        return (p0[0] + dx * t + nx * (s + b), p0[1] + dz * t + nz * (s + b))
    pts = [(*P(0, 0), 1), P(0.3, wd * 0.5), P(0.65, wd * 0.42), (*P(1, 0), 1), P(0.65, -wd * 0.42), P(0.3, -wd * 0.5)]
    fill(pts, col, y, n=6, name=name)
    ink([P(0.05, 0), P(0.5, 0), P(0.9, 0)], [wd * 0.10, wd * 0.07, wd * 0.02], y=y - 0.005)


def star4(c, r, col, y=0.0, rot=0.0):
    pts = []
    for i in range(8):
        a = rot + math.pi / 4 * i
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    return poly(pts, col, y, 'star')


def flower(c, r, col, mid, y=0.0, n=5, rot=0.0):
    """꽃 한 송이 (둥근 꽃잎 n 장 + 가운데)."""
    pts = []
    for i in range(n):
        a0 = rot + 2 * math.pi * i / n
        a1 = a0 + math.pi / n
        pts.append((c[0] + math.cos(a0) * r * 0.42, c[1] + math.sin(a0) * r * 0.42, 1))
        pts.append((c[0] + math.cos(a1 - 0.25) * r * 0.95, c[1] + math.sin(a1 - 0.25) * r * 0.95))
        pts.append((c[0] + math.cos(a1 + 0.25) * r * 0.95, c[1] + math.sin(a1 + 0.25) * r * 0.95))
    fill(pts, col, y, n=4, name='flower')
    disc(c, r * 0.30, mid, y - 0.004, n=16)


def halo(c, R, inner=IVORY, tiles=(TEAL, SAGE), n=20, y=0.5, dots=True, ring2=True):
    """무하 후광: 짙은 금 테 · 금 테 · 모자이크 고리 (+ 금 점) · 금 테 · 안 원판 (+ 안쪽 가는 고리)."""
    disc(c, R, GOLD2, y, n=96, name='halo')
    disc(c, R * 0.965, GOLD, y - 0.005, n=96)
    step = 360 / n
    for i in range(n):
        arcband(c, R * 0.77, R * 0.93, 90 + i * step, 90 + (i + 1) * step, tiles[i % 2], y - 0.01, n=4)
        if dots:
            a = math.radians(90 + (i + 0.5) * step)
            disc((c[0] + math.cos(a) * R * 0.85, c[1] + math.sin(a) * R * 0.85), R * 0.032, GOLD, y - 0.015, n=12)
    disc(c, R * 0.76, GOLD, y - 0.01, n=96)
    disc(c, R * 0.72, inner, y - 0.015, n=96)
    if ring2:
        pts = [(c[0] + math.cos(2 * math.pi * i / 64) * R * 0.62, c[1] + math.sin(2 * math.pi * i / 64) * R * 0.62)
               for i in range(64)]
        strip(pts, R * 0.012, LINE, y - 0.02, n=2, closed=True, name='ring2')


# ===================================================================== 빛 정령 (무하 여인 옆얼굴 + 잠자리 날개)
def arm_sl_fairy():
    hc = (0.0, 0.25)
    halo(hc, 0.92, inner=CREAM, tiles=(SAGE, ROSE), n=22)
    # --- 날개 (후광 앞, 몸 뒤): 왼쪽 위 · 왼쪽 아래 · 오른쪽 위 (머리 뒤)
    root = (-0.22, -0.22)
    def wing(tip, wd, base_col, y, bend):
        dx, dz = tip[0] - root[0], tip[1] - root[1]
        Ln = math.hypot(dx, dz); ux, uz = dx / Ln, dz / Ln; nx, nz = -uz, ux
        def P(t, s):
            b = bend * math.sin(math.pi * t) * Ln
            return (root[0] + dx * t + nx * (s + b), root[1] + dz * t + nz * (s + b))
        out = [(*P(0, 0), 1), P(0.2, wd * 0.30), P(0.55, wd * 0.46), P(0.86, wd * 0.30), P(0.97, wd * 0.08),
               P(0.99, -wd * 0.04), P(0.9, -wd * 0.2), P(0.6, -wd * 0.28), P(0.25, -wd * 0.14)]
        fill(out, base_col, y, n=8, name='wing')
        # 날개 끝 무늬 칸 (오팔빛)
        fill([P(0.62, wd * 0.30), P(0.80, wd * 0.30), P(0.93, 0.0), P(0.80, -wd * 0.18), P(0.64, -wd * 0.14),
              P(0.58, wd * 0.06)], OPAL, y - 0.004, n=6)
        # 금 날개맥: 긴 줄 둘 + 가로 맥
        strip([P(0.03, 0.0), P(0.5, wd * 0.16), P(0.97, 0.0)], [0.035, 0.026, 0.012], GOLD, y - 0.008)
        strip([P(0.05, 0.0), P(0.45, -wd * 0.1), P(0.88, -wd * 0.22)], [0.03, 0.022, 0.01], GOLD, y - 0.008)
        for t in (0.3, 0.45, 0.62, 0.78):
            strip([P(t, wd * 0.34), P(t + 0.03, 0.0), P(t + 0.01, -wd * 0.24)], 0.018, GOLD, y - 0.009)
    wing((0.78, 1.18), 0.40, TEAL_D, 0.33, -0.05)
    wing((-1.22, 0.86), 0.46, TEAL_L, 0.30, 0.08)
    wing((-1.16, -0.48), 0.38, TEAL_L, 0.31, -0.08)
    # --- 흐르는 머리 타래 (몸 뒤 · 날개 앞)
    y = 0.1
    strip([(-0.36, 0.50), (-0.62, 0.48), (-0.82, 0.30), (-0.82, 0.08), (-0.68, 0.00), (-0.58, 0.08), (-0.62, 0.16)],
          [0.20, 0.17, 0.13, 0.10, 0.07, 0.04, 0.015], HAIR, y, name='lock')
    strip([(-0.40, 0.10), (-0.56, -0.14), (-0.52, -0.40), (-0.36, -0.58), (-0.22, -0.56), (-0.22, -0.46),
           (-0.30, -0.44)], [0.20, 0.17, 0.13, 0.10, 0.07, 0.04, 0.015], HAIR, y, name='lock')
    strip([(-0.24, 0.70), (-0.46, 0.86), (-0.70, 0.86), (-0.84, 0.72), (-0.78, 0.60), (-0.70, 0.64)],
          [0.16, 0.14, 0.11, 0.07, 0.04, 0.015], HAIR_D, y + 0.01, name='lock')
    # --- 얼굴 · 목 (옆얼굴, 오른쪽을 봄)
    fill([(0.20, 0.62), (0.29, 0.52), (0.335, 0.42), (0.335, 0.35), (0.36, 0.31), (0.435, 0.215, 1), (0.375, 0.19),
          (0.378, 0.155), (0.352, 0.13, 1), (0.372, 0.105), (0.352, 0.07), (0.345, 0.02), (0.31, -0.045),
          (0.22, -0.09), (0.175, -0.16), (0.18, -0.40), (0.06, -0.52), (-0.22, -0.52), (-0.26, -0.20),
          (-0.12, 0.20)], SKIN, 0.0, n=8, name='face')
    # 입술 (먼지 장미)
    fill([(0.374, 0.152), (0.353, 0.131, 1), (0.370, 0.106), (0.352, 0.088), (0.330, 0.100), (0.334, 0.138)],
         ROSE_D, -0.004, n=4, name='lips')
    # --- 옷: 세이지 옷 + 장미 숄 + 금 브로치
    fill([(0.12, -0.36), (0.36, -0.48), (0.52, -0.66), (0.58, -0.84), (0.30, -0.92), (0.0, -0.94), (-0.30, -0.92),
          (-0.58, -0.82), (-0.50, -0.60), (-0.30, -0.44), (-0.08, -0.42)], SAGE, -0.01, n=8, name='dress')
    fill([(-0.56, -0.66), (-0.30, -0.50), (0.02, -0.56), (0.30, -0.70), (0.56, -0.74), (0.58, -0.84), (0.30, -0.86),
          (0.0, -0.76), (-0.30, -0.70), (-0.58, -0.80)], ROSE, -0.012, n=8, name='shawl')
    ink([(-0.10, -0.46), (-0.16, -0.62), (-0.12, -0.80)], [0.004, 0.014, 0.004])
    ink([(0.28, -0.50), (0.32, -0.62), (0.40, -0.70)], [0.004, 0.012, 0.004])
    ink([(-0.40, -0.74), (-0.30, -0.84), (-0.36, -0.92)], [0.004, 0.012, 0.004])
    disc((0.20, -0.50), 0.085, GOLD, -0.02, n=32)
    disc((0.20, -0.50), 0.045, TEAL, -0.025, n=24)
    for k in (-1, 0, 1):
        strip([(0.20 + k * 0.04, -0.58), (0.20 + k * 0.05, -0.66)], [0.018, 0.008], GOLD, -0.02)
    # --- 머리 덩어리 (얼굴 앞, 이마 · 정수리 · 뒤통수)
    fill([(0.22, 0.58), (0.27, 0.66), (0.16, 0.77), (-0.06, 0.82), (-0.30, 0.74), (-0.46, 0.54), (-0.52, 0.28),
          (-0.48, 0.04), (-0.36, -0.12), (-0.20, -0.16), (-0.11, 0.02), (-0.07, 0.20), (0.02, 0.38),
          (0.13, 0.52)], HAIR, -0.02, n=8, name='hair')
    # 목 앞으로 넘긴 타래
    strip([(-0.08, -0.08), (0.02, -0.30), (-0.04, -0.52), (0.08, -0.70), (0.18, -0.68), (0.16, -0.60)],
          [0.12, 0.11, 0.09, 0.06, 0.03, 0.01], HAIR, -0.03, name='lockf')
    # 타래 속 결: 타래마다 가운데를 따라 가는 선 (끝으로 가늘게)
    for pts in ([(-0.44, 0.50), (-0.64, 0.46), (-0.78, 0.28), (-0.77, 0.10), (-0.68, 0.05)],
                [(-0.44, 0.06), (-0.54, -0.16), (-0.49, -0.40), (-0.36, -0.53)],
                [(-0.30, 0.74), (-0.48, 0.84), (-0.68, 0.83), (-0.80, 0.71)]):
        ink(pts, [0.003, 0.011, 0.009, 0.006, 0.002][:len(pts)], y=0.05)
    # 머리 결 (손 선)
    for pts in ([(0.18, 0.66), (0.0, 0.74), (-0.24, 0.66), (-0.40, 0.46)],
                [(0.10, 0.52), (-0.08, 0.58), (-0.28, 0.48), (-0.40, 0.24)],
                [(0.02, 0.32), (-0.18, 0.34), (-0.36, 0.14), (-0.30, -0.06)],
                [(-0.52, 0.48), (-0.70, 0.36), (-0.74, 0.16)],
                [(-0.46, -0.06), (-0.48, -0.30), (-0.36, -0.48)],
                [(-0.02, -0.18), (0.0, -0.40), (0.06, -0.60)]):
        ink(pts, [0.003, 0.012, 0.010, 0.003][:len(pts)])
    for pts in ([(0.14, 0.60), (-0.04, 0.66), (-0.30, 0.56), (-0.44, 0.34)],
                [(0.06, 0.44), (-0.14, 0.46), (-0.32, 0.30), (-0.38, 0.06)],
                [(-0.08, 0.10), (-0.24, 0.06), (-0.30, -0.10)]):
        ink(pts, [0.002, 0.008, 0.007, 0.002][:len(pts)])
    # 금관 (이마 띠 + 청록 보석 + 늘어진 장식)
    strip([(0.24, 0.60), (0.10, 0.66), (-0.12, 0.66), (-0.34, 0.56), (-0.46, 0.40)],
          [0.05, 0.052, 0.05, 0.045, 0.035], GOLD, -0.04, name='circlet')
    disc((0.10, 0.665), 0.05, GOLD, -0.045, n=24)
    disc((0.10, 0.665), 0.03, TEAL, -0.05, n=20)
    star4((0.10, 0.80), 0.10, GOLD, -0.045, rot=math.pi / 2)
    # 머리에 꽂은 꽃
    flower((-0.32, 0.66), 0.11, ROSE, GOLD, -0.05, rot=0.3)
    flower((-0.47, 0.44), 0.09, IVORY, GOLD, -0.05, rot=0.9)
    # --- 얼굴 손 선: 감은 눈 · 눈썹 · 콧방울 · 귀 앞 머리
    ink([(0.232, 0.318), (0.27, 0.298), (0.306, 0.312)], [0.005, 0.016, 0.005])
    for x in (0.25, 0.27, 0.29):
        ink([(x, 0.302), (x - 0.012, 0.283)], [0.006, 0.002])
    ink([(0.215, 0.378), (0.27, 0.392), (0.318, 0.372)], [0.003, 0.012, 0.003])
    ink([(0.37, 0.205), (0.395, 0.198)], [0.006, 0.002])
    ink([(0.26, 0.02), (0.30, -0.02), (0.32, -0.06)], [0.002, 0.008, 0.002])


# ===================================================================== 독나방 떼 (라리크 나방 브로치)
def arm_sw_butterfly():
    halo((0.0, 0.02), 0.64, inner=IVORY, tiles=(SAGE_D, ROSE), n=18, ring2=False)
    for s in (1, -1):
        X = lambda x: x * s
        y = 0.3
        # 뒷날개 (먼지 장미, 긴 꼬리 = 루나 나방)
        hw = [(X(0.05), 0.02), (X(0.34), 0.0), (X(0.62), -0.14), (X(0.68), -0.36), (X(0.54), -0.54),
              (X(0.34), -0.58), (X(0.14), -0.36), (X(0.05), -0.10)]
        fill(hw, ROSE_D, y, n=8, name='hind')
        fill([(X(0.10), -0.04), (X(0.34), -0.06), (X(0.54), -0.18), (X(0.58), -0.36), (X(0.48), -0.48),
              (X(0.34), -0.50), (X(0.18), -0.32)], ROSE, y - 0.004, n=8)
        strip([(X(0.38), -0.48), (X(0.44), -0.70), (X(0.36), -0.90), (X(0.40), -1.08), (X(0.52), -1.14),
               (X(0.60), -1.06), (X(0.54), -1.00)], [0.13, 0.07, 0.05, 0.045, 0.04, 0.025, 0.01], ROSE_D,
              y + 0.002, name='tail')
        # 눈 무늬
        disc((X(0.40), -0.30), 0.12, GOLD, y - 0.008, n=32)
        disc((X(0.40), -0.30), 0.085, TEAL_D, y - 0.01, n=32)
        disc((X(0.42), -0.27), 0.032, IVORY, y - 0.012, n=16)
        # 앞날개 (청록, 짙은 가장자리 띠)
        y = 0.2
        fw = [(X(0.06), 0.12, 1), (X(0.30), 0.42), (X(0.64), 0.62), (X(1.02), 0.72, 1), (X(0.98), 0.50),
              (X(0.84), 0.28), (X(0.58), 0.10), (X(0.30), 0.0), (X(0.07), 0.04)]
        fill(fw, TEAL_D, y, n=8, name='fore')
        fill([(X(0.10), 0.12, 1), (X(0.30), 0.36), (X(0.60), 0.52), (X(0.86), 0.60, 1), (X(0.84), 0.46),
              (X(0.72), 0.28), (X(0.52), 0.14), (X(0.28), 0.06), (X(0.10), 0.07)], TEAL, y - 0.004, n=8)
        # 창 무늬 (장미 칸 + 오팔 칸)
        fill([(X(0.42), 0.30), (X(0.56), 0.40), (X(0.66), 0.38), (X(0.60), 0.26), (X(0.48), 0.22)], OPAL,
             y - 0.006, n=6)
        # 금 날개맥 (칠보 칸막이)
        G = lambda pts, w: strip(pts, w, GOLD, y - 0.01)
        G([(X(0.08), 0.10), (X(0.40), 0.40), (X(0.94), 0.68)], [0.04, 0.03, 0.012])
        G([(X(0.08), 0.08), (X(0.42), 0.20), (X(0.86), 0.36)], [0.04, 0.03, 0.012])
        G([(X(0.08), 0.06), (X(0.34), 0.06), (X(0.66), 0.16)], [0.035, 0.026, 0.01])
        G([(X(0.50), 0.48), (X(0.56), 0.30), (X(0.50), 0.14)], [0.02, 0.024, 0.016])
        G([(X(0.76), 0.62), (X(0.80), 0.44), (X(0.74), 0.26)], [0.016, 0.02, 0.014])
        y = 0.3
        strip([(X(0.08), -0.02), (X(0.30), -0.18), (X(0.40), -0.18)], [0.03, 0.022, 0.012], GOLD, y - 0.009)
        strip([(X(0.08), -0.06), (X(0.22), -0.40), (X(0.32), -0.42)], [0.03, 0.022, 0.012], GOLD, y - 0.009)
        # 깃털 더듬이 (채찍 곡선으로 말림)
        ant = [(X(0.03), 0.30), (X(0.12), 0.50), (X(0.30), 0.70), (X(0.48), 0.74), (X(0.54), 0.64),
               (X(0.46), 0.58), (X(0.40), 0.63)]
        strip(ant, [0.03, 0.026, 0.022, 0.016, 0.011, 0.007, 0.003], GOLD, -0.02, name='antenna')
        for t in range(1, 8):
            u = t / 8 * 2.4
            i = int(u); f = u - i
            a, b = ant[i], ant[i + 1]
            px, pz = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            ln = 0.07 * (1 - t / 10)
            ink([(px, pz), (px + X(ln * 0.8), pz - ln * 0.2)], [0.008, 0.002], y=-0.025)
            ink([(px, pz), (px - X(ln * 0.3), pz + ln * 0.8)], [0.008, 0.002], y=-0.025)
    # 몸: 금 배 (마디) · 오팔 가슴 · 금 머리
    fill([(0.0, 0.08), (0.075, 0.02), (0.085, -0.20), (0.06, -0.44), (0.0, -0.62, 1), (-0.06, -0.44),
          (-0.085, -0.20), (-0.075, 0.02)], GOLD, -0.03, n=8, name='abdomen')
    for k in range(5):
        z = -0.06 - k * 0.1
        wd = 0.08 - k * 0.008
        ink([(-wd, z + 0.01), (0.0, z - 0.02), (wd, z + 0.01)], [0.004, 0.012, 0.004], y=-0.04)
    disc((0.0, 0.14), 0.12, GOLD, -0.035, n=40)
    disc((0.0, 0.14), 0.085, OPAL, -0.04, n=40)
    fill([(-0.04, 0.17), (0.0, 0.21), (0.04, 0.17), (0.0, 0.10)], TEAL_L, -0.045, n=4)
    disc((0.0, 0.29), 0.065, GOLD, -0.035, n=24)
    for s in (1, -1):
        disc((s * 0.035, 0.30), 0.022, TEAL_D, -0.04, n=12)


# ===================================================================== 달빛 기둥 (초승달 · 빛기둥 · 백합)
def _arc(c, r, t0, t1, n):
    return [(c[0] + math.cos(t0 + (t1 - t0) * i / n) * r, c[1] + math.sin(t0 + (t1 - t0) * i / n) * r)
            for i in range(n + 1)]


def _crescent(c1, r1, c2, r2, n=40):
    """원 c1 에서 원 c2 를 뺀 초승달 (두 뿔 끝은 꺾인 점)."""
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dz)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 1e-9))
    ux, uz = dx / d, dz / d
    P1 = (c1[0] + a * ux - h * uz, c1[1] + a * uz + h * ux)
    P2 = (c1[0] + a * ux + h * uz, c1[1] + a * uz - h * ux)
    ang = lambda c, p: math.atan2(p[1] - c[1], p[0] - c[0])
    t1, t2 = ang(c1, P1), ang(c1, P2)
    # 바깥 호 P1 -> P2: 가운데가 c2 원 밖인 쪽
    for k in (0, 1, -1):
        e = t2 + 2 * math.pi * k
        m = (t1 + e) / 2
        if abs(e - t1) < 2 * math.pi and math.hypot(c1[0] + math.cos(m) * r1 - c2[0],
                                                     c1[1] + math.sin(m) * r1 - c2[1]) > r2:
            outer = _arc(c1, r1, t1, e, n); break
    s2, s1 = ang(c2, P2), ang(c2, P1)
    for k in (0, 1, -1):
        e = s1 + 2 * math.pi * k
        m = (s2 + e) / 2
        if abs(e - s2) < 2 * math.pi and math.hypot(c2[0] + math.cos(m) * r2 - c1[0],
                                                     c2[1] + math.sin(m) * r2 - c1[1]) < r1:
            inner = _arc(c2, r2, s2, e, n); break
    return [(p[0], p[1], 1) for p in outer + inner[1:-1]]


def arm_r_moonbeam():
    hc = (0.0, 0.18)
    halo(hc, 0.86, inner=NIGHT, tiles=(TEAL_D, MAUVE), n=20, ring2=False)
    # 별
    for (x, z, r) in ((0.30, 0.52, 0.06), (0.42, 0.24, 0.04), (0.18, 0.66, 0.035), (-0.40, -0.10, 0.04),
                      (0.36, -0.06, 0.035)):
        star4((x, z), r, GOLD, 0.44)
    # 빛기둥: 초승달 뒤에서 아래로 넓어지는 빛 (크림 바깥 · 상아 안, 바닥은 둥근 빛 웅덩이) + 빛살 손 선 + 빛 별
    def cone(w0, w1, col, y, zb=-0.92, bulge=0.12):
        pts = [(-w0, -0.12, 1), (w0, -0.12, 1), (w1, zb, 1)]
        for i in range(1, 8):
            t = i / 8
            x = w1 - 2 * w1 * t
            pts.append((x, zb - bulge * math.sin(math.pi * t)))
        pts.append((-w1, zb, 1))
        fill(pts, col, y, n=3, name='beam')
    cone(0.18, 0.50, CREAM, 0.2)
    cone(0.07, 0.22, IVORY, 0.195, zb=-0.96, bulge=0.07)
    for x0, x1 in ((-0.12, -0.30), (0.12, 0.30), (-0.17, -0.42), (0.17, 0.42)):
        ink([(x0, -0.36), ((x0 + x1) / 2, -0.62), (x1, -0.88)], [0.002, 0.007, 0.002], y=0.19)
    star4((0.0, -0.98), 0.26, IVORY, 0.15)
    # 초승달 (상아, 금 테)
    cres = _crescent((-0.06, 0.26), 0.58, (0.20, 0.38), 0.50)
    fill(cres, GOLD, 0.1, n=1, name='moon')
    cres2 = _crescent((-0.06, 0.26), 0.53, (0.20, 0.38), 0.51)
    fill(cres2, IVORY, 0.09, n=1, name='moon2')
    # 달 표면 결 (손 선)
    ink([(-0.50, 0.20), (-0.44, -0.04), (-0.28, -0.20)], [0.003, 0.010, 0.003], y=0.08)
    ink([(-0.42, 0.46), (-0.52, 0.30)], [0.003, 0.008], y=0.08)
    # 백합 줄기 둘 (후광 양옆을 감고 올라감)
    for s in (1, -1):
        X = lambda x: x * s
        y = 0.0
        stem = [(X(0.40), -1.10), (X(0.78), -0.80), (X(0.92), -0.36), (X(0.86), 0.10), (X(0.70), 0.46)]
        strip(stem, [0.06, 0.05, 0.045, 0.035, 0.028], SAGE_D, y, name='stem')
        leaf((X(0.80), -0.86), (X(1.08), -0.42), 0.17, SAGE, y - 0.01, bend=0.12 * s)
        leaf((X(0.90), -0.30), (X(1.06), 0.10), 0.13, SAGE, y - 0.01, bend=-0.10 * s)
        leaf((X(0.66), -0.96), (X(0.94), -1.10), 0.12, SAGE, y - 0.01, bend=0.1 * s)
        # 백합 꽃 (나팔 모양: 꽃잎 셋 + 수술)
        b = (X(0.70), 0.46)
        for ang, ln, wd in ((95, 0.34, 0.15), (55, 0.30, 0.13), (135, 0.30, 0.13)):
            a = math.radians(ang if s > 0 else 180 - ang)
            tip = (b[0] + math.cos(a) * ln, b[1] + math.sin(a) * ln)
            mid1 = (b[0] + math.cos(a - 0.45) * ln * 0.55, b[1] + math.sin(a - 0.45) * ln * 0.55)
            mid2 = (b[0] + math.cos(a + 0.45) * ln * 0.55, b[1] + math.sin(a + 0.45) * ln * 0.55)
            curl = (tip[0] + math.cos(a - 1.2 * s) * 0.05, tip[1] + math.sin(a - 1.2 * s) * 0.05)
            fill([(*b, 1), mid1, (*curl, 1), tip, mid2], IVORY, y - 0.02 - (0.005 if ang == 95 else 0), n=6,
                 name='petal')
            ink([b, ((b[0] + tip[0]) / 2, (b[1] + tip[1]) / 2), tip], [0.002, 0.008, 0.002], y=y - 0.03)
        for ang in (80, 100, 70):
            a = math.radians(ang if s > 0 else 180 - ang)
            e = (b[0] + math.cos(a) * 0.22, b[1] + math.sin(a) * 0.22)
            ink([b, e], [0.006, 0.004], y=y - 0.035)
            disc(e, 0.022, GOLD2, y - 0.036, n=10)


WEAPONS = {
    'arm_sl_fairy': (arm_sl_fairy, (0, 0), NAVY),
    'arm_sw_butterfly': (arm_sw_butterfly, (0, 0), NAVY),
    'arm_r_moonbeam': (arm_r_moonbeam, (0, 0), NAVY),
}
