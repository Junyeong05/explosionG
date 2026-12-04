"""c11 blueprint 샘플 모델: 곡사포 (포격) · 위성 레이저 (공중) · 곰덫 (함정).

도면 형태 언어: 장난감 비율 금지. 실제 기계처럼 부품이 나뉘고 (볼트 · 띠 · 경첩 · 받침),
모서리가 또렷해서 Freestyle 선이 부품 경계를 그대로 그린다.
좌표: X = 오른쪽(앞), Z = 위, -Y = 카메라 쪽.
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
import rig
from rig import toon, glow, box, cyl, prism, hull, limb, torus, loft, _link
import style_blueprint as SB

STEEL = '#c8c8c8'


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _xf_new(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def _M(loc=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0):
    return (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
            @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X'))


def tube3(pts, r, mat, n=8, name='tube3', side=(0, 1, 0), sq=(1.0, 1.0), **kw):
    """3D 점을 따라가는 관 (sq: 단면 납작하게 = 판 스프링)."""
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector(side).normalized()
        if abs(u.dot(t)) > 0.95:
            u = Vector((0, 0, 1))
        w = t.cross(u).normalized(); u = w.cross(t).normalized()
        rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * (k + 0.5) / n) * sq[0]
                                        + w * math.sin(2 * math.pi * (k + 0.5) / n) * sq[1]) * rr)
                      for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=50, **kw)


def chain3(a, b, links, mat, R=0.045, r=0.011, sag=0.0):
    """a -> b 사슬 (고리가 번갈아 눕고 섬)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    al = math.degrees(math.atan2(d.y, d.x))
    pitch = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    for i in range(links):
        t = (i + 0.5) / links
        p = a.lerp(b, t) + Vector((0, 0, -sag * 4 * t * (1 - t)))
        torus(R, r, tuple(p), rot=(90 if i % 2 else 0, pitch, al), mat=mat, n=12, m=6, sq=1.55, name='link')


