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


# ===================================================================== c11 5차 (12-05): 나머지 누아르 무기 열하나
# 4차와 같은 규칙: 각진 큰 덩어리 + 설계한 검은 그늘, 그림마다 별색 하나. 판 컷 (BOARD) 은 대상만 (잔 효과 덜어 냄).
from rig import rock
from mathutils import Matrix


def _rotY(deg):
    return Matrix.Rotation(math.radians(deg), 3, 'Y')


def _glint(c, R, mat, y=-0.05, n=4, rot=0.0, thin=0.05):
    """반짝 (가는 가시 n 개, XZ)."""
    for k in range(n):
        a = rot + 2 * math.pi * k / n
        L = R if k % 2 == 0 else R * 0.55
        prism([(c[0] + math.cos(a + math.pi / 2) * thin, c[1] + math.sin(a + math.pi / 2) * thin),
               (c[0] + math.cos(a) * L, c[1] + math.sin(a) * L),
               (c[0] - math.cos(a + math.pi / 2) * thin, c[1] - math.sin(a + math.pi / 2) * thin)],
              0.02, mat, y=y, bevel=0)


# ------------------------------------------------------------------ 총: 더블배럴 (꺾어 연 사냥총)
def arm_double():
    spot('sulphur')
    steel = toon('dsteel', '#5a5f66', dark=0.48, lit=0.8)
    steel2 = toon('dsteel2', '#41454c', dark=0.48, lit=0.8)
    wood = toon('dwood', '#6e3f22', dark=0.45, lit=0.8)
    brass = toon('dbrass', '#a3803a', dark=0.45, lit=0.8, cut=0)
    hull_m = toon('dhull', '#7a2a20', dark=0.45, lit=0.8, cut=0)
    hole = ink()
    fire = glow('dfire', None)
    core = glow('dcore', None, core=True)
    zc = 0.5
    # 몸통 (기관부) · 공이치기 둘 (밖으로 젖힌 귀)
    prism([(-0.22, zc + 0.08), (0.26, zc + 0.08), (0.26, zc - 0.17), (0.02, zc - 0.2), (-0.22, zc - 0.14)], 0.22,
          steel, bevel=0.02)
    for y in (-0.06, 0.06):
        prism([(-0.16, zc + 0.06), (-0.06, zc + 0.06), (-0.12, zc + 0.16), (-0.28, zc + 0.22), (-0.25, zc + 0.14)],
              0.05, steel2, y=y, bevel=0.006)
    # 개머리 (권총 손잡이형) + 먹 개머리판
    prism([(-0.2, zc + 0.06), (-0.46, zc - 0.0), (-1.22, zc - 0.13), (-1.26, zc - 0.16), (-1.26, zc - 0.52),
           (-1.18, zc - 0.55), (-0.62, zc - 0.36), (-0.44, zc - 0.42), (-0.34, zc - 0.34), (-0.22, zc - 0.17)],
          0.18, wood, bevel=0.03)
    box((0.06, 0.19, 0.42), (-1.29, 0, zc - 0.34), rot=(0, -8, 0), mat=hole, bevel=0.01)
    # 방아쇠울 · 방아쇠 둘
    prism([(0.1, zc - 0.18), (0.14, zc - 0.18), (0.1, zc - 0.32), (-0.04, zc - 0.38), (-0.2, zc - 0.32),
           (-0.2, zc - 0.28), (-0.04, zc - 0.33), (0.06, zc - 0.29)], 0.05, steel2, bevel=0.005)
    for x in (0.02, -0.08):
        prism([(x, zc - 0.18), (x + 0.04, zc - 0.18), (x + 0.0, zc - 0.29), (x - 0.03, zc - 0.29)], 0.04, steel,
              bevel=0)
    # 총열 둘 + 아래 나무 덮개: 경첩에서 아래로 꺾임
    b0 = _snap()
    L = 1.55
    for y in (-0.075, 0.075):
        cyl(0.075, L, (0.27 + L / 2, y, zc), axis='X', mat=steel, n=10)
        cyl(0.05, 0.03, (0.27 + L + 0.005, y, zc), axis='X', mat=core, n=10)
        cyl(0.07, 0.05, (0.23, y, zc), axis='X', mat=brass, n=10)          # 약실 쪽 탄 테
    box((L * 0.98, 0.04, 0.05), (0.27 + L / 2, 0, zc + 0.085), mat=steel2, bevel=0.01)      # 위 리브
    prism([(0.3, zc - 0.05), (0.95, zc - 0.05), (0.95, zc - 0.15), (0.85, zc - 0.2), (0.36, zc - 0.2)], 0.17,
          wood, bevel=0.025)
    piv = Vector((0.26, 0, zc - 0.14))
    _xf_new(b0, ry=24, pivot=tuple(piv), loc=tuple(piv))
    if BOARD:
        return
    # 튀어나간 탄피 둘 (뒤 위로, 빙글)
    for (x, z, a) in ((-0.05, zc + 0.62, 35), (-0.42, zc + 0.86, -50)):
        b1 = _snap()
        cyl(0.07, 0.3, (0, 0, 0), axis='X', mat=hull_m, n=10)
        cyl(0.075, 0.08, (-0.15, 0, 0), axis='X', mat=brass, n=10)
        _xf_new(b1, loc=(x, -0.1, z), ry=a)
    # 총구에서 피어오르는 유황 연기 혀 셋
    m = piv + _rotY(24) @ (Vector((0.27 + L + 0.01, 0, zc)) - piv)
    for i, (ang, LL) in enumerate(((60, 0.34), (80, 0.46), (100, 0.3))):
        flame((m.x + 0.02 * i, m.z + 0.04), math.radians(ang), LL, 0.08, fire, y=-0.12, depth=0.03, curl=0.35)


# ------------------------------------------------------------------ 총: 저격총 (조준경 + 렌즈 반짝)
def arm_sniper():
    spot('teal')
    light((-0.5, 0.85, 0.1))
    olive = toon('snolive', '#59603f', dark=0.5, lit=0.82)
    steel = toon('snsteel', '#4d525a', dark=0.5, lit=0.82)
    steel2 = toon('snsteel2', '#3a3e45', dark=0.5, lit=0.82, cut=0)
    hole = ink()
    lens = glow('snlens', None)
    lensc = glow('snlensc', None, core=True)
    zc = 0.5
    # 개머리 (엄지 구멍 · 뺨 받침) — 올리브
    prism([(-1.35, zc - 0.02), (-0.95, zc + 0.04), (-0.55, zc + 0.04), (-0.4, zc + 0.0), (0.7, zc + 0.0),
           (0.7, zc - 0.13), (0.05, zc - 0.13), (-0.12, zc - 0.42), (-0.3, zc - 0.42), (-0.36, zc - 0.2),
           (-0.6, zc - 0.2), (-0.95, zc - 0.3), (-1.35, zc - 0.44)], 0.15, olive, bevel=0.025)
    prism([(-0.5, zc - 0.2), (-0.36, zc - 0.2), (-0.3, zc - 0.32), (-0.45, zc - 0.32)], 0.16, hole, bevel=0)
    box((0.05, 0.16, 0.48), (-1.37, 0, zc - 0.2), mat=hole, bevel=0.01)
    # 기관부 · 노리쇠 손잡이 (카메라 쪽) · 탄창
    cyl(0.075, 0.75, (0.15, 0, zc + 0.07), axis='X', mat=steel, n=8, smooth=False)
    limb((0.0, -0.06, zc + 0.08), (-0.04, -0.22, zc - 0.02), 0.018, 0.018, steel2, n=5)
    ball((-0.04, -0.24, zc - 0.04), 0.04, steel2, n=8, rings=5)
    box((0.2, 0.1, 0.2), (0.22, 0, zc - 0.2), mat=steel2, bevel=0.01)
    # 총열 (길게) + 소염기
    cyl(0.04, 1.5, (1.25, 0, zc + 0.07), axis='X', mat=steel, n=8, smooth=False)
    box((0.18, 0.11, 0.1), (2.05, 0, zc + 0.07), mat=steel2, bevel=0.01)
    for x in (2.0, 2.08):
        box((0.025, 0.12, 0.06), (x, 0, zc + 0.07), mat=hole, bevel=0)
    # 양각대 (앞으로 반쯤 편)
    for y in (-0.05, 0.05):
        limb((0.62, y, zc - 0.08), (0.95, y * 2.6, zc - 0.5), 0.02, 0.016, steel2, n=5)
    # 조준경: 몸 관 + 앞 큰 대물 + 뒤 대안 + 고리 둘 + 손잡이
    sz = zc + 0.3
    cyl(0.065, 0.8, (0.2, 0, sz), axis='X', mat=steel2, n=10)
    loft([((0.58, 0, sz), 0.065, 0.065), ((0.72, 0, sz), 0.11, 0.11), ((0.86, 0, sz), 0.11, 0.11)], steel, n=10)
    loft([((-0.32, 0, sz), 0.085, 0.085), ((-0.2, 0, sz), 0.065, 0.065)], steel, n=10)
    cyl(0.045, 0.1, (0.2, 0, sz + 0.1), mat=steel, n=8)
    for x in (-0.02, 0.42):
        box((0.06, 0.1, 0.2), (x, 0, sz - 0.12), mat=steel, bevel=0.005)
    cyl(0.09, 0.02, (0.87, 0, sz), axis='X', mat=lens, n=12)
    cyl(0.05, 0.025, (0.875, -0.01, sz + 0.02), axis='X', mat=lensc, n=10)
    # 렌즈 반짝 (별 가시)
    c = (0.9, sz + 0.02)
    _glint(c, 0.36 if not BOARD else 0.22, lensc, y=-0.14, n=4, rot=math.radians(10), thin=0.03)
    if not BOARD:
        _glint(c, 0.2, lensc, y=-0.15, n=4, rot=math.radians(55), thin=0.018)


