"""c11 sumi 샘플 모델: 화승 권총 · 늑대 · 동양 용 (수묵화 문법으로 다시 그린 모양).

좌표: X = 오른쪽, Z = 위, -Y = 카메라 쪽. 옆에서 본 납작한 구도 (그림은 평면이라).
재질은 style_sumi.ink (먹 농도 · 붓결 방향). 붓 한 획 = sweep: uv u = 길이 (붓결이 획을 따라감),
UVn u = 0..1 (획 시작은 먹이 진하고 끝으로 갈수록 마르며 비백).
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import rig
from rig import _link, hull, loft, cyl, box, prism
from style_sumi import ink


def _cfg(**kw):
    rig.STYLE.CFG.clear()
    rig.STYLE.CFG.update(kw)


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _xf_new(before, loc=(0, 0, 0), ry=0.0, rz=0.0, s=1.0):
    M = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
         @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Diagonal(Vector((s, s, s, 1))))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


# ---------------------------------------------------------------- 곡선 · 붓 획
def _cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def smooth_path(pts, seg=8):
    P = [Vector(p) for p in pts]
    PP = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(PP) - 2):
        for k in range(seg):
            out.append(_cr(PP[i - 1], PP[i], PP[i + 1], PP[i + 2], k / seg))
    out.append(P[-1])
    return out


def _interp(vals, n):
    """제어점 값 → 촘촘한 점 n 개 (선형)."""
    out = []
    m = len(vals) - 1
    for i in range(n):
        f = i / (n - 1) * m
        j = min(int(f), m - 1)
        t = f - j
        out.append(vals[j] * (1 - t) + vals[j + 1] * t)
    return out


def sweep(pts, radii, mat, n=10, side=(0, 1, 0), sq=(1.0, 1.0), seg=8, name='stroke', smooth=True):
    """곡선을 따라 굵기가 바뀌는 관 + uv (u = 길이, v = 둘레, v=0.5 가 카메라 쪽) + UVn (u 0..1).
    radii: 제어점마다 값 목록, 또는 f(t 0..1) 함수."""
    P = smooth_path(pts, seg) if len(pts) > 2 else [Vector(pts[0]).lerp(Vector(pts[1]), i / seg) for i in range(seg + 1)]
    R = [radii(i / (len(P) - 1)) for i in range(len(P))] if callable(radii) else _interp(list(radii), len(P))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    uvn = bm.loops.layers.uv.new('UVn')
    S = Vector(side).normalized()
    rings, us = [], []
    acc = 0.0
    for i, p in enumerate(P):
        if i:
            acc += (p - P[i - 1]).length
        us.append(acc)
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = (S - t * S.dot(t))
        if u.length < 1e-5:
            u = Vector((0, 0, 1)) - t * t.z
        u.normalize()
        w = t.cross(u).normalized()
        r = max(R[i], 0.0015)
        rings.append([bm.verts.new(p + u * math.cos(2 * math.pi * k / n) * r * sq[0]
                                   + w * math.sin(2 * math.pi * k / n) * r * sq[1]) for k in range(n)])
    tot = max(acc, 1e-6)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((A[k], A[j], B[j], B[k]))
            vk, vj = k / n, (k + 1) / n
            for lp, uv in zip(f.loops, ((us[i], vk), (us[i], vj), (us[i + 1], vj), (us[i + 1], vk))):
                lp[uvl].uv = uv
                lp[uvn].uv = (uv[0] / tot, uv[1])
    for ring, u in ((rings[0], us[0]), (rings[-1], us[-1])):
        f = bm.faces.new(ring[::-1] if ring is rings[0] else ring)
        for lp in f.loops:
            lp[uvl].uv = (u, 0.5)
            lp[uvn].uv = (u / tot, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(bm, name, mat, smooth=smooth, sharp_angle=80)
    return ob, P, R, us


def press(r0, start=0.55, peak=0.18, tail=0.9):
    """붓 누름 모양: 대고(start) → 눌러 굵게(peak 까지) → 떼며 가늘게."""
    def f(t):
        a = start + (1 - start) * min(1.0, t / peak) if peak > 0 else 1.0
        return r0 * a * max(0.0, 1 - max(0.0, t - peak) / (1 - peak)) ** tail + 0.0015
    return f


def flick(pts, r0, mat, n=6, sq=(0.45, 1.0), name='flick', **kw):
    """붓을 눌렀다 떼는 한 획: 굵게 시작해 끝이 가늘게."""
    return sweep(pts, press(r0, **kw), mat, n=n, sq=sq, name=name)[0]


def frame_at(P, i, side=(0, 1, 0)):
    t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
    S = Vector(side)
    u = (S - t * S.dot(t)).normalized()
    w = t.cross(u).normalized()
    return t, u, w


def ell(c, r, mat, n=12, rings=7, sq=(1, 1, 1), name='ell'):
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r * sq[2]), math.sin(t) * r * sq[0], math.sin(t) * r * sq[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, name=name)


# ===================================================================== 화승 권총 (단통 · 마상통)
def arm_pistol():
    _cfg(seed=11, scrap=(0.03, 0.04), tone=0.0, prefer=(1, 0))
    # 총열: 뒤(약실)는 진먹, 포구로 갈수록 마르며 비백 — 한 획
    barrel = ink('barrel', 0.95, shade=0.25, streak='x', along=0.8, across=110, dry=1.4,
                 load=(0.3, 1.6, 'x', 0.1, 1.45))
    knot = ink('knot', 1.0, shade=0.1, streak='x', along=3, across=100, dry=0.8)
    wood = ink('wood', 0.42, shade=0.3, streak='x', along=1.6, across=125, dry=0.85, load=(0.35, 1.6, 'x', 0.9, -0.7))
    iron = ink('iron', 0.95, shade=0.15, streak='uv', along=6, across=100, load=(0.25, 1.4))
    cord = ink('cord', 0.62, shade=0.2, streak='uv', along=8, across=75, dry=1.4, load=(0.3, 1.2))
    smoke = ink('smoke', 0.3, shade=0.05, streak='uv', along=3, across=125, dry=2.0, ao=0, load=(0.6, 1.5))
    ember = ink('ember', 0.0, flat=True)
    # 총열: 팔각, 약실이 두툼하고 앞으로 가늘다가 포구에서 꽃처럼 벌어짐
    secs = [(-0.04, 0.094), (0.2, 0.09), (0.26, 0.074), (0.9, 0.064), (1.2, 0.06), (1.28, 0.068), (1.34, 0.088),
            (1.4, 0.096), (1.44, 0.07)]
    loft([((x, 0, 0.16), r, r) for x, r in secs], barrel, n=8, smooth=False, name='barrel')
    for x, w in ((0.46, 0.025), (0.88, 0.025), (0.24, 0.02)):
        cyl(0.072, w, (x, 0, 0.16), axis='X', mat=knot, n=8, smooth=False)
    prism([(0.12, 0.24), (0.22, 0.24), (0.17, 0.31)], 0.04, knot, bevel=0)
    # 나무: 앞 받침 + 아래로 굽은 손잡이 (끝이 둥글게 부풂) — 옅은 먹 한 번 칠
    prism([(-0.02, 0.17), (1.04, 0.13), (1.04, 0.07), (0.94, 0.05), (0.2, 0.04), (0.04, 0.02),
           (-0.12, -0.04), (-0.28, -0.16), (-0.38, -0.32), (-0.42, -0.46), (-0.5, -0.56), (-0.64, -0.56),
           (-0.7, -0.46), (-0.64, -0.32), (-0.5, -0.08), (-0.32, 0.1), (-0.14, 0.19)], 0.16, wood, bevel=0.03)
    ell((-0.58, 0, -0.52), 0.085, knot, sq=(1, 1, 0.8))
    # 꽂을대
    sweep([(0.18, -0.02, 0.075), (1.18, -0.02, 0.075)], [0.016, 0.012], iron, n=6, seg=10)
    # 화승 장치: 화문 접시 + S 자 용두(화승 집게) + 방아쇠
    box((0.1, 0.06, 0.03), (0.1, -0.1, 0.22), mat=knot, bevel=0.005)
    sweep([(-0.16, -0.1, 0.06), (-0.24, -0.11, 0.2), (-0.14, -0.12, 0.32), (0.0, -0.12, 0.32), (0.06, -0.12, 0.26)],
          press(0.026, start=1.0, peak=0.0, tail=0.4), iron, n=6, name='serp')
    sweep([(-0.08, -0.02, -0.0), (-0.1, -0.02, -0.12), (-0.03, -0.02, -0.18)], press(0.022, 1.0, 0.0, 0.8), iron, n=6)
    # 화승: 집게에서 손잡이 쪽으로 한 번 늘어져 감김 + 불씨 + 연기 한 가닥
    sweep([(0.06, -0.13, 0.26), (-0.02, -0.14, 0.38), (-0.18, -0.14, 0.34), (-0.3, -0.15, 0.12), (-0.36, -0.15, -0.12),
           (-0.5, -0.15, -0.3), (-0.7, -0.15, -0.34)], press(0.017, 1.0, 0.0, 0.3), cord, n=6, name='cord')
    ell((0.065, -0.14, 0.255), 0.024, ember)
    sweep([(0.07, -0.14, 0.28), (0.12, -0.14, 0.42), (0.04, -0.14, 0.54), (0.12, -0.14, 0.68), (0.26, -0.14, 0.74),
           (0.32, -0.14, 0.88)], press(0.03, 0.3, 0.35, 1.2), smoke, n=6, sq=(0.3, 1), name='smoke')


# ===================================================================== 늑대 (덤벼드는)
def arm_su_wolf():
    _cfg(seed=23, scrap=(0.05, 0.07), tone=0.02, prefer=(1, 0))
    # 몸: 등은 진하고 배로 갈수록 옅은 한 번의 젖은 붓 (가로 붓결)
    torso = ink('torso', 0.24, shade=0.15, streak='x', along=1.1, across=65, dry=1.05,
                grad=('z', 0.5, 0.82, 0.8), load=(0.25, 0.6, 'x', 0.35, -0.75))
    leg = ink('leg', 0.92, shade=0.2, streak='uv', along=5, across=75, dry=1.6, load=(0.25, 1.8))
    legf = ink('legf', 0.6, shade=0.2, streak='uv', along=5, across=75, dry=1.8, load=(0.3, 1.8))
    fur = ink('fur', 0.95, shade=0.1, streak='uv', along=3, across=90, dry=1.8, load=(0.2, 2.2))
    furl = ink('furl', 0.55, shade=0.1, streak='uv', along=3, across=90, dry=2.0, load=(0.3, 2.0))
    head = ink('head', 0.45, shade=0.25, streak='x', along=2.0, across=75, dry=1.5, grad=('z', 0.8, 0.98, 0.45))
    dark = ink('dark', 1.0, flat=True)
    paper = ink('paper', 0.0, flat=True)
    rnd = random.Random(5)
    # 몸: 깊은 가슴 · 말려 올라간 허리 · 힘 있는 엉덩이 (앞이 살짝 들림)
    secs = [(-0.74, 0.64, 0.02, 0.03), (-0.68, 0.62, 0.07, 0.09), (-0.56, 0.63, 0.12, 0.14), (-0.42, 0.63, 0.12, 0.13), (-0.24, 0.66, 0.09, 0.1),
            (-0.04, 0.67, 0.11, 0.15), (0.14, 0.69, 0.13, 0.19), (0.3, 0.75, 0.12, 0.16), (0.4, 0.82, 0.09, 0.11),
            (0.46, 0.86, 0.04, 0.05)]
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in secs], torso, n=14, smooth=True, name='torso')
    # 등줄기: 엉덩이에서 목까지 진먹 한 획 (눌렀다 뗌)
    sweep([(0.5, -0.05, 0.95), (0.3, -0.05, 0.9), (0.08, -0.05, 0.84), (-0.16, -0.05, 0.75), (-0.36, -0.05, 0.75),
           (-0.58, -0.05, 0.74), (-0.72, -0.05, 0.68)], press(0.07, 0.7, 0.25, 0.7), fur, n=10, sq=(1.5, 1.0), name='spine')
    # 곤두선 목 · 어깨 털 (크기 · 각도 제각각)
    for i in range(13):
        f = i / 12
        x = 0.48 - f * 0.6 + rnd.uniform(-0.02, 0.02)
        z = 0.97 - f * 0.16 + rnd.uniform(-0.02, 0.02)
        L = (0.06 + 0.08 * math.sin(math.pi * (0.25 + 0.75 * f))) * rnd.uniform(0.7, 1.3)
        a = math.radians(120 + 40 * f + rnd.uniform(-12, 12))
        d = Vector((math.cos(a), 0, math.sin(a)))
        p0 = Vector((x, -0.07 - 0.004 * i, z))
        flick([p0, p0 + d * L * 0.5 + Vector((0, 0, 0.015)), p0 + d * L + Vector((-0.03, 0, -0.015))],
              0.016 + 0.01 * rnd.random(), fur if rnd.random() < 0.35 else furl)
    # 배 아래 털 (옅은 먹, 뒤로 늘어진 두세 술)
    for x, L in ((0.14, 0.13), (0.04, 0.1), (0.24, 0.08), (-0.06, 0.07)):
        flick([(x, -0.03, 0.55), (x - L * 0.4, -0.03, 0.5), (x - L, -0.03, 0.47)], 0.022, furl)
    # 목 · 머리 (앞으로 내밀고 입을 크게 벌림)
    sweep([(0.28, 0, 0.78), (0.44, 0, 0.86), (0.56, 0, 0.9)], [0.13, 0.11, 0.09], head, n=10, name='neck')
    hs = [(0.5, 0.92, 0.085, 0.095), (0.6, 0.93, 0.08, 0.085), (0.68, 0.91, 0.056, 0.056), (0.8, 0.885, 0.04, 0.038),
          (0.88, 0.88, 0.034, 0.03), (0.92, 0.875, 0.024, 0.02)]
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in hs], head, n=10, smooth=True, name='skull')
    ell((0.925, -0.0, 0.885), 0.03, dark, sq=(1, 1, 0.8))
    loft([((0.56, 0, 0.82), 0.06, 0.05), ((0.66, 0, 0.77), 0.048, 0.034), ((0.78, 0, 0.71), 0.034, 0.024),
          ((0.85, 0, 0.68), 0.022, 0.016)], head, n=8, smooth=True, name='jaw')
    prism([(0.6, 0.855), (0.9, 0.85), (0.85, 0.71), (0.62, 0.8)], 0.1, dark, bevel=0)
    for x, z0, dz in ((0.87, 0.855, -0.075), (0.74, 0.86, -0.05), (0.81, 0.715, 0.065), (0.7, 0.77, 0.04)):
        sweep([(x, -0.06, z0), (x + 0.008, -0.06, z0 + dz * 0.6), (x + 0.004, -0.06, z0 + dz)], [0.013, 0.009, 0.002],
              paper, n=6)
    for i, x in enumerate((0.7, 0.76, 0.82)):    # 콧등 주름
        flick([(x, -0.07, 0.925 - i * 0.012), (x + 0.02, -0.07, 0.905 - i * 0.012), (x + 0.045, -0.07, 0.918 - i * 0.012)],
              0.009, dark, n=5)
    # 눈: 찢어진 흰 틈 + 먹 점 + 눈썹 획
    sweep([(0.6, -0.085, 0.955), (0.64, -0.085, 0.948), (0.69, -0.08, 0.925)], [0.011, 0.014, 0.003], paper, n=6)
    ell((0.635, -0.1, 0.948), 0.01, dark)
    flick([(0.55, -0.09, 0.985), (0.62, -0.09, 0.98), (0.71, -0.08, 0.94)], 0.016, dark, n=5)
    # 귀: 뒤로 젖혀 세움 (진먹 두 번 찍음)
    for y, dx, m_ in ((0.05, 0.05, legf), (-0.06, 0.0, fur)):
        flick([(0.54 + dx, y, 0.96), (0.5 + dx, y, 1.06), (0.44 + dx, y, 1.16)], 0.05, m_, n=8, sq=(0.4, 1.0),
              start=1.0, peak=0.05, tail=0.9)
    # 뺨 갈기 (뒤로 뻗친 털)
    for i, (z, L, dz) in enumerate(((0.9, 0.16, 0.03), (0.84, 0.2, -0.02), (0.77, 0.15, -0.06))):
        flick([(0.56, -0.08, z), (0.46, -0.08, z + dz * 0.5), (0.56 - L, -0.08, z + dz)], 0.034, fur if i != 1 else furl)
    # 다리: 앞다리 하나는 앞으로 뻗고 하나는 접음, 뒷다리는 박차고 뒤로 (어깨 · 엉덩이에서 진하게 시작)
    def legs(pts, rr, mat):
        sweep(pts, rr, mat, n=8, sq=(0.6, 1.0), name='leg')
        p = Vector(pts[-1])
        for k in range(3):
            flick([p + Vector((-0.01, -0.02, 0)), p + Vector((0.04 + k * 0.012, -0.02, -0.02 - k * 0.012)),
                   p + Vector((0.07 + k * 0.014, -0.02, -0.04 - k * 0.018))], 0.009, dark, n=5)
    legs([(0.18, 0.08, 0.72), (0.12, 0.08, 0.48), (0.2, 0.08, 0.34), (0.32, 0.08, 0.3)], [0.055, 0.04, 0.026, 0.026], legf)
    legs([(0.26, -0.08, 0.72), (0.42, -0.08, 0.52), (0.6, -0.08, 0.44), (0.72, -0.08, 0.42)], [0.06, 0.042, 0.028, 0.026], leg)
    legs([(-0.44, 0.08, 0.66), (-0.34, 0.08, 0.42), (-0.5, 0.08, 0.26), (-0.58, 0.08, 0.13)], [0.075, 0.06, 0.028, 0.026], legf)
    legs([(-0.52, -0.08, 0.7), (-0.46, -0.08, 0.44), (-0.7, -0.08, 0.3), (-0.88, -0.08, 0.2)], [0.085, 0.07, 0.03, 0.028], leg)
    # 꼬리: 뒤로 낮게 흐르는 굵은 마른 붓 한 획 + 끝 털
    sweep([(-0.62, 0, 0.68), (-0.78, 0, 0.66), (-0.96, 0, 0.6), (-1.08, 0, 0.52), (-1.18, 0, 0.44)],
          press(0.085, 0.45, 0.4, 0.8), fur, n=10, sq=(0.8, 1.0), name='tail')
    for i in range(3):
        flick([(-0.9 - i * 0.07, -0.04, 0.6 - i * 0.05), (-1.0 - i * 0.06, -0.04, 0.66 - i * 0.07),
               (-1.1 - i * 0.05, -0.04, 0.62 - i * 0.1)], 0.022, fur)


# ===================================================================== 동양 용 (구름 속을 감아 도는)
def arm_dragon():
    _cfg(seed=37, scrap=(0.04, 0.05), tone=0.04, prefer=(1, 1),
         clouds=[])
    body = ink('body', 0.95, shade=0.35, streak='uv', along=5.0, across=100, dry=1.3,
               scales=(0.06, 0.7, 0.09, 0.7), load=(0.15, 1.0))
    limbm = ink('limbm', 0.9, shade=0.3, streak='uv', along=8, across=85, dry=1.5, load=(0.2, 1.6))
    limbf = ink('limbf', 0.55, shade=0.3, streak='uv', along=8, across=85, dry=1.6, load=(0.2, 1.6))
    hair = ink('hair', 0.95, shade=0.1, streak='uv', along=4, across=110, dry=1.8, load=(0.25, 2.2))
    hairl = ink('hairl', 0.55, shade=0.1, streak='uv', along=4, across=110, dry=2.0, load=(0.3, 2.0))
    headm = ink('headm', 0.72, shade=0.4, streak='x', along=3, across=85, dry=1.4, grad=('z', -0.02, 0.12, 0.25))
    horn = ink('horn', 0.7, shade=0.3, streak='uv', along=6, across=75, dry=1.6, load=(0.2, 1.4))
    claw = ink('claw', 1.0, shade=0.0, flat=True)
    paper = ink('paperw', 0.0, flat=True)
    dark = ink('darkm', 1.0, flat=True)
    whisk = ink('whisk', 0.95, flat=True)
    # --- 몸: S 자로 두 번 감아 도는 긴 뱀 몸
    C = [(-0.48, -0.02, 0.3), (-0.4, -0.02, 0.62), (-0.18, 0.0, 0.76), (-0.02, 0.03, 0.42), (-0.06, 0.04, -0.06),
         (0.02, 0.0, -0.5), (0.26, -0.05, -0.66), (0.46, -0.03, -0.38), (0.44, 0.02, 0.08), (0.5, 0.04, 0.52),
         (0.72, 0.02, 0.7), (0.9, 0.0, 0.48), (0.9, -0.03, 0.04), (0.8, -0.04, -0.36), (0.7, -0.04, -0.72)]
    R = [0.09, 0.105, 0.12, 0.13, 0.135, 0.138, 0.136, 0.13, 0.12, 0.108, 0.095, 0.08, 0.062, 0.042, 0.018]
    ob, P, RR, us = sweep(C, R, body, n=16, seg=10, name='body')
    # 등 갈기: 등(+w) 쪽 털이 몸 따라 촘촘히, 꼬리 쪽으로 누움 (길이 · 농도 제각각)
    rnd = random.Random(7)
    for i in range(3, len(P) - 3, 3):
        t, u, w = frame_at(P, i)
        r = RR[i]
        base = P[i] + w * r * 0.6 + u * (-0.02)
        L = r * (0.9 + rnd.uniform(-0.25, 0.5))
        lean = 0.6 + rnd.uniform(-0.2, 0.3)
        flick([base, base + w * L * 0.6 + t * L * lean * 0.5, base + w * L * 0.85 + t * L * lean * 1.3],
              r * 0.4, hair if rnd.random() < 0.6 else hairl, sq=(0.3, 1.0))
    # 꼬리 끝 털 (불꽃처럼 퍼짐)
    t, u, w = frame_at(P, len(P) - 1)
    e = P[-1]
    for k, (a, L) in enumerate(((-0.7, 0.2), (-0.3, 0.3), (0.1, 0.34), (0.5, 0.26), (0.85, 0.16))):
        d = (t * math.cos(a) + w * math.sin(a)).normalized()
        sd = d.cross(Vector((0, 1, 0))).normalized()
        flick([e - t * 0.06, e + d * L * 0.5 + sd * 0.04, e + d * L - sd * 0.02], 0.034,
              hair if k % 2 == 0 else hairl, sq=(0.3, 1))
    # --- 다리 넷 (짧고 힘센, 발톱 넷)
    def leg(i0, elbow, wrist, toes_dir, mat=limbm, r0=0.06):
        sh = P[i0]
        sweep([sh, Vector(elbow), Vector(wrist)], press(r0, 1.0, 0.0, 0.6), mat, n=8)
        t2 = (Vector(elbow) - sh).normalized()
        el = Vector(elbow)
        for k in range(2):
            flick([el, el - t2 * 0.08 + Vector((0, 0, 0.05 + 0.03 * k)), el - t2 * (0.16 + 0.05 * k) + Vector((0, 0, 0.03))],
                  0.03, hair, sq=(0.3, 1))
        wv = Vector(wrist)
        base = math.atan2(toes_dir[1], toes_dir[0])
        for k in range(4):
            a = base + math.radians(-40 + 27 * k)
            d = Vector((math.cos(a), 0, math.sin(a)))
            c = d.cross(Vector((0, 1, 0)))
            flick([wv, wv + d * 0.06, wv + d * 0.1 + c * 0.03, wv + d * 0.12 + c * 0.06], 0.02, claw, n=6, sq=(0.6, 1),
                  start=1.0, peak=0.0, tail=0.8)
    leg(40, (-0.28, -0.08, -0.14), (-0.4, -0.1, -0.3), (-1, -0.4))
    leg(46, (-0.2, 0.08, -0.42), (-0.24, 0.08, -0.6), (-0.3, -1), mat=limbf, r0=0.05)
    leg(110, (1.08, -0.08, 0.36), (1.18, -0.08, 0.2), (0.4, -1))
    leg(118, (1.04, 0.08, -0.12), (1.14, 0.08, -0.26), (0.8, -0.6), mat=limbf, r0=0.045)
    # --- 머리 (왼쪽 아래를 봄): 머리 공간에서 -X 쪽이 주둥이
    b0 = _snap()
    sk = [(0.1, 0.03, 0.075, 0.085), (0.0, 0.05, 0.1, 0.105), (-0.1, 0.06, 0.092, 0.095), (-0.19, 0.035, 0.076, 0.066),
          (-0.28, 0.025, 0.066, 0.056), (-0.36, 0.04, 0.07, 0.066), (-0.42, 0.06, 0.074, 0.07), (-0.465, 0.065, 0.05, 0.05),
          (-0.485, 0.065, 0.02, 0.02)]
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in sk], headm, n=12, smooth=True, name='skull')
    # 벌린 아래턱
    th = math.radians(24)
    hinge = Vector((0.02, 0, -0.04))
    dj = Vector((-math.cos(th), 0, -math.sin(th)))
    loft([(tuple(hinge + dj * s), r, r * 0.55) for s, r in ((0.0, 0.07), (0.14, 0.058), (0.26, 0.044), (0.37, 0.032))],
         headm, n=10, smooth=True, name='jaw')
    prism([(0.0, -0.04), (-0.44, 0.0), (-0.33, -0.16), (-0.02, -0.08)], 0.1, dark, bevel=0)
    # 송곳니 (흰 종이로 남김)
    for p, q, r in (((-0.42, -0.06, -0.0), (-0.41, -0.06, -0.11), 0.02), ((-0.32, -0.06, -0.01), (-0.315, -0.06, -0.07), 0.013),
                    ((-0.23, -0.06, -0.02), (-0.23, -0.06, -0.06), 0.01)):
        sweep([p, q], press(r, 1.0, 0.0, 1.0), paper, n=6, seg=4)
    for s_, r in ((0.35, 0.017), (0.24, 0.011)):
        p = hinge + dj * s_ + Vector((0, -0.06, 0.02))
        sweep([p, p + Vector((0.005, 0, 0.07))], press(r, 1.0, 0.0, 1.0), paper, n=6, seg=4)
    # 코 (들린 코끝 + 콧구멍 말림) · 큰 눈 · 굵은 눈썹 뼈 (진먹 한 획) · 눈썹 불꽃
    ell((-0.45, -0.04, 0.1), 0.04, dark, sq=(1, 1, 0.85))
    flick([(-0.48, -0.08, 0.12), (-0.44, -0.08, 0.18), (-0.37, -0.08, 0.16)], 0.018, dark, n=5)
    ell((-0.14, -0.08, 0.095), 0.038, paper, sq=(1.3, 0.6, 0.85))
    ell((-0.155, -0.105, 0.095), 0.016, dark)
    flick([(-0.27, -0.1, 0.13), (-0.16, -0.1, 0.19), (-0.02, -0.1, 0.2)], 0.03, dark, n=6, start=1.0, peak=0.1)
    for k, (dz, L) in enumerate(((0.2, 0.24), (0.17, 0.32), (0.12, 0.26))):
        flick([(-0.1, -0.08, dz), (-0.02, -0.08, dz + 0.08), (-0.1 + L, -0.08, dz + 0.14 + 0.03 * k)], 0.028,
              hair if k != 1 else hairl, sq=(0.4, 1))
    # 뿔 (사슴뿔처럼 가지): 뒤 위로
    for y, dx in ((0.05, 0.06), (-0.06, 0.0)):
        sweep([(-0.06 + dx, y, 0.12), (0.04 + dx, y, 0.28), (0.18 + dx, y, 0.38), (0.36 + dx, y, 0.5)],
              press(0.032, 1.0, 0.0, 0.7), horn, n=8)
        sweep([(0.06 + dx, y, 0.28), (0.06 + dx, y, 0.4), (0.11 + dx, y, 0.48)], press(0.015, 1.0, 0.0, 0.8), horn, n=6)
        sweep([(0.2 + dx, y, 0.37), (0.27 + dx, y, 0.5), (0.25 + dx, y, 0.58)], press(0.012, 1.0, 0.0, 0.8), horn, n=6)
    # 갈기: 머리 뒤 · 뺨에서 뒤로 흩날리는 큰 털 뭉치 (S 자로 휨, 위 · 뒤 · 아래로 부채꼴)
    for k in range(8):
        a = math.radians(70 - k * 22)           # 위로 → 뒤로 → 아래로
        d = Vector((math.cos(a), 0, math.sin(a)))
        sd = Vector((-d.z, 0, d.x))
        L = 0.34 + 0.12 * math.sin(k * 1.7) + (0.08 if k in (2, 3) else 0)
        b = Vector((0.06, -0.02 + 0.006 * k, 0.02 - 0.02 * k))
        flick([b, b + d * L * 0.35 + sd * 0.04, b + d * L * 0.7 - sd * 0.03, b + d * L + sd * 0.05], 0.045,
              hair if k % 3 != 1 else hairl, sq=(0.35, 1))
    # 턱수염 (아래 뒤로)
    for k in range(3):
        b = hinge + dj * (0.3 + 0.05 * k) + Vector((0, -0.03, -0.02))
        flick([b, b + Vector((0.04, 0, -0.1)), b + Vector((0.12, 0, -0.18 - 0.03 * k))], 0.025, hair, sq=(0.4, 1))
    # 수염 (윗입술에서 길게): 하나는 앞 아래로 늘어지고, 하나는 앞 위로 말림
    sweep([(-0.5, -0.07, 0.01), (-0.64, -0.08, -0.02), (-0.7, -0.08, -0.18), (-0.6, -0.08, -0.34), (-0.64, -0.08, -0.52),
           (-0.78, -0.08, -0.6)], press(0.008, 1.0, 0.0, 1.3), whisk, n=6)
    sweep([(-0.5, 0.05, 0.05), (-0.62, 0.05, 0.16), (-0.76, 0.05, 0.16), (-0.86, 0.05, 0.06), (-0.84, 0.05, -0.04)],
          press(0.007, 1.0, 0.0, 1.3), whisk, n=6)
    _xf_new(b0, loc=(-0.5, -0.03, 0.3), ry=-14, s=1.3)


def _board():
    """판 컷 (C11_CUT=board): 종이 조각 · 하늘 바림 같은 받침을 빼고 대상만."""
    import os
    return os.environ.get('C11_CUT') == 'board'


# ===================================================================== 4차: 수리부엉이 (날개 펴고 내리꽂음)
def arm_su_owl():
    _cfg(seed=41, scrap=(0.05, 0.05), tone=0.02, prefer=(1, 0))
    rnd = random.Random(41)
    body = ink('owl_body', 0.6, shade=0.25, streak='z', along=1.3, across=55, dry=0.9,
               grad=('z', -0.35, 0.15, 0.3))
    head = ink('owl_head', 0.74, shade=0.2, streak='z', along=1.6, across=70, dry=1.1)
    face = ink('owl_face', 0.16, shade=0.08, streak='x', along=2, across=60, dry=0.7, ao=0)
    fea = ink('owl_fea', 0.93, shade=0.15, streak='uv', along=4, across=95, dry=1.8, load=(0.25, 2.2))
    feal = ink('owl_feal', 0.56, shade=0.15, streak='uv', along=4, across=95, dry=2.0, load=(0.3, 2.0))
    cov = ink('owl_cov', 0.72, shade=0.2, streak='uv', along=3, across=70, dry=1.2, load=(0.2, 1.0))
    dark = ink('owl_dark', 1.0, flat=True)
    paper = ink('owl_paper', 0.0, flat=True)
    # 몸: 젖은 먹 한 덩이 (달걀꼴, 아래로 좁아짐)
    loft([((0, 0, z), rx, rx * 0.8) for z, rx in ((-0.46, 0.02), (-0.4, 0.11), (-0.28, 0.19), (-0.12, 0.22),
                                                    (0.04, 0.21), (0.16, 0.17), (0.2, 0.1))],
         body, n=14, axis='Z', smooth=True, name='body')
    # 가슴 가로 무늬 (마른 붓 짧은 점)
    for _ in range(16):
        x = rnd.uniform(-0.13, 0.13); z = rnd.uniform(-0.34, 0.06)
        flick([(x - 0.03, -0.2, z), (x, -0.2, z - 0.012), (x + 0.03, -0.2, z)], 0.012, fea if rnd.random() < 0.5 else feal,
              n=5)
    # 머리: 넓고 납작, 귀깃 둘
    loft([((0, 0.02, z), rx, rx * 0.72) for z, rx in ((0.1, 0.12), (0.17, 0.2), (0.28, 0.235), (0.4, 0.22),
                                                       (0.47, 0.15), (0.5, 0.05))],
         head, n=14, axis='Z', smooth=True, name='head')
    for s_ in (-1, 1):
        # 얼굴판 (옅은 먹 접시) + 진한 테 (반원 한 획)
        ell((s_ * 0.088, -0.15, 0.3), 0.1, face, sq=(1, 0.25, 1.05))
        pts = []
        for k in range(9):
            a = math.radians(110 + 200 * k / 8) if s_ < 0 else math.radians(70 - 200 * k / 8)
            pts.append((s_ * 0.088 + math.cos(a) * 0.112, -0.18, 0.3 + math.sin(a) * 0.118))
        sweep(pts, press(0.018, 0.6, 0.3, 0.6), fea, n=6, sq=(0.4, 1), name='rim')
        # 눈: 종이 동그라미 + 먹 동자 (단 하나 또렷한 곳)
        ell((s_ * 0.086, -0.2, 0.31), 0.046, paper, sq=(1, 0.3, 1))
        ell((s_ * 0.083, -0.23, 0.308), 0.026, dark, sq=(1, 0.3, 1))
        # 귀깃: 진먹 눌렀다 뗌
        flick([(s_ * 0.11, -0.1, 0.44), (s_ * 0.17, -0.1, 0.54), (s_ * 0.27, -0.1, 0.66)], 0.05, fea, n=8,
              sq=(0.4, 1), start=1.0, peak=0.08, tail=0.9)
        # 눈썹 V
        flick([(s_ * 0.015, -0.22, 0.36), (s_ * 0.08, -0.22, 0.4), (s_ * 0.17, -0.22, 0.42)], 0.016, dark, n=5)
    # 부리
    flick([(0, -0.24, 0.29), (0.006, -0.24, 0.24), (0.0, -0.24, 0.2)], 0.022, dark, n=6, start=1.0, peak=0.0, tail=0.6)
    # 날개: 어깨 → 손목 (진먹 굵은 획) · 덮깃 (젖은 먹) · 첫째깃 부채 · 둘째깃
    for s_ in (-1, 1):
        S = Vector((s_ * 0.16, 0.03, 0.12))
        Wr = Vector((s_ * 0.6, 0.05, 0.52))
        sweep([S, (s_ * 0.36, 0.04, 0.32), Wr, (s_ * 0.78, 0.05, 0.66)], press(0.07, 1.0, 0.05, 0.7), fea, n=8,
              sq=(0.5, 1), name='arm')
        sweep([S + Vector((0, 0.01, -0.04)), (s_ * 0.34, 0.04, 0.2), (s_ * 0.55, 0.05, 0.38)],
              press(0.12, 0.9, 0.2, 0.6), cov, n=10, sq=(0.35, 1), name='cov')
        # 첫째깃: 손목에서 바깥 · 위아래로 부채
        for j in range(7):
            f = j / 6
            o = Wr + Vector((s_ * (0.06 + 0.1 * f), 0.0, 0.08 - 0.16 * f))
            a = math.radians(38 - 62 * f)
            d = Vector((s_ * math.cos(a), 0, math.sin(a)))
            L = (0.5 - 0.12 * f) * rnd.uniform(0.92, 1.06)
            c = Vector((-d.z, 0, d.x)) * (-0.04 * s_)
            flick([o, o + d * L * 0.5 + c, o + d * L], 0.038, fea if j % 2 == 0 else feal, n=7, sq=(0.35, 1),
                  start=0.8, peak=0.15, tail=0.8)
        # 둘째깃: 팔 아래로
        for j in range(6):
            f = j / 5
            o = S.lerp(Wr, 0.15 + 0.75 * f) + Vector((0, 0.01, -0.02))
            a = math.radians(-92 + 28 * f)
            d = Vector((s_ * math.cos(a) + s_ * 0.25, 0, math.sin(a))).normalized()
            L = 0.34 + 0.1 * f
            flick([o, o + d * L * 0.5, o + d * L + Vector((s_ * 0.04, 0, 0))], 0.04, feal if j % 2 == 0 else fea, n=7,
                  sq=(0.35, 1), start=0.8, peak=0.2, tail=0.8)
    # 다리 (깃털 바지) + 발톱: 앞으로 내밈
    for s_ in (-1, 1):
        sweep([(s_ * 0.07, -0.08, -0.3), (s_ * 0.1, -0.12, -0.42), (s_ * 0.12, -0.14, -0.5)], [0.05, 0.04, 0.03],
              feal, n=8, name='leg')
        p = Vector((s_ * 0.12, -0.16, -0.52))
        for k in range(3):
            a = math.radians(-90 + s_ * (-35 + 35 * k))
            d = Vector((math.cos(a), 0, math.sin(a)))
            c = Vector((-d.z, 0, d.x)) * (0.05 * s_)
            flick([p, p + d * 0.07, p + d * 0.12 + c], 0.017, dark, n=5, start=1.0, peak=0.0, tail=0.6)
    # 꽁지
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 12)
        d = Vector((math.cos(a), 0, math.sin(a)))
        o = Vector((0, 0.06, -0.36))
        flick([o, o + d * 0.14, o + d * 0.24], 0.03, feal if k % 2 else fea, n=6, sq=(0.4, 1))


# ===================================================================== 4차: 긴팔원숭이 (가지에 매달려 폭탄을 던지려 함)
def arm_monkey():
    _cfg(seed=47, scrap=(0.05, 0.06), tone=0.03, prefer=(0, 0))
    rnd = random.Random(47)
    fur = ink('gib_fur', 0.78, shade=0.2, streak='uv', along=4, across=70, dry=1.4, load=(0.2, 1.6))
    furl = ink('gib_furl', 0.45, shade=0.2, streak='uv', along=4, across=70, dry=1.6, load=(0.25, 1.8))
    body = ink('gib_body', 0.7, shade=0.25, streak='z', along=1.2, across=55, dry=1.0, grad=('z', -0.1, 0.3, 0.2))
    face = ink('gib_face', 0.1, flat=True)
    branch = ink('gib_branch', 0.88, shade=0.15, streak='uv', along=3, across=85, dry=1.8, load=(0.3, 1.9))
    leaf = ink('gib_leaf', 0.5, shade=0.1, streak='uv', along=3, across=80, dry=1.3, load=(0.2, 1.4))
    dark = ink('gib_dark', 1.0, flat=True)
    bomb = ink('gib_bomb', 1.0, shade=0.12, streak='x', along=2, across=40, dry=0.3)
    b = _board()
    # 가지: 비스듬히 위를 가로지르는 마른 붓 한 획 (판 컷은 짧게)
    if b:
        sweep([(-0.3, 0.02, 0.95), (0.15, 0.02, 0.9), (0.52, 0.02, 0.96)], press(0.05, 1.0, 0.0, 0.5), branch, n=8,
              name='branch')
    else:
        sweep([(-1.0, 0.02, 1.02), (-0.45, 0.02, 0.94), (0.15, 0.02, 0.9), (0.7, 0.02, 0.98), (1.05, 0.02, 1.08)],
              press(0.055, 1.0, 0.0, 0.45), branch, n=8, name='branch')
        flick([(0.6, 0.02, 0.96), (0.7, 0.02, 1.08), (0.74, 0.02, 1.2)], 0.025, branch, n=6)
        for x, z, a in ((0.75, 1.2, 70), (0.9, 1.07, 20), (0.68, 1.12, 140), (-0.7, 0.98, 120), (-0.86, 1.0, 60),
                        (1.0, 1.08, -20), (-0.55, 0.95, -60)):
            d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
            p = Vector((x, 0.03, z))
            flick([p, p + d * 0.08 + Vector((0, 0, 0.01)), p + d * 0.17], 0.04, leaf, n=7, sq=(0.3, 1),
                  start=0.5, peak=0.45, tail=0.8)
    # 매달린 팔: 가지를 쥔 손에서 어깨까지 길고 가는 한 획
    sweep([(0.13, -0.02, 0.92), (0.12, -0.02, 0.66), (0.08, -0.02, 0.36)], press(0.042, 0.7, 0.3, 0.2), fur, n=8,
          name='arm1')
    for k in range(3):     # 손가락이 가지를 감음
        flick([(0.1 + 0.02 * k, -0.05, 0.86), (0.12 + 0.02 * k, -0.05, 0.95), (0.16 + 0.02 * k, -0.05, 0.92)], 0.012,
              dark, n=5)
    # 몸: 젖은 먹 덩이 (매달려 늘어진 몸통) + 가장자리 털
    sweep([(0.07, 0.0, 0.31), (0.03, 0.0, 0.14), (-0.03, 0.0, -0.06)], press(0.13, 0.75, 0.3, 0.7), body, n=10,
          sq=(0.5, 1), name='torso')
    sweep([(0.12, -0.04, 0.3), (0.12, -0.04, 0.12), (0.05, -0.04, -0.07)], press(0.06, 0.9, 0.2, 0.8), fur, n=8,
          sq=(0.4, 1), name='back')
    sweep([(-0.05, -0.04, 0.27), (-0.1, -0.04, 0.1), (-0.07, -0.04, -0.06)], press(0.05, 0.9, 0.2, 0.8), furl, n=8,
          sq=(0.4, 1), name='belly')
    for _ in range(22):
        z = rnd.uniform(-0.08, 0.3); s_ = rnd.choice([-1, 1])
        o = Vector((s_ * rnd.uniform(0.1, 0.14) + 0.03, -0.08, z))
        flick([o, o + Vector((s_ * 0.05, 0, -0.02)), o + Vector((s_ * 0.08, 0, -0.07))], 0.016,
              fur if rnd.random() < 0.5 else furl, n=5)
    # 머리: 어깨 위 · 앞으로, 흰 얼굴 테 + 어두운 얼굴
    ell((0.2, -0.05, 0.38), 0.1, fur, sq=(1, 0.8, 0.95))
    ell((0.24, -0.12, 0.37), 0.07, face, sq=(1, 0.3, 1.05))
    ell((0.25, -0.14, 0.365), 0.045, ink('gib_skin', 0.82, flat=True), sq=(1, 0.3, 1.15))
    for x in (0.235, 0.27):
        ell((x, -0.16, 0.38), 0.009, face, sq=(1, 0.3, 1))
    for k in range(5):     # 머리 털 (뒤로 뻗침)
        a = math.radians(100 + 22 * k)
        d = Vector((math.cos(a), 0, math.sin(a)))
        o = Vector((0.2, -0.08, 0.38)) + d * 0.08
        flick([o, o + d * 0.05, o + d * 0.08 + Vector((-0.02, 0, 0))], 0.016, fur, n=5)
    # 던지는 팔: 뒤로 젖혀 감아올림 (어깨 → 팔꿈치 → 손), 손에 둥근 폭탄
    sweep([(-0.05, -0.04, 0.27), (-0.34, -0.04, 0.1), (-0.55, -0.04, 0.26), (-0.62, -0.04, 0.38)],
          press(0.045, 0.9, 0.2, 0.25), fur, n=8, name='arm2')
    ell((-0.67, -0.07, 0.46), 0.1, bomb)
    flick([(-0.63, -0.1, 0.55), (-0.6, -0.1, 0.62), (-0.55, -0.1, 0.66)], 0.012, dark, n=5)
    for a in (40, 80, 120, 10):     # 불똥 (먹 튀김)
        d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        p = Vector((-0.55, -0.1, 0.67)) + d * 0.05
        flick([p, p + d * 0.04], 0.007, dark, n=4)
    for k in range(3):
        flick([(-0.6 + 0.01 * k, -0.09, 0.4 - 0.02 * k), (-0.66 + 0.012 * k, -0.11, 0.38 - 0.03 * k),
               (-0.7 + 0.01 * k, -0.11, 0.41 - 0.035 * k)], 0.012, dark, n=5)
    # 다리: 하나는 접어 올리고, 하나는 늘어뜨림
    sweep([(0.0, 0.0, -0.06), (0.22, -0.02, -0.12), (0.13, -0.02, -0.3), (0.2, -0.02, -0.36)],
          press(0.045, 1.0, 0.0, 0.5), fur, n=8, name='leg1')
    sweep([(-0.06, 0.03, -0.06), (-0.12, 0.03, -0.3), (-0.05, 0.03, -0.46), (0.02, 0.03, -0.5)],
          press(0.04, 1.0, 0.0, 0.5), furl, n=8, name='leg2')


# ===================================================================== 4차: 회오리 (마른 붓 한 획이 감아 오름)
def arm_tornado():
    _cfg(seed=59, scrap=(0.06, 0.05), tone=0.03, prefer=(1, 0))
    rnd = random.Random(59)
    stroke = ink('tor_stroke', 0.96, shade=0.12, streak='uv', along=2.2, across=120, dry=1.5, load=(0.5, 2.8))
    hair = ink('tor_hair', 0.8, shade=0.1, streak='uv', along=3, across=120, dry=2.2, load=(0.4, 2.4))
    wash = ink('tor_wash', 0.16, shade=0.06, streak='x', along=1.0, across=55, dry=2.3, ao=0,
               grad=('z', 0.9, -0.8, 0.2))
    stroke2 = ink('tor_stroke2', 0.55, shade=0.1, streak='uv', along=2.2, across=120, dry=1.9, load=(0.5, 2.6))
    dust = ink('tor_dust', 0.5, shade=0.1, streak='x', along=1.0, across=60, dry=1.6, ao=0)
    dark = ink('tor_dark', 1.0, flat=True)

    def R(s):
        return 0.05 + 0.6 * s ** 1.2

    def cx(s):
        return 0.1 * math.sin(s * math.pi * 1.3) - 0.04

    def H(s, dr=0.0, dz=0.0):
        z = -0.9 + 1.85 * s
        th = 2 * math.pi * 2.6 * s
        r = R(s) + dr
        return (cx(s) + r * math.cos(th), -r * math.sin(th), z + dz)

    # 깔때기 안쪽 옅은 먹 (28px 에서 덩어리가 되게)
    loft([((cx(s), 0.05, -0.9 + 1.85 * s), R(s) * 0.88, R(s) * 0.5) for s in [i / 12 for i in range(13)]],
         wash, n=16, axis='Z', smooth=True, name='funnel')
    # 감아 오르는 한 획: 밑은 굵고 진하게, 위로 갈수록 마르며 갈라짐
    N = 110
    pts = [H(i / (N - 1) * 0.96) for i in range(N)]
    sweep(pts, lambda t: 0.11 * (1 - t) ** 0.9 + 0.028, stroke, n=10, sq=(0.25, 1.0), seg=2, name='spiral')
    # 둘째 획 (옅은 먹, 반 바퀴 어긋남): 바람 덩어리가 28px 에서도 깔때기로
    pts2 = []
    for i in range(80):
        s2 = 0.12 + 0.8 * i / 79
        z = -0.9 + 1.85 * s2
        th = 2 * math.pi * 2.6 * s2 + math.pi
        r = R(s2) * 0.97
        pts2.append((cx(s2) + r * math.cos(th), -r * math.sin(th) - 0.01, z))
    sweep(pts2, lambda t: 0.07 * (1 - t) ** 0.6 + 0.02, stroke2, n=8, sq=(0.3, 1.0), seg=2, name='spiral2')
    # 붓털이 갈라진 끝 (위쪽 바퀴를 따라 가는 털 몇 가닥)
    for k in range(7):
        s0 = 0.78 + 0.025 * k
        s1 = min(1.0, s0 + 0.08 + rnd.uniform(0, 0.05))
        dr = rnd.uniform(-0.05, 0.05); dz = rnd.uniform(-0.035, 0.035)
        pp = [H(s0 + (s1 - s0) * j / 10, dr * (j / 10), dz * (j / 10)) for j in range(11)]
        sweep(pp, press(0.011, 1.0, 0.0, 0.9), hair, n=6, seg=2, name='hair')
    # 바닥: 먼지 소용돌이 (옅은 먹 납작 획) + 말려 오르는 흙
    sweep([(-0.5, 0.0, -0.93), (-0.15, 0.0, -0.97), (0.25, 0.0, -0.95), (0.55, 0.0, -0.9)], press(0.06, 0.6, 0.4, 0.8),
          dust, n=8, sq=(1.0, 0.5), name='ground')
    for x0, d in ((-0.35, -1), (0.4, 1), (-0.15, -1)):
        flick([(x0, -0.05, -0.9), (x0 + d * 0.12, -0.05, -0.8), (x0 + d * 0.1, -0.05, -0.68)], 0.025, dust, n=6)
    # 휩쓸려 날리는 것: 먹 점 · 나뭇조각
    b = _board()
    for _ in range(18):
        s = rnd.uniform(0.25, 1.0)
        side = rnd.choice([-1, 1])
        off = rnd.uniform(0.06, 0.3)
        x = cx(s) + side * (R(s) + (off * 0.25 if b else off))
        z = -0.9 + 1.85 * s + rnd.uniform(-0.08, 0.08)
        ell((x, -0.3, z), rnd.uniform(0.01, 0.028), dark)
    for x, z, a in (() if b else ((-0.72, 0.42, 30), (0.78, 0.12, -40), (0.64, 0.7, 120), (-0.55, -0.15, -70))):
        d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        p = Vector((x, -0.3, z))
        flick([p, p + d * 0.06, p + d * 0.12], 0.022, dark, n=5, start=1.0, peak=0.0, tail=0.3)


# ===================================================================== 4차: 설봉 (먹 능선 · 눈은 비운 종이 · 밑은 안개)
def arm_t_icewall():
    b = _board()
    _cfg(seed=61, scrap=(0.05, 0.05), tone=0.03, prefer=(1, 0),
         clouds=[(0.5, 0.97 if b else 0.9, 0.62, 0.1, 0.92)], lobes=5, bleed=0.8)
    rnd = random.Random(61)
    snow = ink('ice_snow', 0.0, flat=True)
    ridge = ink('ice_ridge', 0.95, shade=0.1, streak='uv', along=3, across=95, dry=1.6, load=(0.35, 2.2))
    ridgel = ink('ice_ridgel', 0.62, shade=0.1, streak='uv', along=3, across=95, dry=1.8, load=(0.35, 2.0))
    cun = ink('ice_cun', 0.55, shade=0.1, streak='uv', along=2, across=80, dry=1.7, load=(0.3, 1.6))
    far = ink('ice_far', 0.62, shade=0.15, streak='z', along=1.5, across=70, dry=1.5, grad=('z', -0.3, 0.3, 0.3))
    farl = ink('ice_farl', 0.4, shade=0.1, streak='z', along=1.5, across=70, dry=1.5, grad=('z', -0.4, 0.2, 0.2))
    sky = ink('ice_sky', 0.2, shade=0.05, streak='x', along=0.8, across=45, dry=2.4, ao=0,
              grad=('z', 1.1, 0.3, -0.12))
    mist = ink('ice_mist', 0.14, shade=0.0, streak='x', along=0.6, across=50, dry=1.6, ao=0)
    dark = ink('ice_dark', 1.0, flat=True)
    P = [(-0.8, -0.6), (-0.62, -0.32), (-0.48, -0.16), (-0.36, 0.1), (-0.22, 0.38), (-0.1, 0.66), (0.0, 0.92),
         (0.06, 0.88), (0.14, 0.72), (0.24, 0.52), (0.36, 0.3), (0.48, 0.08), (0.62, -0.18), (0.76, -0.4), (0.9, -0.6)]
    # 하늘 바림 (카드만): 흰 봉우리를 둘레 먹으로 살림 (烘雲托月)
    if not b:
        prism([(-1.08, -0.25), (-1.12, 0.2), (-0.98, 0.55), (-0.72, 0.82), (-0.36, 1.0), (0.02, 1.1), (0.4, 1.04),
               (0.74, 0.86), (1.02, 0.56), (1.14, 0.18), (1.1, -0.25)], 0.02, sky, y=0.3, bevel=0)
    # 뒤 봉우리 둘 (옅은 · 중간 먹)
    prism([(-1.08, -0.6), (-0.86, -0.05), (-0.74, 0.26), (-0.62, 0.12), (-0.5, -0.05), (-0.3, -0.6)], 0.02, far,
          y=0.15, bevel=0)
    prism([(0.3, -0.6), (0.62, 0.08), (0.8, 0.34), (0.92, 0.22), (1.12, -0.6)], 0.02, farl, y=0.2, bevel=0)
    # 주봉: 비워 둔 종이
    prism(P, 0.02, snow, y=0.0, bevel=0)
    # 능선 먹선: 왼쪽 (빛) 은 가늘게 끊어서, 오른쪽 (그늘) 은 굵게
    L_ = [(x - 0.012, -0.03, z) for x, z in P[:7]][::-1]
    sweep(L_[:4], press(0.022, 1.0, 0.0, 0.8), ridge, n=6, sq=(0.4, 1), name='rl1')
    sweep(L_[3:], press(0.02, 0.8, 0.2, 0.9), ridgel, n=6, sq=(0.4, 1), name='rl2')
    R_ = [(x + 0.014, -0.03, z) for x, z in P[6:]]
    sweep(R_[:5], press(0.03, 1.0, 0.0, 0.6), ridge, n=6, sq=(0.4, 1), name='rr1')
    sweep(R_[4:], press(0.034, 0.9, 0.15, 0.7), ridge, n=6, sq=(0.4, 1), name='rr2')
    # 안쪽 능선 (봉우리에서 갈라져 내려옴)
    for pts, r, m in (([(0.02, 0.86), (0.08, 0.6), (0.16, 0.36), (0.18, 0.08), (0.14, -0.2)], 0.02, ridge),
                      ([(0.12, 0.64), (0.28, 0.32), (0.36, 0.06), (0.42, -0.2)], 0.018, ridge),
                      ([(-0.06, 0.6), (-0.16, 0.34), (-0.18, 0.06), (-0.26, -0.2)], 0.014, ridgel),
                      ([(-0.28, 0.2), (-0.38, -0.02), (-0.42, -0.25)], 0.012, ridgel)):
        sweep([(x, -0.03, z) for x, z in pts], press(r, 1.0, 0.0, 0.7), m, n=6, sq=(0.4, 1), name='ridge')
    # 그늘 쪽 준법 (도끼로 찍은 듯한 짧은 획): 아래로 갈수록 촘촘
    for _ in range(26):
        z = rnd.uniform(-0.45, 0.5)
        f = (0.92 - z) / 1.5
        xl = 0.04 + 0.84 * (0.92 - z) / 1.52 * 0.25
        xr = 0.06 + 0.84 * (0.92 - z) / 1.52 * 0.95
        if rnd.random() > 0.35 + 0.6 * f:
            continue
        x = rnd.uniform(xl, max(xl + 0.01, xr - 0.04))
        L = rnd.uniform(0.06, 0.12)
        flick([(x, -0.03, z), (x + L * 0.5, -0.03, z - L * 0.55), (x + L * 0.7, -0.03, z - L)], 0.018, cun, n=5,
              sq=(0.5, 1), start=1.0, peak=0.0, tail=0.5)
    # 소나무 점 (아래 능선)
    for _ in range(14):
        x = rnd.uniform(-0.62, 0.7); z = rnd.uniform(-0.42, -0.2)
        ell((x, -0.05, z), rnd.uniform(0.012, 0.02), dark, sq=(1, 0.5, 1.4))
    # 안개 (밑): 옅은 가로 바림 몇 줄
    for z, x0, x1 in ((-0.46, -0.95, 0.4), (-0.54, -0.3, 1.0), (-0.38, 0.2, 0.95)):
        flick([(x0, -0.1, z), ((x0 + x1) / 2, -0.1, z + 0.02), (x1, -0.1, z)], 0.05, mist, n=8, sq=(1, 0.35),
              start=0.5, peak=0.4, tail=0.8)


# ===================================================================== 5차 (12-05 전부 굽기): 공중 · 돌격 여섯
# ---------------------------------------------------------------- 고래 (중력 폭탄: 머리부터 내리꽂는 큰 먹 덩어리)
def arm_whale():
    b = _board()
    _cfg(seed=71, scrap=(0.05, 0.06), tone=0.02, prefer=(1, 0))
    body = ink('wh_body', 0.55, shade=0.2, streak='uv', along=1.6, across=60, dry=1.0, load=(0.15, 0.9))
    back = ink('wh_back', 0.95, shade=0.1, streak='uv', along=2.5, across=90, dry=1.5, load=(0.3, 1.8))
    fin = ink('wh_fin', 0.78, shade=0.15, streak='uv', along=3, across=80, dry=1.6, load=(0.25, 1.8))
    groove = ink('wh_groove', 0.85, flat=True)
    paper = ink('wh_paper', 0.0, flat=True)
    dark = ink('wh_dark', 1.0, flat=True)
    speed = ink('wh_speed', 0.5, shade=0.05, streak='uv', along=2, across=120, dry=2.4, ao=0, load=(0.6, 2.6))
    # 몸: 꼬리 (오른쪽 위) → 머리 (왼쪽 아래), 젖은 먹 한 번
    C = [(0.82, 0, 0.62), (0.56, 0, 0.42), (0.22, 0, 0.18), (-0.14, 0, -0.06), (-0.46, 0, -0.28), (-0.74, 0, -0.46)]
    sweep(C, [0.05, 0.16, 0.3, 0.36, 0.33, 0.2], body, n=14, sq=(0.6, 1.0), name='body')
    # 등: 위쪽 (왼쪽 위) 가장자리를 진먹 한 획 (꼬리 쪽에서 눌러 머리로 끌어 마름)
    nrm = Vector((-0.57, 0, 0.82))
    rr = [0.05, 0.16, 0.3, 0.36, 0.33, 0.2]
    Bk = [Vector(p) + nrm * r * 0.62 + Vector((0, -0.05, 0)) for p, r in zip(C, rr)]
    sweep(Bk, [0.035, 0.07, 0.12, 0.13, 0.11, 0.06], back, n=8, sq=(0.4, 1.0), name='back')
    # 배 주름: 턱 아래 (오른쪽 아래 가장자리) 비워 둔 종이 + 먹 줄 몇
    nb = Vector((0.57, 0, -0.82))
    for k in range(5):
        f = 0.2 + 0.14 * k
        a = Vector(C[5]).lerp(Vector(C[3]), 0.0) + nb * (0.07 + 0.035 * k)
        p0 = Vector((-0.7, -0.08, -0.45)) + nb * (0.05 + 0.035 * k)
        p1 = p0 + Vector((0.52 + 0.04 * k, 0, 0.36 + 0.03 * k))
        sweep([p0, p0.lerp(p1, 0.5) + nb * 0.01, p1], press(0.008, 1.0, 0.0, 0.9), groove, n=5, name='groove')
    # 입 선 · 눈
    sweep([(-0.8, -0.08, -0.47), (-0.62, -0.08, -0.42), (-0.44, -0.08, -0.36)], press(0.014, 1.0, 0.0, 0.6), dark, n=5)
    ell((-0.5, -0.1, -0.26), 0.022, paper, sq=(1.2, 0.4, 0.9))
    ell((-0.505, -0.12, -0.262), 0.011, dark)
    # 가슴지느러미: 몸 아래로 길게 뒤로 젖힘 (혹등고래)
    sweep([(-0.32, -0.08, -0.3), (-0.12, -0.08, -0.52), (0.12, -0.08, -0.62), (0.3, -0.08, -0.64)],
          press(0.07, 1.0, 0.1, 0.7), fin, n=8, sq=(0.4, 1.0), name='pfin')
    for x in (-0.06, 0.06, 0.18):     # 지느러미 가장자리 혹
        ell((x, -0.1, -0.6 + 0.015 * (x > 0)), 0.012, dark)
    sweep([(-0.22, 0.06, -0.1), (-0.02, 0.06, -0.3), (0.14, 0.06, -0.38)], press(0.05, 1.0, 0.1, 0.7), fin, n=8,
          sq=(0.4, 1.0), name='pfin2')
    # 꼬리지느러미: 몸 끝에서 양쪽으로 벌어짐
    e = Vector(C[0])
    for d in (Vector((0.2, 0, 0.32)), Vector((0.36, 0, -0.08))):
        flick([e - Vector((0.04, 0, 0.03)), e + d * 0.5, e + d], 0.06, back, n=8, sq=(0.4, 1.0), start=1.0, peak=0.15,
              tail=0.8)
    # 내리꽂는 기세: 꼬리 뒤로 마른 붓 몇 줄 (카드만) / 판은 짧게 둘
    lines = ((0.0, 0.3), (0.12, 0.24), (-0.14, 0.2), (0.26, 0.18)) if not b else ((0.0, 0.16), (0.14, 0.12))
    for off, L in lines:
        s = Vector((0.82, -0.05, 0.62)) + Vector((0.57, 0, 0.82)) * 0.0 + Vector((-0.57, 0, 0.82)) * off
        s = s + Vector((-0.4, 0, -0.28)) * 0.5
        d = Vector((0.82, 0, 0.57))
        sweep([s + d * 0.2, s + d * (0.2 + L * 0.5), s + d * (0.2 + L)], press(0.022, 1.0, 0.0, 0.5), speed, n=6,
              sq=(0.4, 1.0), name='speed')


# ---------------------------------------------------------------- 낙석 (도끼로 찍은 준법의 모난 바위가 떨어짐)
def arm_m_rockfall():
    b = _board()
    _cfg(seed=73, scrap=(0.05, 0.06), tone=0.03, prefer=(1, 0))
    rnd = random.Random(73)
    fill = ink('rk_fill', 0.22, shade=0.1, streak='z', along=1.4, across=60, dry=1.2, grad=('z', 0.35, -0.5, 0.42))
    face = ink('rk_face', 0.5, shade=0.1, streak='z', along=1.6, across=70, dry=1.5, grad=('z', 0.3, -0.4, 0.2))
    edge = ink('rk_edge', 0.96, shade=0.1, streak='uv', along=3, across=95, dry=1.6, load=(0.35, 2.0))
    edgel = ink('rk_edgel', 0.62, shade=0.1, streak='uv', along=3, across=95, dry=1.8, load=(0.35, 2.0))
    cun = ink('rk_cun', 0.7, shade=0.1, streak='uv', along=2, across=80, dry=1.7, load=(0.3, 1.6))
    dark = ink('rk_dark', 1.0, flat=True)
    speed = ink('rk_speed', 0.45, shade=0.05, streak='uv', along=2, across=120, dry=2.6, ao=0, load=(0.65, 2.6))
    P = [(-0.62, -0.18), (-0.36, 0.46), (0.36, 0.58), (0.6, 0.12), (0.48, -0.4), (-0.1, -0.52)]
    prism(P, 0.02, fill, y=0.0, bevel=0)
    # 그늘 면 (오른쪽 아래): 중먹 덩어리
    prism([(0.0, 0.2), (0.36, 0.58), (0.6, 0.12), (0.48, -0.4), (-0.1, -0.52), (-0.08, -0.16)], 0.02, face,
          y=-0.01, bevel=0)
    # 윤곽: 빛 쪽 (왼쪽 위) 가늘게 끊어 · 그늘 쪽 굵게
    Q = [(x, -0.03, z) for x, z in P]
    sweep(Q[0:3], press(0.022, 1.0, 0.0, 0.8), edgel, n=6, sq=(0.4, 1), name='el1', seg=1)
    sweep(Q[2:4], press(0.03, 0.9, 0.1, 0.8), edge, n=6, sq=(0.4, 1), name='el2', seg=1)
    sweep(Q[3:6] + [Q[0]], press(0.05, 1.0, 0.1, 0.5), edge, n=6, sq=(0.4, 1), name='er', seg=1)
    # 면 가름 (안쪽 꺾인 능선)
    for pts, r, m in (([(-0.36, 0.46), (0.0, 0.2), (-0.08, -0.16), (-0.1, -0.52)], 0.026, edge),
                      ([(0.0, 0.2), (0.36, 0.58)], 0.016, edgel),
                      ([(-0.08, -0.16), (0.3, -0.12), (0.6, 0.12)], 0.016, edgel),
                      ([(-0.36, 0.2), (-0.3, -0.1), (-0.4, -0.3)], 0.012, edgel)):
        sweep([(x, -0.03, z) for x, z in pts], press(r, 1.0, 0.0, 0.7), m, n=6, sq=(0.4, 1), name='fold', seg=1)
    # 부벽준: 그늘 면에 비스듬히 찍은 짧은 획 (아래로 갈수록 촘촘)
    for _ in range(18 if not b else 10):
        x = rnd.uniform(0.04, 0.48); z = rnd.uniform(-0.44, 0.2)
        if x > 0.5 - abs(z) * 0.2 or (x < 0.12 and z > -0.05) or z > 0.35 - x * 0.2:
            continue
        L = rnd.uniform(0.07, 0.13)
        flick([(x, -0.04, z), (x + L * 0.4, -0.04, z - L * 0.5), (x + L * 0.55, -0.04, z - L)], 0.02, cun, n=5,
              sq=(0.5, 1), start=1.0, peak=0.0, tail=0.5)
    # 이끼 점 (태점): 위 가장자리
    for x, z in ((-0.28, 0.46), (-0.1, 0.49), (0.1, 0.52), (0.28, 0.54), (-0.48, 0.12)):
        ell((x + rnd.uniform(-0.02, 0.02), -0.05, z + 0.02), rnd.uniform(0.016, 0.026), dark, sq=(1.3, 0.5, 0.9))
    # 떨어지는 기세: 위로 마른 붓 세로 획 + 부스러기
    if not b:
        for x, z0, L in ((-0.32, 0.6, 0.42), (-0.06, 0.66, 0.52), (0.2, 0.62, 0.44), (0.42, 0.5, 0.32)):
            sweep([(x, -0.02, z0 + L), (x - 0.01, -0.02, z0 + L * 0.5), (x, -0.02, z0)], press(0.03, 0.2, 0.7, 0.4),
                  speed, n=6, sq=(0.4, 1), name='speed')
        for x, z, r in ((-0.66, 0.3, 0.035), (0.68, 0.12, 0.03), (0.62, 0.42, 0.022), (-0.62, -0.18, 0.025)):
            prism([(x - r, z - r * 0.6), (x + r * 0.8, z - r), (x + r, z + r * 0.5), (x - r * 0.3, z + r)], 0.02,
                  dark, y=-0.05, bevel=0)


# ---------------------------------------------------------------- 혜성 (마른 붓 한 획: 흰 머리 · 갈라지는 꼬리)
def arm_m_comet():
    b = _board()
    _cfg(seed=79, scrap=(0.05, 0.05), tone=0.02, prefer=(0, 1))
    rnd = random.Random(79)
    tail = ink('cm_tail', 0.97, shade=0.1, streak='uv', along=1.8, across=130, dry=1.6, load=(0.55, 3.0))
    tail2 = ink('cm_tail2', 0.6, shade=0.1, streak='uv', along=1.8, across=130, dry=2.0, load=(0.55, 2.8))
    hair = ink('cm_hair', 0.85, shade=0.1, streak='uv', along=3, across=120, dry=2.2, load=(0.4, 2.4))
    halo = ink('cm_halo', 0.3, shade=0.0, streak='x', along=1.0, across=40, dry=1.0, ao=0)
    paper = ink('cm_paper', 0.0, flat=True)
    dark = ink('cm_dark', 1.0, flat=True)
    # 머리 (오른쪽 아래): 옅은 먹 번짐 + 비운 종이 동그라미 + 진먹 테 (붓 한 바퀴, 한쪽이 굵음)
    H = Vector((0.5, 0, -0.46))
    ell((H.x, 0.05, H.z), 0.25, halo, sq=(1, 0.3, 1))
    ell((H.x, -0.02, H.z), 0.15, paper, sq=(1, 0.3, 1))
    ring = []
    for k in range(15):
        a = math.radians(120 + 330 * k / 14)
        ring.append((H.x + math.cos(a) * 0.16, -0.05, H.z + math.sin(a) * 0.16))
    sweep(ring, press(0.03, 1.0, 0.15, 0.5), tail, n=6, sq=(0.4, 1), name='headring')
    # 꼬리: 머리 뒤 (왼쪽 위) 로 굵게 눌러 시작해 마르며 갈라짐
    D = Vector((-0.78, 0, 0.62)).normalized()
    Lm = 0.95 if b else 1.45
    S = H + D * 0.12
    pts = [S + D * Lm * t + Vector((0, 0, 0.05 * math.sin(t * 3.0))) for t in (0, 0.2, 0.45, 0.7, 1.0)]
    sweep([(p.x, -0.03, p.z) for p in pts], press(0.17, 1.0, 0.08, 0.7), tail, n=10, sq=(0.25, 1.0), name='tail')
    nrm = Vector((-D.z, 0, D.x))
    pts2 = [S + D * Lm * 0.85 * t + nrm * (0.1 + 0.05 * t) for t in (0, 0.3, 0.65, 1.0)]
    sweep([(p.x, -0.02, p.z) for p in pts2], press(0.07, 0.8, 0.15, 0.8), tail2, n=8, sq=(0.3, 1.0), name='tail2')
    pts3 = [S + D * Lm * 0.6 * t - nrm * (0.1 + 0.04 * t) for t in (0, 0.4, 1.0)]
    sweep([(p.x, -0.02, p.z) for p in pts3], press(0.045, 0.8, 0.15, 0.8), tail2, n=8, sq=(0.3, 1.0), name='tail3')
    # 붓털 갈래 (꼬리 끝 쪽)
    for k in range(6 if not b else 3):
        o = S + D * Lm * rnd.uniform(0.45, 0.7) + nrm * rnd.uniform(-0.1, 0.1)
        L = rnd.uniform(0.25, 0.4) * (0.7 if b else 1.0)
        bend = nrm * rnd.uniform(-0.05, 0.05)
        sweep([(o.x, -0.04, o.z), tuple(o + D * L * 0.5 + bend + Vector((0, -0.04, 0))),
               tuple(o + D * L + bend * 2 + Vector((0, -0.04, 0)))], press(0.012, 1.0, 0.0, 0.9), hair, n=6,
              name='hair')
    # 머리 앞으로 튄 먹 점 몇 (카드만)
    if not b:
        for _ in range(5):
            a = rnd.uniform(-1.2, 0.4)
            r = rnd.uniform(0.24, 0.34)
            ell((H.x + math.cos(a) * r, -0.06, H.z + math.sin(a) * r), rnd.uniform(0.01, 0.022), dark)


# ---------------------------------------------------------------- 급강하 편대 (갈대 오리 셋이 내리꽂음)
def _duck(dark, body, wing, wingl, paper, bill):
    """오리 하나 (머리가 -X, 원점 둘레, 날개를 뒤로 접고 내리꽂는 자세)."""
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in ((0.3, 0.02, 0.01, 0.01), (0.24, 0.02, 0.05, 0.05),
                                                    (0.12, 0.0, 0.09, 0.1), (-0.02, 0.0, 0.1, 0.11),
                                                    (-0.14, 0.02, 0.08, 0.08), (-0.2, 0.03, 0.05, 0.05))],
         body, n=10, smooth=True, name='dbody')
    sweep([(-0.17, -0.02, 0.03), (-0.26, -0.02, 0.06), (-0.33, -0.02, 0.07)], [0.045, 0.04, 0.045], dark, n=8,
          name='neck')
    ell((-0.37, -0.03, 0.075), 0.058, dark, sq=(1.15, 0.8, 0.9))
    sweep([(-0.24, -0.06, 0.12), (-0.25, -0.06, 0.06), (-0.235, -0.06, 0.0)], [0.008, 0.009, 0.006], paper, n=5)
    flick([(-0.42, -0.04, 0.07), (-0.48, -0.04, 0.055), (-0.53, -0.04, 0.045)], 0.022, bill, n=5, start=1.0, peak=0.0,
          tail=0.5)
    ell((-0.39, -0.09, 0.095), 0.009, paper)
    # 날개: 어깨에서 뒤 · 위로 접어 뻗음 (가까운 날개 진하게, 먼 날개 옅게) + 끝깃
    for y, m, up in ((0.06, wingl, 0.05), (-0.07, wing, 0.0)):
        sh = Vector((-0.06, y, 0.06))
        tip = Vector((0.5, y, 0.26 + up))
        sweep([sh, Vector((0.14, y, 0.2 + up)), tip], press(0.07, 1.0, 0.15, 0.6), m, n=8, sq=(0.4, 1.0),
              name='wing')
        for k in range(4):
            o = sh.lerp(tip, 0.55 + 0.1 * k)
            flick([o, o + Vector((0.08, 0, -0.04 - 0.01 * k)), o + Vector((0.14 + 0.02 * k, 0, -0.06 - 0.02 * k))],
                  0.018, m, n=5, sq=(0.4, 1.0))
    flick([(0.28, 0.0, 0.02), (0.34, 0.0, 0.04), (0.4, 0.0, 0.04)], 0.025, dark, n=5)


def arm_a_ducks():
    b = _board()
    _cfg(seed=83, scrap=(0.05, 0.06), tone=0.02, prefer=(1, 0))
    dark = ink('dk_dark', 0.98, shade=0.1, streak='uv', along=3, across=70, dry=1.0, load=(0.15, 0.8))
    body = ink('dk_body', 0.4, shade=0.25, streak='x', along=1.4, across=60, dry=1.1, grad=('z', -0.08, 0.1, 0.25))
    wing = ink('dk_wing', 0.9, shade=0.15, streak='uv', along=3, across=90, dry=1.8, load=(0.3, 2.0))
    wingl = ink('dk_wingl', 0.55, shade=0.15, streak='uv', along=3, across=90, dry=1.9, load=(0.3, 2.0))
    paper = ink('dk_paper', 0.0, flat=True)
    bill = ink('dk_bill', 0.45, flat=True)
    reed = ink('dk_reed', 0.5, shade=0.05, streak='uv', along=3, across=80, dry=1.8, load=(0.5, 2.0))
    # 편대: 앞 오리 (왼쪽 아래, 크게) · 뒤 둘 (오른쪽 위로 엇갈려)
    for loc, s in (((-0.42, -0.05, -0.36), 1.25), ((0.12, 0.05, 0.02), 1.0), ((0.36, 0.1, -0.42), 0.92)):
        b0 = _snap()
        _duck(dark, body, wing, wingl, paper, bill)
        _xf_new(b0, loc=loc, ry=-34, s=s)
    # 아래 갈대 (카드만): 옅은 먹 긴 잎 몇
    if not b:
        for x, h, lean in ((0.66, 0.62, -0.12), (0.76, 0.5, 0.05), (0.56, 0.4, -0.2), (0.86, 0.38, 0.12)):
            sweep([(x, 0.1, -0.98), (x + lean * 0.4, 0.1, -0.98 + h * 0.5), (x + lean, 0.1, -0.98 + h)],
                  press(0.022, 1.0, 0.1, 0.9), reed, n=6, sq=(0.4, 1), name='reed')


# ---------------------------------------------------------------- 번개비 (번진 먹구름 · 꺾인 번개 · 비 사선)
def arm_a_boltrain():
    b = _board()
    _cfg(seed=89, scrap=(0.05, 0.05), tone=0.03, prefer=(1, 1))
    rnd = random.Random(89)
    cloud = ink('br_cloud', 0.42, shade=0.1, streak='x', along=1.2, across=40, dry=0.9, ao=0.2,
                grad=('z', 0.75, 0.3, 0.45))
    cloudl = ink('br_cloudl', 0.22, shade=0.05, streak='x', along=1.0, across=40, dry=0.9, ao=0,
                 grad=('z', 0.8, 0.35, 0.25))
    curl = ink('br_curl', 0.9, shade=0.1, streak='uv', along=3, across=90, dry=1.6, load=(0.35, 2.0))
    bolt = ink('br_bolt', 1.0, shade=0.0, streak='uv', along=3, across=80, dry=0.6, load=(0.1, 1.0))
    rain = ink('br_rain', 0.55, shade=0.05, streak='uv', along=2, across=110, dry=2.0, ao=0, load=(0.5, 2.4))
    # 구름: 겹친 젖은 먹 덩이 (아래가 진함) + 위 옅은 바림
    for x, z, r, m in ((-0.5, 0.48, 0.24, cloudl), (0.46, 0.5, 0.26, cloudl), (0.0, 0.62, 0.3, cloudl),
                       (-0.28, 0.42, 0.26, cloud), (0.22, 0.44, 0.28, cloud), (-0.62, 0.36, 0.16, cloud),
                       (0.62, 0.38, 0.17, cloud), (-0.02, 0.36, 0.22, cloud)):
        ell((x, 0.05, z), r, m, sq=(1.25, 0.3, 0.78))
    # 구름 말림 (윗가장자리 붓 획 몇)
    for c, r, a0, a1 in (((-0.3, 0.46), 0.2, 160, 30), ((0.02, 0.62), 0.24, 170, 20), ((0.28, 0.5), 0.2, 150, 10),
                         ((-0.6, 0.4), 0.13, 180, 60)):
        pts = [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * k / 8)) * r * 1.25, -0.04,
                c[1] + math.sin(math.radians(a0 + (a1 - a0) * k / 8)) * r * 0.75) for k in range(9)]
        sweep(pts, press(0.02, 0.7, 0.3, 0.7), curl, n=6, sq=(0.4, 1), name='curl')
    # 번개: 구름 밑에서 꺾여 내리꽂는 진먹 (모난 꺾임 · 끝이 날카롭게) + 곁가지
    Z = [(-0.02, 0.26), (0.12, 0.04), (-0.04, -0.06), (0.16, -0.34), (0.02, -0.42), (0.18, -0.82)]
    zz = [Vector((x, -0.06, z)) for x, z in Z]
    sweep(zz, lambda t: 0.05 * (1 - t) ** 0.6 + 0.004, bolt, n=6, sq=(0.4, 1.0), seg=1, name='bolt')
    sweep([zz[2], Vector((-0.16, -0.06, -0.22)), Vector((-0.12, -0.06, -0.3)), Vector((-0.24, -0.06, -0.5))],
          lambda t: 0.022 * (1 - t) + 0.003, bolt, n=6, sq=(0.4, 1.0), seg=1, name='branch')
    # 비: 비스듬한 가는 마른 획 (구름 밑에서)
    for _ in range(14 if not b else 8):
        x = rnd.uniform(-0.7, 0.7)
        if abs(x - 0.06) < 0.1:
            continue
        z0 = rnd.uniform(0.18, 0.3)
        L = rnd.uniform(0.3, 0.55) * (0.7 if b else 1.0)
        sweep([(x, -0.02, z0), (x - L * 0.25, -0.02, z0 - L)], press(0.012, 1.0, 0.0, 0.6), rain, n=5, sq=(0.5, 1),
              seg=4, name='rain')


# ---------------------------------------------------------------- 해일 돌격 (말려 오는 물마루 + 그 위를 타는 사람)
def arm_c_surf():
    b = _board()
    _cfg(seed=97, scrap=(0.05, 0.06), tone=0.02, prefer=(1, 0))
    rnd = random.Random(97)
    face = ink('sf_face', 0.36, shade=0.1, streak='x', along=1.2, across=50, dry=1.0, grad=('z', 0.4, -0.5, 0.3))
    crest = ink('sf_crest', 0.97, shade=0.1, streak='uv', along=2.5, across=95, dry=1.3, load=(0.3, 1.6))
    line = ink('sf_line', 0.75, shade=0.1, streak='uv', along=3, across=90, dry=1.8, load=(0.35, 2.0))
    linel = ink('sf_linel', 0.5, shade=0.1, streak='uv', along=3, across=90, dry=1.9, load=(0.35, 2.0))
    paper = ink('sf_paper', 0.0, flat=True)
    dark = ink('sf_dark', 1.0, flat=True)
    # 물 몸 (옅은 바림): 왼쪽 낮은 데서 솟아 오른쪽 위 마루 → 뒤로 내려감
    body = [(-0.88, -0.56), (-0.56, -0.48), (-0.28, -0.34), (-0.08, -0.08), (0.02, 0.2), (0.06, 0.46), (0.18, 0.66),
            (0.4, 0.72), (0.62, 0.52), (0.76, 0.2), (0.88, -0.56)]
    prism(body, 0.02, face, y=0.02, bevel=0)
    # 물마루 안쪽 (말린 혀 밑) 비운 종이
    prism([(0.06, 0.46), (0.14, 0.62), (-0.06, 0.7), (-0.24, 0.6), (-0.32, 0.42)], 0.02, face, y=0.02, bevel=0)
    # 마루 선: 아래 왼쪽에서 솟아 말려 넘어오는 진먹 한 획
    lip = [(-0.88, -0.54), (-0.56, -0.47), (-0.28, -0.33), (-0.08, -0.08), (0.02, 0.2), (0.06, 0.46), (0.18, 0.66),
           (0.4, 0.74), (0.2, 0.8), (-0.06, 0.76), (-0.26, 0.64), (-0.38, 0.46), (-0.36, 0.34)]
    sweep([(x, -0.04, z) for x, z in lip], press(0.05, 0.5, 0.55, 0.5), crest, n=8, sq=(0.4, 1.0), name='lip')
    # 등 쪽 선 (옅게)
    sweep([(0.4, -0.04, 0.74), (0.62, -0.04, 0.52), (0.76, -0.04, 0.2), (0.88, -0.04, -0.54)],
          press(0.03, 1.0, 0.1, 0.8), linel, n=6, sq=(0.4, 1.0), name='back')
    # 물결 결: 앞면을 따라 나란한 곡선 몇
    for k in range(4):
        s = 0.1 + 0.1 * k
        pts = [(-0.7 + s * 1.2, -0.03, -0.5 + s * 0.2), (-0.3 + s * 0.9, -0.03, -0.3 + s * 0.4),
               (0.02 + s * 0.6, -0.03, 0.0 + s * 0.4), (0.14 + s * 0.4, -0.03, 0.3 + s * 0.2)]
        sweep(pts, press(0.018, 1.0, 0.1, 0.8), line if k % 2 == 0 else linel, n=6, sq=(0.4, 1.0), name='flow')
    # 물보라 손톱: 말린 혀 끝에서 아래로 갈고리처럼
    for k in range(6 if not b else 4):
        f = k / 5
        o = Vector((-0.36, -0.05, 0.36)).lerp(Vector((0.2, -0.05, 0.8)), f) + Vector((-0.06, 0, 0.06)) * math.sin(math.pi * f)
        d = Vector((-0.6, 0, -1.0)).normalized()
        flick([o, o + d * 0.06 + Vector((-0.03, 0, 0)), o + d * 0.1 + Vector((0.02, 0, -0.02))], 0.022, crest, n=5,
              sq=(0.4, 1.0), start=1.0, peak=0.0, tail=0.6)
    if not b:
        for _ in range(10):
            ell((rnd.uniform(-0.5, 0.2), -0.06, rnd.uniform(0.62, 0.9)), rnd.uniform(0.008, 0.02), dark)
        # 바다 밑 가로 물결
        for z, x0, x1 in ((-0.66, -0.95, 0.2), (-0.72, -0.2, 0.95)):
            sweep([(x0, -0.03, z), ((x0 + x1) / 2, -0.03, z + 0.03), (x1, -0.03, z)], press(0.02, 0.6, 0.4, 0.8),
                  linel, n=6, sq=(0.4, 1), name='sea')
    # 사람: 앞면에서 판을 타고 비스듬히 오름 (판 · 굽힌 다리 · 벌린 팔 · 머리)
    sweep([(-0.25, -0.07, -0.32), (-0.09, -0.07, -0.22), (0.05, -0.07, -0.13)], press(0.022, 1.0, 0.0, 0.3), dark, n=6,
          sq=(0.4, 1), name='board')
    for p0, p1, p2 in (((-0.15, -0.08, -0.24), (-0.11, -0.08, -0.14), (-0.06, -0.08, -0.09)),
                       ((-0.03, -0.08, -0.18), (-0.02, -0.08, -0.12), (-0.05, -0.08, -0.08))):
        sweep([p0, p1, p2], [0.016, 0.015, 0.016], dark, n=6, name='leg')
    sweep([(-0.05, -0.08, -0.08), (-0.03, -0.08, 0.0), (0.00, -0.08, 0.06)], [0.026, 0.024, 0.018], dark, n=6,
          name='torso')
    sweep([(-0.17, -0.08, 0.06), (-0.03, -0.08, 0.04), (0.09, -0.08, 0.1)], press(0.012, 1.0, 0.0, 0.6), dark, n=5,
          name='arms')
    ell((0.02, -0.08, 0.1), 0.026, dark)


# ===================================================================== 6차 (12-05 다시 배정): 까마귀 · 눈사태 · 우박
# ---------------------------------------------------------------- 폭탄 까마귀 (진먹 까마귀 셋이 폭탄을 물고 껑충껑충 내달림)
def _crow(body, wing, wingl, dark, paper, bomb, wet):
    """까마귀 하나 (머리가 +X, 원점 둘레): 날개 반쯤 들고 뛰어드는 자세, 부리에 폭탄."""
    # 몸: 진먹 한 덩이 (가슴이 두툼, 꼬리 쪽으로 좁아짐)
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in ((-0.24, 0.0, 0.015, 0.015), (-0.18, 0.01, 0.06, 0.06),
                                                    (-0.08, 0.03, 0.1, 0.11), (0.04, 0.06, 0.11, 0.125),
                                                    (0.13, 0.1, 0.08, 0.09), (0.18, 0.13, 0.04, 0.05))],
         body, n=10, smooth=True, name='cbody')
    # 목 · 머리 (앞으로 내민)
    sweep([(0.1, -0.01, 0.1), (0.18, -0.01, 0.16), (0.25, -0.01, 0.19)], [0.075, 0.065, 0.062], body, n=8, name='cneck')
    ell((0.27, -0.02, 0.2), 0.068, dark, sq=(1.15, 0.8, 0.95))
    # 굵은 부리 (위가 굽은 쐐기, 진먹)
    prism([(0.3, 0.235), (0.4, 0.22), (0.47, 0.185), (0.33, 0.17), (0.31, 0.2)], 0.06, dark, y=-0.03, bevel=0)
    prism([(0.31, 0.165), (0.44, 0.17), (0.33, 0.14)], 0.05, dark, y=-0.03, bevel=0)
    # 눈: 종이 틈 + 먹 점
    ell((0.285, -0.09, 0.225), 0.016, paper, sq=(1.2, 0.4, 0.8))
    ell((0.29, -0.11, 0.225), 0.008, dark)
    # 폭탄: 부리에 문 옅은 먹 공 (진먹 테 · 비운 종이 빛) + 심지 불꽃
    c = Vector((0.55, -0.02, 0.15))
    ell(tuple(c), 0.085, bomb, sq=(1, 0.5, 1))
    ring = [(c.x + math.cos(math.radians(a)) * 0.088, -0.07, c.z + math.sin(math.radians(a)) * 0.088)
            for a in range(110, 470, 30)]
    sweep(ring, press(0.016, 1.0, 0.2, 0.4), wet, n=6, sq=(0.4, 1), name='bring')
    ell((c.x - 0.03, -0.09, c.z + 0.035), 0.018, paper, sq=(1, 0.4, 1))
    sweep([(c.x + 0.04, -0.07, c.z + 0.07), (c.x + 0.07, -0.07, c.z + 0.12), (c.x + 0.06, -0.07, c.z + 0.16)],
          press(0.009, 1.0, 0.0, 0.6), dark, n=5, name='fuse')
    sp = Vector((c.x + 0.06, -0.08, c.z + 0.17))
    ell(tuple(sp), 0.022, paper, sq=(1, 0.4, 1))
    for a in (20, 70, 120, 160, -20):
        d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        flick([sp + d * 0.03, sp + d * 0.065], 0.008, dark, n=4, start=1.0, peak=0.0, tail=0.4)
    # 날개: 가까운 날개 진먹 (어깨에서 뒤 · 위로 치켜듦) · 먼 날개 옅게, 끝깃 갈라짐
    for y, m, up, dx in ((0.07, wingl, 0.06, 0.05), (-0.06, wing, 0.0, 0.0)):
        sh = Vector((0.06 + dx, y, 0.12))
        wr = Vector((-0.08 + dx, y, 0.34 + up))
        sweep([sh, Vector((0.0 + dx, y, 0.26 + up)), wr], press(0.075, 1.0, 0.1, 0.5), m, n=8, sq=(0.45, 1.0),
              name='cwing')
        for k in range(5):
            f = k / 4
            a = math.radians(150 + 40 * f)
            d = Vector((math.cos(a), 0, math.sin(a)))
            o = wr + Vector((0.02 * f, 0, -0.05 * f))
            L = 0.22 - 0.05 * f
            flick([o, o + d * L * 0.5 + Vector((0, 0, 0.02)), o + d * L], 0.026, m, n=6, sq=(0.4, 1.0),
                  start=1.0, peak=0.1, tail=0.8)
    # 꽁지: 뒤로 쐐기꼴 (진먹 셋)
    for k, (a, L) in enumerate(((175, 0.2), (190, 0.22), (205, 0.18))):
        d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        o = Vector((-0.2, -0.02, 0.02))
        flick([o, o + d * L * 0.5, o + d * L], 0.035, wing if k != 1 else dark, n=6, sq=(0.4, 1.0), start=1.0,
              peak=0.1, tail=0.7)
    # 다리: 껑충 뛰는 두 다리 (하나는 앞으로 뻗고 하나는 뒤로 차고) + 발가락
    for p0, p1, p2 in (((0.02, -0.02, -0.04), (0.08, -0.02, -0.14), (0.16, -0.02, -0.2)),
                       ((-0.06, 0.03, -0.03), (-0.12, 0.03, -0.12), (-0.22, 0.03, -0.16))):
        sweep([p0, p1, p2], press(0.014, 1.0, 0.0, 0.3), dark, n=5, name='cleg')
        q = Vector(p2)
        for k in range(3):
            a = math.radians(-60 + 50 * k) if p2[0] > 0 else math.radians(-150 + 50 * k)
            d = Vector((math.cos(a), 0, math.sin(a)))
            flick([q, q + d * 0.05], 0.007, dark, n=4, start=1.0, peak=0.0, tail=0.5)


def arm_chicken():
    b = _board()
    _cfg(seed=101, scrap=(0.05, 0.06), tone=0.02, prefer=(0, 1))
    rnd = random.Random(101)
    body = ink('cw_body', 0.95, shade=0.15, streak='x', along=1.4, across=70, dry=1.1)
    wing = ink('cw_wing', 0.95, shade=0.1, streak='uv', along=3, across=95, dry=1.8, load=(0.3, 2.2))
    wingl = ink('cw_wingl', 0.55, shade=0.1, streak='uv', along=3, across=95, dry=1.9, load=(0.3, 2.0))
    dark = ink('cw_dark', 1.0, flat=True)
    paper = ink('cw_paper', 0.0, flat=True)
    bomb = ink('cw_bomb', 0.42, shade=0.35, streak='x', along=1.5, across=45, dry=0.6)
    wet = ink('cw_wet', 0.95, shade=0.0, streak='uv', along=3, across=80, dry=1.2, load=(0.2, 1.2))
    dust = ink('cw_dust', 0.4, shade=0.05, streak='uv', along=2, across=110, dry=2.4, ao=0, load=(0.6, 2.6))
    # 셋: 앞 까마귀 크게 (오른쪽), 뒤 둘이 엇갈려 따라옴
    if not b:
        places = (((0.3, -0.05, -0.12), 1.25), ((-0.28, 0.04, 0.12), 1.0), ((-0.78, 0.08, -0.18), 0.86))
    else:
        places = (((0.22, -0.05, -0.1), 1.25), ((-0.2, 0.04, 0.16), 1.0), ((-0.52, 0.08, -0.12), 0.86))
    for loc, s in places:
        b0 = _snap()
        _crow(body, wing, wingl, dark, paper, bomb, wet)
        _xf_new(b0, loc=loc, ry=-6, s=s)
    if not b:
        # 발밑 흙먼지 (마른 붓 가로) + 앞에서 먼저 터진 작은 폭발 (먹 튀김 방사)
        for x0, z0, L in ((-0.95, -0.44, 0.5), (-0.4, -0.38, 0.4), (0.1, -0.48, 0.45)):
            sweep([(x0, -0.02, z0), (x0 + L * 0.5, -0.02, z0 + 0.02), (x0 + L, -0.02, z0)], press(0.02, 1.0, 0.1, 0.6),
                  dust, n=6, sq=(1, 0.4), name='dust')
        c = Vector((1.08, -0.06, -0.16))
        ell(tuple(c), 0.06, paper, sq=(1, 0.4, 1))
        for k in range(11):
            a = math.radians(k * 33 + rnd.uniform(-8, 8))
            d = Vector((math.cos(a), 0, math.sin(a)))
            L = rnd.uniform(0.12, 0.22)
            flick([c + d * 0.07, c + d * (0.07 + L * 0.5), c + d * (0.07 + L)], 0.02, wet if k % 2 else dark, n=5,
                  start=1.0, peak=0.0, tail=0.5)
        for _ in range(6):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(0.3, 0.4)
            ell((c.x + math.cos(a) * r, -0.06, c.z + math.sin(a) * r), rnd.uniform(0.01, 0.02), dark)


# ---------------------------------------------------------------- 눈사태 (진먹 벼랑을 비운 종이 눈덩이가 말리며 쏟아져 내림)
def arm_m_avalanche():
    b = _board()
    _cfg(seed=103, scrap=(0.05, 0.05), tone=0.03, prefer=(1, 0), bleed=0.8)
    rnd = random.Random(103)
    cliff = ink('av_cliff', 0.8, shade=0.15, streak='z', along=1.4, across=70, dry=1.4)
    cliffd = ink('av_cliffd', 0.97, shade=0.1, streak='uv', along=3, across=95, dry=1.6, load=(0.35, 2.0))
    cun = ink('av_cun', 0.95, shade=0.1, streak='uv', along=2, across=80, dry=1.6, load=(0.3, 1.6))
    snow = ink('av_snow', 0.0, flat=True)
    curl = ink('av_curl', 0.88, shade=0.1, streak='uv', along=3, across=95, dry=1.6, load=(0.4, 2.0))
    shade = ink('av_shade', 0.22, shade=0.0, streak='uv', along=2, across=60, dry=1.4, ao=0, load=(0.5, 1.2))
    sky = ink('av_sky', 0.2, shade=0.05, streak='x', along=0.8, across=45, dry=2.4, ao=0)
    speed = ink('av_speed', 0.45, shade=0.05, streak='uv', along=2, across=120, dry=2.6, ao=0, load=(0.65, 2.6))
    mist = ink('av_mist', 0.14, shade=0.0, streak='x', along=0.6, across=50, dry=1.6, ao=0)
    dark = ink('av_dark', 1.0, flat=True)
    # 산: 진먹 봉우리 (오른쪽이 가파른 벼랑, 왼쪽 비탈을 눈이 쓸어 내려옴) + 정상의 흰 눈갓
    M = [(-1.05, -0.72), (-0.6, -0.3), (-0.2, 0.15), (0.15, 0.55), (0.38, 0.86), (0.5, 0.82), (0.66, 0.6),
         (0.85, 0.3), (1.0, 0.0), (1.08, -0.72)]
    prism(M, 0.02, cliff, y=0.15, bevel=0)
    sweep([(x + 0.012, 0.1, z) for x, z in M[4:9]], press(0.045, 1.0, 0.1, 0.6), cliffd, n=6, sq=(0.4, 1),
          name='ridge', seg=2)
    prism([(0.26, 0.66), (0.38, 0.86), (0.5, 0.82), (0.6, 0.68), (0.52, 0.62), (0.44, 0.7), (0.36, 0.58)], 0.02, snow,
          y=0.1, bevel=0)
    # 그늘 벼랑 준법 (오른쪽 면, 비스듬히 찍은 짧은 진먹)
    for _ in range(30 if not b else 14):
        x = rnd.uniform(0.3, 1.0); z = rnd.uniform(-0.6, 0.55)
        if z > 0.86 - abs(x - 0.45) * 1.9 or x < 0.25 + (z + 0.2) * 0.2:
            continue
        L = rnd.uniform(0.08, 0.15)
        flick([(x, 0.1, z), (x + L * 0.4, 0.1, z - L * 0.5), (x + L * 0.55, 0.1, z - L)], 0.022, cun, n=5,
              sq=(0.5, 1), start=1.0, peak=0.0, tail=0.5)
    # 하늘 바림 (카드만): 흰 눈보라를 둘레 먹으로 살림
    if not b:
        prism([(-1.12, -0.35), (-1.14, 0.55), (-0.7, 0.98), (0.0, 1.1), (0.55, 1.06), (0.3, 0.7), (-0.2, 0.2),
               (-0.7, -0.3)], 0.02, sky, y=0.3, bevel=0)
    # 눈사태: 정상 어깨에서 왼쪽 비탈을 따라 커지며 말려 내려오는 흰 덩이 (비운 종이). 위 · 바깥 가장자리만 먹 말림
    A, Bp = Vector((0.36, 0, 0.8)), Vector((-1.0, 0, -0.68))
    nrm = Vector((0.74, 0, -0.67))
    lobes = []
    N = 6
    for i in range(N):
        f = 0.08 + 0.8 * i / (N - 1)
        r = 0.11 + 0.27 * f
        c = A.lerp(Bp, f) + nrm * r * 0.35 + Vector((0, 0, 0.03 * math.sin(i * 2.3)))
        lobes.append((c, r))
    fill = [(0.42, 0.78)] + [(c.x + nrm.x * r * 0.4, c.z + nrm.z * r * 0.4) for c, r in lobes] + [(-0.5, -0.72),
                                                                                                  (-1.1, -0.72)]
    fill += [(c.x - nrm.x * r * 0.3, c.z - nrm.z * r * 0.3) for c, r in lobes[::-1]]
    prism(fill, 0.02, snow, y=0.0, bevel=0)
    for i, (c, r) in enumerate(lobes):
        ell((c.x, 0.0, c.z), r, snow, sq=(1.1, 0.12, 0.95))
    for i, (c, r) in enumerate(lobes):
        a0 = 40 + rnd.uniform(-10, 10)
        a1 = 215 + rnd.uniform(-10, 10)
        pts = [(c.x + math.cos(math.radians(a0 + (a1 - a0) * k / 10)) * r * 1.1, -0.05,
                c.z + math.sin(math.radians(a0 + (a1 - a0) * k / 10)) * r * 0.95) for k in range(11)]
        sweep(pts, press(0.018 + 0.02 * i / N, 0.6, 0.4, 0.7), curl, n=6, sq=(0.4, 1), name='curl')
        # 덩이 아래쪽 옅은 바림 (부피)
        sh = [(c.x + math.cos(math.radians(a)) * r * 0.78, -0.03, c.z + math.sin(math.radians(a)) * r * 0.7)
              for a in range(190, 300, 18)]
        sweep(sh, press(0.03 + 0.03 * i / N, 0.8, 0.3, 0.8), shade, n=6, sq=(0.3, 1), name='shade')
    # 쓸려 내리는 기세: 덩이 위로 흐름 방향 마른 획 (카드) · 튀는 눈덩이
    D = (Bp - A).normalized()
    if not b:
        for off, s0, L in ((0.42, 0.15, 0.5), (0.55, 0.35, 0.45), (0.36, 0.55, 0.4)):
            o = A.lerp(Bp, s0) - nrm * off + Vector((0, -0.04, 0))
            sweep([o, o + D * L * 0.5, o + D * L], press(0.022, 0.3, 0.6, 0.5), speed, n=6, sq=(0.4, 1), name='speed')
    for _ in range(8 if not b else 4):
        f = rnd.uniform(0.3, 0.95)
        c = A.lerp(Bp, f) - nrm * rnd.uniform(0.3, 0.5)
        r = rnd.uniform(0.02, 0.04)
        ell((c.x, -0.02, c.z), r * 1.35, dark, sq=(1, 0.3, 1))
        ell((c.x, -0.06, c.z), r, snow, sq=(1, 0.3, 1))
    if not b:
        for z, x0, x1 in ((-0.76, -1.05, 0.3), (-0.82, -0.2, 1.05)):
            flick([(x0, -0.1, z), ((x0 + x1) / 2, -0.1, z + 0.02), (x1, -0.1, z)], 0.05, mist, n=8, sq=(1, 0.35),
                  start=0.5, peak=0.4, tail=0.8)


# ---------------------------------------------------------------- 우박 (옅은 먹구름 띠에서 비스듬히 쏟아지는 모난 얼음 알)
def arm_a_hail():
    b = _board()
    _cfg(seed=107, scrap=(0.05, 0.05), tone=0.02, prefer=(1, 0))
    rnd = random.Random(107)
    cloud = ink('hl_cloud', 0.48, shade=0.05, streak='x', along=0.9, across=40, dry=1.3, ao=0.1)
    cloudl = ink('hl_cloudl', 0.24, shade=0.05, streak='x', along=0.9, across=40, dry=1.3, ao=0)
    belly = ink('hl_belly', 0.9, shade=0.1, streak='uv', along=3, across=100, dry=1.8, load=(0.4, 2.2))
    rim = ink('hl_rim', 0.97, flat=True)
    ice = ink('hl_ice', 0.0, flat=True)
    icesh = ink('hl_icesh', 0.3, flat=True)
    trail = ink('hl_trail', 0.5, shade=0.05, streak='uv', along=2, across=120, dry=2.4, ao=0, load=(0.6, 2.6))
    D = Vector((0.36, 0, -1)).normalized()
    # 구름: 납작한 가로 띠 (위는 옅게 마르고 아래 배는 진먹 가로 획)
    cz = 0.66 if not b else 0.58
    for x, z, r, m in ((-0.55, cz + 0.06, 0.22, cloudl), (0.5, cz + 0.08, 0.24, cloudl), (0.0, cz + 0.14, 0.28, cloudl),
                       (-0.3, cz, 0.24, cloud), (0.26, cz + 0.02, 0.26, cloud), (-0.72, cz - 0.04, 0.14, cloud),
                       (0.7, cz - 0.02, 0.15, cloud)):
        ell((x, 0.05, z), r, m, sq=(1.5, 0.3, 0.55))
    sweep([(-0.86, -0.02, cz - 0.1), (-0.3, -0.02, cz - 0.15), (0.3, -0.02, cz - 0.13), (0.86, -0.02, cz - 0.08)],
          press(0.035, 1.0, 0.1, 0.6), belly, n=6, sq=(0.4, 1), name='belly')
    # 얼음 알: 모난 종이 덩이 + 진먹 테 (뒤에 조금 큰 먹 판) + 아래 옅은 그늘 + 뒤로 끌리는 마른 획
    n = 20 if not b else 13
    placed = []
    tries = 0
    while len(placed) < n and tries < 600:
        tries += 1
        x = rnd.uniform(-0.82, 0.78) if not b else rnd.uniform(-0.55, 0.55)
        z = rnd.uniform(-0.9, cz - 0.25) if not b else rnd.uniform(-0.75, cz - 0.25)
        r = rnd.uniform(0.035, 0.07) * (1.25 if b else 1.0)
        if any((Vector((x, 0, z)) - Vector((px, 0, pz))).length < (r + pr) * 1.9 for px, pz, pr in placed):
            continue
        placed.append((x, z, r))
    for x, z, r in placed:
        k = rnd.randint(5, 7)
        a0 = rnd.uniform(0, 6.3)
        poly = []
        for j in range(k):
            a = a0 + 2 * math.pi * j / k
            rr = r * rnd.uniform(0.75, 1.1)
            poly.append((math.cos(a) * rr, math.sin(a) * rr * 0.95))
        prism([(x + px * 1.35, z + pz * 1.35) for px, pz in poly], 0.01, rim, y=0.0, bevel=0)
        prism([(x + px, z + pz) for px, pz in poly], 0.01, ice, y=-0.03, bevel=0)
        prism([(x + px * 0.55 + r * 0.25, z + pz * 0.5 - r * 0.3) for px, pz in poly], 0.01, icesh, y=-0.05, bevel=0)
        L = r * (5.0 if not b else 3.0)
        p0 = Vector((x, -0.01, z)) - D * r * 1.3
        sweep([p0, p0 - D * L * 0.5, p0 - D * L], press(r * 0.42, 1.0, 0.0, 0.6), trail, n=5, sq=(0.4, 1),
              seg=4, name='trail')
    # 바닥에서 튀어 오르는 알 · 얼어붙은 줄 (카드만)
    if not b:
        sweep([(-0.95, -0.02, -1.0), (0.0, -0.02, -0.98), (0.95, -0.02, -1.0)], press(0.016, 1.0, 0.1, 0.8), belly,
              n=5, sq=(0.5, 1), name='ground')
        for x in (-0.6, -0.1, 0.45):
            for a in (60, 120):
                d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
                p = Vector((x, -0.03, -0.97))
                flick([p + d * 0.02, p + d * 0.08], 0.008, rim, n=4, start=1.0, peak=0.0, tail=0.4)


WEAPONS = {
    'arm_whale': (arm_whale, (0, 0), '#000000'),
    'arm_m_rockfall': (arm_m_rockfall, (0, 0), '#000000'),
    'arm_m_comet': (arm_m_comet, (0, 0), '#000000'),
    'arm_a_ducks': (arm_a_ducks, (0, 0), '#000000'),
    'arm_a_boltrain': (arm_a_boltrain, (0, 0), '#000000'),
    'arm_c_surf': (arm_c_surf, (0, 0), '#000000'),
    'arm_pistol': (arm_pistol, (2, 0), '#000000', 22),
    'arm_su_wolf': (arm_su_wolf, (2, 0), '#000000'),
    'arm_dragon': (arm_dragon, (0, 0), '#000000'),
    # 4차 (12-05): 수묵에 딱 맞는 무기 넷
    'arm_su_owl': (arm_su_owl, (0, 0), '#000000', -9),
    'arm_monkey': (arm_monkey, (0, 0), '#000000'),
    'arm_tornado': (arm_tornado, (10, 0), '#000000'),
    'arm_t_icewall': (arm_t_icewall, (0, 0), '#000000'),
    # 6차 (12-05 다시 배정)
    'arm_chicken': (arm_chicken, (0, 0), '#000000'),
    'arm_m_avalanche': (arm_m_avalanche, (0, 0), '#000000'),
    'arm_a_hail': (arm_a_hail, (0, 0), '#000000'),
}


# ===================================================================== 공격 그림 (12-07): 넓은 쓸기 벽 조각
# 게임이 가로로 겹쳐 이어 화면 폭 벽으로 씀: 옆에서 본 조각 하나, 밑변 평평 · 좌우 끝 높이 같음, 아래 1/3 은 몸이 꽉 참.
# 좌우 끝 (이음매) 엔 세로 먹선을 두지 않는다.
def _stretch(before, sx, sz):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Matrix.Diagonal(Vector((sx, 1.0, sz, 1.0))))


def atk_surf():
    """해일 돌격 벽 조각: arm_c_surf 의 먹 결 (옅은 바림 물 몸 · 진먹 마루 한 획 · 손톱 물보라) 로 왼쪽으로 말리는 물마루."""
    _cfg(seed=97, scrap=(0.05, 0.06), tone=0.02, prefer=(1, 0), bleed=0.35)
    b0 = _snap()
    rnd = random.Random(98)
    face = ink('as_face', 0.36, shade=0.1, streak='x', along=1.2, across=50, dry=1.0, grad=('z', 0.4, -0.5, 0.3))
    deep = ink('as_deep', 0.62, shade=0.1, streak='x', along=1.0, across=55, dry=1.2, grad=('z', -0.2, -0.5, 0.2))
    crest = ink('as_crest', 0.97, shade=0.1, streak='uv', along=2.5, across=95, dry=1.3, load=(0.3, 1.6))
    line = ink('as_line', 0.75, shade=0.1, streak='uv', along=3, across=90, dry=1.8, load=(0.35, 2.0))
    linel = ink('as_linel', 0.5, shade=0.1, streak='uv', along=3, across=90, dry=1.9, load=(0.35, 2.0))
    dark = ink('as_dark', 1.0, flat=True)
    X, ZB = 0.8, -0.5
    # 물 몸 (옅은 바림): 왼쪽 골 → 가운데 마루로 솟음 → 오른쪽으로 등이 내려감. 좌우 끝 높이 같음
    body = [(-X, ZB), (-X, -0.1), (-0.6, -0.12), (-0.4, -0.08), (-0.22, 0.0), (-0.08, 0.14), (0.0, 0.3),
            (0.08, 0.44), (0.24, 0.54), (0.42, 0.46), (0.56, 0.26), (0.68, 0.04), (X, -0.1), (X, ZB)]
    prism(body, 0.02, face, y=0.02, bevel=0)
    # 말린 혀 밑 (비운 종이 대신 옅은 바림으로 채움)
    prism([(0.0, 0.3), (0.08, 0.46), (-0.08, 0.54), (-0.24, 0.48), (-0.32, 0.34)], 0.02, face, y=0.02, bevel=0)
    # 아래 1/3: 더 짙은 바림 띠 (위 끝은 출렁임, 밑변 평평)
    top = [(-X + 2 * X * i / 16, -0.22 + 0.025 * math.sin(i * 1.3)) for i in range(17)]
    prism(top + [(X, ZB), (-X, ZB)], 0.02, deep, y=0.0, bevel=0)
    # 마루 선: 왼쪽 골에서 솟아 말려 넘어오는 진먹 한 획 (이음매 앞에서 시작)
    lip = [(-0.72, -0.12), (-0.56, -0.12), (-0.4, -0.07), (-0.22, 0.01), (-0.08, 0.15), (0.0, 0.31), (0.08, 0.46),
           (0.24, 0.56), (0.1, 0.62), (-0.08, 0.6), (-0.24, 0.5), (-0.34, 0.36), (-0.32, 0.26)]
    sweep([(x, -0.04, z) for x, z in lip], press(0.05, 0.3, 0.55, 0.5), crest, n=8, sq=(0.4, 1.0), name='lip')
    # 등 쪽 선 (옅게, 오른쪽 끝 앞에서 끝남)
    sweep([(0.24, -0.04, 0.56), (0.44, -0.04, 0.46), (0.58, -0.04, 0.24), (0.72, -0.04, -0.06)],
          press(0.03, 1.0, 0.1, 0.8), linel, n=6, sq=(0.4, 1.0), name='back')
    # 물결 결: 앞면을 따라 솟는 나란한 곡선
    for k in range(3):
        s = 0.12 + 0.12 * k
        pts = [(-0.55 + s, -0.03, -0.16 + s * 0.1), (-0.25 + s * 0.8, -0.03, -0.05 + s * 0.3),
               (-0.02 + s * 0.6, -0.03, 0.14 + s * 0.4), (0.08 + s * 0.45, -0.03, 0.32 + s * 0.15)]
        sweep(pts, press(0.02, 1.0, 0.1, 0.8), line if k % 2 == 0 else linel, n=6, sq=(0.4, 1.0), name='flow')
    # 아래 띠의 가로 물결 (이음매 앞뒤로 조금 비움)
    for z, x0, x1, m in ((-0.3, -0.7, 0.1, line), (-0.38, -0.2, 0.7, linel), (-0.44, -0.62, 0.3, linel)):
        sweep([(x0, -0.05, z), ((x0 + x1) / 2, -0.05, z + 0.025), (x1, -0.05, z)], press(0.018, 0.6, 0.4, 0.8), m,
              n=6, sq=(0.4, 1), name='sea')
    # 물보라 손톱: 말린 혀 끝에서 아래로 갈고리처럼
    for k in range(5):
        f = k / 4
        o = Vector((-0.33, -0.05, 0.28)).lerp(Vector((0.12, -0.05, 0.62)), f) + \
            Vector((-0.05, 0, 0.05)) * math.sin(math.pi * f)
        d = Vector((-0.6, 0, -1.0)).normalized()
        flick([o, o + d * 0.06 + Vector((-0.03, 0, 0)), o + d * 0.1 + Vector((0.02, 0, -0.02))], 0.024, crest, n=5,
              sq=(0.4, 1.0), start=1.0, peak=0.0, tail=0.6)
    # 튀는 물방울 (진먹 점) 몇
    for _ in range(5):
        ell((rnd.uniform(-0.45, 0.15), -0.06, rnd.uniform(0.6, 0.72)), rnd.uniform(0.012, 0.02), dark)
    _stretch(b0, 1.06, 0.9)


def atk_avalanche():
    """눈사태 벽 조각: arm_m_avalanche 의 결 (비운 종이 눈 덩이 · 위 바깥만 진먹 말림 · 아래 옅은 바림) 으로
    굴러 오는 눈 더미 한 줄. 밑은 꽉 찬 눈 몸 (아래로 갈수록 옅은 먹 바림), 위는 크고 작은 눈보라 덩이."""
    _cfg(seed=103, scrap=(0.05, 0.05), tone=0.03, prefer=(1, 0), bleed=0.35)
    rnd = random.Random(104)
    b0 = _snap()
    snow = ink('aa_snow', 0.0, flat=True)
    curl = ink('aa_curl', 0.88, shade=0.1, streak='uv', along=3, across=95, dry=1.6, load=(0.4, 2.0))
    shade = ink('aa_shade', 0.22, shade=0.0, streak='uv', along=2, across=60, dry=1.4, ao=0, load=(0.5, 1.2))
    base = ink('aa_base', 0.3, shade=0.05, streak='x', along=1.0, across=50, dry=1.6, ao=0, grad=('z', -0.2, -0.5, 0.25))
    dark = ink('aa_dark', 1.0, flat=True)
    X, ZB = 0.8, -0.5
    # 덩이 (가운데가 가장 크고 앞으로 굴러 나옴, 좌우 끝은 같은 높이)
    lobes = [(-0.64, -0.06, 0.18), (-0.36, 0.04, 0.25), (-0.02, 0.14, 0.32), (0.34, 0.05, 0.26), (0.64, -0.06, 0.18)]
    # 몸: 밑변 평평 + 덩이 아랫부분을 메움
    body = [(-X, ZB), (-X, -0.06)] + [(c[0], c[1] - 0.02) for c in lobes] + [(X, -0.06), (X, ZB)]
    prism(body, 0.02, snow, y=0.02, bevel=0)
    # 아래 1/3: 옅은 먹 바림 (눈 무게 · 그늘), 위 끝은 고르지 않게
    top = [(-X + 2 * X * i / 16, -0.24 + 0.03 * math.sin(i * 1.7 + 0.4)) for i in range(17)]
    prism(top + [(X, ZB), (-X, ZB)], 0.02, base, y=0.0, bevel=0)
    for c in lobes:
        ell((c[0], 0.0, c[1]), c[2], snow, sq=(1.1, 0.12, 0.95))
    # 덩이마다 위 · 왼쪽 바깥 가장자리만 진먹 말림 (덩이 안쪽으로 감겨 듦) + 아래쪽 옅은 바림
    for i, (cx, cz, r) in enumerate(lobes):
        a0 = 30 + rnd.uniform(-8, 8)
        a1 = 200 + rnd.uniform(-8, 8)
        pts = [(cx + math.cos(math.radians(a0 + (a1 - a0) * k / 10)) * r * 1.1 * (1 - 0.12 * k / 10), -0.05,
                cz + math.sin(math.radians(a0 + (a1 - a0) * k / 10)) * r * 0.95 * (1 - 0.12 * k / 10)) for k in range(11)]
        # 감겨 드는 끝 (말림)
        e = Vector(pts[-1])
        pts += [(e.x + r * 0.2, -0.05, e.z - r * 0.18), (e.x + r * 0.36, -0.05, e.z - r * 0.06)]
        sweep(pts, press(0.016 + 0.024 * r, 0.6, 0.35, 0.7), curl, n=6, sq=(0.4, 1), name='curl')
        sh = [(cx + math.cos(math.radians(a)) * r * 0.75, -0.03, cz + math.sin(math.radians(a)) * r * 0.66)
              for a in range(200, 330, 18)]
        sweep(sh, press(0.04 * r / 0.25, 0.8, 0.3, 0.8), shade, n=6, sq=(0.3, 1), name='shade')
    # 몸 안 굴러 내리는 결 (옅은 짧은 획) 몇
    for x0, z0 in ((-0.5, -0.3), (-0.1, -0.36), (0.3, -0.3), (0.55, -0.4), (-0.32, -0.42)):
        sweep([(x0, -0.04, z0), (x0 + 0.08, -0.04, z0 + 0.03), (x0 + 0.16, -0.04, z0)], press(0.02, 0.6, 0.4, 0.8),
              shade, n=5, sq=(0.4, 1), name='roll')
    # 튀는 눈덩이 (진먹 테 + 종이) 몇, 위로
    for x, z, r in ((-0.48, 0.38, 0.035), (0.22, 0.58, 0.03), (0.5, 0.36, 0.04), (-0.18, 0.52, 0.025)):
        ell((x, -0.02, z), r * 1.35, dark, sq=(1, 0.3, 1))
        ell((x, -0.06, z), r, snow, sq=(1, 0.3, 1))
    _stretch(b0, 1.08, 0.96)


WEAPONS.update({
    'atk_surf': (atk_surf, (0, 0), '#000000'),
    'atk_avalanche': (atk_avalanche, (0, 0), '#000000'),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷만 (먹 그림 + 둘레 조금 번진 종이빛). 판에서 아주 작게 쓰므로 덩어리 하나 · 굵은 먹 결.
def fx_shot_sumi():
    """탄: 오른쪽 머리는 진먹을 꾹 눌러 찍은 점, 뒤 (왼쪽) 로는 붓을 끌며 마른 비백 꼬리."""
    _cfg(seed=211, bleed=0.3, tone=0.02)
    head = ink('fs_head', 1.0, shade=0.05, streak='x', along=1.0, across=60, dry=0.6, ao=0)
    tail = ink('fs_tail', 0.92, shade=0.05, streak='uv', along=2.2, across=120, dry=1.6, ao=0, load=(0.55, 2.6))
    tail2 = ink('fs_tail2', 0.6, shade=0.05, streak='uv', along=2.2, across=120, dry=2.0, ao=0, load=(0.6, 2.8))
    # 꼬리: 머리에서 왼쪽으로 끌어 낸 획 (머리 쪽이 굵고 진함 -> 끝은 갈라져 마름)
    sweep([(0.28, -0.02, 0.0), (-0.1, -0.02, 0.012), (-0.5, -0.02, -0.004), (-0.92, -0.02, 0.01)],
          lambda t: 0.13 * (1 - t) ** 0.7 + 0.01, tail, n=10, sq=(0.4, 1.0), name='tail')
    sweep([(0.2, -0.01, 0.07), (-0.2, -0.01, 0.1), (-0.62, -0.01, 0.085)],
          lambda t: 0.05 * (1 - t) ** 0.8 + 0.006, tail2, n=8, sq=(0.4, 1.0), name='tail2')
    sweep([(0.2, -0.01, -0.07), (-0.18, -0.01, -0.1), (-0.55, -0.01, -0.09)],
          lambda t: 0.045 * (1 - t) ** 0.8 + 0.006, tail2, n=8, sq=(0.4, 1.0), name='tail3')
    # 머리: 붓을 눌러 찍은 점 (앞이 조금 뾰족한 물방울)
    ell((0.3, -0.06, 0.0), 0.15, head, sq=(1.25, 0.4, 1.0))
    ell((0.42, -0.07, 0.0), 0.09, head, sq=(1.2, 0.4, 0.9))


def fx_beam_sumi():
    """광선 토막: 가운데는 먹을 안 댄 종이 (밝은 심), 위아래로 마른 붓을 가로로 끈 진먹 띠 · 비백."""
    _cfg(seed=223, bleed=0.25, tone=0.0)
    core = ink('fb_core', 0.0, flat=True)
    edge = ink('fb_edge', 0.95, shade=0.0, streak='uv', along=1.4, across=140, dry=1.7, ao=0)
    edge2 = ink('fb_edge2', 0.5, shade=0.0, streak='uv', along=1.4, across=140, dry=2.0, ao=0)
    X = 1.0
    prism([(-X, -0.13), (X, -0.13), (X, 0.13), (-X, 0.13)], 0.02, core, y=0.04, bevel=0)
    rnd = random.Random(224)
    for sgn in (1, -1):
        # 바깥 진먹 획 (굵기가 출렁이는 한 획, 좌우 끝까지 그대로)
        pts = [(-X + 2 * X * i / 8, -0.02, sgn * (0.17 + 0.012 * math.sin(i * 1.7 + sgn))) for i in range(9)]
        sweep(pts, [0.055 + 0.015 * math.sin(i * 2.3 + sgn) for i in range(9)], edge, n=8, sq=(0.4, 1.0),
              smooth=True, name='edge')
        # 안쪽 옅은 바림 획 (심 쪽으로 번진 먹)
        pts = [(-X + 2 * X * i / 8, -0.01, sgn * (0.105 + 0.01 * math.sin(i * 1.3))) for i in range(9)]
        sweep(pts, [0.024] * 9, edge2, n=6, sq=(0.4, 1.0), name='wash')
    # 심 안 결: 가로로 스친 아주 옅은 마른 획 둘
    for z in (0.035, -0.04):
        sweep([(-X, -0.03, z), (0.0, -0.03, z + rnd.uniform(-0.01, 0.01)), (X, -0.03, z)], [0.008] * 3, edge2,
              n=5, sq=(0.4, 1.0), name='grain')


def fx_boom_sumi():
    """폭발: 가운데 비운 종이 (밝은 심) 를 옅은 먹 바림이 받치고, 둘레로 진먹 불 혀가 붓 끝으로 튀어 나감."""
    _cfg(seed=233, bleed=0.3, tone=0.02)
    rnd = random.Random(234)
    core = ink('fo_core', 0.0, flat=True)
    wash = ink('fo_wash', 0.34, shade=0.0, streak='x', along=1.0, across=30, dry=0.8, ao=0)
    wash2 = ink('fo_wash2', 0.58, shade=0.0, streak='x', along=1.0, across=30, dry=1.0, ao=0)
    tongue = ink('fo_tongue', 0.97, shade=0.0, streak='uv', along=2.5, across=100, dry=1.5, ao=0, load=(0.3, 2.2))
    ell((0, 0.06, 0), 0.5, wash2, sq=(1.0, 0.2, 1.0))
    ell((0, 0.04, 0), 0.38, wash, sq=(1.0, 0.2, 1.0))
    # 불 혀: 밑동이 넓고 끝이 휘어 갈라지는 획 (길고 짧은 것 번갈아)
    n = 11
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.12, 0.12)
        L = (0.62 if i % 2 == 0 else 0.46) * rnd.uniform(0.9, 1.08)
        d = Vector((math.cos(a), 0, math.sin(a)))
        side = Vector((-d.z, 0, d.x)) * (0.06 if i % 3 else -0.06)
        p0 = d * 0.2
        pts = [p0 + Vector((0, -0.02, 0)), d * (0.2 + L * 0.45) + side * 0.5 + Vector((0, -0.02, 0)),
               d * (0.2 + L * 0.8) + side + Vector((0, -0.02, 0)), d * (0.2 + L) + side * 1.6 + Vector((0, -0.02, 0))]
        sweep(pts, press(0.12 if i % 2 == 0 else 0.095, 1.0, 0.0, 0.8), tongue, n=7, sq=(0.4, 1.0), name='tongue')
    # 심 둘레 진먹 고리 (눌러 돈 짧은 획 셋) + 비운 심
    for a0 in (20, 140, 260):
        pts = [(math.cos(math.radians(a0 + k * 12)) * 0.22, -0.03, math.sin(math.radians(a0 + k * 12)) * 0.22)
               for k in range(9)]
        sweep(pts, press(0.04, 0.8, 0.3, 0.7), tongue, n=6, sq=(0.4, 1.0), name='rim')
    ell((0, -0.05, 0), 0.19, core, sq=(1.0, 0.2, 1.0))


def fx_smoke_sumi():
    """연기 덩이: 옅은 젖은 먹 덩이 몇이 겹쳐 번지고, 안에 마른 붓 소용돌이 한 획."""
    _cfg(seed=241, bleed=0.35, tone=0.03)
    w1 = ink('fm_w1', 0.32, shade=0.05, streak='x', along=1.0, across=24, dry=0.8, ao=0, grad=('z', 0.3, -0.4, 0.14))
    w2 = ink('fm_w2', 0.48, shade=0.05, streak='x', along=1.0, across=24, dry=0.9, ao=0, grad=('z', 0.3, -0.4, 0.14))
    sw = ink('fm_sw', 0.7, shade=0.0, streak='uv', along=2.2, across=90, dry=1.8, ao=0, load=(0.5, 2.4))
    for x, z, r, m in ((-0.22, -0.08, 0.3, w2), (0.2, -0.12, 0.28, w2), (0.0, 0.18, 0.34, w1), (-0.3, 0.16, 0.2, w1),
                       (0.32, 0.12, 0.22, w1)):
        ell((x, 0.04, z), r, m, sq=(1.0, 0.2, 0.92))
    # 소용돌이 (밖에서 안으로 감기며 마름)
    pts = []
    for k in range(22):
        t = k / 21
        a = math.radians(200 - 400 * t)
        r = 0.34 * (1 - 0.75 * t)
        pts.append((math.cos(a) * r, -0.03, 0.04 + math.sin(a) * r * 0.9))
    sweep(pts, press(0.04, 0.9, 0.15, 0.8), sw, n=6, sq=(0.4, 1.0), name='swirl')


def fx_ring_sumi():
    """충격파 고리: 원상 (圓相) 한 획 — 붓을 꾹 대고 돌다 끝에서 들며 비백, 처음과 끝이 살짝 어긋남. 가운데는 빈다."""
    _cfg(seed=251, bleed=0.2, tone=0.0)
    st = ink('fr_st', 0.96, shade=0.0, streak='uv', along=2.0, across=160, dry=1.3, ao=0, load=(0.35, 2.4))
    R = 0.5
    pts = []
    for k in range(49):
        t = k / 48
        a = math.radians(110 - 352 * t)
        r = R * (1.0 + 0.025 * math.sin(t * 9) - 0.03 * t)
        pts.append((math.cos(a) * r, -0.02, math.sin(a) * r))
    sweep(pts, lambda t: (0.038 + 0.02 * math.sin(math.pi * min(1, t * 1.6))) * (1 - 0.55 * t ** 2.5) + 0.004,
          st, n=8, sq=(0.4, 1.0), seg=4, name='enso')


WEAPONS.update({
    'fx_shot_sumi': (fx_shot_sumi, (0, 0), '#000000'),
    'fx_beam_sumi': (fx_beam_sumi, (0, 0), '#000000'),
    'fx_boom_sumi': (fx_boom_sumi, (0, 0), '#000000'),
    'fx_smoke_sumi': (fx_smoke_sumi, (0, 0), '#000000'),
    'fx_ring_sumi': (fx_ring_sumi, (0, 0), '#000000'),
})
