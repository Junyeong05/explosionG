"""c11 `gameicon` 샘플: 손그림 RPG 아이템 아이콘 결 (갈래 셋).

- arm_revolver   : 총 — 각인 리볼버 (푸른 쇠 · 금 상감 · 호두나무 손잡이, 약실에 불씨가 끓음)
- arm_sl_crystal : 정령 — 수정 정령 (금 발톱 받침이 쥔 보랏빛 수정구 + 떠도는 조각)
- arm_su_wolf    : 소환수 — 서리 늑대 (어두운 청회색 털 · 흰 가슴 · 얼음빛 눈과 서리 기운)

4차 (12-05, 그림체에 딱 맞는 무기 넷 = 빛나는 마법 아이템):
- arm_sl_genie   : 정령 — 지니 램프 (새긴 금 램프 + 루비, 주둥이에서 S 로 감아 오르는 푸른 연기)
- arm_m_timestop : 주문 — 시간 정지 모래시계 (금 판 · 꼰 기둥 · 톱니, 멈춘 채 떠 있는 하늘빛 모래)
- arm_r_freeze   : 광선 — 시간 동결 얼음 보석 (면마다 값 하나인 깎은 결정 + 자라난 서리 가시, 은 받침)
- arm_sp_goldcd  : 회전체 — 황금 원판 (룬 띠 · 한쪽으로 휜 톱날 테 · 가운데 주황 문양)
카드 컷 / 판 컷은 style_gameicon_post 가 C11_CUT 으로 가름.

좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import rig
from rig import toon, box, cyl, prism, slab, hull, limb, chunk, torus, loft, _link, NAVY


def glow(name, color, core=None, edge=None, **kw):
    """키트의 glow (edge · swirl 까지 받음)."""
    st = rig.STYLE
    if st is not None and hasattr(st, 'glow'):
        return st.glow(name, color, core, edge, **kw)
    return rig.glow_base(name, color, core)


def V(*a):
    return Vector(a)


def persp(k):
    """원근 세기 (카메라 거리 / 물건 크기). 무기마다 build 첫 줄에서 정한다."""
    if rig.STYLE is not None and hasattr(rig.STYLE, 'PERSP_K'):
        rig.STYLE.PERSP_K = k


# ---------------------------------------------------------------- 도구
def cr(pts, radii, k=4):
    P = [Vector(p) for p in pts]
    if len(P) < 3:
        return P, list(radii)
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    R = [radii[0]] + list(radii) + [radii[-1]]
    out, rr = [], []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1], E[i], E[i + 1], E[i + 2]
        for j in range(k):
            t = j / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            rr.append(R[i] + (R[i + 1] - R[i]) * (t * t * (3 - 2 * t)))
    out.append(P[-1]); rr.append(radii[-1])
    return out, rr


def tube(pts, radii, mat, n=10, sq=(1.0, 1.0), name='tube', smooth=True, cap=True, soft=0, up=None, **kw):
    if soft:
        pts, radii = cr(pts, radii, soft)
    P = [Vector(p) for p in pts]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    if up is None:
        up = Vector((0, 1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
    up = Vector(up)
    U = (up - T[0] * up.dot(T[0])).normalized()
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(P):
        if i:
            U = (U - T[i] * U.dot(T[i])).normalized()
        W = T[i].cross(U).normalized()
        r = max(radii[i], 0.003)
        rings.append([bm.verts.new(p + U * math.cos(a) * r * sq[0] + W * math.sin(a) * r * sq[1])
                      for a in (math.pi / n + 2 * math.pi * k / n for k in range(n))])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=smooth, sharp_angle=80, **kw)


def bez(p0, p1, p2, k=8):
    p0, p1, p2 = V(*p0), V(*p1), V(*p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / k for i in range(k + 1))]


def spike(base, tip, r, mat, n=6, bend=None, name='spike'):
    if bend is None:
        return limb(base, tip, r, r * 0.04, mat, n=n, name=name, smooth=True)
    pts = bez(base, bend, tip, 6)
    rad = [r * (1 - i / 6) ** 1.15 + 0.002 for i in range(7)]
    return tube(pts, rad, mat, n=n, name=name)


def ball(c, r, mat, n=16, rings=10, sq=(1, 1, 1), **kw):
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r * sq[2]), math.sin(t) * r * sq[0], math.sin(t) * r * sq[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, **kw)


def snap():
    return {o.name for o in bpy.context.scene.objects}


def xform(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def about(pivot, rot=(0, 0, 0), s=1.0):
    R = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    return (Matrix.Translation(V(*pivot)) @ R @ Matrix.Diagonal(Vector((s, s, s, 1)))
            @ Matrix.Translation(-V(*pivot)))


def lock(base, d, length, width, mat, nrm=(0, 0, 1), droop=0.25, thin=0.38):
    """털 타래: base 에서 d 쪽으로 휘며 끝이 뾰족한 납작한 덩이."""
    b = V(*base); d = V(*d).normalized(); nv = V(*nrm).normalized()
    side = d.cross(nv)
    if side.length < 1e-3:
        side = V(0, 1, 0)
    mid = b + d * length * 0.5 + nv * width * 0.3
    tipp = b + d * length - nv * length * droop
    return tube([tuple(b), tuple(mid), tuple(tipp)], [width, width * 0.7, 0.006], mat, n=7, sq=(1.0, thin),
                up=tuple(side.normalized()), soft=2, name='lock')


# ===================================================================== 리볼버
def arm_revolver():
    persp(2.2)
    blue = toon('blue', '#364256', shadow='#10141c', light='#8394ae', hi='#eef4fc', metal=True, spec=1.0,
                rough=0.12, rim='#8fc0ff', rim_k=0.55, mottle=0.03)
    blued = toon('blued', '#1d232e', shadow='#0a0d12', light='#46526a', hi='#aab8cc', metal=True, spec=0.9,
                 rough=0.14, rim='#7fb0ff', rim_k=0.5, mottle=0.03)
    polish = toon('polish', '#525c6c', shadow='#1a1f28', light='#a3aebd', hi='#ffffff', metal=True, spec=1.0,
                  rough=0.08, rim='#a8d4ff', rim_k=0.5, mottle=0.02)
    gold = toon('gold', '#b67a22', shadow='#5a300c', light='#e8b84e', hi='#fff0b0', metal=True, spec=1.0,
                rough=0.14, rim='#ffcf80', rim_k=0.45, mottle=0.04)
    wood = toon('wood', '#6e3218', shadow='#2c1008', light='#a8582e', hi='#d88c5a', spec=0.5, rough=0.3,
                rim='#ff9a66', rim_k=0.35, mottle=0.06, strokes=(0.22, (1.5, 6.0, 1.5)))
    bore = toon('bore', '#08090c', rim_k=0, mottle=0, spec=0, vgrad=0)
    ember = glow('ember', '#ff6410', core='#fff2c0', edge='#b0280a')
    # 실린더 (축 z=0, 총열은 맨 위 약실과 줄 맞춤) + 홈 + 약실의 불씨 (앞면이 보임)
    cx, cz, cr_ = 0.01, 0.0, 0.16
    cyl(cr_, 0.3, (cx, 0, cz), axis='X', mat=polish, n=24, bevel=0.014)
    for k in range(6):
        a = math.radians(30 + k * 60)
        y, z = math.cos(a) * cr_, cz + math.sin(a) * cr_
        box((0.19, 0.04, 0.04), (cx - 0.01, y, z), rot=(math.degrees(a), 0, 0), mat=blued, bevel=0.01,
            outline=False)
    for k in range(6):
        a = math.radians(90 + k * 60)
        y, z = math.cos(a) * 0.098, cz + math.sin(a) * 0.098
        cyl(0.042, 0.02, (cx + 0.15, y, z), axis='X', mat=gold, n=14, outline=False)
        cyl(0.03, 0.022, (cx + 0.155, y, z), axis='X', mat=ember, n=12, outline=False)
    cyl(0.032, 0.03, (cx + 0.16, 0, cz), axis='X', mat=gold, n=10)
    # 몸통: 뒤 덩이 + 실린더 위 띠 + 아래 띠 + 앞 아래 받침
    prism([(-0.36, -0.2), (-0.14, -0.2), (-0.14, 0.19), (-0.22, 0.24), (-0.32, 0.22), (-0.38, 0.1)], 0.16,
          blued, bevel=0.02)
    box((0.42, 0.13, 0.05), (0.04, 0, 0.19), mat=blued, bevel=0.015)
    box((0.4, 0.13, 0.05), (0.03, 0, -0.18), mat=blued, bevel=0.015)
    box((0.08, 0.12, 0.1), (0.2, 0, -0.14), mat=blued, bevel=0.015)
    # 총열: 둥근 몸 + 위 띠 + 아래 꽂을대
    cyl(0.058, 0.78, (0.6, 0, 0.098), axis='X', mat=blue, n=16)
    box((0.78, 0.05, 0.04), (0.6, 0, 0.16), mat=blue, bevel=0.012)
    cyl(0.03, 0.56, (0.46, 0, 0.0), axis='X', mat=blued, n=10)
    box((0.5, 0.045, 0.07), (0.44, 0, 0.045), mat=blued, bevel=0.012)
    cyl(0.04, 0.035, (0.73, 0, 0.0), axis='X', mat=polish, n=10)
    # 총구 금 고리 · 총구 · 가늠쇠 · 총열 뿌리 금 띠
    cyl(0.072, 0.06, (0.98, 0, 0.098), axis='X', mat=gold, n=18, bevel=0.012)
    cyl(0.032, 0.03, (1.01, 0, 0.098), axis='X', mat=bore, n=12, outline=False)
    box((0.06, 0.02, 0.06), (0.93, 0, 0.2), mat=gold, bevel=0.008)
    cyl(0.074, 0.05, (0.22, 0, 0.098), axis='X', mat=gold, n=18, bevel=0.012)
    # 총열 옆 금 덩굴 상감 (지그재그)
    for i in range(6):
        x = 0.3 + i * 0.105
        box((0.075, 0.012, 0.014), (x, -0.056, 0.098 + 0.014 * (-1) ** i), rot=(0, 24 * (-1) ** i, 0),
            mat=gold, bevel=0, outline=False)
    # 공이치기: 뒤로 젖힌 굵은 갈고리 + 홈 판
    prism([(-0.3, 0.17), (-0.17, 0.17), (-0.21, 0.27), (-0.34, 0.34), (-0.43, 0.31), (-0.33, 0.24)], 0.08,
          blued, bevel=0.014)
    # 손잡이: 아래로 휘며 뒤로 (호두나무) + 금 밑판 + 금 메달 (불씨 보석)
    grip = [(-0.16, -0.16), (-0.37, -0.16), (-0.52, -0.44), (-0.56, -0.68), (-0.44, -0.76), (-0.3, -0.68),
            (-0.22, -0.42), (-0.1, -0.2)]
    prism(grip, 0.15, wood, bevel=0.035)
    prism([(-0.56, -0.68), (-0.44, -0.76), (-0.42, -0.82), (-0.6, -0.74)], 0.16, gold, bevel=0.015)
    cyl(0.052, 0.02, (-0.38, -0.078, -0.44), axis='Y', mat=gold, n=16, bevel=0.006)
    cyl(0.03, 0.012, (-0.38, -0.09, -0.44), axis='Y', mat=ember, n=12, outline=False)
    # 방아쇠울 (금) + 방아쇠
    tube(bez((0.12, 0, -0.2), (0.14, 0, -0.42), (-0.14, 0, -0.3), 8), [0.022] * 9, gold, n=8, sq=(1, 1.5),
         name='guard')
    tube(bez((-0.0, 0, -0.19), (-0.05, 0, -0.27), (-0.02, 0, -0.34), 4), [0.024, 0.02, 0.017, 0.014, 0.011],
         polish, n=6, name='trigger')


# ===================================================================== 수정 정령
def arm_sl_crystal():
    persp(2.4)
    orb = glow('orb', '#7a2ee6', core='#e8c4ff', edge='#24084f', swirl=0.7)
    shine = glow('shine', '#ffffff', core='#ffffff', edge='#e8d8ff')
    bronze = toon('bronze', '#4a3326', shadow='#1e120d', light='#8a6648', hi='#e8c49a', metal=True, spec=0.8,
                  rough=0.2, rim='#c78cff', rim_k=0.65, mottle=0.05)
    gold = toon('gold', '#a8721e', shadow='#4e2a0a', light='#d8a848', hi='#f8e0a0', metal=True, spec=0.8,
                rough=0.18, rim='#e2a8ff', rim_k=0.55, mottle=0.04)
    stone = toon('stone', '#3a3848', shadow='#16141e', light='#6d6a80', spec=0.2, rough=0.4, rim='#b98cff',
                 rim_k=0.6, mottle=0.14)
    shard = toon('shard', '#8f5cf0', shadow='#3a1880', light='#d2b2ff', hi='#ffffff', spec=1.0, rough=0.08,
                 rim='#f0d8ff', rim_k=0.7, mottle=0.02, vgrad=0.15)
    O = V(0, 0, 0.78)
    R = 0.42
    ball(tuple(O), R, orb, n=28, rings=18)
    # 수정구 위 반사: 왼쪽 위 작은 타원 + 아래 초승달 되비침
    ball(tuple(O + V(-0.17, -0.31, 0.2)), 0.075, shine, n=12, rings=8, sq=(1.0, 0.5, 0.7))
    # 받침: 돌 받침 두 단 + 금 띠
    cyl(0.36, 0.12, (0, 0, 0.06), mat=stone, n=8, r2=0.3, bevel=0.02, smooth=False)
    cyl(0.32, 0.035, (0, 0, 0.135), mat=gold, n=24, bevel=0.008)
    cyl(0.2, 0.2, (0, 0, 0.25), mat=bronze, n=16, r2=0.14, bevel=0.015)
    cyl(0.25, 0.05, (0, 0, 0.37), mat=gold, n=24, bevel=0.012)
    # 발톱 넷: 받침에서 솟아 수정구를 움켜쥠 (끝이 안으로 휨)
    for k in range(4):
        a = math.radians(45 + k * 90 + 12)
        d = V(math.cos(a), math.sin(a), 0)
        p0 = V(0, 0, 0.38) + d * 0.18
        p1 = O + d * (R + 0.11) + V(0, 0, -0.18)
        p2 = O + d * (R + 0.08) + V(0, 0, 0.12)
        p3 = O + d * (R * 0.72) + V(0, 0, 0.36)
        pts, rr = cr([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], [0.075, 0.06, 0.042, 0.008], 4)
        tube(pts, rr, bronze, n=8, name='talon')
        # 마디 금 고리
        torus(0.05, 0.016, tuple(p1), mat=gold, n=12, m=5, rot=(0, 90, math.degrees(a)), name='knuckle')
    # 받침 앞 보석
    hull([(0.0, -0.33, 0.06), (0.06, -0.31, 0.06), (-0.06, -0.31, 0.06), (0, -0.32, 0.12), (0, -0.32, 0.0),
          (0, -0.37, 0.06)], glow('gem', '#c070ff', core='#ffe8ff'), name='gem')
    # 떠도는 조각 셋 (길쭉한 팔각 수정)
    rnd = random.Random(4)
    for (p, s, rot) in (((0.6, -0.15, 1.12), 0.13, (20, -30, 10)), ((-0.62, -0.05, 0.95), 0.1, (-15, 35, 0)),
                        ((0.46, 0.1, 0.38), 0.08, (40, 10, 30))):
        pts = []
        for i in range(6):
            aa = 2 * math.pi * i / 6
            for z in (-0.5, 0.5):
                pts.append((math.cos(aa) * s * 0.42, math.sin(aa) * s * 0.42, z * s * 1.3))
        pts += [(0, 0, s * 1.35), (0, 0, -s * 1.1)]
        hull(pts, shard, loc=p, rot=rot, name='shard')


# ===================================================================== 서리 늑대
def arm_su_wolf():
    persp(3.4)
    FS = (0.1, (1.0, 16.0, 16.0))
    fur = toon('fur', '#6a7688', shadow='#252c3a', light='#a9b6c6', hi='#e4ecf4', rim='#8fe6ff', rim_k=0.75,
               mottle=0.05, strokes=FS, vgrad=0.25, soft=1)
    furd = toon('furd', '#2e3644', shadow='#0f131b', light='#56637a', hi='#8a98ae', rim='#7fd8ff', rim_k=0.7,
                mottle=0.05, strokes=FS, vgrad=0.25, soft=1)
    pale = toon('pale', '#bcc8d4', shadow='#5a6678', light='#e8f0f6', hi='#ffffff', rim='#bff4ff', rim_k=0.55,
                mottle=0.04, strokes=FS, vgrad=0.2, soft=1)
    nose = toon('nose', '#121419', spec=0.9, rough=0.12, rim_k=0.3)
    maw = toon('maw', '#5c1420', shadow='#260810', light='#9a2f3a', spec=0.4, rim_k=0)
    fang = toon('fang', '#e8e2d4', light='#ffffff', spec=0.6, rim_k=0.2, mottle=0)
    claw = toon('claw', '#1a1c22', spec=0.7, rough=0.15, rim_k=0.3)
    eye = glow('eye', '#58e8ff', core='#ffffff', edge='#1a8fd0')
    frost = glow('frost', '#7fe9ff', core='#effcff', edge='#2a7fc0')
    # --- 몸: 앞으로 낮게 덮치는 자세 (어깨 높고 머리 낮음)
    secs = [((-0.86, 0, 0.9), 0.12, 0.13), ((-0.66, 0, 0.92), 0.19, 0.2), ((-0.38, 0, 0.92), 0.19, 0.18),
            ((-0.08, 0, 0.96), 0.21, 0.23), ((0.2, 0, 1.02), 0.25, 0.31), ((0.42, 0, 1.02), 0.26, 0.32),
            ((0.6, 0, 0.95), 0.2, 0.25), ((0.7, 0, 0.88), 0.12, 0.15)]
    # 먼 다리 (짙게)
    tube([(0.42, 0.16, 0.82), (0.36, 0.18, 0.5), (0.4, 0.19, 0.2), (0.44, 0.19, 0.05)],
         [0.14, 0.085, 0.058, 0.05], furd, n=10, soft=3, name='leg')
    spike((0.43, 0.19, 0.05), (0.57, 0.19, 0.02), 0.058, furd)
    tube([(-0.6, 0.15, 0.84), (-0.5, 0.17, 0.5), (-0.7, 0.18, 0.22), (-0.68, 0.18, 0.05)],
         [0.17, 0.095, 0.058, 0.05], furd, n=10, soft=3, name='leg')
    spike((-0.68, 0.18, 0.05), (-0.54, 0.18, 0.02), 0.06, furd)
    # 꼬리: 뒤로 뻗어 끝이 서리 불꽃
    tp = bez((-0.82, 0, 0.98), (-1.18, 0, 0.94), (-1.3, 0, 0.56), 7)
    tube(tp, [0.09, 0.14, 0.18, 0.19, 0.18, 0.15, 0.1, 0.03], fur, n=12, sq=(0.8, 1.0), name='tail')
    for p, d in ((tp[3], (-0.6, 0, 0.7)), (tp[5], (-0.8, 0, 0.4))):
        lock(tuple(p), d, 0.26, 0.07, furd, nrm=(0, 0, 1), droop=0.1)
    # 꼬리 끝 서리 불꽃 (얼음빛 기운)
    for d, ln in (((-1, 0, 0.1), 0.34), ((-0.8, -0.1, 0.55), 0.26), ((-0.9, 0.1, -0.35), 0.24)):
        lock(tuple(tp[6]), d, ln, 0.06, frost, nrm=(0, 0, 1), droop=-0.1)
    loft(secs, fur, n=14, smooth=True)
    loft([((x, 0, z + rb * 0.6), ra * 0.72, rb * 0.52) for (x, y, z), ra, rb in secs[:-1]], furd, n=12,
         smooth=True)
    loft([((0.44, -0.02, 0.84), 0.17, 0.16), ((0.6, -0.02, 0.8), 0.17, 0.18), ((0.74, -0.02, 0.82), 0.11, 0.13)],
         pale, n=12, smooth=True)
    # --- 목 · 머리 (낮게 앞으로, 입을 벌림)
    tube([(0.5, 0, 1.02), (0.78, 0, 1.0), (0.98, 0, 0.96)], [0.25, 0.21, 0.17], fur, n=14, name='neck')
    before = snap()
    chunk((1.03, 0, 0.85), (0.27, 0.25, 0.22), fur, rot=(0, 10, 0), top=(0.7, 0.75), bot=(0.95, 0.9),
          smooth=True)
    hull([(0.96, -0.12, 0.95), (0.96, 0.12, 0.95), (1.15, -0.09, 0.91), (1.15, 0.09, 0.91), (1.06, 0, 0.99),
          (0.98, 0, 1.0)], fur, smooth=True, name='brow')
    tube([(1.1, 0, 0.87), (1.28, 0, 0.82), (1.43, 0, 0.785)], [0.098, 0.074, 0.05], fur, n=10, sq=(1.0, 0.85),
         name='snout')
    ball((1.5, 0, 0.79), 0.042, nose, n=8, rings=5, sq=(1, 1.1, 0.8))
    tube([(1.06, 0, 0.74), (1.22, 0, 0.68), (1.36, 0, 0.64)], [0.07, 0.055, 0.035], pale, n=9, sq=(1.0, 0.8),
         name='jaw')
    hull([(1.08, -0.06, 0.79), (1.08, 0.06, 0.79), (1.45, -0.03, 0.755), (1.45, 0.03, 0.755),
          (1.34, -0.03, 0.65), (1.34, 0.03, 0.65), (1.12, 0, 0.72)], maw, smooth=True, name='maw')
    for y in (-0.05, 0.05):
        spike((1.38, y, 0.77), (1.4, y, 0.66), 0.024, fang, bend=(1.41, y, 0.71))
        spike((1.29, y, 0.66), (1.3, y, 0.74), 0.019, fang)
    for x in (1.2, 1.27, 1.34):
        spike((x, -0.055, 0.78), (x + 0.005, -0.055, 0.73), 0.012, fang, n=4)
    for y in (-0.1, 0.1):           # 귀: 쫑긋, 크게
        hull([(1.06, y - 0.035, 0.94), (0.86, y + 0.035, 0.94), (0.96, y * 1.3, 0.98), (0.95, y * 0.75, 0.99),
              (0.99, y * 1.35, 1.27)], fur, name='ear')
        hull([(1.02, y * 1.15 - 0.03, 0.97), (0.92, y * 1.15 - 0.03, 0.97), (0.985, y * 1.32 - 0.02, 1.2)], pale,
             name='earin')
    for y in (-0.115, 0.115):       # 눈: 가늘고 매섭게, 빛남
        ball((1.115, y, 0.89), 0.034, eye, n=10, rings=6, sq=(1.5, 0.75, 0.6))
    for y in (-1, 1):
        lock((1.0, 0.12 * y, 0.79), (-0.8, 0.35 * y, -0.35), 0.24, 0.06, pale, nrm=(0, y, 0), droop=0.05)
    xform(before, Matrix.Translation(V(0.02, 0, 0.1)) @ about((0.96, 0, 0.86), (0, 0, 0), 1.6))
    # --- 갈기: 목을 두르는 겹친 털 타래, 끝에 서리
    rnd = random.Random(3)
    for ring in range(2):
        t = 0.1 + ring * 0.34
        cx = 0.5 + (0.96 - 0.5) * t
        cz = 1.02 + (0.96 - 1.02) * t
        r = 0.25 + (0.17 - 0.25) * t + 0.02
        for k in range(6):
            ang = math.radians(-150 + k * 33 + rnd.uniform(-5, 5) + ring * 10)
            nr = V(0, math.sin(ang), math.cos(ang))
            base = V(cx, 0, cz) + nr * r
            d = V(-1.0, 0, 0) + nr * 0.5
            m = furd if math.cos(ang) > 0.55 else (pale if math.cos(ang) < -0.35 else fur)
            L = 0.36 + 0.06 * ring + rnd.uniform(0, 0.06)
            lock(tuple(base), tuple(d), L, 0.13, m, nrm=tuple(nr), droop=0.12)
    # 등 갈기 (솟은 서리 가시 털)
    for i, (x, z) in enumerate(((0.32, 1.32), (0.12, 1.27), (-0.1, 1.2), (-0.32, 1.12), (-0.54, 1.08))):
        for sg in (-1, 1):
            lock((x, sg * 0.05, z - 0.06), (-1, sg * 0.35, 0.12), 0.34 - i * 0.04, 0.1, furd,
                 nrm=(0, sg * 0.5, 1), droop=0.12)
    for i, x in enumerate((0.14, -0.1, -0.34)):
        lock((x, -0.06, 0.76 + i * 0.03), (-0.4, 0, -1), 0.18, 0.06, fur, nrm=(0, -1, 0), droop=0.0)
    # --- 가까운 다리 (앞발 앞으로 내딛음)
    ball((0.44, -0.16, 0.9), 0.2, fur, n=12, rings=8, sq=(0.9, 0.55, 1.25))
    ball((-0.56, -0.15, 0.86), 0.23, fur, n=12, rings=8, sq=(1.25, 0.6, 1.05))
    tube([(0.44, -0.17, 0.88), (0.52, -0.2, 0.5), (0.56, -0.21, 0.2), (0.62, -0.21, 0.05)],
         [0.17, 0.11, 0.068, 0.056], fur, n=12, soft=3, name='leg')
    spike((0.6, -0.21, 0.05), (0.76, -0.21, 0.02), 0.064, fur)
    for k in (-1, 0, 1):
        spike((0.74, -0.21 + k * 0.035, 0.035), (0.81, -0.21 + k * 0.035, -0.01), 0.015, claw, n=4)
    tube([(-0.58, -0.16, 0.86), (-0.42, -0.19, 0.52), (-0.6, -0.2, 0.22), (-0.56, -0.2, 0.05)],
         [0.22, 0.12, 0.068, 0.056], fur, n=12, soft=3, name='leg')
    spike((-0.56, -0.2, 0.05), (-0.4, -0.2, 0.02), 0.064, fur)
    # --- 서리 기운: 발 밑 얼음 조각 몇 개 (작게)
    for (p, s, rot) in (((0.86, -0.3, 0.0), 0.06, (10, 30, 0)), ((-0.4, -0.3, 0.0), 0.05, (-20, 10, 40))):
        pts = []
        for i in range(5):
            aa = 2 * math.pi * i / 5
            pts.append((math.cos(aa) * s * 0.5, math.sin(aa) * s * 0.5, 0))
        pts += [(0, 0, s * 1.6)]
        hull(pts, frost, loc=p, rot=rot, name='ice')


# ============================================================ 4차: 그림체에 딱 맞는 무기 넷 (빛나는 마법 아이템)
def _st(fn, *a, **kw):
    return getattr(rig.STYLE, fn)(*a, **kw)


def _gear(c, R, teeth, th, mat, name='gear'):
    """톱니바퀴 (XZ 평면, Y 로 두께)."""
    pts = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth
        w = math.pi / teeth
        for a, r in ((a0 - w * 0.55, R * 0.8), (a0 - w * 0.3, R), (a0 + w * 0.3, R), (a0 + w * 0.55, R * 0.8)):
            pts.append((c[0] + math.cos(a) * r, c[2] + math.sin(a) * r))
    return prism(pts[::-1], th, mat, y=c[1], bevel=0.006, name=name)


# ----------------------------------------------------------------- 정령: 지니 램프
def arm_sl_genie():
    persp(4.5)
    gold = toon('gold', '#c48a2a', shadow='#6a3a10', deep='#3a1a08', light='#f0c458', hi='#fff2b8', metal=True,
                spec=1.0, rough=0.16, rim='#7fd8ff', rim_k=0.6, mottle=0.05, engrave=('rings', 7.0, 0.24))
    goldp = toon('goldp', '#d8a03a', shadow='#7a4612', deep='#3a1a08', light='#ffd870', hi='#fffbe0', metal=True,
                 spec=1.0, rough=0.1, rim='#9fe6ff', rim_k=0.55, mottle=0.03)
    bronze = toon('bronze', '#6e4418', shadow='#2e1608', deep='#160804', light='#b07a34', hi='#f0c478', metal=True,
                  spec=0.8, rough=0.2, rim='#6fc8ff', rim_k=0.5, mottle=0.04)
    ruby = _st('gem', 'ruby', '#c8102a', '#40040e', '#ff4a5a', core='#ff9aa8', rim='#ffd0d8', core_k=0.4)
    smoke = glow('smoke', '#3aa8ff', core='#e8fbff', edge='#1a3cc8', swirl=0.6)
    smoke2 = glow('smoke2', '#5ac8ff', core='#ffffff', edge='#2a50d8')
    # 몸통: 낮고 넓은 배 (앞뒤로 긴 타원)
    body = [((-0.56, 0, 0.0), 0.03, 0.03), ((-0.52, 0, 0.0), 0.15, 0.1), ((-0.4, 0, 0.0), 0.29, 0.19),
            ((-0.18, 0, 0.0), 0.37, 0.24), ((0.08, 0, 0.0), 0.36, 0.23), ((0.28, 0, 0.0), 0.27, 0.17),
            ((0.42, 0, 0.02), 0.15, 0.1), ((0.5, 0, 0.04), 0.06, 0.06)]
    loft(body, gold, n=28, smooth=True, name='body')
    # 배 둘레 띠 (금 테) + 앞 루비
    torus(0.375, 0.024, (-0.03, 0, 0.0), mat=goldp, n=40, m=6, sq=1.42)
    hull([(-0.14 + 0.07 * math.cos(a), -0.4, 0.085 * math.sin(a)) for a in (2 * math.pi * i / 8 for i in range(8))]
         + [(-0.14, -0.45, 0.0)]
         + [(-0.14 + 0.1 * math.cos(a), -0.35, 0.12 * math.sin(a)) for a in (2 * math.pi * i / 8 for i in range(8))],
         ruby, name='ruby')
    torus(0.105, 0.02, (-0.14, -0.37, 0.0), rot=(90, 0, 0), mat=goldp, n=16, m=5, sq=0.85)
    # 목 · 뚜껑 (층진 돔) + 꼭지
    cyl(0.17, 0.08, (-0.14, 0, 0.25), mat=bronze, n=24, r2=0.14)
    torus(0.16, 0.022, (-0.14, 0, 0.29), mat=goldp, n=24, m=5)
    loft([((-0.14, 0, 0.29), 0.15, 0.15), ((-0.14, 0, 0.36), 0.13, 0.13), ((-0.14, 0, 0.42), 0.08, 0.08),
          ((-0.14, 0, 0.47), 0.04, 0.04)], gold, n=20, axis='Z', smooth=True, name='lid')
    ball((-0.14, 0, 0.51), 0.05, goldp, n=12, rings=8)
    spike((-0.14, 0, 0.54), (-0.14, 0, 0.68), 0.025, goldp)
    # 받침: 짧은 목 + 넓은 굽
    cyl(0.1, 0.1, (-0.14, 0, -0.27), mat=bronze, n=20, r2=0.13)
    cyl(0.22, 0.06, (-0.14, 0, -0.34), mat=gold, n=28, r2=0.15, bevel=0.01)
    torus(0.22, 0.018, (-0.14, 0, -0.37), mat=goldp, n=28, m=5)
    # 주둥이: 앞으로 길게 뻗어 끝이 위로 들림
    sp = bez((0.36, 0, 0.04), (0.82, 0, 0.0), (1.02, 0, 0.32), 10)
    tube(sp, [0.13, 0.11, 0.09, 0.075, 0.064, 0.056, 0.05, 0.046, 0.044, 0.046, 0.052], gold, n=16, sq=(1.0, 0.85),
         name='spout')
    torus(0.05, 0.016, (1.025, 0, 0.33), rot=(0, -30, 0), mat=goldp, n=14, m=5)
    # 손잡이: 뒤로 크게 휜 고리 + 위 말림
    hp = bez((-0.5, 0, 0.12), (-0.98, 0, 0.26), (-0.52, 0, -0.14), 10)
    tube(hp, [0.04] * 11, goldp, n=10, name='handle')
    tube(bez((-0.6, 0, 0.17), (-0.66, 0, 0.36), (-0.5, 0, 0.3), 6), [0.035, 0.032, 0.03, 0.028, 0.026, 0.024, 0.03],
         goldp, n=8, name='curl')
    # 연기: 주둥이 끝에서 S 로 감아 오르는 푸른 기운 (위로 넓어짐) + 가는 갈래 + 작은 빛 알갱이
    pts, rr = cr([(1.03, 0, 0.36), (1.12, -0.02, 0.6), (0.95, -0.04, 0.82), (0.68, -0.04, 0.9), (0.55, -0.02, 1.1),
                  (0.68, 0, 1.32), (0.95, 0, 1.36), (1.06, 0, 1.22), (0.94, 0, 1.14)],
                 [0.03, 0.06, 0.09, 0.11, 0.12, 0.13, 0.11, 0.07, 0.03], 4)
    tube(pts, rr, smoke, n=12, sq=(1.0, 0.55), name='smoke')
    pts, rr = cr([(1.0, 0, 0.42), (0.84, -0.06, 0.62), (0.88, -0.08, 0.78), (1.1, -0.06, 0.9), (1.24, -0.04, 1.06),
                  (1.16, -0.02, 1.2)], [0.02, 0.035, 0.045, 0.05, 0.04, 0.012], 4)
    tube(pts, rr, smoke2, n=10, sq=(1.0, 0.5), name='wisp')
    for p, r in (((0.42, -0.1, 1.28), 0.03), ((1.22, -0.1, 0.7), 0.025), ((0.5, -0.1, 0.78), 0.02),
                 ((1.18, -0.1, 1.38), 0.02)):
        ball(p, r, smoke2, n=8, rings=5)


# ----------------------------------------------------------------- 주문: 시간 정지 (모래시계)
def arm_m_timestop():
    persp(4.5)
    gold = toon('gold', '#c48a2a', shadow='#6a3a10', deep='#3a1a08', light='#f0c458', hi='#fff2b8', metal=True,
                spec=1.0, rough=0.16, rim='#7ff0ff', rim_k=0.6, mottle=0.05, engrave=('bands', 22.0, 0.14, 'z'))
    goldp = toon('goldp', '#d8a03a', shadow='#7a4612', deep='#3a1a08', light='#ffd870', hi='#fffbe0', metal=True,
                 spec=1.0, rough=0.1, rim='#9ff4ff', rim_k=0.55, mottle=0.03)
    bronze = toon('bronze', '#7a4a1a', shadow='#34180a', deep='#180a04', light='#c08a3c', hi='#f8d088', metal=True,
                  spec=0.8, rough=0.2, rim='#6ff0ff', rim_k=0.55, mottle=0.04)
    glassm = _st('glass', 'glass', '#1a5a78', edge='#c8faff', alpha=0.16)
    sand = glow('sand', '#22e0ff', core='#f0ffff', edge='#0a78c8')
    grain = glow('grain', '#7ff4ff', core='#ffffff', edge='#20a8e0')
    # 위 · 아래 판: 두 층 원판 + 테
    for sg in (1, -1):
        z = 0.64 * sg
        cyl(0.44, 0.07, (0, 0, z), mat=gold, n=32, bevel=0.012)
        cyl(0.36, 0.06, (0, 0, z - 0.06 * sg), mat=bronze, n=32, bevel=0.01)
        torus(0.44, 0.022, (0, 0, z + 0.035 * sg), mat=goldp, n=32, m=5)
        cyl(0.2, 0.06, (0, 0, z + 0.06 * sg), mat=goldp, n=24, r2=0.12)
    # 위 꼭지 · 아래 발
    ball((0, 0, 0.78), 0.06, goldp, n=12, rings=8)
    spike((0, 0, 0.82), (0, 0, 0.98), 0.03, goldp)
    for k in range(3):
        a = math.radians(90 + k * 120)
        ball((math.cos(a) * 0.32, math.sin(a) * 0.32, -0.76), 0.06, goldp, n=10, rings=6)
    # 기둥 셋 (꼰 기둥: 굵기가 마디마다 바뀜)
    for a in (210, 330, 90):
        ar = math.radians(a)
        x, y = math.cos(ar) * 0.36, math.sin(ar) * 0.36
        zs = [-0.56 + i * 0.07 for i in range(17)]
        tube([(x, y, z) for z in zs], [0.032 + 0.012 * (i % 2) for i in range(17)], bronze, n=8, name='post')
        for z in (-0.5, 0.0, 0.5):
            ball((x, y, z), 0.05, goldp, n=10, rings=6)
    # 유리 (가운데 잘록)
    prof = [(-0.58, 0.1), (-0.52, 0.2), (-0.4, 0.27), (-0.26, 0.26), (-0.14, 0.18), (-0.05, 0.06), (0.0, 0.035),
            (0.05, 0.06), (0.14, 0.18), (0.26, 0.26), (0.4, 0.27), (0.52, 0.2), (0.58, 0.1)]
    # 모래: 아래 쌓인 더미 + 위 남은 모래 + 멈춘 낙하 줄기
    loft([((0, 0, -0.56), 0.21, 0.21), ((0, 0, -0.48), 0.24, 0.24), ((0, 0, -0.4), 0.16, 0.16),
          ((0, 0, -0.32), 0.04, 0.04), ((0, 0, -0.3), 0.01, 0.01)], sand, n=24, axis='Z', smooth=True, name='pile')
    loft([((0, 0, 0.04), 0.03, 0.03), ((0, 0, 0.12), 0.13, 0.13), ((0, 0, 0.2), 0.21, 0.21),
          ((0, 0, 0.26), 0.245, 0.245), ((0, 0, 0.27), 0.0, 0.0)], sand, n=24, axis='Z', smooth=True, name='rest')
    rnd = random.Random(5)
    for i in range(12):
        z = 0.0 - i * 0.027
        ball((rnd.uniform(-0.012, 0.012), -0.01, z), 0.018 - 0.0005 * i, grain, n=8, rings=5)
    for i in range(7):    # 흩어져 떠 있는 알갱이 (멈춘 시간)
        ball((rnd.uniform(-0.18, 0.18), rnd.uniform(-0.1, 0.0), rnd.uniform(-0.25, -0.08)), 0.014, grain, n=6,
             rings=4)
    loft([((0, 0, z), r, r) for z, r in prof], glassm, n=32, axis='Z', smooth=True, name='glass', cap=False)
    # 톱니바퀴 둘 (뒤에서 비죽): 왼쪽 위 큰 것, 오른쪽 아래 작은 것
    _gear((-0.38, 0.22, 0.44), 0.24, 12, 0.04, goldp)
    cyl(0.07, 0.06, (-0.38, 0.19, 0.44), axis='Y', mat=bronze, n=14)
    _gear((0.4, 0.22, -0.44), 0.17, 9, 0.04, goldp)
    cyl(0.05, 0.06, (0.4, 0.19, -0.44), axis='Y', mat=bronze, n=12)


# ----------------------------------------------------------------- 광선: 시간 동결 (얼음 보석)
def _shard(base, d, L, r, mat):
    b = V(*base); dv = V(*d).normalized()
    up = V(0, 0, 1) if abs(dv.z) < 0.9 else V(1, 0, 0)
    u = dv.cross(up).normalized(); w = dv.cross(u).normalized()
    P = []
    for i in range(6):
        a = 2 * math.pi * i / 6
        for t in (0.0, 0.72):
            P.append(tuple(b + dv * L * t + (u * math.cos(a) + w * math.sin(a)) * r))
    P.append(tuple(b + dv * L))
    hull(P, mat, name='shard')


def arm_r_freeze():
    persp(4.5)
    ice = _st('gem', 'ice', '#1e70d0', '#0a1a50', '#48b0f2', core='#a8ecff', rim='#c8f2ff', core_k=0.4, facet_k=0.68)
    icel = _st('gem', 'icel', '#4aa8ea', '#163e88', '#a8e2ff', core='#e0faff', rim='#effcff', facet_k=0.6, core_k=0.25)
    silver = toon('silver', '#a2acbe', shadow='#424a5e', deep='#1a1e2c', light='#e4eaf4', hi='#ffffff', metal=True,
                  spec=1.0, rough=0.12, rim='#9ff0ff', rim_k=0.6, mottle=0.03)
    silverd = toon('silverd', '#6e788c', shadow='#283044', deep='#10131c', light='#b4bed0', hi='#f0f6ff',
                   metal=True, spec=0.9, rough=0.15, rim='#8fe8ff', rim_k=0.55, mottle=0.03)
    frost = glow('frost', '#8ff0ff', core='#ffffff', edge='#3aa8e8')
    # 보석: 위로 긴 깎은 결정 (윗관 · 띠 · 아래 뾰족)
    pts = []
    for z, r, n, off in ((0.1, 0.38, 8, 0.0), (0.38, 0.27, 8, 22.5), (0.58, 0.12, 4, 45.0), (-0.22, 0.28, 8, 22.5)):
        for i in range(n):
            a = math.radians(off + 360 * i / n)
            pts.append((math.cos(a) * r, math.sin(a) * r * 0.8, z))
    pts.append((0, 0, -0.66))
    hull(pts, ice, name='gem')
    rnd = random.Random(9)
    for base, d, L, r in (((-0.36, -0.02, 0.12), (-1, 0, 0.5), 0.3, 0.05), ((-0.36, 0, 0.08), (-1, 0, -0.1), 0.2, 0.04),
                          ((-0.3, -0.02, 0.2), (-0.5, 0, 1), 0.22, 0.035),
                          ((0.36, -0.02, 0.14), (1, 0, 0.35), 0.26, 0.045), ((0.34, 0, 0.06), (1, 0, -0.35), 0.17, 0.035),
                          ((0.1, -0.03, 0.56), (0.35, 0, 1), 0.24, 0.04), ((-0.05, -0.02, 0.58), (-0.25, 0, 1), 0.16, 0.03),
                          ((0.25, -0.05, 0.36), (0.8, -0.2, 0.6), 0.16, 0.03)):
        _shard(base, d, L, r, icel)
    for i in range(6):     # 작은 서리 조각
        a = rnd.uniform(0, 2 * math.pi)
        p = (math.cos(a) * rnd.uniform(0.25, 0.36), -0.1, 0.1 + math.sin(a) * 0.4)
        _shard(p, (math.cos(a), -0.3, math.sin(a)), rnd.uniform(0.06, 0.1), 0.014, frost)
    # 은 받침: 작은 잔 + 테 + 발톱 넷이 아래 뾰족 쪽을 쥠
    loft([((0, 0, -0.86), 0.07, 0.07), ((0, 0, -0.78), 0.12, 0.12), ((0, 0, -0.66), 0.22, 0.22),
          ((0, 0, -0.56), 0.26, 0.26)], silverd, n=24, axis='Z', smooth=True, name='cup')
    torus(0.26, 0.03, (0, 0, -0.56), mat=silver, n=28, m=5)
    torus(0.1, 0.025, (0, 0, -0.8), mat=silver, n=16, m=5)
    ball((0, 0, -0.9), 0.07, silver, n=10, rings=6)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        c, s_ = math.cos(a), math.sin(a) * 0.8
        tube(bez((c * 0.2, s_ * 0.2, -0.58), (c * 0.32, s_ * 0.32, -0.3), (c * 0.33, s_ * 0.33, -0.08), 6),
             [0.035, 0.032, 0.028, 0.024, 0.02, 0.016, 0.01], silver, n=8, name='prong')


# ----------------------------------------------------------------- 회전체: 황금 원판
def arm_sp_goldcd():
    persp(4.5)
    gold = toon('gold', '#c48a2a', shadow='#6a3a10', deep='#3a1a08', light='#f0c458', hi='#fff2b8', metal=True,
                spec=1.0, rough=0.16, rim='#ffd890', rim_k=0.5, mottle=0.05)
    goldp = toon('goldp', '#dca63e', shadow='#7a4612', deep='#3a1a08', light='#ffdc78', hi='#fffbe0', metal=True,
                 spec=1.0, rough=0.1, rim='#fff0c0', rim_k=0.5, mottle=0.03)
    bronze = toon('bronze', '#3e220c', shadow='#1c0c06', deep='#0c0402', light='#6e4618', hi='#b8803c', metal=True,
                  spec=0.5, rough=0.22, rim='#ff7a30', rim_k=0.4, mottle=0.04)
    blade = toon('blade', '#e6c27a', shadow='#7a5a2a', deep='#3a2810', light='#fff0c0', hi='#ffffff', metal=True,
                 spec=1.0, rough=0.08, rim='#ffffff', rim_k=0.6, mottle=0.02)
    sig = glow('sigil', '#ff4a10', core='#ffa040', edge='#b0180a')
    sigc = glow('sigilc', '#ff7a1a', core='#fff0c0', edge='#d02a0a')
    # 몸: 두꺼운 원판 (XZ 평면, -Y 가 앞)
    cyl(0.7, 0.1, (0, 0, 0), axis='Y', mat=gold, n=48, bevel=0.015)
    torus(0.7, 0.03, (0, -0.05, 0), rot=(90, 0, 0), mat=goldp, n=48, m=6)
    torus(0.5, 0.03, (0, -0.055, 0), rot=(90, 0, 0), mat=goldp, n=40, m=6)
    # 룬 띠: 0.5 ~ 0.7 사이 새긴 룬 12 (짙은 홈 같은 짧은 획 두셋)
    rnd = random.Random(12)
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.13
        c = V(math.cos(a) * 0.6, -0.052, math.sin(a) * 0.6)
        t = V(-math.sin(a), 0, math.cos(a)); n_ = V(math.cos(a), 0, math.sin(a))
        strokes = [((0, -0.045), (0, 0.045))] + rnd.sample([((-0.03, 0.03), (0.03, 0.0)), ((-0.03, -0.03), (0.03, 0.0)),
                                                             ((0.03, 0.03), (-0.03, -0.02)), ((-0.035, 0.0), (0.035, 0.0)),
                                                             ((0.0, 0.045), (0.035, 0.015))], 2)
        for (u0, v0), (u1, v1) in strokes:
            p0 = c + t * u0 + n_ * v0; p1 = c + t * u1 + n_ * v1
            limb(tuple(p0), tuple(p1), 0.011, 0.011, bronze, n=4, name='rune')
    # 가운데: 움푹한 어두운 판 + 빛나는 문양 (고리 + 육망성 + 심)
    cyl(0.4, 0.1, (0, -0.02, 0), axis='Y', mat=bronze, n=40)
    torus(0.4, 0.028, (0, -0.07, 0), rot=(90, 0, 0), mat=goldp, n=40, m=6)
    torus(0.3, 0.026, (0, -0.085, 0), rot=(90, 0, 0), mat=sig, n=40, m=6)
    for ph in (90, 270):
        P = [V(math.cos(math.radians(ph + 120 * j)) * 0.28, -0.088, math.sin(math.radians(ph + 120 * j)) * 0.28)
             for j in range(3)]
        for j in range(3):
            limb(tuple(P[j]), tuple(P[(j + 1) % 3]), 0.024, 0.024, sig, n=6, name='star')
    ball((0, -0.09, 0), 0.11, sigc, n=16, rings=10, sq=(1, 0.5, 1))
    # 날 선 테: 한쪽으로 휜 톱날 14 (돌 때 앞으로 걸림), 마름모 단면이라 날 끝이 빛남
    n = 14
    for i in range(n):
        a0 = 2 * math.pi * i / n
        w = 2 * math.pi / n
        pts = [(math.cos(a0) * 0.66, math.sin(a0) * 0.66), (math.cos(a0 + w * 0.15) * 0.8, math.sin(a0 + w * 0.15) * 0.8),
               (math.cos(a0 + w * 0.85) * 0.96, math.sin(a0 + w * 0.85) * 0.96),
               (math.cos(a0 + w * 0.7) * 0.82, math.sin(a0 + w * 0.7) * 0.82),
               (math.cos(a0 + w * 0.95) * 0.66, math.sin(a0 + w * 0.95) * 0.66)]
        slab(pts, 0.06, blade, inset=0.3, name='tooth')


WEAPONS = {
    'arm_revolver': (arm_revolver, (14, 36), NAVY, 8),
    'arm_sl_crystal': (arm_sl_crystal, (16, 18), NAVY),
    'arm_su_wolf': (arm_su_wolf, (12, 14), NAVY),
    'arm_sl_genie': (arm_sl_genie, (16, 24), NAVY),
    'arm_m_timestop': (arm_m_timestop, (12, 22), NAVY),
    'arm_r_freeze': (arm_r_freeze, (10, 18), NAVY),
    'arm_sp_goldcd': (arm_sp_goldcd, (14, 32), NAVY),
}
