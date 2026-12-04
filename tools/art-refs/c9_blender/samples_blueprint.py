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


# ===================================================================== c11 4차: 청사진이 딱 맞는 무기 넷
# 정밀 기계 (레일건 · 속사포 · 자석탑 · 미사일 포드). 카드 컷 = 청사진 종이 + 주석, 판 컷 (C11_CUT=board) =
# 종이 · 주석 없이 흰 하늘빛 선 + 청사진 파랑 면 (style_blueprint_post 가 가름). 판 컷은 긴 것을 기울여 원을 채움.
import os
BOARD = os.environ.get('C11_CUT') == 'board'


def _mats():
    return dict(steel=toon('steel', STEEL), mid=toon('mid', '#9a9a9a'), dk=toon('dkm', '#6a6a6a'),
                sec=toon('sec', '#b0b0b0', flag='section'), hole=toon('hole', '#000000', flag='dark'),
                lit=SB.glow('lit'))


def teeth(c, R, n, size, mat, axis='Z', z=0.0):
    """톱니 (축 Z: XY 원 둘레, 축 Y: XZ 원 둘레)."""
    for k in range(n):
        a = 2 * math.pi * k / n
        if axis == 'Z':
            box(size, (c[0] + R * math.cos(a), c[1] + R * math.sin(a), c[2]), rot=(0, 0, math.degrees(a)), mat=mat,
                bevel=0)
        else:
            box(size, (c[0] + R * math.cos(a), c[1], c[2] + R * math.sin(a)), rot=(0, -math.degrees(a), 0), mat=mat,
                bevel=0)


def bolts(c, R, n, mat, z, r=0.03, h=0.03):
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        cyl(r, h, (c[0] + R * math.cos(a), c[1] + R * math.sin(a), z), mat=mat, n=6, smooth=False)


