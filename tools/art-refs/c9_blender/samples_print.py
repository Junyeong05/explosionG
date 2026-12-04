"""c10 `print` 샘플 모델 (모두 새로): 시간 정지 (모래시계) · 블랙홀 (흑요석 구슬 + 놋쇠 혼천의) · 얼음 폭풍 (서리 결정).

재질은 style_print 의 toon(밝기 값 · 판화 선 방향 hdir · 강조색 accent) · glass · flat.
"""
import math
import bpy
from mathutils import Vector, Matrix
from rig import toon, box, cyl, torus, loft, chunk, limb, hull, rock, slab, NAVY
from weapons_a import ball
import style_print as SP

OCHRE = '#c08a3e'      # 황토 (모래)
VERMIL = '#b4543a'     # 주홍 (강착 원반)
AZURE = '#7da2bf'      # 남동 (얼음)


def _turned(z0, z1, rs, mat, x=0.0, y=0.0, n=10):
    """돌린 기둥 (난간 기둥처럼 볼록볼록): rs = 아래 -> 위 반지름들."""
    k = len(rs) - 1
    return loft([((x, y, z0 + (z1 - z0) * i / k), r, r) for i, r in enumerate(rs)], mat, n=n, axis='Z', smooth=True)


def arm_m_timestop():
    # 시간 정지: 장식 모래시계 — 위아래 두 겹 받침판 · 볼록볼록 돌린 기둥 넷 · 유리 두 방울 · 황토 모래
    wood = toon('wood', '#6a5040', hdir=(0, 0, 1))
    brass = toon('brass', '#9a8050', spec=0.5, hdir=(0, 0, 1))
    post = toon('post', '#7a6048', hdir=(0, 0, 1), spacing=0.06)
    sand = toon('sand', '#9a8060', accent=OCHRE, hdir=(0, 0, 1), spacing=0.07)
    gl = SP.glass('glass')
    for sz in (-1, 1):
        cyl(0.74, 0.07, (0, 0, sz * 1.02), mat=brass, n=20, bevel=0.01)
        cyl(0.66, 0.12, (0, 0, sz * 0.92), mat=wood, n=20, bevel=0.015)
        torus(0.6, 0.03, (0, 0, sz * 0.85), mat=brass, n=24, m=5)
        if sz > 0:
            ball((0, 0, 1.12), 0.08, brass, n=10, rings=6)
            limb((0, 0, 1.12), (0, 0, 1.32), 0.035, 0.005, brass, n=6)
        else:
            for k in range(4):
                a = math.radians(45 + 90 * k)
                ball((math.cos(a) * 0.56, math.sin(a) * 0.56, -1.12), 0.07, brass, n=8, rings=5)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        _turned(-0.86, 0.86, [0.055, 0.085, 0.05, 0.07, 0.045, 0.09, 0.045, 0.07, 0.05, 0.085, 0.055], post,
                x=math.cos(a) * 0.56, y=math.sin(a) * 0.56)
    prof = [(-0.86, 0.18), (-0.78, 0.32), (-0.62, 0.42), (-0.42, 0.42), (-0.24, 0.3), (-0.1, 0.12), (0.0, 0.06),
            (0.1, 0.12), (0.24, 0.3), (0.42, 0.42), (0.62, 0.42), (0.78, 0.32), (0.86, 0.18)]
    g = loft([((0, 0, z), r, r) for z, r in prof], gl, n=20, axis='Z', smooth=True)
    g['outline'] = False
    # 모래: 위 방울 아래쪽 반 · 아래 방울 더미 · 가는 줄기
    loft([((0, 0, z), r * 0.92, r * 0.92) for z, r in ((0.06, 0.04), (0.1, 0.11), (0.24, 0.28), (0.36, 0.38))],
         sand, n=20, axis='Z', smooth=True, outline=False)
    loft([((0, 0, z), r, r) for z, r in ((-0.84, 0.16), (-0.78, 0.29), (-0.62, 0.38), (-0.5, 0.3), (-0.4, 0.12),
                                          (-0.36, 0.02))], sand, n=20, axis='Z', smooth=True, outline=False)
    cyl(0.018, 0.4, (0, 0, -0.18), mat=sand, n=6, outline=False)


