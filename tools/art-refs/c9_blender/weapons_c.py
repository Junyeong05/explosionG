"""c9 무기 묶음 C (12-04): 함정 둘 · 회전체 둘 · 장판 둘 · 투척 둘.

함정 · 회전체 · 투척은 게임에서 진행 방향으로 돌려 그리므로 위에서 높이 본 모습(고도 45~70°)으로,
장판은 받침 위 작은 표지라 3/4 로 본다. 좌표 · 재질 문법은 weapons.py 와 같다 (Z 위).
"""
import math
import bpy
from mathutils import Vector, Matrix
from weapons import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, rivets, vent,
                     NAVY, BROWN, V)


def _grp(fn, loc=(0, 0, 0), rz=0.0, s=1.0):
    """fn() 이 만든 물체들을 한 덩어리로 옮기고 Z 로 돌림 (물체 좌표 무늬는 그대로 따라감)."""
    before = {o.name for o in bpy.context.scene.objects}
    fn()
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4)
    for ob in bpy.context.scene.objects:
        if ob.name not in before:
            ob.matrix_world = M @ ob.matrix_world


def _ngon(n, r, ph=0.0, sx=1.0, sy=1.0):
    return [(math.cos(ph + 2 * math.pi * i / n) * r * sx, math.sin(ph + 2 * math.pi * i / n) * r * sy)
            for i in range(n)]


# ===================================================================== 함정
def arm_tr_mines():
    # 군용 대전차 지뢰 두 판 (네모, 카키 + 올리브): 눌림판 · 신관 · 노란 띠 · 손잡이
    def mine(base, base_l, plate, plate_l):
        body = toon('mb_' + base, base, light=base_l, hatch=0.35, panel=('z', 0.5, 0.02, 0.02))
        top = toon('mt_' + plate, plate, light=plate_l)
        dark = toon('dark', '#3c3f36', light='#666a5c')
        brass = toon('brass', '#cf9f45', spec=0.8, light='#f0cb78')
        yel = toon('yel', '#e7b43a', light='#f6d474')
        slot = toon('slot', '#20221d', hl=False)
        rv = toon('rivet', '#d6d0b0', spec=0.5)

        def f():
            box((1.0, 1.0, 0.24), (0, 0, 0.12), mat=body, bevel=0.07, taper=(0.9, 0.9))
            box((0.7, 0.7, 0.08), (0, 0, 0.27), mat=top, bevel=0.03)
            for x in (-0.18, 0.18):
                box((0.04, 0.6, 0.012), (x, 0, 0.311), mat=dark, bevel=0, outline=False)
            box((0.7, 0.1, 0.012), (0, -0.28, 0.312), mat=yel, bevel=0, outline=False)
            cyl(0.21, 0.07, (0, 0, 0.34), mat=dark, n=12)
            cyl(0.14, 0.06, (0, 0, 0.39), mat=brass, n=12)
            box((0.18, 0.04, 0.02), (0, 0, 0.42), mat=slot, bevel=0, outline=False)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cyl(0.03, 0.02, (sx * 0.28, sy * 0.28, 0.315), mat=rv, n=6, smooth=False, outline=False)
            # 손잡이 (옆 고리)
            for y in (-0.14, 0.14):
                box((0.1, 0.05, 0.06), (0.5, y, 0.14), mat=dark, bevel=0.01)
            box((0.06, 0.34, 0.06), (0.56, 0, 0.14), mat=dark, bevel=0.012)
        return f
    _grp(mine('#a59a5c', '#d2c788', '#8f8550', '#bdb37a'), (-0.42, 0.32, 0), rz=14)
    _grp(mine('#68743d', '#98a462', '#5a6534', '#86925a'), (0.46, -0.34, 0.02), rz=-20)


