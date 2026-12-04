"""c10 ink 샘플 모델: 권총 · 미니건 · 하울링 증폭기 (총 · 음파 갈래).

ink 가족 규칙: 바랜 건메탈 + 닳은 나무/가죽 + 강조 하나 (황토 노랑), 금속은 각지게 (꺾인 모서리에 먹선이 생기게).
"""
import math
import bpy, bmesh
from mathutils import Vector
from rig import toon, glow, box, cyl, prism, slab, hull, limb, torus, loft, rivets, vent, _link, NAVY
from weapons import arm_minigun as _minigun_c9
from weapons_a import _snap, _xf_new

OCHRE = '#d39a2e'

def tube3(pts, r, mat, n=6, name='tube3', side=None, **kw):
    """3D 점을 따라가는 관 (음파 고리 · 전선)."""
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is not None:
            u = Vector(side).normalized(); w = t.cross(u).normalized()
        else:
            up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(up).normalized(); w = t.cross(u).normalized()
        rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * rr)
                      for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=50, **kw)

# ===================================================================== 총: 권총
def arm_pistol():
    # 무거운 리볼버: 긴 팔각 총열 + 윗 갈빗대, 육각 실린더, 뒤로 굽은 손잡이 (가죽 감음), 황토 띠 하나
    paint = toon('paint', OCHRE, spec=0.35, accent=True)       # 칠한 틀 (강조 색)
    steel = toon('gunm', '#5d6266', spec=0.6)
    dark = toon('dark', '#3b3c3e', light='#5f6064')
    cylm = toon('cylm', '#878b8e', spec=0.25, light='#aeb2b4')
    wood = toon('wood', '#6b3f27', light='#a9714a', grain=0.6)
    wrap = toon('wrap', '#4a3a2c', light='#6b5642')
    ochre = toon('ochre', OCHRE, spec=0.4, light='#f0c25e')
    bore = toon('bore', '#121212', hl=False)
    # 틀: 뒤 덩어리 + 윗띠 + 아랫띠 + 앞 덩어리 (가운데 창으로 실린더가 보임)
    prism([(-0.42, 0.34), (-0.16, 0.34), (-0.16, -0.06), (-0.3, -0.03), (-0.46, 0.12), (-0.48, 0.28)], 0.2, paint,
          bevel=0.02)
    box((0.56, 0.16, 0.06), (0.1, 0, 0.32), mat=paint, bevel=0.012)
    prism([(-0.4, 0.26), (-0.22, 0.26), (-0.22, 0.08), (-0.4, 0.16)], 0.02, dark, y=-0.105, bevel=0.004)
    rivets((-0.36, -0.118, 0.2), (-0.26, -0.118, 0.2), 2, toon('rivet', '#a8a49a'), r=0.018)
    box((0.56, 0.18, 0.08), (0.08, 0, -0.03), mat=paint, bevel=0.012)
    prism([(0.24, 0.35), (0.38, 0.35), (0.38, -0.02), (0.24, -0.06)], 0.2, paint, bevel=0.02)
    # 긴 총열 (팔각) + 아래 받침 + 윗 갈빗대 (구멍)
    cyl(0.09, 1.04, (0.88, 0, 0.24), axis='X', mat=steel, n=8, smooth=False, bevel=0.008)
    box((0.62, 0.15, 0.11), (0.68, 0, 0.12), mat=steel, bevel=0.02)
    box((1.04, 0.07, 0.07), (0.86, 0, 0.35), mat=dark, bevel=0.008)
    for x in (0.5, 0.66, 0.82, 0.98, 1.14):
        box((0.07, 0.075, 0.03), (x, 0, 0.38), mat=bore, bevel=0, outline=False)
    # 포구 보정기 (굵은 덩어리 + 옆 구멍)
    box((0.22, 0.2, 0.26), (1.3, 0, 0.25), mat=dark, bevel=0.02)
    for x in (1.25, 1.35):
        box((0.05, 0.21, 0.12), (x, 0, 0.27), mat=bore, bevel=0, outline=False)
    prism([(1.2, 0.38), (1.3, 0.38), (1.3, 0.5), (1.24, 0.5)], 0.06, dark, bevel=0.004)
    cyl(0.05, 0.02, (1.415, 0, 0.25), axis='X', mat=bore, n=8, outline=False)
    # 실린더 (육각, 홈 · 앞뒤 둥근 테)
    cyl(0.1, 0.44, (0.04, 0, 0.15), axis='X', mat=dark, n=10)
    cyl(0.165, 0.38, (0.04, 0, 0.15), axis='X', mat=cylm, n=6, smooth=False, bevel=0.014)
    for x in (-0.13, 0.21):
        cyl(0.15, 0.03, (x, 0, 0.15), axis='X', mat=dark, n=10, outline=False)
    # 공이치기 (뒤로 뾰족) · 방아쇠울 · 방아쇠
    prism([(-0.36, 0.3), (-0.26, 0.36), (-0.4, 0.5), (-0.58, 0.5), (-0.5, 0.42)], 0.08, dark, bevel=0.008)
    torus(0.1, 0.024, (-0.04, 0, -0.14), rot=(90, 0, 0), mat=dark, sq=1.2)
    prism([(-0.04, -0.06), (0.01, -0.06), (-0.04, -0.2), (-0.08, -0.18)], 0.05, dark, bevel=0)
    # 손잡이: 뒤아래로 굽은 판 + 가죽 감은 띠 셋 + 끝 쇠뚜껑
    prism([(-0.16, 0.0), (-0.44, 0.12), (-0.58, 0.0), (-0.7, -0.36), (-0.7, -0.52), (-0.5, -0.58),
           (-0.38, -0.46), (-0.26, -0.18)], 0.22, wood, bevel=0.025)
    cyl(0.05, 0.02, (-0.44, -0.12, -0.2), axis='Y', mat=steel, n=6, smooth=False, outline=False)
    box((0.26, 0.24, 0.07), (-0.6, 0, -0.56), rot=(0, -14, 0), mat=paint, bevel=0.012)