# ------------------------------------------------------------------ 광선: 레일건
def arm_railgun():
    SB.title('RAILGUN  RG-7  ELEVATION', 'DWG 41-202')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    # --- 뒤 몸통 (기관부): 비스듬한 윗면 + 냉각 핀
    hull([(-1.1, s * 0.26, z) for s in (-1, 1) for z in (-0.3, 0.2)] +
         [(-0.9, s * 0.26, 0.34) for s in (-1, 1)] + [(0.3, s * 0.26, 0.34) for s in (-1, 1)] +
         [(0.42, s * 0.26, z) for s in (-1, 1) for z in (-0.3, 0.22)], steel)
    for k in range(6):
        box((0.04, 0.56, 0.2), (-0.86 + k * 0.1, 0, 0.06), mat=mid, bevel=0)
    box((0.5, 0.02, 0.22), (-0.05, -0.27, -0.1), mat=sec, bevel=0)                   # 점검 문 (단면)
    # --- 레일 둘 (위 · 아래) + 사이 홈
    for z in (0.15, -0.15):
        box((2.7, 0.26, 0.12), (1.75, 0, z), mat=steel, bevel=0.005)
    box((2.7, 0.12, 0.18), (1.75, 0.04, 0), mat=hole, bevel=0)
    # --- 코일 고리 다섯 (가운데 넓은 감김 + 양 테) + 위 방열 핀
    for k in range(5):
        x = 0.72 + k * 0.48
        cyl(0.33, 0.2, (x, 0, 0), axis='X', mat=mid, n=20)
        for dx in (-0.115, 0.115):
            cyl(0.39, 0.04, (x + dx, 0, 0), axis='X', mat=steel, n=20)
    # --- 위 냉각 통 (기관부 위 -> 첫 코일)
    cyl(0.12, 1.5, (0.0, 0, 0.52), axis='X', mat=steel, n=14)
    for x in (-0.6, 0.6):
        box((0.08, 0.16, 0.2), (x, 0, 0.4), mat=mid, bevel=0)
    tube3([(0.75, 0, 0.52), (0.95, 0, 0.5), (1.08, 0, 0.44), (1.2, 0, 0.38)], 0.04, dk, n=6)
    # --- 포구 (레일 끝 받침 + 안내판)
    box((0.16, 0.5, 0.58), (3.15, 0, 0), mat=steel, bevel=0.01)
    for z in (0.24, -0.24):
        box((0.4, 0.32, 0.06), (3.33, 0, z), mat=mid, bevel=0)
    # --- 탄 (레일 사이 빛나는 쇳조각)
    box((0.3, 0.1, 0.13), (2.75, -0.06, 0), mat=lit, bevel=0)
    # --- 축전기 묶음 (뒤 아래, 통 셋) + 띠
    for k in range(3):
        x = -0.85 + k * 0.3
        cyl(0.13, 0.46, (x, 0, -0.58), mat=steel, n=16)
        cyl(0.1, 0.05, (x, 0, -0.32), mat=mid, n=12)
        cyl(0.03, 0.06, (x - 0.04, 0, -0.27), mat=dk, n=6)
    box((0.96, 0.32, 0.05), (-0.55, 0, -0.78), mat=mid, bevel=0)
    box((0.96, 0.3, 0.05), (-0.55, 0, -0.5), mat=dk, bevel=0)
    # --- 굵은 전선 (축전기 -> 첫 코일)
    tube3([(-0.25, 0, -0.42), (0.2, 0, -0.5), (0.6, 0, -0.4), (0.75, 0, -0.28)], 0.04, dk, n=6)
    tube3([(-0.25, 0.08, -0.48), (0.25, 0.08, -0.58), (0.8, 0.08, -0.46), (1.23, 0.08, -0.28)], 0.035, dk, n=6)
    # --- 받침 (귀축 + 기둥 + 밑판)
    cyl(0.11, 0.6, (1.5, 0, -0.42), axis='Y', mat=mid, n=12)
    prism([(1.2, -0.3), (1.8, -0.3), (1.66, -0.66), (1.34, -0.66)], 0.5, steel, bevel=0.01)
    box((0.28, 0.3, 0.42), (1.5, 0, -0.86), mat=steel, bevel=0.01)
    box((0.9, 0.6, 0.08), (1.5, 0, -1.1), mat=mid, bevel=0.005)
    for x in (1.14, 1.86):
        cyl(0.03, 0.04, (x, -0.2, -1.04), mat=dk, n=6, smooth=False)
    # --- 주석
    SB.centre((-1.1, 0, 0), (3.53, 0, 0), ext=0.03)
    SB.dim((-1.1, 0, 0.64), (3.53, 0, 0.64), '4 630', off=0.06)
    SB.callout((2.6, 0, 0.21), 1, d=(0.5, -1.0), L=0.05)
    SB.callout((1.68, 0, -0.33), 2, d=(0.3, 1.0), L=0.1)
    SB.callout((-0.85, 0, -0.8), 3, d=(-0.6, 1.0), L=0.05)
    SB.callout((1.5, 0, -1.14), 4, d=(1.0, 0.5), L=0.05)
    SB.red((2.75, 0, 0), r=0.05, text='Mach 7', d=(0.5, 1.0))
    SB.parts([('1', 'RAIL PAIR'), ('2', 'COIL x6'), ('3', 'CAPACITOR'), ('4', 'MOUNT')])