def arm_tr_spikes():
    # 쇠틀 두른 나무 판 + 3x3 강철 가시 (위에서 높이)
    wood = toon('wood', '#8a5d38', light='#b8844f', hatch=0.6, grain=0.8, outline=BROWN, panel=('y', 0.48, 0.022, 0.0))
    iron = toon('iron', '#5b5f63', light='#8d9296', spec=0.4, hatch=0.4, outline=BROWN)
    steel = toon('steel', '#b2b9c0', spec=0.9, light='#e6ebef', outline=BROWN)
    rv = toon('rivet', '#d8c79a', spec=0.6)
    box((1.92, 1.92, 0.16), (0, 0, 0.08), mat=wood, bevel=0.03)
    # 쇠 모서리 (ㄱ 자)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.42, 0.12, 0.05), (sx * 0.77, sy * 0.92, 0.17), mat=iron, bevel=0.012)
            box((0.12, 0.42, 0.05), (sx * 0.92, sy * 0.77, 0.17), mat=iron, bevel=0.012)
            cyl(0.03, 0.02, (sx * 0.9, sy * 0.9, 0.2), mat=rv, n=6, smooth=False, outline=False)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            x, y = i * 0.58, j * 0.58
            cyl(0.2, 0.05, (x, y, 0.185), mat=iron, n=8, smooth=False)
            cyl(0.17, 0.62, (x, y, 0.52), r2=0.0, mat=steel, n=4, smooth=False)


# ===================================================================== 회전체
def arm_sp_boomerang():
    # 나무 V 부메랑 (두툼하게), 끝에 붉은 · 크림 띠
    wood = toon('wood', '#b47a43', light='#dca86c', hatch=0.6, grain=0.85, outline=BROWN)
    red = toon('red', '#b6462f', light='#d86e4f', outline=BROWN)
    cream = toon('cream', '#eadcb6', light='#fff6dc', outline=BROWN)
    pts = [(-1.0, -0.74), (-1.18, -0.66), (-1.24, -0.5), (-1.17, -0.35), (-0.14, 0.64), (0.0, 0.7), (0.14, 0.64),
           (1.17, -0.35), (1.24, -0.5), (1.18, -0.66), (1.0, -0.74), (0.86, -0.7), (0.0, 0.12), (-0.86, -0.7)]
    prism(pts, 0.16, wood, plane='XY', y=0.08, bevel=0.045)
    # 띠: 팔 방향으로 돌린 얇은 판 (윗면 위)
    for s in (-1, 1):
        ang = math.degrees(math.atan2(1.0, 1.1)) * s   # 팔 기울기
        for t, m, w in ((0.66, red, 0.16), (0.8, cream, 0.07), (0.44, cream, 0.07)):
            c = V(-1.05 * s, -0.55, 0) .lerp(V(0, 0.42, 0), 1 - t)
            box((w, 0.36, 0.02), (c.x, c.y, 0.165), rot=(0, 0, ang), mat=m, bevel=0, outline=False)
    cyl(0.1, 0.02, (0, 0.42, 0.165), mat=red, n=10, outline=False)


def arm_sp_disc():
    # 무거운 톱날 원반: 밝은 강철 이빨 테 + 짙은 몸 + 놋쇠 축
    steel = toon('steel', '#b3bac1', spec=0.9, light='#e8edf1')
    body = toon('body', '#4d535c', light='#7b838e', spec=0.5, panel=('x', 0.5, 0.02, 0.25))
    brass = toon('brass', '#d2a24a', spec=0.85, light='#f2cf7c')
    dark = toon('dark', '#2c3037', light='#4f5560')
    hole = toon('hole', '#15171c', hl=False)
    red = toon('red', '#b4432e', light='#d76b4c')
    n, Rt, Rr = 12, 1.0, 0.8
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = 2 * math.pi / n
        for r, k in ((Rr, 0.0), (Rr + 0.04, 0.3), (Rt, 0.72), (Rt - 0.05, 0.8)):
            pts.append((math.cos(a + k * s) * r, math.sin(a + k * s) * r))
    prism(pts, 0.12, steel, plane='XY', y=0.06, bevel=0.02)
    cyl(0.8, 0.16, (0, 0, 0.08), mat=body, n=24)
    cyl(0.62, 0.02, (0, 0, 0.165), mat=red, n=24, outline=False)
    cyl(0.56, 0.022, (0, 0, 0.167), mat=body, n=24, outline=False)
    # 둥근 구멍 셋
    for k in range(3):
        a = math.radians(90 + 120 * k)
        cyl(0.11, 0.02, (math.cos(a) * 0.46, math.sin(a) * 0.46, 0.172), mat=hole, n=10, outline=False)
    cyl(0.3, 0.14, (0, 0, 0.22), mat=brass, n=12)
    cyl(0.2, 0.06, (0, 0, 0.3), mat=dark, n=6, smooth=False)
    cyl(0.08, 0.04, (0, 0, 0.335), mat=hole, n=8, outline=False)