# ------------------------------------------------------------------ 주문: 블랙홀
def arm_blackhole():
    spot('teal')
    hole = ink()
    ring = glow('bhring', None)
    ringc = glow('bhringc', None, core=True)
    rk = toon('bhrock', '#6a6670', dark=0.45, lit=0.8)
    C = (0, 0, 0.9)
    ball(C, 0.55, hole, n=24, rings=12)
    # 사건의 지평선 테 (카메라를 봄): 가는 밝은 고리
    torus(0.6, 0.03, C, rot=(90, 0, 0), mat=ringc, n=40, m=5)
    # 강착 원반: 비스듬히 누운 고리 띠 (앞쪽은 구 앞을 가로지름)
    for k, (R, r, m) in enumerate(((0.85, 0.07, ringc), (1.04, 0.06, ring), (1.24, 0.045, ring))):
        if BOARD and k == 2:
            continue
        torus(R, r, C, rot=(-14, -16, 0), mat=m, n=48, m=5)       # 거의 옆에서 본 원반 (과녁처럼 안 보이게)
    if BOARD:
        return
    # 빨려 드는 돌 조각 넷 + 꼬리 (원반 바깥에서 안쪽으로 휨)
    rnd = random.Random(7)
    for k, (a, d, s) in enumerate(((20, 1.65, 0.2), (150, 1.55, 0.16), (215, 1.75, 0.13), (320, 1.5, 0.11))):
        q = math.radians(a)
        p = (C[0] + math.cos(q) * d, -0.2, C[2] + math.sin(q) * d * 0.55)
        rock(p, (s, s, s), rk, seed=20 + k, n=12, rot=(rnd.uniform(0, 90), rnd.uniform(0, 90), 0))
        flame((p[0], p[2]), q + math.radians(110), 0.35 + s, 0.07, ring, y=-0.15, depth=0.02, curl=-0.3)


# ------------------------------------------------------------------ 총: 반사 권총 (니켈 자동 권총 + 튕긴 불똥)
def arm_g_ricochet():
    spot('sulphur')
    nickel = toon('rcnickel', '#a3a8b0', dark=0.48, lit=0.78)
    nickel2 = toon('rcnickel2', '#7e838b', dark=0.48, lit=0.78)
    ivory = toon('rcivory', '#cdbf9c', dark=0.45, lit=0.8)
    hole = ink()
    fire = glow('rcfire', None)
    core = glow('rccore', None, core=True)
    zc = 0.55
    # 슬라이드 (각진 상자) + 뒤 톱니 홈 + 배출구 + 가늠자 · 가늠쇠
    box((1.05, 0.14, 0.2), (0.34, 0, zc + 0.06), mat=nickel, bevel=0.02)
    for k in range(5):
        box((0.016, 0.15, 0.15), (-0.1 + k * 0.035, 0, zc + 0.06), mat=hole, bevel=0)
    box((0.22, 0.02, 0.09), (0.3, -0.07, zc + 0.08), mat=hole, bevel=0)
    box((0.05, 0.05, 0.06), (0.8, 0, zc + 0.18), mat=nickel2, bevel=0.005)
    box((0.06, 0.1, 0.05), (-0.12, 0, zc + 0.18), mat=nickel2, bevel=0.005)
    cyl(0.045, 0.04, (0.865, 0, zc + 0.04), axis='X', mat=hole, n=8)
    # 프레임 (아래) · 손잡이 (뒤로 기움) · 상아 손잡이판 · 공이치기
    prism([(-0.18, zc - 0.04), (0.8, zc - 0.04), (0.8, zc - 0.12), (0.3, zc - 0.13), (0.18, zc - 0.2),
           (-0.18, zc - 0.14)], 0.13, nickel2, bevel=0.015)
    prism([(-0.2, zc - 0.05), (0.12, zc - 0.05), (0.02, zc - 0.68), (-0.33, zc - 0.68)], 0.14, nickel2, bevel=0.02)
    prism([(-0.15, zc - 0.12), (0.07, zc - 0.12), (-0.01, zc - 0.6), (-0.27, zc - 0.6)], 0.16, ivory, bevel=0.015)
    cyl(0.025, 0.17, (-0.08, 0, zc - 0.2), axis='Y', mat=nickel, n=6)
    cyl(0.025, 0.17, (-0.17, 0, zc - 0.52), axis='Y', mat=nickel, n=6)
    prism([(-0.17, zc + 0.08), (-0.1, zc + 0.08), (-0.2, zc + 0.2), (-0.29, zc + 0.17)], 0.05, nickel2, bevel=0.005)
    # 방아쇠울 · 방아쇠
    prism([(0.3, zc - 0.12), (0.34, zc - 0.12), (0.3, zc - 0.32), (0.06, zc - 0.33), (0.04, zc - 0.27),
           (0.26, zc - 0.27)], 0.05, nickel2, bevel=0.005)
    prism([(0.17, zc - 0.14), (0.21, zc - 0.14), (0.17, zc - 0.26), (0.14, zc - 0.25)], 0.04, nickel, bevel=0)
    # 총구 불
    fx, fz = 0.9, zc + 0.04
    for i, (ang, LL) in enumerate(((0, 0.36), (30, 0.2), (-30, 0.2), (70, 0.12), (-70, 0.12))):
        flame((fx, fz), math.radians(ang), LL * (0.7 if BOARD else 1.0), 0.08, fire, y=-0.02, depth=0.05,
              curl=0.1 * (1 if i % 2 else -1))
    chunk((fx + 0.04, -0.04, fz), (0.1, 0.08, 0.1), core, rot=(0, 45, 0))
    if BOARD:
        return
    # 튕긴 탄 자국: 벽에 두 번 꺾이는 선 + 꺾인 자리마다 불똥 별
    path = [(1.15, zc + 0.08), (1.6, zc + 0.5), (1.95, zc + 0.02), (2.25, zc + 0.42)]
    for (a, b) in zip(path, path[1:]):
        _tube([(a[0], -0.1, a[1]), (b[0], -0.1, b[1])], [0.012, 0.024], core, n=6)
    for k, p in enumerate(path[1:3]):
        for j in range(6):
            ang = math.radians(j * 60 + 15 + k * 20)
            flame(p, ang, 0.12 + 0.05 * (j % 2), 0.035, fire, y=-0.12, depth=0.02, curl=0.25)
        chunk((p[0], -0.13, p[1]), (0.06, 0.04, 0.06), core, rot=(0, 45, 0))


# ------------------------------------------------------------------ 장판: 검은 탑 (붉은 창 하나)
def arm_t_blacktower():
    spot('red')
    light((-0.85, 0.45, 0.25))
    stone = toon('btstone', '#3e3c46', dark=0.5, lit=0.84, cut=0.5)
    stone2 = toon('btstone2', '#2f2e36', dark=0.5, lit=0.84, cut=0.5)
    hole = ink()
    red = glow('btred', None)
    redc = glow('btredc', None, core=True)
    # 받침 (깨진 바위 단) · 몸 (위로 좁아짐) · 처마 · 첨탑 (뾰족)
    rock((0, 0, 0.12), (1.3, 1.1, 0.3), stone2, seed=4, n=18, flat=0.3)
    chunk((0, 0, 0.42), (0.86, 0.86, 0.34), stone, top=(0.9, 0.9))
    chunk((0, 0, 1.12), (0.64, 0.64, 1.1), stone, top=(0.8, 0.8))
    box((0.76, 0.76, 0.09), (0, 0, 1.71), mat=stone2, bevel=0.01)
    # 처마 이빨 (뾰족 가시, 네 귀퉁이)
    for sx in (-1, 1):
        for sy in (-1, 1):
            hull([(sx * 0.38, sy * 0.38, 1.74), (sx * 0.28, sy * 0.38, 1.74), (sx * 0.38, sy * 0.28, 1.74),
                  (sx * 0.28, sy * 0.28, 1.74), (sx * 0.4, sy * 0.4, 2.1)], stone)
    hull([(-0.3, -0.3, 1.75), (0.3, -0.3, 1.75), (-0.3, 0.3, 1.75), (0.3, 0.3, 1.75), (0.0, 0.0, 3.0)], stone)
    # 버팀벽 (몸 옆 세모 둘)
    for s in (-1, 1):
        prism([(s * 0.32, 0.25), (s * 0.62, 0.25), (s * 0.32, 1.1)], 0.18, stone2, y=0.0, bevel=0.01)
    # 붉은 창 하나 (뾰족 아치): 몸 앞면 위쪽
    zw = 1.32
    hw = 0.32 * (1 - 0.2 * (zw - 0.57) / 1.1) + 0.012
    arch = [(-0.07, zw - 0.18), (0.07, zw - 0.18), (0.07, zw + 0.06), (0.0, zw + 0.17), (-0.07, zw + 0.06)]
    prism([(x * 1.5, zw + (z - zw) * 1.2) for x, z in arch], 0.03, hole, y=-hw + 0.004, bevel=0)
    prism(arch, 0.05, redc, y=-hw - 0.004, bevel=0)
    # 좁은 검은 틈 창 (아래)
    for z in (0.78, 1.0):
        box((0.05, 0.03, 0.12), (0.0, -0.33, z), mat=hole, bevel=0)
    if BOARD:
        return
    # 땅에 붉은 고리 (넓게 모으는 장판) 두 겹
    torus(1.05, 0.025, (0, 0, 0.02), mat=red, n=48, m=4)
    torus(1.3, 0.015, (0, 0, 0.02), mat=red, n=48, m=4)