# ------------------------------------------------------------------ 포격: 속사포 포탑
def arm_t_rapid():
    SB.title('AUTOCANNON TURRET  AT-30', 'DWG 52-118')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    brass = toon('brass', '#b8b8b8')
    # --- 밑판 · 회전 톱니 고리 · 구동 톱니 + 모터
    cyl(0.98, 0.12, (0, 0, 0.06), mat=mid, n=40)
    bolts((0, 0, 0), 0.9, 12, dk, 0.135)
    cyl(0.8, 0.12, (0, 0, 0.18), mat=steel, n=40)
    teeth((0, 0, 0.18), 0.82, 44, (0.06, 0.05, 0.1), steel)
    cyl(0.17, 0.12, (0.42, -0.92, 0.18), mat=steel, n=16)
    teeth((0.42, -0.92, 0.18), 0.18, 12, (0.05, 0.04, 0.1), steel)
    box((0.3, 0.26, 0.28), (0.42, -0.92, 0.0), mat=sec, bevel=0.01)                # 모터 (단면)
    # --- 포탑 몸 (앞이 기운 상자)
    hull([(-0.66, s * 0.52, 0.24) for s in (-1, 1)] + [(0.56, s * 0.52, 0.24) for s in (-1, 1)] +
         [(-0.56, s * 0.44, 0.84) for s in (-1, 1)] + [(0.18, s * 0.44, 0.88) for s in (-1, 1)] +
         [(0.6, s * 0.48, 0.52) for s in (-1, 1)], steel)
    box((0.3, 0.3, 0.08), (-0.25, 0, 0.9), mat=mid, bevel=0.01)                    # 해치
    cyl(0.1, 0.06, (-0.25, 0, 0.96), mat=dk, n=12)
    box((0.12, 0.2, 0.18), (0.05, 0.28, 0.96), mat=mid, bevel=0.01)                # 조준경
    box((0.04, 0.16, 0.1), (0.13, 0.28, 0.98), mat=lit, bevel=0)
    # --- 고각 톱니 (옆, 부채꼴)
    cyl(0.26, 0.04, (0.32, -0.55, 0.56), axis='Y', mat=mid, n=24)
    teeth((0.32, -0.55, 0.56), 0.27, 18, (0.04, 0.04, 0.05), mid, axis='Y')
    cyl(0.06, 0.08, (0.32, -0.58, 0.56), axis='Y', mat=dk, n=10)
    # --- 포 (축 X 로 만들고 고각)
    g = _snap()
    box((0.36, 0.3, 0.3), (0.62, 0, 0), mat=steel, bevel=0.01)                     # 방패 (포 막이)
    cyl(0.12, 0.9, (1.2, 0, 0), axis='X', mat=mid, n=16)                            # 냉각 덮개
    for k in range(6):
        box((0.06, 0.03, 0.06), (0.86 + k * 0.13, -0.11, 0.0), mat=hole, bevel=0)
    cyl(0.065, 0.7, (1.95, 0, 0), axis='X', mat=steel, n=12)                        # 포신
    cyl(0.11, 0.2, (2.35, 0, 0), axis='X', mat=steel, n=8, smooth=False)            # 포구 제퇴기
    for x in (2.3, 2.4):
        box((0.04, 0.03, 0.12), (x, -0.1, 0), mat=hole, bevel=0)
    cyl(0.04, 0.01, (2.46, 0, 0), axis='X', mat=hole, n=10)
    SB.centre((0.45, 0, 0), (2.47, 0, 0), ext=0.06)
    SB.dim((0.78, 0, 0.13), (2.45, 0, 0.13), '1 670', off=0.06)
    SB.callout((2.35, 0, 0.11), 1, d=(0.4, -1.0), L=0.06)
    SB.red((2.36, 0, 0), r=0.06, text='+40 mm', d=(0.9, 0.7))
    _xf_new(g, _M((0.0, 0, 0.6), ry=-24))
    # --- 탄통 (옆, 단면 빗금) + 탄띠 (탄통 -> 포)
    box((0.52, 0.3, 0.44), (-0.22, -0.68, 0.58), mat=sec, bevel=0.01)
    box((0.56, 0.32, 0.05), (-0.22, -0.68, 0.81), mat=mid, bevel=0.005)
    pts = []
    for k in range(9):
        t = k / 8
        x = -0.1 + 0.62 * t
        y = -0.6 + 0.45 * t
        z = 0.86 + 0.32 * math.sin(math.pi * t * 0.85)
        pts.append((x, y, z))
    for (x, y, z), (x2, y2, z2) in zip(pts, pts[1:]):
        a = math.degrees(math.atan2(z2 - z, x2 - x))
        cyl(0.03, 0.2, ((x + x2) / 2, y, (z + z2) / 2), rot=(90, 0, 0), mat=brass, n=8)
        box((0.07, 0.24, 0.02), ((x + x2) / 2, y, (z + z2) / 2 - 0.04), rot=(0, -a, 0), mat=dk, bevel=0)
    SB.callout(pts[4], 2, d=(-0.6, -1.0), L=0.1)
    SB.callout((-0.22, -0.83, 0.45), 3, d=(-1.0, 0.3), L=0.06)
    SB.callout((0.6, -0.86, 0.18), 4, d=(0.6, 1.0), L=0.06)
    SB.parts([('1', 'BARREL 30 mm'), ('2', 'BELT FEED'), ('3', 'AMMO BOX'), ('4', 'RING GEAR')])


