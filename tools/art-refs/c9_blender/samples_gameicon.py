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


# ============================================================ 5차 (12-05 전부 굽기): 남은 갈래 여섯
def _board():
    """판 컷 (C11_CUT=board): 멀리 흩어진 조각 · 작은 빛 알갱이를 빼고 덩어리 하나로."""
    import os
    return os.environ.get('C11_CUT') == 'board'


def _arc(c, r, a0, a1, k=16, y=0.0):
    """XZ 평면 원호 점들 (도)."""
    return [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / k)) * r, y,
             c[2] + math.sin(math.radians(a0 + (a1 - a0) * i / k)) * r) for i in range(k + 1)]


def _arrowhead(tip, d, w, L, mat, y=0.0, th=0.03):
    """XZ 평면 화살촉 (tip 끝, d 방향)."""
    d = V(d[0], 0, d[2]).normalized()
    s = V(-d.z, 0, d.x)
    t = V(tip[0], 0, tip[2])
    b = t - d * L
    pts = [(t.x, t.z), ((b + s * w).x, (b + s * w).z), ((b - d * L * 0.15).x, (b - d * L * 0.15).z),
           ((b - s * w).x, (b - s * w).z)]
    # 시계 방향이면 뒤집기
    ar = sum(pts[i][0] * pts[(i + 1) % 4][1] - pts[(i + 1) % 4][0] * pts[i][1] for i in range(4))
    if ar < 0:
        pts = pts[::-1]
    return prism(pts, th, mat, y=y, bevel=0.004, name='arrow')


# ----------------------------------------------------------------- 총: 블랙홀 건 (공허 구슬을 박은 나팔 총)
def arm_orbgun():
    persp(3.0)
    iron = toon('iron', '#2e3340', shadow='#0c0e14', deep='#06070a', light='#6a7488', hi='#dce4f4', metal=True,
                spec=1.0, rough=0.14, rim='#ff9a50', rim_k=0.5, mottle=0.03)
    ironl = toon('ironl', '#4c5466', shadow='#161a24', light='#9aa6bc', hi='#ffffff', metal=True, spec=1.0,
                 rough=0.1, rim='#ffb070', rim_k=0.45, mottle=0.03)
    brass = toon('brass', '#a8661c', shadow='#4a2608', deep='#200e04', light='#e0a040', hi='#fff0b8', metal=True,
                 spec=1.0, rough=0.15, rim='#ffc070', rim_k=0.45, mottle=0.04)
    wood = toon('wood', '#4a2414', shadow='#1c0a04', light='#86442a', hi='#c87a52', spec=0.4, rough=0.3,
                rim='#ff8a50', rim_k=0.35, mottle=0.06, strokes=(0.22, (1.5, 6.0, 1.5)))
    void = toon('void', '#06040a', shadow='#000000', light='#140c1c', hi='#3a2448', spec=0.6, rough=0.2,
                rim='#ff7a20', rim_k=1.0, mottle=0.0, vgrad=0)
    disk = glow('disk', '#ff6a14', core='#fff4c8', edge='#a01806')
    ring = glow('ring', '#ffb040', core='#ffffff', edge='#ff4a10')
    bore = toon('bore', '#050506', rim_k=0, mottle=0, spec=0, vgrad=0)
    O = V(0.0, 0, 0.1)
    # 공허 구슬 + 빛 고리 (화면을 향한 가는 고리) + 기운 원반 (빨려 드는 띠, 비스듬)
    ball(tuple(O), 0.25, void, n=28, rings=18)
    torus(0.27, 0.018, tuple(O + V(0, -0.02, 0)), rot=(90, 0, 0), mat=ring, n=40, m=6)
    torus(0.36, 0.04, tuple(O), rot=(80, 0, -16), mat=disk, n=48, m=6, sq=1.0)
    torus(0.3, 0.026, tuple(O), rot=(80, 0, -16), mat=ring, n=40, m=5)
    # 우리: 위아래 놋 테 + 구슬을 쥐는 갈고리 넷 (앞뒤로)
    for sg in (1, -1):
        cyl(0.16, 0.05, tuple(O + V(0, 0, 0.3 * sg)), mat=brass, n=20, bevel=0.01)
    for a in (40, 140, 220, 320):
        ar = math.radians(a)
        d = V(math.cos(ar), 0, math.sin(ar))
        y = -0.12 if a in (40, 220) else 0.12
        p0 = O + d * 0.18 + V(0, y, 0) + V(0, 0, 0.24 if d.z > 0 else -0.24) * 0.6
        tube(bez(tuple(O + V(0, y, 0.3 if d.z > 0 else -0.3)), tuple(O + d * 0.36 + V(0, y, 0)),
                 tuple(O + d * 0.2 + V(0, y * 1.6, 0)), 6), [0.03, 0.03, 0.028, 0.025, 0.02, 0.014, 0.006],
             brass, n=8, name='claw')
    # 몸: 구슬 뒤 쇠 덩이 + 위 띠 + 아래 받침 (구슬을 가운데로 품음)
    prism([(-0.56, -0.16), (-0.28, -0.2), (-0.26, 0.3), (-0.36, 0.36), (-0.5, 0.32), (-0.6, 0.12)], 0.17, ironl,
          bevel=0.02)
    tube(bez((-0.34, 0, 0.36), (0.0, 0, 0.62), (0.34, 0, 0.2), 10), [0.04] * 11, brass, n=8, sq=(1, 1.4),
         name='bridge')
    box((0.7, 0.12, 0.06), (-0.04, 0, -0.24), mat=iron, bevel=0.018)
    cyl(0.07, 0.07, (-0.27, 0, 0.1), axis='X', mat=brass, n=16, bevel=0.01)
    # 총열: 구슬 앞에서 짧게 나와 나팔처럼 벌어짐 (놋 고리 셋)
    loft([((0.26, 0, 0.1), 0.1, 0.1), ((0.4, 0, 0.1), 0.085, 0.085), ((0.62, 0, 0.1), 0.09, 0.09),
          ((0.78, 0, 0.1), 0.13, 0.13), ((0.88, 0, 0.1), 0.2, 0.2), ((0.92, 0, 0.1), 0.23, 0.23)], ironl, n=20,
         smooth=True, name='bell')
    for x, r in ((0.3, 0.115), (0.58, 0.1), (0.91, 0.24)):
        torus(r, 0.022, (x, 0, 0.1), rot=(0, 90, 0), mat=brass, n=24, m=5)
    cyl(0.18, 0.02, (0.925, 0, 0.1), axis='X', mat=bore, n=20, outline=False)
    ball((0.93, 0, 0.1), 0.07, void, n=12, rings=8, sq=(0.4, 1, 1))
    torus(0.1, 0.012, (0.935, 0, 0.1), rot=(0, 90, 0), mat=disk, n=20, m=4)
    # 공이치기 + 가늠자
    prism([(-0.4, 0.34), (-0.3, 0.34), (-0.34, 0.44), (-0.5, 0.54), (-0.58, 0.5), (-0.46, 0.42)], 0.07, ironl,
          bevel=0.012)
    box((0.06, 0.03, 0.06), (0.86, 0, 0.32), mat=brass, bevel=0.008)
    # 손잡이: 아래로 휘며 뒤로 (짙은 나무) + 놋 밑판
    prism([(-0.3, -0.18), (-0.54, -0.16), (-0.7, -0.44), (-0.74, -0.7), (-0.6, -0.78), (-0.46, -0.66),
           (-0.38, -0.42), (-0.24, -0.22)], 0.15, wood, bevel=0.035)
    prism([(-0.74, -0.7), (-0.6, -0.78), (-0.58, -0.84), (-0.78, -0.76)], 0.16, brass, bevel=0.015)
    # 방아쇠울 + 방아쇠
    tube(bez((-0.06, 0, -0.27), (-0.04, 0, -0.5), (-0.3, 0, -0.36), 8), [0.022] * 9, brass, n=8, sq=(1, 1.5),
         name='guard')
    tube(bez((-0.16, 0, -0.26), (-0.2, 0, -0.34), (-0.17, 0, -0.41), 4), [0.024, 0.02, 0.017, 0.014, 0.011],
         ironl, n=6, name='trigger')
    # 빨려 드는 작은 파편 (카드만)
    if not _board():
        for p, s in (((0.5, -0.1, 0.5), 0.035), ((-0.18, -0.15, 0.62), 0.028), ((0.36, -0.15, -0.3), 0.03)):
            hull([(s, 0, 0), (-s, 0, s * 0.4), (0, s * 0.6, -s), (0, -s * 0.5, s * 0.8), (s * 0.3, 0, -s * 0.7)],
                 ironl, loc=p, name='bit')


