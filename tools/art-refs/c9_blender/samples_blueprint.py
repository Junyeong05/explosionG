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


# ===================================================================== c11 5차 (12-05, 전부 굽기): 남은 청사진 무기
# 위성 레이저 · 곰덫 (2차 모델) 은 판 컷 시점만 더하고, 새 무기 여섯을 같은 결로 (부품이 나뉜 실제 기계 + 주석).
def helix(c, R, r, z0, z1, turns, mat, n=6, axis='Z', name='coil'):
    """코일 스프링 (축 Z: c=(x,y) 둘레 z0..z1 / 축 X: c=(y,z) 둘레 x0..x1)."""
    steps = int(turns * 16)
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * turns * t
        h = z0 + (z1 - z0) * t
        if axis == 'Z':
            pts.append((c[0] + R * math.cos(a), c[1] + R * math.sin(a), h))
        else:
            pts.append((h, c[0] + R * math.cos(a), c[1] + R * math.sin(a)))
    return tube3(pts, r, mat, n=n, name=name)


# ------------------------------------------------------------------ 공중: 궤도 폭격 플랫폼
def arm_orbital():
    SB.title('ORBITAL STRIKE PLATFORM  OSP-5', 'DWG 21-415')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    skin = toon('oskin', '#dcdcdc')
    cell = toon('ocell', '#303030', flag='dark')
    # --- 가운데 몸 (육각 통) + 위 · 아래 테
    cyl(0.42, 0.5, (0, 0, 0.3), mat=skin, n=6, smooth=False)
    for z in (0.05, 0.55):
        cyl(0.46, 0.05, (0, 0, z), mat=mid, n=6, smooth=False)
    box((0.2, 0.02, 0.26), (0.0, -0.37, 0.3), mat=sec, bevel=0)
    # --- 받침 고리 (오각 트러스): 몸에서 바퀴살 다섯 -> 바깥 고리
    Rr = 1.25
    cyl(Rr + 0.06, 0.08, (0, 0, 0.0), mat=steel, n=5, smooth=False)
    cyl(Rr - 0.1, 0.1, (0, 0, 0.0), mat=hole, n=5, smooth=False)
    cyl(0.48, 0.12, (0, 0, 0.0), mat=steel, n=6, smooth=False)
    for k in range(5):
        a = 2 * math.pi * k / 5 + math.pi / 2
        p0 = (0.44 * math.cos(a), 0.44 * math.sin(a), 0.0)
        p1 = ((Rr - 0.1) * math.cos(a), (Rr - 0.1) * math.sin(a), 0.0)
        box((Rr - 0.55, 0.08, 0.07), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0.0),
            rot=(0, 0, math.degrees(a)), mat=mid, bevel=0)
        # 방출기 (아래로 겨눈 짧은 포신: 몸통 + 냉각 테 + 렌즈)
        c = (Rr * math.cos(a), Rr * math.sin(a))
        cyl(0.17, 0.16, (c[0], c[1], -0.1), mat=skin, n=12)
        for z in (-0.06, -0.15):
            cyl(0.2, 0.03, (c[0], c[1], z), mat=mid, n=12)
        cyl(0.075, 0.46, (c[0], c[1], -0.4), mat=steel, n=12)
        for z in (-0.3, -0.5):
            cyl(0.1, 0.025, (c[0], c[1], z), mat=mid, n=12)
        cyl(0.075, 0.1, (c[0], c[1], -0.68), r2=0.13, mat=steel, n=12)
        cyl(0.11, 0.02, (c[0], c[1], -0.74), mat=lit, n=14)
    # --- 위 큰 접시 (위로) + 받침대 + 수신 봉
    cyl(0.12, 0.3, (0, 0, 0.72), mat=mid, n=10)
    cyl(0.08, 0.26, (0, 0, 0.98), r2=0.62, mat=skin, n=28)
    cyl(0.6, 0.012, (0, 0, 1.11), mat=sec, n=28)
    limb((0, 0, 1.1), (0, 0, 1.42), 0.018, 0.012, mid, n=6)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        limb((0.6 * math.cos(a), 0.6 * math.sin(a), 1.1), (0, 0, 1.42), 0.008, 0.008, mid, n=4)
    cyl(0.04, 0.06, (0, 0, 1.44), mat=mid, n=8)
    # --- 태양판 한 쌍 (몸 옆, 짧게)
    for s in (-1, 1):
        limb((s * 0.42, 0.0, 0.3), (s * 0.7, 0.0, 0.62), 0.03, 0.03, mid, n=6)
        box((0.5, 0.03, 0.3), (s * 0.95, 0.0, 0.72), rot=(0, s * 20, 0), mat=skin, bevel=0.004)
        for gx in range(3):
            box((0.14, 0.03, 0.24), (s * (0.79 + gx * 0.16), -0.01, 0.72 + s * (-0.06 + gx * 0.06) * 0.95),
                rot=(0, s * 20, 0), mat=cell, bevel=0)
    # --- 주석: 광선 다섯 (아래 점선), 치수, 번호
    if not BOARD:
        for k in range(5):
            a = 2 * math.pi * k / 5 + math.pi / 2
            c = (Rr * math.cos(a), Rr * math.sin(a))
            SB.field([(c[0], c[1], -0.8 - 0.12 * i) for i in range(5)])
    SB.centre((0, 0, -0.2), (0, 0, 1.48), ext=0.04)
    SB.dim((-Rr, 0, 0.0), (Rr, 0, 0.0), 'Ø 2 500', off=-0.05)
    a4 = math.pi / 2 + 2 * math.pi * 4 / 5
    SB.callout((Rr * math.cos(a4), Rr * math.sin(a4), -0.6), 1, d=(0.8, 0.8), L=0.06)
    SB.callout((0.5, -0.1, 1.06), 2, d=(1.0, -0.4), L=0.06)
    SB.callout((-0.95, -0.02, 0.72), 3, d=(-0.6, -1.0), L=0.06)
    SB.callout((0.0, -0.4, 0.3), 4, d=(0.3, 1.0), L=0.12)
    SB.red((Rr * math.cos(a4), Rr * math.sin(a4), -0.74), r=0.05, text='x 5', d=(1.0, 0.4))
    SB.parts([('1', 'EMITTER x5'), ('2', 'UPLINK DISH'), ('3', 'SOLAR PANEL'), ('4', 'CORE HUB')])


# ------------------------------------------------------------------ 포격: 쌍열 대공포
def arm_t_flak():
    SB.title('TWIN AA GUN  FK-2  ELEVATION', 'DWG 52-207')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    # --- 십자 받침 (다리 넷 + 잭 발판) + 회전대
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = (math.cos(a), math.sin(a))
        box((1.0, 0.16, 0.12), (d[0] * 0.55, d[1] * 0.55, 0.1), rot=(0, 0, math.degrees(a)), mat=steel, bevel=0.005)
        cyl(0.04, 0.3, (d[0] * 1.0, d[1] * 1.0, 0.1), mat=mid, n=8)
        cyl(0.13, 0.04, (d[0] * 1.0, d[1] * 1.0, -0.06), mat=dk, n=12)
    cyl(0.5, 0.14, (0, 0, 0.22), mat=mid, n=32)
    bolts((0, 0, 0), 0.44, 10, dk, 0.3)
    cyl(0.42, 0.1, (0, 0, 0.34), mat=steel, n=32)
    # --- 받침 몸 (U 자 받침대: 양쪽 귀 판) + 사수 자리
    box((0.7, 0.7, 0.16), (0, 0, 0.47), mat=steel, bevel=0.01)
    for s in (-1, 1):
        prism([(-0.3, 0.52), (0.26, 0.52), (0.16, 1.08), (-0.18, 1.08)], 0.06, steel, y=s * 0.36, bevel=0.005)
    cyl(0.09, 0.9, (0, 0, 0.92), axis='Y', mat=mid, n=12)                          # 귀축
    box((0.26, 0.24, 0.05), (-0.5, -0.52, 0.66), mat=sec, bevel=0.005)             # 사수 좌석
    limb((-0.3, -0.3, 0.52), (-0.48, -0.52, 0.64), 0.025, 0.025, mid, n=6)
    torus(0.12, 0.014, (-0.08, -0.48, 0.86), rot=(90, 0, 0), mat=mid, n=16, m=5)  # 고각 손잡이 바퀴
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((-0.08, -0.48, 0.86), (-0.08 + 0.12 * math.cos(a), -0.48, 0.86 + 0.12 * math.sin(a)), 0.008, 0.008,
             mid, n=4)
    # --- 포 두 문 (축 X 로 만들고 고각 55 도)
    g = _snap()
    box((0.5, 0.54, 0.34), (0.0, 0, 0), mat=steel, bevel=0.01)                     # 포 몸 (요람)
    box((0.3, 0.12, 0.3), (-0.3, -0.33, 0.0), mat=sec, bevel=0.005)                # 탄창 (단면)
    for y in (-0.19, 0.19):
        cyl(0.075, 0.6, (0.5, y, 0), axis='X', mat=mid, n=14)                        # 덮개
        for k in range(4):
            box((0.05, 0.02, 0.05), (0.3 + k * 0.12, y - 0.075, 0.0), mat=hole, bevel=0)
        cyl(0.04, 1.0, (1.28, y, 0), axis='X', mat=steel, n=12)                      # 포신
        cyl(0.065, 0.18, (1.86, y, 0), axis='X', r2=0.05, mat=steel, n=10)            # 소염기
        cyl(0.026, 0.01, (1.955, y, 0), axis='X', mat=hole, n=10)
    box((0.06, 0.5, 0.06), (1.1, 0, 0), mat=mid, bevel=0)                          # 포신 잇는 띠
    box((0.12, 0.06, 0.18), (0.25, 0, 0.26), mat=mid, bevel=0.005)                 # 고리 조준기
    torus(0.1, 0.01, (0.32, 0, 0.42), rot=(0, 90, 0), mat=mid, n=16, m=4)
    SB.centre((-0.3, -0.19, 0), (1.98, -0.19, 0), ext=0.04)
    SB.dim((0.2, -0.19, 0.12), (1.96, -0.19, 0.12), '1 760', off=0.06)
    SB.callout((1.86, -0.19, 0.06), 1, d=(0.6, -0.6), L=0.06)
    SB.callout((-0.3, -0.33, 0.1), 2, d=(-1.0, -0.4), L=0.07)
    _xf_new(g, _M((0.0, 0, 0.92), ry=-55))
    P = Vector((0.0, 0, 0.92))
    Rm = Matrix.Rotation(math.radians(-55), 3, 'Y')
    if not BOARD:
        SB.red_angle(P, P + Vector((0.9, 0, 0)), P + Rm @ Vector((0.9, 0, 0)), '55°')
    SB.callout((-0.5, -0.62, 0.66), 3, d=(-1.0, 0.4), L=0.06)
    SB.callout((0.7, -0.7, 0.1), 4, d=(1.0, 0.6), L=0.06)
    SB.parts([('1', 'BARREL 2x20 mm'), ('2', 'MAGAZINE'), ('3', 'LAYER SEAT'), ('4', 'OUTRIGGER x4')])


