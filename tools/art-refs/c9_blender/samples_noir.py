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


WEAPONS = {
    'arm_g_magnum': (arm_g_magnum, (8, 18), NAVY),
    'arm_sl_imp': (arm_sl_imp, (6, 24), NAVY),
    'arm_su_wolf': (arm_su_wolf, (6, 20), NAVY),
}