# ----------------------------------------------------------------- 주문: 변이 (끝이 소용돌이로 감긴 지팡이)
def arm_m_poly():
    persp(4.0)
    wood = toon('wood', '#5a3418', shadow='#22100a', deep='#100604', light='#9a6236', hi='#d8a070', spec=0.4,
                rough=0.3, rim='#ff7ad8', rim_k=0.5, mottle=0.06, strokes=(0.22, (1.5, 1.5, 6.0)))
    silver = toon('silver', '#9a92a8', shadow='#3a3448', deep='#16121e', light='#dcd4ea', hi='#ffffff', metal=True,
                  spec=1.0, rough=0.12, rim='#ff9ae0', rim_k=0.6, mottle=0.03)
    leather = toon('leather', '#3e1a2a', shadow='#160610', light='#74364e', spec=0.3, rough=0.35, rim='#ff7ad8',
                   rim_k=0.4, mottle=0.06)
    swirl = glow('swirl', '#ff38b0', core='#fff0fa', edge='#8a0a6a')
    swirl2 = glow('swirl2', '#ff7ad0', core='#ffffff', edge='#c0208a')
    # 자루: 왼쪽 아래 → 오른쪽 위, 마디진 나무 (굵기 들쭉날쭉)
    A, B = V(-0.62, 0, -0.95), V(0.22, 0, 0.42)
    n = 14
    pts = [tuple(A.lerp(B, i / n) + V(0.012 * math.sin(i * 1.7), 0, 0)) for i in range(n + 1)]
    tube(pts, [0.07 + 0.016 * (i % 3 == 1) + 0.014 * (i / n) for i in range(n + 1)], wood, n=8, name='shaft')
    # 손잡이 감은 가죽 + 은 물미
    for i in range(5):
        p = A.lerp(B, 0.36 + i * 0.035)
        torus(0.058, 0.016, tuple(p), rot=(0, 90 - math.degrees(math.atan2(B.z - A.z, B.x - A.x)), 0), mat=leather,
              n=14, m=5)
    spike(tuple(A + (A - B).normalized() * 0.02), tuple(A + (A - B).normalized() * 0.16), 0.05, silver)
    torus(0.06, 0.02, tuple(A), rot=(0, 90 - math.degrees(math.atan2(B.z - A.z, B.x - A.x)), 0), mat=silver, n=14,
          m=5)
    # 머리: 자루 끝 은 깍지 + 은 갈래 셋이 소용돌이를 감싸 안으로 말림
    H = V(0.5, 0, 0.82)
    torus(0.075, 0.025, tuple(B), rot=(0, 90 - math.degrees(math.atan2(B.z - A.z, B.x - A.x)), 0), mat=silver,
          n=16, m=5)
    for k, a in enumerate((150, 30, 270)):
        ar = math.radians(a)
        d = V(math.cos(ar), 0, math.sin(ar))
        p0 = B + V(0.02, 0, 0.04)
        p1 = H + d * 0.5 + V(0, -0.02 + 0.04 * k, 0)
        p2 = H + V(math.cos(ar + 1.3), 0, math.sin(ar + 1.3)) * 0.46
        p3 = H + V(math.cos(ar + 2.2), 0, math.sin(ar + 2.2)) * 0.28
        ptsc, rr = cr([tuple(p0), tuple(p1), tuple(p2), tuple(p3)], [0.04, 0.032, 0.022, 0.008], 4)
        tube(ptsc, [r * 1.6 for r in rr], silver, n=8, name='prong')
    # 소용돌이: 가운데에서 밖으로 두 바퀴 반 감기는 빛 띠 (🌀) + 심
    k = 60
    sp = []
    for i in range(k + 1):
        t = i / k
        th = -2 * math.pi * 2.3 * t + 0.6
        r = 0.04 + 0.34 * t
        sp.append((H.x + math.cos(th) * r, -0.03, H.z + math.sin(th) * r))
    tube(sp, [0.04 + 0.05 * math.sin(math.pi * min(1, (i / k) * 1.15)) for i in range(k + 1)], swirl, n=10,
         sq=(1.0, 0.55), name='spiral')
    ball(tuple(H + V(0, -0.04, 0)), 0.09, swirl2, n=14, rings=8)
    if not _board():
        rnd = random.Random(31)
        for i in range(5):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(0.42, 0.55)
            ball((H.x + math.cos(a) * r, -0.08, H.z + math.sin(a) * r), rnd.uniform(0.015, 0.025), swirl2, n=8,
                 rings=5)


# ----------------------------------------------------------------- 주문: 되돌리기 (순간이동 두루마리)
def arm_m_recall():
    persp(4.0)
    paper = toon('parch', '#c8a874', shadow='#6a4a28', deep='#2e1c0c', light='#ecd4a0', hi='#fff4d8', spec=0.1,
                 rough=0.5, rim='#7af8ff', rim_k=0.45, mottle=0.1, strokes=(0.12, (6.0, 1.5, 1.5)))
    paperd = toon('parchd', '#9a7a48', shadow='#4a3018', light='#c8a670', spec=0.1, rough=0.5, rim='#7af8ff',
                  rim_k=0.4, mottle=0.1)
    wood = toon('wood', '#4e2614', shadow='#1e0c06', light='#8a4c2a', hi='#c8845a', spec=0.4, rough=0.3,
                rim='#7af0ff', rim_k=0.4, mottle=0.06)
    gold = toon('gold', '#c48a2a', shadow='#6a3a10', deep='#3a1a08', light='#f0c458', hi='#fff2b8', metal=True,
                spec=1.0, rough=0.16, rim='#7ff0ff', rim_k=0.5, mottle=0.05)
    wax = toon('wax', '#9a1420', shadow='#3e060c', light='#d83a40', hi='#ff9a9a', spec=0.6, rough=0.2,
               rim='#ff8080', rim_k=0.3, mottle=0.04)
    rune = glow('rune', '#20e8d0', core='#effffa', edge='#0a7a90')
    rune2 = glow('rune2', '#60fff0', core='#ffffff', edge='#10a0b0')
    b0 = snap()
    # 펼친 종이: 아래위 가장자리가 조금 물결, 양쪽은 감긴 두루마리 속으로
    top = [(-0.5 + i * 0.1, 0.42 + 0.025 * math.sin(i * 1.3)) for i in range(11)]
    bot = [(0.5 - i * 0.1, -0.42 + 0.02 * math.sin(i * 1.7 + 1)) for i in range(11)]
    prism(top + bot, 0.025, paper, y=0.0, bevel=0.004, name='sheet')
    # 양쪽 말린 종이 + 나무 축 + 금 마개
    for sx in (-1, 1):
        x = sx * 0.55
        cyl(0.085, 0.92, (x, 0.0, 0.0), mat=paperd, n=20, bevel=0.01)
        cyl(0.03, 1.16, (x, 0.0, 0.0), mat=wood, n=10)
        for sz in (-1, 1):
            cyl(0.05, 0.05, (x, 0, sz * 0.58), mat=gold, n=14, bevel=0.01)
            ball((x, 0, sz * 0.63), 0.045, gold, n=10, rings=6)
    # 빛 룬: 바깥 고리 + 되돌아가는 화살 (3/4 바퀴 + 촉) + 둘레 작은 룬
    C = V(0.0, 0, 0.0)
    yf = -0.03
    torus(0.33, 0.014, (0, yf, 0), rot=(90, 0, 0), mat=rune, n=48, m=5)
    for a in range(0, 360, 30):
        ar = math.radians(a + 15)
        p = V(math.cos(ar) * 0.375, yf, math.sin(ar) * 0.375)
        box((0.035, 0.01, 0.012), tuple(p), rot=(0, -a - 15, 0), mat=rune, bevel=0, outline=False)
    arc = _arc((0, 0, 0), 0.2, 200, -60, 24, y=yf - 0.005)
    tube(arc, [0.028] * len(arc), rune2, n=8, sq=(1, 0.5), name='arc')
    e, e2 = V(*arc[-1]), V(*arc[-2])
    _arrowhead(tuple(e + (e - e2).normalized() * 0.1), tuple(e - e2), 0.085, 0.14, rune2, y=yf - 0.005)
    ball((0, yf - 0.01, 0), 0.04, rune2, n=10, rings=6, sq=(1, 0.4, 1))
    # 아래로 늘어진 끈 + 붉은 밀랍 봉인
    tube(bez((0.55, -0.05, -0.36), (0.46, -0.08, -0.52), (0.38, -0.08, -0.64), 6), [0.012] * 7, wax, n=6,
         name='cord')
    cyl(0.07, 0.025, (0.36, -0.09, -0.66), axis='Y', mat=wax, n=14, bevel=0.01)
    xform(b0, about((0, 0, 0), (0, -14, 0)))