# ------------------------------------------------------------------ 공중: 지옥불 비 (떨어지는 유황 운석)
def arm_m_hellrain():
    spot('sulphur')
    light((0.5, -0.7, 0.4))
    stone = toon('hrstone', '#4c403a', dark=0.5, lit=0.84)
    fire = glow('hrfire', None)
    core = glow('hrcore', None, core=True)
    rnd = random.Random(5)
    drops = [((0.0, 0.8), 0.5, 1.0)] if BOARD else [((0.2, 0.7), 0.5, 1.0), ((-0.9, 1.6), 0.3, 0.7),
                                                     ((0.95, 1.8), 0.24, 0.55)]
    for k, ((x, z), s, big) in enumerate(drops):
        y = -0.1 * k
        rock((x, y, z), (s, s * 0.9, s * 0.85), stone, seed=30 + k, n=16, rot=(20, 30, 10))
        # 아래쪽 (떨어지는 쪽) 달아오른 갈라짐
        for j in range(3):
            a = math.radians(-60 + j * 25)
            box((s * 0.4, 0.03, 0.02), (x + math.cos(a) * s * 0.2, y - s * 0.42, z + math.sin(a) * s * 0.25),
                rot=(0, -20 - j * 25, 0), mat=core, bevel=0)
        # 꼬리 불: 왼쪽 위로 (아래 오른쪽으로 떨어짐)
        base = (x - s * 0.05, z + s * 0.05)
        n = 6 if big > 0.9 else 4
        for j in range(n):
            ang = math.radians(118 + (j - n / 2) * 7 + rnd.uniform(-3, 3))
            L = (1.0 + rnd.uniform(-0.15, 0.2)) * (1.6 if not BOARD else 1.2) * s
            flame(base, ang, L, s * 0.5, fire, y=y + 0.05, depth=0.05, curl=0.18 * (1 if j % 2 else -1))
        flame(base, math.radians(122), 1.0 * s, s * 0.28, core, y=y - 0.02, depth=0.04, curl=0.15)


# ------------------------------------------------------------------ 공중: 칼날 비 (칼날 단 카드)
def _card(loc, rot, suit, s=1.0, back=False):
    paper = toon('mcpaper', '#d8ceb3', dark=0.45, lit=0.82, cut=0.38)
    backc = toon('mcback', '#5a1e22', dark=0.45, lit=0.8, cut=0.38)
    steel = toon('mcsteel', '#9aa1aa', dark=0.4, lit=0.75, cut=0)
    red = stoon('mcred', '#b3121b', cut=0)
    hole = ink()
    b0 = _snap()
    W, H = 0.5, 0.72
    box((W, 0.025, H), (0, 0, 0), mat=backc if back else paper, bevel=0.012)
    # 칼날: 위 · 오른쪽 가장자리에 쇠 날 (밖으로 얇게 벼림)
    prism([(-W / 2, H / 2), (W / 2, H / 2), (W / 2 + 0.05, H / 2 + 0.05), (-W / 2 + 0.02, H / 2 + 0.06)], 0.012,
          steel, bevel=0)
    prism([(W / 2, H / 2), (W / 2 + 0.05, H / 2 + 0.05), (W / 2 + 0.06, -H / 2 + 0.03), (W / 2, -H / 2)], 0.012,
          steel, bevel=0)
    sy = -0.016
    if back:
        prism([(-0.15, 0.25), (0.15, 0.25), (0.15, -0.25), (-0.15, -0.25)], 0.01, hole, y=sy, bevel=0)
    else:
        if suit == 'spade':
            prism([(0, 0.17), (0.12, 0.0), (0.1, -0.06), (0.03, -0.05), (0.06, -0.15), (-0.06, -0.15),
                   (-0.03, -0.05), (-0.1, -0.06), (-0.12, 0.0)], 0.01, hole, y=sy, bevel=0)
        else:
            prism([(0, 0.18), (0.12, 0), (0, -0.18), (-0.12, 0)], 0.01, red, y=sy, bevel=0)
        for sgn in (-1, 1):
            prism([(sgn * 0.17, sgn * 0.27), (sgn * 0.2, sgn * 0.23), (sgn * 0.17, sgn * 0.19),
                   (sgn * 0.14, sgn * 0.23)], 0.01, red if suit != 'spade' else hole, y=sy, bevel=0)
    _xf_new(b0, loc=loc, rx=rot[0], ry=rot[1], rz=rot[2], s=s)


def arm_m_cards():
    spot('red')
    red = glow('mcslash', None)
    if BOARD:
        _card((0.0, 0, 0.6), (8, -28, -18), 'diamond', s=1.5)
        _card((-0.28, 0.12, 0.72), (-6, -8, 14), 'spade', s=1.3, back=True)
        return
    for (loc, rot, suit, s, back) in (((0.1, 0, 0.6), (8, -30, -18), 'diamond', 1.3, False),
                                      ((-0.75, 0.1, 1.15), (-10, -10, 20), 'spade', 1.0, False),
                                      ((-0.55, 0.15, 0.2), (12, -55, 30), 'diamond', 0.9, True),
                                      ((0.85, 0.12, 1.3), (-15, -70, -35), 'spade', 0.85, False)):
        _card(loc, rot, suit, s, back)
    # 날아가는 궤적: 붉은 가는 베기 선 (카드 뒤로)
    for (x0, z0, x1, z1) in ((-1.6, 1.55, -1.0, 1.25), (-1.3, 0.55, -0.4, 0.7), (-0.4, 1.75, 0.45, 1.45)):
        _tube([(x0, 0.2, z0), (x1, 0.2, z1)], [0.004, 0.022], red, n=6)


# ------------------------------------------------------------------ 장판: 타르 (붙잡는 검은 웅덩이 + 빠지는 손)
def arm_f_tar():
    spot('teal')
    light((-0.6, 0.7, 0.4))
    tar = soft('tartar', '#221e1b', dark=0.6, lit=0.93, cut=0)
    skin = soft('tarskin', '#8b8a86', cut=0.5)
    gl = glow('targl', None, core=True)
    # 웅덩이: 낮고 넓은 덩어리 (가장자리 울퉁불퉁) + 가운데 솟음
    rnd = random.Random(9)
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        r = 1.0 + rnd.uniform(-0.15, 0.15)
        pts += [(math.cos(a) * r * 1.15, math.sin(a) * r * 0.85, 0.0),
                (math.cos(a) * r * 0.95, math.sin(a) * r * 0.7, 0.1)]
    pts += [(0.1, 0, 0.32), (-0.2, 0.1, 0.24), (0.35, -0.1, 0.2)]
    hull(pts, tar)
    # 거품 셋 (반구) · 터진 거품 고리
    for (x, y, r) in ((-0.55, -0.3, 0.14), (0.62, -0.25, 0.1), (-0.15, -0.55, 0.08)):
        ball((x, y, 0.08), r, tar, n=12, rings=6)
    torus(0.12, 0.025, (0.45, -0.5, 0.11), mat=tar, n=14, m=5)
    # 붙잡는 타르 촉수 셋: 웅덩이에서 굵게 솟아 끝이 안으로 말림 (갈고리)
    for (x, y, h, lean, curl, r0) in ((0.05, 0.0, 1.25, 0.25, 1, 0.17), (-0.5, 0.15, 0.85, -0.3, -1, 0.12),
                                      (0.55, 0.1, 0.7, 0.35, 1, 0.1)):
        ctrl = [(x, y, 0.1), (x + lean * 0.25, y, h * 0.45), (x + lean * 0.7, y, h * 0.85),
                (x + lean + curl * 0.22, y, h), (x + lean + curl * 0.3, y - 0.02, h * 0.82)]
        tp = spline(ctrl, 4)
        _tube(tp, _taper(len(tp), r0, r0 * 0.18, 0.8), tar, n=10)
    # 흘러내리는 타르 줄기 (팔에서 아래로)
    for (x, z0, L) in ((0.2, 1.05, 0.3), (-0.62, 0.7, 0.25)):
        _tube([(x, -0.1, z0), (x - 0.01, -0.11, z0 - L * 0.6), (x, -0.11, z0 - L)], [0.035, 0.025, 0.04], tar, n=8)
    # 젖은 반짝 (별색 가는 줄 몇)
    # (판 컷도 반짝 둘은 남김: 후처리가 별색을 화소로 알아내서, 없으면 빨강 테가 됨)
    for i, (x, y, z, w, a) in enumerate(((-0.05, -0.17, 0.55, 0.14, 78), (0.42, -0.62, 0.12, 0.18, 10),
                                         (-0.65, -0.62, 0.1, 0.14, -5))):
        if not BOARD or i < 2:
            box((w, 0.01, 0.018), (x, y, z), rot=(0, -a, 0), mat=gl, bevel=0)