# ===================================================================== 총: 미니건
def arm_minigun():
    _minigun_c9()

# ===================================================================== 음파: 하울링 증폭기
def arm_s_howl():
    # 쇠 증폭 상자 + 굵은 관 + 리벳 박은 철판 나팔 (안은 먹빛), 앞으로 퍼지는 음파 고리 셋 (황토)
    iron = toon('iron', '#575a5c', light='#868a8c', panel=('z', 0.16, 0.014))
    dark = toon('dark', '#333436', light='#56585b')
    plate = toon('plate', '#8c887c', spec=0.3, light='#a39c88', panel=('x', 0.22, 0.012))
    ochre = toon('ochre', OCHRE, spec=0.4, light='#f0c25e')
    inner = toon('inner', '#2a2622', light='#3c3631', hl=False)
    grille = toon('grille', '#3f3d39', light='#5d5a54', panel=('xz', 0.07, 0.022))
    rv = toon('rivet', '#b8b2a2', spec=0.4)
    wave = glow('wave', '#e0913c', core='#f2c070')
    # 상자 · 그릴 · 손잡이 · 다이얼
    paint = toon('paint', OCHRE, spec=0.35, accent=True)
    box((1.0, 0.66, 0.56), (0, 0, 0.28), mat=paint, bevel=0.03)
    box((0.62, 0.02, 0.36), (-0.12, -0.335, 0.27), mat=grille, bevel=0)
    box((0.98, 0.02, 0.07), (0, -0.335, 0.08), mat=dark, bevel=0, outline=False)
    for z in (0.18, 0.36):
        cyl(0.055, 0.05, (0.32, -0.36, z), axis='Y', mat=dark, n=8, smooth=False, bevel=0.006)
    box((1.06, 0.72, 0.05), (0, 0, 0.58), mat=iron, bevel=0.01)
    box((0.08, 0.7, 0.08), (-0.52, 0, 0.62), mat=dark, bevel=0.01)
    rivets((-0.42, -0.338, 0.5), (0.42, -0.338, 0.5), 5, rv, r=0.02)
    # 목 (굵은 관)
    cyl(0.1, 0.36, (-0.1, 0, 0.78), mat=dark, n=8, smooth=False)
    cyl(0.15, 0.08, (-0.1, 0, 0.64), mat=iron, n=8, smooth=False)
    # 나팔 (X 로 만든 뒤 돌림): 철판 마디 + 리벳 띠 + 황토 테
    b0 = _snap()
    cyl(0.16, 0.24, (-0.66, 0, 0), axis='X', mat=dark, n=8, smooth=False)
    secs = [(-0.52, 0.15), (-0.2, 0.17), (0.08, 0.22), (0.32, 0.3), (0.5, 0.4), (0.64, 0.52), (0.72, 0.6)]
    loft([((x, 0, 0), r, r) for x, r in secs], plate, n=12, smooth=False)
    for x, r in ((-0.2, 0.18), (0.32, 0.31)):
        cyl(r + 0.02, 0.06, (x, 0, 0), axis='X', mat=ochre, n=12, smooth=False)
    cyl(0.63, 0.07, (0.74, 0, 0), axis='X', mat=ochre, n=12, smooth=False, bevel=0.01)
    cyl(0.56, 0.03, (0.77, 0, 0), axis='X', mat=inner, n=12, outline=False)
    cyl(0.18, 0.04, (0.76, 0, 0), axis='X', mat=dark, n=8, smooth=False, outline=False)
    box((0.3, 0.2, 0.2), (-0.15, 0, -0.18), mat=iron, bevel=0.02)
    # 음파 고리: 입 가운데를 중심으로 한 ")" 호 셋 (XZ 평면), 가운데가 굵고 끝이 가늘게
    for dx, R, a1 in ((0.62, 0.62, 44), (0.62, 0.86, 36), (0.62, 1.1, 30)):
        angs = [-a1 + 2 * a1 * k / 8 for k in range(9)]
        pts = [(dx + math.cos(math.radians(a)) * R, -0.02, math.sin(math.radians(a)) * R) for a in angs]
        tube3(pts, [0.02 + 0.04 * math.sin(math.pi * k / 8) for k in range(9)], wave, n=6, name='wave', side=(0, 1, 0))
    _xf_new(b0, loc=(0.0, 0, 1.12), ry=-24, rz=14)

WEAPONS = {
    'arm_pistol': (arm_pistol, (8, 14), NAVY),
    'arm_minigun': (arm_minigun, (10, 16), NAVY),
    'arm_s_howl': (arm_s_howl, (12, 20), NAVY),
}