# ----------------------------------------------------------------- 주문: 대되돌리기 (룬 새긴 귀환석)
def arm_m_recallX():
    persp(4.0)
    stone = toon('slate', '#46505e', shadow='#161a22', deep='#0a0c10', light='#7e8a9c', hi='#c4ccd8', spec=0.25,
                 rough=0.45, rim='#ffd860', rim_k=0.55, mottle=0.14)
    stoned = toon('slated', '#2a303a', shadow='#0c0e12', light='#525c6c', spec=0.2, rough=0.5, rim='#ffc850',
                  rim_k=0.45, mottle=0.12)
    gold = toon('gold', '#b8801e', shadow='#5a300c', deep='#2a1404', light='#e8b84e', hi='#fff0b0', metal=True,
                spec=1.0, rough=0.15, rim='#ffe090', rim_k=0.45, mottle=0.04)
    rune = glow('rune', '#ffc21a', core='#fffbe0', edge='#c05a08')
    rune2 = glow('rune2', '#ffe060', core='#ffffff', edge='#ff9a10')
    # 서 있는 깎은 돌: 위가 비스듬히 잘린 뾰족 (앞면 평평, 옆은 깎은 면)
    prof = [(-0.3, -0.72), (0.3, -0.72), (0.36, -0.3), (0.32, 0.3), (0.2, 0.7), (0.02, 0.9), (-0.14, 0.74),
            (-0.3, 0.36), (-0.36, -0.2)]
    prism(prof, 0.3, stone, y=0.0, bevel=0.05, name='stone')
    # 금 띠 (허리)
    box((0.76, 0.33, 0.07), (0.0, 0, -0.42), mat=gold, bevel=0.015)
    for x in (-0.22, 0.0, 0.22):
        box((0.05, 0.02, 0.05), (x, -0.17, -0.42), rot=(0, 45, 0), mat=rune, bevel=0.005, outline=False)
    # 앞면 룬: 서로 쫓는 두 화살 (🔄) + 가운데 점 + 위 작은 룬
    yf = -0.165
    c = (0.0, 0, 0.12)
    for a0, a1 in ((110, 250), (290, 430)):
        arc = _arc(c, 0.2, a0, a1, 18, y=yf)
        tube(arc, [0.026] * len(arc), rune2, n=8, sq=(1, 0.5), name='arc')
        e, e2 = V(*arc[-1]), V(*arc[-2])
        _arrowhead(tuple(e + (e - e2).normalized() * 0.09), tuple(e - e2), 0.075, 0.12, rune2, y=yf)
    ball((0, yf, 0.12), 0.04, rune2, n=10, rings=6, sq=(1, 0.4, 1))
    for p, q in (((-0.06, 0.5), (0.06, 0.5)), ((0.0, 0.44), (0.0, 0.62)), ((-0.12, -0.2), (0.12, -0.2)),
                 ((-0.1, -0.28), (-0.02, -0.2)), ((0.1, -0.28), (0.02, -0.2))):
        limb((p[0], yf, p[1]), (q[0], yf, q[1]), 0.014, 0.014, rune, n=4, name='rune')
    # 밑: 깨진 받침 돌 둘
    hull([(-0.46, -0.2, -0.72), (0.48, -0.22, -0.72), (0.5, 0.2, -0.72), (-0.44, 0.22, -0.72),
          (-0.38, -0.16, -0.86), (0.4, -0.16, -0.88), (0.38, 0.16, -0.86), (-0.36, 0.14, -0.86)], stoned,
         name='base')
    if not _board():
        for p, s, rot in (((0.52, -0.1, 0.5), 0.06, (20, 30, 10)), ((-0.5, -0.1, 0.62), 0.045, (-10, 40, 30))):
            hull([(s, 0, 0), (-s, 0, s * 0.5), (0, s * 0.7, -s), (0, -s * 0.6, s * 0.8), (s * 0.4, 0, -s)], stone,
                 loc=p, rot=rot, name='chip')