# ------------------------------------------------------------------ 광선: 표적 레이저 (삼각대 조준기 + 붉은 점)
def arm_r_signal():
    spot('red')
    light((-0.7, 0.6, 0.35))
    body = toon('sgbody', '#4f5866', dark=0.5, lit=0.82)
    body2 = toon('sgbody2', '#3a414c', dark=0.5, lit=0.82)
    hole = ink()
    red = glow('sgred', None)
    redc = glow('sgredc', None, core=True)
    # 삼각대
    for (x, y) in ((-0.5, 0.25), (0.35, 0.3), (-0.05, -0.4)):
        limb((0.0, 0.0, 0.78), (x, y, 0.0), 0.035, 0.025, body2, n=5)
    cyl(0.08, 0.16, (0, 0, 0.84), mat=body2, n=8, smooth=False)
    # 조준기 몸 (각진 상자, 앞으로 약간 숙임): 몸 · 위 방열 지느러미 · 앞 갓 · 렌즈
    b0 = _snap()
    chunk((0.0, 0, 0.0), (0.8, 0.34, 0.36), body, top=(0.92, 0.9), bevel=0.02)
    for k in range(5):
        box((0.035, 0.28, 0.08), (-0.25 + k * 0.1, 0, 0.21), mat=body2, bevel=0)
    loft([((0.4, 0, 0.02), 0.13, 0.13), ((0.58, 0, 0.02), 0.15, 0.15)], body2, n=8)
    cyl(0.12, 0.02, (0.59, 0, 0.02), axis='X', mat=hole, n=12)
    cyl(0.07, 0.02, (0.6, 0, 0.02), axis='X', mat=redc, n=12)
    box((0.02, 0.03, 0.2), (-0.41, -0.1, 0.0), mat=hole, bevel=0)
    box((0.2, 0.06, 0.1), (-0.15, -0.19, 0.02), mat=body2, bevel=0.01)          # 옆 상자
    _xf_new(b0, loc=(0.02, 0, 1.08), ry=10)
    tip = Vector((0.02, 0, 1.08)) + _rotY(10) @ Vector((0.6, 0, 0.02))
    if BOARD:
        flame((tip.x, tip.z), math.radians(-10), 0.25, 0.06, redc, y=-0.05, depth=0.03, curl=0.0)
        return
    # 붉은 광선 (가늘게 곧게) + 끝의 표적 고리 · 점
    d = _rotY(10) @ Vector((1, 0, 0))
    end = tip + d * 1.6
    _tube([tuple(tip), tuple(end)], [0.012, 0.02], red, n=6)
    torus(0.2, 0.022, tuple(end), rot=(90, 0, 0), mat=red, n=28, m=4)
    for k in range(4):
        a = math.radians(90 * k)
        p0 = end + Vector((math.cos(a) * 0.13, 0, math.sin(a) * 0.13))
        p1 = end + Vector((math.cos(a) * 0.3, 0, math.sin(a) * 0.3))
        _tube([tuple(p0), tuple(p1)], [0.016, 0.016], red, n=5)
    ball(tuple(end), 0.06, redc, n=10, rings=6)


# ------------------------------------------------------------------ 떼: 박쥐 (검은 날개 + 붉은 눈)
def _bat(loc, s=1.0, rz=0.0, rx=0.0, flap=18):
    fur = soft('btfur', '#4b4552', cut=0.48)
    memb = toon('btmemb', '#3a333f', dark=0.5, lit=0.84, cut=0.55)
    bone = toon('btbone', '#57505d', dark=0.5, lit=0.84, cut=0)
    eye = glow('bteye', None, core=True)
    fang = toon('btfang', '#d6c7a4', cut=0)
    b0 = _snap()
    # 몸 · 머리 · 귀 · 주둥이
    loft([((0, 0, 0.55), 0.04, 0.04), ((0, 0, 0.66), 0.13, 0.11), ((0, 0, 0.86), 0.15, 0.12),
          ((0, 0, 0.98), 0.1, 0.09)], fur, n=10, axis='Z', smooth=True)
    ball((0, -0.02, 1.08), 0.11, fur, n=10, rings=6)
    for sx in (-1, 1):
        hull([(sx * 0.03, -0.02, 1.13), (sx * 0.1, -0.02, 1.12), (sx * 0.08, 0.02, 1.12), (sx * 0.12, 0.0, 1.32)],
             fur)
        ball((sx * 0.045, -0.115, 1.1), 0.022, eye, n=8, rings=5)
    hull([(-0.04, -0.06, 1.02), (0.04, -0.06, 1.02), (0.0, -0.16, 1.04), (0.0, -0.1, 1.08)], fur)
    for sx in (-1, 1):
        prism([(sx * 0.02, 1.0), (sx * 0.035, 1.0), (sx * 0.027, 0.955)], 0.02, fang, y=-0.12, bevel=0)
    # 날개 둘: 팔뼈 + 손가락 넷 + 막 (가장자리 부채꼴로 파임), 살짝 V 로 들어 올림
    for sx in (-1, 1):
        b1 = _snap()
        sh = (0.1, 0.92)
        wr = (0.55, 1.22)
        tips = [(1.12, 1.3), (1.18, 0.96), (1.0, 0.62), (0.6, 0.5)]
        pts = [sh, wr]
        prev = wr
        for i, tp in enumerate(tips):
            if i:
                mx, mz = (prev[0] + tp[0]) / 2, (prev[1] + tp[1]) / 2
                pts.append((mx * 0.72 + wr[0] * 0.28, mz * 0.72 + wr[1] * 0.28))
            pts.append(tp)
            prev = tp
        pts += [(0.38, 0.62), (0.1, 0.66)]
        P = [(sx * x, z) for x, z in pts]
        prism(P if sx > 0 else P[::-1], 0.02, memb, y=0.04, bevel=0)
        limb((sx * sh[0], 0.02, sh[1]), (sx * wr[0], 0.02, wr[1]), 0.035, 0.025, bone, n=4)
        for tp in tips:
            limb((sx * wr[0], 0.02, wr[1]), (sx * tp[0], 0.02, tp[1]), 0.018, 0.008, bone, n=4)
        horn((sx * wr[0], 0.02, wr[1]), (sx * (wr[0] + 0.02), 0.0, wr[1] + 0.12), 0.025, bone, n=4, segs=3)
        _xf_new(b1, rz=-sx * flap, pivot=(sx * 0.1, 0.0, 0.92), loc=(sx * 0.1, 0.0, 0.92))
    # 발 (아래로 오므림)
    for sx in (-1, 1):
        horn((sx * 0.05, 0, 0.58), (sx * 0.07, -0.03, 0.44), 0.02, bone, n=4, segs=3)
    _xf_new(b0, loc=loc, ry=rz, rx=rx, s=s, pivot=(0, 0, 0.9))


def arm_sw_bats():
    spot('red')
    light((-0.8, 0.3, 0.5))
    if BOARD:
        _bat((0, 0, 0.9), s=1.0, rz=8, rx=0, flap=20)
        return
    _bat((0.3, -0.2, 0.75), s=1.0, rz=10, rx=-6, flap=20)
    _bat((-1.05, 0.3, 1.45), s=0.6, rz=-25, rx=10, flap=-10)
    _bat((1.25, 0.4, 1.55), s=0.5, rz=35, rx=0, flap=28)
    _bat((-0.9, 0.5, 0.35), s=0.42, rz=-10, rx=-15, flap=5)