# ------------------------------------------------------------------ 광선: 축전탑
def arm_t_battery():
    SB.title('CAPACITOR TOWER  CT-2', 'DWG 63-118')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    por = toon('por', '#d0d0d0')                       # 애자 (자기)
    # --- 밑판 (팔각) + 볼트 + 단자 상자
    cyl(0.72, 0.14, (0, 0, 0.07), mat=mid, n=8, smooth=False)
    bolts((0, 0, 0), 0.62, 8, dk, 0.16)
    box((0.42, 0.3, 0.36), (0.0, -0.46, 0.32), mat=sec, bevel=0.01)              # 단자 상자 (단면)
    for x in (-0.1, 0.1):
        cyl(0.03, 0.08, (x, -0.46, 0.54), mat=dk, n=8)
    # --- 축전기 통 셋 (쌓음): 띠 · 위 덮개
    z = 0.14
    for k, (r, h) in enumerate(((0.46, 0.62), (0.4, 0.56), (0.34, 0.5))):
        cyl(r, h, (0, 0, z + h / 2), mat=steel, n=24)
        for f in (0.2, 0.8):
            cyl(r + 0.02, 0.035, (0, 0, z + h * f), mat=mid, n=24)
        box((0.12, 0.02, h * 0.5), (r * 0.5, -r * 0.88, z + h / 2), mat=lit if k == 0 else mid, bevel=0)
        z += h
        cyl(r + 0.04, 0.05, (0, 0, z + 0.025), mat=dk, n=24)
        z += 0.05
    # --- 애자 기둥 (주름 원판) + 꼭대기 고리 (토로이드)
    for k in range(6):
        cyl(0.2 - 0.01 * k, 0.04, (0, 0, z + 0.05 + k * 0.09), mat=por, n=18)
        cyl(0.1, 0.06, (0, 0, z + 0.09 + k * 0.09), mat=mid, n=12)
    zt = z + 0.66
    torus(0.32, 0.1, (0, 0, zt), mat=steel, n=28, m=10)
    cyl(0.22, 0.06, (0, 0, zt), mat=mid, n=20)
    # --- 전극 팔 둘 (옆으로 비스듬히 뻗어 끝에 구슬)
    for s in (-1, 1):
        a0 = (s * 0.3, 0, z - 0.6)
        a1 = (s * 0.95, 0, z + 0.05)
        limb(a0, a1, 0.045, 0.03, mid, n=8)
        cyl(0.1, 0.06, (s * 0.36, 0, z - 0.62), axis='X', mat=dk, n=12)
        for k in range(3):
            t = 0.3 + 0.2 * k
            p = tuple(a0[i] + (a1[i] - a0[i]) * t for i in range(3))
            cyl(0.085, 0.03, p, rot=(0, -s * 47, 0), axis='X', mat=por, n=14)
        cyl(0.11, 0.1, a1, mat=steel, n=16)
        torus(0.11, 0.03, (a1[0], 0, a1[2] + 0.06), mat=mid, n=16, m=6)
        cyl(0.03, 0.14, (a1[0], 0, a1[2] + 0.12), mat=lit, n=8)
    # --- 굵은 전선 (단자 상자 -> 밑 통)
    tube3([(0.12, -0.46, 0.5), (0.25, -0.5, 0.62), (0.38, -0.36, 0.5)], 0.03, dk, n=6)
    # --- 주석: 방전 궤적 (두 전극 -> 양옆 아래)
    if not BOARD:
        for s in (-1, 1):
            SB.field([(s * (0.95 + 0.12 * i), -0.1, z + 0.2 + (0.14 if i % 2 else 0) - 0.12 * i) for i in range(6)])
    SB.centre((0, 0, 0.0), (0, 0, zt + 0.15), ext=0.04)
    SB.dim((-0.95, 0, z + 0.3), (0.95, 0, z + 0.3), '1 900', off=0.04)
    SB.callout((0.95, 0, z + 0.2), 1, d=(1.0, -0.4), L=0.06)
    SB.callout((0.46, -0.1, 0.45), 2, d=(1.0, 0.3), L=0.07)
    SB.callout((0.3, 0, zt + 0.08), 3, d=(1.0, -0.6), L=0.06)
    SB.callout((-0.2, -0.6, 0.3), 4, d=(-1.0, 0.4), L=0.06)
    SB.red((0.95, 0, z + 0.2), r=0.06, text='40 kV', d=(-1.0, -0.6))
    SB.parts([('1', 'ELECTRODE x2'), ('2', 'CAPACITOR x3'), ('3', 'TOROID'), ('4', 'TERMINAL BOX')])


# ------------------------------------------------------------------ 포격: 전기포 (코일 감은 포)
def arm_t_shockshell():
    SB.title('ARC SHELL MORTAR  AS-3', 'DWG 52-330')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    cu = toon('cu', '#a8a8a8')                         # 구리 코일
    # --- 받침: 네모 밑판 + 기둥 + 회전 고리
    box((1.2, 1.0, 0.12), (0, 0, 0.06), mat=mid, bevel=0.01)
    for x in (-0.5, 0.5):
        for y in (-0.4, 0.4):
            cyl(0.035, 0.05, (x, y, 0.14), mat=dk, n=6, smooth=False)
    box((0.5, 0.5, 0.4), (0, 0, 0.32), mat=steel, taper=(0.8, 0.8), bevel=0.01)
    cyl(0.4, 0.08, (0, 0, 0.56), mat=mid, n=28)
    for s in (-1, 1):
        prism([(-0.28, 0.6), (0.28, 0.6), (0.16, 1.02), (-0.16, 1.02)], 0.06, steel, y=s * 0.3, bevel=0.005)
    cyl(0.08, 0.72, (0, 0, 0.88), axis='Y', mat=mid, n=12)
    # --- 축전 상자 (뒤, 단면) + 방열 핀
    box((0.5, 0.42, 0.38), (-0.62, 0, 0.42), mat=sec, bevel=0.01)
    for k in range(4):
        box((0.04, 0.44, 0.3), (-0.82 + k * 0.1, 0, 0.42), mat=mid, bevel=0)
    # --- 포 (축 X, 고각 38 도): 짧고 굵은 포신 + 코일 감김 + 포구 전극 셋
    g = _snap()
    box((0.44, 0.4, 0.4), (-0.12, 0, 0), mat=steel, bevel=0.01)                    # 포미
    cyl(0.17, 1.4, (0.7, 0, 0), axis='X', mat=steel, n=18)                           # 포신
    for x in (0.12, 1.3):
        cyl(0.24, 0.06, (x, 0, 0), axis='X', mat=mid, n=18)
    helix((0, 0), 0.215, 0.032, 0.2, 1.22, 7, cu, n=6, axis='X')                     # 코일
    cyl(0.23, 0.12, (1.44, 0, 0), axis='X', mat=steel, n=8, smooth=False)            # 포구 테
    cyl(0.12, 0.01, (1.505, 0, 0), axis='X', mat=hole, n=14)
    for k in range(3):                                                               # 전극 셋
        a = 2 * math.pi * k / 3 + math.pi / 2
        p0 = (1.48, 0.2 * math.cos(a), 0.2 * math.sin(a))
        p1 = (1.74, 0.13 * math.cos(a), 0.13 * math.sin(a))
        limb(p0, p1, 0.028, 0.02, mid, n=6)
        cyl(0.035, 0.05, p1, axis='X', mat=lit, n=8)
    SB.centre((-0.34, 0, 0), (1.8, 0, 0), ext=0.04)
    SB.dim((0.2, 0, 0.3), (1.22, 0, 0.3), '1 020', off=0.05)
    SB.callout((0.7, 0, 0.24), 1, d=(-0.4, -1.0), L=0.06)
    SB.callout((1.74, 0.0, 0.13), 2, d=(0.7, -0.6), L=0.06)
    SB.red((1.74, 0, 0), r=0.07, text='ARC', d=(1.0, 0.5))
    _xf_new(g, _M((0.0, 0, 0.88), ry=-38))
    tube3([(-0.4, -0.22, 0.5), (-0.2, -0.3, 0.75), (0.0, -0.26, 0.92), (0.2, -0.24, 1.0)], 0.035, dk, n=6)
    SB.callout((-0.62, -0.21, 0.36), 3, d=(-1.0, 0.4), L=0.06)
    SB.callout((0.5, -0.5, 0.06), 4, d=(1.0, 0.5), L=0.06)
    SB.parts([('1', 'FIELD COIL 7 T'), ('2', 'ARC ELECTRODE x3'), ('3', 'CAPACITOR'), ('4', 'MOUNT')])