# ----------------------------------------------------------------- 장판: 중력장 (누운 네모 룬 판 + 소용돌이)
def arm_f_gravity():
    persp(4.0)
    stone = toon('obs', '#2a2838', shadow='#0c0a14', deep='#06050a', light='#5a5672', hi='#a8a2c8', spec=0.5,
                 rough=0.25, rim='#8a7aff', rim_k=0.6, mottle=0.1)
    iron = toon('iron', '#3a3c4c', shadow='#12121a', light='#787c96', hi='#dcdcf0', metal=True, spec=1.0, rough=0.14,
                rim='#9a8aff', rim_k=0.5, mottle=0.03)
    silver = toon('silver', '#a0a4c0', shadow='#40425a', deep='#18182a', light='#e0e4f8', hi='#ffffff', metal=True,
                  spec=1.0, rough=0.1, rim='#b0a0ff', rim_k=0.5, mottle=0.03)
    well = glow('well', '#5a3cff', core='#f0eaff', edge='#1a0a80', swirl=0.8)
    arm_ = glow('arm', '#8a6aff', core='#ffffff', edge='#3a1ad0')
    rock = toon('rock', '#3a3446', shadow='#120e18', light='#6a6280', spec=0.2, rough=0.5, rim='#9a80ff', rim_k=0.7,
                mottle=0.12)
    # 판: 두꺼운 네모 돌 (가운데 둥근 구멍 자리) + 귀퉁이 은 쇠 + 테 홈
    S = 0.62
    box((S * 2, S * 2, 0.14), (0, 0, 0), mat=stone, bevel=0.03)
    box((S * 1.6, S * 1.6, 0.03), (0, 0, 0.075), mat=iron, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            hull([(sx * S, sy * S, 0.1), (sx * (S - 0.22), sy * S, 0.1), (sx * S, sy * (S - 0.22), 0.1),
                  (sx * S, sy * S, -0.08), (sx * (S - 0.22), sy * S, -0.08), (sx * S, sy * (S - 0.22), -0.08),
                  (sx * (S + 0.06), sy * (S + 0.06), 0.02)], silver, name='corner')
    # 테 룬: 네 변 가운데 빛 홈
    for (x, y, rz) in ((0, -S * 0.9, 0), (0, S * 0.9, 0), (-S * 0.9, 0, 90), (S * 0.9, 0, 90)):
        box((0.36, 0.035, 0.02), (x, y, 0.08), rot=(0, 0, rz), mat=arm_, bevel=0, outline=False)
    # 가운데 소용돌이: 우묵한 빛 판 + 안으로 감겨 드는 팔 넷 + 하얀 심
    cyl(0.46, 0.03, (0, 0, 0.085), mat=well, n=40)
    torus(0.47, 0.03, (0, 0, 0.1), mat=silver, n=40, m=5)
    for k in range(4):
        pts = []
        for i in range(19):
            t = i / 18
            th = 2 * math.pi * k / 4 + 2.6 * t
            r = 0.44 * (1 - t) + 0.04
            pts.append((math.cos(th) * r, math.sin(th) * r, 0.11 + 0.02 * t))
        tube(pts, [0.035 * (1 - i / 18) + 0.012 for i in range(19)], arm_, n=8, sq=(1, 0.5), name='arm')
    ball((0, 0, 0.13), 0.08, arm_, n=14, rings=8, sq=(1, 1, 0.6))
    # 빨려 드는 돌: 판 위에 떠서 가운데로 (빛 꼬리)
    rnd = random.Random(17)
    rocks = ((0.5, -0.1, 0.42, 0.09), (-0.32, -0.42, 0.34, 0.07), (-0.2, 0.44, 0.5, 0.08))
    if _board():
        rocks = rocks[:2]
    for x, y, z, s in rocks:
        pts = [(rnd.uniform(-1, 1) * s, rnd.uniform(-1, 1) * s, rnd.uniform(-1, 1) * s) for _ in range(12)]
        hull(pts, rock, loc=(x, y, z), name='rock')
        d = V(-x, -y, 0.12 - z).normalized()
        p = V(x, y, z)
        tube([tuple(p - d * 0.06), tuple(p - d * 0.2 + V(0, 0, 0.02)), tuple(p - d * 0.34)], [0.03, 0.02, 0.004],
             arm_, n=6, name='trail')


# ----------------------------------------------------------------- 투척: 산성 병 (각진 유리병 + 끓는 초록 산)
def arm_th_tomato():
    persp(4.0)
    glassm = _st('glass', 'glass', '#2a5a30', edge='#e8ffe0', alpha=0.24)
    acid = glow('acid', '#6aff1a', core='#f4ffd0', edge='#1a8a0a', swirl=0.5)
    acid2 = glow('acid2', '#a8ff40', core='#ffffff', edge='#3ab010')
    cork = toon('cork', '#9a6a3a', shadow='#4a2c12', light='#d0a068', hi='#f0d0a0', spec=0.2, rough=0.5,
                rim='#b8ff7a', rim_k=0.35, mottle=0.14)
    iron = toon('iron', '#3a3a34', shadow='#121210', light='#7a7a6c', hi='#e4e4d4', metal=True, spec=1.0, rough=0.15,
                rim='#a8ff60', rim_k=0.5, mottle=0.03)
    brass = toon('brass', '#9a6a1e', shadow='#422808', light='#d8a04a', hi='#fff0b8', metal=True, spec=1.0,
                 rough=0.16, rim='#c8ff80', rim_k=0.45, mottle=0.04)
    b0 = snap()
    # 병: 아래 넓은 팔각 원뿔 (깎은 유리) → 어깨 → 가는 목 → 입술
    prof = [(-0.62, 0.0), (-0.6, 0.38), (-0.5, 0.44), (-0.2, 0.36), (0.04, 0.22), (0.14, 0.12), (0.22, 0.1),
            (0.42, 0.1), (0.46, 0.14), (0.5, 0.14)]
    # 산: 병 안 7 할 (위 면은 기울어 출렁)
    liq = [(-0.6, 0.36), (-0.52, 0.41), (-0.3, 0.37), (-0.08, 0.27)]
    loft([((0, 0, z), r, r) for z, r in liq], acid, n=8, axis='Z', smooth=False, name='acid')
    cyl(0.27, 0.012, (0, 0, -0.085), mat=acid2, n=8, smooth=False)
    rnd = random.Random(23)
    for _ in range(9):     # 거품
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 0.24)
        ball((math.cos(a) * r, -abs(math.sin(a)) * r - 0.02, rnd.uniform(-0.5, -0.12)), rnd.uniform(0.018, 0.04),
             acid2, n=8, rings=5)
    loft([((0, 0, z), r, r) for z, r in prof], glassm, n=8, axis='Z', smooth=False, name='bottle', cap=False)
    # 쇠 띠 (밑 · 어깨) + 철사 감은 목
    torus(0.385, 0.022, (0, 0, -0.56), mat=iron, n=8, m=5)
    torus(0.33, 0.02, (0, 0, -0.1), mat=iron, n=8, m=5)
    for k in range(4):
        a = math.radians(22.5 + 90 * k)
        tube([(math.cos(a) * 0.386, math.sin(a) * 0.386, -0.56), (math.cos(a) * 0.43, math.sin(a) * 0.43, -0.3),
              (math.cos(a) * 0.34, math.sin(a) * 0.34, -0.1)], [0.016] * 3, iron, n=6, soft=2, name='cage')
    for i in range(3):
        torus(0.115, 0.012, (0, 0, 0.25 + 0.05 * i), mat=brass, n=12, m=4)
    # 코르크 (비스듬히 박힘) + 위로 새는 산 김
    cyl(0.1, 0.18, (0, 0, 0.56), rot=(0, 8, 0), mat=cork, n=12, r2=0.118, bevel=0.015, smooth=False)
    # 겉으로 흘러내린 산 방울 (목 → 어깨)
    if not _board():
        pts, rr = cr([(0.02, 0, 0.66), (0.1, -0.02, 0.8), (-0.04, -0.02, 0.94), (0.06, 0, 1.06)],
                     [0.03, 0.045, 0.04, 0.01], 4)
        tube(pts, rr, acid2, n=8, sq=(1, 0.5), name='fume')
    xform(b0, about((0, 0, 0), (0, -12, 0)))


WEAPONS = {
    'arm_orbgun': (arm_orbgun, (12, 18), NAVY, 6),
    'arm_m_poly': (arm_m_poly, (12, 20), NAVY),
    'arm_m_recall': (arm_m_recall, (10, 18), NAVY),
    'arm_m_recallX': (arm_m_recallX, (10, 24), NAVY),
    'arm_f_gravity': (arm_f_gravity, (34, 40), NAVY),
    'arm_th_tomato': (arm_th_tomato, (12, 22), NAVY),
    'arm_revolver': (arm_revolver, (14, 36), NAVY, 8),
    'arm_sl_crystal': (arm_sl_crystal, (16, 18), NAVY),
    'arm_su_wolf': (arm_su_wolf, (12, 14), NAVY),
    'arm_sl_genie': (arm_sl_genie, (16, 24), NAVY),
    'arm_m_timestop': (arm_m_timestop, (12, 22), NAVY),
    'arm_r_freeze': (arm_r_freeze, (10, 18), NAVY),
    'arm_sp_goldcd': (arm_sp_goldcd, (14, 32), NAVY),
}


# ============================================================ 12-05 다시 배정: 게임 아이템 아이콘으로 온 무기 여섯
# 무기 그 자체를 빛나는 RPG 아이템으로 (서리 · 불씨 · 독 · 변이). 판 컷은 흩어진 조각 · 작은 빛 알갱이를 뺀 덩어리 하나.
def _flake(c, s, mat):
    """작은 서리 조각 (납작한 마름모 결정)."""
    hull([(s, 0, 0), (-s, 0, 0), (0, s * 0.35, s * 0.4), (0, -s * 0.35, -s * 0.4), (0, 0, s * 1.6), (0, 0, -s * 1.6)],
         mat, loc=c, rot=(0, random.Random(int(c[0] * 100)).uniform(0, 90), 0), name='flake')


