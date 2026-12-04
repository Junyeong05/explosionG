"""c10 mech 샘플 모델: 테슬라 코일 (광선) · 대포 (포탑, 새로) · 전기 철조망 (방벽, 새로).

mech 가족 규칙: 팔각 받침 + 경고 줄무늬 띠, 스텐실 번호, 건메탈 몸 + 올리브 판 + 신호색(호박) 조금, 빛은 얼음빛 흰색.
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import box, cyl, prism, hull, limb, torus, loft, chunk, rivets, vent, _link, hex3, NAVY
from weapons import V
from weapons_a import _snap, _xf_new, ball
import style_mech as S

def M(name, hx, **kw):
    return S.mech_mat(name, hex3(hx), **kw)

GUN = '#4d545c'      # 건메탈
STEEL = '#7d8790'    # 강철
DARK = '#2a2f35'
OLIVE = '#5f6447'
PALE = '#b9c0c4'     # 애자 · 밝은 판

def hazard_mat(name='hazard', spc=0.11):
    return S.mech_mat(name, hex3(S.SIGNAL), hazard=(S.SIGNAL, '#1d2024', spc), panel=False)

def stencil(text, loc, size, mat, rot=(90, 0, 0), name='stencil'):
    """스텐실 글자 (납작한 메시, 외곽선 없음). 기본은 -Y (카메라) 쪽을 봄."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.space_character = 1.1
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world)
    bpy.data.objects.remove(ob)
    o2 = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o2)
    me.materials.append(mat)
    o2['outline'] = False
    return o2

def tube3(pts, r, mat, n=6, name='tube3', side=None, **kw):
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if side is not None:
            u = Vector(side).normalized(); u = (u - t * u.dot(t)).normalized()
        else:
            up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(up).normalized()
        w = t.cross(u).normalized()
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

def bolt(p0, p1, segs, amp, mat, r=0.03, seed=0, side=(0, 1, 0)):
    """지그재그 전기 줄기."""
    import random
    rnd = random.Random(seed)
    a, b = Vector(p0), Vector(p1)
    d = b - a
    nrm = d.cross(Vector(side)).normalized()
    pts = [a]
    for i in range(1, segs):
        t = i / segs
        pts.append(a + d * t + nrm * amp * (1 if i % 2 else -1) * rnd.uniform(0.6, 1.0))
    pts.append(b)
    for i, (q0, q1) in enumerate(zip(pts, pts[1:])):
        limb(q0, q1, r * (1 - 0.5 * i / segs), r * (1 - 0.5 * (i + 1) / segs), mat, n=4, outline=False)

def plinth(r=0.8, z=0.0, h=0.22, num=None):
    """mech 공통 받침: 팔각 판 + 경고 띠 + 아래 그림자 판 + 스텐실 번호."""
    gun = M('gun', GUN, spec=0.3)
    dark = M('dark', DARK, panel=False)
    haz = hazard_mat()
    R = (0, 0, 22.5)
    cyl(r, h, (0, 0, z + h / 2), rot=R, mat=gun, n=8, smooth=False, bevel=0.02)
    cyl(r * 1.03, 0.07, (0, 0, z + h + 0.035), rot=R, mat=haz, n=8, smooth=False, bevel=0.008)
    cyl(r * 0.9, 0.05, (0, 0, z + h + 0.095), rot=R, mat=dark, n=8, smooth=False)
    if num:
        stencil(num, (0, -r * 0.94, z + h * 0.5), h * 0.62, M('stencil', '#d9dcd6', panel=False, edge=False, hl=False),
                rot=(90, 0, 0))

# ===================================================================== 광선: 테슬라 코일
def arm_tesla():
    gun = M('gun', GUN, spec=0.3)
    olive = M('olive', OLIVE)
    steel = M('steel', STEEL, spec=0.8)
    pale = M('pale', PALE, panel=False)
    dark = M('dark', DARK, panel=False)
    coil = S.mech_mat('coil', hex3('#b07a45'), panel=False, spec=0.6)
    lamp = S.glow('lamp', S.SIGNAL)
    spark = S.glow('spark', '#62d4ff')
    plinth(0.78, 0.0, 0.22, 'T-07')
    # 둘째 단 (경사 장갑) + 옆 축전기 팩 둘
    chunk((0, 0, 0.44), (0.96, 0.96, 0.2), olive, top=(0.78, 0.78))
    for s in (-1, 1):
        box((0.26, 0.34, 0.34), (s * 0.5, -0.1, 0.62), mat=olive, bevel=0.02)
        box((0.27, 0.2, 0.05), (s * 0.5, -0.1, 0.8), mat=dark, bevel=0.006)
        limb((s * 0.5, -0.1, 0.8), (s * 0.24, 0, 1.0), 0.035, 0.035, dark, n=6)
    box((0.1, 0.02, 0.07), (-0.5, -0.28, 0.7), mat=lamp, bevel=0, outline=False)
    # 애자 기둥 (판 겹)
    for i in range(4):
        z = 0.6 + i * 0.1
        cyl(0.27, 0.05, (0, 0, z), mat=pale, n=10, smooth=False)
        cyl(0.18, 0.05, (0, 0, z + 0.05), mat=gun, n=10, smooth=False)
    # 코일 (구리 -> 신호색 쪽) + 고정 띠
    cyl(0.22, 0.5, (0, 0, 1.24), mat=coil, n=12)
    for z in (1.0, 1.24, 1.48):
        cyl(0.245, 0.045, (0, 0, z), mat=dark, n=12, smooth=False)
    # 꼭대기 고리 (토로이드) + 공
    cyl(0.07, 0.16, (0, 0, 1.58), mat=steel, n=8)
    torus(0.36, 0.13, (0, 0, 1.7), mat=M('ring', '#5d666f', spec=0.9, panel=False), n=16, m=8)
    ball((0, 0, 1.82), 0.13, spark, n=10, rings=6)
    # 전기 (얼음빛)
    bolt((0.14, 0, 1.86), (0.78, -0.05, 2.04), 4, 0.08, spark, r=0.045, seed=2)
    bolt((-0.12, 0, 1.86), (-0.7, -0.05, 1.66), 4, 0.07, spark, r=0.04, seed=5)