# ------------------------------------------------------------------ 정령: 잭오랜턴 (그늘 속 유황빛 얼굴)
def arm_sl_pumpkin():
    spot('sulphur')
    light((-0.75, 0.55, -0.05))
    rind = soft('pkrind', '#b4561c', dark=0.5, lit=0.86, cut=0.5)
    rind2 = soft('pkrind2', '#94461a', dark=0.5, lit=0.86, cut=0.5)
    stem = toon('pkstem', '#4c4a2e', dark=0.45, lit=0.8)
    vine = soft('pkvine', '#3c4a2c', cut=0)
    fire = glow('pkfire', None)
    core = glow('pkcore', None, core=True)
    zc = 0.75
    # 몸: 골 여덟 (납작한 타원 덩어리를 빙 둘러)
    for k in range(8):
        b0 = _snap()
        secs = []
        for i in range(7):
            t = math.pi * (i + 0.5) / 7
            secs.append(((0.3, 0, zc - math.cos(t) * 0.42), math.sin(t) * 0.3, math.sin(t) * 0.24))
        loft(secs, rind if k % 2 else rind2, n=12, axis='Z', smooth=True)
        _xf_new(b0, rz=k * 45 + 22.5)
    # 꼭지 (비틀린 각진 줄기) + 덩굴 (아래로 말림)
    tp = spline([(0, 0, 1.1), (0.03, 0, 1.25), (0.12, 0, 1.36), (0.2, 0, 1.38)], 3)
    tube3(tp, _taper(len(tp), 0.07, 0.03), stem, n=5)
    if not BOARD:
        vp = spline([(-0.2, 0.0, 1.08), (-0.5, -0.1, 1.15), (-0.72, -0.1, 0.98), (-0.66, -0.1, 0.8),
                     (-0.52, -0.1, 0.86)], 4)
        tube3(vp, 0.02, vine, n=5)
    # 얼굴 (앞 = -Y): 세모 눈 둘 · 세모 코 · 톱니 입 — 안쪽 불빛
    fy = -0.5
    for sx in (-1, 1):
        P = [(sx * 0.08, 0.86), (sx * 0.28, 0.86), (sx * 0.2, 1.02)]
        prism(P if sx > 0 else P[::-1], 0.16, core, y=fy, bevel=0)
    prism([(-0.05, 0.75), (0.05, 0.75), (0.0, 0.83)], 0.16, core, y=fy, bevel=0)
    mouth = [(-0.32, 0.66), (-0.24, 0.5), (-0.12, 0.47), (-0.02, 0.44), (0.06, 0.5), (0.1, 0.45), (0.22, 0.5),
             (0.33, 0.66), (0.26, 0.58), (0.18, 0.61), (0.1, 0.55), (0.02, 0.6), (-0.06, 0.56), (-0.14, 0.64),
             (-0.2, 0.6)]
    prism(mouth, 0.16, fire, y=fy, bevel=0)
    # 머리 위 불꽃 (정령 불) — 꼭지 뒤에서 솟음
    rnd = random.Random(13)
    n = 5 if not BOARD else 3
    for j in range(n):
        a = math.radians(90 + (j - (n - 1) / 2) * 18 + rnd.uniform(-4, 4))
        flame(((j - (n - 1) / 2) * 0.1, 1.12), a, 0.5 + rnd.uniform(0, 0.25), 0.16, fire, y=0.15, depth=0.05,
              curl=0.2 * (1 if j % 2 else -1))
    flame((0.0, 1.12), math.radians(92), 0.38, 0.09, core, y=0.12, depth=0.04, curl=0.2)
    if not BOARD:
        # 쏘아 보내는 불씨 둘 (오른쪽으로, 꼬리 왼쪽)
        for (x, z, s) in ((0.95, 0.95, 1.0), (1.3, 0.55, 0.7)):
            chunk((x, -0.2, z), (0.12 * s, 0.1 * s, 0.12 * s), core, rot=(0, 45, 0))
            for j in range(3):
                flame((x - 0.02, z), math.radians(175 + (j - 1) * 14), 0.32 * s, 0.1 * s, fire, y=-0.18, depth=0.03,
                      curl=0.2)


WEAPONS.update({
    'arm_double': (arm_double, (8, 18), NAVY, 22 if BOARD else 0),
    'arm_sniper': (arm_sniper, (8, 18), NAVY, 22 if BOARD else 0),
    'arm_blackhole': (arm_blackhole, (10, 8), NAVY),
    'arm_g_ricochet': (arm_g_ricochet, (8, 20), NAVY),
    'arm_t_blacktower': (arm_t_blacktower, (12, 32), NAVY),
    'arm_m_hellrain': (arm_m_hellrain, (6, 14), NAVY),
    'arm_m_cards': (arm_m_cards, (6, 10), NAVY),
    'arm_f_tar': (arm_f_tar, (24, 20), NAVY),
    'arm_r_signal': (arm_r_signal, (8, 24), NAVY),
    'arm_sw_bats': (arm_sw_bats, (6, 6), NAVY),
    'arm_sl_pumpkin': (arm_sl_pumpkin, (8, 14), NAVY),
})


# ===================================================================== 12-05 다시 배정 (옮겨 온 무기 넷)
# 같은 규칙: 각진 큰 덩어리 + 설계한 검은 그늘, 그림마다 별색 하나. 판 컷 (BOARD) 은 대상만, 별색 화소는 남김.


# ------------------------------------------------------------------ 총: 돌격소총 (바나나 탄창 + 총구 불꽃 · 세 발 점사)
def arm_rifle():
    spot('sulphur')
    light((-0.7, 0.62, 0.3))
    steel = toon('arsteel', '#50555c', dark=0.48, lit=0.8)
    steel2 = toon('arsteel2', '#393c42', dark=0.48, lit=0.8, cut=0)
    wood = toon('arwood', '#7a4524', dark=0.45, lit=0.8)
    hole = ink()
    fire = glow('arfire', None)
    core = glow('arcore', None, core=True)
    zc = 0.5
    # 기관부 (각진 상자) + 덮개 (뒤가 둥글게 내려감) + 장전 손잡이
    prism([(-0.42, zc + 0.12), (0.42, zc + 0.12), (0.46, zc - 0.1), (-0.42, zc - 0.12)], 0.15, steel, bevel=0.015)
    prism([(-0.4, zc + 0.12), (0.38, zc + 0.12), (0.36, zc + 0.2), (-0.3, zc + 0.19), (-0.42, zc + 0.14)], 0.13,
          steel2, bevel=0.01)
    box((0.06, 0.1, 0.04), (0.28, -0.1, zc + 0.08), mat=steel2, bevel=0.005)
    box((0.3, 0.02, 0.05), (0.1, -0.078, zc + 0.02), mat=hole, bevel=0)
    # 개머리 (나무, 아래로 꺾임) + 먹 개머리판
    prism([(-0.4, zc + 0.08), (-0.52, zc + 0.08), (-1.28, zc - 0.06), (-1.3, zc - 0.36), (-1.18, zc - 0.38),
           (-0.52, zc - 0.12), (-0.4, zc - 0.1)], 0.14, wood, bevel=0.025)
    box((0.05, 0.15, 0.34), (-1.32, 0, zc - 0.22), rot=(0, -6, 0), mat=hole, bevel=0.01)
    # 권총 손잡이 (뒤로 기움)
    prism([(-0.3, zc - 0.1), (-0.14, zc - 0.1), (-0.24, zc - 0.48), (-0.4, zc - 0.46)], 0.13, wood, bevel=0.02)
    # 방아쇠울 · 방아쇠
    prism([(0.02, zc - 0.1), (0.06, zc - 0.1), (0.02, zc - 0.26), (-0.14, zc - 0.27), (-0.14, zc - 0.22),
           (-0.02, zc - 0.22)], 0.05, steel2, bevel=0.004)
    # 바나나 탄창 (앞으로 휜 굵은 판)
    prism([(0.12, zc - 0.11), (0.34, zc - 0.11), (0.42, zc - 0.38), (0.56, zc - 0.66), (0.36, zc - 0.74),
           (0.22, zc - 0.44)], 0.12, steel, bevel=0.015)
    for k in range(3):
        box((0.2, 0.13, 0.015), (0.27 + k * 0.07, 0, zc - 0.3 - k * 0.12), rot=(0, -20 - k * 8, 0), mat=hole, bevel=0)
    # 나무 덮개 + 위 가스관 + 총열 + 가늠쇠 + 소염기
    prism([(0.42, zc - 0.08), (1.0, zc - 0.05), (1.02, zc + 0.06), (0.42, zc + 0.08)], 0.14, wood, bevel=0.02)
    cyl(0.04, 0.62, (0.74, 0, zc + 0.14), axis='X', mat=steel2, n=8, smooth=False)
    cyl(0.035, 0.62, (1.3, 0, zc + 0.01), axis='X', mat=steel, n=8, smooth=False)
    prism([(1.36, zc + 0.04), (1.42, zc + 0.04), (1.42, zc + 0.2), (1.38, zc + 0.2)], 0.05, steel2, bevel=0)
    cyl(0.055, 0.14, (1.66, 0, zc + 0.01), axis='X', mat=steel2, n=8, smooth=False)
    box((0.05, 0.12, 0.03), (1.68, 0, zc + 0.065), mat=hole, bevel=0)
    # 총구 불꽃 (유황 별) + 심
    fx, fz = 1.74, zc + 0.01
    for i, (ang, LL) in enumerate(((0, 0.42), (32, 0.22), (-32, 0.22), (75, 0.14), (-75, 0.14))):
        flame((fx, fz), math.radians(ang), LL * (0.75 if BOARD else 1.0), 0.09, fire, y=-0.03, depth=0.05,
              curl=0.1 * (1 if i % 2 else -1))
    chunk((fx + 0.05, -0.05, fz), (0.11, 0.08, 0.11), core, rot=(0, 45, 0))
    if BOARD:
        return
    # 세 발 점사: 앞으로 나란히 날아가는 예광탄 셋 (뒤로 가늘어짐)
    for k in range(3):
        x0 = 2.12 + k * 0.3
        _tube([(x0 - 0.2, -0.08, fz), (x0, -0.08, fz)], [0.004, 0.03], core, n=6)
    # 튀어나간 탄피 둘 (위 뒤로)
    for (x, z, a) in ((0.15, zc + 0.5, 30), (-0.2, zc + 0.72, -40)):
        b1 = _snap()
        cyl(0.035, 0.14, (0, 0, 0), axis='X', mat=toon('arbrass', '#a3803a', dark=0.45, lit=0.8, cut=0), n=8)
        _xf_new(b1, loc=(x, -0.1, z), ry=a)