# ----------------------------------------------------------------- 총: 냉동총 (서리 보석 박힌 광선총)
def arm_freezegun():
    persp(3.2)
    steel = toon('fz_steel', '#a4b4c6', shadow='#3e4a5e', deep='#161c28', light='#e0eaf4', hi='#ffffff', metal=True,
                 spec=1.0, rough=0.1, rim='#9ff0ff', rim_k=0.6, mottle=0.03)
    steeld = toon('fz_steeld', '#4c586c', shadow='#1a2030', deep='#0a0e16', light='#8898ae', hi='#e8f2ff',
                  metal=True, spec=0.9, rough=0.14, rim='#8fe8ff', rim_k=0.55, mottle=0.03)
    wrap = toon('fz_wrap', '#22304a', shadow='#0a101e', light='#44587c', hi='#8aa2c8', spec=0.3, rough=0.4,
                rim='#7ad8ff', rim_k=0.4, mottle=0.06, strokes=(0.18, (1.5, 1.5, 7.0)))
    crys = _st('gem', 'fz_crys', '#2aa0e8', '#0a2a60', '#7ad8ff', core='#e8fcff', rim='#ffffff', facet_k=0.65,
               core_k=0.4)
    icel = _st('gem', 'fz_icel', '#5ab8f0', '#163e88', '#b4e8ff', core='#f0fcff', rim='#ffffff', facet_k=0.6,
               core_k=0.25)
    frost = glow('fz_frost', '#7ae8ff', core='#ffffff', edge='#2a8ae0')
    orb = glow('fz_orb', '#5ad8ff', core='#ffffff', edge='#1a5ad0', swirl=0.6)
    # 몸: 뒤가 둥근 냉각 통 (배가 부른 약실) -> 가는 총열
    loft([((-0.5, 0, 0.12), 0.06, 0.06), ((-0.44, 0, 0.12), 0.17, 0.17), ((-0.3, 0, 0.12), 0.23, 0.23),
          ((-0.02, 0, 0.12), 0.24, 0.24), ((0.16, 0, 0.12), 0.18, 0.18), ((0.26, 0, 0.12), 0.11, 0.11)], steel,
         n=24, axis='X', smooth=True, name='chamber')
    torus(0.24, 0.028, (-0.3, 0, 0.12), rot=(0, 90, 0), mat=steeld, n=28, m=5)
    torus(0.245, 0.028, (-0.04, 0, 0.12), rot=(0, 90, 0), mat=steeld, n=28, m=5)
    cyl(0.075, 0.5, (0.5, 0, 0.12), axis='X', mat=steeld, n=16)
    for x in (0.36, 0.48, 0.6):                                                   # 빛나는 냉각 고리
        torus(0.09, 0.022, (x, 0, 0.12), rot=(0, 90, 0), mat=frost, n=20, m=5)
    # 총구: 세 갈래 집게가 서리 구슬을 쥠
    cyl(0.11, 0.06, (0.76, 0, 0.12), axis='X', mat=steel, n=18, bevel=0.01)
    for a in (90, 210, 330):
        ar = math.radians(a)
        d = V(0, math.cos(ar), math.sin(ar))
        p0 = V(0.78, 0, 0.12) + d * 0.08
        tube(bez(tuple(p0), tuple(V(0.9, 0, 0.12) + d * 0.2), tuple(V(1.04, 0, 0.12) + d * 0.08), 6),
             [0.035, 0.034, 0.03, 0.026, 0.02, 0.014, 0.006], steel, n=8, name='prong')
    ball((0.94, 0, 0.12), 0.1, orb, n=16, rings=10)
    # 등에 박힌 서리 보석 (발톱 받침) + 옆 얼음 가시
    hull([(0.0, 0.0, 0.3)] + [(math.cos(a) * 0.1, math.sin(a) * 0.09, 0.34) for a in
                              (i * math.pi / 3 for i in range(6))], steeld, name='socket')
    _shard((-0.14, 0, 0.32), (-0.25, 0, 1), 0.46, 0.1, crys)
    _shard((-0.02, 0.02, 0.32), (0.45, 0, 1), 0.24, 0.06, icel)
    _shard((-0.28, -0.02, 0.3), (-0.8, 0, 0.6), 0.2, 0.05, icel)
    for a in (40, 160, 280):
        ar = math.radians(a)
        tube(bez((-0.14 + math.cos(ar) * 0.1, math.sin(ar) * 0.09, 0.32),
                 (-0.14 + math.cos(ar) * 0.13, math.sin(ar) * 0.12, 0.42),
                 (-0.14 + math.cos(ar) * 0.07, math.sin(ar) * 0.07, 0.5), 4), [0.022, 0.02, 0.016, 0.01, 0.005],
             steel, n=6, name='claw')
    # 손잡이 (짙은 감은 가죽) + 방아쇠울
    prism([(-0.36, -0.06), (-0.14, -0.06), (-0.22, -0.56), (-0.42, -0.6), (-0.48, -0.5)], 0.15, wrap, bevel=0.03)
    prism([(-0.48, -0.5), (-0.42, -0.6), (-0.4, -0.66), (-0.54, -0.58)], 0.16, steeld, bevel=0.012)
    tube(bez((0.04, 0, -0.08), (0.06, 0, -0.3), (-0.16, 0, -0.24), 8), [0.02] * 9, steeld, n=8, sq=(1, 1.5),
         name='guard')
    if not _board():
        for p, s in (((1.18, -0.1, 0.3), 0.04), ((1.24, -0.1, -0.02), 0.035), ((1.1, -0.1, 0.48), 0.028)):
            _flake(p, s, icel)


# ----------------------------------------------------------------- 총: 냉기 소총 (서리 덮인 긴 총)
def arm_g_coldrifle():
    persp(3.0)
    steel = toon('cr_steel', '#2c3a52', shadow='#0c1220', deep='#060810', light='#5e7294', hi='#cfe2ff', metal=True,
                 spec=1.0, rough=0.12, rim='#9ff0ff', rim_k=0.55, mottle=0.03)
    frosted = toon('cr_frost', '#a8c8e0', shadow='#4a6888', deep='#1a2a40', light='#e4f4ff', hi='#ffffff',
                   spec=0.6, rough=0.3, rim='#c8f8ff', rim_k=0.5, mottle=0.1)
    wood = toon('cr_wood', '#4a2a1c', shadow='#1c0c08', light='#7e4a32', hi='#b8805a', spec=0.4, rough=0.3,
                rim='#8fe8ff', rim_k=0.45, mottle=0.06, strokes=(0.22, (6.0, 1.5, 1.5)))
    silver = toon('cr_silver', '#a2acbe', shadow='#424a5e', deep='#1a1e2c', light='#e4eaf4', hi='#ffffff', metal=True,
                  spec=1.0, rough=0.1, rim='#9ff0ff', rim_k=0.6, mottle=0.03)
    icel = _st('gem', 'cr_icel', '#4aa8ea', '#123a80', '#a8e2ff', core='#e8fcff', rim='#ffffff', facet_k=0.6,
               core_k=0.3)
    frost = glow('cr_glow', '#7ae8ff', core='#ffffff', edge='#2a7ae0')
    # 개머리 (나무, 뒤가 넓고 아래로 굽음)
    prism([(-0.36, 0.06), (-0.36, -0.12), (-0.62, -0.18), (-1.18, -0.3), (-1.2, 0.02), (-0.7, 0.1)], 0.13, wood,
          bevel=0.03)
    prism([(-1.2, 0.02), (-1.18, -0.3), (-1.24, -0.3), (-1.26, 0.02)], 0.14, steel, bevel=0.01)
    # 기관부 · 손잡이 · 방아쇠울
    box((0.5, 0.12, 0.16), (-0.12, 0, 0.06), mat=steel, bevel=0.02)
    prism([(-0.3, -0.02), (-0.16, -0.02), (-0.22, -0.3), (-0.36, -0.32)], 0.11, wood, bevel=0.025)
    tube(bez((-0.04, 0, -0.02), (-0.02, 0, -0.18), (-0.18, 0, -0.14), 8), [0.016] * 9, steel, n=8, sq=(1, 1.5),
         name='guard')
    # 긴 총열 (서리 덮임) + 나무 앞총대
    cyl(0.052, 1.2, (0.72, 0, 0.1), axis='X', mat=steel, n=14)
    prism([(0.12, 0.08), (0.6, 0.08), (0.62, 0.0), (0.12, -0.02)], 0.11, wood, bevel=0.02)
    rnd = random.Random(5)
    for i in range(9):                                                            # 총열에 낀 서리 덩이
        x = 0.62 + i * 0.07
        hull([(rnd.uniform(-1, 1) * 0.05, rnd.uniform(-1, 1) * 0.055, rnd.uniform(-0.6, 1) * 0.05) for _ in range(9)],
             frosted, loc=(x, 0, 0.12), name='rime')
    for x, L in ((0.3, 0.12), (0.46, 0.18), (0.66, 0.14), (0.86, 0.22), (1.06, 0.12)):   # 아래로 달린 고드름
        _shard((x, 0, 0.0 if x < 0.6 else 0.07), (0.05, 0, -1), L, 0.028, icel)
    # 얼음 조준경 (위에 누운 긴 결정 + 은 고리 둘)
    _shard((-0.2, 0, 0.26), (1, 0, 0.02), 0.62, 0.06, icel)
    for x in (-0.06, 0.24):
        torus(0.07, 0.016, (x, 0, 0.26), rot=(0, 90, 0), mat=silver, n=16, m=5)
        box((0.04, 0.04, 0.08), (x, 0, 0.18), mat=silver, bevel=0.008)
    # 총구: 은 테 + 얼음 칼날 (앞으로 뻗은 결정)
    cyl(0.06, 0.06, (1.32, 0, 0.1), axis='X', mat=silver, n=16, bevel=0.01)
    _shard((1.32, 0, 0.06), (1, 0, -0.12), 0.32, 0.045, icel)
    if not _board():
        # 날아가는 얼음 탄 (긴 고드름) + 서리 꼬리
        _shard((1.5, -0.05, 0.16), (1, 0, 0.04), 0.4, 0.05, icel)
        tube([(1.42, -0.05, 0.155), (1.3, -0.05, 0.15), (1.16, -0.05, 0.13)], [0.03, 0.02, 0.004], frost, n=6,
             name='trail')


