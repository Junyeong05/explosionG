"""c11 pen 샘플 모델: 손대포 · 지옥 사냥개 · 썩은 비룡 (다크 판타지 펜 삽화 형태 언어).

형태 규칙: 장난감 비율 금지. 앙상하고 마디가 많고 너덜너덜하게 — 드러난 뼈 · 너무 많은 이빨/눈 ·
녹슨 리벳 쇠 · 가죽 끈 · 사슬 · 넝마. 좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math, random
import bpy, bmesh
from mathutils import Vector
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, _link, NAVY
from weapons import V, zigzag
from weapons_a import _snap, _xf_new, ball

INK = '#000000'


# ------------------------------------------------------------------ 도구
def tube3(pts, r, mat, n=8, name='tube3', side=(0, 1, 0), **kw):
    """3D 점을 따라가는 관, 반지름 r (숫자 또는 점마다)."""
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
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * rr)
                      for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=70, **kw)


def spline(ctrl, k=6):
    """Catmull-Rom 으로 점 늘리기."""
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


def horn(p0, p1, r0, mat, bend=(0, 0, 0.0), n=6, segs=6, name='horn'):
    """휘어 가늘어지는 뿔 · 가시 · 이빨."""
    a, b = Vector(p0), Vector(p1)
    mid = (a + b) / 2 + Vector(bend)
    pts = [(1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t * t * b for t in [i / segs for i in range(segs + 1)]]
    rs = [r0 * (1 - i / segs) ** 0.9 for i in range(segs + 1)]
    return tube3(pts, rs, mat, n=n, name=name)


def shard(base, ang, L, w, mat, depth=0.025):
    """털 가닥 · 넝마 조각: base(x,y,z) 에서 ang(XZ, 라디안) 방향 가는 삼각 조각, 살짝 휨."""
    bx, y, bz = base
    dx, dz = math.cos(ang), math.sin(ang)
    nx, nz = -dz, dx
    mo = -w * 0.18 + L * 0.06
    pts = [(bx - nx * w / 2, bz - nz * w / 2),
           (bx + dx * L * 0.55 + nx * mo, bz + dz * L * 0.55 + nz * mo),
           (bx + dx * L + nx * L * 0.12, bz + dz * L + nz * L * 0.12),
           (bx + dx * L * 0.3 + nx * (w * 0.35 + L * 0.03), bz + dz * L * 0.3 + nz * (w * 0.35 + L * 0.03)),
           (bx + nx * w / 2, bz + nz * w / 2)]
    return slab(pts, depth, mat, y=y, inset=0.3)


def ground(x0, x1, y0, y1, z=0.0):
    """그림자만 받는 땅 (선 없음): 후처리가 그늘진 곳만 가로 해칭으로 남긴다."""
    gm = toon('ground', '#ffffff', flag='ground', ao=False)
    o = box((x1 - x0, y1 - y0, 0.004), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.002), mat=gm, bevel=0, name='ground')
    o['noline'] = True
    return o


def chain(p0, p1, sag, links, mat, R=0.04, r=0.011):
    """늘어진 사슬 (XZ 평면 위 고리 줄)."""
    a, b = Vector(p0), Vector(p1)
    for i in range(links):
        t = (i + 0.5) / links
        p = a.lerp(b, t) + Vector((0, 0, -sag * 4 * t * (1 - t)))
        # 접선
        t2 = min(1.0, t + 0.02); t1 = max(0.0, t - 0.02)
        q2 = a.lerp(b, t2) + Vector((0, 0, -sag * 4 * t2 * (1 - t2)))
        q1 = a.lerp(b, t1) + Vector((0, 0, -sag * 4 * t1 * (1 - t1)))
        d = q2 - q1
        ang = math.degrees(math.atan2(d.z, d.x))
        torus(R, r, tuple(p), rot=(90 if i % 2 == 0 else 0, -ang, 0), mat=mat, n=10, m=5, sq=1.5, name='link')


def skull(mats, s=1.0):
    """원점에 -Y 를 보는 사람 해골 (나중에 _xf_new 로 옮김)."""
    bone, hole = mats
    # 머리통
    ball((0, 0.02, 0.06), 0.25, bone, n=14, rings=9)
    chunk((0, -0.06, -0.12), (0.34, 0.3, 0.2), bone, top=(1.0, 1.0), bot=(0.75, 0.8))
    # 눈구멍 (먹) + 콧구멍
    for x in (-0.095, 0.095):
        ball((x, -0.215, -0.06), 0.068, hole, n=10, rings=6)
    prism([(-0.035, -0.16), (0.035, -0.16), (0.0, -0.1)], 0.08, hole, y=-0.235, bevel=0)
    # 광대
    for x in (-0.15, 0.15):
        chunk((x, -0.17, -0.14), (0.1, 0.12, 0.06), bone)
    # 윗니 · 아래턱 (조금 벌어짐)
    box((0.2, 0.12, 0.04), (0, -0.2, -0.22), mat=bone, bevel=0.01)
    for i in range(6):
        x = -0.085 + i * 0.034
        box((0.024, 0.05, 0.07), (x, -0.25, -0.265), mat=bone, bevel=0.006)
    chunk((0, -0.15, -0.36), (0.24, 0.2, 0.07), bone, top=(1.05, 1.0), bot=(0.8, 0.9))
    for i in range(5):
        x = -0.07 + i * 0.035
        box((0.022, 0.045, 0.055), (x, -0.235, -0.315), mat=bone, bevel=0.006)
    box((0.2, 0.06, 0.07), (0, -0.22, -0.29), mat=hole, bevel=0)


# ===================================================================== 총: 손대포
def arm_pistol():
    # 손으로 두들겨 만든 손대포: 울퉁불퉁 팔각 총열 + 나팔 총구에 이빨, 리벳 쇠띠, 아래 톱날,
    # 넓적다리뼈 손잡이를 가죽으로 감고 끝에 해골, 늘어진 사슬과 넝마
    iron = toon('iron', '#7a7770', kind='metal', spec=0.6)
    iron2 = toon('iron2', '#5c5a55', kind='metal', spec=0.5)
    rust = toon('rust', '#4f4c47', kind='metal', tex=1.6)
    blade = toon('blade', '#a9a69e', kind='metal', tex=0.7, spec=0.6)
    bone = toon('bone', '#f0ebde', kind='bone')
    leather = toon('leather', '#6b6157', kind='leather')
    rag = toon('rag', '#b4afa3', kind='cloth')
    hole = toon('hole', INK, flag='ink', ao=False)
    blood = toon('blood', '#7a7068', flag='blood', kind='cloth')
    zc = 0.34
    # 총열: 울퉁불퉁 + 끝이 나팔처럼 벌어짐
    secs = [(-0.02, 0.17), (0.12, 0.155), (0.4, 0.14), (0.7, 0.136), (0.98, 0.142), (1.12, 0.17), (1.24, 0.22),
            (1.33, 0.27), (1.36, 0.27)]
    loft([((x, 0, zc), r, r) for x, r in secs], iron, n=8, jitter=0.05, seed=4)
    cyl(0.17, 0.03, (1.37, 0, zc), axis='X', mat=hole, n=12, outline=False)
    # 총구 이빨 (안쪽으로 굽은 송곳)
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.3
        c, s = math.cos(a), math.sin(a)
        L = 0.15 if k % 2 == 0 else 0.1
        horn((1.34, c * 0.25, zc + s * 0.25), (1.34 + L, c * 0.2, zc + s * 0.2), 0.035, iron2, n=5, segs=3)
    # 쇠띠 셋 + 리벳
    for x in (0.26, 0.62, 0.96):
        cyl(0.168, 0.075, (x, 0, zc), axis='X', mat=rust, n=8, smooth=False, bevel=0.006)
        for a in (-60, 0, 60):
            r_ = math.radians(a)
            cyl(0.02, 0.03, (x, -0.17 * math.cos(r_), zc + 0.17 * math.sin(r_)), axis='Y', rot=(a, 0, 0),
                mat=iron2, n=6, smooth=False)
    # 약실 덩어리 (리벳 판) + 뒤 갈고리
    box((0.34, 0.32, 0.36), (-0.12, 0, zc), mat=iron2, bevel=0.02, taper=(0.9, 0.95))
    box((0.3, 0.02, 0.26), (-0.12, -0.165, zc - 0.01), mat=rust, bevel=0.004)
    for x in (-0.24, 0.0):
        for z in (zc - 0.1, zc + 0.1):
            cyl(0.022, 0.03, (x, -0.18, z), axis='Y', mat=iron, n=6, smooth=False)
    prism([(-0.28, zc + 0.12), (-0.5, zc + 0.2), (-0.62, zc + 0.36), (-0.52, zc + 0.3), (-0.4, zc + 0.26),
           (-0.28, zc + 0.24)], 0.1, iron2, bevel=0.006)
    # 공이치기: 굽은 발톱
    horn((-0.2, 0, zc + 0.18), (-0.3, 0, zc + 0.52), 0.05, iron, bend=(-0.14, 0, 0.0), n=5, segs=5)
    # 아래 톱날 (총열 밑, 이빨 아래로)
    pts = [(0.4, zc - 0.12), (1.22, zc - 0.14), (1.46, zc - 0.3)]
    x = 1.3
    while x > 0.46:
        pts += [(x, zc - 0.22 - 0.04 * ((x * 7) % 1)), (x - 0.05, zc - 0.17)]
        x -= 0.1
    pts += [(0.44, zc - 0.2)]
    prism(pts, 0.035, blade, bevel=0.004)
    # 방아쇠울 · 방아쇠
    torus(0.1, 0.02, (0.02, 0, zc - 0.28), rot=(90, 0, 0), mat=iron2, sq=1.25)
    horn((0.0, 0, zc - 0.17), (-0.05, 0, zc - 0.33), 0.025, iron2, bend=(0.04, 0, 0), n=5, segs=3)
    # 손잡이: 넓적다리뼈 (마디 둘) 비스듬히 아래 뒤로
    g0, g1 = Vector((-0.2, 0, zc - 0.12)), Vector((-0.58, 0, zc - 0.84))
    limb(tuple(g0), tuple(g1), 0.085, 0.07, bone, n=8)
    chunk(tuple(g0 + Vector((0.0, 0, 0.0))), (0.2, 0.2, 0.16), bone, rot=(0, 28, 0))
    # 가죽 감기 (넷) + 늘어진 끈
    d = (g1 - g0).normalized()
    for t in (0.2, 0.36, 0.52, 0.68):
        c = g0.lerp(g1, t)
        limb(tuple(c - d * 0.035), tuple(c + d * 0.035), 0.098, 0.098, leather, n=8)
    c = g0.lerp(g1, 0.68)
    prism([(c.x + 0.02, c.z), (c.x + 0.07, c.z - 0.02), (c.x + 0.12, c.z - 0.34), (c.x + 0.08, c.z - 0.42),
           (c.x + 0.05, c.z - 0.3)], 0.02, leather, y=-0.1, bevel=0)
    prism([(c.x + 0.06, c.z), (c.x + 0.1, c.z - 0.02), (c.x + 0.22, c.z - 0.24), (c.x + 0.18, c.z - 0.28)],
          0.02, leather, y=-0.1, bevel=0)
    # 해골 머리 (손잡이 끝)
    b0 = _snap()
    skull((bone, hole))
    _xf_new(b0, loc=tuple(g1 + Vector((-0.04, 0, -0.12))), ry=-14, rz=-22, s=0.62)
    # 사슬: 가운데 쇠띠 -> 손잡이 감기
    chain((0.62, -0.05, zc - 0.17), (-0.3, -0.12, zc - 0.36), 0.32, 13, iron2)
    # 넝마: 총열 감은 천 + 피 밴 꼬리
    cyl(0.165, 0.12, (0.1, 0, zc), axis='X', mat=rag, n=8, smooth=False)
    pts = [(0.04, zc - 0.1), (0.18, zc - 0.1), (0.22, zc - 0.36), (0.17, zc - 0.3), (0.15, zc - 0.5),
           (0.11, zc - 0.38), (0.07, zc - 0.62), (0.05, zc - 0.4), (0.0, zc - 0.48)]
    slab(pts, 0.04, blood, y=-0.15, inset=0.2)


# ===================================================================== 소환: 지옥 사냥개
def _body_at(secs, x):
    """loft 단면 (x, z, ry, rz) 사이 보간."""
    for (x0, z0, a0, b0), (x1, z1, a1, b1) in zip(secs, secs[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return (z0 + (z1 - z0) * t, a0 + (a1 - a0) * t, b0 + (b1 - b0) * t)
    x0, z0, a0, b0 = secs[0] if x < secs[0][0] else secs[-1]
    return z0, a0, b0


def _rib(x, zc, ry, rz, mat, back=0.07, r=0.02, k=1.08, side=-1):
    pts = []
    for i in range(9):
        a = math.radians(84 - i * 19)           # 위(등) -> 아래(배)
        pts.append((x - back * (1 - math.sin(a)) * 0.9, side * math.cos(a) * ry * k, zc + math.sin(a) * rz * k))
    tube3(pts, [r * (1 - 0.5 * i / 8) for i in range(9)], mat, n=6, name='rib')


def _leg(pts, radii, mat, knob=None):
    for i in range(len(pts) - 1):
        limb(pts[i], pts[i + 1], radii[i], radii[i + 1], mat, n=7)
    if knob:
        for p, r in zip(pts[1:-1], radii[1:-1]):
            ball(p, r * 1.12, knob, n=8, rings=5)


def _claws(paw, mat, side, fwd=1, n=3, L=0.12):
    px, py, pz = paw
    for i in range(n):
        dy = (i - (n - 1) / 2) * 0.035
        horn((px, py + dy, pz + 0.01), (px + fwd * L, py + dy * 1.4, pz - 0.035), 0.018, mat,
             bend=(0, 0, 0.03), n=5, segs=3)


def arm_su_wolf():
    # 굶주린 지옥 사냥개: 허리가 꺾일 만큼 마른 몸 · 튀어나온 갈비와 등뼈 · 너덜한 갈기,
    # 가죽 벗겨진 주둥이뼈, 쩍 벌린 턱에 바늘 이빨, 눈 여섯
    hide = toon('hide', '#aea99e', kind='fur', soft=True)
    hide_d = toon('hide_d', '#7f7a72', kind='fur', soft=True)
    mane = toon('mane', '#6a665e', kind='fur')
    bone = toon('bone', '#f0ebde', kind='bone', soft=True)
    tooth = toon('tooth', '#ffffff', flag='white')
    gum = toon('gum', '#8a7a70', flag='blood', soft=True)
    hole = toon('hole', INK, flag='ink', ao=False)
    claw = toon('claw', '#4a4640')
    eye = glow('eye', '#ffffff')
    secs = [(-0.88, 0.9, 0.05, 0.05), (-0.76, 0.92, 0.12, 0.13), (-0.6, 0.9, 0.115, 0.125),
            (-0.4, 0.86, 0.07, 0.08), (-0.18, 0.82, 0.11, 0.16), (0.04, 0.8, 0.14, 0.22),
            (0.22, 0.84, 0.135, 0.18), (0.36, 0.9, 0.1, 0.12)]
    # 먼 다리
    _leg([(0.2, 0.12, 0.78), (0.1, 0.13, 0.46), (0.2, 0.13, 0.18), (0.12, 0.13, 0.03)],
         [0.07, 0.04, 0.03, 0.026], hide_d, knob=hide_d)
    _claws((0.12, 0.13, 0.03), claw, 1, fwd=1)
    _leg([(-0.74, 0.12, 0.88), (-0.56, 0.13, 0.58), (-0.9, 0.13, 0.34), (-0.84, 0.13, 0.03)],
         [0.1, 0.045, 0.03, 0.026], hide_d, knob=hide_d)
    _claws((-0.84, 0.13, 0.03), claw, 1, fwd=1)
    # 몸
    loft([((x, 0, z), a, b) for x, z, a, b in secs], hide, n=10, smooth=True)
    # 등뼈 마디 (등 위로 튀어나온 가시)
    x = -0.84
    while x < 0.4:
        z, a, b = _body_at(secs, x)
        h = 0.04 + 0.07 * abs(math.sin(x * 13.7)) * (1.2 if -0.2 < x < 0.3 else 0.7)
        lean = 0.02 + 0.05 * abs(math.cos(x * 7.1))
        horn((x, 0, z + b * 0.85), (x - lean, 0, z + b + h), 0.026, bone, n=5, segs=3)
        x += 0.06 + 0.03 * abs(math.sin(x * 5.3))
    # 갈비 (카메라 쪽, 몸보다 바깥)
    for xr in (-0.26, -0.16, -0.06, 0.04, 0.13, 0.22):
        z, a, b = _body_at(secs, xr)
        _rib(xr, z, a, b, bone, back=0.06, r=0.022, k=1.07)
    # 갈기: 어깨 · 목 위 너덜한 털 조각 (뒤 위로 뻗음)
    rnd = random.Random(7)
    # 갈기: 목 · 어깨 위 너덜한 털 가닥 (얇은 조각 여럿, 뒤 위로)
    for i in range(16):
        bx = 0.06 + i * 0.034 + rnd.uniform(-0.02, 0.02)
        z, a, b = _body_at(secs, min(bx, 0.36))
        bz = (z + b * 0.7) if bx < 0.36 else 0.9 - (bx - 0.36) * 0.5
        y = rnd.uniform(-0.1, 0.1)
        L = 0.2 + rnd.uniform(-0.05, 0.1) - abs(bx - 0.3) * 0.15
        ang = math.radians(145 + rnd.uniform(-14, 14))
        shard((bx, y, bz), ang, L, 0.06, mane)
    # 배 밑 · 목 밑 늘어진 털 가닥
    for i in range(12):
        bx = -0.3 + i * 0.075 + rnd.uniform(-0.02, 0.02)
        z, a, b = _body_at(secs, min(bx, 0.36))
        bz = z - b * 0.8
        shard((bx, rnd.uniform(-0.09, 0.06), bz), math.radians(-105 + rnd.uniform(-12, 12)),
              0.1 + rnd.uniform(0, 0.12), 0.05, mane)
    # 꼬리: 마른 뼈 줄 + 끝 털 누더기
    tp = spline([(-0.84, 0, 0.94), (-0.98, 0, 1.06), (-1.02, 0, 1.26), (-0.92, 0, 1.4), (-0.78, 0, 1.44)], 4)
    tube3(tp, [0.045 - 0.03 * i / (len(tp) - 1) for i in range(len(tp))], hide_d, n=7)
    for p in tp[2::2]:
        horn((p.x, p.y, p.z), (p.x - 0.06, p.y, p.z + 0.03), 0.018, bone, n=4, segs=2)
    for k in range(5):
        p = tp[-1 - k]
        shard((p.x, rnd.uniform(-0.03, 0.03), p.z), math.radians(70 + k * 25 + rnd.uniform(-10, 10)),
              0.1 + 0.05 * (k % 3), 0.035, mane)
    # 목 · 머리 (낮게 앞으로 내밈): 늑대 머리뼈 모양 껍질 (이마 · 긴 주둥이), 아래턱은 크게 벌어짐
    limb((0.3, 0, 0.88), (0.6, 0, 0.76), 0.11, 0.08, hide, n=8)
    def sym(pts):
        out = []
        for x, y, z in pts:
            out += [(x, y, z), (x, -y, z)] if y else [(x, 0, z)]
        return out
    hull(sym([(0.52, 0.08, 0.84), (0.52, 0.07, 0.68), (0.68, 0.115, 0.9), (0.72, 0.115, 0.69),
              (0.86, 0.075, 0.8), (0.88, 0.07, 0.66), (1.06, 0.04, 0.72), (1.07, 0.035, 0.65), (1.11, 0, 0.69)]),
         hide)
    # 주둥이 위 가죽이 찢겨 드러난 뼈 (위 잇몸 줄) + 코
    limb((0.76, -0.06, 0.675), (1.06, -0.03, 0.645), 0.022, 0.014, gum, n=6)
    ball((1.1, -0.0, 0.705), 0.03, hide_d, n=8, rings=5)
    # 아래턱
    limb((0.64, 0, 0.66), (0.99, 0, 0.41), 0.06, 0.024, hide, n=8, sq=(1.3, 0.75))
    limb((0.68, -0.05, 0.62), (0.96, -0.03, 0.44), 0.02, 0.012, gum, n=6)
    # 입 속 (먹)
    hull(sym([(0.72, 0.045, 0.69), (1.02, 0.025, 0.655), (0.93, 0.025, 0.46), (0.7, 0.045, 0.62)]), hole)
    # 이빨: 위 · 아래 바늘 (너무 많게, 양쪽)
    for y in (-0.055, 0.045):
        for i in range(9):
            t = i / 8
            bx, bz = 0.76 + 0.29 * t, 0.675 - 0.03 * t
            L = 0.06 + 0.06 * ((i * 37) % 5) / 4
            horn((bx, y, bz), (bx - 0.012, y, bz - L), 0.012, tooth, n=4, segs=2)
        for i in range(8):
            t = i / 7
            bx, bz = 0.71 + 0.25 * t, 0.62 - 0.19 * t
            L = 0.05 + 0.05 * ((i * 53) % 5) / 4
            horn((bx, y, bz), (bx + 0.03, y, bz + L), 0.011, tooth, n=4, segs=2)
    # 눈 다섯 (먹 틈 안 흰 점, 이마 옆 줄지어)
    for ex, ez in ((0.6, 0.8), (0.665, 0.81), (0.73, 0.8), (0.69, 0.765), (0.79, 0.775)):
        limb((ex - 0.022, -0.11, ez + 0.007), (ex + 0.022, -0.11, ez - 0.007), 0.013, 0.009, hole, n=6)
        ball((ex + 0.004, -0.122, ez), 0.007, eye, n=6, rings=4)
    # 귀: 뒤로 눕힌, 찢긴
    for y in (-0.08, 0.08):
        slab([(0.56, 0.84), (0.66, 0.88), (0.5, 0.97), (0.36, 1.06), (0.4, 0.99), (0.43, 0.94)],
             0.025, hide_d, y=y, inset=0.25)
    # 가까운 다리 (앞다리는 앞으로 덮침, 뒷다리는 박차고)
    _leg([(0.24, -0.13, 0.8), (0.36, -0.15, 0.5), (0.58, -0.15, 0.3), (0.72, -0.15, 0.1)],
         [0.08, 0.042, 0.032, 0.026], hide, knob=hide)
    _claws((0.72, -0.15, 0.1), claw, -1, fwd=1, L=0.14)
    _leg([(-0.72, -0.13, 0.88), (-0.48, -0.15, 0.6), (-0.82, -0.15, 0.34), (-0.68, -0.15, 0.03)],
         [0.11, 0.05, 0.032, 0.026], hide, knob=hide)
    _claws((-0.68, -0.15, 0.03), claw, -1, fwd=1)
    ground(-1.15, 0.85, -0.45, 0.4)


# ===================================================================== 소환: 썩은 비룡
def _wing(S, E, W, tips, root_back, y, bone, memb, rnd, rips=True):
    """S 어깨 · E 팔꿈치 · W 손목 · tips 손가락 끝들 (XZ), root_back 몸 쪽 뒤 끝. 막은 찢김."""
    def P(p):
        return (p[0], y, p[1])
    # 팔뼈
    limb(P(S), P(E), 0.06, 0.045, bone, n=7)
    limb(P(E), P(W), 0.045, 0.034, bone, n=7)
    ball(P(E), 0.055, bone, n=8, rings=5)
    ball(P(W), 0.045, bone, n=8, rings=5)
    # 엄지 발톱 (손목 앞)
    horn(P(W), (W[0] + 0.14, y, W[1] + 0.08), 0.03, bone, bend=(0.02, 0, 0.05), n=5, segs=4)
    # 손가락뼈 (마디 하나씩)
    for tp in tips:
        mid = ((W[0] + tp[0]) / 2 + 0.03, (W[1] + tp[1]) / 2 + 0.05)
        limb(P(W), P(mid), 0.038, 0.028, bone, n=6)
        ball(P(mid), 0.034, bone, n=6, rings=4)
        horn(P(mid), P(tp), 0.028, bone, n=5, segs=3)
    # 막: 앞 가장자리(S-E-W) ~ 첫 손가락, 손가락 사이, 마지막 손가락 ~ 몸
    edges = [E] + list(tips) + [root_back]
    last = len(edges) - 2
    for i in range(len(edges) - 1):
        a, b = edges[i], edges[i + 1]
        # 손가락 사이 뒷가장자리: 안으로 파인 호 + 찢김
        pts = [W, a]
        n = 6
        for k in range(1, n):
            t = k / n
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            # 안쪽 (손목 쪽) 으로 파임
            dx, dz = W[0] - x, W[1] - z
            dep = 0.26 * math.sin(math.pi * t) + rnd.uniform(-0.03, 0.05)
            pts.append((x + dx * dep, z + dz * dep))
        pts.append(b)
        if rips and i in (1, 3):
            # 찢김: 가장자리 가운데에서 손목 쪽으로 V 홈
            m = len(pts) // 2 + 1
            x, z = pts[m]
            dx, dz = W[0] - x, W[1] - z
            pts = pts[:m] + [(x + dx * 0.45, z + dz * 0.45), (x + dx * 0.05 + 0.03, z + dz * 0.05)] + pts[m + 1:]
        if i == last:
            pts = pts + [S, E]   # 마지막 막은 몸 · 어깨 · 팔꿈치까지
        prism(pts, 0.012, memb, y=y, bevel=0)


def arm_dragon():
    # 굶은 비룡: 갈비가 드러난 가는 몸, 긴 S 자 목에 해골 같은 머리 (뒤로 휜 뿔 · 벌린 턱),
    # 찢긴 막 날개 둘을 위로 치켜듦 (뼈는 희고 막은 어둡게), 등과 꼬리를 따라 뼈 가시, 꼬리 끝 미늘
    hide = toon('dhide', '#bdb8ad', kind='flesh', soft=True)
    hide_d = toon('dhide_d', '#8c877e', kind='flesh', soft=True)
    memb = toon('memb', '#bab5aa', kind='cloth', tex=1.0, rad=(0.2, 2.24, 0.25, 1.25, 0.62))
    memb_f = toon('memb_f', '#6e6a63', kind='cloth', tex=1.0, rad=(0.5, 2.18, 0.2, 0.8, 0.4))
    bone = toon('dbone', '#f0ebde', kind='bone', soft=True)
    spike = toon('spike', '#e4dfd2', kind='bone')
    spike_f = toon('spike_f', '#a8a397', kind='bone')
    tooth = toon('dtooth', '#ffffff', flag='white')
    hole = toon('dhole', INK, flag='ink', ao=False)
    gum = toon('dgum', '#8a7a70', flag='blood', soft=True)
    claw = toon('dclaw', '#4a4640')
    eye = glow('deye', '#ffffff')
    rnd = random.Random(11)
    # 먼 날개 (뒤, 앞쪽으로 치켜들어 가까운 날개 오른쪽 위로 삐져나옴)
    _wing((0.18, 1.14), (0.06, 1.62), (0.5, 2.18), [(0.34, 2.66), (-0.02, 2.74), (-0.38, 2.5), (-0.5, 2.02)],
          (-0.3, 1.2), 0.24, spike_f, memb_f, rnd)
    # 먼 다리
    _leg([(-0.5, 0.12, 0.74), (-0.3, 0.13, 0.46), (-0.48, 0.13, 0.22), (-0.38, 0.13, 0.03)],
         [0.1, 0.05, 0.035, 0.03], hide_d, knob=hide_d)
    _claws((-0.38, 0.13, 0.03), claw, 1, fwd=1, L=0.1)
    # 꼬리 (뒤로 길게, 아래로 휘었다 올라감)
    tp = spline([(-0.62, 0, 0.78), (-0.92, 0, 0.6), (-1.18, 0, 0.34), (-1.46, 0, 0.24), (-1.7, 0, 0.34),
                 (-1.84, 0, 0.5)], 5)
    nT = len(tp)
    tube3(tp, [0.1 * (1 - i / (nT - 1)) ** 1.1 + 0.012 for i in range(nT)], hide, n=8)
    for i, p in enumerate(tp[1:-2:2]):
        j = 1 + 2 * i
        r = 0.1 * (1 - j / (nT - 1)) ** 1.1 + 0.012
        d = (tp[j + 1] - tp[j - 1]).normalized()
        up = Vector((-d.z, 0, d.x))
        if up.z < 0:
            up = -up
        horn(tuple(p + up * r * 0.7), tuple(p + up * (r + 0.08) - d * 0.06), 0.024, spike, n=4, segs=2)
    # 꼬리 끝 미늘
    e = tp[-1]
    slab([(e.x + 0.02, e.z - 0.02), (e.x - 0.06, e.z + 0.2), (e.x - 0.02, e.z + 0.08), (e.x - 0.18, e.z + 0.13),
          (e.x - 0.06, e.z - 0.02), (e.x - 0.16, e.z - 0.15), (e.x - 0.02, e.z - 0.06)], 0.04, spike, inset=0.2)
    # 몸: 가슴이 높고 배가 홀쭉
    secs = [(-0.7, 0.76, 0.1, 0.11), (-0.52, 0.76, 0.14, 0.15), (-0.32, 0.8, 0.085, 0.095),
            (-0.1, 0.9, 0.13, 0.17), (0.1, 1.0, 0.16, 0.22), (0.26, 1.08, 0.13, 0.16), (0.36, 1.14, 0.09, 0.1)]
    loft([((x, 0, z), a, b) for x, z, a, b in secs], hide, n=10, smooth=True)
    for xr in (-0.24, -0.14, -0.04, 0.06, 0.15):
        z, a, b = _body_at(secs, xr)
        _rib(xr, z, a, b, bone, back=0.06, r=0.02, k=1.07)
    # 등 가시
    x = -0.66
    while x < 0.34:
        z, a, b = _body_at(secs, x)
        h = 0.07 + 0.05 * math.sin(x * 11) ** 2
        horn((x, 0, z + b * 0.85), (x - 0.05, 0, z + b + h), 0.03, spike, n=4, segs=2)
        x += 0.09
    # 목: S 자 (위로 솟았다 앞 아래로)
    npts = spline([(0.32, 0, 1.12), (0.5, 0, 1.36), (0.62, 0, 1.6), (0.8, 0, 1.74), (1.0, 0, 1.7)], 5)
    nN = len(npts)
    tube3(npts, [0.095 - 0.045 * i / (nN - 1) for i in range(nN)], hide, n=8)
    for i in range(1, nN - 2, 2):
        p = npts[i]
        d = (npts[i + 1] - npts[i - 1]).normalized()
        up = Vector((-d.z, 0, d.x))
        if up.z < 0:
            up = -up
        r = 0.095 - 0.045 * i / (nN - 1)
        horn(tuple(p + up * r * 0.7), tuple(p + up * (r + 0.07) - d * 0.06), 0.022, spike, n=4, segs=2)
    # 머리: 해골 같은 길쭉한 머리 (이마 혹 · 긴 주둥이) + 반쯤 벌린 턱
    hx, hz = 1.0, 1.7
    def sym(pts):
        out = []
        for x, y, z in pts:
            out += [(x, y, z), (x, -y, z)] if y else [(x, 0, z)]
        return out
    hull(sym([(hx - 0.1, 0.07, hz + 0.08), (hx - 0.1, 0.06, hz - 0.06), (hx + 0.06, 0.1, hz + 0.1),
              (hx + 0.08, 0.1, hz - 0.06), (hx + 0.24, 0.06, hz + 0.03), (hx + 0.24, 0.06, hz - 0.08),
              (hx + 0.46, 0.035, hz - 0.06), (hx + 0.46, 0.03, hz - 0.12), (hx + 0.5, 0, hz - 0.09)]), bone)
    # 아래턱 (벌어짐)
    limb((hx - 0.04, 0, hz - 0.06), (hx + 0.4, 0, hz - 0.3), 0.05, 0.02, bone, n=8, sq=(1.3, 0.8))
    # 입 속 (먹)
    hull(sym([(hx + 0.06, 0.04, hz - 0.07), (hx + 0.44, 0.022, hz - 0.115), (hx + 0.36, 0.022, hz - 0.27),
              (hx + 0.04, 0.04, hz - 0.1)]), hole)
    limb((hx + 0.08, -0.05, hz - 0.09), (hx + 0.44, -0.028, hz - 0.12), 0.016, 0.01, gum, n=6)
    for y in (-0.045, 0.035):
        for i in range(8):
            t = i / 7
            bx, bz = hx + 0.1 + 0.33 * t, hz - 0.085 - 0.035 * t
            horn((bx, y, bz), (bx - 0.008, y, bz - 0.05 - 0.035 * (i % 2)), 0.01, tooth, n=4, segs=2)
        for i in range(6):
            t = i / 5
            bx, bz = hx + 0.08 + 0.26 * t, hz - 0.11 - 0.15 * t
            horn((bx, y, bz), (bx + 0.02, y, bz + 0.045 + 0.02 * (i % 2)), 0.009, tooth, n=4, segs=2)
    # 눈: 깊은 틈 셋 (이마 옆)
    for ex, ez in ((hx + 0.06, hz + 0.04), (hx + 0.14, hz + 0.02), (hx - 0.02, hz + 0.02)):
        limb((ex - 0.02, -0.1, ez + 0.006), (ex + 0.02, -0.1, ez - 0.006), 0.012, 0.008, hole, n=6)
        ball((ex + 0.004, -0.112, ez), 0.007, eye, n=6, rings=4)
    # 뿔: 뒤로 휜 긴 뿔 둘 + 턱 밑 가시
    horn((hx - 0.06, -0.06, hz + 0.06), (hx - 0.5, -0.08, hz + 0.26), 0.045, spike, bend=(0.04, 0, 0.17),
         n=6, segs=7)
    horn((hx - 0.04, 0.06, hz + 0.07), (hx - 0.42, 0.08, hz + 0.36), 0.04, spike, bend=(0.02, 0, 0.14),
         n=6, segs=7)
    for k in range(3):
        horn((hx - 0.06 + k * 0.05, -0.05, hz - 0.08), (hx - 0.16 + k * 0.04, -0.08, hz - 0.2 - 0.03 * k), 0.018,
             spike, n=4, segs=2)
    # 가까운 다리 (웅크림, 긴 발톱)
    _leg([(-0.48, -0.12, 0.74), (-0.22, -0.15, 0.5), (-0.44, -0.15, 0.22), (-0.3, -0.15, 0.03)],
         [0.11, 0.055, 0.037, 0.03], hide, knob=hide)
    _claws((-0.3, -0.15, 0.03), claw, -1, fwd=1, L=0.13)
    # 가까운 날개 (앞, 뒤 위로 크게 펼침)
    _wing((0.1, 1.1), (-0.14, 1.6), (0.2, 2.24), [(-0.26, 2.62), (-0.86, 2.4), (-1.22, 1.86), (-1.04, 1.22)],
          (-0.56, 0.86), -0.2, bone, memb, rnd)
    ground(-1.3, 0.6, -0.45, 0.4)


# ===================================================================== c11 4차: 펜에 딱 맞는 무기 넷
# 카드 컷 (땅 그림자 · 먹 튐 · 움직임 선 포함) / 판 컷 (C11_CUT=board: 대상만, 잔 장식 줄이고 꽉 차게)
import os
from mathutils import Matrix, Euler

BOARD = os.environ.get('C11_CUT') == 'board'


def _orient(t, n):
    """X' = t (긴 축), Z' = n (고리 면의 법선) 인 회전 (Euler XYZ 도)."""
    t = Vector(t).normalized()
    n = (Vector(n) - t * Vector(n).dot(t)).normalized()
    b = n.cross(t)
    M = Matrix((t, b, n)).transposed()
    return tuple(math.degrees(a) for a in M.to_euler('XYZ'))


def chain3(ctrl, mat, R=0.05, r=0.014, k=8, twist=(0, 1, 0)):
    """3D 곡선을 따라가는 사슬 (고리마다 90도 엇갈림)."""
    P = spline(ctrl, k)
    # 호 길이 따라 고리 놓기
    seg = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
    step = R * 2.1
    acc, out = 0.0, []
    for a, b in seg:
        L = (b - a).length
        while acc <= L:
            out.append((a.lerp(b, acc / L), (b - a).normalized()))
            acc += step
        acc -= L
    for i, (p, t) in enumerate(out):
        n0 = Vector(twist)
        n1 = t.cross(n0)
        nrm = n0 if i % 2 == 0 else n1
        torus(R, r, tuple(p), rot=_orient(t, nrm), mat=mat, n=10, m=5, sq=1.45, name='link')


def _xf_rot(before, rx=0.0, ry=0.0, rz=0.0):
    M = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
         @ Matrix.Rotation(math.radians(rx), 4, 'X'))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def _arc_pts(cx, cz, rad, a0, a1, n=12, y=0.0):
    return [(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y,
             cz + rad * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _stroke(pts, r, mat, n=5):
    """가늘어지는 먹 획 (움직임 선 · 번개)."""
    m = len(pts)
    return tube3(pts, [r * (0.35 + 0.65 * math.sin(math.pi * (i + 0.5) / m)) for i in range(m)], mat, n=n,
                 name='stroke')


# ------------------------------------------------------------------ 갑옷 코뿔소 (뒤러 판화)
def arm_rhino():
    plate = toon('rplate', '#c4bfb2', kind='leather', soft=True, tex=0.7)
    plate2 = toon('rplate2', '#aaa598', kind='leather', soft=True, tex=0.9)
    hide = toon('rhide', '#a29d91', kind='leather', soft=True, tex=1.2)
    legm = toon('rleg', '#97928a', kind='leather', soft=True, tex=1.5)
    hornm = toon('rhorn', '#ddd7c9', kind='bone', soft=True)
    rivet = toon('rrivet', '#ece7da', ao=False)
    hole = toon('rhole', INK, flag='ink', ao=False)
    eye = glow('reye', '#ffffff')
    # 몸통: 무겁고 둥근 통
    secs = [(-1.02, 0.9, 0.14, 0.16), (-0.94, 0.9, 0.3, 0.34), (-0.72, 0.92, 0.39, 0.43), (-0.3, 0.9, 0.41, 0.45),
            (0.1, 0.93, 0.41, 0.47), (0.42, 0.92, 0.36, 0.42), (0.62, 0.86, 0.25, 0.3)]
    loft([((x, 0, z), a, b) for x, z, a, b in secs], hide, n=14, smooth=True)

    def shell(x0, x1, k, mat, lip=1.09):
        ss = []
        n = 6
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            z, a, b = _body_at(secs, x)
            f = k * (lip if i in (0, n) else 1.0)
            ss.append(((x, 0, z + 0.01), a * f, b * f))
        loft(ss, mat, n=16, smooth=True, cap=False)
        # 가장자리 리벳 (카메라 쪽 · 위쪽 반)
        for x in (x0, x1):
            z, a, b = _body_at(secs, x)
            for j in range(9):
                ang = math.radians(100 + j * 17)
                ball((x + (0.02 if x == x0 else -0.02), math.cos(ang) * a * k * lip * 1.02,
                      z + 0.01 + math.sin(ang) * b * k * lip * 1.02), 0.026, rivet, n=6, rings=4)
    shell(-0.02, 0.58, 1.07, plate)          # 어깨 방패
    shell(-0.46, -0.04, 1.04, plate2, 1.05)  # 안장
    shell(-1.0, -0.44, 1.07, plate)          # 엉덩이 방패
    # 목 주름 (겹친 가죽 고리 셋)
    for i, x in enumerate((0.6, 0.68, 0.76)):
        z = 0.84 - i * 0.05
        loft([((x - 0.04, 0, z), 0.25 - i * 0.02, 0.29 - i * 0.025), ((x + 0.02, 0, z - 0.02), 0.27 - i * 0.02,
              0.31 - i * 0.025), ((x + 0.06, 0, z - 0.03), 0.22 - i * 0.02, 0.26 - i * 0.02)], hide, n=12,
             smooth=True)
    # 머리: 낮게 숙여 들이받음
    hp = spline([(0.72, 0, 0.8), (0.92, 0, 0.66), (1.12, 0, 0.52), (1.3, 0, 0.42), (1.4, 0, 0.38)], 3)
    nh = len(hp)
    tube3(hp, [0.26 - 0.17 * (i / (nh - 1)) ** 0.9 for i in range(nh)], hide, n=12)
    # 입 금 · 콧구멍
    limb((1.04, -0.14, 0.42), (1.38, -0.07, 0.33), 0.012, 0.008, hole, n=5)
    ball((1.36, -0.09, 0.42), 0.025, hole, n=6, rings=4)
    # 뿔: 크게 위로 휜 코뿔 + 뒤에 작은 뿔
    horn((1.28, 0, 0.5), (1.52, 0, 1.04), 0.13, hornm, bend=(-0.14, 0, -0.02), n=8, segs=8)
    horn((1.06, 0, 0.66), (1.12, 0, 0.86), 0.06, hornm, bend=(-0.03, 0, 0), n=6, segs=4)
    # 뒤러의 등 뿔 (어깨 위 꼬인 작은 뿔)
    horn((0.34, 0, 1.36), (0.6, 0, 1.6), 0.05, hornm, bend=(-0.08, 0, 0.06), n=6, segs=6)
    # 눈 (주름 속 먹 + 흰 점)
    limb((0.9, -0.2, 0.68), (0.98, -0.18, 0.66), 0.024, 0.016, hole, n=6)
    ball((0.95, -0.215, 0.672), 0.009, eye, n=6, rings=4)
    # 귀
    for y in (-0.13, 0.13):
        slab([(0.74, 0.98), (0.8, 1.0), (0.7, 1.18), (0.62, 1.2), (0.66, 1.08)], 0.04, hide, y=y, inset=0.3)
    # 다리: 굵은 기둥, 무릎 비늘 혹, 발가락 셋
    def leg(P, rs, y, mat):
        for (a, ra), (b, rb) in zip(zip(P, rs), zip(P[1:], rs[1:])):
            limb((a[0], y, a[1]), (b[0], y, b[1]), ra, rb, mat, n=10)
        for (a, ra) in list(zip(P, rs))[1:-1]:
            ball((a[0], y, a[1]), ra * 1.12, mat, n=10, rings=6)
        fx, fz = P[-1]
        ball((fx, y, fz + 0.03), rs[-1] * 1.15, mat, n=10, rings=6)
        for k in (-1, 0, 1):
            ball((fx + 0.1, y + k * 0.07, fz + 0.0), 0.045, hornm, n=6, rings=4)
    leg([(-0.66, 0.85), (-0.56, 0.42), (-0.6, 0.06)], [0.2, 0.13, 0.12], 0.2, legm)
    leg([(0.24, 0.8), (0.12, 0.4), (0.18, 0.06)], [0.19, 0.12, 0.11], 0.2, legm)
    leg([(-0.7, 0.82), (-0.86, 0.44), (-1.06, 0.1)], [0.21, 0.135, 0.12], -0.21, hide)
    leg([(0.34, 0.78), (0.56, 0.42), (0.7, 0.1)], [0.2, 0.13, 0.12], -0.21, hide)
    # 꼬리 + 술
    tp = spline([(-0.98, 0, 1.0), (-1.1, 0, 0.88), (-1.14, 0, 0.66)], 3)
    tube3(tp, [0.045, 0.04, 0.035, 0.03, 0.026, 0.022, 0.02][:len(tp)], hide, n=6)
    e = tp[-1]
    for k in range(4):
        shard((e.x, -0.02 + k * 0.01, e.z), math.radians(-100 + k * 12), 0.12, 0.03, hide, depth=0.015)
    if not BOARD:
        # 박차는 뒷발 흙 (먹 덩이) + 땅
        rnd = random.Random(2)
        for k in range(7):
            ball((-1.2 - rnd.uniform(0, 0.25), -0.1 + rnd.uniform(-0.1, 0.1), 0.05 + rnd.uniform(0, 0.12)),
                 rnd.uniform(0.018, 0.04), hole, n=6, rings=4)
        ground(-1.5, 1.6, -0.55, 0.5)


# ------------------------------------------------------------------ 닻 (내리꽂힘)
def arm_a_anchor():
    iron = toon('airon', '#bdb8ad', kind='metal', tex=1.3, spec=0.45, band=False)
    iron2 = toon('airon2', '#9d988f', kind='metal', tex=1.5, spec=0.3, band=False)
    wood = toon('awood', '#a39a8a', kind='fur', tex=1.2)
    hole = toon('ahole', INK, flag='ink', ao=False)
    b0 = _snap()
    # 자루 (조금 굵게, 아래로 가며 넓어짐)
    limb((0, 0, 0.22), (0, 0, 1.78), 0.115, 0.085, iron, n=8)
    ball((0, 0, 0.2), 0.13, iron, n=10, rings=6)
    # 팔: 아래로 처진 호, 끝에 갈고리 손바닥
    C, R = (0.0, 0.92), 0.72
    for sg in (-1, 1):
        pts = []
        for i in range(13):
            th = math.radians(i * 72 / 12)
            pts.append((sg * R * math.sin(th), 0, C[1] - R * math.cos(th)))
        tube3(pts, [0.115 - 0.045 * i / 12 for i in range(13)], iron, n=8)
        def P(deg, rr=R):
            th = math.radians(deg)
            return (sg * rr * math.sin(th), C[1] - rr * math.cos(th))
        a_, b_, c_, d_ = P(40, R + 0.27), P(84, R + 0.03), P(74, R - 0.11), P(36, R - 0.07)
        tip = (P(86)[0] + sg * 0.04, P(86)[1] + 0.12)
        slab([a_, tip, c_, d_], 0.07, iron2, inset=0.3)
    # 고리 · 쇠고리 받침
    torus(0.14, 0.035, (0, 0, 1.95), rot=(90, 0, 0), mat=iron2, n=14, m=6)
    box((0.2, 0.16, 0.07), (0, 0, 1.79), mat=iron2, bevel=0.01)
    # 나무 가로대 (쇠띠 둘)
    limb((0, -0.62, 1.6), (0, 0.62, 1.6), 0.06, 0.06, wood, n=8)
    for y in (-0.6, 0.6):
        ball((0, y, 1.6), 0.07, iron2, n=8, rings=5)
    for y in (-0.16, 0.16):
        limb((0, y - 0.03, 1.6), (0, y + 0.03, 1.6), 0.072, 0.072, iron2, n=8)
    # 따개비 · 녹 덩이
    rnd = random.Random(5)
    for k in range(6):
        z = rnd.uniform(0.5, 1.4)
        ball((rnd.uniform(-0.03, 0.03), -0.07, z), rnd.uniform(0.02, 0.035), iron2, n=6, rings=4)
    # 사슬: 고리에서 위로 끌려 올라감 (펄럭)
    chain3([(0, 0, 2.06), (0.16, 0, 2.3), (0.1, 0, 2.56), (0.3, 0, 2.78)][:3 if BOARD else 4],
           iron2, R=0.07, r=0.024, twist=(0, 1, 0))
    if not BOARD:
        # 내리꽂힐 때 떨어지는 물 · 먹 튐 (아래) + 빠르기 선 (위로 그은 자 선)
        for k, (x, z0, z1) in enumerate(((-0.42, 1.3, 2.5), (-0.28, 1.6, 2.9), (0.3, 1.9, 2.7), (0.46, 1.2, 2.3),
                                         (0.6, 1.5, 2.1))):
            _stroke([(x, -0.2, z0), (x, -0.2, (z0 + z1) / 2), (x, -0.2, z1)], 0.016, hole)
        for k in range(9):
            a = math.radians(200 + k * 17.5)
            r0 = 0.28
            _stroke([(math.cos(a) * r0, -0.15, 0.02 + math.sin(a) * 0.05 + 0.04),
                     (math.cos(a) * (r0 + 0.12), -0.15, 0.1 + 0.08 * (k % 3)),
                     (math.cos(a) * (r0 + 0.2), -0.15, 0.2 + 0.1 * (k % 3))], 0.028, hole)
        for k in range(8):
            ball((rnd.uniform(-0.7, 0.7), -0.15, rnd.uniform(0.0, 0.45)), rnd.uniform(0.015, 0.035), hole, n=6,
                 rings=4)
    # 내리꽂힘: 살짝 기울임
    _xf_new(b0, ry=-14 if not BOARD else -10)


# ------------------------------------------------------------------ 회전톱 (녹슨 둥근 톱날)
def arm_saw():
    steel = toon('ssteel', '#c8c4bb', kind='metal', tex=1.1, spec=0.5, band=False, rad=(-0.7, 0.7, 0.4, 2.0, 0.7))
    steel2 = toon('ssteel2', '#a8a49c', kind='metal', tex=1.4, spec=0.35, band=False, rad=(-0.5, 0.5, 0.2, 1.3, 0.6))
    hole = toon('shole', INK, flag='ink', ao=False)
    blood = toon('sblood', '#6d625c', flag='blood', kind='cloth')
    rnd = random.Random(9)
    b0 = _snap()
    N = 24
    pts = []
    for i in range(N):
        a0 = 2 * math.pi * i / N
        st = 2 * math.pi / N
        chip = rnd.random()
        rt = 1.2 if chip > 0.22 else 1.07
        tipa = a0 + 0.62 * st
        pts.append((math.cos(a0) * 0.98, math.sin(a0) * 0.98))
        pts.append((math.cos(a0 + 0.35 * st) * 1.04, math.sin(a0 + 0.35 * st) * 1.04))
        if chip < 0.12:   # 이 빠진 자리: 끝이 뭉툭하게 부러짐
            pts.append((math.cos(tipa - 0.1 * st) * 1.06, math.sin(tipa - 0.1 * st) * 1.06))
            pts.append((math.cos(tipa + 0.05 * st) * 1.04, math.sin(tipa + 0.05 * st) * 1.04))
        else:
            pts.append((math.cos(tipa) * rt, math.sin(tipa) * rt))
        pts.append((math.cos(a0 + 0.8 * st) * 0.9, math.sin(a0 + 0.8 * st) * 0.9))
    prism(pts, 0.04, steel, bevel=0.004)
    # 안쪽 갈아낸 판 (턱 하나 -> 선) · 허브 · 볼트
    cyl(0.74, 0.055, (0, 0, 0), axis='Y', mat=steel2, n=40)
    cyl(0.34, 0.1, (0, 0, 0), axis='Y', mat=steel, n=28, bevel=0.01)
    cyl(0.1, 0.13, (0, 0, 0), axis='Y', mat=hole, n=6, smooth=False)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        cyl(0.04, 0.13, (math.cos(a) * 0.22, 0, math.sin(a) * 0.22), axis='Y', mat=steel2, n=6, smooth=False,
            bevel=0.005)
    # 열 팽창 홈 (톱니 사이에서 안으로 파인 가는 틈 + 끝 구멍)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        c, s = math.cos(a), math.sin(a)
        limb((c * 0.97, -0.04, s * 0.97), (c * 0.8, -0.04, s * 0.8), 0.014, 0.014, hole, n=5)
        cyl(0.035, 0.07, (c * 0.79, 0, s * 0.79), axis='Y', mat=hole, n=10)
    # 녹 · 마른 피 얼룩 (톱니 가 몇 곳)
    for k in range(3):
        a = rnd.uniform(0, 6.28)
        rr = rnd.uniform(0.82, 0.95)
        slab([(math.cos(a + d) * (rr + e), math.sin(a + d) * (rr + e)) for d, e in
              ((-0.12, 0.0), (0.0, 0.12), (0.14, 0.02), (0.05, -0.12))], 0.06, blood, inset=0.1)
    # 회전 획 (톱날 둘레 호를 그은 해칭)
    if not BOARD:
        for g, (a0, a1) in enumerate(((20, 95), (150, 215), (255, 320))):
            for j in range(3):
                rr = 1.3 + j * 0.07
                _stroke(_arc_pts(0, 0, rr, a0 + j * 6, a1 - j * 8, n=14, y=-0.06), 0.017 - j * 0.003, hole)
        # 튀는 쇳가루 (짧은 획)
        for k in range(6):
            a = math.radians(30 + k * 9)
            _stroke([(math.cos(a) * 1.25, -0.06, math.sin(a) * 1.25),
                     (math.cos(a + 0.25) * 1.55, -0.06, math.sin(a + 0.25) * 1.55)], 0.012, hole)
    # 원판은 XZ 면 (카메라 쪽) -> 조금 눕혀 둥근 판이 타원으로 (움직임)
    _xf_rot(b0, rx=-32, rz=-20)


# ------------------------------------------------------------------ 테슬라 탑 (19세기 과학지 판화)
def arm_tesla():
    wood = toon('twood', '#9a9184', kind='fur', tex=1.3)
    copper = toon('tcopper', '#e2dacb' if BOARD else '#cfc6b6', kind='metal', tex=0.6, spec=0.5, band=False, ao=False)
    brass = toon('tbrass', '#d8d2c4', kind='metal', tex=0.5, spec=0.6, band=False)
    dark = toon('tdark', '#6c6760', kind='metal', tex=1.0)
    hole = toon('thole', INK, flag='ink', ao=False)
    arc = toon('tarc', '#ffffff', flag='white', ao=False)
    # 받침 (나무 두 단 + 쇠 발)
    box((1.0, 1.0, 0.16), (0, 0, 0.08), mat=wood, bevel=0.02)
    box((0.78, 0.78, 0.1), (0, 0, 0.21), mat=wood, bevel=0.015)
    for x in (-0.44, 0.44):
        for y in (-0.44, 0.44):
            ball((x, y, 0.0), 0.06, dark, n=8, rings=5)
    # 1차 코일 (넓은 고리 셋) + 기둥 넷
    for k in range(3):
        torus(0.42, 0.024, (0, 0, 0.32 + k * 0.07), mat=copper, n=28, m=6)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        cyl(0.025, 0.26, (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.38), mat=dark, n=6)
    # 2차 코일 기둥: 감은 구리줄 (고리 여럿)
    z0, z1 = 0.3, 1.5
    cyl(0.16, z1 - z0, (0, 0, (z0 + z1) / 2), mat=copper, n=24)
    nw = 10 if BOARD else 18
    for k in range(nw):
        z = z0 + 0.06 + (z1 - z0 - 0.12) * k / (nw - 1)
        w_ = torus(0.168, 0.014 if not BOARD else 0.02, (0, 0, z), mat=copper, n=24, m=5)
        w_['noline'] = True   # 감은 줄은 해칭이 그림 (윤곽선이 겹겹이 쌓여 먹통이 되지 않게)
    cyl(0.21, 0.05, (0, 0, z0 + 0.02), mat=brass, n=24, bevel=0.01)
    cyl(0.21, 0.05, (0, 0, z1), mat=brass, n=24, bevel=0.01)
    cyl(0.05, 0.12, (0, 0, z1 + 0.08), mat=dark, n=10)
    # 꼭대기 도넛 (토로이드) + 작은 공
    torus(0.34, 0.14, (0, 0, 1.68), mat=brass, n=30, m=12)
    ball((0, 0, 1.72), 0.12, brass, n=12, rings=7)
    # 번개 셋 (흰 종이빛, 펜 윤곽) — 도넛 가에서 뻗어 갈라짐
    rnd = random.Random(4)

    def bolt(p0, d, L, segs, r):
        pts = [Vector(p0)]
        d = Vector(d).normalized()
        side = d.cross(Vector((0, 1, 0))).normalized()
        for i in range(segs):
            q = pts[-1] + d * (L / segs) + side * rnd.uniform(-1, 1) * L * 0.13
            pts.append(q)
        o_ = tube3(pts, [r * (1 - 0.75 * i / segs) for i in range(segs + 1)], arc, n=5, name='bolt')
        if BOARD:
            o_['noline'] = True   # 판 컷: 번개는 윤곽 없이 종이빛 흰 획 (작게 봐도 빛으로 읽힘)
        return pts
    for (sx, sz, dx, dz, L) in ((-0.46, 1.66, -1.0, 0.35, 0.95), (0.46, 1.7, 1.0, 0.45, 1.0),
                                (0.2, 1.84, 0.35, 1.0, 0.75)):
        P = bolt((sx, -0.05, sz), (dx, 0, dz), L, 7, 0.06 if BOARD else 0.04)
        if not BOARD:
            j = 3 + rnd.randint(0, 2)
            bolt(tuple(P[j]), (dx + rnd.uniform(-0.6, 0.6), 0, dz - 0.6), L * 0.45, 4, 0.02)
    if not BOARD:
        ground(-0.9, 0.9, -0.8, 0.7)

WEAPONS = {
    'arm_pistol': (arm_pistol, (10, 16), NAVY),
    'arm_su_wolf': (arm_su_wolf, (8, 22), NAVY),
    'arm_dragon': (arm_dragon, (8, 18), NAVY),
    # c11 4차 (카드 / 판 컷 같은 시점)
    'arm_rhino': (arm_rhino, (8, 24), NAVY),
    'arm_a_anchor': (arm_a_anchor, (12, 32), NAVY),
    'arm_saw': (arm_saw, (16, 26), NAVY),
    'arm_tesla': (arm_tesla, (16, 22), NAVY),
}


# ===================================================================== c11 5차 (12-05 전부 굽기): 남은 펜 무기
# 카드 컷 = 대상 + 땅 그림자 · 먹 튐 · 움직임 선, 판 컷 (BOARD) = 대상만 굵게.
def _bolt(p0, d, L, segs, r, mat, rnd, jag=0.13):
    """흰 번개 획 (종이빛). 판 컷에서는 윤곽 없이 굵게."""
    pts = [Vector(p0)]
    d = Vector(d).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized()
    for i in range(segs):
        pts.append(pts[-1] + d * (L / segs) + side * rnd.uniform(-1, 1) * L * jag)
    o_ = tube3(pts, [r * (1 - 0.7 * i / segs) for i in range(segs + 1)], mat, n=5, name='bolt')
    if BOARD:
        o_['noline'] = True
    return pts


def _wheel(cx, y, cz, R, rim, hub, spokes=12, rr=0.04):
    """옆에서 본 바퀴살 바퀴 (XZ 면)."""
    torus(R, rr, (cx, y, cz), rot=(90, 0, 0), mat=rim, n=36, m=6)
    torus(R - rr * 1.6, rr * 0.6, (cx, y, cz), rot=(90, 0, 0), mat=rim, n=36, m=5)
    cyl(R * 0.16, 0.12, (cx, y, cz), axis='Y', mat=hub, n=12, bevel=0.01)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        limb((cx + math.cos(a) * R * 0.14, y, cz + math.sin(a) * R * 0.14),
             (cx + math.cos(a) * (R - rr), y, cz + math.sin(a) * (R - rr)), rr * 0.55, rr * 0.4, rim, n=5)


# ------------------------------------------------------------------ 사냥용 산탄총 (공이치기 둘, 호두나무 개머리)
def arm_shotgun():
    iron = toon('hiron', '#8a8780', kind='metal', spec=0.5)
    iron2 = toon('hiron2', '#5f5c57', kind='metal', spec=0.4)
    plate = toon('hplate', '#c4bfb3', kind='metal', tex=0.6, spec=0.6, band=False)
    walnut = toon('hwal', '#8d8174', kind='fur', tex=1.5)
    hole = toon('hhole', INK, flag='ink', ao=False)
    leather = toon('hleather', '#7a7066', kind='leather')
    zc = 0.5
    # 총열 둘 (위아래) + 위 띠
    for dz in (0.075, -0.075):
        cyl(0.075, 1.72, (1.06, 0, zc + dz), axis='X', mat=iron, n=14)
        cyl(0.048, 0.02, (1.925, -0.0, zc + dz), axis='X', mat=hole, n=12)
    box((1.64, 0.035, 0.035), (1.08, 0, zc + 0.16), mat=iron2, bevel=0.006)
    ball((1.88, 0, zc + 0.19), 0.022, plate, n=8, rings=5)
    # 총열 끝 띠 + 멜빵 고리
    # 앞 손잡이 (나무)
    prism([(0.30, zc - 0.07), (1.0, zc - 0.10), (1.06, zc - 0.16), (0.98, zc - 0.23), (0.34, zc - 0.23)], 0.16,
          walnut, bevel=0.025)
    # 기관부 (밝은 쇠 판, 새긴 소용돌이)
    box((0.38, 0.18, 0.32), (0.12, 0, zc - 0.05), mat=plate, bevel=0.02)
    prism([(-0.26, zc + 0.03), (0.14, zc + 0.05), (0.2, zc - 0.12), (-0.24, zc - 0.17)], 0.02, plate, y=-0.1,
          bevel=0.004)
    if not BOARD:
        _stroke(spline([(-0.16, -0.115, zc - 0.02), (-0.06, -0.115, zc + 0.01), (0.04, -0.115, zc - 0.04),
                        (-0.02, -0.115, zc - 0.1), (-0.1, -0.115, zc - 0.07)], 3), 0.008, hole)
    # 공이치기 둘 (귀처럼 젖힘)
    for y in (-0.06, 0.06):
        horn((-0.1, y, zc + 0.04), (-0.22, y, zc + 0.27), 0.04, iron2, bend=(-0.06, 0, 0.0), n=5, segs=4)
    # 개머리 (호두나무)
    stock = [(-0.04, zc + 0.1), (-0.32, zc + 0.06), (-0.52, zc - 0.03), (-1.12, zc - 0.07), (-1.17, zc - 0.11),
             (-1.13, zc - 0.5), (-0.88, zc - 0.42), (-0.46, zc - 0.29), (-0.3, zc - 0.27), (-0.1, zc - 0.21)]
    prism(stock, 0.16, walnut, bevel=0.03)
    prism([(-1.13, zc - 0.07), (-1.19, zc - 0.09), (-1.19, zc - 0.5), (-1.13, zc - 0.5)], 0.17, iron2, bevel=0.006)
    # 방아쇠울 · 방아쇠 둘
    torus(0.095, 0.017, (0.02, 0, zc - 0.29), rot=(90, 0, 0), mat=iron2, sq=1.4, n=12)
    for x in (-0.01, 0.06):
        horn((x, 0, zc - 0.2), (x - 0.03, 0, zc - 0.33), 0.017, iron2, n=4, segs=2)
    if not BOARD:
        # 가죽 멜빵 (늘어짐)
        sp = spline([(1.32, -0.06, zc - 0.17), (0.8, -0.1, zc - 0.5), (0.0, -0.12, zc - 0.62),
                     (-0.8, -0.1, zc - 0.48)], 4)
        tube3(sp, 0.026, leather, n=6)
        # 총구 연기 (먹 획)
        for k in range(3):
            _stroke(spline([(1.98, -0.1, zc + 0.08 * (k - 1)), (2.15, -0.1, zc + 0.1 * (k - 1) + 0.05),
                            (2.3, -0.1, zc + 0.14 * (k - 1))], 3), 0.014, hole)


# ------------------------------------------------------------------ 개틀링 (크랭크 돌리는 19세기 기관총, 바퀴 포가)
def arm_gatling():
    brass = toon('gbrass', '#cfc9bb', kind='metal', spec=0.6, tex=0.7)
    iron = toon('giron', '#7d7a73', kind='metal', spec=0.5)
    iron2 = toon('giron2', '#5b5853', kind='metal', spec=0.3)
    wood = toon('gwood', '#958a7c', kind='fur', tex=1.3)
    hole = toon('ghole', INK, flag='ink', ao=False)
    zc = 1.06
    # 총열 여섯 (축 둘레)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        y, z = math.cos(a) * 0.12, zc + math.sin(a) * 0.12
        cyl(0.04, 1.42, (0.86, y, z), axis='X', mat=iron, n=8)
        cyl(0.024, 0.02, (1.575, y, z), axis='X', mat=hole, n=8)
    cyl(0.05, 1.42, (0.86, 0, zc), axis='X', mat=iron2, n=8)
    # 고리판 셋
    for x, r in ((1.46, 0.19), (0.86, 0.18), (0.22, 0.21)):
        cyl(r, 0.06, (x, 0, zc), axis='X', mat=brass, n=20, bevel=0.008)
    # 뒤 놋쇠 통 + 꼭지 + 리벳
    box((0.56, 0.44, 0.46), (-0.1, 0, zc), mat=brass, bevel=0.035)
    ball((-0.43, 0, zc), 0.075, brass, n=10, rings=6)
    for x in (-0.3, 0.1):
        for z in (zc - 0.15, zc + 0.15):
            cyl(0.022, 0.03, (x, -0.225, z), axis='Y', mat=iron2, n=6, smooth=False)
    # 탄창 (위로 꽂힌 상자)
    box((0.16, 0.11, 0.46), (0.02, 0, zc + 0.45), rot=(0, -8, 0), mat=iron2, bevel=0.01)
    # 크랭크 (카메라 쪽)
    cyl(0.04, 0.1, (-0.08, -0.27, zc), axis='Y', mat=iron2, n=8)
    box((0.05, 0.04, 0.34), (-0.08, -0.31, zc - 0.14), rot=(0, 18, 0), mat=iron, bevel=0.01)
    cyl(0.035, 0.18, (-0.13, -0.38, zc - 0.29), axis='Y', mat=wood, n=8)
    # 포가: 멍에 · 굴대 · 꼬리 들보
    box((0.42, 0.34, 0.22), (0.3, 0, zc - 0.27), mat=wood, bevel=0.02)
    cyl(0.04, 0.96, (0.3, 0, 0.47), axis='Y', mat=iron2, n=8)
    prism([(0.24, 0.62), (0.42, 0.6), (0.42, 0.44), (-0.6, 0.18), (-1.3, 0.02), (-1.36, 0.1), (-0.6, 0.32)], 0.2,
          wood, bevel=0.02)
    box((0.12, 0.24, 0.06), (-1.3, 0, 0.03), mat=iron2, bevel=0.01)
    # 바퀴 (먼 쪽 · 가까운 쪽)
    if not BOARD:
        _wheel(0.3, 0.44, 0.47, 0.47, wood, iron2)
    _wheel(0.3, -0.44, 0.47, 0.47, wood, iron2, rr=0.045 if not BOARD else 0.06)
    if not BOARD:
        # 총구 불 (먹 획 · 별) + 땅
        for k in range(5):
            a = math.radians(-40 + k * 20)
            _stroke([(1.62, -0.1, zc), (1.62 + math.cos(a) * 0.22, -0.1, zc + math.sin(a) * 0.22),
                     (1.62 + math.cos(a) * 0.42, -0.1, zc + math.sin(a) * 0.42)], 0.018, hole)
        ground(-1.5, 1.9, -0.7, 0.6)


# ------------------------------------------------------------------ 번개총 (테슬라식 코일 총)
def arm_teslagun():
    brass = toon('tbrass', '#d6d0c2', kind='metal', spec=0.6, tex=0.5, band=False)
    iron = toon('tiron', '#77746d', kind='metal', spec=0.4)
    copper = toon('tcop', '#a29c90', kind='metal', tex=0.6, spec=0.4, band=False)
    wood = toon('twood', '#8e8477', kind='fur', tex=1.4)
    glass = toon('tglass', '#ece8de', ao=False)
    hole = toon('thole', INK, flag='ink', ao=False)
    arc = toon('tarc', '#ffffff', flag='white', ao=False)
    rnd = random.Random(3)
    zc = 0.5
    # 손잡이 (나무, 뒤로 기울어짐) + 쇠 밑동
    prism([(-0.26, zc - 0.06), (0.0, zc - 0.06), (-0.12, zc - 0.66), (-0.38, zc - 0.66)], 0.15, wood, bevel=0.03)
    box((0.3, 0.17, 0.06), (-0.25, 0, zc - 0.68), mat=iron, bevel=0.01)
    # 몸통 (배불뚝 원통) + 코일 고리
    loft([((x, 0, zc), r, r) for x, r in ((-0.42, 0.1), (-0.3, 0.15), (0.0, 0.17), (0.34, 0.15), (0.46, 0.1))],
         iron, n=14, smooth=True)
    for k in range(7 if not BOARD else 4):
        x = -0.2 + k * (0.08 if not BOARD else 0.13)
        o_ = torus(0.175, 0.024 if not BOARD else 0.035, (x, 0, zc), rot=(0, 90, 0), mat=copper, n=20, m=5)
    # 뒤 냉각 날개
    for k in range(3):
        slab([(-0.42 - k * 0.0, zc + 0.05), (-0.58, zc + 0.2 - k * 0.12), (-0.62, zc + 0.12 - k * 0.12),
              (-0.44, zc - 0.02)], 0.03, brass, y=-0.02 + k * 0.02, inset=0.2)
    # 위 유리 전구 (안에 필라멘트)
    cyl(0.06, 0.1, (0.02, 0, zc + 0.19), mat=brass, n=10)
    ball((0.02, 0, zc + 0.34), 0.13, glass, n=14, rings=8)
    _stroke([(-0.04, -0.13, zc + 0.26), (0.0, -0.13, zc + 0.4), (0.04, -0.13, zc + 0.28), (0.08, -0.13, zc + 0.4)],
            0.012, hole)
    # 총구: 놋쇠 깔때기 + 갈퀴 셋
    cyl(0.12, 0.2, (0.56, 0, zc), axis='X', r2=0.06, mat=brass, n=14)
    for dz in (-1, 0, 1):
        horn((0.62, 0, zc + dz * 0.07), (1.02, 0, zc + dz * 0.2), 0.035, iron, bend=(0.0, 0, dz * 0.1), n=5, segs=5)
        ball((1.02, 0, zc + dz * 0.2), 0.04, brass, n=8, rings=5)
    # 방아쇠
    torus(0.08, 0.016, (-0.02, 0, zc - 0.24), rot=(90, 0, 0), mat=iron, sq=1.3, n=12)
    horn((0.0, 0, zc - 0.14), (-0.04, 0, zc - 0.28), 0.018, iron, n=4, segs=2)
    # 번개: 갈퀴 끝 사이 + 앞으로 뻗음 (흰 획)
    r0 = 0.07 if BOARD else 0.045
    P = _bolt((1.04, -0.08, zc), (1.0, 0, 0.05), 0.9 if not BOARD else 0.7, 7, r0, arc, rnd)
    _bolt((1.02, -0.08, zc + 0.2), (1.0, 0, -0.1), 0.35, 4, r0 * 0.6, arc, rnd)
    _bolt((1.02, -0.08, zc - 0.2), (1.0, 0, 0.1), 0.35, 4, r0 * 0.6, arc, rnd)
    if not BOARD:
        _bolt(tuple(P[4]), (0.6, 0, -0.8), 0.4, 4, 0.02, arc, rnd)
        _bolt(tuple(P[3]), (0.6, 0, 0.8), 0.35, 4, 0.02, arc, rnd)


# ------------------------------------------------------------------ 슬러그 산탄총 (짧고 투박한 펌프, 굵은 총열)
def arm_g_slug():
    iron = toon('siron', '#7c7972', kind='metal', spec=0.5, tex=1.3)
    iron2 = toon('siron2', '#5a5752', kind='metal', spec=0.3, tex=1.4)
    wood = toon('swood', '#968b7d', kind='fur', tex=1.5)
    rag = toon('srag', '#bab5a9', kind='cloth')
    shell = toon('sshell', '#d9d3c5', kind='metal', tex=0.4, spec=0.5, band=False)
    hull_m = toon('shull', '#8f8a80', kind='cloth', tex=0.8)
    hole = toon('shole', INK, flag='ink', ao=False)
    zc = 0.5
    # 굵은 총열 + 총구 제퇴기 (구멍 줄)
    cyl(0.1, 1.06, (0.6, 0, zc + 0.04), axis='X', mat=iron, n=14)
    cyl(0.125, 0.22, (1.12, 0, zc + 0.04), axis='X', mat=iron2, n=8, smooth=False, bevel=0.01)
    for x in (1.06, 1.12, 1.18):
        box((0.035, 0.02, 0.12), (x, -0.125, zc + 0.04), mat=hole, bevel=0)
    cyl(0.07, 0.02, (1.235, 0, zc + 0.04), axis='X', mat=hole, n=14)
    # 아래 탄창관 + 펌프 손잡이 (홈)
    cyl(0.065, 0.78, (0.48, 0, zc - 0.15), axis='X', mat=iron2, n=10)
    cyl(0.1, 0.4, (0.58, 0, zc - 0.15), axis='X', mat=wood, n=12, smooth=False, bevel=0.01)
    for x in (0.44, 0.52, 0.6, 0.68):
        torus(0.1, 0.014, (x, 0, zc - 0.15), rot=(0, 90, 0), mat=iron2, n=14, m=4)
    # 기관부 (네모 상자, 리벳) + 탄 배출구
    box((0.5, 0.22, 0.4), (-0.12, 0, zc - 0.02), mat=iron2, bevel=0.02)
    box((0.18, 0.02, 0.1), (-0.06, -0.115, zc + 0.04), mat=hole, bevel=0)
    for x in (-0.3, 0.06):
        cyl(0.022, 0.03, (x, -0.12, zc - 0.14), axis='Y', mat=iron, n=6, smooth=False)
    # 권총 손잡이 (넝마 감김) — 개머리는 잘라냄
    prism([(-0.3, zc - 0.18), (-0.1, zc - 0.18), (-0.2, zc - 0.7), (-0.42, zc - 0.7)], 0.15, wood, bevel=0.03)
    for t in (0.3, 0.55):
        z = zc - 0.18 - 0.52 * t
        x = -0.2 - 0.1 * t
        box((0.24, 0.17, 0.07), (x, 0, z), rot=(0, 12, 0), mat=rag, bevel=0.01)
    box((0.12, 0.17, 0.2), (-0.42, 0, zc + 0.0), mat=iron2, bevel=0.01)
    # 방아쇠울
    torus(0.085, 0.017, (-0.03, 0, zc - 0.28), rot=(90, 0, 0), mat=iron2, sq=1.3, n=12)
    horn((-0.02, 0, zc - 0.2), (-0.06, 0, zc - 0.32), 0.018, iron2, n=4, segs=2)
    if not BOARD:
        # 큰 슬러그 탄 하나 (앞에 굴러 있음) + 화약 연기
        cyl(0.11, 0.06, (1.56, -0.1, 0.12), axis='X', mat=shell, n=14, bevel=0.01)
        cyl(0.1, 0.34, (1.76, -0.1, 0.12), axis='X', mat=hull_m, n=14)
        for x in (1.66, 1.78, 1.88):
            torus(0.1, 0.008, (x, -0.1, 0.12), rot=(0, 90, 0), mat=hole, n=14, m=4)
        for k in range(3):
            _stroke(spline([(1.3, -0.1, zc + 0.04 + 0.06 * (k - 1)), (1.48, -0.1, zc + 0.08 * (k - 1) + 0.08),
                            (1.66, -0.1, zc + 0.12 * (k - 1) + 0.04)], 3), 0.016, hole)


# ------------------------------------------------------------------ 아크 건 (코일 소총, 쇠사슬 + 옮는 번개)
def arm_g_arc():
    iron = toon('airon', '#7a776f', kind='metal', spec=0.5)
    iron2 = toon('airon2', '#5a5752', kind='metal', spec=0.3)
    copper = toon('acop', '#a8a296', kind='metal', tex=0.6, spec=0.4, band=False)
    cer = toon('acer', '#e6e1d6', kind='bone', tex=0.5)
    wood = toon('awood', '#8f8578', kind='fur', tex=1.4)
    arc = toon('aarc', '#ffffff', flag='white', ao=False)
    rnd = random.Random(8)
    zc = 0.5
    # 총열 + 감은 코일
    cyl(0.055, 1.3, (0.75, 0, zc), axis='X', mat=iron, n=12)
    for k in range(10 if not BOARD else 6):
        x = 0.2 + k * (0.08 if not BOARD else 0.13)
        torus(0.085, 0.022 if not BOARD else 0.032, (x, 0, zc), rot=(0, 90, 0), mat=copper, n=16, m=5)
    # 위 애자 (흰 사기 접시 쌓음)
    for k in range(3):
        cyl(0.09 - k * 0.012, 0.035, (0.1, 0, zc + 0.16 + k * 0.06), mat=cer, n=14, bevel=0.008)
    ball((0.1, 0, zc + 0.36), 0.045, iron2, n=8, rings=5)
    # 총구: 쇠 집게
    cyl(0.1, 0.1, (1.42, 0, zc), axis='X', mat=iron2, n=10, smooth=False)
    for dz in (-1, 1):
        horn((1.46, 0, zc + dz * 0.06), (1.68, 0, zc + dz * 0.08), 0.03, iron2, bend=(0, 0, -dz * 0.05), n=5, segs=4)
    # 기관부 + 개머리
    box((0.46, 0.2, 0.3), (-0.12, 0, zc - 0.02), mat=iron2, bevel=0.02)
    prism([(-0.32, zc + 0.08), (-1.06, zc - 0.04), (-1.1, zc - 0.38), (-0.84, zc - 0.32), (-0.42, zc - 0.2),
           (-0.3, zc - 0.17)], 0.15, wood, bevel=0.03)
    prism([(-0.22, zc - 0.17), (-0.06, zc - 0.17), (-0.14, zc - 0.5), (-0.3, zc - 0.5)], 0.14, wood, bevel=0.02)
    # 쇠사슬: 총구에서 늘어져 개머리로 감김
    chain3([(1.4, -0.12, zc - 0.08), (1.1, -0.14, zc - 0.42), (0.55, -0.14, zc - 0.5), (0.1, -0.14, zc - 0.3)],
           iron2, R=0.05 if not BOARD else 0.065, r=0.015 if not BOARD else 0.022)
    # 옮는 번개: 총구에서 마디마디 튀어 나감 (마디마다 흰 공)
    r0 = 0.06 if BOARD else 0.04
    p = (1.7, -0.1, zc)
    dirs = ((1.0, 0, 0.3), (1.0, 0, -0.6), (1.0, 0, 0.5)) if not BOARD else ((1.0, 0, 0.3), (1.0, 0, -0.5))
    for d in dirs:
        P = _bolt(p, d, 0.42, 4, r0, arc, rnd, jag=0.2)
        p = tuple(P[-1])
        b_ = ball(p, r0 * 1.2, arc, n=8, rings=5)
        if BOARD:
            b_['noline'] = True


WEAPONS.update({
    # 판 컷: 긴 총은 앞을 들어 올려 (tilt) 받침 원을 채움
    'arm_shotgun': (arm_shotgun, (8, 16), NAVY, 34 if BOARD else 0),
    'arm_gatling': (arm_gatling, (10, 24), NAVY),
    'arm_teslagun': (arm_teslagun, (8, 18), NAVY, 16 if BOARD else 0),
    'arm_g_slug': (arm_g_slug, (8, 16), NAVY, 16 if BOARD else 0),
    'arm_g_arc': (arm_g_arc, (8, 18), NAVY, 30 if BOARD else 0),
})


# ===================================================================== c11 5차 둘째 묶음: 새로 만든 펜 무기
from rig import rock


def _cleats(cx, y, cz, R, n, mat, h=0.07, w=0.06):
    """바퀴 둘레 쇠 발톱 (견인 바퀴)."""
    for k in range(n):
        a = 2 * math.pi * k / n
        box((w, 0.16, h), (cx + math.cos(a) * (R + h * 0.3), y, cz + math.sin(a) * (R + h * 0.3)),
            rot=(0, -math.degrees(a) + 90, 0), mat=mat, bevel=0.006)


# ------------------------------------------------------------------ 독가스탑 (리벳 탱크 탑 + 굴뚝에서 번지는 독구름)
def arm_gas():
    tank = toon('gtank', '#bdb8ad', kind='metal', tex=1.3, spec=0.35, band=False)
    iron = toon('gsiron', '#6a6660', kind='metal', tex=1.2)
    cloud = toon('gcloud', '#a8a397', kind='cloth', soft=True, tex=1.3)
    cloud2 = toon('gcloud2', '#827d74', kind='cloth', soft=True, tex=1.3)
    bone = toon('gbone', '#e6e0d2', kind='bone')
    hole = toon('gshole', INK, flag='ink', ao=False)
    rnd = random.Random(11)
    # 벌어진 쇠 다리 넷 + 엇갈린 버팀
    for sx in (-1, 1):
        for sy in (-1, 1):
            limb((sx * 0.46, sy * 0.46, 0.0), (sx * 0.25, sy * 0.25, 0.92), 0.045, 0.035, iron, n=5)
    for sy in (-1, 1):
        limb((-0.4, sy * 0.4, 0.14), (0.28, sy * 0.28, 0.8), 0.018, 0.018, iron, n=4)
        limb((0.4, sy * 0.4, 0.14), (-0.28, sy * 0.28, 0.8), 0.018, 0.018, iron, n=4)
    # 탱크 (세운 통, 둥근 머리) + 띠 + 리벳
    loft([((0, 0, z), r, r) for z, r in ((0.84, 0.06), (0.88, 0.24), (0.97, 0.34), (1.1, 0.38), (1.72, 0.38),
                                         (1.86, 0.33), (1.96, 0.22), (2.0, 0.08))], tank, n=22, axis='Z', smooth=True)
    for z in (1.16, 1.44, 1.72):
        torus(0.385, 0.022, (0, 0, z), mat=iron, n=28, m=5)
        if not BOARD:
            for j in range(7):
                a = math.radians(-150 + j * 20)
                ball((math.cos(a) * 0.41, math.sin(a) * 0.41, z), 0.017, iron, n=6, rings=4)
    # 경고판 해골 (탱크 앞)
    b0 = _snap()
    skull((bone, hole))
    _xf_new(b0, loc=(0.02, -0.33, 1.32), s=0.42 if not BOARD else 0.55)
    # 옆 관 + 밸브 바퀴
    limb((0.36, 0, 1.3), (0.62, 0, 1.3), 0.05, 0.05, iron, n=8)
    limb((0.62, 0, 1.3), (0.62, 0, 0.9), 0.05, 0.05, iron, n=8)
    ball((0.62, 0, 1.3), 0.065, iron, n=8, rings=5)
    torus(0.13, 0.022, (0.62, -0.1, 1.08), rot=(90, 0, 0), mat=iron, n=16, m=5)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        limb((0.62, -0.1, 1.08), (0.62 + math.cos(a) * 0.12, -0.1, 1.08 + math.sin(a) * 0.12), 0.012, 0.012,
             iron, n=4)
    # 굴뚝 (탱크 위) + 뚜껑 갓
    cyl(0.085, 0.36, (0, 0, 2.15), mat=iron, n=10)
    cyl(0.18, 0.05, (0, 0, 2.42), mat=iron, n=12, r2=0.06)
    # 독구름: 굴뚝에서 솟아 오른쪽으로 넓게 번짐 (덩이 겹침)
    puffs = [(0.05, 2.62, 0.2), (0.3, 2.78, 0.26), (0.62, 2.84, 0.3), (0.95, 2.72, 0.32), (1.25, 2.86, 0.28),
             (0.48, 2.56, 0.22), (0.82, 2.48, 0.24), (1.15, 2.5, 0.22), (1.42, 2.62, 0.2)]
    if BOARD:
        puffs = [(0.12, 2.66, 0.26), (0.5, 2.78, 0.36), (0.95, 2.68, 0.36), (0.72, 2.46, 0.28), (1.3, 2.7, 0.28)]
    for i, (x, z, r) in enumerate(puffs):
        ball((x, rnd.uniform(-0.12, 0.12), z), r, cloud if (i % 3 or BOARD) else cloud2, n=14, rings=8)
    if not BOARD:
        # 땅으로 처져 흐르는 독 (늘어진 먹 획)
        for k in range(5):
            x = 0.4 + k * 0.24
            _stroke(spline([(x, -0.2, 2.3), (x + 0.05, -0.2, 1.9), (x - 0.03, -0.2, 1.5)], 3), 0.014, hole)
        for k in range(6):
            ball((rnd.uniform(0.3, 1.4), -0.2, rnd.uniform(1.9, 2.3)), rnd.uniform(0.012, 0.025), hole, n=6, rings=4)
        ground(-1.3, 1.8, -0.7, 0.7)


# ------------------------------------------------------------------ 공룡 (박물학 판화 티라노, 입 벌리고 내딛음)
def arm_dino():
    hide = toon('dhide', '#aaa497', kind='leather', soft=True, tex=1.3)
    hide2 = toon('dhide2', '#8e897f', kind='leather', soft=True, tex=1.5)
    bone = toon('dbone', '#e8e2d4', kind='bone')
    hole = toon('dhole', INK, flag='ink', ao=False)
    eye = glow('deye', '#ffffff')
    rnd = random.Random(6)
    secs = [(-0.6, 0.98, 0.17, 0.2), (-0.34, 1.0, 0.26, 0.31), (-0.04, 1.02, 0.3, 0.37), (0.26, 1.06, 0.27, 0.33),
            (0.46, 1.16, 0.19, 0.24), (0.6, 1.3, 0.14, 0.17), (0.7, 1.4, 0.12, 0.14)]
    loft([((x, 0, z), a, b) for x, z, a, b in secs], hide, n=14, smooth=True)
    # 꼬리 (길게, 끝이 살짝 들림)
    tp = spline([(-0.55, 0, 0.99), (-1.05, 0, 0.96), (-1.55, 0, 0.9), (-1.95, 0, 0.92), (-2.2, 0, 1.02)], 3)
    nt = len(tp)
    tube3(tp, [0.19 * (1 - i / (nt - 1)) ** 0.85 + 0.015 for i in range(nt)], hide, n=10)
    # 등 비늘 혹 줄
    for k in range(14):
        x = 0.6 - k * 0.15
        if x > -0.55:
            z0, a0, b0_ = _body_at(secs, x)
            z = z0 + b0_ - 0.01
        else:
            t = (-0.55 - x) / 1.65
            z = 1.18 - 0.22 * t
        horn((x, 0, z - 0.02), (x - 0.04, 0, z + 0.07 - 0.03 * (k / 14)), 0.03, hide2, n=5, segs=3)
    # 머리: 윗머리 (판) + 벌린 아래턱
    up = [(0.64, 1.5), (0.82, 1.6), (1.08, 1.58), (1.3, 1.5), (1.38, 1.42), (1.36, 1.36), (0.98, 1.33), (0.74, 1.34)]
    prism(up, 0.26, hide, bevel=0.03)
    lo = [(0.74, 1.32), (0.98, 1.27), (1.24, 1.12), (1.26, 1.07), (0.96, 1.12), (0.72, 1.2)]
    prism(lo, 0.2, hide2, bevel=0.025)
    box((0.5, 0.18, 0.1), (0.98, 0, 1.28), rot=(0, 18, 0), mat=hole, bevel=0)       # 목구멍 어둠
    # 이빨 (위 · 아래, 양쪽)
    for y in (-0.11, 0.11):
        for k in range(7):
            x = 0.92 + k * 0.064
            horn((x, y, 1.345), (x + 0.012, y, 1.26 - 0.01 * (k % 2)), 0.019, bone, n=4, segs=2)
        for k in range(5):
            t = k / 4
            x = 0.95 + t * 0.26
            z = 1.215 - t * 0.12
            horn((x, y * 0.85, z), (x - 0.01, y * 0.85, z + 0.07), 0.016, bone, n=4, segs=2)
    # 눈 (눈두덩 그늘 + 흰 점) · 콧구멍 · 눈 위 뿔 혹
    limb((0.86, -0.14, 1.5), (0.98, -0.14, 1.52), 0.03, 0.022, hole, n=6)
    ball((0.92, -0.16, 1.505), 0.012, eye, n=6, rings=4)
    horn((0.86, -0.08, 1.56), (0.94, -0.08, 1.66), 0.04, hide2, n=5, segs=3)
    ball((1.32, -0.12, 1.47), 0.02, hole, n=6, rings=4)
    # 짧은 앞발 (발톱 둘)
    limb((0.44, -0.2, 1.02), (0.56, -0.24, 0.9), 0.05, 0.035, hide2, n=6)
    for dz in (0.0, -0.04):
        horn((0.56, -0.24, 0.9), (0.64, -0.24, 0.84 + dz), 0.016, bone, n=4, segs=2)

    def leg(hip, knee, ank, foot, y, mat, r=(0.21, 0.12, 0.07)):
        limb((hip[0], y, hip[1]), (knee[0], y, knee[1]), r[0], r[1], mat, n=10)
        ball((knee[0], y, knee[1]), r[1] * 1.1, mat, n=10, rings=6)
        limb((knee[0], y, knee[1]), (ank[0], y, ank[1]), r[1], r[2], mat, n=8)
        limb((ank[0], y, ank[1]), (foot[0], y, foot[1]), r[2], r[2] * 0.7, mat, n=6)
        for k in (-1, 0, 1):
            horn((foot[0], y + k * 0.06, foot[1]), (foot[0] + 0.13, y + k * 0.08, foot[1] - 0.05), 0.03, bone,
                 n=5, segs=3)
    # 뒤 다리 (먼 쪽, 디딤) · 앞 다리 (카메라 쪽, 들어 올려 내딛음)
    leg((-0.18, 0.96), (0.04, 0.54), (-0.2, 0.2), (-0.06, 0.04), 0.22, hide2)
    leg((0.02, 0.96), (0.34, 0.68), (0.3, 0.36), (0.46, 0.3), -0.24, hide)
    if not BOARD:
        # 디딘 발 밑 흙먼지 (먹 덩이 · 획) + 땅
        for k in range(8):
            ball((-0.1 + rnd.uniform(-0.35, 0.35), -0.1 + rnd.uniform(-0.1, 0.1), rnd.uniform(0.0, 0.14)),
                 rnd.uniform(0.015, 0.035), hole, n=6, rings=4)
        for k in range(4):
            a = math.radians(150 + k * 14)
            _stroke([(-0.1 + math.cos(a) * 0.3, -0.25, 0.05 + math.sin(a) * 0.05 + 0.08),
                     (-0.1 + math.cos(a) * 0.42, -0.25, 0.1 + 0.03 * k),
                     (-0.1 + math.cos(a) * 0.55, -0.25, 0.14 + 0.06 * k)], 0.016, hole)
        ground(-2.3, 1.6, -0.6, 0.6)


# ------------------------------------------------------------------ 콘크리트 낙하 (철근 삐죽한 깨진 덩이, 튕김)
def arm_donkey():
    conc = toon('ccon', '#c7c2b6', kind='bone', tex=1.8)
    conc2 = toon('ccon2', '#a9a498', kind='bone', tex=1.8)
    rebar = toon('crebar', '#5e5a54', kind='metal', tex=1.5)
    hole = toon('chole', INK, flag='ink', ao=False)
    rnd = random.Random(21)
    b0 = _snap()
    # 큰 덩이: 판판한 윗면 (거푸집) + 깨진 오른쪽
    rock((0, 0, 0.0), (1.5, 0.62, 0.62), conc, seed=4, n=26, flat=0.42, corner=0.44)
    rock((0.7, 0.0, -0.06), (0.5, 0.52, 0.5), conc2, seed=9, n=14, corner=0.3)
    # 깨진 면에서 삐져나온 철근 (휘고 꺾임)
    for k, (y, z, bend) in enumerate(((-0.18, 0.1, 0.25), (0.0, 0.16, -0.2), (0.17, 0.06, 0.4), (-0.08, -0.12, -0.35),
                                      (0.12, -0.16, 0.1))):
        L = 0.45 + 0.1 * (k % 3)
        if BOARD and k > 2:
            continue
        pts = spline([(0.62, y, z), (0.9, y, z + bend * 0.2), (0.62 + L + 0.1, y + 0.05, z + bend * 0.7),
                      (0.62 + L + 0.18, y + 0.08, z + bend * 1.2)], 3)
        tube3(pts, 0.022 if not BOARD else 0.035, rebar, n=6)
    if not BOARD:
        # 금 (먹 획)
        _stroke(spline([(-0.5, -0.3, 0.24), (-0.25, -0.31, 0.12), (-0.1, -0.31, 0.16), (0.12, -0.31, -0.04),
                        (0.3, -0.31, -0.02)], 3), 0.012, hole)
        _stroke(spline([(0.1, -0.31, 0.25), (0.2, -0.31, 0.08), (0.18, -0.31, -0.08)], 3), 0.01, hole)
    _xf_rot(b0, ry=-16)
    _xf_new(b0, loc=(0, 0, 1.0))
    if not BOARD:
        # 튕긴 자취 (점선 호 둘) + 땅에 남은 깨진 조각 · 먹 튐
        for (cx, rr) in ((-1.6, 0.7), (-0.55, 0.5)):
            P = _arc_pts(cx, 0.1, rr, 160, 20, n=16, y=-0.1)
            for i in range(0, 15, 3):
                _stroke(P[i:i + 2], 0.014, hole)
        for k in range(7):
            rock((rnd.uniform(-1.0, 1.0), rnd.uniform(-0.3, 0.2), 0.05), (0.12, 0.1, 0.09), conc2, seed=30 + k, n=8)
        for k in range(6):
            a = math.radians(200 + k * 25)
            _stroke([(math.cos(a) * 0.4, -0.2, 0.06), (math.cos(a) * 0.5, -0.2, 0.12),
                     (math.cos(a) * 0.62, -0.2, 0.18 + 0.05 * (k % 2))], 0.018, hole)
        ground(-2.2, 1.6, -0.6, 0.6)


# ------------------------------------------------------------------ 산성비 (처진 먹구름 + 녹이는 빗줄기)
def arm_acid():
    cloud = toon('acl', '#6f6a62', kind='cloth', soft=True, tex=1.4)
    cloud2 = toon('acl2', '#8f8a80', kind='cloth', soft=True, tex=1.3)
    drop = toon('adrop', '#dcd6c8', kind='bone', tex=0.4, spec=0.5)
    hole = toon('ahl', INK, flag='ink', ao=False)
    rnd = random.Random(5)
    zc = 1.7
    # 구름 밑판 (납작) + 위로 솟은 덩이 (모루꼴)
    loft([((x, 0, zc), r, r * 0.42) for x, r in ((-1.15, 0.08), (-1.0, 0.24), (-0.6, 0.36), (0.0, 0.42),
                                                  (0.6, 0.36), (1.0, 0.24), (1.15, 0.08))], cloud, n=16, smooth=True)
    for (x, z, r) in ((-0.75, zc + 0.16, 0.26), (-0.4, zc + 0.3, 0.32), (0.02, zc + 0.36, 0.36),
                      (0.42, zc + 0.3, 0.3), (0.78, zc + 0.16, 0.24), (-0.2, zc + 0.56, 0.24), (0.24, zc + 0.6, 0.22)):
        ball((x, rnd.uniform(-0.06, 0.06), z), r, cloud2 if z > zc + 0.4 else cloud, n=14, rings=8)
    # 구름 밑에 매달린 방울 (처짐)
    for k, x in enumerate((-0.8, -0.45, -0.1, 0.25, 0.6, 0.9)):
        L = 0.12 + 0.08 * (k % 2)
        horn((x, -0.1, zc - 0.08), (x + 0.01, -0.1, zc - 0.08 - L), 0.04, cloud, n=6, segs=3)
    if BOARD:
        # 굵은 방울 넷 (눈물꼴)
        for (x, z) in ((-0.6, 1.05), (-0.05, 0.75), (0.5, 1.0), (0.2, 0.3)):
            ball((x, -0.1, z), 0.11, drop, n=10, rings=6)
            horn((x, -0.1, z + 0.04), (x - 0.02, -0.1, z + 0.28), 0.1, drop, n=8, segs=4)
    else:
        # 비스듬한 빗줄기 (먹 획) + 방울 몇
        for k in range(18):
            x0 = -1.0 + k * 0.12 + rnd.uniform(-0.03, 0.03)
            z0 = zc - 0.15 - rnd.uniform(0, 0.2)
            L = rnd.uniform(0.5, 1.4)
            _stroke([(x0, -0.2, z0), (x0 - L * 0.12, -0.2, z0 - L * 0.5), (x0 - L * 0.24, -0.2, z0 - L)], 0.011, hole)
        for (x, z) in ((-0.5, 0.9), (0.1, 0.55), (0.55, 1.05), (0.85, 0.4)):
            ball((x, -0.22, z), 0.05, drop, n=8, rings=5)
            horn((x, -0.22, z + 0.02), (x + 0.01, -0.22, z + 0.14), 0.045, drop, n=6, segs=3)
        # 땅: 녹아 패인 웅덩이 (먹) + 피어오르는 김 (꼬인 획) + 녹는 해골
        for k, x in enumerate((-0.8, -0.15, 0.5)):
            cyl(0.16 + 0.04 * (k % 2), 0.01, (x, -0.1, 0.005), mat=hole, n=12, r2=0.13)
            for j in range(2):
                xs = x + (j - 0.5) * 0.12
                _stroke(spline([(xs, -0.15, 0.03), (xs + 0.06, -0.15, 0.14), (xs - 0.04, -0.15, 0.26),
                                (xs + 0.05, -0.15, 0.38)], 3), 0.012, hole)
        b0 = _snap()
        skull((toon('abone', '#e6e0d2', kind='bone', tex=1.6), hole))
        _xf_new(b0, loc=(0.95, 0.15, 0.12), rz=-30, s=0.32)
        ground(-1.4, 1.4, -0.6, 0.6)


# ------------------------------------------------------------------ 파쇄 낙하체 (이빨 달린 쇠 추, 끊어진 사슬)
def arm_a_toilet():
    iron = toon('tiron_', '#86827a', kind='metal', tex=1.3, spec=0.4)
    iron2 = toon('tiron2_', '#5d5a54', kind='metal', tex=1.2, spec=0.3)
    edge = toon('tedge_', '#cdc8bc', kind='metal', tex=0.6, spec=0.6, band=False)
    hole = toon('thole_', INK, flag='ink', ao=False)
    b0 = _snap()
    # 사다리꼴 추 몸통 (아래가 넓음)
    prism([(-0.62, 0.22), (0.62, 0.22), (0.46, 1.22), (-0.46, 1.22)], 0.78, iron, bevel=0.03)
    box((1.0, 0.66, 0.1), (0, 0, 1.27), mat=iron2, bevel=0.02)
    # 띠 둘 + 리벳
    for z, w in ((0.42, 1.24), (0.98, 1.06)):
        box((w * 0.98 + 0.04, 0.82, 0.08), (0, 0, z), mat=iron2, bevel=0.012)
        for k in range(7):
            x = -w * 0.42 + k * w * 0.14
            ball((x, -0.415, z), 0.025, edge, n=6, rings=4)
    # 들어 올리는 고리 + 받침
    box((0.24, 0.22, 0.12), (0, 0, 1.38), mat=iron2, bevel=0.02)
    torus(0.17, 0.05, (0, 0, 1.6), rot=(90, 0, 0), mat=iron2, n=16, m=6)
    # 아래 이빨: 두 줄 쇠 송곳니
    for y in (-0.22, 0.22):
        for k in range(7):
            x = -0.54 + k * 0.18
            hull([(x - 0.07, y - 0.12, 0.22), (x + 0.07, y - 0.12, 0.22), (x - 0.07, y + 0.12, 0.22),
                  (x + 0.07, y + 0.12, 0.22), (x, y, -0.05 - 0.03 * (k % 2))], edge)
    if not BOARD:
        # 끊어진 사슬 + 떨어지는 빠르기 선
        chain3([(0, 0, 1.74), (0.05, 0, 1.98), (-0.04, 0, 2.2)], iron2, R=0.07, r=0.022)
        for (x, z0, z1) in ((-0.5, 1.35, 2.3), (-0.3, 1.6, 2.6), (0.32, 1.5, 2.5), (0.52, 1.3, 2.1), (0.68, 0.9, 1.7),
                            (-0.7, 0.8, 1.6)):
            _stroke([(x, -0.5, z0), (x, -0.5, (z0 + z1) / 2), (x, -0.5, z1)], 0.016, hole)
    _xf_rot(b0, ry=8, rz=-10)
    if not BOARD:
        _xf_new(b0, loc=(0, 0, 0.5))
        ground(-1.2, 1.2, -0.8, 0.8)


# ------------------------------------------------------------------ 분쇄 트랙터 (녹슨 증기 견인차 + 앞 가시 롤러)
def arm_c_tractor():
    iron = toon('ciron', '#8a867e', kind='metal', tex=1.4, spec=0.35)
    iron2 = toon('ciron2', '#5c5953', kind='metal', tex=1.3, spec=0.25)
    plate = toon('cplate', '#c2bdb1', kind='metal', tex=1.1, spec=0.4, band=False)
    spike = toon('cspike', '#ddd8cb', kind='metal', tex=0.5, spec=0.5, band=False)
    smoke = toon('csmoke', '#9a958b', kind='cloth', soft=True, tex=1.2)
    rnd = random.Random(14)
    # 보일러 (가로 통) + 연기 상자 + 띠
    cyl(0.32, 1.25, (0.22, 0, 1.0), axis='X', mat=plate, n=20)
    cyl(0.35, 0.22, (0.92, 0, 1.0), axis='X', mat=iron2, n=20, bevel=0.01)
    cyl(0.2, 0.03, (1.04, 0, 1.0), axis='X', mat=iron, n=16)
    for x in (-0.2, 0.2, 0.6):
        torus(0.325, 0.018, (x, 0, 1.0), rot=(0, 90, 0), mat=iron2, n=24, m=4)
    # 굴뚝 (높게, 끝 벌어짐)
    cyl(0.085, 0.8, (0.92, 0, 1.68), mat=iron2, n=12)
    cyl(0.1, 0.16, (0.92, 0, 2.12), mat=iron2, n=12, r2=0.15)
    # 뒤 운전대: 기둥 넷 + 지붕 판
    for x in (-0.95, -0.3):
        for y in (-0.42, 0.42):
            limb((x, y, 0.95), (x, y, 1.82), 0.025, 0.025, iron2, n=5)
    box((0.86, 1.0, 0.05), (-0.62, 0, 1.85), rot=(0, 4, 0), mat=iron, bevel=0.01)
    box((0.7, 0.8, 0.12), (-0.62, 0, 0.92), mat=iron2, bevel=0.015)
    # 큰 뒷바퀴 (쇠 발톱)
    for y, near in ((-0.5, True), (0.5, False)):
        if BOARD and not near:
            continue
        _wheel(-0.55, y, 0.66, 0.64, iron2, iron, spokes=10, rr=0.05 if not BOARD else 0.07)
        _cleats(-0.55, y, 0.66, 0.64, 18 if not BOARD else 12, iron2)
    # 옆 플라이휠
    torus(0.24, 0.035, (-0.05, -0.38, 1.36), rot=(90, 0, 0), mat=iron2, n=20, m=5)
    for k in range(5):
        a = 2 * math.pi * k / 5
        limb((-0.05, -0.38, 1.36), (-0.05 + math.cos(a) * 0.23, -0.38, 1.36 + math.sin(a) * 0.23), 0.014, 0.014,
             iron2, n=4)
    # 앞: 가시 롤러 (분쇄 드럼) + 버팀 팔
    for y in (-0.42, 0.42):
        limb((0.7, y * 0.7, 0.85), (1.22, y, 0.36), 0.04, 0.035, iron2, n=6)
    cyl(0.33, 0.9, (1.22, 0, 0.36), axis='Y', mat=iron, n=18)
    rows = 5 if not BOARD else 3
    for j in range(rows):
        y = -0.36 + j * 0.72 / (rows - 1)
        for k in range(10):
            a = 2 * math.pi * k / 10 + j * 0.3
            c, s = math.cos(a), math.sin(a)
            horn((1.22 + c * 0.3, y, 0.36 + s * 0.3), (1.22 + c * 0.48, y, 0.36 + s * 0.48), 0.04, spike, n=4, segs=2)
    if not BOARD:
        # 굴뚝 연기 (뒤로 흐름) + 갈린 돌조각 + 땅
        for k, (x, z, r) in enumerate(((0.8, 2.36, 0.12), (0.55, 2.5, 0.16), (0.2, 2.6, 0.2), (-0.2, 2.66, 0.22))):
            ball((x, 0, z), r, smoke, n=12, rings=7)
        for k in range(7):
            rock((1.5 + rnd.uniform(0, 0.4), rnd.uniform(-0.4, 0.2), rnd.uniform(0.04, 0.3)), (0.09, 0.08, 0.07), iron,
                 seed=40 + k, n=8)
        ground(-1.4, 2.0, -0.8, 0.8)


# ------------------------------------------------------------------ 불도저 (녹슨 무한궤도 + 이빨 난 큰 날)
def _stadium(x0, x1, z0, z1, n=10):
    r = (z1 - z0) / 2
    zc = (z0 + z1) / 2
    P = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        P.append((x1 - r + math.cos(a) * r, zc + math.sin(a) * r))
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n
        P.append((x0 + r + math.cos(a) * r, zc + math.sin(a) * r))
    return P


def arm_c_dozer():
    iron = toon('ziron', '#8e8a82', kind='metal', tex=1.5, spec=0.35)
    iron2 = toon('ziron2', '#5a5751', kind='metal', tex=1.3, spec=0.25)
    blade = toon('zblade', '#bab5a9', kind='metal', tex=1.4, spec=0.4, band=False)
    edge = toon('zedge', '#e0dbcf', kind='metal', tex=0.4, spec=0.6, band=False)
    hole = toon('zhole', INK, flag='ink', ao=False)
    rnd = random.Random(17)
    # 무한궤도 둘 (먼 쪽은 판 컷에서 생략) + 궤도 판 + 바퀴
    for y in (-0.42, 0.42):
        if BOARD and y > 0:
            continue
        prism(_stadium(-0.95, 0.62, 0.0, 0.5), 0.28, iron2, y=y, bevel=0.02)
        P = _stadium(-0.95, 0.62, -0.02, 0.52, n=6)
        for i in range(0, len(P), 1 if not BOARD else 2):
            a_, b_ = P[i], P[(i + 1) % len(P)]
            mx, mz = (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2
            ang = math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
            box((0.05, 0.3, 0.045), (mx, y, mz), rot=(0, -ang, 0), mat=iron, bevel=0.006)
        for x, r, z in ((-0.7, 0.2, 0.25), (-0.38, 0.1, 0.14), (-0.06, 0.1, 0.14), (0.26, 0.1, 0.14), (0.38, 0.2, 0.25)):
            cyl(r, 0.06, (x, y - 0.16 * (1 if y < 0 else -1), z), axis='Y', mat=iron, n=10, bevel=0.01)
    # 몸: 엔진 덮개 + 운전석 (창 먹) + 배기관
    box((0.72, 0.62, 0.42), (0.14, 0, 0.72), mat=iron, bevel=0.03, taper=(0.92, 0.95))
    for x in (0.0, 0.12, 0.24, 0.36):
        box((0.04, 0.02, 0.26), (x, -0.315, 0.74), mat=hole, bevel=0)
    box((0.62, 0.72, 0.85), (-0.58, 0, 0.92), mat=iron, bevel=0.03, taper=(0.85, 0.9))
    box((0.36, 0.02, 0.34), (-0.56, -0.36, 1.06), mat=hole, bevel=0)
    box((0.7, 0.8, 0.06), (-0.58, 0, 1.38), mat=iron2, bevel=0.01)
    cyl(0.05, 0.6, (0.32, 0.18, 1.18), mat=iron2, n=8)
    cyl(0.065, 0.06, (0.32, 0.18, 1.5), mat=iron2, n=8)
    # 밀대 팔 + 유압 실린더
    for y in (-0.48, 0.48):
        limb((0.0, y, 0.3), (0.98, y, 0.3), 0.05, 0.05, iron2, n=6)
    for y in (-0.22, 0.22):
        limb((0.42, y, 0.9), (0.98, y, 0.62), 0.04, 0.035, edge, n=6)
    # 날: 오목한 판 (옆 단면을 Y 로 밀어 냄) + 아래 이빨
    prof = [(1.02, -0.02), (1.2, -0.02), (1.12, 0.2), (1.1, 0.46), (1.16, 0.72), (1.26, 0.86), (1.16, 0.9),
            (1.02, 0.74), (0.98, 0.46), (0.99, 0.2)]
    prism(prof, 1.5, blade, bevel=0.02)
    nt = 8 if not BOARD else 5
    for k in range(nt):
        y = -0.66 + k * 1.32 / (nt - 1)
        hull([(1.08, y - 0.07, 0.02), (1.2, y - 0.07, 0.02), (1.08, y + 0.07, 0.02), (1.2, y + 0.07, 0.02),
              (1.34, y, -0.06)], edge)
    if not BOARD:
        # 날 앞 밀려나는 돌무더기 + 리벳 + 땅
        for k in range(9):
            rock((1.4 + rnd.uniform(0, 0.4), rnd.uniform(-0.7, 0.6), rnd.uniform(0.05, 0.3)),
                 (rnd.uniform(0.1, 0.2), 0.14, rnd.uniform(0.08, 0.16)), blade, seed=60 + k, n=8)
        for k in range(5):
            ball((1.0, -0.76, 0.18 + k * 0.14), 0.02, edge, n=6, rings=4)
        ground(-1.3, 2.0, -0.9, 0.9)


# ------------------------------------------------------------------ 압축 음파기 (가죽 풀무 + 놋쇠 나팔, 받침대)
def arm_s_accordion():
    wood = toon('awd', '#958a7c', kind='fur', tex=1.4)
    leather = toon('alth', '#7d756b', kind='leather', tex=1.3)
    brass = toon('abr', '#d2ccbe', kind='metal', tex=0.6, spec=0.6, band=False)
    iron = toon('airn', '#5f5c56', kind='metal', tex=1.2)
    hole = toon('ahol', INK, flag='ink', ao=False)
    zc = 1.0
    # 받침: 다리 넷 + 가로대
    for x in (-0.55, 0.3):
        for y in (-0.3, 0.3):
            limb((x, y * 1.4, 0.0), (x, y * 0.6, zc - 0.32), 0.035, 0.03, wood, n=5)
    limb((-0.55, 0, 0.3), (0.3, 0, 0.3), 0.03, 0.03, wood, n=5)
    # 끝 판 둘 (쇠 모서리)
    for x in (-0.62, 0.34):
        box((0.08, 0.7, 0.7), (x, 0, zc), mat=wood, bevel=0.015)
        for y in (-0.33, 0.33):
            for z in (zc - 0.33, zc + 0.33):
                ball((x, y, z), 0.03, iron, n=6, rings=4)
    # 풀무 주름 (네모 단면 둘레 지그재그)
    nf = 9 if not BOARD else 6
    secs = []
    for i in range(nf * 2 + 1):
        x = -0.58 + 0.88 * i / (nf * 2)
        secs.append(((x, 0, zc), 0.42 if i % 2 else 0.33, 0.42 if i % 2 else 0.33))
    loft(secs, leather, n=4, smooth=False)
    # 위 펌프 손잡이 (지렛대)
    limb((-0.62, 0, zc + 0.35), (-1.05, 0, zc + 0.82), 0.03, 0.03, iron, n=5)
    cyl(0.04, 0.3, (-1.05, 0, zc + 0.82), axis='Y', mat=wood, n=8)
    # 놋쇠 나팔: 오른쪽 판에서 굵어지며 벌어짐 (살짝 위로)
    hs = [(0.38, 0.08), (0.55, 0.09), (0.74, 0.12), (0.9, 0.18), (1.02, 0.28), (1.1, 0.42), (1.13, 0.52)]
    loft([((x, 0, zc + 0.25 * ((x - 0.38) / 0.75) ** 2), r, r) for x, r in hs], brass, n=20, smooth=True, cap=False)
    cyl(0.5, 0.01, (1.125, 0, zc + 0.25), axis='X', mat=hole, n=20)
    torus(0.52, 0.025, (1.13, 0, zc + 0.25), rot=(0, 90, 0), mat=brass, n=28, m=5)
    if not BOARD:
        # 음파: 나팔 앞 겹 호 (점점 커짐) + 땅
        for j in range(4):
            rr = 0.72 + j * 0.24
            _stroke(_arc_pts(0.95, zc + 0.25, rr, -38 + j * 3, 38 - j * 3, n=12, y=-0.1), 0.02 - j * 0.003, hole)
        ground(-1.2, 1.9, -0.6, 0.6)


# ------------------------------------------------------------------ 쇳덩이 (깨진 화강암 컬링돌 + 쇠 손잡이)
def arm_th_curling():
    gran = toon('kgran', '#a29d92', kind='bone', tex=2.2)
    gran2 = toon('kgran2', '#5f5b55', kind='bone', tex=1.4)
    iron = toon('kiron', '#5e5b55', kind='metal', tex=1.1, spec=0.4)
    hole = toon('khole', INK, flag='ink', ao=False)
    rnd = random.Random(31)
    # 납작한 돌 (각진 모서리) + 가운데 띠
    loft([((0, 0, z), r, r) for z, r in ((0.0, 0.42), (0.05, 0.56), (0.14, 0.64), (0.22, 0.65))], gran, n=26,
         axis='Z', smooth=True)
    loft([((0, 0, z), r, r) for z, r in ((0.22, 0.655), (0.3, 0.655))], gran2, n=26, axis='Z', smooth=True)
    loft([((0, 0, z), r, r) for z, r in ((0.3, 0.65), (0.38, 0.64), (0.47, 0.56), (0.52, 0.4), (0.53, 0.2))],
         gran, n=26, axis='Z', smooth=True)
    # 쇠 손잡이: 가운데 기둥에서 앞으로 굽은 거위목
    cyl(0.1, 0.06, (0, 0, 0.55), mat=iron, n=12, bevel=0.01)
    hp = spline([(0, 0, 0.55), (0.0, 0, 0.7), (0.12, 0, 0.78), (0.32, 0, 0.78), (0.46, 0, 0.74)], 3)
    tube3(hp, 0.045 if not BOARD else 0.06, iron, n=8)
    cyl(0.06 if not BOARD else 0.075, 0.24, (0.36, 0, 0.77), axis='X', mat=iron, n=10, bevel=0.01)
    if not BOARD:
        # 미끄러진 자국 (뒤로 긴 획) + 튀는 얼음 가루 + 땅
        for k in range(4):
            y = -0.4 + k * 0.25
            _stroke([(-0.7, y, 0.02), (-1.2, y, 0.02), (-1.8, y, 0.02)], 0.016, hole)
        for k in range(6):
            ball((0.7 + rnd.uniform(0, 0.25), rnd.uniform(-0.5, 0.5), rnd.uniform(0.02, 0.2)),
                 rnd.uniform(0.012, 0.025), hole, n=6, rings=4)
        ground(-1.9, 1.2, -0.9, 0.9)


# ------------------------------------------------------------------ 기름통 (찌그러진 녹슨 드럼 + 불붙은 넝마 심지)
def arm_th_barrel():
    drum = toon('bdrum', '#a49e93', kind='metal', tex=1.7, spec=0.35)
    hoop = toon('bhoop', '#68645d', kind='metal', tex=1.2, spec=0.3)
    rag = toon('brag', '#bdb7aa', kind='cloth')
    flame = toon('bflame', '#f4f1e9', ao=False)
    hole = toon('bhole', INK, flag='ink', ao=False)
    oil = toon('boil', '#3a3733', kind='cloth', tex=0.3)
    rnd = random.Random(41)
    b0 = _snap()
    # 찌그러진 통 (단면 흔들림) + 굴림 띠 둘 + 위아래 테
    loft([((0, 0, z), r, r) for z, r in ((0.0, 0.4), (0.04, 0.42), (0.33, 0.43), (0.5, 0.41), (0.66, 0.43),
                                         (0.96, 0.42), (1.0, 0.4))], drum, n=20, axis='Z', smooth=True,
         jitter=0.035, seed=3)
    for z in (0.33, 0.66):
        torus(0.44, 0.022, (0, 0, z), mat=hoop, n=26, m=5)
    for z in (0.02, 0.98):
        torus(0.41, 0.03, (0, 0, z), mat=hoop, n=26, m=5)
    if not BOARD:
        # 큰 찌그러짐 (먹 그늘 획) + 녹 구멍
        _stroke(spline([(-0.25, -0.4, 0.78), (-0.05, -0.43, 0.7), (0.15, -0.41, 0.82)], 3), 0.02, hole)
        for k in range(3):
            ball((rnd.uniform(-0.25, 0.25), -0.42, rnd.uniform(0.15, 0.55)), 0.025, hole, n=6, rings=4)
    # 마개 구멍 + 쑤셔 넣은 넝마 심지 + 불길
    cyl(0.07, 0.05, (0.2, 0, 1.0), mat=hoop, n=10)
    rp = spline([(0.2, 0, 1.0), (0.22, 0, 1.12), (0.16, 0, 1.22), (0.24, 0, 1.3)], 3)
    tube3(rp, [0.05 - 0.002 * i for i in range(len(rp))], rag, n=6)
    for k in range(6 if not BOARD else 4):
        ang = math.radians(70 + (k - 2.5) * 18)
        L = (0.35 + 0.12 * (k % 2)) if not BOARD else 0.5
        shard((0.24 + (k - 2.5) * 0.03, -0.05, 1.28), ang, L, 0.1 if not BOARD else 0.14, flame, depth=0.04)
    # 새는 기름 (옆으로 흘러내림)
    rp2 = spline([(-0.3, -0.3, 0.9), (-0.33, -0.31, 0.7), (-0.32, -0.31, 0.5)], 3)
    tube3(rp2, [0.04 - 0.002 * i for i in range(len(rp2))], oil, n=6)
    _xf_rot(b0, ry=-24, rx=10)
    if not BOARD:
        # 날아가는 자취 (뒤 회전 획) + 흩뿌린 기름 방울 + 땅
        for j in range(3):
            _stroke(_arc_pts(0.1, 0.5, 0.8 + j * 0.1, 160, 225, n=10, y=-0.5), 0.016, hole)
        for k in range(8):
            ball((rnd.uniform(-1.0, -0.4), -0.3, rnd.uniform(0.2, 1.1)), rnd.uniform(0.015, 0.035), oil, n=6, rings=4)
        ground(-1.2, 1.0, -0.7, 0.7, z=-0.35)


# ------------------------------------------------------------------ 가시벽 (돌담을 감은 굵은 가시 덩굴)
def arm_wa_thorn():
    stone = toon('wstone', '#b4afa3', kind='bone', tex=1.7)
    stone2 = toon('wstone2', '#99948a', kind='bone', tex=1.7)
    vine = toon('wvine', '#5d5850', kind='fur', tex=1.4)
    thorn = toon('wthorn', '#e2dccf', kind='bone', tex=0.6)
    blood = toon('wblood', '#6d625c', flag='blood', kind='cloth')
    rnd = random.Random(51)
    # 돌담: 세 켜 (엇갈려 쌓음)
    k = 0
    for row, (z, h) in enumerate(((0.16, 0.32), (0.46, 0.28), (0.72, 0.24))):
        w = 0.42 if row != 1 else 0.38
        x = -1.25 + (0.2 if row == 1 else 0.0)
        while x < 1.2 - (0.1 if row == 2 else 0):
            ww = w * rnd.uniform(0.8, 1.15)
            rock((x + ww / 2, 0, z), (ww - 0.03, 0.5 - row * 0.04, h - 0.02), stone if (k % 3) else stone2,
                 seed=70 + k, n=12, flat=0.25, corner=0.42)
            x += ww
            k += 1
    # 덩굴: 담 위로 굽이치며 감김 (굵게) + 가시
    vines = [[(-1.35, -0.2, 0.2), (-0.9, -0.3, 0.75), (-0.4, -0.28, 0.95), (0.05, -0.3, 0.7), (0.5, -0.3, 1.0),
              (0.95, -0.26, 0.82), (1.3, -0.2, 0.45)],
             [(-1.3, 0.1, 0.9), (-0.8, 0.0, 1.05), (-0.2, 0.05, 0.86), (0.3, 0.0, 1.1), (0.8, 0.05, 1.05),
              (1.25, 0.1, 0.9)],
             [(-1.2, -0.3, 0.05), (-0.6, -0.32, 0.4), (0.0, -0.33, 0.3), (0.6, -0.32, 0.5), (1.15, -0.3, 0.15)]]
    if BOARD:
        vines = vines[:2]
    for vi, ctrl in enumerate(vines):
        P = spline(ctrl, 6)
        tube3(P, 0.05 if not BOARD else 0.07, vine, n=7)
        step = 3 if not BOARD else 4
        for i in range(1, len(P) - 1, step):
            p = P[i]
            t = (P[i + 1] - P[i - 1]).normalized()
            up = Vector((0, 0, 1)) if (i // step) % 2 == 0 else Vector((0, -1, -0.3)).normalized()
            n_ = (up - t * up.dot(t)).normalized()
            L = (0.18 if not BOARD else 0.24) * rnd.uniform(0.8, 1.3)
            horn(tuple(p), tuple(p + n_ * L + t * 0.04), 0.035 if not BOARD else 0.05, thorn, n=5, segs=3)
    # 위로 솟은 큰 가시 (담 꼭대기)
    for x in (-0.95, -0.3, 0.35, 0.95):
        horn((x, 0, 0.86), (x + 0.06, 0, 1.38 + 0.08 * (x > 0)), 0.07, thorn, bend=(-0.06, 0, 0), n=6, segs=5)
    if not BOARD:
        # 가시 끝 마른 피 + 땅
        for x in (-0.3, 0.95):
            ball((x + 0.05, -0.02, 1.2), 0.04, blood, n=8, rings=5)
        ground(-1.5, 1.5, -0.7, 0.7)


WEAPONS.update({
    'arm_gas': (arm_gas, (8, 20), NAVY),
    'arm_dino': (arm_dino, (6, 18), NAVY),
    'arm_donkey': (arm_donkey, (14, 20), NAVY),
    'arm_acid': (arm_acid, (6, 12), NAVY),
    'arm_a_toilet': (arm_a_toilet, (14, 22), NAVY),
    'arm_c_tractor': (arm_c_tractor, (8, 26), NAVY),
    'arm_c_dozer': (arm_c_dozer, (12, 30), NAVY),
    'arm_s_accordion': (arm_s_accordion, (10, 22), NAVY),
    'arm_th_curling': (arm_th_curling, (26, 16) if not BOARD else (18, 16), NAVY),
    'arm_th_barrel': (arm_th_barrel, (10, 18), NAVY),
    'arm_wa_thorn': (arm_wa_thorn, (12, 18), NAVY),
})


# ===================================================================== 6차 (12-05 다시 배정): 대분신 · 독늪 · 태양 렌즈
def _hooded(cloak, dark, eye, blade, s=1.0, rnd=None, ragged=True):
    """두건 쓴 망토 검객 (원점 = 발 가운데, 오른쪽 = 앞). 칼을 앞으로 낮게 겨눔."""
    rnd = rnd or random.Random(3)
    # 다리 (내딛은 자세: 앞 · 뒤로 벌림, 장화)
    limb((0.06, 0.0, 0.62), (0.34, -0.04, 0.0), 0.07, 0.05, dark, n=6)
    limb((-0.06, 0.04, 0.62), (-0.32, 0.06, 0.0), 0.07, 0.05, dark, n=6)
    for x in (0.38, -0.28):
        chunk((x, 0.0, 0.04), (0.18, 0.09, 0.08), dark, top=(0.8, 1.0))
    # 망토 (어깨가 넓고 허리에서 좁아졌다가 아래 · 뒤로 퍼짐, 단면 흔들림)
    loft([((x, 0, z), r, r * 0.7) for x, z, r in ((-0.12, 0.30, 0.34), (-0.06, 0.55, 0.30), (0.0, 0.85, 0.22),
                                                 (0.02, 1.10, 0.28), (0.03, 1.28, 0.32), (0.04, 1.38, 0.22),
                                                 (0.04, 1.44, 0.10))], cloak, n=18, axis='Z', smooth=True,
         jitter=0.03, seed=5)
    # 어깨 쇠 판 (각진 두 겹)
    for k in range(2):
        hull([(0.04 + dx, -0.14 + dy, 1.30 - k * 0.07 + dz) for dx in (-0.16, 0.16) for dy in (-0.12, 0.12)
              for dz in (0.0, 0.07)], dark)
    # 너덜너덜한 자락 (아래 · 뒤로 날림)
    if ragged:
        for k in range(9):
            a = math.radians(150 + k * 14)
            bx = math.cos(a) * 0.36
            shard((bx - 0.12, -0.1 + 0.02 * k, 0.32 + 0.03 * (k % 2)), math.radians(-120 - k * 4),
                  rnd.uniform(0.18, 0.34), 0.12, cloak, depth=0.03)
        for k in range(5):
            shard((-0.24, 0.0, 1.25 - k * 0.2), math.radians(188 + k * 5), rnd.uniform(0.35, 0.55), 0.16, cloak,
                  depth=0.03)
    # 두건 (뾰족한 끝이 뒤로) + 어두운 얼굴 구멍 + 바늘 끝 눈 둘
    ball((0.02, 0, 1.56), 0.2, cloak, n=14, rings=8)
    horn((-0.06, 0, 1.68), (-0.34, 0.02, 1.78), 0.11, cloak, bend=(0, 0, 0.06), n=7, segs=5)
    ball((0.10, -0.08, 1.53), 0.13, dark, n=12, rings=7)
    for x in (0.12, 0.2):
        ball((x, -0.2, 1.55), 0.022, eye, n=6, rings=4)
    # 팔: 앞으로 뻗어 칼 쥠 · 뒤 팔은 망토 안
    limb((0.12, -0.08, 1.30), (0.42, -0.14, 1.02), 0.08, 0.06, cloak, n=6)
    ball((0.44, -0.14, 1.0), 0.06, dark, n=8, rings=5)
    # 칼: 길고 살짝 휜 외날 (아래 앞으로)
    slab([(0.0, 0.03), (0.86, 0.06), (1.02, 0.0), (0.86, -0.02), (0.0, -0.03)], 0.025, blade, y=-0.15, inset=0.3,
         loc=(0.44, 0, 1.0), rot=(0, 22, 0))
    box((0.04, 0.06, 0.16), (0.46, -0.15, 0.99), rot=(0, 22, 0), mat=dark, bevel=0.005)


def arm_m_cloneX():
    cloak = toon('mccloak', '#bdb7aa', kind='cloth', tex=1.3)
    dark = toon('mcdark', '#4a4642', kind='cloth', tex=0.8)
    blade = toon('mcblade', '#dcd8cf', kind='metal', tex=0.5, spec=0.6, band=False)
    ink = toon('mcink', INK, flag='ink', ao=False)
    eye = glow('mceye', '#ffffff')
    rnd = random.Random(21)
    # 그림자 분신: 먹 실루엣 (뒤에 부채꼴로, 바깥일수록 작고 기움). 본체는 맨 앞
    copies = ((-0.62, 0.45, 0.94, 14), (0.58, 0.45, 0.94, -14))
    if not BOARD:
        copies = ((-1.12, 0.9, 0.8, 24), (1.06, 0.9, 0.8, -22)) + copies
    for (x, y, s, rz) in copies:
        b0 = _snap()
        _hooded(ink, ink, eye, ink, rnd=random.Random(int(x * 10) + 40))
        _xf_new(b0, loc=(x, y, 0.0), rz=rz, s=s)
    b0 = _snap()
    _hooded(cloak, dark, eye, blade, rnd=rnd)
    _xf_new(b0, loc=(0.0, -0.1, 0.0))
    if not BOARD:
        # 갈라져 나가는 결: 본체 발밑에서 분신 쪽으로 번지는 먹 획 + 땅
        for sx in (-1, 1):
            for j in range(3):
                _stroke(spline([(0.0, -0.05, 0.1 + j * 0.25), (sx * 0.4, 0.2, 0.2 + j * 0.3),
                                (sx * 0.9, 0.6, 0.15 + j * 0.35)], 4), 0.014 - j * 0.003, ink)
        ground(-1.7, 1.7, -0.7, 1.4)


def _snag(p0, h, lean, bark, rnd, branches=4, r=0.09):
    """죽은 나무 (껍질 벗겨진 앙상한 줄기 + 꺾인 가지)."""
    x, y, z = p0
    P = spline([(x, y, z - 0.1), (x + lean * 0.3, y, z + h * 0.4), (x + lean * 0.7, y, z + h * 0.75),
                (x + lean, y, z + h)], 5)
    tube3(P, [r * (1.0 - 0.8 * i / (len(P) - 1)) for i in range(len(P))], bark, n=7)
    for k in range(branches):
        i = int(len(P) * (0.35 + 0.55 * k / max(branches - 1, 1)))
        i = min(i, len(P) - 2)
        side = 1 if k % 2 else -1
        q = P[i]
        L = h * rnd.uniform(0.22, 0.38) * (1 - 0.3 * k / branches)
        horn(tuple(q), (q.x + side * L, q.y + rnd.uniform(-0.1, 0.1), q.z + L * 0.6), r * 0.55, bark,
             bend=(side * 0.05, 0, -0.08), n=5, segs=4)


def arm_f_swamp():
    water = toon('fswater', '#2e2b28', kind='cloth', tex=0.3)
    scum = toon('fsscum', '#7a756c', kind='leather', tex=1.4)
    bub = toon('fsbub', '#dcd6c8', kind='bone', tex=0.3, spec=0.6)
    bark = toon('fsbark', '#8e897f', kind='fur', tex=1.6)
    mud = toon('fsmud', '#6a655d', kind='leather', tex=1.5)
    cloud = toon('fscloud', '#a8a397', kind='cloth', soft=True, tex=1.3)
    cloud2 = toon('fscloud2', '#827d74', kind='cloth', soft=True, tex=1.3)
    ink = toon('fsink', INK, flag='ink', ao=False)
    rnd = random.Random(31)
    RX, RY = (1.3, 0.85) if not BOARD else (1.15, 0.78)
    # 늪 물 (검은 웅덩이, 가장자리 낮은 진흙 테)
    loft([((0, 0, -0.03), RX, RY), ((0, 0, 0.0), RX, RY)], water, n=48, axis='Z', smooth=True, jitter=0.04, seed=2)
    loft([((0, 0, -0.06), RX * 1.12, RY * 1.14), ((0, 0, -0.02), RX * 1.06, RY * 1.07)], mud, n=48, axis='Z',
         smooth=True, jitter=0.05, seed=4)
    # 뜬 썩은 거품 막 (물 위 얼룩 판 몇)
    for k in range(4):
        x, y = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.4, 0.4)
        loft([((x, y, 0.0), rnd.uniform(0.12, 0.2), rnd.uniform(0.07, 0.12)),
              ((x, y, 0.012), rnd.uniform(0.1, 0.16), rnd.uniform(0.05, 0.09))], scum, n=10, axis='Z', jitter=0.03,
             seed=k)
    # 거품: 작은 반구 무리 (끓어오름) + 터진 고리
    for k in range(16 if not BOARD else 9):
        x, y = rnd.uniform(-0.9, 0.9), rnd.uniform(-0.55, 0.5)
        if (x / RX) ** 2 + (y / RY) ** 2 > 0.7:
            continue
        r = rnd.uniform(0.04, 0.09) * (1.4 if BOARD else 1.0)
        loft([((x, y, -0.01), r, r), ((x, y, r * 0.5), r * 0.86, r * 0.86), ((x, y, r * 0.85), r * 0.5, r * 0.5),
              ((x, y, r), 0.01, 0.01)], bub, n=12, axis='Z', smooth=True)
    for (x, y) in ((-0.15, -0.15), (0.6, -0.35), (-0.5, 0.2)):
        torus(0.09, 0.012, (x, y, 0.01), mat=bub, n=16, m=4)
    # 죽은 나무 (물에서 솟은 앙상한 줄기)
    _snag((-0.75, 0.25, 0.0), 1.7 if not BOARD else 1.55, 0.25, bark, rnd, branches=5, r=0.11)
    _snag((0.8, 0.15, 0.0), 1.1 if not BOARD else 1.2, 0.42, bark, rnd, branches=3, r=0.08)
    if not BOARD:
        _snag((0.15, 0.55, 0.0), 0.7, -0.15, bark, rnd, branches=2, r=0.06)
        # 반쯤 잠긴 해골 (앞 가장자리)
        b0 = _snap()
        skull((toon('fsbone', '#e6e0d2', kind='bone', tex=1.6), ink))
        _xf_new(b0, loc=(-0.2, -0.5, -0.02), rz=-20, s=0.3)
    # 독 김은 카드 컷에서 꼬인 먹 가닥으로만 (덩이 구름은 사람처럼 읽혀 뺌)
    if not BOARD:
        for x in (-0.55, -0.25, 0.1, 0.4, 0.7):
            for j in range(2):
                xx = x + j * 0.06
                _stroke(spline([(xx, -0.3, 0.05), (xx + 0.1, -0.3, 0.3), (xx - 0.08, -0.3, 0.55), (xx + 0.09, -0.3, 0.8),
                                (xx - 0.04, -0.3, 1.0)], 3), 0.012 - j * 0.004, ink)
        ground(-1.6, 1.6, -1.0, 1.0, z=-0.06)


def arm_r_magnifier():
    wood = toon('rmwood', '#9a9184', kind='fur', tex=1.3)
    brass = toon('rmbrass', '#d0c9b8', kind='metal', tex=0.6, spec=0.6, band=False)
    iron = toon('rmiron', '#6c6760', kind='metal', tex=1.0)
    glass = toon('rmglass', '#8f8a82', ao=False, spec=0.9, tex=0.0)
    ink = toon('rmink', INK, flag='ink', ao=False)
    light = toon('rmlight', '#ffffff', flag='white', ao=False)
    flame = toon('rmflame', '#f4f1e9', ao=False)
    smoke = toon('rmsmoke', '#a8a397', kind='cloth', soft=True, tex=1.3)
    R = 0.66
    C = Vector((-0.35, 0.0, 1.55))
    TILT, TURN = -16, -14      # 렌즈 앞면이 거의 이쪽 (해는 왼쪽 위 앞), 모인 빛은 뒤 오른쪽 아래로
    # 수레: 나무 판 + 바퀴 넷 + 굴대
    box((1.5, 0.8, 0.09), (C.x, 0.0, 0.44), mat=wood, bevel=0.015)
    for x in (-0.55, 0.55):
        for y in (-0.44, 0.44):
            _wheel(C.x + x, y, 0.28, 0.27, wood, iron, spokes=10, rr=0.03)
        cyl(0.025, 0.96, (C.x + x, 0, 0.28), axis='Y', mat=iron, n=8)
    # 버팀: 판에서 기둥 꼭대기로 모인 세 다리 + 가운데 기둥
    top = Vector((C.x, 0.0, C.z - R - 0.22))
    for p in ((-0.6, -0.3, 0.48), (0.6, -0.3, 0.48), (0.0, 0.35, 0.48)):
        limb((C.x + p[0], p[1], p[2]), tuple(top), 0.04, 0.035, wood, n=6)
    cyl(0.06, top.z - 0.45, (C.x, 0, (top.z + 0.45) / 2), mat=wood, n=8)
    # 렌즈 뭉치 (원점에서 만들어 기울이고 들어 올림)
    b0 = _snap()
    t = 0.1
    loft([((0, 0, z), R * math.sqrt(max(1 - (z / t) ** 2, 0.0)) + 0.004, R * math.sqrt(max(1 - (z / t) ** 2, 0.0)) + 0.004)
          for z in [-t + 2 * t * i / 8 for i in range(9)]], glass, n=48, axis='Z', smooth=True)
    _xf_rot(b0, rx=90)
    torus(R, 0.06, (0, 0, 0), rot=(90, 0, 0), mat=brass, n=48, m=6)
    torus(R + 0.07, 0.025, (0, 0, 0), rot=(90, 0, 0), mat=iron, n=48, m=5)
    # 유리 반짝 (판화 반사 획: 왼쪽 위 반달 + 점)
    o_ = _stroke(_arc_pts(0, 0, R * 0.72, 110, 170, n=10, y=-t - 0.02), 0.035, light)
    o_['noline'] = True
    ball((-R * 0.3, -t - 0.02, R * 0.45), 0.04, light, n=8, rings=5)['noline'] = True
    for sx in (-1, 1):
        cyl(0.05, 0.14, (sx * (R + 0.1), 0, 0), axis='X', mat=iron, n=8)
    _xf_rot(b0, rx=TILT, rz=TURN)
    by = _snap()
    yk = [(-(R + 0.16), 0, 0.0), (-(R + 0.14), 0, -R * 0.6), (-R * 0.5, 0, -R - 0.18), (0, 0, -R - 0.22),
          (R * 0.5, 0, -R - 0.18), (R + 0.14, 0, -R * 0.6), (R + 0.16, 0, 0.0)]
    tube3(spline(yk, 4), 0.045, iron, n=7)
    _xf_rot(by, rz=TURN)
    # 모인 햇빛: 렌즈 뒤 테두리에서 한 점 (오른쪽 아래 땅) 으로 좁아지는 흰 원뿔 + 탄 자리 불꽃
    F = Vector((1.2, 0.7, -1.53)) if not BOARD else Vector((1.0, 0.6, -1.53))
    M = (Matrix.Rotation(math.radians(TURN), 4, 'Z') @ Matrix.Rotation(math.radians(TILT), 4, 'X'))
    rim_pts = [tuple(M @ Vector((math.cos(a) * R * (0.92 if not BOARD else 0.7), 0.12, math.sin(a) * R * (0.92 if not BOARD else 0.7))))
               for a in (2 * math.pi * k / 16 for k in range(16))]
    cone = hull(rim_pts + [tuple(F)], light)
    if BOARD:
        cone['noline'] = True
    for k in range(6):
        ang = math.radians(70 + (k - 2.5) * 16)
        shard((F.x + (k - 2.5) * 0.05, F.y - 0.08, F.z), ang, 0.34 + 0.12 * (k % 2), 0.12, flame, depth=0.04)
    _xf_new(b0, loc=tuple(C))
    if not BOARD:
        # 해에서 오는 평행 빛줄 (왼쪽 위에서 렌즈로) + 탄 자리 연기 가닥 + 땅
        for k in range(5):
            o = (k - 2) * 0.26
            a = C + Vector((-0.2 + o * 0.5, -0.3, 0.2 + o * 0.6))
            _stroke([tuple(a + Vector((-0.9, 0, 0.95))), tuple(a)], 0.011, ink)
        Fw = C + F
        for k in range(3):
            x = Fw.x - 0.08 + k * 0.1
            _stroke(spline([(x, -0.3, Fw.z + 0.3), (x + 0.1, -0.3, Fw.z + 0.6), (x - 0.06, -0.3, Fw.z + 0.9),
                            (x + 0.08, -0.3, Fw.z + 1.2)], 3), 0.013, ink)
        ball((Fw.x + 0.05, -0.1, Fw.z + 1.25), 0.16, smoke, n=10, rings=6)
        ground(-1.6, 1.6, -0.8, 0.8, z=Fw.z)


WEAPONS.update({
    'arm_m_cloneX': (arm_m_cloneX, (8, 14), NAVY),
    'arm_f_swamp': (arm_f_swamp, (30, 16), NAVY),
    'arm_r_magnifier': (arm_r_magnifier, (8, 20), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷만. 값 (밝기) 으로만 그림 -> 후처리가 종이 · 해칭 · 교차 해칭 + 굵은 떨리는 펜 윤곽.
# 빛나는 것은 종이 흰 자리 (glow), 가장 어두운 것은 먹 채움 (flag ink).
def _noline(before):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob['noline'] = True


def fx_shot_pen():
    """탄: 오른쪽 쇠 탄두 (위 빛 · 아래 해칭), 뒤로 해칭한 화약 연기 방울 셋이 작아지며 끌림 + 속도 먹 획."""
    lead = toon('pfs_lead', '#cfc9bc', kind='metal', spec=0.5, tex=0.6)
    puff = toon('pfs_puff', '#e6e2d8', kind='cloth', soft=True, tex=0.4)
    hole = toon('pfs_hole', INK, flag='ink', ao=False)
    loft([((x, 0, 0), r, r) for x, r in ((-0.1, 0.1), (0.18, 0.105), (0.28, 0.095), (0.37, 0.065), (0.44, 0.02))],
         lead, n=12, smooth=True)
    torus(0.1, 0.012, (0.02, 0, 0), rot=(0, 90, 0), mat=hole, n=14, m=4)
    for x, z, r in ((-0.2, 0.01, 0.1), (-0.38, -0.02, 0.08), (-0.54, 0.02, 0.06)):
        ball((x, 0.05, z), r, puff, n=12, rings=7)
    for z, x0, x1 in ((0.13, -0.08, -0.62), (-0.13, -0.1, -0.56)):
        _stroke(spline([(x0, -0.1, z), ((x0 + x1) / 2, -0.1, z * 1.05), (x1, -0.1, z * 0.9)], 3), 0.014, hole)


def fx_beam_pen():
    """광선 토막: 가운데 종이 흰 심, 위아래로 해칭 띠 → 교차 해칭 띠, 바깥 가장자리만 떨리는 펜 선."""
    hole = toon('pfb_hole', INK, flag='ink', ao=False)
    b0 = _snap()
    X = 1.0
    core = glow('pfb_core', None)
    mid = toon('pfb_mid', '#ffffff', ao=False)
    deep = toon('pfb_deep', '#5a5a5a', ao=False)
    prism([(-X, 0.25), (X, 0.25), (X, -0.25), (-X, -0.25)], 0.02, deep, y=0.06, bevel=0)
    prism([(-X, 0.16), (X, 0.16), (X, -0.16), (-X, -0.16)], 0.02, mid, y=0.03, bevel=0)
    prism([(-X, 0.075), (X, 0.075), (X, -0.075), (-X, -0.075)], 0.02, core, y=0.0, bevel=0)
    _noline(b0)
    for sgn in (1, -1):
        pts = [(-X + 2 * X * i / 16, -0.05, sgn * (0.25 + 0.008 * math.sin(i * 1.9 + sgn))) for i in range(17)]
        b1 = _snap()
        tube3(pts, 0.016, hole, n=5)
        _noline(b1)


def fx_boom_pen():
    """폭발: 종이 흰 톱니 불빛이 가운데서 터지고, 둘레로 해칭한 연기 덩이가 부풀며, 그 사이로 먹 파편 혀가 튐."""
    smoke = toon('pfo_smoke', '#d6d2c8', kind='cloth', soft=True, tex=0.5)
    hole = toon('pfo_hole', INK, flag='ink', ao=False)
    flash = glow('pfo_flash', None)
    rnd = random.Random(511)
    for i in range(8):
        a = 2 * math.pi * i / 8 + rnd.uniform(-0.15, 0.15)
        r = rnd.uniform(0.17, 0.21)
        ball((math.cos(a) * 0.32, 0.12, math.sin(a) * 0.32), r, smoke, n=14, rings=8)
    for i in range(7):
        a = 2 * math.pi * (i + 0.5) / 7 + rnd.uniform(-0.1, 0.1)
        shard((math.cos(a) * 0.3, -0.02, math.sin(a) * 0.3), a, 0.26, 0.09, hole, depth=0.03)
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        r = 0.3 if i % 2 == 0 else 0.17
        r *= rnd.uniform(0.9, 1.08)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    prism(pts, 0.04, flash, y=-0.06, bevel=0)


def fx_smoke_pen():
    """연기 덩이: 부푼 덩이 다섯, 빛 반대쪽 (오른쪽 아래) 에 해칭 · 교차 해칭, 떨리는 펜 윤곽."""
    smoke = toon('pfm_smoke', '#d9d5cb', kind='cloth', soft=True, tex=0.5)
    for x, z, r in ((-0.2, -0.1, 0.27), (0.2, -0.12, 0.26), (0.02, 0.16, 0.3), (-0.32, 0.14, 0.17), (0.33, 0.1, 0.17)):
        ball((x, 0, z), r, smoke, n=14, rings=8)


def fx_ring_pen():
    """충격파 고리: 위에서 본 관 고리, 왼쪽 위는 종이 빛 · 오른쪽 아래는 해칭, 안팎 떨리는 펜 선. 가운데는 빈다."""
    ring = toon('pfr_ring', '#dad6cc', kind='cloth', soft=True, tex=0.3)
    torus(0.5, 0.065, (0, 0, 0), rot=(90, 0, 0), mat=ring, n=64, m=10)


WEAPONS.update({
    'fx_shot_pen': (fx_shot_pen, (0, 0), NAVY),
    'fx_beam_pen': (fx_beam_pen, (0, 0), NAVY),
    'fx_boom_pen': (fx_boom_pen, (0, 0), NAVY),
    'fx_smoke_pen': (fx_smoke_pen, (0, 0), NAVY),
    'fx_ring_pen': (fx_ring_pen, (0, 0), NAVY),
})