# ===================================================================== 포격: 곡사포
def arm_t_howitzer():
    SB.title('FIELD HOWITZER  105', 'DWG 07-114')
    steel = toon('steel', STEEL)
    mid = toon('mid', '#9a9a9a')
    tyre = toon('tyre', '#6a6a6a')
    sec = toon('sec', '#b0b0b0', flag='section')
    hole = toon('hole', '#000000', flag='dark')
    # --- 바퀴 둘 (고무 + 림 + 허브 + 볼트 + 트레드)
    for y in (-0.52, 0.52):
        s = -1 if y < 0 else 1
        cyl(0.42, 0.17, (0, y, 0.42), axis='Y', mat=tyre, n=28)
        cyl(0.29, 0.19, (0, y, 0.42), axis='Y', mat=steel, n=28)
        cyl(0.2, 0.21, (0, y, 0.42), axis='Y', mat=mid, n=20)
        cyl(0.075, 0.27, (0, y, 0.42), axis='Y', mat=steel, n=12)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            cyl(0.022, 0.03, (0.14 * math.cos(a), y + s * 0.105, 0.42 + 0.14 * math.sin(a)), axis='Y', mat=steel,
                n=6, smooth=False)
        for k in range(26):
            a = 2 * math.pi * k / 26
            box((0.035, 0.16, 0.055), (0.43 * math.cos(a), y, 0.42 + 0.43 * math.sin(a)),
                rot=(0, -math.degrees(a), 0), mat=tyre, bevel=0)
    cyl(0.055, 1.0, (0, 0, 0.42), axis='Y', mat=mid, n=12)
    # --- 받침 (안장 + 옆판)
    box((0.46, 0.5, 0.16), (0.0, 0, 0.56), mat=steel, bevel=0.01)
    for y in (-0.2, 0.2):
        prism([(-0.3, 0.6), (0.28, 0.6), (0.16, 0.98), (-0.18, 0.98)], 0.05, steel, y=y, bevel=0.006)
    cyl(0.07, 0.52, (0.05, 0, 0.92), axis='Y', mat=mid, n=12)          # 귀축 (trunnion)
    # --- 다리 (벌어진 두 갈래) + 삽 + 가로대
    for s in (-1, 1):
        limb((-0.12, s * 0.17, 0.5), (-1.85, s * 0.5, 0.13), 0.075, 0.05, steel, n=4, phase=0)
        prism([(-2.02, 0.2), (-1.8, 0.2), (-1.84, 0.02), (-1.98, -0.06)], 0.16, sec, y=s * 0.5, bevel=0.006)
    limb((-0.95, -0.33, 0.33), (-0.95, 0.33, 0.33), 0.03, 0.03, mid, n=6)
    torus(0.07, 0.016, (-2.0, 0, 0.17), rot=(90, 0, 0), mat=mid, n=12, m=5)
    limb((-1.85, -0.5, 0.15), (-2.0, 0, 0.17), 0.025, 0.025, mid, n=6)
    limb((-1.85, 0.5, 0.15), (-2.0, 0, 0.17), 0.025, 0.025, mid, n=6)
    # --- 방패 (윗변 비스듬)
    hull([(0.36, -0.58, 0.62), (0.36, 0.58, 0.62), (0.4, -0.58, 0.62), (0.4, 0.58, 0.62),
          (0.3, -0.58, 1.16), (0.3, 0.58, 1.16), (0.34, -0.58, 1.16), (0.34, 0.58, 1.16),
          (0.3, -0.2, 1.3), (0.34, -0.2, 1.3), (0.3, 0.2, 1.3), (0.34, 0.2, 1.3)], steel)
    # --- 손잡이 바퀴 (고각)
    torus(0.1, 0.013, (-0.22, -0.33, 0.76), rot=(90, 0, 0), mat=mid, n=16, m=5)
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((-0.22, -0.33, 0.76), (-0.22 + 0.1 * math.cos(a), -0.33, 0.76 + 0.1 * math.sin(a)), 0.008, 0.008, mid,
             n=4)
    limb((-0.22 + 0.1, -0.33, 0.76), (-0.22 + 0.1, -0.4, 0.76), 0.012, 0.012, mid, n=6)
    limb((-0.22, -0.28, 0.76), (-0.1, -0.22, 0.8), 0.015, 0.015, mid, n=6)
    # --- 평형기 (스프링 통)
    for s in (-1, 1):
        limb((-0.25, s * 0.25, 0.6), (0.2, s * 0.25, 1.08), 0.045, 0.035, mid, n=8)
    SB.cross((0, -0.62, 0.42), 0.42)
    SB.callout((0.0, -0.62, 0.62), 3, d=(0.25, 1.0), L=0.13)
    SB.callout((-1.95, -0.5, 0.05), 4, d=(-0.2, 1.0), L=0.06)
    # --- 포 (축 X, 귀축 기준으로 만들고 고각 28 도)
    b = _snap()
    cyl(0.14, 1.1, (0.15, 0, 0), axis='X', mat=steel, n=16)                     # 요람
    for x in (-0.33, 0.64):
        cyl(0.165, 0.06, (x, 0, 0), axis='X', mat=mid, n=16)
    cyl(0.065, 1.2, (0.22, 0, 0.21), axis='X', mat=mid, n=12)                   # 복좌기
    cyl(0.08, 0.07, (0.84, 0, 0.21), axis='X', mat=steel, n=12)
    cyl(0.055, 1.0, (0.1, 0, -0.2), axis='X', mat=mid, n=12)                    # 주퇴기
    for x in (-0.25, 0.5):
        box((0.06, 0.08, 0.42), (x, 0, 0.0), mat=steel, bevel=0.005)
    cyl(0.088, 1.5, (1.45, 0, 0), axis='X', r2=0.07, mat=steel, n=16)            # 포신
    cyl(0.1, 0.08, (0.74, 0, 0), axis='X', mat=mid, n=16)
    cyl(0.122, 0.27, (2.32, 0, 0), axis='X', mat=steel, n=8, smooth=False)       # 포구 제퇴기
    for x in (2.25, 2.37):
        box((0.06, 0.03, 0.12), (x, -0.105, 0), mat=hole, bevel=0)
        box((0.06, 0.03, 0.12), (x, 0.105, 0), mat=hole, bevel=0)
    cyl(0.045, 0.01, (2.46, 0, 0), axis='X', mat=hole, n=12)
    box((0.3, 0.27, 0.27), (-0.58, 0, 0), mat=sec, bevel=0.008)                 # 포미 (단면)
    limb((-0.6, -0.14, 0.05), (-0.78, -0.2, -0.12), 0.02, 0.02, mid, n=6)
    box((0.12, 0.06, 0.1), (0.12, -0.2, 0.17), mat=mid, bevel=0.006)             # 조준경
    cyl(0.03, 0.3, (0.12, -0.24, 0.27), axis='X', mat=steel, n=10)
    SB.centre((-0.75, 0, 0), (2.46, 0, 0), ext=0.05)
    SB.dim((-0.73, 0, 0.14), (2.46, 0, 0.14), '3 190', off=0.075)
    SB.callout((2.3, 0, 0.12), 1, d=(0.6, -1.0), L=0.07)
    SB.callout((0.4, 0, 0.27), 2, d=(-0.5, -1.0), L=0.09)
    EL = 22
    _xf_new(b, _M((0.05, 0, 0.92), ry=-EL))
    P = Vector((0.05, 0, 0.92))
    Rm = Matrix.Rotation(math.radians(-EL), 3, 'Y')
    SB.red_angle(P, P + Vector((1.35, 0, 0)), P + Rm @ Vector((1.35, 0, 0)), '22°')
    SB.dim((-2.02, 0, 0), (0.43, 0, 0), '4 870', off=-0.04)