# ----------------------------------------------------------------- 주문: 대변이 (펼친 변이 주문서)
def arm_m_polyX():
    persp(3.6)
    leather = toon('px_leather', '#2a1838', shadow='#0e0614', deep='#060208', light='#563468', hi='#9a6ab0',
                   spec=0.3, rough=0.35, rim='#ff6ad0', rim_k=0.5, mottle=0.08)
    gold = toon('px_gold', '#b8801e', shadow='#5a300c', deep='#2a1404', light='#e8b84e', hi='#fff0b0', metal=True,
                spec=1.0, rough=0.15, rim='#ffb0e0', rim_k=0.45, mottle=0.04)
    paper = toon('px_paper', '#d8c49a', shadow='#7a6040', deep='#3a2a18', light='#f4e6c4', hi='#fffaec', spec=0.1,
                 rough=0.5, rim='#ff9ae0', rim_k=0.4, mottle=0.08)
    ink = glow('px_ink', '#ff38b0', core='#fff0fa', edge='#8a0a6a')
    swirl = glow('px_swirl', '#e040ff', core='#ffffff', edge='#6a0aa0', swirl=0.6)
    green = glow('px_green', '#7aff4a', core='#f4ffe0', edge='#1a8a10')
    b0 = snap()
    # 펼친 책: 표지 두 장 (가운데로 꺾임) + 쪽 묶음 둘 (가운데로 휘어 내려감) + 등
    for sx in (-1, 1):
        prism([(0, 0), (sx * 0.84, 0.02), (sx * 0.86, 0.62), (0, 0.6)][::sx], 0.04, leather, plane='XY', y=-0.02,
              bevel=0.012, name='cover')
        pts = []
        for i in range(9):
            t = i / 8
            x = sx * (0.04 + 0.76 * t)
            z = 0.03 + 0.1 * math.sin(math.pi * min(1, t * 1.3)) * (1 - 0.3 * t)
            pts.append((x, z))
        top = [(x, 0.06, z + 0.03) for x, z in pts] + [(x, 0.56, z + 0.03) for x, z in pts]
        bot = [(x, 0.06, 0.0) for x, z in pts] + [(x, 0.56, 0.0) for x, z in pts]
        hull(top + bot, paper, name='pages')
        for v in (0.06, 0.56):                                                      # 금 귀퉁이
            box((0.16, 0.16, 0.06), (sx * 0.8, v, -0.01), mat=gold, bevel=0.012)
    cyl(0.05, 0.64, (0, 0.31, -0.02), axis='Y', mat=leather, n=12)
    # 쪽 위 변이 문양: 고리 둘 + 가운데로 감기는 획 (빛 잉크)
    for sx in (-1, 1):
        c = V(sx * 0.42, 0.3, 0.16)
        torus(0.17, 0.012, tuple(c), mat=ink, n=36, m=4)
        sp = []
        for i in range(25):
            t = i / 24
            th = sx * 2 * math.pi * 1.4 * t
            r = 0.13 * (1 - t) + 0.01
            sp.append((c.x + math.cos(th) * r, c.y + math.sin(th) * r * 0.9, c.z + 0.005))
        tube(sp, [0.012] * 25, ink, n=6, name='glyph')
    xform(b0, about((0, 0.3, 0), (-12, 0, 0)))
    # 책 위에 뜬 변이 소용돌이: 가운데 큰 것 하나 + 양옆 작은 것 둘 (여럿을 한꺼번에 바꿈), 쪽에서 빛 줄기로 이어짐
    spirals = ((0.0, 0.9, 0.34, 2.4, swirl), (-0.62, 0.62, 0.2, 2.0, ink), (0.62, 0.62, 0.2, 2.0, ink))
    if _board():
        spirals = ((0.0, 0.78, 0.34, 2.4, swirl), (-0.56, 0.5, 0.18, 1.8, ink), (0.56, 0.5, 0.18, 1.8, ink))
    for k, (x, z, R, turns, m) in enumerate(spirals):
        sp = []
        n = 56
        for i in range(n + 1):
            t = i / n
            th = -2 * math.pi * turns * t * (1 if k != 1 else -1) + 0.6 * k
            r = 0.03 + R * t
            sp.append((x + math.cos(th) * r, -0.1, z + math.sin(th) * r))
        tube(sp, [(0.03 + 0.04 * math.sin(math.pi * min(1, (i / n) * 1.15))) * (R / 0.34) ** 0.5 for i in range(n + 1)],
             m, n=10, sq=(1.0, 0.55), name='spiral')
        ball((x, -0.12, z), 0.06 * (R / 0.34) ** 0.5, green, n=12, rings=8)
        pts = bez((x * 0.5, 0.1, 0.16), (x * 0.9, 0.0, (z + 0.16) / 2), (x, -0.08, z - R * 0.9), 8)
        tube(pts, [0.018 - 0.01 * i / 8 for i in range(9)], m, n=6, name='stream')
    if not _board():
        rnd = random.Random(44)
        for i in range(7):
            a_ = rnd.uniform(0, 2 * math.pi)
            ball((math.cos(a_) * rnd.uniform(0.45, 0.9), -0.1, 0.8 + math.sin(a_) * rnd.uniform(0.3, 0.5)),
                 rnd.uniform(0.015, 0.028), green, n=8, rings=5)


# ----------------------------------------------------------------- 함정: 불씨 함정 (돌 틀 속 쇠 창살, 밑에 끓는 숯)
def arm_tr_ember():
    persp(3.4)
    stone = toon('em_stone', '#4a4048', shadow='#1a1418', deep='#0a0608', light='#7e7078', hi='#b8a8ac', spec=0.2,
                 rough=0.5, rim='#ff9a40', rim_k=0.6, mottle=0.14)
    iron = toon('em_iron', '#2e2a2c', shadow='#0e0a0c', deep='#060404', light='#625a5a', hi='#c8b8b0', metal=True,
                spec=1.0, rough=0.16, rim='#ffa040', rim_k=0.7, mottle=0.04)
    coal = toon('em_coal', '#1c1210', shadow='#080404', light='#3a2620', spec=0.2, rough=0.5, rim='#ff6a10',
                rim_k=0.9, mottle=0.1, vgrad=0)
    ember = glow('em_ember', '#ff6a10', core='#fff0b0', edge='#a01806', swirl=0.4)
    flame = glow('em_flame', '#ffa02a', core='#fffbe0', edge='#d0300a')
    # 돌 틀 (네 변, 귀퉁이가 조금 솟음) + 안쪽 구덩이
    S, T = 0.62, 0.17
    for (x, y, sx, sy) in ((0, -S, 2 * S + T, T), (0, S, 2 * S + T, T), (-S, 0, T, 2 * S - T), (S, 0, T, 2 * S - T)):
        box((sx, sy, 0.2), (x, y, 0), mat=stone, bevel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.24, 0.24, 0.26), (sx * S, sy * S, 0.03), rot=(0, 0, 45 if sx * sy > 0 else 20), mat=stone,
                bevel=0.04)
    box((2 * S - T, 2 * S - T, 0.06), (0, 0, -0.16), mat=coal, bevel=0)
    rnd = random.Random(7)
    for i in range(16):                                                            # 숯 (밑에서 끓음)
        x, y = rnd.uniform(-0.46, 0.46), rnd.uniform(-0.46, 0.46)
        hull([(rnd.uniform(-1, 1) * 0.1, rnd.uniform(-1, 1) * 0.1, rnd.uniform(-1, 1) * 0.06) for _ in range(9)],
             ember if i % 3 else coal, loc=(x, y, -0.1), name='coal')
    # 쇠 창살 (한 방향 굵은 살 다섯 + 가로 띠 둘)
    for i in range(5):
        x = -0.4 + i * 0.2
        box((0.07, 2 * S - T, 0.07), (x, 0, 0.06), mat=iron, bevel=0.015)
    for y in (-0.28, 0.28):
        box((2 * S - T, 0.06, 0.05), (0, y, 0.09), mat=iron, bevel=0.012)
    # 창살 틈으로 솟는 불 혀 (짧게, 끝이 휨)
    tongues = ((-0.3, -0.1, 0.36), (-0.1, 0.12, 0.5), (0.1, -0.16, 0.42), (0.3, 0.1, 0.32))
    if _board():
        tongues = ((-0.3, -0.1, 0.42), (-0.1, 0.12, 0.56), (0.1, -0.16, 0.5), (0.3, 0.1, 0.4))
    for (x, y, h) in tongues:
        pts = [(x, y, 0.05), (x + 0.03, y, 0.05 + h * 0.5), (x - 0.04, y, 0.05 + h)]
        tube(pts, [0.07, 0.05, 0.005], flame, n=8, soft=3, name='tongue')
    if not _board():
        for i in range(8):                                                       # 튀어 오르는 불티
            ball((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.3, 0.3), rnd.uniform(0.5, 1.0)), rnd.uniform(0.012, 0.024),
                 flame, n=6, rings=4)