# ===================================================================== 장판
def arm_f_lava():
    # 금 간 바위 웅덩이 + 주황 용암, 떠 있는 검은 껍질 · 뜨거운 노란 가운데
    rockm = toon('rock', '#5e524c', shadow='#241d1c', light='#9a8a7e', hatch=0.5, panel=('z', 0.14, 0.02, 0.03))
    rock2 = toon('rock2', '#463c38', shadow='#1c1716', light='#776860', hatch=0.5)
    crust = toon('crust', '#3a2f2c', shadow='#1a1312', light='#5e4d46')
    lava = glow('lava', '#f2771f')
    hot = glow('hot', '#ffc246', core='#ffe9a0')
    lava2 = glow('lava2', '#ff9a2a')
    loft([((0, 0, z), r * 1.0, r * 0.86) for z, r in ((0.0, 1.0), (0.18, 1.08), (0.34, 1.02), (0.4, 0.84))],
         rockm, n=12, axis='Z', jitter=0.07, seed=4)
    loft([((0, 0, 0.41), 0.86, 0.73), ((0, 0, 0.43), 0.86, 0.73)], lava, n=16, axis='Z', outline=False)
    # 뜨거운 가운데 · 껍질 판
    loft([((0.05, 0.02, 0.43), 0.42, 0.34), ((0.05, 0.02, 0.45), 0.36, 0.28)], hot, n=12, axis='Z',
         outline=False, jitter=0.12, seed=2)
    for p, s, seed in (((-0.48, 0.18, 0.46), (0.36, 0.26, 0.06), 1), ((0.52, -0.2, 0.46), (0.3, 0.24, 0.06), 2),
                       ((0.18, 0.5, 0.46), (0.26, 0.18, 0.05), 3)):
        chunk(p, s, crust, top=(0.8, 0.8), jitter=0.03, seed=seed, rot=(0, 0, seed * 37))
    cyl(0.07, 0.06, (-0.12, -0.3, 0.47), mat=hot, n=8, outline=False)
    cyl(0.045, 0.05, (0.24, 0.16, 0.47), mat=hot, n=8, outline=False)
    # 테두리 바위
    for k, (ang, s, rr, zz) in enumerate(((-105, 0.34, 1.02, 0.4), (-72, 0.2, 1.06, 0.34), (-38, 0.3, 1.0, 0.38),
                                          (10, 0.18, 1.04, 0.36), (48, 0.36, 1.0, 0.42), (100, 0.22, 1.02, 0.36),
                                          (140, 0.32, 1.0, 0.4), (185, 0.2, 1.05, 0.35), (215, 0.3, 1.0, 0.4),
                                          (250, 0.16, 1.04, 0.36))):
        a = math.radians(ang)
        chunk((math.cos(a) * rr, math.sin(a) * 0.86 * rr, zz), (s * 1.4, s * 1.1, s * 0.9),
              rock2 if k % 2 else rockm, top=(0.7, 0.75), jitter=s * 0.22, seed=k + 3, rot=(0, 0, ang + k * 9))
    # 바깥 금 (빛)
    for ang in (-115, -70, -25):
        a = math.radians(ang)
        p0 = V(math.cos(a) * 1.02, math.sin(a) * 0.9, 0.3)
        p1 = V(math.cos(a + 0.12) * 1.1, math.sin(a + 0.12) * 0.96, 0.12)
        p2 = V(math.cos(a + 0.02) * 1.06, math.sin(a + 0.02) * 0.92, 0.02)
        limb(p0, p1, 0.04, 0.03, lava2, n=4, outline=False)
        limb(p1, p2, 0.03, 0.02, lava2, n=4, outline=False)


