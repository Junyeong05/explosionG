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


WEAPONS = {
    'arm_pistol': (arm_pistol, (2, 0), '#000000', 22),
    'arm_su_wolf': (arm_su_wolf, (2, 0), '#000000'),
    'arm_dragon': (arm_dragon, (0, 0), '#000000'),
}