# ===================================================================== 포탑: 대포
def arm_cannon():
    # 낮게 웅크린 포탑: 팔각 받침 · 경사 장갑 포탑 · 굵은 포신 (30도 들림) + 포구 제퇴기 · 뒤 탄 받침
    gun = M('gun', GUN, spec=0.3)
    olive = M('olive', OLIVE, spec=0.2)
    steel = M('barrel', STEEL, spec=0.8, panel=False)
    dark = M('dark', DARK, panel=False)
    sig = S.mech_mat('signal', hex3(S.SIGNAL), panel=False)
    shell = S.mech_mat('shell', hex3('#a69a7c'), panel=False, spec=0.6)
    haz = hazard_mat()
    plinth(0.86, 0.0, 0.2, None)
    cyl(0.62, 0.1, (0, 0, 0.37), mat=dark, n=12, smooth=False)
    # 포탑 몸 (경사 장갑)
    hull([(-0.62, -0.5, 0.42), (-0.62, 0.5, 0.42), (0.46, -0.46, 0.42), (0.46, 0.46, 0.42),
          (-0.58, -0.42, 0.92), (-0.58, 0.42, 0.92), (0.08, -0.36, 0.98), (0.08, 0.36, 0.98),
          (0.56, -0.4, 0.62), (0.56, 0.4, 0.62)], olive, bevel=0.02)
    # 옆 장갑 뺨 + 스텐실
    for s in (-1, 1):
        hull([(-0.5, s * 0.5, 0.46), (0.4, s * 0.5, 0.46), (0.3, s * 0.56, 0.86), (-0.46, s * 0.56, 0.86),
              (-0.5, s * 0.42, 0.46), (0.4, s * 0.42, 0.46), (0.3, s * 0.42, 0.86), (-0.46, s * 0.42, 0.86)],
             olive, bevel=0.015)
    stencil('03', (-0.12, -0.565, 0.66), 0.22, M('stencil', '#d9dcd6', panel=False, edge=False, hl=False))
    box((0.5, 0.02, 0.06), (-0.12, -0.565, 0.5), mat=haz, bevel=0, outline=False)
    # 해치 · 잠망경 · 안테나
    cyl(0.16, 0.06, (-0.28, 0.0, 0.95), mat=gun, n=8, smooth=False, bevel=0.01)
    box((0.12, 0.1, 0.1), (-0.06, -0.2, 1.0), mat=dark, bevel=0.01)
    limb((-0.5, 0.3, 0.92), (-0.62, 0.34, 1.5), 0.016, 0.01, dark, n=4)
    box((0.04, 0.04, 0.04), (-0.62, 0.34, 1.52), mat=S.glow('tip', S.SIGNAL), bevel=0, outline=False)
    # 포신 (X 로 만들어 들어 올림)
    b0 = _snap()
    box((0.36, 0.5, 0.36), (0.12, 0, 0), mat=gun, bevel=0.03)           # 포 방패
    cyl(0.17, 0.5, (0.5, 0, 0), axis='X', mat=steel, n=10)
    cyl(0.13, 0.9, (0.96, 0, 0), axis='X', mat=steel, n=10)
    for zz in (0.17, -0.17):
        cyl(0.05, 0.5, (0.5, 0, zz), axis='X', mat=dark, n=6, smooth=False)   # 주퇴기
    cyl(0.155, 0.07, (0.72, 0, 0), axis='X', mat=sig, n=10, smooth=False)
    box((0.3, 0.36, 0.3), (1.48, 0, 0), mat=gun, bevel=0.025)           # 제퇴기
    for x in (1.42, 1.54):
        box((0.06, 0.38, 0.2), (x, 0, 0), mat=dark, bevel=0, outline=False)
    cyl(0.09, 0.02, (1.635, 0, 0), axis='X', mat=dark, n=10, outline=False)
    _xf_new(b0, loc=(0.36, 0, 0.72), ry=-28)
    # 뒤 탄 받침 (포탄 셋, 끝 신호색)
    box((0.22, 0.6, 0.3), (-0.72, 0, 0.6), mat=gun, bevel=0.02)
    for y in (-0.18, 0.0, 0.18):
        cyl(0.07, 0.3, (-0.72, y, 0.84), mat=shell, n=8)
        cyl(0.07, 0.12, (-0.72, y, 1.05), r2=0.02, mat=sig, n=8)