# ===================================================================== 공중: 위성 레이저
def arm_satellite():
    SB.title('ORBITAL LASER  SAT-2', 'DWG 21-307')
    skin = toon('skin', '#dcdcdc')
    mid = toon('mid', '#9a9a9a')
    cell = toon('cell', '#303030', flag='dark')
    sec = toon('sec', '#b0b0b0', flag='section')
    lens = SB.glow('lens')
    # --- 몸 (팔각 기둥 + 띠 + 위 · 아래 판)
    cyl(0.36, 0.8, (0, 0, 0), mat=skin, n=8, smooth=False)
    for z in (-0.38, 0.38):
        cyl(0.385, 0.05, (0, 0, z), mat=mid, n=8, smooth=False)
    cyl(0.25, 0.1, (0, 0, 0.45), mat=mid, n=8, smooth=False)
    box((0.22, 0.02, 0.3), (0.0, -0.345, 0.05), mat=sec, bevel=0)               # 정비 문 (단면 빗금)
    for k in range(4):
        box((0.02, 0.025, 0.02), (-0.09 + k * 0.06, -0.355, -0.17), mat=mid, bevel=0)
    # --- 접시 안테나 (왼쪽 위로)
    limb((-0.1, 0, 0.5), (-0.28, 0, 0.78), 0.025, 0.025, mid, n=6)
    b = _snap()
    cyl(0.04, 0.12, (0, 0, 0), r2=0.3, mat=skin, n=24)
    cyl(0.27, 0.01, (0, 0, 0.062), mat=sec, n=24)
    limb((0, 0, 0.06), (0, 0, 0.26), 0.012, 0.008, mid, n=6)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        limb((0.27 * math.cos(a), 0.27 * math.sin(a), 0.06), (0, 0, 0.26), 0.006, 0.006, mid, n=4)
    cyl(0.025, 0.04, (0, 0, 0.27), mat=mid, n=8)
    SB.callout((0, -0.29, 0.06), 3, d=(-1.0, -0.4), L=0.08)
    _xf_new(b, _M((-0.3, 0, 0.82), ry=-32))
    # 채찍 안테나
    limb((0.15, 0.1, 0.5), (0.36, 0.1, 1.08), 0.008, 0.005, mid, n=4)
    # --- 태양판 날개 둘 (판마다 칸 2x3)
    for s in (-1, 1):
        limb((s * 0.38, 0, 0.05), (s * 0.66, 0, 0.05), 0.035, 0.035, mid, n=8)
        cyl(0.05, 0.08, (s * 0.6, 0, 0.05), axis='X', mat=skin, n=10)
        for i in range(2):
            cx = s * (0.68 + 0.225 + i * 0.47)
            box((0.45, 0.03, 0.66), (cx, 0, 0.05), mat=skin, bevel=0.004)
            for gx in range(2):
                for gz in range(3):
                    box((0.19, 0.03, 0.18), (cx - 0.105 + gx * 0.21, -0.008, 0.05 - 0.2 + gz * 0.2), mat=cell,
                        bevel=0)
            if i == 0:
                limb((cx + s * 0.225, 0, 0.05), (cx + s * 0.245, 0, 0.05), 0.02, 0.02, mid, n=6)
    # --- 추력기 넷
    for x, y in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25)):
        cyl(0.03, 0.12, (x, y, -0.46), r2=0.065, mat=mid, n=10)
    SB.callout((-0.25, -0.25, -0.52), 4, d=(-1.0, 0.5), L=0.07)
    # --- 레이저 (축 X 로 만들고 오른쪽 아래로 56 도)
    b = _snap()
    cyl(0.17, 0.52, (0.26, 0, 0), axis='X', mat=skin, n=16)
    for k in range(5):
        cyl(0.215, 0.025, (0.12 + k * 0.065, 0, 0), axis='X', mat=mid, n=16)
    cyl(0.17, 0.14, (0.59, 0, 0), axis='X', r2=0.235, mat=skin, n=16)
    cyl(0.25, 0.05, (0.685, 0, 0), axis='X', mat=mid, n=16)
    cyl(0.2, 0.02, (0.715, 0, 0), axis='X', mat=lens, n=20)
    cyl(0.1, 0.07, (0.0, 0, 0), axis='X', mat=mid, n=12)
    SB.centre((-0.1, 0, 0), (0.73, 0, 0), ext=0.25)
    SB.callout((0.72, 0, -0.12), 2, d=(0.8, 0.6), L=0.07)
    SB.red((0.72, 0, 0), r=0.085, text='f 0.8', d=(1.0, -0.2))
    _xf_new(b, _M((0.08, 0, -0.42), ry=56))
    SB.centre((0, 0, -0.55), (0, 0, 0.56), ext=0.06)
    SB.callout((-1.52, -0.02, 0.3), 1, d=(-0.2, -1.0), L=0.06)
    SB.dim((-1.62, 0, -0.28), (-0.66, 0, -0.28), '2×470', off=-0.05)