# ------------------------------------------------------------------ 함정: 발사판 (스프링 판)
def arm_tr_spring():
    SB.title('SPRING LAUNCH PLATE  SL-2', 'DWG 33-207')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    coil = toon('coil', '#a8a8a8')
    # --- 바닥 틀 (네모 틀 + 옆 보) + 볼트
    box((1.6, 1.0, 0.08), (0, 0, 0.04), mat=mid, bevel=0.005)
    for y in (-0.46, 0.46):
        box((1.6, 0.08, 0.16), (0, y, 0.1), mat=steel, bevel=0.005)
    for x in (-0.82, 0.82):
        for y in (-0.5, 0.5):
            cyl(0.04, 0.05, (x, y, 0.2), mat=dk, n=6, smooth=False)
    # --- 경첩 (왼쪽 끝): 핀 + 귀
    cyl(0.05, 1.0, (-0.72, 0, 0.22), axis='Y', mat=mid, n=12)
    for y in (-0.36, 0.0, 0.36):
        box((0.12, 0.12, 0.14), (-0.72, y, 0.18), mat=steel, bevel=0.005)
    # --- 윗판 (경첩 축으로 26 도 들림) + 미끄럼 홈 + 발 디딤 자리
    g = _snap()
    box((1.5, 0.9, 0.07), (0.75, 0, 0.0), mat=steel, bevel=0.008)
    for x in (0.3, 0.6, 0.9, 1.2):
        box((0.05, 0.8, 0.02), (x, 0, 0.045), mat=mid, bevel=0)
    box((0.42, 0.42, 0.02), (1.05, 0, 0.048), mat=sec, bevel=0)                    # 디딤 자리 (단면)
    box((0.08, 0.9, 0.1), (1.48, 0, -0.02), mat=mid, bevel=0.005)                  # 앞 끝 테
    SB.callout((1.05, -0.2, 0.06), 1, d=(0.4, -1.0), L=0.06)
    _xf_new(g, _M((-0.72, 0, 0.22), ry=-26))
    # --- 코일 스프링 둘 (바닥 -> 들린 판 밑) + 받침 컵 + 가운데 안내봉
    for y in (-0.24, 0.24):
        x = 0.35
        top = 0.22 + (x + 0.72) * math.tan(math.radians(26)) - 0.04
        cyl(0.14, 0.05, (x, y, 0.1), mat=dk, n=14)
        helix((x, y), 0.11, 0.025, 0.12, top, 6, coil, n=6)
        cyl(0.04, top - 0.12, (x, y, (0.12 + top) / 2), mat=mid, n=8)
    # --- 걸쇠 (오른쪽 앞) + 풀림 줄
    box((0.08, 0.16, 0.36), (0.88, -0.36, 0.22), mat=steel, bevel=0.005)
    prism([(0.84, 0.4), (0.98, 0.4), (0.98, 0.46), (0.88, 0.52)], 0.12, mid, y=-0.36, bevel=0.004)
    tube3([(0.88, -0.36, 0.06), (1.1, -0.56, 0.04), (1.4, -0.62, 0.04)], 0.012, dk, n=5)
    SB.centre((-0.8, 0, 0.04), (0.82, 0, 0.04), ext=0.05)
    SB.dim((-0.8, 0, 0.0), (0.8, 0, 0.0), '1 600', off=-0.05)
    SB.callout((0.35, 0.24, 0.4), 2, d=(1.0, -0.2), L=0.08)
    SB.callout((-0.72, -0.5, 0.22), 3, d=(-1.0, 0.3), L=0.06)
    SB.callout((0.88, -0.44, 0.32), 4, d=(0.6, 0.8), L=0.07)
    P = Vector((-0.72, 0, 0.22))
    Rm = Matrix.Rotation(math.radians(-26), 3, 'Y')
    if not BOARD:
        SB.red_angle(P, P + Vector((0.8, 0, 0)), P + Rm @ Vector((0.8, 0, 0)), '26°')
    SB.parts([('1', 'TREAD PLATE'), ('2', 'COIL SPRING x2'), ('3', 'HINGE PIN'), ('4', 'CATCH')])


# ------------------------------------------------------------------ 함정: 압착 덫 (나사 프레스)
def arm_tr_cheese():
    SB.title('SCREW PRESS TRAP  SP-1', 'DWG 33-312')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    # --- 밑판 + 아래 모루 (톱니 면)
    box((1.3, 0.8, 0.12), (0, 0, 0.06), mat=mid, bevel=0.008)
    for x in (-0.56, 0.56):
        for y in (-0.32, 0.32):
            cyl(0.035, 0.05, (x, y, 0.14), mat=dk, n=6, smooth=False)
    box((0.7, 0.56, 0.14), (0, 0, 0.19), mat=steel, bevel=0.008)
    for k in range(6):
        prism([(-0.3 + k * 0.12, 0.26), (-0.18 + k * 0.12, 0.26), (-0.24 + k * 0.12, 0.33)], 0.5, steel, bevel=0)
    # --- 기둥 둘 + 위 가로보
    for x in (-0.5, 0.5):
        cyl(0.07, 1.2, (x, 0, 0.72), mat=steel, n=14)
        cyl(0.1, 0.06, (x, 0, 0.15), mat=dk, n=8, smooth=False)
    box((1.24, 0.34, 0.24), (0, 0, 1.38), mat=steel, bevel=0.01)
    box((0.3, 0.02, 0.16), (-0.3, -0.18, 1.38), mat=sec, bevel=0)
    # --- 누름판 (기둥 따라 내려옴, 아래 톱니)
    zp = 0.62
    box((0.84, 0.5, 0.16), (0, 0, zp), mat=steel, bevel=0.008)
    for x in (-0.5, 0.5):
        cyl(0.11, 0.2, (x, 0, zp), mat=mid, n=14)                                   # 미끄럼 통
    for k in range(6):
        prism([(-0.3 + k * 0.12, zp - 0.08), (-0.18 + k * 0.12, zp - 0.08), (-0.24 + k * 0.12, zp - 0.15)], 0.44,
              steel, bevel=0)
    # --- 나사 축 (가로보 -> 누름판) + 나사산
    cyl(0.05, 0.86, (0, 0, 1.08), mat=mid, n=12)
    for k in range(9):
        cyl(0.075, 0.025, (0, 0, 0.74 + k * 0.07), mat=dk, n=12)
    # --- 위 큰 톱니바퀴 (구동) + 바퀴살 + 작은 톱니 + 손잡이
    cyl(0.36, 0.08, (0, 0, 1.58), mat=mid, n=32)
    teeth((0, 0, 1.58), 0.38, 22, (0.06, 0.05, 0.08), mid)
    cyl(0.1, 0.12, (0, 0, 1.62), mat=dk, n=12)
    for k in range(4):
        a = math.pi / 2 * k + 0.3
        box((0.24, 0.05, 0.03), (0.17 * math.cos(a), 0.17 * math.sin(a), 1.63), rot=(0, 0, math.degrees(a)),
            mat=steel, bevel=0)
    cyl(0.17, 0.08, (0.62, -0.2, 1.58), mat=steel, n=16)
    teeth((0.62, -0.2, 1.58), 0.18, 12, (0.05, 0.04, 0.08), steel)
    limb((0.62, -0.2, 1.62), (0.62, -0.2, 1.86), 0.03, 0.03, mid, n=8)
    cyl(0.05, 0.12, (0.62, -0.2, 1.92), mat=dk, n=10)
    # --- 걸쇠 받침 (옆, 단면)
    box((0.14, 0.14, 0.4), (-0.74, 0, 0.4), mat=sec, bevel=0.005)
    SB.centre((0, 0, 0.1), (0, 0, 1.72), ext=0.04)
    SB.dim((-0.5, 0, 0.3), (0.5, 0, 0.3), '1 000', off=-0.04)
    SB.callout((0.38, -0.25, 0.62), 1, d=(1.0, 0.3), L=0.07)
    SB.callout((0.0, -0.05, 1.0), 2, d=(-1.0, -0.2), L=0.08)
    SB.callout((0.3, -0.2, 1.62), 3, d=(-0.5, -1.0), L=0.06)
    SB.callout((-0.74, -0.07, 0.4), 4, d=(-1.0, 0.4), L=0.06)
    SB.red((0, 0, 0.42), r=0.06, text='12 t', d=(1.0, 0.6))
    SB.parts([('1', 'PRESS PLATE'), ('2', 'LEAD SCREW'), ('3', 'DRIVE GEAR'), ('4', 'CATCH')])


