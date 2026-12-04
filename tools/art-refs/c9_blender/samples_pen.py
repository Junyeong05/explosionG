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