# ----------------------------------------------------------------- 함정: 독 함정 (독병 꽂힌 쇠 분사 통)
def arm_tr_poison():
    persp(3.4)
    bronze = toon('po_bronze', '#5a4a2a', shadow='#221a0a', deep='#0e0a04', light='#9a844e', hi='#e8d8a0', metal=True,
                  spec=1.0, rough=0.16, rim='#c8ff40', rim_k=0.55, mottle=0.05)
    iron = toon('po_iron', '#30322e', shadow='#0e100c', deep='#060704', light='#686c60', hi='#d4dccc', metal=True,
                spec=1.0, rough=0.15, rim='#b8ff40', rim_k=0.55, mottle=0.04)
    glassm = _st('glass', 'po_glass', '#3a4a10', edge='#f4ffd0', alpha=0.22)
    poison = glow('po_poison', '#b4ff1a', core='#fbffd8', edge='#3a7a04', swirl=0.5)
    gas = glow('po_gas', '#8ad41a', core='#e4ffa0', edge='#2a5a0a')
    gas2 = glow('po_gas2', '#5aa01a', core='#b8f060', edge='#1a3a06')
    cork = toon('po_cork', '#6a3e1c', shadow='#2a1408', light='#a8703c', hi='#e0b07a', spec=0.2, rough=0.5,
                rim='#c8ff60', rim_k=0.35, mottle=0.12)
    # 납작한 청동 통 (가운데 불룩) + 쇠 띠 + 둘레 징
    loft([((0, 0, -0.32), 0.5, 0.5), ((0, 0, -0.14), 0.56, 0.56), ((0, 0, 0.02), 0.5, 0.5),
          ((0, 0, 0.12), 0.38, 0.38), ((0, 0, 0.18), 0.24, 0.24)], iron, n=28, axis='Z', smooth=True, name='mine')
    for i in range(8):                                                               # 둘레 쇠 이빨 (밟는 덫)
        a = 2 * math.pi * (i + 0.5) / 8
        spike((math.cos(a) * 0.5, math.sin(a) * 0.5, -0.02), (math.cos(a) * 0.68, math.sin(a) * 0.68, 0.06), 0.05,
              bronze, n=5)
    torus(0.565, 0.032, (0, 0, -0.14), mat=bronze, n=32, m=5)
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        ball((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.03), 0.028, bronze, n=8, rings=5)
    # 양 옆 비스듬한 분사구 (쇠 관)
    for sx in (-1, 1):
        cyl(0.06, 0.26, (sx * 0.6, 0, 0.0), rot=(0, sx * 60, 0), mat=iron, n=12, r2=0.09)
    # 가운데 꽂힌 독병 (각진 유리 + 끓는 독 + 쇠 고리 · 코르크)
    prof = [(0.12, 0.2), (0.2, 0.24), (0.52, 0.22), (0.62, 0.12), (0.72, 0.07), (0.84, 0.07)]
    loft([((0, 0, z), r * 0.9, r * 0.9) for z, r in ((0.14, 0.17), (0.2, 0.22), (0.46, 0.2), (0.56, 0.1))], poison, n=8,
         axis='Z', smooth=False, name='liquid')
    loft([((0, 0, z), r, r) for z, r in prof], glassm, n=8, axis='Z', smooth=False, cap=False, name='vial')
    torus(0.23, 0.022, (0, 0, 0.22), mat=iron, n=8, m=5)
    for k in range(4):
        a = math.radians(22.5 + 90 * k)
        tube([(math.cos(a) * 0.23, math.sin(a) * 0.23, 0.22), (math.cos(a) * 0.25, math.sin(a) * 0.25, 0.4),
              (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.66)], [0.014] * 3, iron, n=6, soft=2, name='cage')
    cyl(0.07, 0.12, (0, 0, 0.9), mat=cork, n=10, r2=0.085, bevel=0.012, smooth=False)
    # 두 번 뿜는 독구름 (양 분사구 끝)
    k = 0.85 if _board() else 1.0
    rnd = random.Random(3)
    for sx in (-1, 1):
        c0 = V(sx * 0.9, -0.05, 0.2)
        for (dx, dz, r, m) in ((0.0, 0.0, 0.2, gas2), (0.16, 0.14, 0.17, gas), (0.02, 0.2, 0.13, gas),
                               (0.24, -0.04, 0.13, gas2)):
            ball(tuple(c0 + V(sx * dx * k, -0.02 * (r < 0.15), dz * k)), r * k, m, n=18, rings=10)


# ----------------------------------------------------------------- 투척: 냉각탄 (서리 결정이 터져 나오는 쇠 수류탄)
def arm_th_cake():
    persp(3.6)
    iron = toon('ck_iron', '#283040', shadow='#0a0e18', deep='#04060c', light='#566480', hi='#c8d8f0', metal=True,
                spec=1.0, rough=0.14, rim='#8fe8ff', rim_k=0.6, mottle=0.04)
    steel = toon('ck_steel', '#9aa6b8', shadow='#3a4456', deep='#161a26', light='#dce4f0', hi='#ffffff', metal=True,
                 spec=1.0, rough=0.1, rim='#9ff0ff', rim_k=0.55, mottle=0.03)
    ice = _st('gem', 'ck_ice', '#2a8ae0', '#0a2458', '#7ad0ff', core='#e8fcff', rim='#ffffff', facet_k=0.65,
              core_k=0.35)
    icel = _st('gem', 'ck_icel', '#5ab8f0', '#163e88', '#b4e8ff', core='#f0fcff', rim='#ffffff', facet_k=0.6,
               core_k=0.25)
    crack = glow('ck_crack', '#6ae0ff', core='#ffffff', edge='#1a70d8')
    # 쇠 공 몸 + 가운데 띠
    ball((0, 0, 0), 0.42, iron, n=28, rings=16)
    torus(0.42, 0.03, (0, 0, 0), rot=(90, 0, 0), mat=steel, n=36, m=5)
    # 몸에 난 빛나는 금 (갈라진 틈)
    for pts in (((-0.3, -0.27, 0.12), (-0.16, -0.36, 0.0), (-0.2, -0.33, -0.18), (-0.06, -0.38, -0.26)),
                ((0.1, -0.4, 0.06), (0.22, -0.33, -0.08), (0.18, -0.3, -0.26))):
        tube(list(pts), [0.022] * len(pts), crack, n=6, name='crack')
    # 위 꼭지 · 안전손잡이 · 고리 핀
    cyl(0.12, 0.12, (0, 0, 0.44), mat=steel, n=18, bevel=0.012)
    cyl(0.08, 0.06, (0, 0, 0.52), mat=iron, n=14, bevel=0.01)
    tube(bez((0.08, 0, 0.5), (0.3, 0, 0.5), (0.4, 0, 0.12), 8), [0.03] * 9, steel, n=6, sq=(1, 2.2), name='lever')
    torus(0.09, 0.016, (-0.17, -0.02, 0.5), rot=(80, 0, 20), mat=steel, n=18, m=5)
    # 틈에서 터져 나오는 얼음 결정 (몸 둘레로 뻗음)
    for base, d, L, r, m in (((0.32, -0.12, 0.18), (1, -0.2, 0.5), 0.36, 0.08, ice),
                             ((0.38, -0.1, -0.12), (1, -0.3, -0.35), 0.3, 0.07, icel),
                             ((-0.36, -0.1, 0.1), (-1, -0.2, 0.3), 0.34, 0.075, ice),
                             ((-0.3, -0.12, -0.24), (-0.8, -0.3, -0.7), 0.26, 0.06, icel),
                             ((0.06, -0.16, -0.38), (0.15, -0.3, -1), 0.3, 0.07, ice),
                             ((-0.12, -0.3, -0.2), (-0.3, -1, -0.3), 0.22, 0.05, icel),
                             ((0.2, -0.3, 0.1), (0.4, -1, 0.2), 0.2, 0.05, icel)):
        _shard(base, d, L, r, m)
    # 아래 서리 덩이 (몸에 낀 흰 서리)
    rnd = random.Random(11)
    for i in range(6):
        a = math.radians(200 + i * 26)
        hull([(rnd.uniform(-1, 1) * 0.07, rnd.uniform(-1, 1) * 0.07, rnd.uniform(-1, 1) * 0.05) for _ in range(8)],
             icel, loc=(math.cos(a) * 0.38, -0.12, math.sin(a) * 0.3 - 0.06), name='rime')
    if not _board():
        for p, s in (((0.78, -0.2, 0.42), 0.04), ((-0.74, -0.2, 0.46), 0.035), ((0.66, -0.2, -0.52), 0.03),
                     ((-0.6, -0.2, -0.6), 0.03)):
            _flake(p, s, icel)