_BV5 = {  # 카드 (고도, 방위, 기울임) / 판
    'arm_orbital': (arm_orbital, (14, 20, 0), (16, 20, 0)),
    'arm_t_flak': (arm_t_flak, (14, 40, 0), (18, 40, 0)),
    'arm_t_battery': (arm_t_battery, (8, 20, 0), (12, 20, 0)),
    'arm_t_shockshell': (arm_t_shockshell, (10, 26, 0), (16, 28, 0)),
    'arm_tr_spring': (arm_tr_spring, (26, 24, 0), (30, 24, 0)),
    'arm_tr_cheese': (arm_tr_cheese, (14, 26, 0), (16, 26, 0)),
    'arm_satellite': (arm_satellite, (12, 24, 0), (14, 24, 0)),
    'arm_tr_bear': (arm_tr_bear, (48, 14, 0), (56, 14, 0)),
}
for _k, (_f, _c, _b) in _BV5.items():
    _v = _b if BOARD else _c
    WEAPONS[_k] = (_f, (_v[0], _v[1]), rig.NAVY, _v[2])


# ===================================================================== c11 6차 (12-05 다시 배정): 청사진으로 온 무기 여섯
# 냉각탑 · 요새포 · 클레이모어 · 수송 장갑차 · 불도저 · 지뢰 띠. 같은 결: 부품이 나뉜 실제 기계 + 번호 · 치수 · 빨간 연필.
def _ring_pts(c, R, z, n=24, a0=0.0, a1=360.0, sy=1.0):
    return [(c[0] + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + R * sy * math.sin(math.radians(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1)]


# ------------------------------------------------------------------ 장판: 냉각탑 (쌍곡면 탑 + 냉동기)
def arm_frost():
    SB.title('FREEZE COOLING TOWER  FT-4', 'DWG 64-021')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    shell = toon('fshell', '#d4d4d4')
    # --- 밑판 (두 단) + 물받이 고리
    box((2.1, 1.7, 0.1), (0.25, 0, 0.05), mat=mid, bevel=0.005)
    cyl(0.86, 0.1, (0, 0, 0.15), mat=steel, n=32)
    # --- 받침 기둥 (X 자로 엇갈린 사선 기둥 둘레)
    for k in range(14):
        a = 2 * math.pi * k / 14
        b = a + 2 * math.pi / 28
        for (p, q) in ((a, b), (b + 2 * math.pi / 28, b)):
            limb((0.72 * math.cos(p), 0.72 * math.sin(p), 0.2), (0.68 * math.cos(q), 0.68 * math.sin(q), 0.44),
                 0.018, 0.018, mid, n=4)
    # --- 쌍곡면 껍데기 (아래 넓고 허리 좁고 위 다시 벌어짐) + 띠
    loft([((0, 0, 0.44), 0.7, 0.7), ((0, 0, 0.9), 0.56, 0.56), ((0, 0, 1.35), 0.46, 0.46), ((0, 0, 1.7), 0.48, 0.48),
          ((0, 0, 1.98), 0.56, 0.56)], shell, n=28, axis='Z', smooth=True)
    for z, r in ((0.46, 0.71), (1.36, 0.47), (1.96, 0.565)):
        cyl(r + 0.02, 0.04, (0, 0, z), mat=mid, n=28)
    box((0.26, 0.02, 0.36), (0.0, -0.6, 0.78), rot=(12, 0, 0), mat=sec, bevel=0)                    # 점검 문
    # --- 위 송풍기 통 + 날개 넷 + 모터
    cyl(0.4, 0.22, (0, 0, 2.1), mat=steel, n=28)
    cyl(0.34, 0.02, (0, 0, 2.22), mat=hole, n=24)
    for k in range(4):
        a = math.radians(20 + 90 * k)
        box((0.32, 0.08, 0.015), (0.17 * math.cos(a), 0.17 * math.sin(a), 2.24), rot=(12, 0, math.degrees(a)),
            mat=mid, bevel=0)
    cyl(0.07, 0.1, (0, 0, 2.27), mat=dk, n=12)
    for k in range(4):                                                                               # 송풍기 받침대
        a = math.radians(45 + 90 * k)
        limb((0.4 * math.cos(a), 0.4 * math.sin(a), 2.2), (0.07 * math.cos(a), 0.07 * math.sin(a), 2.27), 0.012,
             0.012, dk, n=4)
    # --- 옆 냉동기 (압축기 상자 · 환기 살 · 배관 둘)
    box((0.62, 0.62, 0.56), (1.05, 0, 0.38), mat=sec, bevel=0.01)
    for k in range(5):
        box((0.5, 0.02, 0.035), (1.05, -0.32, 0.2 + k * 0.08), mat=mid, bevel=0)
    cyl(0.18, 0.06, (1.05, 0, 0.69), mat=steel, n=16)
    for z in (0.52, 0.32):
        tube3([(0.74, -0.12, z), (0.62, -0.12, z), (0.6, -0.12, z + 0.06), (0.64, -0.12, z + 0.12)], 0.035, dk, n=6)
    cyl(0.06, 0.06, (0.95, -0.33, 0.62), axis='Y', mat=lit, n=10)                                     # 표시등
    # --- 주석: 찬 기운 (탑 위로 솟아 옆으로 퍼짐)
    if not BOARD:
        for s in (-1, 1):
            SB.field([(s * (0.12 + 0.05 * i + 0.012 * i * i), -0.1, 2.35 + 0.13 * i) for i in range(7)])
            SB.field([(s * (0.62 + 0.11 * i), -0.1, 1.05 - 0.06 * i + 0.012 * i * i) for i in range(6)])
    SB.centre((0, 0, 0.1), (0, 0, 2.3), ext=0.04)
    SB.dim((-0.7, 0, 0.44), (-0.7, 0, 1.98), '9 600', off=0.05)
    SB.callout((0.46, -0.1, 1.36), 1, d=(1.0, -0.4), L=0.06)
    SB.callout((0.38, -0.1, 2.12), 2, d=(1.0, -0.6), L=0.06)
    SB.callout((1.3, -0.3, 0.2), 3, d=(1.0, 0.4), L=0.05)
    SB.callout((-0.7, -0.1, 0.32), 4, d=(-1.0, 0.4), L=0.05)
    SB.red((0, 0, 2.45), r=0.06, text='-40 °C', d=(1.0, -0.6))
    SB.parts([('1', 'HYPERBOLIC SHELL'), ('2', 'FAN STACK'), ('3', 'CHILLER UNIT'), ('4', 'X-COLUMNS')])


# ------------------------------------------------------------------ 포격: 요새포 (긴 포신 · 둥근 포좌 · 탄약 기중기)
def arm_t_fortress():
    SB.title('FORTRESS GUN  305 mm  ELEVATION', 'DWG 52-401')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    conc = toon('fconc', '#bdbdbd')
    # --- 포좌 (콘크리트 두 단 + 회전 고리 + 볼트)
    cyl(1.35, 0.22, (0, 0, 0.11), mat=conc, n=40)
    cyl(1.15, 0.24, (0, 0, 0.34), mat=sec, n=40)
    cyl(0.98, 0.1, (0, 0, 0.51), mat=mid, n=40)
    bolts((0, 0, 0), 0.9, 16, dk, 0.57)
    teeth((0, 0, 0.51), 1.0, 56, (0.05, 0.04, 0.08), mid)
    # --- 받침 (포가): 양 볼 판 (높고 두꺼움) + 바닥 판 + 귀축
    box((1.4, 1.2, 0.14), (0, 0, 0.63), mat=steel, bevel=0.01)
    for s in (-1, 1):
        prism([(-0.62, 0.7), (0.55, 0.7), (0.4, 1.55), (-0.1, 1.68), (-0.5, 1.4)], 0.14, steel, y=s * 0.44, bevel=0.008)
        cyl(0.17, 0.16, (0.12, s * 0.52, 1.4), axis='Y', mat=mid, n=16)
        cyl(0.06, 0.18, (0.12, s * 0.53, 1.4), axis='Y', mat=dk, n=10)
    # --- 고각 톱니 (부채꼴) + 손잡이 바퀴
    cyl(0.5, 0.04, (0.12, -0.53, 1.4), axis='Y', mat=mid, n=28, smooth=False)
    torus(0.14, 0.016, (-0.42, -0.56, 1.05), rot=(90, 0, 0), mat=mid, n=16, m=5)
    # --- 포 (축 X, 귀축 기준, 고각 20 도): 아주 긴 포신 + 보강 고리 + 포미 + 복좌기 둘
    g = _snap()
    box((0.7, 0.62, 0.62), (-0.55, 0, 0), mat=sec, bevel=0.012)                                     # 포미 (단면)
    cyl(0.3, 1.0, (0.1, 0, 0), axis='X', mat=steel, n=24)                                              # 요람 통
    for x in (-0.3, 0.55):
        cyl(0.34, 0.08, (x, 0, 0), axis='X', mat=mid, n=24)
    for y in (-0.22, 0.22):
        cyl(0.07, 1.2, (0.15, y, 0.32), axis='X', mat=mid, n=12)                                     # 복좌기
    cyl(0.24, 3.6, (2.3, 0, 0), axis='X', r2=0.16, mat=steel, n=24)                                   # 포신 (가늘어짐)
    for x in (0.9, 1.6, 2.4):
        cyl(0.25 - (x - 0.9) * 0.025, 0.1, (x, 0, 0), axis='X', mat=mid, n=24)                       # 보강 고리
    cyl(0.2, 0.22, (4.15, 0, 0), axis='X', mat=steel, n=24)                                            # 포구 테
    cyl(0.11, 0.01, (4.27, 0, 0), axis='X', mat=hole, n=20)
    box((0.08, 0.16, 0.22), (-0.95, -0.2, 0.1), mat=dk, bevel=0.004)                                  # 폐쇄기 손잡이
    SB.centre((-0.9, 0, 0), (4.3, 0, 0), ext=0.02)
    SB.dim((0.0, 0, 0.36), (4.26, 0, 0.36), '15 250', off=0.05)
    SB.callout((3.4, 0, 0.18), 1, d=(0.4, -1.0), L=0.06)
    SB.callout((-0.55, -0.32, 0.1), 2, d=(-1.0, -0.5), L=0.06)
    EL = 20
    _xf_new(g, _M((0.12, 0, 1.4), ry=-EL))
    P = Vector((0.12, 0, 1.4))
    Rm = Matrix.Rotation(math.radians(-EL), 3, 'Y')
    if not BOARD:
        SB.red_angle(P, P + Vector((1.6, 0, 0)), P + Rm @ Vector((1.6, 0, 0)), '20°')
    # --- 탄약 기중기 (뒤): 기둥 + 팔 + 사슬 + 포탄
    limb((-0.95, 0.35, 0.68), (-0.95, 0.35, 2.0), 0.05, 0.04, mid, n=8)
    limb((-0.95, 0.35, 1.95), (-0.5, 0.35, 2.1), 0.035, 0.03, mid, n=8)
    limb((-0.95, 0.35, 1.6), (-0.6, 0.35, 2.06), 0.02, 0.02, dk, n=6)
    chain3((-0.52, 0.35, 2.05), (-0.52, 0.35, 1.62), 5, dk, R=0.035, r=0.009)
    cyl(0.11, 0.42, (-0.52, 0.35, 1.36), mat=steel, n=16)
    cyl(0.11, 0.16, (-0.52, 0.35, 1.07), r2=0.02, mat=steel, n=16)
    cyl(0.115, 0.04, (-0.52, 0.35, 1.48), mat=mid, n=16)
    SB.callout((-0.52, 0.2, 1.36), 3, d=(-1.0, -0.3), L=0.06)
    SB.callout((-1.1, -0.6, 0.3), 4, d=(-1.0, 0.4), L=0.05)
    SB.red(tuple(P + Rm @ Vector((4.27, 0, 0))), r=0.05, text='38 km', d=(0.6, 1.0))
    SB.parts([('1', 'BARREL 305 mm L/50'), ('2', 'BREECH'), ('3', 'SHELL HOIST'), ('4', 'BARBETTE')])


# ------------------------------------------------------------------ 함정: 클레이모어 (M18A1)
def arm_tr_claymore():
    SB.title('DIRECTIONAL MINE  M18A1', 'DWG 33-418')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    body = toon('cbody', '#cfcfcf')
    # --- 몸: 앞(+X) 으로 볼록한 휜 상자 (위에서 본 호를 위로 밀어냄)
    N = 12
    W, T, H, Z0 = 0.62, 0.14, 0.38, 0.3
    outer = [(0.07 + 0.08 * (1 - (2 * i / N - 1) ** 2), -W + 2 * W * i / N) for i in range(N + 1)]
    inner = [(x - T, y) for x, y in outer][::-1]
    prism(outer + inner, H, body, plane='XY', y=Z0 + H / 2, bevel=0.006)
    # 앞면 테 (볼록 면 위 · 아래 띠)
    for z in (Z0 + 0.03, Z0 + H - 0.03):
        ob = [(x + 0.006, y) for x, y in outer]
        prism(ob + [(x - 0.01, y) for x, y in ob][::-1], 0.03, mid, plane='XY', y=z, bevel=0)
    # --- 가위 다리 두 쌍 (몸 밑 -> 땅, 앞뒤로 벌어짐)
    for y in (-0.42, 0.42):
        for sx in (-1, 1):
            limb((0.02, y, Z0 + 0.02), (0.02 + sx * 0.26, y + 0.04 * sx, 0.0), 0.018, 0.014, dk, n=4)
        cyl(0.025, 0.06, (0.02, y, Z0 + 0.02), axis='Y', mat=mid, n=8)
    # --- 위: 조준구 (가운데 홈 상자) + 신관 구멍 둘 (마개)
    box((0.1, 0.12, 0.08), (0.04, 0, Z0 + H + 0.04), mat=steel, bevel=0.004)
    box((0.11, 0.02, 0.03), (0.04, 0, Z0 + H + 0.08), mat=hole, bevel=0)
    for y in (-0.36, 0.36):
        cyl(0.045, 0.06, (0.02, y, Z0 + H + 0.03), mat=sec, n=12)
    # --- 뇌관 전선 -> 격발기 (뒤 땅 위)
    tube3([(0.02, 0.36, Z0 + H + 0.06), (-0.05, 0.45, Z0 + H + 0.18), (-0.3, 0.55, Z0 + 0.2), (-0.55, 0.5, 0.04),
           (-0.95, 0.3, 0.03)], 0.012, dk, n=5)
    box((0.26, 0.12, 0.1), (-1.05, 0.25, 0.05), mat=steel, bevel=0.006)                               # 격발기 (M57)
    prism([(-1.15, 0.1), (-0.95, 0.1), (-0.98, 0.16), (-1.15, 0.18)], 0.1, mid, y=0.25, bevel=0.004)
    # --- 앞면 글자
    SB.label((0.24, 0.0, Z0 + H * 0.68), 'FRONT TOWARD')
    SB.label((0.24, 0.0, Z0 + H * 0.3), 'ENEMY')
    # --- 주석: 파편 부채꼴 (60 도, 앞으로) + 치수
    if not BOARD:
        for a in (-30, -15, 0, 15, 30):
            q = math.radians(a)
            SB.field([(0.3 + 0.32 * i * math.cos(q), 0.32 * i * math.sin(q), Z0 + H / 2 - 0.03 * i)
                      for i in range(1, 5)])
        SB.red_angle((0.25, 0, Z0 + H / 2), (0.25 + 1.1 * math.cos(math.radians(-30)), 1.1 * math.sin(math.radians(-30)),
                                              Z0 + H / 2),
                     (0.25 + 1.1 * math.cos(math.radians(30)), 1.1 * math.sin(math.radians(30)), Z0 + H / 2), '60°')
    SB.dim((0.15, -W, Z0 - 0.02), (0.15, W, Z0 - 0.02), '216', off=-0.04)
    SB.callout((0.2, -0.3, Z0 + H * 0.5), 1, d=(0.4, 1.0), L=0.08)
    SB.callout((0.28, -0.42, 0.0), 2, d=(1.0, 0.3), L=0.05)
    SB.callout((0.04, 0, Z0 + H + 0.08), 3, d=(-0.3, -1.0), L=0.06)
    SB.callout((-1.05, 0.19, 0.05), 4, d=(-1.0, 0.4), L=0.05)
    SB.red((0.3, -0.5, Z0 + H / 2), r=0.05, text='700 x', d=(1.0, -0.8))
    SB.parts([('1', 'CONVEX FACE (700 STEEL BALLS)'), ('2', 'SCISSOR LEGS'), ('3', 'PEEP SIGHT'), ('4', 'M57 FIRING DEVICE')])


# ------------------------------------------------------------------ 돌격: 수송 장갑차 (8 바퀴, 옆 · 앞)
def arm_c_bus():
    SB.title('ARMOURED PERSONNEL CARRIER  APC-8', 'DWG 71-226')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    tyre = toon('btyre', '#6a6a6a')
    L, Wd = 3.2, 1.1
    # --- 차체: 아래 쐐기 앞 · 비스듬한 위 옆판 · 평평한 지붕
    hull([(x, s * Wd / 2, z) for s in (-1, 1) for (x, z) in
          ((-L / 2, 0.42), (L / 2 - 0.35, 0.36), (L / 2, 0.62), (L / 2 - 0.45, 1.02), (-L / 2, 1.02))] +
         [(x, s * (Wd / 2 - 0.12), 1.18) for s in (-1, 1) for x in (-L / 2 + 0.05, L / 2 - 0.65)], steel)
    # 판 이음 · 옆 문 (단면) · 관측창
    for x in (-0.9, -0.1, 0.7):
        box((0.02, 0.02, 0.5), (x, -Wd / 2 - 0.005, 0.72), mat=mid, bevel=0)
    box((0.5, 0.02, 0.4), (-0.5, -Wd / 2 - 0.01, 0.72), mat=sec, bevel=0)
    for x in (-1.1, 0.2, 0.55):
        box((0.12, 0.04, 0.06), (x, -Wd / 2 + 0.06, 1.08), rot=(-20, 0, 0), mat=lit, bevel=0)
    # 앞 전조등 · 견인 고리 · 뒤 배기 살
    for s in (-1, 1):
        cyl(0.06, 0.06, (L / 2 - 0.05, s * 0.4, 0.66), axis='X', mat=lit, n=10)
        torus(0.06, 0.015, (L / 2 - 0.12, s * 0.3, 0.4), rot=(0, 90, 0), mat=dk, n=10, m=4)
    for k in range(4):
        box((0.02, 0.3, 0.02), (-L / 2 + 0.3 + k * 0.06, Wd / 2 - 0.25, 1.19), mat=dk, bevel=0)
    # --- 바퀴 넷 x 2 (타이어 · 휠 · 허브 볼트) + 흙받이
    for x in (-1.05, -0.4, 0.4, 1.05):
        for s in (-1, 1):
            y = s * (Wd / 2 + 0.02)
            cyl(0.3, 0.22, (x, y, 0.3), axis='Y', mat=tyre, n=24)
            cyl(0.17, 0.24, (x, y, 0.3), axis='Y', mat=steel, n=16)
            cyl(0.06, 0.27, (x, y, 0.3), axis='Y', mat=dk, n=8)
        box((0.66, 0.08, 0.04), (x, -Wd / 2 - 0.05, 0.62), mat=mid, bevel=0)
    # --- 지붕 포탑 (작은 원통 + 기관총) + 해치 둘
    cyl(0.28, 0.16, (0.55, 0, 1.26), mat=steel, n=16)
    box((0.3, 0.26, 0.12), (0.6, 0, 1.38), mat=steel, bevel=0.01)
    cyl(0.03, 0.7, (1.05, 0, 1.38), axis='X', mat=mid, n=8)
    for x in (-0.3, -0.9):
        cyl(0.18, 0.04, (x, 0, 1.2), mat=sec, n=16)
    # --- 주석
    SB.centre((-L / 2 - 0.05, 0, 0.3), (L / 2 + 0.05, 0, 0.3), ext=0.03)
    for x in (-1.05, 1.05):
        SB.cross((x, -Wd / 2 - 0.15, 0.3), 0.3)
    SB.dim((-L / 2, -Wd / 2, 0.0), (L / 2, -Wd / 2, 0.0), '7 850', off=-0.05)
    SB.dim((-1.05, -Wd / 2, 0.3), (1.05, -Wd / 2, 0.3), '5 100', off=-0.02)
    SB.callout((0.2, -Wd / 2, 1.0), 1, d=(0.4, -1.0), L=0.07)
    SB.callout((-0.5, -Wd / 2 - 0.02, 0.72), 2, d=(-0.6, -1.0), L=0.08)
    SB.callout((0.6, 0, 1.42), 3, d=(0.6, -1.0), L=0.06)
    SB.callout((1.05, -Wd / 2 - 0.12, 0.15), 4, d=(1.0, 0.4), L=0.05)
    SB.red((L / 2, 0, 0.62), r=0.06, text='34 t', d=(1.0, -0.8))
    SB.parts([('1', 'HULL 30 mm RHA'), ('2', 'TROOP DOOR'), ('3', 'MG CUPOLA'), ('4', 'WHEEL x8')])


# ------------------------------------------------------------------ 쓸기: 불도저 (무한궤도 · 큰 삽날)
def arm_c_dozer():
    SB.title('CRAWLER DOZER  D-9  BLADE ARRANGEMENT', 'DWG 71-418')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    trk = toon('dtrack', '#7a7a7a')
    # --- 무한궤도 둘: 앞뒤 원 + 위 아래 띠 + 궤도판 + 바퀴
    for s in (-1, 1):
        y = s * 0.55
        for x in (-0.85, 0.75):
            cyl(0.26, 0.34, (x, y, 0.28), axis='Y', mat=trk, n=20)
            cyl(0.18, 0.36, (x, y, 0.28), axis='Y', mat=steel, n=12)
            cyl(0.05, 0.4, (x, y, 0.28), axis='Y', mat=dk, n=8)
        box((1.6, 0.34, 0.06), (-0.05, y, 0.51), mat=trk, bevel=0)
        box((1.6, 0.34, 0.06), (-0.05, y, 0.05), mat=trk, bevel=0)
        for k in range(14):
            box((0.04, 0.36, 0.035), (-0.82 + k * 0.12, y, 0.015), mat=dk, bevel=0)
            box((0.04, 0.36, 0.035), (-0.82 + k * 0.12, y, 0.55), mat=dk, bevel=0)
        for x in (-0.45, -0.15, 0.15, 0.45):
            cyl(0.1, 0.3, (x, y, 0.16), axis='Y', mat=mid, n=12)
        box((1.3, 0.04, 0.2), (-0.05, y - s * 0.17, 0.28), mat=mid, bevel=0)                          # 궤도 틀
    # --- 몸: 엔진 덮개 (앞) + 뒤 운전석 받침 + 방열 그릴
    box((1.1, 0.8, 0.5), (0.25, 0, 0.82), mat=steel, taper=(0.96, 0.9), bevel=0.01)
    box((0.08, 0.66, 0.4), (0.81, 0, 0.8), mat=sec, bevel=0)                                          # 그릴 (단면)
    for k in range(5):
        box((0.6, 0.02, 0.03), (0.3, -0.41, 0.7 + k * 0.06), mat=mid, bevel=0)                         # 옆 살
    box((0.8, 1.05, 0.2), (-0.6, 0, 0.66), mat=steel, bevel=0.01)
    cyl(0.05, 0.5, (0.45, 0.18, 1.3), mat=dk, n=10)                                                    # 배기관
    cyl(0.07, 0.06, (0.45, 0.18, 1.57), mat=dk, n=10)
    # 운전석: 의자 + 조종 막대 + 전복 보호 틀 (기둥 넷 + 지붕)
    box((0.3, 0.36, 0.08), (-0.7, 0, 0.82), mat=mid, bevel=0.005)
    box((0.06, 0.36, 0.34), (-0.86, 0, 0.98), mat=mid, bevel=0.005)
    for y in (-0.1, 0.1):
        limb((-0.45, y, 0.76), (-0.5, y, 1.08), 0.015, 0.015, dk, n=4)
    for x in (-1.0, -0.25):
        for y in (-0.48, 0.48):
            limb((x, y, 0.76), (x, y, 1.62), 0.035, 0.035, mid, n=6)
    box((0.86, 1.06, 0.06), (-0.62, 0, 1.64), mat=steel, bevel=0.005)
    # --- 삽날: 굽은 판 (옆에서 본 호) 넓게 + 아래 날끝 + 양 끝 판
    bl = [(1.35 + 0.16 * math.sin(math.pi * t), 0.02 + 0.95 * t) for t in (i / 8 for i in range(9))]
    prism(bl + [(x - 0.07, z) for x, z in bl][::-1], 1.6, steel, bevel=0.006)
    box((0.06, 1.62, 0.08), (1.38, 0, 0.04), mat=dk, bevel=0)                                          # 날끝
    for s in (-1, 1):
        prism([(1.2, 0.0), (1.42, 0.0), (1.48, 0.5), (1.36, 0.97), (1.22, 0.97)], 0.04, mid, y=s * 0.8, bevel=0.003)
    for k in range(3):                                                                                 # 뒤 보강대
        box((0.05, 1.5, 0.05), (1.22, 0, 0.2 + k * 0.3), mat=mid, bevel=0)
    # --- 밀대 (궤도 -> 삽날) + 유압 실린더 둘 (몸 -> 삽날 위)
    for s in (-1, 1):
        limb((0.1, s * 0.74, 0.28), (1.22, s * 0.72, 0.18), 0.05, 0.05, mid, n=6)
        limb((0.65, s * 0.36, 1.0), (1.0, s * 0.42, 0.88), 0.06, 0.06, steel, n=8)
        limb((1.0, s * 0.42, 0.88), (1.25, s * 0.45, 0.8), 0.03, 0.03, dk, n=6)
    # --- 뒤 리퍼 (갈고리 한 개)
    prism([(-1.05, 0.55), (-1.15, 0.55), (-1.3, 0.1), (-1.25, -0.05), (-1.18, 0.12)], 0.08, steel, bevel=0.004)
    box((0.3, 0.5, 0.08), (-1.05, 0, 0.52), mat=mid, bevel=0.005)
    # --- 주석: 미는 방향 (앞으로 점선) + 치수
    if not BOARD:
        for y in (-0.5, 0.0, 0.5):
            SB.field([(1.65 + 0.18 * i, y, 0.45) for i in range(5)])
    SB.dim((1.42, -0.8, 1.05), (1.42, 0.8, 1.05), '3 650', off=0.05)
    SB.dim((-1.11, -0.55, -0.02), (1.01, -0.55, -0.02), '3 250', off=-0.05)
    SB.callout((1.48, -0.5, 0.6), 1, d=(1.0, -0.4), L=0.06)
    SB.callout((0.85, -0.42, 0.92), 2, d=(0.2, -1.0), L=0.07)
    SB.callout((-0.25, -0.48, 1.4), 3, d=(-1.0, -0.4), L=0.06)
    SB.callout((-0.85, -0.72, 0.28), 4, d=(-1.0, 0.4), L=0.05)
    SB.red((1.4, 0, 0.04), r=0.06, text='PUSH', d=(1.0, 0.6))
    SB.parts([('1', 'MOULDBOARD'), ('2', 'LIFT CYLINDER x2'), ('3', 'ROPS CAB'), ('4', 'TRACK FRAME')])


# ------------------------------------------------------------------ 벽: 지뢰 띠 (벽 앞 원판 지뢰 셋 + 도폭선)
def _disc_mine(c, m, num=None):
    steel, mid, dk, sec = m['steel'], m['mid'], m['dk'], m['sec']
    x, y = c
    cyl(0.3, 0.1, (x, y, 0.05), mat=steel, n=28)                                                      # 몸
    cyl(0.31, 0.03, (x, y, 0.1), mat=mid, n=28)                                                        # 윗 테
    cyl(0.2, 0.06, (x, y, 0.13), mat=steel, n=24)                                                      # 누름판
    cyl(0.16, 0.02, (x, y, 0.165), mat=sec, n=20)
    cyl(0.05, 0.04, (x, y, 0.18), mat=dk, n=10)                                                        # 신관 마개
    torus(0.07, 0.012, (x + 0.3, y, 0.07), rot=(0, 90, 0), mat=dk, n=10, m=4)                         # 손잡이 고리
    cyl(0.035, 0.08, (x - 0.28, y, 0.08), axis='X', mat=dk, n=8)                                       # 옆 신관 구멍
    if num:
        SB.callout((x, y - 0.3, 0.06), num, d=(0.3, 1.0), L=0.06)


def arm_wa_mines():
    SB.title('MINE BELT  WALL APRON  3 x AT-55', 'DWG 33-512')
    m = _mats()
    steel, mid, dk, sec, hole, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['hole'], m['lit']
    block = toon('wblock', '#bcbcbc')
    # --- 벽 (뒤, X 를 따라): 블록 두 줄 (엇갈림) + 갓돌
    NR = 1 if BOARD else 3                                                                            # 판 컷: 낮은 벽 (지뢰가 주인공)
    for row in range(NR):
        off = 0.0 if row % 2 == 0 else 0.25
        for k in range(6):
            x0 = -1.45 + off + k * 0.5
            x1 = min(x0 + 0.48, 1.45)
            x0 = max(x0, -1.45)
            if x1 - x0 < 0.1:
                continue
            box((x1 - x0, 0.36, 0.25), ((x0 + x1) / 2, 0.62, 0.135 + row * 0.27), mat=block, bevel=0.01)
    zc = 0.025 + NR * 0.27
    box((2.98, 0.42, 0.05), (0.0, 0.62, zc), mat=sec, bevel=0.005)
    if not BOARD:
        for x in (-1.2, -0.4, 0.4, 1.2):                                                              # 철근 끝
            cyl(0.02, 0.16, (x, 0.62, zc + 0.1), mat=dk, n=6)                                    # 갓돌 (단면)
    # --- 지뢰 셋 (앞 한 줄)
    xs = (-0.95, 0.0, 0.95)
    for k, x in enumerate(xs):
        _disc_mine((x, -0.15), m, num=None)
    # --- 도폭선 (지뢰 -> 지뢰 -> 벽 밑 기폭함)
    tube3([(-0.67, -0.15, 0.08), (-0.45, -0.25, 0.02), (-0.28, -0.2, 0.06)], 0.014, dk, n=5)
    tube3([(0.28, -0.15, 0.08), (0.5, -0.25, 0.02), (0.67, -0.2, 0.06)], 0.014, dk, n=5)
    tube3([(1.25, -0.15, 0.08), (1.38, 0.0, 0.02), (1.38, 0.3, 0.02), (1.3, 0.4, 0.06)], 0.014, dk, n=5)
    box((0.22, 0.14, 0.16), (1.3, 0.4, 0.08), mat=steel, bevel=0.005)                                 # 기폭함
    cyl(0.03, 0.04, (1.3, 0.33, 0.12), axis='Y', mat=lit, n=8)
    # --- 주석: 터지는 원 (점선) + 간격 치수
    if not BOARD:
        for x in xs:
            SB.field(_ring_pts((x, -0.15), 0.55, 0.01, n=28, a0=200, a1=520))
    SB.centre((-1.4, -0.15, 0.0), (1.4, -0.15, 0.0), ext=0.03)
    for x in xs:
        SB.cross((x, -0.15, 0.18), 0.22)
    SB.dim((-0.95, -0.15, 0.0), (0.0, -0.15, 0.0), '1 200', off=-0.08)
    SB.dim((0.0, -0.15, 0.0), (0.95, -0.15, 0.0), '1 200', off=-0.08)
    SB.callout((-0.95, -0.35, 0.12), 1, d=(-0.6, 1.0), L=0.06)
    SB.callout((0.55, -0.24, 0.03), 2, d=(0.3, 1.0), L=0.07)
    SB.callout((1.3, 0.33, 0.16), 3, d=(1.0, -0.4), L=0.05)
    SB.callout((-1.3, 0.44, 0.5), 4, d=(-1.0, -0.4), L=0.05)
    SB.red((0.0, -0.15, 0.2), r=0.05, text='x 3', d=(0.4, -1.0))
    SB.parts([('1', 'AT MINE x3'), ('2', 'DET CORD'), ('3', 'FIRING BOX'), ('4', 'WALL')])


_BV6 = {  # 카드 (고도, 방위, 기울임) / 판
    'arm_frost': (arm_frost, (10, 24, 0), (14, 24, 0)),
    'arm_t_fortress': (arm_t_fortress, (12, 30, 0), (16, 30, 14)),
    'arm_tr_claymore': (arm_tr_claymore, (22, 62, 0), (24, 56, 0)),
    'arm_c_bus': (arm_c_bus, (12, 28, 0), (16, 30, 0)),
    'arm_c_dozer': (arm_c_dozer, (14, 36, 0), (18, 36, 0)),
    'arm_wa_mines': (arm_wa_mines, (30, 14, 0), (44, 14, 0)),
}
for _k, (_f, _c, _b) in _BV6.items():
    _v = _b if BOARD else _c
    WEAPONS[_k] = (_f, (_v[0], _v[1]), rig.NAVY, _v[2])


# ===================================================================== 12-07 공격 그림 (판 컷: 대상만, 투명 배경)
# ------------------------------------------------------------------ 불도저가 미는 흙 · 돌 더미 조각 (옆에서 본, 가로 약 1.5:1)
# 게임이 화면 가로로 겹쳐 이어 띠를 만든다: 밑변 평평 · 좌우 끝 높이 비슷 · 위가 울퉁불퉁.
# 흙은 단면 빗금 (도면의 흙 표기), 돌은 깎은 면 덩어리 (윤곽 · 안쪽 선이 Freestyle 로).
def atk_dozer():
    from rig import rock
    m = _mats()
    steel, mid, dk, sec = m['steel'], m['mid'], m['dk'], m['sec']
    soil = toon('asoil', '#a8a8a8', flag='section')
    # 흙 몸: 옆 윤곽 (밑 평평, 끝 높이 0.62 · 0.6, 위 울퉁불퉁) 을 앞뒤로 민 덩어리
    top = [(-0.76, 0.5), (-0.72, 0.6), (-0.6, 0.7), (-0.42, 0.76), (-0.25, 0.86), (-0.08, 0.82), (0.1, 0.9), (0.28, 0.84),
           (0.45, 0.76), (0.6, 0.7), (0.72, 0.6), (0.76, 0.5)]
    prism([(-0.78, 0.0)] + top + [(0.78, 0.0)], 0.6, soil, bevel=0.02)
    # 앞쪽 흘러내린 흙 단 (낮게 한 겹 더, 밑동을 두툼하게)
    prism([(-0.78, 0.0), (-0.7, 0.28), (-0.3, 0.36), (0.1, 0.32), (0.5, 0.36), (0.72, 0.3), (0.78, 0.0)], 0.2,
          soil, y=-0.36, bevel=0.015)
    # 돌: 위에 큰 돌 다섯 (등이 울퉁불퉁하게 솟음) + 앞에 박힌 돌 몇
    for k, (x, y, z, sx, sz, mat) in enumerate(((-0.46, -0.04, 0.84, 0.36, 0.3, steel), (-0.06, 0.04, 1.0, 0.42, 0.34, mid),
                                                (0.34, -0.06, 0.92, 0.36, 0.3, steel), (0.64, 0.06, 0.74, 0.26, 0.24, mid),
                                                (-0.7, 0.08, 0.68, 0.24, 0.2, mid), (0.14, -0.18, 0.84, 0.24, 0.2, dk))):
        rock((x, y, z), (sx, sx * 0.85, sz), mat, seed=70 + k, n=16, rot=(k * 11, k * 23, k * 17))
    for k, (x, z, r) in enumerate(((-0.5, 0.42, 0.17), (-0.1, 0.52, 0.14), (0.32, 0.44, 0.18), (0.62, 0.4, 0.13),
                                   (-0.3, 0.18, 0.13), (0.14, 0.17, 0.15), (0.52, 0.13, 0.11))):
        rock((x, -0.33 - (0.12 if z < 0.3 else 0.0), z), (r * 1.4, r, r * 1.1), steel if k % 2 else mid, seed=90 + k,
             n=14, rot=(k * 13, k * 31, 0))
    # 작은 자갈 (밑 앞)
    for k, x in enumerate((-0.68, -0.22, 0.26, 0.7)):
        rock((x, -0.5, 0.04), (0.07, 0.06, 0.05), dk, seed=110 + k, n=8)


WEAPONS['atk_dozer'] = (atk_dozer, (12, 18), rig.NAVY, 0)


# ===================================================================== 12-07 2차 공통 연출 (판 컷: 대상만, 투명 배경)
# 이 그림체 무기가 낸 탄 · 광선 · 폭발 · 연기 · 충격 고리. 도면 결: 흰 하늘빛 윤곽 + 세 단 파랑 면 + 단면 빗금.
def _fx_annulus(R0, R1, depth, mat, n=72, y=0.0, a0=0.0, a1=360.0, name='annulus'):
    """XZ 평면 고리 판 (a0..a1 도 호, 360 이면 닫힌 고리)."""
    bm = bmesh.new()
    full = abs(a1 - a0) >= 359.9
    k = n if full else max(2, int(n * abs(a1 - a0) / 360) + 1)
    rows = []
    for yy in (y - depth / 2, y + depth / 2):
        inn, out = [], []
        for i in range(k):
            a = math.radians(a0 + (a1 - a0) * i / (k if full else k - 1))
            inn.append(bm.verts.new((math.cos(a) * R0, yy, math.sin(a) * R0)))
            out.append(bm.verts.new((math.cos(a) * R1, yy, math.sin(a) * R1)))
        rows.append((inn, out))
    (fi, fo), (bi, bo) = rows
    m = k if full else k - 1
    for i in range(m):
        j = (i + 1) % k
        bm.faces.new((fi[i], fo[i], fo[j], fi[j]))
        bm.faces.new((bi[j], bo[j], bo[i], bi[i]))
        bm.faces.new((fo[i], bo[i], bo[j], fo[j]))
        bm.faces.new((fi[j], bi[j], bi[i], fi[i]))
    if not full:
        bm.faces.new((fi[0], bi[0], bo[0], fo[0]))
        bm.faces.new((fo[-1], bo[-1], bi[-1], fi[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=False)


def _fx_ball(c, r, mat, sq=(1.0, 1.0, 1.0), n=20, name='puff'):
    secs = []
    k = 10
    for i in range(k + 1):
        a = math.pi * i / k
        x = c[0] - r * sq[0] * math.cos(a)
        rr = max(1e-3, r * math.sin(a))
        secs.append(((x, c[1], c[2]), rr * sq[1], rr * sq[2]))
    return loft(secs, mat, n=n, smooth=True, name=name, axis='X')


def _fx_star(n, ro, ri, seed, jit=0.18, rot=0.0):
    import random as _r
    rnd = _r.Random(seed)
    pts = []
    for i in range(2 * n):
        a = math.radians(rot) + math.pi * i / n
        r = (ro if i % 2 == 0 else ri) * (1 + rnd.uniform(-jit, jit))
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return pts


# ------------------------------------------------------------------ 탄: 포탄 옆 도면 (머리 오른쪽) + 뒤 단면 빗금 꼬리
def fx_shot_blueprint():
    m = _mats()
    steel, mid, dk, sec, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['lit']
    # 몸: 보트테일 -> 원통 -> 오자이브 머리
    loft([((-0.46, 0, 0), 0.17, 0.17), ((-0.36, 0, 0), 0.22, 0.22), ((0.12, 0, 0), 0.22, 0.22),
          ((0.34, 0, 0), 0.19, 0.19), ((0.5, 0, 0), 0.12, 0.12), ((0.6, 0, 0), 0.05, 0.05), ((0.64, 0, 0), 0.012, 0.012)],
         steel, n=24, smooth=True, name='shell')
    # 탄대 (구리 띠) · 신관 이음
    cyl(0.232, 0.09, (-0.26, 0, 0), axis='X', mat=dk, n=24)
    cyl(0.196, 0.025, (0.34, 0, 0), axis='X', mat=mid, n=24)
    # 꼬리: 뒤로 나란한 속도 줄 셋 (도면 화살 결, 가운데가 김)
    for z, L in ((0.12, 0.26), (0.0, 0.4), (-0.12, 0.26)):
        box((L, 0.04, 0.05), (-0.5 - L / 2, 0.02, z), mat=mid, bevel=0)


# ------------------------------------------------------------------ 광선: 도파관 한 토막 (가운데 밝은 심 + 위아래 빗금 테), 좌우는 잘린 끝
def fx_beam_blueprint():
    m = _mats()
    steel, mid, sec, lit = m['steel'], m['mid'], m['sec'], m['lit']
    L = 2.4
    cyl(0.3, L, (0, 0, 0), axis='X', mat=sec, n=28)
    box((L, 0.04, 0.2), (0, -0.3, 0), mat=mid, bevel=0)
    box((L, 0.04, 0.09), (0, -0.33, 0), mat=lit, bevel=0)


# ------------------------------------------------------------------ 폭발: 정면 도해 (빗금 친 바깥 별 -> 안 별 -> 밝은 심) + 튀는 파편
def fx_boom_blueprint():
    m = _mats()
    steel, mid, dk, sec, lit = m['steel'], m['mid'], m['dk'], m['sec'], m['lit']
    rig.slab(_fx_star(11, 1.0, 0.62, 3, rot=8), 0.18, sec, y=0.0, inset=0.25)
    rig.slab(_fx_star(9, 0.68, 0.44, 5, rot=-6), 0.18, mid, y=-0.12, inset=0.25)
    cyl(0.3, 0.06, (0, -0.24, 0), axis='Y', mat=lit, n=28)
    # 파편 다섯 (밖으로 날아가는 깎은 조각)
    from rig import rock
    for k, a in enumerate((30, 105, 170, 250, 320)):
        r = math.radians(a)
        rock((math.cos(r) * 1.14, -0.05, math.sin(r) * 1.14), (0.16, 0.1, 0.12), steel if k % 2 else dk, seed=40 + k,
             n=10, rot=(k * 20, a, 0))


# ------------------------------------------------------------------ 연기: 덩이 다섯 (윤곽 선 + 세 단 파랑), 도면 구름 기호처럼
def fx_smoke_blueprint():
    m = _mats()
    mid, steel = m['mid'], m['steel']
    for k, (x, z, r) in enumerate(((-0.42, -0.12, 0.42), (0.38, -0.16, 0.4), (0.0, 0.22, 0.5), (-0.5, 0.32, 0.3),
                                   (0.5, 0.3, 0.32))):
        _fx_ball((x, -0.06 * k, z), r, steel if k == 2 else mid, sq=(1.0, 0.6, 0.9))


# ------------------------------------------------------------------ 충격 고리: 위에서 본 빗금 고리 판 (테 = 반지름 13%) + 안쪽 가는 테
def fx_ring_blueprint():
    m = _mats()
    sec, mid = m['sec'], m['mid']
    _fx_annulus(0.87, 1.0, 0.08, sec, n=96)
    _fx_annulus(0.84, 0.875, 0.06, mid, n=96, y=-0.04)


WEAPONS.update({
    'fx_shot_blueprint': (fx_shot_blueprint, (0, 0), rig.NAVY),
    'fx_beam_blueprint': (fx_beam_blueprint, (0, 0), rig.NAVY),
    'fx_boom_blueprint': (fx_boom_blueprint, (0, 0), rig.NAVY),
    'fx_smoke_blueprint': (fx_smoke_blueprint, (0, 0), rig.NAVY),
    'fx_ring_blueprint': (fx_ring_blueprint, (0, 0), rig.NAVY),
})