def arm_blackhole():
    # 블랙홀: 놋쇠 혼천의 안에 뜬 흑요석 구슬 + 소용돌이 강착 원반 (주홍), 아래 발 달린 받침
    obs = toon('obs', '#1e1c1c', spec=0.9, hdir=(0, 0, 1), spacing=0.07, dark=True)
    brass = toon('brass', '#a08a58', spec=0.45, hdir=(0, 0, 1), spacing=0.06)
    disk = toon('disk', '#8a6a5a', accent=VERMIL, spiral=(7, 5.0))
    dark = toon('stand', '#5a4a3a', hdir=(0, 0, 1))
    C = (0, 0, 0.2)
    cyl(0.42, 0.08, (0, 0, -0.98), mat=dark, n=16, bevel=0.01)
    cyl(0.3, 0.08, (0, 0, -0.9), r2=0.22, mat=brass, n=16)
    _turned(-0.86, -0.62, [0.07, 0.11, 0.06, 0.09, 0.05], brass)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        limb((math.cos(a) * 0.36, math.sin(a) * 0.36, -0.98), (math.cos(a) * 0.56, math.sin(a) * 0.56, -1.06),
             0.05, 0.03, brass, n=6)
    # 원반: 납작한 고리 (물체 좌표는 원점 둘레라 소용돌이가 원반 가운데를 돔), 앞으로 기울임
    before = {o.name for o in bpy.context.scene.objects}
    torus(0.8, 0.2, (0, 0, 0), mat=disk, n=40, m=10)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.scale = (1, 1, 0.12)
            ob.rotation_euler = (math.radians(30), math.radians(-12), 0)
            ob.location = C
    ball(C, 0.48, obs, n=20, rings=12)
    torus(0.86, 0.035, C, rot=(90, 0, 32), mat=brass, n=40, m=6)
    torus(0.86, 0.035, C, rot=(90, 0, -48), mat=brass, n=40, m=6)
    torus(0.92, 0.04, C, rot=(-14, 0, 0), mat=brass, n=44, m=6)
    ball((0, 0, 1.13), 0.06, brass, n=8, rings=5)
    limb((0, 0, 1.13), (0, 0, 1.3), 0.03, 0.004, brass, n=6)


def _shard(base, ang_y, ang_z, length, r, mat, tip=0.3, n=6):
    """육각 얼음 기둥 + 뾰족 끝: base 에서 (ang_y 기울기, ang_z 돌림) 방향으로."""
    d = Matrix.Rotation(math.radians(ang_z), 3, 'Z') @ Matrix.Rotation(math.radians(ang_y), 3, 'Y') @ Vector((0, 0, 1))
    up = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    u = d.cross(up).normalized(); w = d.cross(u).normalized()
    b = Vector(base)
    pts = []
    for zf, rf in ((0.0, 0.85), (1 - tip, 1.0)):
        c = b + d * length * zf
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append(c + (u * math.cos(a) + w * math.sin(a)) * r * rf)
    pts.append(b + d * length)
    return hull([tuple(p) for p in pts], mat)


def arm_icestorm():
    # 얼음 폭풍: 서리 돌 위로 부채꼴로 솟은 육각 얼음 기둥 + 둘레를 도는 작은 얼음 조각들
    stone = toon('stone', '#4a4848', hdir=(0, 0, 1))
    rock((0, 0, -0.62), (1.2, 0.8, 0.42), stone, seed=3, n=18, flat=0.25)
    shards = [(0, 0, 1.55, 0.2), (-28, 10, 1.2, 0.16), (26, -10, 1.25, 0.17), (-52, 20, 0.85, 0.13),
              (50, -24, 0.9, 0.13), (-8, 70, 0.8, 0.12), (12, -70, 0.75, 0.12)]
    for i, (ay, az, ln, r) in enumerate(shards):
        th = math.radians(ay)
        # 판화 선이 기둥을 따라 흐르게: 기둥 축에 수직인 방향 hdir
        m = toon('ice%d' % i, '#a0b4c4', accent=AZURE, hdir=(math.cos(th), 0, -math.sin(th)), spacing=0.07)
        _shard((math.sin(th) * 0.15, 0, -0.45), ay, az, ln, r, m)
    # 작은 눈송이 셋 (여섯 갈래 + 곁가지): 결정 곁을 돎
    flake = SP.flat('flake', AZURE)
    for (x, z, r, rot) in ((-0.9, 0.56, 0.24, 10), (0.92, 0.8, 0.22, 25), (-0.56, 1.16, 0.17, 0)):
        c = (x, -0.25, z)
        for k in range(6):
            a = math.radians(rot + 90 + 60 * k)
            d = (math.cos(a), math.sin(a))
            tip = (x + d[0] * r, -0.25, z + d[1] * r)
            limb(c, tip, r * 0.13, r * 0.08, flake, n=5)['ol_mul'] = 0.45
            for t, sgn in ((0.55, 1), (0.55, -1)):
                b = (x + d[0] * r * t, -0.25, z + d[1] * r * t)
                a2 = a + sgn * math.radians(50)
                limb(b, (b[0] + math.cos(a2) * r * 0.32, -0.25, b[2] + math.sin(a2) * r * 0.32), r * 0.08,
                     r * 0.05, flake, n=4)['ol_mul'] = 0.45


WEAPONS = {
    'arm_m_timestop': (arm_m_timestop, (12, 0), NAVY),
    'arm_blackhole': (arm_blackhole, (14, 0), NAVY),
    'arm_icestorm': (arm_icestorm, (12, 0), NAVY),
}