# ------------------------------------------------------------------ 장판: 자석탑
def arm_magnet():
    SB.title('ELECTROMAGNET TOWER  EM-3', 'DWG 63-044')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    coil = toon('coil', '#a8a8a8')
    # --- 밑돌 (두 단) + 볼트
    box((1.5, 1.1, 0.16), (0, 0, 0.08), mat=mid, bevel=0.01)
    box((1.04, 0.84, 0.16), (0, 0, 0.24), mat=steel, bevel=0.01)
    for x in (-0.62, 0.62):
        for y in (-0.42, 0.42):
            cyl(0.035, 0.05, (x, y, 0.18), mat=dk, n=6, smooth=False)
    # --- 기둥 (가늘어지는 각기둥) + 애자 원판
    box((0.52, 0.52, 1.24), (0, 0, 0.94), mat=steel, taper=(0.7, 0.7), bevel=0.01)
    for z in (0.5, 0.8, 1.1, 1.4):
        cyl(0.33 - (z - 0.5) * 0.09, 0.05, (0, 0, z), mat=mid, n=20)
    box((0.3, 0.03, 0.5), (0, -0.27, 0.85), mat=sec, bevel=0)                       # 점검 문 (단면)
    # --- 멍에 (가로 쇠) + 말굽 팔 둘 (코일 감김) + 극편
    box((1.44, 0.4, 0.28), (0, 0, 1.72), mat=steel, bevel=0.01)
    for sx in (-1, 1):
        x = sx * 0.56
        box((0.3, 0.32, 1.0), (x, 0, 2.3), mat=dk, bevel=0.005)
        for k in range(9):
            cyl(0.25, 0.07, (x, 0, 1.98 + k * 0.08), mat=coil, n=20)
        for z in (1.92, 2.7):
            cyl(0.29, 0.04, (x, 0, z), mat=steel, n=20)
        # 극편 (안쪽으로 굽은 머리)
        hull([(x - 0.2, s * 0.2, 2.8) for s in (-1, 1)] + [(x + 0.2, s * 0.2, 2.8) for s in (-1, 1)] +
             [(x - sx * 0.2, s * 0.2, 3.04) for s in (-1, 1)] + [(x + sx * 0.08, s * 0.2, 3.04) for s in (-1, 1)] +
             [(x - sx * 0.3, s * 0.2, 2.92) for s in (-1, 1)], sec if sx < 0 else steel)
        box((0.05, 0.03, 0.2), (x - sx * 0.25, -0.21, 2.93), mat=lit, bevel=0)        # 극 끝 빛
    # --- 전선 (기둥 -> 코일)
    for sx in (-1, 1):
        tube3([(sx * 0.12, -0.2, 1.5), (sx * 0.3, -0.24, 1.6), (sx * 0.4, -0.24, 1.9), (sx * 0.38, -0.2, 2.1)],
              0.03, dk, n=6)
    # --- 주석: 자기력선 (극 사이 점선 호) · 치수 · 번호 · 빨간 연필
    if not BOARD:
        for h in (0.32, 0.62, 0.95):
            pts = []
            for i in range(25):
                t = i / 24
                x = -0.36 + 0.72 * t
                z = 3.0 + h * math.sin(math.pi * t)
                pts.append((x, -0.25, z))
            SB.field(pts)
        for sx in (-1, 1):
            pts = []
            for i in range(21):
                t = i / 20
                pts.append((sx * (0.86 + 0.34 * math.sin(math.pi * t)), -0.25, 3.0 - 1.0 * t))
            SB.field(pts)
    SB.label((-0.56, -0.25, 3.14), 'N')
    SB.label((0.56, -0.25, 3.14), 'S')
    SB.centre((0, 0, 0.0), (0, 0, 2.9), ext=0.04)
    SB.dim((-0.36, 0, 2.62), (0.36, 0, 2.62), '720', off=-0.03)
    SB.callout((0.81, 0, 2.3), 1, d=(1.0, 0.2), L=0.07)
    SB.callout((-0.66, 0, 3.02), 2, d=(-1.0, -0.4), L=0.07)
    SB.callout((-0.72, 0, 1.72), 3, d=(-1.0, 0.3), L=0.06)
    SB.red((0, 0, 3.2), r=0.05, text='PULL 12 m', d=(-1.0, -1.1))
    SB.parts([('1', 'COIL 2x900 T'), ('2', 'POLE PIECE'), ('3', 'YOKE'), ('4', 'COLUMN')])