# ===================================================================== 함정: 곰덫
def _jaw(s, ang, R, mat, tooth):
    """반원 턱 (y 쪽 s), 경첩 X 축으로 ang 도 세움. 위 가장자리에 톱니."""
    b = _snap()
    bm = bmesh.new()
    n = 26
    h, t = 0.085, 0.032
    rings = []
    for i in range(n + 1):
        f = math.pi * i / n
        c, sn = math.cos(f), math.sin(f) * s
        quad = [(c * (R - t / 2), sn * (R - t / 2), 0), (c * (R + t / 2), sn * (R + t / 2), 0),
                (c * (R + t / 2), sn * (R + t / 2), h), (c * (R - t / 2), sn * (R - t / 2), h)]
        rings.append([bm.verts.new(q) for q in quad])
    for A, B in zip(rings, rings[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _link(bm, 'jaw', mat)
    # 톱니: 아래가 넓고 위로 뾰족, 살짝 안쪽으로
    T = 9
    for k in range(T):
        f0 = math.pi * (k + 0.12) / T
        f1 = math.pi * (k + 0.88) / T
        fm = (f0 + f1) / 2
        pts = []
        for f in (f0, f1):
            for rr in (R - t / 2, R + t / 2):
                pts.append((math.cos(f) * rr, s * math.sin(f) * rr, h - 0.005))
        tip = (math.cos(fm) * (R - 0.05), s * math.sin(fm) * (R - 0.05), h + 0.13)
        pts += [tip, (tip[0] * 1.002, tip[1] * 1.002, tip[2])]
        hull(pts, tooth)
    if s < 0:
        SB.callout((0, s * R, h + 0.11), 1, d=(0.3, 1.0), L=0.09)
        SB.red((math.cos(math.pi * 0.72) * R, s * math.sin(math.pi * 0.72) * R, h + 0.06), r=0.05, text='R 2',
               d=(-1.0, 0.6))
    _xf_new(b, _M(rx=s * ang))


def arm_tr_bear():
    SB.title('JAW TRAP  Nº 4', 'DWG 33-019')
    iron = toon('iron', '#c8c8c8')
    mid = toon('mid', '#9a9a9a')
    sec = toon('sec', '#b0b0b0', flag='section')
    R = 0.52
    # --- 바닥 막대 · 경첩 받침
    box((1.32, 0.13, 0.045), (0, 0, 0.022), mat=mid, bevel=0.005)
    for x in (-R, R):
        box((0.1, 0.16, 0.08), (x, 0, 0.04), mat=iron, bevel=0.006)
        cyl(0.025, 0.2, (x, 0, 0.06), axis='Y', mat=mid, n=8)
    # --- 턱 둘 (열림 38 도)
    for s in (-1, 1):
        _jaw(s, 14, R, iron, iron)
    # --- 발판 · 걸쇠
    cyl(0.16, 0.025, (0, 0.04, 0.07), mat=sec, n=24)
    cyl(0.03, 0.05, (0, 0.04, 0.045), mat=mid, n=8)
    box((0.03, 0.26, 0.018), (0.0, -0.17, 0.06), mat=mid, bevel=0)
    # --- 판 스프링 둘 (U 자 납작 띠) + 고리
    for sx in (-1, 1):
        path = [(sx * 0.5, 0, 0.17), (sx * 0.7, 0, 0.16), (sx * 0.88, 0, 0.14), (sx * 0.97, 0, 0.1),
                (sx * 0.97, 0, 0.05), (sx * 0.9, 0, 0.025), (sx * 0.72, 0, 0.025), (sx * 0.6, 0, 0.03)]
        tube3(path, 0.065, iron, n=4, sq=(1.0, 0.35), side=(0, 0, 1))
        torus(0.1, 0.018, (sx * 0.58, 0, 0.12), rot=(0, 90, 0), mat=mid, n=16, m=5, sq=0.9)
    # --- 사슬 + 말뚝 고리
    chain3((1.0, -0.02, 0.06), (1.36, -0.42, 0.02), 5, mid, R=0.05, r=0.012)
    torus(0.085, 0.02, (1.44, -0.5, 0.02), rot=(0, 0, 0), mat=iron, n=16, m=5)
    limb((1.44, -0.5, 0.3), (1.44, -0.5, -0.25), 0.03, 0.012, iron, n=4)
    torus(0.05, 0.014, (1.44, -0.5, 0.32), rot=(90, 0, 0), mat=mid, n=12, m=5)
    # --- 주석
    SB.centre((-1.0, 0, 0.03), (1.0, 0, 0.03), ext=0.06)
    SB.centre((0, -0.62, 0.03), (0, 0.62, 0.03), ext=0.08)
    SB.callout((0.8, 0, 0.16), 2, d=(0.3, -1.0), L=0.1)
    SB.callout((-0.06, 0.04, 0.085), 3, d=(-1.0, -0.55), L=0.2)
    SB.callout((1.44, -0.5, -0.2), 4, d=(1.0, 0.2), L=0.05)
    SB.dim((-R, 0, 0.0), (R, 0, 0.0), 'Ø 1 040', off=0.26)


WEAPONS = {
    'arm_t_howitzer': (arm_t_howitzer, (5, 18), rig.NAVY),
    'arm_satellite': (arm_satellite, (12, 24), rig.NAVY),
    'arm_tr_bear': (arm_tr_bear, (48, 14), rig.NAVY),
}