# ===================================================================== 방벽: 전기 철조망
def arm_wa_wire():
    # 철조망 한 칸: 콘크리트 발 위 H 기둥 둘 · 애자 · 가시 철선 셋 · 아래 둥근 가시 철망 · 경고판 · 전기
    gun = M('gun', GUN, spec=0.3)
    steel = M('steel', STEEL, spec=0.8)
    conc = M('conc', '#8b8f8c')
    pale = M('pale', PALE, panel=False)
    dark = M('dark', DARK, panel=False)
    wire = S.mech_mat('wire', hex3('#9aa3aa'), panel=False, spec=0.8, edge=False)
    sig = S.mech_mat('signal', hex3(S.SIGNAL), panel=False)
    haz = hazard_mat(spc=0.1)
    spark = S.glow('spark', '#62d4ff')
    X = 0.95
    for s in (-1, 1):
        x = s * X
        # 콘크리트 발 (사다리꼴) + 경고 띠
        chunk((x, 0, 0.13), (0.46, 0.56, 0.26), conc, top=(0.7, 0.75))
        box((0.47, 0.02, 0.07), (x, -0.27, 0.07), mat=haz, bevel=0, outline=False)
        # H 기둥
        box((0.05, 0.16, 1.36), (x, 0, 0.92), mat=gun, bevel=0.006)
        box((0.18, 0.04, 1.36), (x, -0.07, 0.92), mat=gun, bevel=0.006)
        box((0.18, 0.04, 1.36), (x, 0.07, 0.92), mat=gun, bevel=0.006)
        box((0.24, 0.22, 0.05), (x, 0, 1.62), mat=dark, bevel=0.008)
        # 애자 (철선마다)
        for z in (0.62, 0.98, 1.34):
            for k in range(3):
                cyl(0.075 - k * 0.012, 0.035, (x - s * 0.13 - s * k * 0.04, -0.02, z), axis='X', mat=pale, n=8,
                    smooth=False)
    stencil('W-2', (-X, -0.262, 0.17), 0.1, M('stencil', '#d9dcd6', panel=False, edge=False, hl=False), rot=(80, 0, 0))
    # 철선 셋 + 가시
    for i, z in enumerate((0.62, 0.98, 1.34)):
        sag = [(-X + 0.2 + t * (2 * X - 0.4) / 10, -0.02, z - 0.05 * math.sin(math.pi * t / 10)) for t in range(11)]
        tube3(sag, 0.022, wire, n=5, name='wire', outline=True)
        for t in range(1, 10):
            p = Vector(sag[t])
            for a in (45, -45):
                box((0.018, 0.018, 0.17), tuple(p), rot=(0, a, 0), mat=wire, bevel=0, name='barb')
    # 아래 둥근 가시 철망 (나선)
    pts = []
    turns, steps = 7, 7 * 14
    for k in range(steps + 1):
        t = k / steps
        a = 2 * math.pi * turns * t
        pts.append((-X + 0.16 + t * (2 * X - 0.32) + 0.04 * math.sin(a), math.cos(a) * 0.24, 0.3 + math.sin(a) * 0.24))
    tube3(pts, 0.018, wire, n=4, name='coil', side=(1, 0, 0))
    # 경고판 (가운데 철선에 매달림): 신호색 판 + 검은 번개
    box((0.42, 0.04, 0.32), (0.0, -0.06, 0.82), mat=sig, bevel=0.01)
    prism([(0.03, 0.96), (-0.08, 0.8), (-0.0, 0.8), (-0.05, 0.68), (0.08, 0.86), (0.0, 0.86), (0.06, 0.96)], 0.01,
          M('ink', '#16181b', panel=False, edge=False, hl=False), y=-0.085, bevel=0, outline=False)
    for x in (-0.14, 0.14):
        limb((x, -0.04, 0.98), (x, -0.06, 0.96), 0.012, 0.012, dark, n=4)
    # 전기 (철선 사이 얼음빛)
    bolt((-0.55, -0.05, 1.34), (-0.42, -0.05, 0.98), 3, 0.06, spark, r=0.028, seed=1, side=(0, 1, 0))
    bolt((0.48, -0.05, 0.98), (0.62, -0.05, 0.62), 3, 0.06, spark, r=0.028, seed=4, side=(0, 1, 0))
    bolt((0.3, -0.05, 1.34), (0.5, -0.05, 1.28), 2, 0.04, spark, r=0.022, seed=7, side=(0, 1, 0))

WEAPONS = {
    'arm_tesla': (arm_tesla, (18, 22), NAVY),
    'arm_cannon': (arm_cannon, (22, 30), NAVY),
    'arm_wa_wire': (arm_wa_wire, (14, 18), NAVY),
}