# ------------------------------------------------------------------ 총: 미사일 포드
def arm_missilepod():
    SB.title('MISSILE POD  MP-4  3/4 VIEW', 'DWG 77-310')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    skin = toon('mskin', '#d6d6d6')
    # --- 밑판 · 기둥 · 멍에 (귀축 받침)
    cyl(0.56, 0.1, (0, 0, 0.05), mat=mid, n=32)
    bolts((0, 0, 0), 0.47, 8, dk, 0.115)
    cyl(0.2, 0.42, (0, 0, 0.3), mat=steel, n=20)
    box((0.5, 1.22, 0.12), (0, 0, 0.55), mat=steel, bevel=0.01)
    for s in (-1, 1):
        prism([(-0.26, 0.5), (0.26, 0.5), (0.18, 1.12), (-0.18, 1.12)], 0.08, steel, y=s * 0.58, bevel=0.005)
    # --- 포드 (축 X, 귀축 기준으로 만들고 고각)
    b = _snap()
    box((1.5, 0.96, 0.96), (0, 0, 0), mat=steel, bevel=0.02)
    box((1.3, 0.02, 0.2), (-0.05, -0.49, -0.26), mat=sec, bevel=0)                 # 점검판 (단면)
    for x in (-0.6, -0.3, 0.0, 0.3, 0.6):
        box((0.02, 0.02, 0.9), (x, -0.485, 0.0), mat=mid, bevel=0)                  # 판 이음
    cyl(0.12, 1.3, (0, 0, 0), axis='Y', mat=mid, n=14)                              # 귀축
    tubes = [(-0.23, 0.23), (0.23, 0.23), (-0.23, -0.23), (0.23, -0.23)]
    for k, (y, z) in enumerate(tubes):
        cyl(0.21, 0.08, (0.78, y, z), axis='X', mat=mid, n=20)                      # 관 테
        cyl(0.17, 0.02, (0.82, y, z), axis='X', mat=hole, n=20)                     # 관 입구 (어둠)
        if k != 0:
            cyl(0.09, 0.03, (0.83, y, z), axis='X', r2=0.02, mat=skin, n=12)         # 안에 든 탄두
    # 반쯤 뽑은 미사일 (앞 가까운 위 관)
    y0, z0 = -0.23, 0.23
    cyl(0.14, 1.5, (1.05, y0, z0), axis='X', mat=skin, n=16)                        # 몸
    cyl(0.14, 0.4, (2.0, y0, z0), axis='X', r2=0.015, mat=skin, n=16)               # 탄두
    cyl(0.145, 0.05, (1.7, y0, z0), axis='X', mat=mid, n=16)                        # 띠
    cyl(0.145, 0.05, (1.0, y0, z0), axis='X', mat=mid, n=16)
    box((0.14, 0.02, 0.08), (1.45, y0 - 0.14, z0), mat=lit, bevel=0)                  # 탐색창
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        prism([(0.3, 0), (0.62, 0), (0.42, 0.2), (0.32, 0.2)], 0.02, mid,
              loc=(0, y0 + math.cos(r) * 0.14, z0 + math.sin(r) * 0.14), rot=(a - 90, 0, 0), bevel=0)
    SB.centre((0.2, y0, z0), (2.24, y0, z0), ext=0.03)
    SB.dim((0.3, y0, z0 + 0.2), (2.2, y0, z0 + 0.2), '1 900', off=0.06)
    SB.callout((1.9, y0, z0 - 0.08), 2, d=(0.6, 1.0), L=0.07)
    SB.callout((0.6, -0.48, 0.3), 1, d=(-0.8, -1.0), L=0.07)
    SB.red((0.82, 0.23, -0.23), r=0.07, text='x 4', d=(1.0, 0.6))
    _xf_new(b, _M((0, 0, 1.0), ry=-14))
    SB.callout((0, -0.66, 0.82), 3, d=(-1.0, 0.4), L=0.06)
    SB.callout((0.4, 0, 0.06), 4, d=(1.0, 0.5), L=0.06)
    SB.parts([('1', 'POD 2x2'), ('2', 'MISSILE'), ('3', 'TRUNNION'), ('4', 'BASE')])


_BV = {  # 카드 (고도, 방위, 기울임) / 판
    'arm_railgun': ((0, 0, 0), (10, 16, 30)),
    'arm_t_rapid': ((14, 30, 0), (18, 30, 0)),
    'arm_magnet': ((6, 18, 0), (10, 20, 0)),
    'arm_missilepod': ((16, 34, 0), (18, 34, 0)),
}
for _k, _f in (('arm_railgun', arm_railgun), ('arm_t_rapid', arm_t_rapid), ('arm_magnet', arm_magnet),
               ('arm_missilepod', arm_missilepod)):
    _v = _BV[_k][1 if BOARD else 0]
    WEAPONS[_k] = (_f, (_v[0], _v[1]), rig.NAVY, _v[2])
