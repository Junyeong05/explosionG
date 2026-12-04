"""c11 noir 샘플 모델: 매그넘 (총) · 소악마 (정령) · 늑대 무리 = 지옥 사냥개 (소환수).

형태 규칙 (Mignola 식): 각지게 단순화한 큰 덩어리, 잔 장식 대신 큰 면. 면은 평평 (smooth 끔) 이라
해가 면마다 '밝음 / 바탕 / 검정' 셋 중 하나로 끊는다. 별색은 그림마다 하나 (style_noir.set_spot).
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math, random
import bpy, bmesh
from mathutils import Vector
import rig
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, _link, NAVY


def _sty():
    return rig.STYLE


def ink():
    s = _sty()
    return s.ink() if s is not None and hasattr(s, 'ink') else toon('ink', '#050505')


def spot(key):
    s = _sty()
    if s is not None and hasattr(s, 'set_spot'):
        s.set_spot(key)


def _noir():
    s = _sty()
    return s is not None and getattr(s, '__name__', '') == 'style_noir'


def stoon(name, base, **kw):
    """별색 재질 (키트가 없으면 그냥 base)."""
    if _noir():
        return toon(name, base, spot=True, **kw)
    return toon(name, base)


def soft(name, base, **kw):
    if _noir():
        return toon(name, base, soft=True, **kw)
    return toon(name, base)


def light(v):
    if _noir():
        _sty().set_light(v)


# ------------------------------------------------------------------ 도구
def tube3(pts, r, mat, n=6, name='tube3', side=(0, 1, 0), **kw):
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector(side).normalized()
        if abs(u.dot(t)) > 0.95:
            u = Vector((0, 0, 1))
        w = t.cross(u).normalized(); u = w.cross(t).normalized()
        rr = max(r[i] if isinstance(r, (list, tuple)) else r, 0.003)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * (k + 0.5) / n)
                                        + w * math.sin(2 * math.pi * (k + 0.5) / n)) * rr) for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, **kw)


def spline(ctrl, k=5):
    P = [Vector(p) for p in ctrl]
    out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in range(k):
            t = s / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def horn(p0, p1, r0, mat, bend=(0, 0, 0.0), n=5, segs=5, name='horn'):
    a, b = Vector(p0), Vector(p1)
    mid = (a + b) / 2 + Vector(bend)
    pts = [(1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t * t * b for t in [i / segs for i in range(segs + 1)]]
    rs = [r0 * (1 - i / segs) ** 0.9 for i in range(segs + 1)]
    return tube3(pts, rs, mat, n=n, name=name)


def sym(pts):
    out = []
    for x, y, z in pts:
        out += [(x, y, z), (x, -y, z)] if y else [(x, 0, z)]
    return out


def flame(base, ang, L, w, mat, y=0.0, depth=0.05, curl=0.25):
    """뾰족하게 휜 불꽃 혀 (XZ, ang 라디안)."""
    bx, bz = base
    dx, dz = math.cos(ang), math.sin(ang)
    nx, nz = -dz, dx
    c = curl * L
    pts = [(bx - nx * w / 2, bz - nz * w / 2),
           (bx + dx * L * 0.45 - nx * w * 0.2 + nx * c * 0.4, bz + dz * L * 0.45 - nz * w * 0.2 + nz * c * 0.4),
           (bx + dx * L + nx * c, bz + dz * L + nz * c),
           (bx + dx * L * 0.5 + nx * (w * 0.45 + c * 0.5), bz + dz * L * 0.5 + nz * (w * 0.45 + c * 0.5)),
           (bx + nx * w / 2, bz + nz * w / 2)]
    return slab(pts, depth, mat, y=y, inset=0.25)


# ===================================================================== 총: 매그넘 (헬보이 '사마리탄' 결)
def arm_g_magnum():
    spot('red')
    steel = toon('steel', '#7d838c')
    steel2 = toon('steel2', '#5d636c')
    bronze = toon('bronze', '#8f7a58')
    wrap = stoon('wrap', '#b3121b')
    paper = toon('paper', '#d9cfb4')
    hole = ink()
    zc = 0.55
    # 총열: 각진 팔각 + 위 리브 + 통짜 아래 덮개
    loft([((x, 0, zc + 0.01), 0.112, 0.118) for x in (0.36, 1.44)], steel, n=8)
    box((1.04, 0.08, 0.07), (0.9, 0, zc + 0.135), mat=steel2, bevel=0.025)
    loft([((x, 0, zc - 0.165), 0.088, 0.085) for x in (0.37, 1.29)], steel, n=8)
    prism([(1.22, zc + 0.17), (1.36, zc + 0.17), (1.36, zc + 0.25), (1.30, zc + 0.25)], 0.05, steel2, bevel=0.006)
    cyl(0.065, 0.06, (1.44, 0, zc + 0.01), axis='X', mat=hole, n=8, smooth=False)
    box((0.03, 0.15, 0.12), (1.44, 0, zc - 0.155), mat=steel2, bevel=0.01)
    # 각인 띠 (총열 옆, 검은 홈 둘)
    box((0.62, 0.012, 0.022), (0.86, -0.103, zc + 0.035), mat=hole, bevel=0)
    box((0.5, 0.012, 0.016), (0.8, -0.103, zc - 0.02), mat=hole, bevel=0)
    # 몸통 (프레임)
    prism([(-0.32, zc + 0.19), (0.38, zc + 0.19), (0.38, zc - 0.25), (0.14, zc - 0.27), (-0.02, zc - 0.22),
           (-0.32, zc - 0.12)], 0.24, steel2, bevel=0.06)
    # 실린더: 육각 (면이 셋 밝고 셋 검게 끊김) + 앞면 약실 구멍
    cyl(0.235, 0.34, (0.17, 0, zc - 0.02), axis='X', rot=(30, 0, 0), mat=bronze, n=6, smooth=False, bevel=0.025)
    for i in range(6):
        a = math.radians(60 * i)
        cyl(0.055, 0.03, (0.345, math.cos(a) * 0.14, zc - 0.02 + math.sin(a) * 0.14), axis='X', mat=hole, n=6,
            smooth=False)
    cyl(0.05, 0.05, (0.36, 0, zc - 0.02), axis='X', mat=steel2, n=6, smooth=False)
    # 공이치기 (뒤로 꺾인 갈퀴)
    prism([(-0.27, zc + 0.12), (-0.18, zc + 0.12), (-0.26, zc + 0.34), (-0.47, zc + 0.43), (-0.42, zc + 0.33)],
          0.09, steel, bevel=0.012)
    # 방아쇠울 · 방아쇠
    prism([(0.18, zc - 0.25), (0.22, zc - 0.25), (0.2, zc - 0.42), (0.08, zc - 0.52), (-0.1, zc - 0.5),
           (-0.12, zc - 0.44), (0.06, zc - 0.46), (0.15, zc - 0.4)], 0.06, steel2, bevel=0.008)
    prism([(0.03, zc - 0.22), (0.08, zc - 0.22), (0.04, zc - 0.36), (-0.02, zc - 0.42), (0.0, zc - 0.32)],
          0.05, steel, bevel=0.006)
    # 손잡이: 빨간 천을 감은 마디 다섯 (마디 사이 틈은 검정)
    g0, g1 = Vector((-0.17, 0, zc - 0.2)), Vector((-0.5, 0, zc - 0.92))
    d = (g1 - g0).normalized()
    nrm = Vector((d.z, 0, -d.x))
    # 한 덩어리 (그린 그늘이 손잡이 하나에 크게 걸리게) + 감은 천 틈 (검은 사선)
    pts = []
    for c, wv in ((g0, 0.17), (g1, 0.2)):
        for sgn in (-1, 1):
            for yy in (-0.14, 0.14):
                p = c + nrm * sgn * wv
                pts.append((p.x, yy, p.z))
    cm = g0.lerp(g1, 0.5)
    for sgn in (-1, 1):
        p = cm + nrm * sgn * 0.205
        pts += [(p.x, -0.15, p.z), (p.x, 0.15, p.z)]
    hull(pts, wrap)
    for i in range(1, 7):
        c = g0.lerp(g1, i / 7)
        ang = math.degrees(math.atan2(d.z, d.x))
        box((0.022, 0.31, 0.44), tuple(c), rot=(0, -ang + 12, 0), mat=hole, bevel=0)
    # 뒤 쇠띠 (손잡이 등) + 바닥 쇠 마개 + 끈 고리
    pb0, pb1 = g0 + nrm * -0.19, g1 + nrm * -0.2
    limb(tuple(pb0), tuple(pb1), 0.045, 0.045, steel, n=4, sq=(1.0, 1.0))
    pe = g1 + d * 0.06
    hull([(p.x, yy, p.z) for p in (pe + nrm * 0.24, pe - nrm * 0.24, pe + nrm * 0.2 + d * 0.08,
                                   pe - nrm * 0.2 + d * 0.08) for yy in (-0.15, 0.15)], steel2)
    rp = pe + d * 0.14
    torus(0.06, 0.018, tuple(rp), rot=(90, 0, 0), mat=steel, n=8, m=4)
    # 부적 종이 (고리에 매달려 뒤로 휘날림) + 먹 글자
    q = rp + Vector((-0.02, 0, -0.05))
    strip = [(q.x - 0.06, q.z), (q.x + 0.08, q.z), (q.x + 0.0, q.z - 0.2), (q.x - 0.12, q.z - 0.36),
             (q.x - 0.3, q.z - 0.42), (q.x - 0.36, q.z - 0.3), (q.x - 0.22, q.z - 0.24), (q.x - 0.12, q.z - 0.12)]
    prism(strip, 0.02, paper, y=-0.02, bevel=0)
    for (gx, gz, gw, gh) in ((-0.03, -0.1, 0.07, 0.03), (-0.12, -0.22, 0.08, 0.03), (-0.24, -0.31, 0.06, 0.03)):
        box((gw, 0.006, gh), (q.x + gx, -0.033, q.z + gz), mat=hole, bevel=0, rot=(0, 30, 0))


# ===================================================================== 정령: 소악마
def arm_sl_imp():
    spot('sulphur')
    skin = toon('skin', '#94574a')
    skin2 = toon('skin2', '#74443b')
    memb = toon('memb', '#55322c', cut=0.56)
    bone = toon('bone', '#d6c7a4')
    hole = ink()
    fire = glow('fire', None)
    core = glow('core', None, core=True)
    # 몸통: 웅크리고 앞으로 숙인 가슴 (각진 덩어리 둘)
    hull(sym([(-0.14, 0.13, 0.48), (0.1, 0.13, 0.46), (-0.1, 0.12, 0.66), (0.14, 0.11, 0.74), (0.0, 0.1, 0.8)]),
         skin)
    hull(sym([(0.0, 0.12, 0.78), (0.18, 0.13, 0.7), (0.32, 0.17, 0.86), (0.36, 0.2, 1.02), (0.14, 0.24, 1.1),
              (0.02, 0.2, 1.02), (0.3, 0.12, 1.12)]), skin)
    # 머리: 긴 쐐기 (툭 튀어나온 턱), 얼굴은 그늘 속 -> 눈 · 입만 유황빛
    hull(sym([(0.36, 0.09, 1.25), (0.5, 0.1, 1.27), (0.62, 0.08, 1.2), (0.7, 0.05, 1.1), (0.66, 0.04, 0.98),
              (0.52, 0.06, 0.95), (0.4, 0.09, 1.04), (0.34, 0.07, 1.16)]), skin)
    # 눈 (가늘게 치켜 찢어진)
    for y in (-0.085, 0.085):
        prism([(0.5, 1.175), (0.66, 1.16), (0.63, 1.115), (0.52, 1.13)], 0.03, core, y=y * 1.05, bevel=0)
    # 입: 찢어진 웃음 (검정 + 안쪽 불빛) + 송곳니
    prism([(0.5, 1.03), (0.69, 1.06), (0.66, 1.0), (0.54, 0.99)], 0.13, hole, bevel=0)
    prism([(0.54, 1.02), (0.66, 1.04), (0.64, 1.01), (0.56, 1.005)], 0.135, fire, bevel=0)
    for x in (0.58, 0.64):
        prism([(x, 1.05), (x + 0.025, 1.05), (x + 0.012, 1.0)], 0.14, bone, bevel=0)
    # 귀: 뒤로 뻗은 가시 귀
    for y in (-0.1, 0.1):
        slab([(0.42, 1.2), (0.46, 1.12), (0.18, 1.2), (0.1, 1.26)], 0.03, skin2, y=y, inset=0.2)
    # 뿔: 굵게 뒤로 휘어 위로
    for y, s in ((-0.08, 1.0), (0.08, 0.9)):
        horn((0.47, y, 1.24), (0.14, y * 1.8, 1.62 * s + 0.06 * (1 - s)), 0.065, bone, bend=(-0.12, 0, 0.12), n=5)
    # 날개 (뒤, 위로 펼침): 뼈대 + 막, 막 끝은 부채꼴로 파임
    for y, rot, sc in ((0.3, 8, 1.0), (-0.0, -14, 0.82)):
        b0 = _snap()
        wr = (0.0, 1.78)
        tips = [(-0.62, 1.86), (-0.86, 1.5), (-0.84, 1.12), (-0.6, 0.88)]
        root = (0.12, 1.06)
        pts = [root, (0.08, 1.4), wr]
        prev = wr
        for tp in tips:
            mx, mz = (prev[0] + tp[0]) / 2, (prev[1] + tp[1]) / 2
            if prev is not wr:
                # 막의 파인 가장자리 (두 손가락 사이 안쪽으로)
                pts.append((mx * 0.7 + wr[0] * 0.3, mz * 0.7 + wr[1] * 0.3))
            pts.append(tp)
            prev = tp
        pts.append((-0.2, 0.98))
        prism(pts, 0.025, memb, y=y, bevel=0)
        limb((root[0], y, root[1]), (wr[0], y, wr[1]), 0.05, 0.035, skin, n=4)
        for tp in tips:
            limb((wr[0], y, wr[1]), (tp[0], y, tp[1]), 0.026, 0.01, skin2, n=4)
        horn((wr[0], y, wr[1]), (wr[0] + 0.1, y, wr[1] + 0.14), 0.035, bone, n=4, segs=3)
        _xf_new(b0, loc=(0.12, 0, 1.06), ry=rot, s=sc, pivot=(0.12, 0, 1.06))
    # 꼬리: 뒤로 말려 올라가 화살촉 끝
    tp = spline([(-0.12, 0, 0.52), (-0.42, 0, 0.36), (-0.7, 0, 0.42), (-0.82, 0, 0.66), (-0.72, 0, 0.84)], 4)
    tube3(tp, [0.06 - 0.045 * i / (len(tp) - 1) for i in range(len(tp))], skin2, n=5)
    e = tp[-1]
    prism([(e.x - 0.02, e.z - 0.02), (e.x + 0.1, e.z + 0.02), (e.x + 0.02, e.z + 0.22), (e.x - 0.12, e.z + 0.06)],
          0.04, skin, bevel=0.006)
    # 다리 (짐승 다리, 쪼그림)
    for y, mat, P in ((0.16, skin2, [(-0.02, 0.5), (0.2, 0.36), (-0.1, 0.13), (0.06, 0.0)]),
                      (-0.16, skin, [(0.0, 0.52), (0.3, 0.42), (0.06, 0.13), (0.24, 0.0)])):
        rs = [0.11, 0.065, 0.04, 0.03]
        for (a, ra), (b, rb) in zip(zip(P, rs), zip(P[1:], rs[1:])):
            limb((a[0], y, a[1]), (b[0], y, b[1]), ra, rb, mat, n=5)
        fx, fz = P[-1]
        for k in (-1, 0, 1):
            horn((fx, y + k * 0.04, fz + 0.02), (fx + 0.12, y + k * 0.05, fz - 0.02), 0.02, bone, n=4, segs=2)
    # 먼 팔 (아래로, 발톱)
    limb((0.22, 0.22, 1.02), (0.12, 0.28, 0.78), 0.065, 0.045, skin2, n=5)
    limb((0.12, 0.28, 0.78), (0.32, 0.28, 0.62), 0.045, 0.03, skin2, n=5)
    for k in (-1, 0, 1):
        horn((0.32, 0.28 + k * 0.03, 0.62), (0.4, 0.28 + k * 0.04, 0.52), 0.016, bone, n=4, segs=2)
    # 가까운 팔: 앞으로 내밀어 유황불 공을 받침
    limb((0.24, -0.24, 1.02), (0.4, -0.3, 0.78), 0.07, 0.05, skin, n=5)
    limb((0.4, -0.3, 0.78), (0.78, -0.3, 0.7), 0.05, 0.035, skin, n=5)
    fc = Vector((0.98, -0.3, 0.74))
    for k in (-1, 0, 1):
        horn((0.78, -0.3 + k * 0.03, 0.7), (0.86 + 0.02 * k, -0.3 + k * 0.05, 0.7 + 0.07), 0.02, bone, n=4, segs=2)
    # 불 공: 바깥 불꽃 혀 + 밝은 속
    rnd = random.Random(3)
    for i in range(7):
        a = math.radians(40 + i * 24 + rnd.uniform(-6, 6))
        flame((fc.x + math.cos(a) * 0.05, fc.z + math.sin(a) * 0.05), a + 0.3, 0.2 + rnd.uniform(0, 0.12), 0.12,
              fire, y=fc.y - 0.02, depth=0.06)
    chunk(tuple(fc), (0.22, 0.2, 0.22), fire, rot=(20, 35, 10))
    chunk(tuple(fc + Vector((0, -0.08, 0.01))), (0.13, 0.1, 0.13), core, rot=(0, 20, 0))


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _xf_new(before, loc=(0, 0, 0), ry=0.0, rz=0.0, rx=0.0, s=1.0, pivot=(0, 0, 0)):
    from mathutils import Matrix
    pv = Vector(pivot)
    M = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
         @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X')
         @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-pv))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


# ===================================================================== 소환: 지옥 사냥개
def arm_su_wolf():
    spot('teal')
    fur = toon('fur', '#80848c')
    fur2 = toon('fur2', '#60646c')
    bone = toon('bone', '#ddd3bb')
    iron = toon('iron', '#6a6258')
    hole = ink()
    fire = glow('ghost', None)
    core = glow('ghostc', None, core=True)
    # 어깨 · 가슴: 큰 각진 덩어리 (앞이 무겁게)
    hull(sym([(0.08, 0.17, 0.66), (0.2, 0.2, 1.02), (0.46, 0.2, 1.06), (0.62, 0.15, 0.9), (0.6, 0.15, 0.6),
              (0.36, 0.17, 0.48), (0.14, 0.14, 0.52)]), fur)
    # 허리 (말라 들어감) · 엉덩이
    hull(sym([(-0.5, 0.13, 0.62), (-0.46, 0.13, 0.9), (0.12, 0.15, 0.98), (0.14, 0.13, 0.6), (-0.2, 0.1, 0.62)]),
         fur)
    hull(sym([(-0.78, 0.14, 0.66), (-0.74, 0.15, 0.94), (-0.46, 0.16, 0.96), (-0.38, 0.14, 0.64),
              (-0.62, 0.14, 0.56)]), fur)
    # 목 · 머리 (낮게 앞으로, 쩍 벌린 턱)
    hull(sym([(0.46, 0.13, 0.98), (0.62, 0.12, 1.02), (0.74, 0.1, 0.86), (0.56, 0.12, 0.72)]), fur)
    hull(sym([(0.62, 0.12, 1.04), (0.8, 0.12, 1.06), (0.9, 0.09, 0.98), (1.2, 0.05, 0.9), (1.22, 0.04, 0.84),
              (0.96, 0.08, 0.83), (0.68, 0.11, 0.86)]), fur)
    ball_like = chunk((1.22, 0, 0.885), (0.07, 0.1, 0.07), hole)
    # 아래턱
    hull(sym([(0.7, 0.09, 0.84), (0.78, 0.08, 0.78), (1.1, 0.04, 0.6), (1.06, 0.035, 0.56), (0.74, 0.07, 0.72)]),
         fur2)
    # 입 속 검정
    hull(sym([(0.78, 0.07, 0.83), (1.16, 0.035, 0.82), (1.06, 0.03, 0.62), (0.8, 0.06, 0.76)]), hole)
    # 송곳니 (굵게 넷)
    for y in (-0.05, 0.05):
        prism([(1.06, 0.84), (1.1, 0.84), (1.085, 0.73)], 0.03, bone, y=y, bevel=0)
        prism([(0.92, 0.835), (0.955, 0.835), (0.94, 0.75)], 0.03, bone, y=y, bevel=0)
        prism([(1.0, 0.64), (1.035, 0.64), (1.025, 0.72)], 0.03, bone, y=y, bevel=0)
    # 눈: 유령빛 찢어진 눈 (그늘 속)
    for y in (-0.105, 0.105):
        prism([(0.78, 0.98), (0.92, 0.95), (0.9, 0.925), (0.8, 0.95)], 0.03, core, y=y, bevel=0)
    # 귀: 뒤로 젖힌 가시
    for y in (-0.08, 0.08):
        slab([(0.66, 1.0), (0.76, 1.04), (0.52, 1.24), (0.46, 1.22)], 0.04, fur2, y=y, inset=0.2)
    # 쇠 목줄 + 가시
    limb((0.5, 0, 0.82), (0.62, 0, 1.06), 0.165, 0.15, iron, n=6)
    for k, (x, z) in enumerate(((0.47, 0.84), (0.52, 0.95), (0.57, 1.06))):
        prism([(x, z - 0.03), (x, z + 0.03), (x - 0.12, z + 0.01)], 0.04, bone, y=-0.17, bevel=0)
    # 다리 (각진 짐승 다리)
    def leg(P, rs, y, mat):
        for (a, ra), (b, rb) in zip(zip(P, rs), zip(P[1:], rs[1:])):
            limb((a[0], y, a[1]), (b[0], y, b[1]), ra, rb, mat, n=5)
        fx, fz = P[-1]
        hull([(fx - 0.04, y - 0.05, fz - 0.03), (fx - 0.04, y + 0.05, fz - 0.03), (fx + 0.12, y - 0.05, fz - 0.03),
              (fx + 0.12, y + 0.05, fz - 0.03), (fx, y - 0.04, fz + 0.06), (fx, y + 0.04, fz + 0.06)], mat)
        for k in (-1, 0, 1):
            horn((fx + 0.1, y + k * 0.03, fz - 0.01), (fx + 0.18, y + k * 0.035, fz - 0.04), 0.016, bone, n=4, segs=2)
    leg([(0.34, 0.6), (0.24, 0.32), (0.1, 0.05)], [0.1, 0.05, 0.04], 0.15, fur2)
    leg([(-0.58, 0.72), (-0.42, 0.42), (-0.62, 0.2), (-0.52, 0.04)], [0.13, 0.06, 0.04, 0.035], 0.15, fur2)
    leg([(0.46, 0.66), (0.72, 0.42), (0.96, 0.18)], [0.11, 0.055, 0.04], -0.16, fur)
    leg([(-0.6, 0.74), (-0.32, 0.44), (-0.74, 0.22), (-0.94, 0.06)], [0.14, 0.065, 0.045, 0.035], -0.16, fur)
    # 꼬리: 뒤로 뻗고 끝이 유령불
    tp = spline([(-0.74, 0, 0.88), (-0.96, 0, 0.98), (-1.12, 0, 1.12)], 3)
    tube3(tp, [0.06, 0.055, 0.05, 0.045, 0.04, 0.035, 0.03][:len(tp)], fur2, n=5)
    # 유령불 갈기: 머리 뒤 -> 등 -> 꼬리 (뒤로 쓸림)
    rnd = random.Random(11)
    spine = [(0.66, 1.06), (0.52, 1.08), (0.36, 1.08), (0.18, 1.04), (0.0, 0.98), (-0.2, 0.94), (-0.42, 0.93),
             (-0.62, 0.95), (-0.8, 0.95)]
    for i, (x, z) in enumerate(spine):
        big = 1.0 - i / len(spine) * 0.55
        L = (0.36 + rnd.uniform(-0.04, 0.08)) * big
        a = math.radians(150 + rnd.uniform(-10, 10) - i * 2)
        for y, m, s in ((0.06, fire, 1.0), (-0.07, fire, 0.85)):
            flame((x, z - 0.02), a, L * s, 0.16 * big, m, y=y, depth=0.04, curl=0.3)
        flame((x + 0.02, z), a + 0.05, L * 0.55, 0.08 * big, core, y=-0.1, depth=0.03, curl=0.3)
    for k in range(4):
        a = math.radians(150 + k * 12)
        flame((-1.1, 1.1), a, 0.3 - k * 0.04, 0.12, fire, y=0.0, depth=0.05, curl=0.35)
    flame((-1.1, 1.1), math.radians(160), 0.18, 0.07, core, y=-0.05, depth=0.03, curl=0.35)



# ===================================================================== c11 4차: 하드 섀도에 딱 맞는 무기 넷
# 생물은 매끈한 몸 (soft -> Subdivision, 매끈 음영): 각진 면이 아니라 '설계한 검은 덩어리' 가 형태를 그림.
# 카드 컷 / 판 컷 (C11_CUT=board) 은 모델이 같고 후처리만 다름 (style_noir_post).
import os
from weapons_a import ball

BOARD = os.environ.get('C11_CUT') == 'board'


def _tube(pts, rs, mat, n=10):
    return tube3(pts, rs, mat, n=n)


def _taper(n, r0, r1, p=1.0):
    return [r0 + (r1 - r0) * (i / (n - 1)) ** p for i in range(n)]


# ------------------------------------------------------------------ 소환수: 비틀대는 시체
def arm_su_zombie():
    spot('teal')
    light((-0.92, 0.38, 0.05))          # 왼쪽 (등 쪽) 에서만: 얼굴 · 가슴 · 앞으로 뻗은 팔 앞면은 검정
    skin = soft('zskin', '#8d9a84', cut=0.5)
    skin2 = soft('zskin2', '#6e7a68', cut=0.5)
    shirt = soft('zshirt', '#8a7f6b', cut=0.46)
    pants = soft('zpants', '#575463', cut=0.5)
    bone = toon('zbone', '#d9cfb4', cut=0)
    hole = ink()
    eye = glow('zeye', None, core=True)
    # 몸통: 앞으로 굽은 등 (단면 위로 갈수록 앞으로)
    loft([((-0.02, 0, 0.9), 0.17, 0.2), ((0.02, 0, 1.04), 0.16, 0.19), ((0.09, 0, 1.2), 0.15, 0.2),
          ((0.17, 0, 1.35), 0.17, 0.25), ((0.25, 0, 1.48), 0.19, 0.27), ((0.31, 0, 1.58), 0.16, 0.23),
          ((0.35, 0, 1.63), 0.08, 0.1)], shirt, n=12, axis='Z', smooth=True)
    # 셔츠 넝마 (허리 뒤 · 옆으로 늘어짐)
    for k, (x, z, L) in enumerate(((-0.16, 0.98, 0.3), (-0.08, 0.92, 0.22), (0.1, 0.95, 0.26))):
        slab([(x - 0.06, z + 0.06), (x + 0.07, z + 0.06), (x + 0.03, z - L * 0.6), (x + 0.0, z - L * 0.4),
              (x - 0.03, z - L)], 0.04, shirt, y=-0.12 + k * 0.1, inset=0.25)
    # 드러난 갈비 (등 쪽 찢어진 틈, 빛 받는 쪽)
    for k in range(3):
        z = 1.2 + k * 0.08
        _tube([(-0.02 + k * 0.03, -0.12, z), (-0.07 + k * 0.03, -0.02, z + 0.02), (-0.04 + k * 0.03, 0.1, z)],
              [0.018, 0.02, 0.016], bone, n=6)
    # 목 · 머리 (앞으로 쑥, 턱이 빠짐)
    _tube([(0.32, 0, 1.58), (0.4, 0, 1.64), (0.47, 0, 1.67)], [0.065, 0.06, 0.06], skin2)
    hp = [(0.4, 0, 1.73), (0.47, 0, 1.76), (0.55, 0, 1.74), (0.61, 0, 1.68)]
    _tube(hp, [0.08, 0.115, 0.105, 0.06], skin)
    # 눈썹 뼈 (무겁게 튀어나옴) + 눈 (빛나는 구멍)
    _tube([(0.56, -0.09, 1.735), (0.6, 0, 1.72), (0.56, 0.09, 1.735)], [0.028, 0.034, 0.028], skin)
    for y in (-0.055, 0.055):
        ball((0.6, y, 1.695), 0.028, hole, n=8, rings=5)
        ball((0.62, y * 1.05, 1.695), 0.016, eye, n=8, rings=5)
    # 빠진 아래턱 + 벌린 입 (검정) + 이
    _tube([(0.47, 0, 1.62), (0.55, 0, 1.56), (0.62, 0, 1.53)], [0.055, 0.045, 0.035], skin2)
    hull(sym([(0.5, 0.05, 1.64), (0.62, 0.035, 1.65), (0.61, 0.03, 1.56), (0.5, 0.04, 1.6)]), hole)
    for k in range(4):
        x = 0.53 + k * 0.025
        prism([(x, 1.655), (x + 0.016, 1.655), (x + 0.008, 1.62)], 0.11, bone, bevel=0)
    # 팔: 앞으로 뻗어 축 늘어진 손 (가까운 팔 · 먼 팔)
    def arm(y, sh, el, wr, sleeve=True):
        _tube([sh, el, wr], [0.075, 0.055, 0.042], skin)
        if sleeve:
            # 찢어진 소매
            _tube([sh, tuple((Vector(sh) * 0.45 + Vector(el) * 0.55))], [0.095, 0.085], shirt)
        w = Vector(wr)
        ball(tuple(w + Vector((0.04, 0, -0.02))), 0.06, skin, n=10, rings=6)
        for k in range(4):
            dy = (k - 1.5) * 0.028
            p0 = w + Vector((0.07, dy, -0.03))
            horn(tuple(p0), tuple(p0 + Vector((0.11, dy * 0.4, -0.13 - 0.02 * (k % 2)))), 0.02, skin2,
                 bend=(0.05, 0, 0.03), n=6, segs=5)
    arm(0.24, (0.28, 0.24, 1.53), (0.56, 0.28, 1.5), (0.86, 0.26, 1.52))
    arm(-0.24, (0.3, -0.24, 1.52), (0.6, -0.28, 1.43), (0.92, -0.26, 1.42))
    # 다리: 앞 다리 굽혀 디딤, 뒷다리는 질질 끌림 (발끝이 땅을 긁음)
    _tube([(-0.02, 0.12, 0.93), (-0.2, 0.13, 0.52), (-0.42, 0.13, 0.16)], [0.11, 0.08, 0.06], pants)
    _tube([(-0.42, 0.13, 0.16), (-0.5, 0.13, 0.06), (-0.56, 0.13, 0.01)], [0.055, 0.05, 0.035], skin2)
    _tube([(0.02, -0.12, 0.93), (0.24, -0.13, 0.55), (0.2, -0.13, 0.1)], [0.115, 0.085, 0.065], pants)
    # 바짓단 넝마 + 정강이
    slab([(0.13, 0.36), (0.3, 0.38), (0.27, 0.2), (0.24, 0.27), (0.21, 0.17), (0.17, 0.26), (0.13, 0.22)],
         0.05, pants, y=-0.2, inset=0.2)
    _tube([(0.2, -0.13, 0.12), (0.28, -0.13, 0.03), (0.4, -0.13, 0.02)], [0.06, 0.055, 0.045], skin2)


# ------------------------------------------------------------------ 음파: 재즈 색소폰
def arm_s_sax():
    spot('red')
    light((-0.95, 0.25, 0.15))          # 왼쪽 옆에서 한 줄기: 관의 왼쪽 가장자리만 금빛 띠
    brass = soft('xbrass', '#8a6a24', light='#f4cf63', dark=0.5, lit=0.8, cut=0.0)
    keyc = toon('xkey', '#d8cfb6', dark=0.45, lit=0.82, cut=0)
    hole = ink()
    smoke = toon('xsmoke', '#7d7c82', ao=False, cut=0, dark=0.02, lit=0.55)
    red = glow('xred', None)
    redc = glow('xredc', None, core=True)
    b0 = _snap()
    # 관: 목 (마우스피스) -> 몸통 -> 아래 U -> 나팔
    neck = spline([(0.36, 0, 2.0), (0.24, 0, 2.1), (0.1, 0, 2.08), (0.02, 0, 1.92)], 4)
    _tube(neck, _taper(len(neck), 0.03, 0.055), brass, n=10)
    body = spline([(0.02, 0, 1.92), (-0.02, 0, 1.4), (-0.04, 0, 0.8), (-0.02, 0, 0.42), (0.08, 0, 0.22),
                   (0.26, 0, 0.2), (0.36, 0, 0.34), (0.42, 0, 0.6), (0.46, 0, 0.8)], 5)
    _tube(body, _taper(len(body), 0.06, 0.19, 1.6), brass, n=14)
    # 나팔: 벌어진 입 + 테 + 안 (검정)
    bell = [(0.46, 0, 0.8), (0.48, 0, 0.9), (0.5, 0, 0.98), (0.51, 0, 1.03)]
    _tube(bell, [0.19, 0.23, 0.3, 0.34], brass, n=16)
    torus(0.34, 0.03, (0.51, 0, 1.03), mat=brass, n=24, m=6)
    cyl(0.31, 0.02, (0.51, 0, 1.035), mat=hole, n=20)
    # 마우스피스 (검정) + 리거처
    _tube([(0.36, 0, 2.0), (0.42, 0, 1.97), (0.47, 0, 1.92)], [0.032, 0.03, 0.02], hole, n=8)
    torus(0.034, 0.01, (0.37, 0, 1.995), rot=(0, 70, 0), mat=keyc, n=10, m=4)
    # 키 (진주 단추) · 키 막대
    for k in range(7):
        z = 1.72 - k * 0.17
        x = -0.01 - 0.02 * (k / 6)
        cyl(0.045, 0.03, (x - 0.02, -0.09, z), axis='Y', mat=keyc, n=12)
        cyl(0.03, 0.035, (x - 0.02, -0.105, z), axis='Y', mat=brass, n=10)
    limb((-0.12, -0.07, 1.8), (-0.13, -0.07, 0.6), 0.012, 0.012, keyc, n=5)
    for k in range(3):
        z = 0.55 + k * 0.14
        cyl(0.06, 0.03, (0.2 + k * 0.02, -0.16, z - 0.15), axis='Y', mat=keyc, n=12)
    # 기대 선 기울기
    _xf_new(b0, ry=-12, pivot=(0.2, 0, 0.2))
    # 연기 한 가닥 (나팔에서 말려 올라감)
    sm = spline([(0.68, 0.05, 1.1), (0.84, 0.05, 1.32), (0.72, 0.05, 1.56), (0.9, 0.05, 1.8), (0.82, 0.05, 2.05),
                 (0.96, 0.05, 2.25)], 4)
    # 납작한 띠 (코믹 식 평평한 연기 한 줄, 굵기가 바뀌며 말림)
    m = len(sm)
    left, right = [], []
    for i, p in enumerate(sm):
        t = (sm[min(i + 1, m - 1)] - sm[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.z, 0, t.x))
        w = 0.06 * math.sin(math.pi * (i + 0.6) / (m + 0.4)) * (1.0 + 0.6 * math.sin(i * 0.9)) + 0.01
        left.append((p.x + nrm.x * w, p.z + nrm.z * w)); right.append((p.x - nrm.x * w, p.z - nrm.z * w))
    for i in range(m - 1):
        prism([left[i], left[i + 1], right[i + 1], right[i]], 0.02, smoke, y=0.05, bevel=0)
    # 빨간 소리 선 (나팔 위 오른쪽으로 퍼지는 호 셋)
    cx, cz = 0.72, 1.18
    for j, rr in enumerate((0.3, 0.48, 0.66)):
        pts = [(cx + rr * math.cos(math.radians(a)), -0.1, cz + rr * math.sin(math.radians(a)))
               for a in range(-35, 50, 8)]
        m = len(pts)
        _tube(pts, [0.03 * (0.4 + 0.6 * math.sin(math.pi * (i + 0.5) / m)) for i in range(m)],
              redc if j == 0 else red, n=6)
    if not BOARD:
        # 음표 하나 (빨강)
        ball((1.3, -0.1, 1.55), 0.06, red, n=10, rings=6)
        limb((1.35, -0.1, 1.56), (1.36, -0.1, 1.82), 0.014, 0.014, red, n=5)
        prism([(1.36, 1.82), (1.46, 1.74), (1.46, 1.7), (1.36, 1.77)], 0.03, red, y=-0.1, bevel=0)


# ------------------------------------------------------------------ 총: 리볼버 (실린더 열림)
def arm_revolver():
    spot('red')
    light((-0.35, 0.9, -0.25))          # 위 뒤에서: 윗등만 한 줄 빛, 나머지는 통짜 검정
    steel = toon('rsteel', '#5f6670', dark=0.5, lit=0.8, cut=0)
    steel2 = toon('rsteel2', '#4a5059', dark=0.5, lit=0.8, cut=0)
    brass = toon('rbrass', '#a3803a', dark=0.45, lit=0.8, cut=0)
    grip = toon('rgrip', '#5a3426', dark=0.5, lit=0.82, cut=0)
    hole = ink()
    fire = glow('rfire', None)
    core = glow('rcore', None, core=True)
    zc = 0.55
    # 긴 총열 (둥근 관) + 아래 꽂을대 관 + 가늠쇠
    cyl(0.07, 1.36, (1.0, 0, zc + 0.03), axis='X', mat=steel, n=14)
    cyl(0.045, 0.9, (0.8, 0, zc - 0.09), axis='X', mat=steel2, n=10)
    box((0.08, 0.025, 0.06), (1.62, 0, zc + 0.12), mat=steel2, bevel=0.005)
    box((0.06, 0.16, 0.18), (0.36, 0, zc - 0.01), mat=steel2, bevel=0.01)
    # 몸통 (프레임) — 실린더 자리 비어 있음 (창)
    prism([(-0.36, zc + 0.12), (0.36, zc + 0.12), (0.36, zc - 0.18), (0.18, zc - 0.22), (-0.04, zc - 0.2),
           (-0.36, zc - 0.08)], 0.16, steel, bevel=0.03)
    box((0.42, 0.18, 0.18), (0.1, 0, zc - 0.02), mat=hole, bevel=0)
    # 공이치기 (뒤로 젖힌 갈퀴)
    prism([(-0.3, zc + 0.08), (-0.2, zc + 0.1), (-0.28, zc + 0.19), (-0.42, zc + 0.23), (-0.4, zc + 0.16)],
          0.07, steel2, bevel=0.01)
    # 방아쇠울 · 방아쇠
    torus(0.11, 0.02, (0.04, 0, zc - 0.28), rot=(90, 0, 0), mat=steel, n=14, m=5, sq=1.25)
    prism([(0.02, zc - 0.2), (0.07, zc - 0.2), (0.03, zc - 0.33), (-0.02, zc - 0.36)], 0.04, steel2, bevel=0.005)
    # 손잡이 (나무, 아래 뒤로 휨) + 바닥 쇠
    prism([(-0.1, zc - 0.14), (-0.36, zc - 0.06), (-0.52, zc - 0.36), (-0.6, zc - 0.66), (-0.5, zc - 0.74),
           (-0.3, zc - 0.66), (-0.18, zc - 0.42)], 0.2, grip, bevel=0.04)
    for k in range(5):
        # 손잡이 홈 (검은 사선)
        t = 0.2 + k * 0.13
        x, z = -0.2 - 0.3 * t, zc - 0.2 - 0.48 * t
        box((0.015, 0.21, 0.16), (x, 0, z), rot=(0, 55, 0), mat=hole, bevel=0)
    # 열린 실린더: 크레인으로 카메라 쪽으로 빠져나옴, 앞면 약실 여섯 (탄 둘 남음)
    cy_c = Vector((0.16, -0.34, zc - 0.27))
    limb((0.33, -0.02, zc - 0.12), tuple(cy_c + Vector((0.2, 0, 0))), 0.03, 0.03, steel2, n=6)
    cylm = toon('rcyl', '#7a818c', dark=0.22, lit=0.7, cut=0)
    cyl(0.17, 0.36, tuple(cy_c), axis='X', mat=cylm, n=6, rot=(30, 0, 0), smooth=False, bevel=0.02)
    for i in range(6):
        a = math.radians(60 * i + 30)
        p = cy_c + Vector((0.18, math.cos(a) * 0.1, math.sin(a) * 0.1))
        if i in (1, 4):
            cyl(0.05, 0.05, tuple(p + Vector((0.01, 0, 0))), axis='X', mat=brass, n=10)
            cyl(0.015, 0.035, tuple(p + Vector((0.005, 0, 0))), axis='X', mat=steel2, n=6)
        else:
            cyl(0.04, 0.03, tuple(p), axis='X', mat=hole, n=10)
    cyl(0.03, 0.08, tuple(cy_c + Vector((0.2, 0, 0))), axis='X', mat=steel2, n=6)
    # 총구 불 (별 모양 불꽃 혀 + 밝은 속)
    fx, fz = 1.72, zc + 0.03
    for i, (ang, L) in enumerate(((0, 0.5), (35, 0.28), (-35, 0.28), (75, 0.18), (-75, 0.18), (15, 0.36),
                                   (-15, 0.36))):
        a = math.radians(ang)
        flame((fx, fz), a, L, 0.09 if i else 0.13, fire, y=-0.02, depth=0.05, curl=0.12 * (1 if i % 2 else -1))
    chunk((fx + 0.05, -0.04, fz), (0.14, 0.1, 0.14), core, rot=(0, 45, 0))

WEAPONS = {
    'arm_g_magnum': (arm_g_magnum, (8, 18), NAVY),
    'arm_sl_imp': (arm_sl_imp, (6, 24), NAVY),
    'arm_su_wolf': (arm_su_wolf, (6, 20), NAVY),
    # c11 4차 (판 컷은 긴 총만 앞을 들어 받침 원을 채움)
    'arm_su_zombie': (arm_su_zombie, (6, 26), NAVY),
    'arm_s_sax': (arm_s_sax, (8, 22), NAVY),
    'arm_revolver': (arm_revolver, (10, 32), NAVY, 22 if BOARD else 0),
}