def arm_f_holy():
    # 성역: 두 단 청회색 돌 제단 + 금 룬 고리 · 부드러운 금빛 판, 위에 떠 있는 큰 금 별 + 금 고리
    stone = toon('stone', '#8f949f', shadow='#40445a', light='#bfc3cb', hatch=0.4, panel=('z', 0.16, 0.018, 0.02))
    stone2 = toon('stone2', '#74798a', shadow='#33364a', light='#a2a6b2', hatch=0.4)
    gold = toon('gold', '#d6a440', spec=0.9, light='#f6d27a')
    gold2 = toon('gold2', '#f0cf78', spec=0.6, light='#fff0c0')
    light = glow('light', '#ffe39a')
    soft = glow('soft', '#e9c873')
    cyl(1.0, 0.2, (0, 0, 0.1), mat=stone2, n=12, smooth=False, bevel=0.02)
    cyl(0.8, 0.16, (0, 0, 0.28), mat=stone, n=12, smooth=False, bevel=0.02)
    torus(0.64, 0.04, (0, 0, 0.365), mat=gold, n=24, m=4, outline=False)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        box((0.12, 0.06, 0.02), (math.cos(a) * 0.64, math.sin(a) * 0.64, 0.37), rot=(0, 0, 22.5 + 45 * k + 90),
            mat=gold, bevel=0, outline=False)
    cyl(0.46, 0.02, (0, 0, 0.37), mat=soft, n=16, outline=False)
    cyl(0.3, 0.025, (0, 0, 0.38), mat=light, n=16, outline=False)
    # 모서리 돌기둥 넷 (금 머리)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        p = (math.cos(a) * 0.86, math.sin(a) * 0.86)
        box((0.2, 0.2, 0.44), (p[0], p[1], 0.4), rot=(0, 0, 45 + 90 * k), mat=stone, bevel=0.02, taper=(0.75, 0.75))
        box((0.12, 0.12, 0.08), (p[0], p[1], 0.65), rot=(0, 0, 45 + 90 * k), mat=gold, bevel=0.01, taper=(0.4, 0.4))
    # 금 별 (여덟 끝, 카메라를 향해 섬) + 금 고리
    def star(R1, R2, R3, zc, y, d, m):
        pts = []
        for i in range(16):
            a = math.pi / 2 + 2 * math.pi * i / 16
            r = R1 if i % 4 == 0 else (R2 if i % 4 == 2 else R3)
            pts.append((math.cos(a) * r, zc + math.sin(a) * r))
        slab(pts, d, m, y=y, inset=0.3)
    cyl(0.5, 0.03, (0, 0.1, 1.12), axis='Y', mat=soft, n=16, smooth=False)
    torus(0.5, 0.03, (0, 0.08, 1.12), rot=(90, 0, 0), mat=gold, n=24, m=4, outline=False)
    star(0.56, 0.36, 0.22, 1.12, 0.0, 0.16, gold)
    star(0.3, 0.2, 0.12, 1.12, -0.07, 0.06, gold2)
    cyl(0.08, 0.04, (0, -0.1, 1.12), axis='Y', mat=light, n=8, smooth=False, outline=False)


# ===================================================================== 투척
def _grenade(body_m, steel, brass, dark):
    def f():
        loft([((-0.52, 0, 0), 0.16, 0.16), ((-0.44, 0, 0), 0.3, 0.3), ((-0.22, 0, 0), 0.4, 0.4),
              ((0.12, 0, 0), 0.4, 0.4), ((0.36, 0, 0), 0.32, 0.32), ((0.48, 0, 0), 0.2, 0.2)], body_m, n=8)
        cyl(0.13, 0.12, (0.54, 0, 0), axis='X', mat=dark, n=8)
        box((0.22, 0.26, 0.24), (0.7, 0, 0.0), mat=steel, bevel=0.025)
        # 손잡이 (몸 위로 뻗은 숟가락)
        prism([(0.8, 0.1), (0.8, 0.2), (0.4, 0.4), (0.0, 0.46), (-0.08, 0.4), (0.38, 0.32)], 0.14, steel,
              bevel=0.012)
        # 안전핀 고리 (눕힌 큰 고리)
        cyl(0.03, 0.18, (0.7, -0.17, 0.0), axis='Y', mat=brass, n=6)
        torus(0.13, 0.035, (0.72, -0.36, 0.0), rot=(0, 0, 0), mat=brass, n=12, m=5)
    return f