# ------------------------------------------------------------------ 공중: 야간 폭격 (탐조등 속 검은 폭격기 + 떨어지는 폭탄)
def _bomb(c, s, mat, fin, ang=0.0):
    b1 = _snap()
    loft([((0, 0, 0.0), 0.02, 0.02), ((0.12, 0, 0), 0.1, 0.1), ((0.42, 0, 0), 0.1, 0.1), ((0.55, 0, 0), 0.06, 0.06),
          ((0.62, 0, 0), 0.01, 0.01)], mat, n=8, axis='X')
    for k in range(4):
        a = math.radians(45 + 90 * k)
        hull([(0.0, math.cos(a) * 0.02, math.sin(a) * 0.02), (-0.18, math.cos(a) * 0.02, math.sin(a) * 0.02),
              (-0.2, math.cos(a) * 0.16, math.sin(a) * 0.16), (-0.05, math.cos(a) * 0.14, math.sin(a) * 0.14)], fin)
    _xf_new(b1, loc=c, ry=ang, s=s, pivot=(0.3, 0, 0))


def arm_santa():
    spot('teal')
    light((-0.6, 0.7, 0.25))
    body = toon('nbbody', '#3b3f48', dark=0.52, lit=0.86)
    body2 = toon('nbbody2', '#2b2e35', dark=0.52, lit=0.86, cut=0)
    hole = ink()
    tl = glow('nbteal', None)
    tlc = glow('nbtealc', None, core=True)
    # 동체 (긴 시가, 앞 둥근 유리 코) + 꼬리 쪽 가늘어짐
    loft([((-1.55, 0, 0.12), 0.05, 0.08), ((-1.1, 0, 0.06), 0.15, 0.17), ((-0.2, 0, 0.0), 0.22, 0.24),
          ((0.7, 0, 0.0), 0.22, 0.23), ((1.1, 0, -0.02), 0.18, 0.18), ((1.3, 0, -0.04), 0.08, 0.1)], body, n=10,
         axis='X')
    ball((1.24, -0.02, -0.03), 0.1, tlc, n=10, rings=6)               # 유리 코 (탐조등이 비친 빛)
    box((0.22, 0.2, 0.08), (0.78, 0, 0.22), mat=body2, bevel=0.01)     # 조종석 덮개
    box((0.18, 0.02, 0.05), (0.8, -0.105, 0.22), mat=tl, bevel=0)
    # 주날개 (얇고 넓은 판, 위에서 비스듬히 보임) + 엔진 넷 (앞으로 튀어나온 통 + 먹 프로펠러 원)
    prism([(0.1, -0.05), (0.55, -0.05), (0.25, -2.0), (0.0, -2.0), (-0.25, -0.05)], 0.06, body, plane='XY',
          y=0.0, bevel=0.01)
    prism([(0.1, 0.05), (0.55, 0.05), (0.25, 2.0), (0.0, 2.0), (-0.25, 0.05)], 0.06, body2, plane='XY', y=0.0,
          bevel=0.01)
    for yy in ((-0.65, -1.25, 0.65, 1.25) if not BOARD else (-0.75, 0.75)):
        cyl(0.1, 0.5, (0.45, yy, -0.04), axis='X', mat=body2, n=8, smooth=False)
        cyl(0.2, 0.012, (0.72, yy, -0.04), axis='X', mat=hole, n=12)
    # 꼬리 날개 (수평 · 수직)
    prism([(-1.15, -0.02), (-0.9, -0.02), (-1.25, -0.75), (-1.42, -0.75)], 0.04, body, plane='XY', y=0.1)
    prism([(-1.15, 0.02), (-0.9, 0.02), (-1.25, 0.75), (-1.42, 0.75)], 0.04, body2, plane='XY', y=0.1)
    prism([(-0.95, 0.12), (-1.5, 0.12), (-1.62, 0.72), (-1.45, 0.74)], 0.05, body, bevel=0.01)
    # 열린 폭탄창 (배 아래 먹 틈)
    box((0.5, 0.18, 0.04), (-0.05, 0, -0.22), mat=hole, bevel=0)
    # 떨어지는 폭탄 (뒤로 비스듬히, 아래로 갈수록 머리가 숙음)
    fin = body2
    drops = ((-0.05, -0.05, -0.55, 70), (-0.35, -0.08, -1.0, 80)) if BOARD else \
        ((-0.05, -0.05, -0.55, 68), (-0.4, -0.08, -1.05, 78), (-0.75, -0.1, -1.55, 88))
    for (x, y, z, a) in drops:
        _bomb((x, y, z), 0.9 if BOARD else 0.8, body, fin, ang=a)
    if BOARD:
        return
    # 탐조등 기둥 둘 (아래에서 비스듬히 올라와 폭격기에서 엇갈림, 끝이 넓음)
    for (x0, x1, w0, w1) in ((-1.1, 0.5, 0.03, 0.16), (1.7, -0.3, 0.025, 0.13)):
        z0, z1 = -2.0, 0.3
        prism([(x0 - w0, z0), (x0 + w0, z0), (x1 + w1, z1), (x1 - w1, z1)], 0.01, tl, y=0.9, bevel=0)