WEAPONS.update({
    'arm_freezegun': (arm_freezegun, (12, 22), NAVY, 6),
    'arm_g_coldrifle': (arm_g_coldrifle, (10, 20), NAVY, 32),
    'arm_m_polyX': (arm_m_polyX, (34, 0), NAVY),
    'arm_tr_ember': (arm_tr_ember, (38, 22), NAVY),
    'arm_tr_poison': (arm_tr_poison, (20, 16), NAVY),
    'arm_th_cake': (arm_th_cake, (12, 18), NAVY),
})


# ============================================================ 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 · 대상만, 정면 (원근 거의 없이). 빛나는 심 재질 (가운데 하얗게 끓고 가장자리 짙은 색) + 칠한 덩이 연기.
def _fx_smoke_m():
    return (toon('fx_smoke', '#a29aae', shadow='#6a6276', deep='#3e3848', light='#d6d0e0', hi='#eeeaf4', spec=0.0,
                 rough=0.7, mottle=0.12, vgrad=0.1, ao=0.15),
            toon('fx_smoke_d', '#847c90', shadow='#564e62', deep='#322c3c', light='#b6aec2', hi='#d4cede', spec=0.0,
                 rough=0.7, mottle=0.12, vgrad=0.1, ao=0.15))


def fx_shot_gameicon():
    """탄: 옆에서 본 빛나는 불 구슬 (머리 오른쪽) + 뒤로 가늘어지는 불빛 꼬리."""
    persp(9.0)
    head = glow('fx_shot', '#ffa02a', core='#fffbe0', edge='#d0300a')
    tail = glow('fx_tail', '#ff6a14', core='#ffd890', edge='#a01806')
    tube([(0.52, 0.06, 0.0), (0.0, 0.06, 0.01), (-0.6, 0.06, -0.01), (-1.2, 0.06, 0.0)], [0.25, 0.17, 0.08, 0.01],
         tail, n=12, soft=3, name='tail')
    ball((0.62, -0.1, 0.0), 0.29, head, n=20, rings=12, sq=(1.3, 1.0, 1.0))


def fx_beam_gameicon():
    """광선 한 토막 (4 : 1, 좌우 잘린 띠): 하얗게 끓는 굵은 빛줄기 + 그 둘레를 감는 밝은 빛 가닥 둘 (한 바퀴 = 폭 1.0)."""
    persp(9.0)
    beam = glow('fx_beam', '#ff8a1a', core='#fff6d0', edge='#a8280a')
    strand = glow('fx_strand', '#ffc040', core='#fff0b0', edge='#e06010')
    X0, X1 = -2.0, 2.0
    tube([(X0, 0.0, 0.0), (X1, 0.0, 0.0)], [0.3, 0.3], beam, n=24, name='beam')
    for ph in (0.0, math.pi):
        pts = []
        for i in range(161):
            x = X0 + (X1 - X0) * i / 160
            t = 2 * math.pi * (x - X0) / 1.0 + ph
            pts.append((x, -math.cos(t) * 0.36, math.sin(t) * 0.36))
        tube(pts, [0.04] * len(pts), strand, n=8, name='strand')


def fx_boom_gameicon():
    """폭발 한 송이 (정면): 하얗게 끓는 빛 구슬 + 사방으로 뻗는 불 가시 두 겹 + 뒤 칠한 연기 덩이 + 불티."""
    persp(9.0)
    rnd = random.Random(6)
    core = glow('fx_boom', '#ffb030', core='#ffffff', edge='#e05010', swirl=0.4)
    sp_o = glow('fx_spk_o', '#ff6a14', core='#ffd27a', edge='#a01806')
    sp_i = glow('fx_spk_i', '#ffd04a', core='#fffbe0', edge='#ff8a20')
    sm, smd = _fx_smoke_m()
    for k in range(6):
        a = math.radians(rnd.uniform(25, 155) if k < 4 else rnd.uniform(205, 335))
        r = rnd.uniform(0.52, 0.66)
        ball((math.cos(a) * r, 0.5, math.sin(a) * r), rnd.uniform(0.24, 0.3), smd if k % 2 else sm, n=14, rings=9)
    n = 12
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(-0.2, 0.2)) / n
        L = (0.98, 0.7, 0.86)[k % 3]
        spike((math.cos(a) * 0.2, 0.2, math.sin(a) * 0.2), (math.cos(a) * L, 0.2, math.sin(a) * L), 0.15, sp_o, n=8)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        L = 0.6 + 0.08 * (k % 2)
        spike((math.cos(a) * 0.18, 0.0, math.sin(a) * 0.18), (math.cos(a) * L, 0.0, math.sin(a) * L), 0.11, sp_i, n=8)
    ball((0, -0.3, 0), 0.36, core, n=22, rings=14)


def fx_smoke_gameicon():
    """연기 덩이: 칠한 잿빛 보라 덩이 여럿 (빛은 왼쪽 위, 그늘 쪽은 짙게)."""
    persp(9.0)
    rnd = random.Random(2)
    sm, smd = _fx_smoke_m()
    for c, r, m in (((0.36, 0.2, -0.2), 0.32, smd), ((-0.34, 0.16, -0.16), 0.36, sm), ((0.0, 0.0, 0.16), 0.42, sm),
                    ((0.44, 0.1, 0.26), 0.24, sm), ((-0.1, 0.24, -0.38), 0.24, smd), ((-0.42, 0.08, 0.22), 0.22, sm),
                    ((0.12, -0.1, -0.12), 0.26, sm)):
        ball(c, r, m, n=18, rings=11, sq=(rnd.uniform(1.0, 1.12), 0.45, rnd.uniform(0.9, 1.0)))


def fx_ring_gameicon():
    """충격파 고리 (위에서 본): 빛나는 금빛 고리 (가운데 줄이 하얗게 끓음), 가운데는 비움. 굵기 반지름 13%."""
    persp(9.0)
    ring = glow('fx_ring', '#ffc04a', core='#fffbe0', edge='#c05010')
    torus(0.935, 0.065, (0, 0, 0), rot=(90, 0, 0), mat=ring, n=72, m=10)


WEAPONS.update({
    'fx_shot_gameicon': (fx_shot_gameicon, (0, 0), NAVY),
    'fx_beam_gameicon': (fx_beam_gameicon, (0, 0), NAVY),
    'fx_boom_gameicon': (fx_boom_gameicon, (0, 0), NAVY),
    'fx_smoke_gameicon': (fx_smoke_gameicon, (0, 0), NAVY),
    'fx_ring_gameicon': (fx_ring_gameicon, (0, 0), NAVY),
})