def arm_th_volley():
    # 쌍 수류탄: 짙은 초록 파인애플 둘, 강철 신관 · 놋쇠 핀 고리
    body = toon('gren', '#5c6d3a', shadow='#232c16', light='#8c9c5c', panel=('xz', 0.16, 0.024, 0.08))
    steel = toon('steel', '#8f969c', spec=0.8, light='#c8ced3')
    brass = toon('brass', '#d6a647', spec=0.9, light='#f4d07c')
    dark = toon('dark', '#3a3d37', light='#64685d')
    _grp(_grenade(body, steel, brass, dark), (-0.05, 0.42, 0.4), rz=18)
    _grp(_grenade(body, steel, brass, dark), (0.12, -0.42, 0.4), rz=-14)


def _ball(c, r, mat, n=8, **kw):
    """깎은 공 (자탄)."""
    secs = []
    for k in range(5):
        t = -math.pi / 2 + math.pi * (k + 0.5) / 5
        secs.append(((c[0], c[1], c[2] + math.sin(t) * r), math.cos(t) * r, math.cos(t) * r))
    return loft(secs, mat, n=n, axis='Z', **kw)


def arm_th_pinata():
    # 집속 수류탄: 짙은 통 (색 띠 셋 = 피냐타) + 둘레에 끈으로 묶은 알록달록 공 자탄 여섯, 위 신관 · 핀 고리
    can = toon('can', '#565c55', light='#868d84', spec=0.4)
    dark = toon('dark', '#33363a', light='#5b6066')
    steel = toon('steel', '#8f969c', spec=0.8, light='#c8ced3')
    brass = toon('brass', '#d6a647', spec=0.9, light='#f4d07c')
    strap = toon('strap', '#6a4b33', light='#94704c')
    pink = toon('pink', '#cf5f78', light='#ea8ea0')
    yel = toon('yel', '#e2b640', light='#f4d67a')
    teal = toon('teal', '#3f9a8e', light='#6cc2b4')
    cyl(0.46, 0.62, (0, 0, 0.31), mat=can, n=12)
    # 위 뚜껑: 색 단 셋 (바깥 분홍 · 노랑 · 안 청록)
    for z, r0, r1, m in ((0.66, 0.46, 0.38, pink), (0.74, 0.38, 0.29, yel), (0.82, 0.29, 0.2, teal)):
        cyl(r0, 0.08, (0, 0, z), r2=r1, mat=m, n=12, smooth=False)
    cyl(0.14, 0.1, (0, 0, 0.9), mat=dark, n=8)
    cyl(0.12, 0.12, (0, 0, 1.0), mat=brass, n=8)
    box((0.3, 0.08, 0.06), (0.12, 0, 1.06), mat=steel, bevel=0.01)
    torus(0.13, 0.04, (0.34, -0.12, 1.04), mat=brass, n=12, m=5)
    cols = (pink, yel, teal, pink, yel, teal)
    for k in range(6):
        a = math.radians(-60 + 60 * k + 30)
        c = (math.cos(a) * 0.66, math.sin(a) * 0.66, 0.28)
        _ball(c, 0.27, cols[k])
        cyl(0.06, 0.06, (c[0], c[1], c[2] + 0.25), mat=dark, n=6, smooth=False)
    torus(0.8, 0.045, (0, 0, 0.28), mat=strap, n=24, m=4, sq=1.0)


WEAPONS = {
    'arm_tr_mines': (arm_tr_mines, (58, 18), NAVY),
    'arm_tr_spikes': (arm_tr_spikes, (55, 22), BROWN),
    'arm_sp_boomerang': (arm_sp_boomerang, (68, 0), BROWN),
    'arm_sp_disc': (arm_sp_disc, (62, 10), NAVY),
    'arm_f_lava': (arm_f_lava, (48, 18), NAVY),
    'arm_f_holy': (arm_f_holy, (32, 16), NAVY),
    'arm_th_volley': (arm_th_volley, (60, 14), NAVY),
    'arm_th_pinata': (arm_th_pinata, (54, 18), NAVY),
}