# ------------------------------------------------------------------ 장판: 지옥불탑 (뿔 달린 땅딸한 팔각 탑 + 아치 속 유황 불 + 꼭대기 불길)
def arm_t_inferno():
    spot('sulphur')
    light((-0.85, 0.45, 0.3))
    stone = toon('ifstone', '#5a3a30', dark=0.5, lit=0.84, cut=0.45)
    stone2 = toon('ifstone2', '#3e2a24', dark=0.5, lit=0.84, cut=0.45)
    iron = toon('ifiron', '#3a3a40', dark=0.5, lit=0.84, cut=0)
    hole = ink()
    fire = glow('iffire', None)
    core = glow('ifcore', None, core=True)
    # 받침 바위 단 + 몸 (팔각, 위로 조금 좁아짐) + 위 처마 (밖으로 벌어짐)
    rock((0, 0, 0.1), (1.7, 1.4, 0.26), stone2, seed=9, n=18, flat=0.3)
    cyl(0.72, 1.2, (0, 0, 0.82), mat=stone, n=8, r2=0.6, smooth=False)
    cyl(0.62, 0.14, (0, 0, 1.48), mat=stone2, n=8, r2=0.82, smooth=False)
    cyl(0.84, 0.12, (0, 0, 1.61), mat=stone, n=8, smooth=False)
    # 처마 위 뿔 넷 (밖으로 휜 쇠뿔)
    for k in range(4):
        a = math.radians(45 + 90 * k + 22)
        p0 = (math.cos(a) * 0.68, math.sin(a) * 0.68, 1.64)
        p1 = (math.cos(a) * 1.15, math.sin(a) * 1.15, 2.25)
        horn(p0, p1, 0.12, iron, bend=(math.cos(a) * 0.15, math.sin(a) * 0.15, -0.12), n=6)
    # 아치 입 둘 (먹 테 + 유황 불 속)
    for (x, z, w, h) in ((0.0, 0.62, 0.24, 0.5), (0.0, 1.16, 0.15, 0.24)):
        yf = -0.66 + (z - 0.22) * 0.1
        arch = [(x - w, z - h / 2), (x + w, z - h / 2), (x + w, z + h * 0.2), (x, z + h / 2), (x - w, z + h * 0.2)]
        prism([(px * 1.25, z + (pz - z) * 1.15) for px, pz in arch], 0.04, hole, y=yf - 0.01, bevel=0)
        prism(arch, 0.05, core if h < 0.3 else fire, y=yf - 0.03, bevel=0)
    # 아래 아치 안 불혀 (밖으로 핥아 나옴)
    for i, ang in enumerate((70, 95, 115)):
        flame((-0.06 + 0.06 * i, 0.42), math.radians(ang), 0.32, 0.1, core, y=-0.76, depth=0.03, curl=0.2)
    # 꼭대기에서 솟는 불길 (가운데 큰 혀 + 옆 혀)
    rnd = random.Random(7)
    n = 7 if not BOARD else 5
    for j in range(n):
        ang = math.radians(90 + (j - (n - 1) / 2) * 13 + rnd.uniform(-4, 4))
        L = (0.95 if j == n // 2 else 0.6 + rnd.uniform(0, 0.25)) * (0.85 if BOARD else 1.0)
        flame((0.0 + (j - (n - 1) / 2) * 0.1, 1.66), ang, L, 0.26, fire, y=-0.05 + 0.01 * j, depth=0.05,
              curl=0.22 * (1 if j % 2 else -1))
    flame((0.0, 1.66), math.radians(90), 0.55 * (0.85 if BOARD else 1.0), 0.16, core, y=-0.4, depth=0.04, curl=0.15)
    if BOARD:
        return
    # 밑동을 두른 좁은 불바다 (불혀 고리 + 땅 위 유황 고리)
    for k in range(9):
        a = math.radians(200 + k * 17)
        bx, bz = math.cos(a) * 1.05, 0.12 + math.sin(a) * 0.08
        flame((bx, bz), math.radians(90 + rnd.uniform(-15, 15)), 0.32 + rnd.uniform(0, 0.2), 0.14, fire,
              y=-0.6 - 0.02 * k, depth=0.04, curl=0.25 * (1 if k % 2 else -1))
    torus(1.05, 0.03, (0, 0, 0.06), mat=fire, n=48, m=4)


# ------------------------------------------------------------------ 광선: 감시 레이저 (벽 팔에 달린 감시 카메라 + 붉은 눈 + 가는 레이저)
def arm_r_eyes():
    spot('red')
    light((-0.6, 0.7, 0.3))
    body = toon('eybody', '#8a8e93', dark=0.5, lit=0.82)
    body2 = toon('eybody2', '#55595f', dark=0.5, lit=0.82, cut=0)
    hole = ink()
    red = glow('eyred', None)
    redc = glow('eyredc', None, core=True)
    # 벽판 (왼쪽) + 꺾인 팔
    box((0.08, 0.34, 0.5), (-1.05, 0, 0.8), mat=body2, bevel=0.01)
    for z in (0.62, 0.98):
        cyl(0.03, 0.03, (-1.0, -0.12, z), axis='X', mat=hole, n=6)
    _tube([(-1.0, 0, 0.8), (-0.6, 0, 0.8), (-0.42, 0, 1.0)], [0.05, 0.05, 0.05], body2, n=6)
    cyl(0.07, 0.1, (-0.4, 0, 1.06), mat=body2, n=8, smooth=False)
    # 카메라 몸 (앞으로 숙인 긴 상자) + 위 해가리개 (앞으로 튀어나옴) + 앞 렌즈 통
    b0 = _snap()
    chunk((0.0, 0, 0.0), (0.9, 0.32, 0.3), body, top=(0.96, 0.92), bevel=0.015)
    prism([(-0.5, 0.17), (0.62, 0.17), (0.7, 0.13), (0.62, 0.2), (-0.5, 0.22)], 0.42, body2, bevel=0.01)
    loft([((0.45, 0, -0.01), 0.12, 0.12), ((0.56, 0, -0.01), 0.13, 0.13)], body2, n=10)
    cyl(0.12, 0.02, (0.57, 0, -0.01), axis='X', mat=hole, n=12)
    cyl(0.075, 0.025, (0.58, 0, -0.01), axis='X', mat=red, n=12)
    cyl(0.035, 0.03, (0.59, -0.01, 0.0), axis='X', mat=redc, n=10)
    box((0.04, 0.02, 0.03), (-0.3, -0.165, 0.06), mat=redc, bevel=0)      # 녹화 불
    _xf_new(b0, loc=(-0.05, 0, 1.06 + 0.24), ry=16)
    tip = Vector((-0.05, 0, 1.3)) + _rotY(16) @ Vector((0.59, 0, -0.01))
    if BOARD:
        flame((tip.x, tip.z), math.radians(-16), 0.32, 0.06, redc, y=-0.05, depth=0.03, curl=0.0)
        return
    # 가는 레이저 둘 (자주 찌름): 눈에서 오른쪽 아래로 + 끝 불똥
    d = _rotY(16) @ Vector((1, 0, 0))
    for k, (L, off) in enumerate(((1.7, 0.0), (1.25, -0.12))):
        dd = (_rotY(16 + off * 60) @ Vector((1, 0, 0)))
        end = tip + dd * L
        _tube([tuple(tip), tuple(end)], [0.008, 0.014], red if k else redc, n=6)
        _glint((end.x, end.z), 0.16 if k == 0 else 0.11, redc, y=-0.08, n=4, rot=math.radians(20), thin=0.02)
    _glint((tip.x, tip.z), 0.22, redc, y=-0.1, n=4, rot=math.radians(10), thin=0.025)


WEAPONS.update({
    'arm_rifle': (arm_rifle, (8, 18), NAVY, 18 if BOARD else 0),
    'arm_santa': (arm_santa, (-14, 22), NAVY),
    'arm_t_inferno': (arm_t_inferno, (10, 30), NAVY),
    'arm_r_eyes': (arm_r_eyes, (8, 26), NAVY),
})


# ===================================================================== 12-07 공격 그림 (판 컷: 대상만, 투명 배경)
# ------------------------------------------------------------------ 지옥불 비: 떨어지는 지옥불 덩이 하나
# 아래가 머리 (검은 숯 덩이 + 달아오른 유황 갈라짐 · 앞머리 불), 불꼬리는 위로 길게. 세로로 긴 실루엣.
def atk_hellrain():
    spot('sulphur')
    light((-0.6, -0.5, 0.6))
    coal = toon('ahcoal', '#3a302c', dark=0.55, lit=0.86)
    fire = glow('ahfire', None)
    core = glow('ahcore', None, core=True)
    rnd = random.Random(11)
    hx, hz, s = 0.0, 0.5, 0.5
    # 머리: 각진 숯 덩이 (크게, 실루엣의 아래 1/3)
    rock((hx, 0, hz), (s * 1.1, s * 0.9, s), coal, seed=41, n=18, rot=(10, 20, 35))
    # 달아오른 갈라짐: 앞면을 비스듬히 가르는 금 하나 + 갈래 둘 (용암처럼 속이 비침)
    for (pts, w) in ((((-0.36, 0.22), (-0.2, 0.06), (-0.04, 0.02), (0.1, -0.16), (0.3, -0.3)), 0.034),
                     (((-0.04, 0.02), (0.12, 0.1), (0.22, 0.08)), 0.022),
                     (((0.1, -0.16), (0.02, -0.3)), 0.02)):
        P = [(hx + x * s * 1.15, -s * 0.75, hz + z * s * 1.15) for x, z in pts]
        _tube(P, [w] * len(P), core, n=5)
    # 불꼬리: 머리 윗면에서 위로, 바깥 혀는 안으로 모여 위가 좁은 물방울 (혜성 꼬리)
    n = 7
    for j in range(n):
        t = (j - (n - 1) / 2) / ((n - 1) / 2)          # -1 .. 1
        base = (hx + t * s * 0.8, hz + s * 0.15 - 0.25 * abs(t) * s)
        ang = math.radians(90 + t * 10 + rnd.uniform(-2, 2))
        L = (2.7 - 1.3 * abs(t) ** 1.2 + rnd.uniform(-0.1, 0.1)) * s * 1.2
        flame(base, ang, L, s * (0.7 - 0.2 * abs(t)), fire, y=0.08, depth=0.06,
              curl=0.12 * (1 if j % 2 else -1))
    # 속불: 밝은 별색 혀 둘 (꼬리 안쪽)
    flame((hx - s * 0.1, hz + s * 0.3), math.radians(92), 2.2 * s, s * 0.4, core, y=-0.02, depth=0.04, curl=0.1)
    flame((hx + s * 0.22, hz + s * 0.3), math.radians(87), 1.5 * s, s * 0.26, core, y=-0.03, depth=0.04, curl=-0.12)


# ------------------------------------------------------------------ 타르: 위에서 본 타르 웅덩이
# 통짜 검정 덩어리 (둥근 불규칙 원 + 흘러내린 혀 몇) · 번들거리는 별색 반사 테 · 기포 둘.
def atk_tar():
    spot('teal')
    light((-0.5, 0.6, 0.62))
    tar = soft('attar', '#211d1a', dark=0.62, lit=0.94, cut=0)
    gl = glow('atgl', None)
    glc = glow('atglc', None, core=True)
    rnd = random.Random(23)
    # 몸: 낮은 둥근 덩어리 (가장자리 불규칙)
    N = 18
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        r = 1.0 + rnd.uniform(-0.1, 0.1)
        pts += [(math.cos(a) * r, math.sin(a) * r, 0.0), (math.cos(a) * r * 0.86, math.sin(a) * r * 0.86, 0.1)]
    pts += [(0.0, 0.0, 0.16), (-0.3, 0.2, 0.15), (0.25, -0.2, 0.15)]
    hull(pts, tar)
    # 흘러내린 혀: 가장자리에서 밖으로 가늘어지며 흘러나간 줄기 (밑동은 넓게 몸에 묻힘, 끝은 작은 방울)
    for (a, L, w) in ((28, 1.2, 0.32), (150, 1.12, 0.28), (222, 1.24, 0.34), (305, 1.08, 0.26)):
        r = math.radians(a)
        d = Vector((math.cos(r), math.sin(r), 0))
        nrm = Vector((-d.y, d.x, 0))
        base = d * 0.7
        tip = d * L
        hull([tuple(base + nrm * w), tuple(base - nrm * w), tuple(base + nrm * w + Vector((0, 0, 0.09))),
              tuple(base - nrm * w + Vector((0, 0, 0.09))), tuple(d * 0.98 + nrm * w * 0.55 + Vector((0, 0, 0.05))),
              tuple(d * 0.98 - nrm * w * 0.55 + Vector((0, 0, 0.05))), tuple(tip + nrm * 0.11), tuple(tip - nrm * 0.11),
              tuple(tip + Vector((0, 0, 0.03)))], tar)
        ball(tuple(tip + d * 0.04), 0.13, tar, n=12, rings=6)
    # 기포 둘 (반구) + 터진 기포 고리 하나
    ball((-0.35, -0.3, 0.12), 0.13, tar, n=12, rings=6)
    ball((0.42, 0.28, 0.12), 0.09, tar, n=12, rings=6)
    torus(0.1, 0.022, (0.2, -0.5, 0.13), mat=tar, n=14, m=5)
    # 번들거리는 반사 테: 빛 쪽 (왼쪽 위) 가장자리를 따라 굽은 별색 줄 + 안쪽 밝은 줄
    arc = [(math.cos(math.radians(a)) * 0.74, math.sin(math.radians(a)) * 0.74, 0.17) for a in range(95, 196, 12)]
    _tube(arc, _taper(len(arc), 0.016, 0.036, 1.0), gl, n=6)
    arc2 = [(math.cos(math.radians(a)) * 0.58, math.sin(math.radians(a)) * 0.58, 0.18) for a in range(118, 168, 10)]
    _tube(arc2, [0.012] * len(arc2), glc, n=6)
    # 기포 위 반짝 점
    ball((-0.39, -0.26, 0.24), 0.03, glc, n=8, rings=4)


WEAPONS.update({
    'atk_hellrain': (atk_hellrain, (4, 0), NAVY),
    'atk_tar': (atk_tar, (88, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷만. 별색은 다섯 다 유황 (불 · 빛), 검정은 통짜. 평평한 모양은 별색 · 검정 그대로 (그늘 없음),
# 몸 있는 것 (탄 머리 · 연기 · 고리) 은 해 하나로 밝음 / 바탕 / 검정 셋으로 끊음.
def _jag(cx, cz, R, n, rin, seed, k=1.0, rot=0.0):
    """들쭉날쭉한 별 (코믹 폭발): 바깥 끝 n 개, 안쪽 골 rin 배."""
    rnd = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = math.radians(rot) + math.pi * i / n + rnd.uniform(-0.08, 0.08)
        r = R * (rnd.uniform(0.78, 1.0) if i % 2 == 0 else rin * rnd.uniform(0.85, 1.1))
        pts.append((cx + math.cos(a) * r * k, cz + math.sin(a) * r))
    return pts


def fx_shot_noir():
    """탄: 각진 쇠 탄두 (위 밝음 · 아래 통짜 검정) 가 오른쪽, 뒤로 유황 예광 불꼬리 (가운데 밝은 별색 쐐기)."""
    spot('sulphur')
    light((-0.5, 0.8, 0.35))
    steel = toon('nfs_steel', '#9a9284', dark=0.45, lit=0.8, cut=0)
    fire = glow('nfs_fire', None)
    core = glow('nfs_core', None, core=True)
    hole = ink()
    # 탄두: 팔각 몸 + 뾰족한 머리
    loft([((x, 0, 0), r, r) for x, r in ((-0.06, 0.1), (0.2, 0.11), (0.3, 0.1), (0.38, 0.07), (0.44, 0.025))],
         steel, n=8)
    cyl(0.1, 0.03, (-0.06, 0, 0), axis='X', mat=hole, n=8, smooth=False)
    # 예광 불꼬리: 바깥 별색 쐐기 (꼬리 끝이 갈라짐) · 안 밝은 쐐기
    prism([(-0.04, 0.15), (-0.3, 0.12), (-0.52, 0.15), (-0.46, 0.07), (-0.78, 0.04), (-0.56, 0.0), (-0.82, -0.05),
           (-0.46, -0.08), (-0.5, -0.15), (-0.28, -0.12), (-0.04, -0.15)], 0.04, fire, y=0.06, bevel=0)
    prism([(-0.05, 0.08), (-0.3, 0.05), (-0.6, 0.0), (-0.3, -0.05), (-0.05, -0.08)], 0.04, core, y=0.02, bevel=0)


def fx_beam_noir():
    """광선 토막: 통짜 검정 띠 (위아래 가장자리 톱니) · 유황 별색 띠 · 가운데 밝은 별색 심. 그라데이션 없이 끊김."""
    spot('sulphur')
    fire = glow('nfb_fire', None)
    core = glow('nfb_core', None, core=True)
    hole = ink()
    X = 1.0
    rnd = random.Random(401)

    def edge(h, amp, n, sgn):
        out = []
        for i in range(n + 1):
            x = -X + 2 * X * i / n
            out.append((x, sgn * (h + (amp * rnd.uniform(0.4, 1.0) if i % 2 else 0.0))))
        return out
    top = edge(0.19, 0.05, 24, 1)
    bot = edge(0.19, 0.05, 24, -1)
    prism(top + bot[::-1], 0.03, hole, y=0.06, bevel=0)
    prism([(-X, 0.13), (X, 0.13), (X, -0.13), (-X, -0.13)], 0.03, fire, y=0.02, bevel=0)
    prism([(-X, 0.05), (X, 0.05), (X, -0.05), (-X, -0.05)], 0.03, core, y=-0.02, bevel=0)
    # 별색 띠 안 검은 가는 금 (속도 결) 둘
    for z, x0, x1 in ((0.09, -0.7, 0.2), (-0.09, -0.2, 0.75)):
        prism([(x0, z + 0.008), (x1, z + 0.008), (x1, z - 0.008), (x0, z - 0.008)], 0.03, hole, y=-0.01, bevel=0)


def fx_boom_noir():
    """폭발: 코믹 폭발 — 통짜 검은 톱니 별 · 유황 별 · 밝은 별색 심, 둘레로 튀는 검은 파편 몇."""
    spot('sulphur')
    fire = glow('nfo_fire', None)
    core = glow('nfo_core', None, core=True)
    hole = ink()
    prism(_jag(0, 0, 0.5, 11, 0.62, 411), 0.03, hole, y=0.06, bevel=0)
    prism(_jag(0, 0, 0.4, 9, 0.6, 412, rot=12), 0.03, fire, y=0.02, bevel=0)
    prism(_jag(0.0, 0.0, 0.22, 7, 0.55, 413, rot=30), 0.03, core, y=-0.02, bevel=0)
    rnd = random.Random(414)
    for a in (35, 150, 255, 320):
        r = math.radians(a + rnd.uniform(-10, 10))
        c = (math.cos(r) * 0.6, math.sin(r) * 0.6)
        s = rnd.uniform(0.04, 0.06)
        prism([(c[0] + math.cos(r + t) * s * f, c[1] + math.sin(r + t) * s * f)
               for t, f in ((0, 1.6), (2.0, 0.8), (3.3, 1.0), (4.6, 0.7))], 0.03, hole, y=0.0, bevel=0)


def fx_smoke_noir():
    """연기 덩이: 매끈한 덩이 넷이 뭉친 잿빛 연기, 해 반대쪽 (오른쪽 아래) 반이 통짜 검정."""
    spot('sulphur')
    light((-0.62, 0.55, 0.62))
    sm = soft('nfm_s', '#8a8690', dark=0.3, lit=0.66, cut=0)
    for x, z, r in ((-0.2, -0.1, 0.28), (0.2, -0.12, 0.27), (0.02, 0.17, 0.31), (-0.3, 0.15, 0.18), (0.32, 0.12, 0.18)):
        ball((x, 0, z), r, sm, n=14, rings=8)
    # 연기 속 불티 (유황) 셋: 그림의 별색 (역광 색) 을 유황으로
    ember = glow('nfm_ember', None, core=True)
    for x, z, r in ((0.12, -0.2, 0.035), (-0.1, 0.02, 0.028), (0.3, 0.02, 0.022)):
        prism([(x + math.cos(a) * r * f, z + math.sin(a) * r * f) for a, f in
               ((0.3, 1.4), (1.9, 0.8), (3.2, 1.2), (4.6, 0.7))], 0.03, ember, y=-0.4, bevel=0)


def fx_ring_noir():
    """충격파 고리: 유황 별색 고리 (몸 있는 관), 오른쪽 아래 반은 통짜 검정. 가운데는 빈다."""
    spot('sulphur')
    light((-0.7, 0.6, 0.4))
    ring = soft('nfr_ring', '#d9a412', spot=True, dark=0.4, lit=0.75, cut=0)
    torus(0.5, 0.06, (0, 0, 0), rot=(90, 0, 0), mat=ring, n=64, m=8)


WEAPONS.update({
    'fx_shot_noir': (fx_shot_noir, (0, 0), NAVY),
    'fx_beam_noir': (fx_beam_noir, (0, 0), NAVY),
    'fx_boom_noir': (fx_boom_noir, (0, 0), NAVY),
    'fx_smoke_noir': (fx_smoke_noir, (0, 0), NAVY),
    'fx_ring_noir': (fx_ring_noir, (0, 0), NAVY),
})
