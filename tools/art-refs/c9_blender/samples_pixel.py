"""`pixel` 샘플 모델. c10: 박쥐 떼 (새로) · 까마귀. 모기는 weapons_b 그대로.
c11: 권총 · 늑대 · 드래곤 (픽셀 그림용으로 새로: 30~40px 에서 실루엣이 읽히게 굵고 또렷한 덩어리).
재질 색은 style_pixel_post 의 사다리(팔레트) 색을 그대로 써서 줄일 때 색이 안 흔들린다."""
import math
from rig import toon, glow, slab, limb, chunk, loft, prism, NAVY
from weapons_b import _ball
from rig import box, cyl, hull, torus
from style_pixel_post import GUN, WOLF, DRAGON


def _rot(p, c, deg):
    a = math.radians(deg)
    x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - z * math.sin(a), c[1] + x * math.sin(a) + z * math.cos(a))


def arm_sw_bats():
    # 박쥐: 날개를 V 로 치켜든 정면, 손가락 뼈 사이 밝은 막 · 물결진 뒷자락, 뾰족한 귀 · 송곳니, 가는 호박색 눈
    fur = toon('fur', '#4e3836', shadow='#201618', light='#7e5a4a')
    chest = toon('chest', '#7a5a46', light='#a88466')
    memb = toon('memb', '#7a5048', shadow='#3a2426', light='#a87060')
    bone = toon('bone', '#2a1e22', light='#4a3636')
    ear = toon('ear', '#5a3c3a', light='#8a6052')
    fang = toon('fang', '#e6ddcc', hl=False)
    eye = glow('eye', '#d9a64a')
    for sx in (-1, 1):
        sh = (sx * 0.14, 0.62)
        up = sx * 30         # 날개 치켜듦
        R = lambda p: _rot(p, sh, up)
        wr = R((sx * 0.6, 0.98))
        f0 = R((sx * 0.98, 1.12))
        tips = [R(p) for p in ((sx * 1.32, 1.08), (sx * 1.38, 0.66), (sx * 1.2, 0.3), (sx * 0.86, 0.12))]
        pts = [sh, wr, f0, tips[0]]
        for k in range(3):
            a, b = tips[k], tips[k + 1]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            cx = R(_rot(mid, sh, -up))
            cx = _rot((cx[0] - sx * 0.0, cx[1]), sh, 0)
            m0 = _rot(mid, sh, -up)
            pts.append(R((m0[0] - sx * 0.2, m0[1] - 0.02)))
            pts.append(b)
        pts += [R((sx * 0.5, 0.24)), (sx * 0.14, 0.34)]
        if sx < 0:
            pts = pts[::-1]
        slab(pts, 0.03, memb, y=0.02, inset=0.04)
        limb((sh[0], -0.02, sh[1]), (wr[0], -0.02, wr[1]), 0.075, 0.06, bone, n=5)
        limb((wr[0], -0.02, wr[1]), (f0[0], -0.02, f0[1]), 0.04, 0.03, bone, n=4)
        for t in tips:
            limb((wr[0], -0.02, wr[1]), (t[0], -0.02, t[1]), 0.06, 0.035, bone, n=4)
        thumb = R((sx * 0.62, 1.12))
        limb((wr[0], -0.03, wr[1]), (thumb[0], -0.03, thumb[1]), 0.035, 0.012, bone, n=4)
        # 귀 (뾰족, 바깥으로)
        prism([(sx * 0.04, 1.0), (sx * 0.22, 0.97), (sx * 0.24, 1.34)], 0.05, ear, y=-0.01)
        limb((sx * 0.08, -0.02, 0.22), (sx * 0.13, -0.02, 0.02), 0.04, 0.022, bone, n=4)
    loft([((0, 0, 0.14), 0.08, 0.06), ((0, 0, 0.3), 0.16, 0.13), ((0, 0, 0.56), 0.18, 0.15),
          ((0, 0, 0.78), 0.14, 0.13)], fur, n=8, axis='Z')
    chunk((0, -0.09, 0.48), (0.2, 0.08, 0.3), chest, top=(0.8, 1.0), bot=(0.6, 1.0))
    chunk((0, -0.02, 0.92), (0.32, 0.26, 0.26), fur, top=(0.95, 0.85), bot=(0.7, 0.8))
    chunk((0, -0.12, 0.86), (0.15, 0.12, 0.12), chest, top=(0.9, 1), bot=(0.7, 1))
    for sx in (-1, 1):
        chunk((sx * 0.115, -0.2, 0.95), (0.08, 0.04, 0.06), eye, rot=(0, sx * 20, 0), outline=False)
        prism([(sx * 0.03, 0.81), (sx * 0.06, 0.81), (sx * 0.045, 0.72)], 0.02, fang, y=-0.19, outline=False)


def arm_sw_sparrows():
    # 까마귀 (픽셀판): 위에서 본 날개 편 모습, 오른쪽으로 날아감. 손가락처럼 갈라진 첫째깃 넷 · 부채 꼬리 ·
    # 굵은 회색 부리 · 작은 흰 눈빛. 깃 낱장 대신 큰 판으로 (30px 에서 실루엣이 또렷하게)
    plum = toon('plum', '#323a5c', shadow='#1c2036', light='#56658f')
    wingm = toon('wingm', '#3a4468', shadow='#20253c', light='#62739e')
    cov = toon('cov', '#2a3150', shadow='#171a2a', light='#4a5880')
    beak = toon('beak', '#7d8294', shadow='#363a48', light='#b8bccb')
    eye = glow('eye', '#e8e0c8')
    for sz in (1, -1):
        w = [(0.16, 0.08), (0.14, 0.4), (0.08, 0.68), (0.04, 1.12), (-0.06, 1.12), (-0.1, 0.84),
             (-0.16, 1.14), (-0.27, 1.12), (-0.26, 0.82), (-0.36, 1.06), (-0.46, 1.0), (-0.4, 0.76),
             (-0.54, 0.92), (-0.62, 0.82), (-0.5, 0.56), (-0.4, 0.3), (-0.32, 0.08)]
        pts = [(x, z * sz) for x, z in w]
        if sz < 0:
            pts = pts[::-1]
        slab(pts, 0.06, wingm, y=0.02, inset=0.12)
        c = [(0.16, 0.08), (0.12, 0.38), (0.0, 0.6), (-0.2, 0.5), (-0.28, 0.08)]
        pts = [(x, z * sz) for x, z in c]
        if sz < 0:
            pts = pts[::-1]
        slab(pts, 0.06, cov, y=-0.02, inset=0.2)
    # 부채 꼬리
    slab([(-0.36, 0.1), (-0.8, 0.22), (-0.88, 0.1), (-0.9, -0.1), (-0.8, -0.22), (-0.36, -0.1)], 0.06, wingm,
         y=0.0, inset=0.15)
    # 몸 (X 로 긴 타원) · 머리 · 부리
    loft([((-0.46, 0, 0), 0.06, 0.08), ((-0.3, 0, 0), 0.12, 0.15), ((0.0, 0, 0), 0.15, 0.18),
          ((0.28, 0, 0), 0.12, 0.14), ((0.4, 0, 0), 0.09, 0.1)], plum, n=8)
    chunk((0.48, 0, 0), (0.22, 0.2, 0.2), plum, top=(0.85, 0.85), bot=(0.85, 0.85))
    slab([(0.56, 0.08), (0.76, 0.06), (0.92, 0.0), (0.76, -0.05), (0.56, -0.07)], 0.1, beak, y=-0.02, inset=0.3)
    chunk((0.52, -0.12, 0.05), (0.04, 0.02, 0.035), eye, outline=False)


# ===================================================================== c11: 권총 · 늑대 · 드래곤
def M(name, ramp, k=2, spec=0.0, hl=False):
    """사다리 ramp 의 k-1 / k / k+1 단을 그늘 / 바탕 / 밝음으로 (색이 팔레트에 딱 맞게)."""
    return toon(name, ramp[k], shadow=ramp[k - 1], light=ramp[min(k + 1, len(ramp) - 1)], spec=spec, hl=hl)


def tube(pts, radii, mat, n=8):
    """점 줄을 따라 굵기가 줄어드는 관 (마디마다 공으로 이음)."""
    for i in range(len(pts) - 1):
        limb(pts[i], pts[i + 1], radii[i], radii[i + 1], mat, n=n)
    for p, r in zip(pts[1:-1], radii[1:-1]):
        _ball(p, r, mat, n=n, rings=4)


def horn(p0, p1, r0, mat, bend=(0, 0, 0), segs=4, n=6):
    """휜 뿔 · 가시 (끝으로 가늘어짐). bend = 가운데를 미는 양."""
    pts, rs = [], []
    for i in range(segs + 1):
        t = i / segs
        b = 4 * t * (1 - t)
        pts.append(tuple(p0[j] + (p1[j] - p0[j]) * t + bend[j] * b for j in range(3)))
        rs.append(r0 * (1 - t) + 0.006 * t)
    for i in range(segs):
        limb(pts[i], pts[i + 1], rs[i], rs[i + 1], mat, n=n)


def arm_pistol():
    # 굵은 리볼버 (던전 총 아이템처럼): 어두운 푸른 쇠 틀 · 밝은 실린더 (홈 둘) · 굵은 각진 총열 + 윗면 빛줄 ·
    # 뒤로 솟은 공이치기 · 뒤로 굽은 붉은 나무 손잡이 · 놋쇠 총구 고리 · 밑마개
    G = GUN['steel']
    st = M('px_steel', G, 2)
    st_d = toon('px_steel_d', G[2], shadow=G[1], light=G[2], hl=False)
    cy_m = M('px_cyl', G, 3)
    shine = toon('px_shine', G[5], shadow=G[4], light=G[5], hl=False)
    hole = toon('px_hole', G[1], shadow=G[1], light=G[1], hl=False)
    wood = M('px_wood', GUN['wood'], 3)
    brass = M('px_brass', GUN['brass'], 3)
    # 틀
    prism([(-0.42, 0.44), (0.38, 0.44), (0.44, 0.36), (0.44, -0.02), (0.14, -0.08), (-0.16, -0.08),
           (-0.36, -0.02), (-0.5, 0.2), (-0.5, 0.38)], 0.24, st, bevel=0.03)
    # 총열 (각진 굵은 몸) · 윗줄 · 아래 덮개 · 가늠쇠 · 빛줄
    box((1.0, 0.18, 0.24), (0.92, 0, 0.3), mat=st, bevel=0.03)
    box((1.02, 0.1, 0.07), (0.9, 0, 0.45), mat=st_d, bevel=0.01)
    box((0.84, 0.14, 0.14), (0.84, 0, 0.12), mat=st_d, bevel=0.02)
    box((0.86, 0.02, 0.05), (0.9, -0.1, 0.36), mat=shine, bevel=0, outline=False)
    prism([(1.26, 0.47), (1.38, 0.47), (1.38, 0.6), (1.32, 0.6)], 0.06, st_d, bevel=0.005)
    box((0.1, 0.22, 0.3), (1.42, 0, 0.3), mat=brass, bevel=0.015)
    # 실린더 (크고 밝은 쇠, 홈 둘)
    cyl(0.2, 0.54, (0.08, 0, 0.2), axis='X', mat=st_d, n=12)
    cyl(0.3, 0.42, (0.08, 0, 0.2), axis='X', mat=cy_m, n=12)
    for dz in (0.12, -0.06):
        box((0.32, 0.02, 0.06), (0.08, -0.3 + abs(dz) * 0.3, 0.2 + dz), mat=hole, bevel=0, outline=False)
    # 공이치기 (뒤로 솟은 큰 박차) · 방아쇠울 · 방아쇠
    prism([(-0.36, 0.36), (-0.22, 0.46), (-0.38, 0.72), (-0.68, 0.74), (-0.56, 0.6), (-0.48, 0.46)], 0.12, st_d,
          bevel=0.01)
    torus(0.14, 0.04, (-0.04, 0, -0.18), rot=(90, 0, 0), mat=st_d, sq=1.15)
    prism([(-0.04, -0.06), (0.04, -0.06), (-0.04, -0.26), (-0.1, -0.22)], 0.06, st_d, bevel=0)
    # 손잡이 (뒤 아래로 굽음) · 놋쇠 밑마개 · 놋쇠 메달
    slab([(-0.14, 0.04), (-0.48, 0.2), (-0.68, 0.02), (-0.8, -0.48), (-0.76, -0.66), (-0.46, -0.72),
          (-0.36, -0.54), (-0.22, -0.2)], 0.34, wood, inset=0.18)
    # 손잡이 판 (어두운 결, 둘레는 밝은 나무가 남음)
    wood_d = toon('px_wood_d', GUN['wood'][2], shadow=GUN['wood'][1], light=GUN['wood'][2], hl=False)
    prism([(-0.3, -0.04), (-0.5, 0.06), (-0.62, -0.06), (-0.7, -0.46), (-0.66, -0.58), (-0.5, -0.6),
           (-0.42, -0.48), (-0.32, -0.2)], 0.02, wood_d, y=-0.17, bevel=0, outline=False)
    box((0.36, 0.32, 0.12), (-0.62, 0, -0.7), rot=(0, -12, 0), mat=brass, bevel=0.02)
    cyl(0.07, 0.03, (-0.5, -0.19, -0.24), axis='Y', mat=brass, n=10, smooth=False)


def arm_su_wolf():
    # 늑대: 머리를 어깨보다 낮추고 다가오는 옆모습. 긴 주둥이 · 곧게 선 큰 귀 · 어깨 · 목에 곤두선 갈기 ·
    # 굵은 솔 꼬리 (처짐) · 깊은 가슴 · 굵은 다리와 발 · 먼 다리는 어둡게 · 드러낸 이빨 · 호박 눈 · 크림 목 갈기
    F = WOLF['fur']
    fur = M('px_fur', F, 3)
    fur_d = M('px_fur_d', F, 2)
    back = toon('px_back', F[2], shadow=F[1], light=F[3], hl=False)
    cream = M('px_cream', WOLF['cream'], 3)
    mouth = M('px_mouth', WOLF['mouth'], 2)
    nose = toon('px_nose', F[1], shadow=F[1], light=F[2], hl=False)
    eye = glow('px_weye', WOLF['eye'][1])
    # 먼 다리 (어둡게)
    tube([(0.24, 0.12, 0.7), (0.14, 0.12, 0.4), (0.18, 0.12, 0.12), (0.3, 0.12, 0.05)], [0.12, 0.08, 0.065, 0.065],
         fur_d, n=6)
    tube([(-0.42, 0.12, 0.76), (-0.22, 0.12, 0.46), (-0.42, 0.12, 0.2), (-0.32, 0.12, 0.05)],
         [0.16, 0.09, 0.065, 0.065], fur_d, n=6)
    # 꼬리 (굵은 솔, 처져서 뒤로), 끝은 어둡게
    slab([(-0.44, 1.0), (-0.68, 1.02), (-0.92, 0.94), (-1.12, 0.78), (-1.22, 0.58), (-1.2, 0.36), (-1.08, 0.34),
          (-1.0, 0.5), (-0.86, 0.66), (-0.66, 0.76), (-0.48, 0.8)], 0.28, fur, inset=0.3)
    slab([(-1.17, 0.62), (-1.23, 0.48), (-1.2, 0.33), (-1.06, 0.32), (-1.02, 0.48)], 0.3, back, inset=0.3)
    # 몸통 (가슴이 깊고 배가 올라붙음, 짧고 단단하게)
    loft([((-0.52, 0, 0.86), 0.15, 0.17), ((-0.32, 0, 0.86), 0.2, 0.22), ((-0.1, 0, 0.86), 0.18, 0.18),
          ((0.12, 0, 0.86), 0.22, 0.27), ((0.3, 0, 0.86), 0.24, 0.32), ((0.44, 0, 0.88), 0.21, 0.28)], fur, n=10)
    # 등 털 (어두운 안장) + 곤두선 갈기 (어깨 · 목 위 톱니)
    slab([(-0.5, 1.0), (-0.24, 1.04), (-0.04, 1.08), (0.04, 1.16), (0.12, 1.1), (0.2, 1.24), (0.28, 1.14),
          (0.36, 1.3), (0.44, 1.16), (0.54, 1.26), (0.62, 1.1), (0.66, 0.96), (0.3, 0.98), (-0.1, 0.94),
          (-0.5, 0.9)], 0.36, back, inset=0.22)
    # 목 (아래 앞으로, 굵게) · 목 갈기 (턱 밑으로 늘어진 크림 털)
    limb((0.4, 0, 0.92), (0.66, 0, 0.8), 0.27, 0.21, fur, n=8)
    slab([(0.4, 0.8), (0.6, 0.74), (0.78, 0.62), (0.7, 0.54), (0.64, 0.42), (0.56, 0.5), (0.48, 0.4),
          (0.4, 0.52)], 0.36, cream, inset=0.3, y=-0.02)
    # 머리: 이마 · 긴 주둥이 (끝으로 가늘게), 아래턱은 조금 벌림
    hx, hz, k = 0.7, 0.78, 1.45

    def P(x, y, z):
        return (hx + x * k, y * k, hz + z * k)

    def XZ(pts):
        return [(P(x, 0, z)[0], P(x, 0, z)[2]) for x, z in pts]

    hull([P(-0.08, s * 0.13, 0.1) for s in (-1, 1)] + [P(-0.1, s * 0.12, -0.08) for s in (-1, 1)] +
         [P(0.1, s * 0.13, 0.12) for s in (-1, 1)] + [P(0.12, s * 0.12, -0.1) for s in (-1, 1)] +
         [P(0.44, s * 0.06, 0.0) for s in (-1, 1)] + [P(0.46, s * 0.05, -0.07) for s in (-1, 1)], fur)
    hull([P(-0.02, s * 0.125, 0.03) for s in (-1, 1)] + [P(0.06, s * 0.125, -0.1) for s in (-1, 1)] +
         [P(-0.1, s * 0.115, -0.12) for s in (-1, 1)] + [P(-0.12, s * 0.11, 0.0) for s in (-1, 1)], cream)
    hull([P(0.06, s * 0.08, -0.1) for s in (-1, 1)] + [P(0.4, s * 0.04, -0.2) for s in (-1, 1)] +
         [P(0.4, s * 0.04, -0.12) for s in (-1, 1)] + [P(0.06, s * 0.08, -0.04) for s in (-1, 1)], mouth)
    limb(P(0.0, 0, -0.12), P(0.36, 0, -0.22), 0.07, 0.035, cream, n=6, sq=(1.4, 0.8))
    for x in (0.22, 0.36):
        prism(XZ([(x - 0.03, -0.07), (x + 0.02, -0.07), (x, -0.17)]), 0.05, cream, y=-0.08, bevel=0)
    cyl(0.06, 0.12, P(0.47, 0, -0.02), axis='Y', mat=nose, n=8)
    # 귀 (곧게, 크게, 뾰족하게)
    for y, m in ((0.09, fur_d), (-0.07, fur)):
        prism(XZ([(-0.12, 0.08), (0.06, 0.1), (-0.08, 0.42)]), 0.07, m, y=y, bevel=0.01)
    prism(XZ([(-0.08, 0.12), (0.02, 0.13), (-0.065, 0.32)]), 0.02, back, y=-0.11, bevel=0, outline=False)
    # 눈 (찡그린 눈, 빛남) + 눈썹 그늘
    prism(XZ([(0.09, 0.08), (0.23, 0.035), (0.21, -0.02), (0.09, 0.0)]), 0.03, eye, y=-0.15, bevel=0, outline=False)
    prism(XZ([(0.05, 0.12), (0.25, 0.07), (0.23, 0.035), (0.07, 0.075)]), 0.03, back, y=-0.16, bevel=0,
          outline=False)
    # 가까운 다리: 앞다리 앞으로 내딛음, 뒷다리 굵은 허벅지 + 뒤로 꺾인 발목
    tube([(0.36, -0.13, 0.76), (0.4, -0.14, 0.42), (0.46, -0.14, 0.14), (0.6, -0.14, 0.05)],
         [0.15, 0.09, 0.07, 0.07], fur, n=6)
    chunk((-0.34, -0.11, 0.74), (0.42, 0.12, 0.42), fur, top=(1.0, 1.0), bot=(0.6, 0.9))
    tube([(-0.3, -0.14, 0.64), (-0.12, -0.15, 0.44), (-0.34, -0.15, 0.2), (-0.22, -0.15, 0.05)],
         [0.15, 0.085, 0.065, 0.07], fur, n=6)


def wing(S, Wr, E, tips, R, y, bone, memb, rb=0.05):
    """막 날개: 어깨 S · 손목 Wr (팔꿈치 E 는 막 안), 손가락 끝 tips, 몸에 붙는 뿌리 R. 끝 사이는 안으로 파임."""
    pts = [S, Wr]
    for i, t in enumerate(tips):
        pts.append(t)
        nxt = tips[i + 1] if i + 1 < len(tips) else R
        mx, mz = (t[0] + nxt[0]) / 2, (t[1] + nxt[1]) / 2
        pts.append((mx + (Wr[0] - mx) * 0.36, mz + (Wr[1] - mz) * 0.36))
    pts.append(R)
    prism(pts[::-1], 0.03, memb, y=y, bevel=0)
    limb((S[0], y - 0.04, S[1]), (E[0], y - 0.04, E[1]), rb * 1.4, rb * 1.1, bone, n=6)
    limb((E[0], y - 0.04, E[1]), (Wr[0], y - 0.04, Wr[1]), rb * 1.1, rb, bone, n=6)
    for t in tips:
        limb((Wr[0], y - 0.03, Wr[1]), (t[0], y - 0.03, t[1]), rb * 0.6, 0.012, bone, n=5)
    # 손목 갈고리 (위로)
    horn((Wr[0], y - 0.04, Wr[1]), (Wr[0] + 0.12, y - 0.04, Wr[1] + 0.12), rb * 0.7, bone, segs=2)


def arm_dragon():
    # 서양 드래곤 (어른, 위협): 뒷발로 일어서 포효. 날개 둘을 높이 펼침 (손가락 뼈 · 파인 막),
    # 뒤로 휜 긴 뿔 둘, S 자 목 (목 앞 판), 등과 꼬리 가시, 꼬리 끝 창날, 굵은 허벅지 · 발톱. 입 안에 불빛
    D = DRAGON['scale']
    sc = toon('px_scale', D[3], shadow=D[1], light=D[4], hl=False)
    sc_d = toon('px_scale_d', D[2], shadow=D[1], light=D[3], hl=False)
    mb = M('px_memb', DRAGON['memb'], 3)
    mb_d = M('px_memb_d', DRAGON['memb'], 2)
    bone = M('px_bone', DRAGON['bone'], 3)
    bone_d = M('px_bone_d', DRAGON['bone'], 2)
    belly = M('px_belly', DRAGON['bone'], 3)
    fire = glow('px_fire', DRAGON['fire'][1])
    eye = glow('px_deye', DRAGON['fire'][2])
    # 먼 날개 (뒤, 가까운 날개 위로 솟음)
    wing((0.2, 1.04), (0.34, 2.1), (0.08, 1.52), [(0.24, 2.5), (-0.1, 2.5), (-0.34, 2.26), (-0.4, 1.86)],
         (-0.04, 1.0), 0.24, sc_d, mb_d)
    # 먼 다리 · 먼 팔
    chunk((-0.18, 0.14, 0.5), (0.3, 0.14, 0.36), sc_d)
    tube([(-0.16, 0.16, 0.42), (0.02, 0.16, 0.26), (-0.14, 0.16, 0.1), (0.06, 0.16, 0.03)], [0.1, 0.07, 0.05, 0.04],
         sc_d, n=6)
    tube([(0.34, 0.12, 0.86), (0.46, 0.12, 0.66), (0.64, 0.12, 0.74)], [0.06, 0.045, 0.035], sc_d, n=6)
    # 꼬리 (땅을 쓸며 뒤로, 끝이 말려 올라감) + 창날 끝 + 가시
    tp = [(-0.42, 0, 0.5), (-0.72, 0, 0.32), (-1.02, 0, 0.18), (-1.32, 0, 0.16), (-1.54, 0, 0.28), (-1.64, 0, 0.48)]
    tube(tp, [0.15, 0.11, 0.085, 0.065, 0.05, 0.04], sc, n=8)
    e = tp[-1]
    slab([(e[0] - 0.02, e[2] - 0.04), (e[0] - 0.15, e[2] + 0.1), (e[0] - 0.02, e[2] + 0.32), (e[0] + 0.11, e[2] + 0.1)],
         0.06, sc_d, inset=0.25)
    for (x0, _, z0), (x1, _, z1) in zip(tp[:-1], tp[1:]):
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        horn((mx, 0, mz + 0.06), (mx - 0.06, 0, mz + 0.2), 0.035, sc_d, segs=2)
    # 몸통 (일어서 비스듬히)
    loft([((-0.56, 0, 0.52), 0.15, 0.16), ((-0.32, 0, 0.56), 0.21, 0.24), ((-0.06, 0, 0.66), 0.23, 0.27),
          ((0.18, 0, 0.8), 0.21, 0.25), ((0.34, 0, 0.94), 0.16, 0.19)], sc, n=10)
    # 목 (S 자, 앞으로 뻗음) + 목 앞 판 (뼈빛)
    npts = [(0.3, 0, 0.94), (0.5, 0, 1.12), (0.6, 0, 1.32), (0.74, 0, 1.46), (0.9, 0, 1.52)]
    tube(npts, [0.17, 0.14, 0.12, 0.105, 0.095], sc, n=8)
    tube([(0.3, -0.05, 0.8), (0.42, -0.04, 0.98), (0.6, -0.03, 1.12), (0.7, -0.03, 1.3), (0.8, -0.03, 1.42)],
         [0.13, 0.11, 0.095, 0.08, 0.065], belly, n=8)
    # 등 가시 (목 · 등)
    for (x, z), h in (((0.44, 1.22), 0.15), ((0.56, 1.44), 0.14), ((0.74, 1.58), 0.12), ((0.24, 1.06), 0.16),
                      ((0.0, 0.92), 0.16), ((-0.26, 0.8), 0.15)):
        horn((x, 0, z), (x - 0.15, 0, z + h), 0.05, bone_d, segs=2)
    # 머리: 각진 쐐기 (이마 혹 · 긴 위턱) + 크게 벌린 아래턱, 입 안 불빛
    hx, hz, k = 0.9, 1.54, 1.35

    def P(x, y, z):
        return (hx + x * k, y * k, hz + z * k)

    def S2(pts):
        return [P(x, s * y, z) for x, y, z in pts for s in ((-1, 1) if y else (1,))]

    def XZ(pts):
        return [(P(x, 0, z)[0], P(x, 0, z)[2]) for x, z in pts]

    hull(S2([(-0.06, 0.11, 0.1), (-0.08, 0.1, -0.08), (0.14, 0.11, 0.12), (0.16, 0.1, -0.06), (0.42, 0.06, 0.02),
             (0.44, 0.05, -0.06)]), sc)
    hull(S2([(0.1, 0.06, -0.06), (0.42, 0.04, -0.08), (0.36, 0.04, -0.22), (0.06, 0.06, -0.12)]), fire)
    hull(S2([(-0.04, 0.09, -0.06), (0.08, 0.08, -0.14), (0.36, 0.04, -0.3), (0.38, 0.03, -0.24),
             (0.06, 0.08, -0.04)]), sc_d)
    for x in (0.2, 0.32):
        prism(XZ([(x - 0.025, -0.06), (x + 0.025, -0.06), (x, -0.14)]), 0.04, bone, y=-0.08, bevel=0)
    # 눈 (이마 아래 빛나는 가는 눈) + 눈썹 혹
    prism(XZ([(0.1, 0.05), (0.2, 0.02), (0.18, -0.01), (0.1, 0.01)]), 0.03, eye, y=-0.15, bevel=0, outline=False)
    # 뿔: 뒤로 길게 휜 둘 + 뺨 가시
    horn(P(-0.02, -0.06, 0.08), P(-0.46, -0.06, 0.28), 0.065, bone, bend=(0.0, 0, 0.12), segs=5)
    horn(P(0.02, 0.07, 0.09), P(-0.34, 0.07, 0.38), 0.06, bone_d, bend=(0.0, 0, 0.08), segs=5)
    horn(P(-0.04, -0.08, -0.06), P(-0.26, -0.08, -0.12), 0.04, bone, segs=2)
    # 가까운 팔 (앞으로 내민 발톱)
    tube([(0.28, -0.16, 0.82), (0.4, -0.18, 0.62), (0.6, -0.18, 0.7)], [0.075, 0.055, 0.045], sc, n=6)
    for dz in (0.07, -0.02):
        horn((0.6, -0.18, 0.7), (0.72, -0.18, 0.7 + dz), 0.03, bone, segs=2)
    # 가까운 다리: 굵은 허벅지 · 뒤로 꺾인 발목 · 발톱
    chunk((-0.3, -0.16, 0.48), (0.4, 0.16, 0.44), sc, top=(1.0, 1.0), bot=(0.7, 0.9))
    tube([(-0.26, -0.2, 0.38), (-0.06, -0.22, 0.24), (-0.24, -0.22, 0.1), (-0.02, -0.22, 0.03)],
         [0.12, 0.08, 0.06, 0.05], sc, n=6)
    for dx in (0.1, 0.0):
        horn((-0.02, -0.22, 0.03), (0.1 + dx, -0.22, 0.0), 0.035, bone, segs=2)
    # 가까운 날개 (앞, 뒤 위로 크게)
    wing((0.04, 1.0), (-0.18, 2.0), (-0.38, 1.36), [(-0.5, 2.3), (-0.98, 2.02), (-1.26, 1.56), (-1.2, 1.02)],
         (-0.44, 0.8), -0.26, sc, mb)


WEAPONS = {
    'arm_sw_bats': (arm_sw_bats, (8, 0), NAVY),
    'arm_sw_sparrows': (arm_sw_sparrows, (10, 0), NAVY),
    'arm_pistol': (arm_pistol, (0, 0), NAVY),
    'arm_su_wolf': (arm_su_wolf, (0, 0), NAVY),
    'arm_dragon': (arm_dragon, (6, 16), NAVY),
}


# ===================================================================== c11 4차: 픽셀이 딱 맞는 무기 넷
# 카드 컷 (--set c11) 과 판 컷 (C11_CUT=board, --set c11board). 판 컷은 받침이 없으니 대상만 꽉 차게,
# 긴 변 픽셀 수를 줄여 (style_pixel_post.ART_BOARD) 28px 받침에서 그림 한 칸 = 화면 한 칸 쯤 되게.
import os
import bpy
from mathutils import Vector, Matrix
from style_pixel_post import UFO, ALIEN, JELLY, DUAL

BOARD = os.environ.get('C11_CUT') == 'board'


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _xf_new(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def _R(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def F(name, ramp, k):
    """한 단 그대로 (빛 받아도 안 바뀌는 평평한 색: 손으로 찍은 단)."""
    return toon(name, ramp[k], shadow=ramp[k], light=ramp[k], hl=False)


def dome(c, r, mat, sq=(1.0, 1.0, 1.0), n=16, rings=5):
    pts = []
    for k in range(rings + 1):
        t = math.pi / 2 * k / rings
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            pts.append((c[0] + math.cos(t) * math.cos(a) * r * sq[0], c[1] + math.cos(t) * math.sin(a) * r * sq[1],
                        c[2] + math.sin(t) * r * sq[2]))
    return hull(pts, mat, smooth=True)


def star(c, r_out, r_in, k, mat, y=0.0, rot=0.0, sq=(1.0, 1.0)):
    pts = []
    for i in range(2 * k):
        a = math.radians(rot) + math.pi * i / k
        r = r_out if i % 2 == 0 else r_in
        pts.append((c[0] + math.cos(a) * r * sq[0], c[1] + math.sin(a) * r * sq[1]))
    return prism(pts, 0.04, mat, y=y, bevel=0, outline=False)


# ------------------------------------------------------------------ 주문: 비행 접시 (끌어 올림)
def _imp(x, z, s, body, dark, eye):
    """끌려 올라가는 작은 적: 팔다리 허우적, 뿔 둘."""
    chunk((x, -0.5, z), (0.2 * s, 0.12 * s, 0.22 * s), body)
    chunk((x + 0.01 * s, -0.5, z + 0.18 * s), (0.17 * s, 0.12 * s, 0.14 * s), body)
    for sx in (-1, 1):
        limb((x + sx * 0.08 * s, -0.5, z + 0.06 * s), (x + sx * 0.2 * s, -0.5, z + 0.24 * s), 0.035 * s, 0.03 * s,
             body, n=4)
        limb((x + sx * 0.05 * s, -0.5, z - 0.1 * s), (x + sx * 0.14 * s, -0.5, z - 0.26 * s), 0.04 * s, 0.03 * s,
             dark, n=4)
        prism([(x + sx * 0.04 * s, z + 0.24 * s), (x + sx * 0.09 * s, z + 0.23 * s), (x + sx * 0.1 * s, z + 0.33 * s)],
              0.06, dark, y=-0.5, bevel=0)
    chunk((x + 0.04 * s, -0.57, z + 0.19 * s), (0.05 * s, 0.02, 0.03 * s), eye, outline=False)


def arm_ufo():
    # 고전 비행 접시: 납작한 쇠 접시 + 위 유리 돔 (안에 작은 그림자) · 테두리 등 (노랑/빨강 번갈아) ·
    # 아래 끌개 빛. 카드: 고리 진 빛기둥 안에서 작은 적이 허우적대며 끌려 올라감. 판: 접시 + 짧은 빛 꼬리
    S = UFO['hull']
    hull_lo = M('px_u_lo', S, 2)
    hull_hi = M('px_u_hi', S, 3)
    band = F('px_u_band', S, 4)
    dark = F('px_u_dk', S, 1)
    glass = M('px_u_glass', UFO['dome'], 3)
    pilot = F('px_u_pilot', UFO['dome'], 1)
    lamp_y = glow('px_u_lamp', UFO['lamp'][1])
    lamp_r = glow('px_u_lamp2', UFO['lamp2'][1])
    beam = F('px_u_beam', UFO['beam'], 2)
    beam_hi = F('px_u_beam2', UFO['beam'], 3)
    Z = 1.6
    # 아래 접시 (밑이 좁은 그릇) · 테 띠 · 위 덮개
    loft([((0, 0, Z - 0.26), 0.36, 0.36), ((0, 0, Z - 0.16), 0.86, 0.86), ((0, 0, Z - 0.05), 1.18, 1.18),
          ((0, 0, Z), 1.24, 1.24)], hull_lo, n=24, axis='Z', smooth=True)
    loft([((0, 0, Z), 1.24, 1.24), ((0, 0, Z + 0.07), 1.22, 1.22)], band, n=24, axis='Z', smooth=True)
    loft([((0, 0, Z + 0.07), 1.18, 1.18), ((0, 0, Z + 0.16), 0.92, 0.92), ((0, 0, Z + 0.24), 0.6, 0.6),
          ((0, 0, Z + 0.27), 0.5, 0.5)], hull_hi, n=24, axis='Z', smooth=True)
    cyl(0.52, 0.04, (0, 0, Z + 0.28), mat=dark, n=24)
    # 유리 돔 + 안에 조종사 그림자 (머리 · 어깨)
    dome((0, 0, Z + 0.28), 0.48, glass, sq=(1, 1, 0.95))
    chunk((0.02, -0.38, Z + 0.4), (0.22, 0.04, 0.12), pilot, outline=False)
    _ball((0.02, -0.38, Z + 0.55), 0.09, pilot, sq=(1, 0.3, 1.1))
    # 테두리 등 (앞쪽 반원만 보임)
    for i in range(9):
        a = math.pi + math.pi * (i + 0.5) / 9
        x, y = math.cos(a) * 1.2, math.sin(a) * 1.2
        _ball((x, y - 0.05, Z + 0.04), 0.085, lamp_y if i % 2 == 0 else lamp_r, n=8, rings=4, outline=False)
    # 밑 끌개 (빛 고리)
    cyl(0.28, 0.05, (0, 0, Z - 0.28), mat=beam_hi, n=16)
    if BOARD:
        # 판: 짧은 빛 꼬리 (고리 둘) 만, 접시가 원을 채우게
        cyl(0.52, 0.42, (0, 0, Z - 0.5), r2=0.28, mat=beam, n=20)
        torus(0.5, 0.045, (0, 0, Z - 0.66), mat=beam_hi, n=20, m=4)
        return
    # 빛기둥: 비어 보이는 고리 넷 + 양 옆 테 (안이 비쳐 보이게, 픽셀 그림식 빛)
    top, bot, rt, rb = Z - 0.3, 0.05, 0.3, 0.95
    for t in (0.22, 0.46, 0.7, 0.94):
        z = top + (bot - top) * t
        r = rt + (rb - rt) * t
        torus(r, 0.04, (0, 0, z), mat=beam_hi if t > 0.5 else beam, n=24, m=4)
    for sx in (-1, 1):
        limb((sx * rt, -0.3, top), (sx * rb, -0.3, bot), 0.035, 0.04, beam, n=4)
    # 빛 줄기 몇 가닥 (위로 끌림)
    for x0, z0, z1 in ((-0.34, 0.25, 0.75), (0.4, 0.4, 0.95), (0.06, 1.0, 1.25)):
        limb((x0, -0.32, z0), (x0 * 0.8, -0.32, z1), 0.022, 0.022, beam_hi, n=4)
    E = UFO['imp']
    _imp(-0.05, 0.6, 1.7, M('px_u_imp', E, 3), F('px_u_impd', E, 1), glow('px_u_impe', UFO['lamp'][1]))


# ------------------------------------------------------------------ 정령: 탐사 드론 (게 외계인)
ALIEN_CARD = [
    '..a.....a..',
    '...B...B...',
    '..LLLLLLL..',
    '.LLeLLLeLL.',
    'BBBBBBBBBBB',
    'B.BBBBBBB.B',
    'B.D.MMM.D.B',
    '...DDGDD...',
    '.....g.....',
    '.....h.....',
]


def arm_sl_alien():
    # 인베이더 게: 손으로 찍은 칸 그대로 (한 칸 = 상자 하나). 위는 밝고 아래는 어둡게 두 단, 눈은 빛,
    # 배 밑에 작은 레이저 구멍. 카드는 아래로 쏘는 레이저 두 칸 더
    A = ALIEN
    mats = {'B': F('px_a_b', A['body'], 3), 'L': F('px_a_l', A['body'], 4), 'D': F('px_a_d', A['body'], 2),
            'a': glow('px_a_ant', A['eye'][1]), 'e': glow('px_a_eye', A['eye'][1]),
            'M': F('px_a_m', A['metal'], 2), 'G': glow('px_a_g', A['laser'][2]),
            'g': glow('px_a_g2', A['laser'][1]), 'h': glow('px_a_g3', A['laser'][1])}
    rows = ALIEN_CARD[:8] if BOARD else ALIEN_CARD
    u = 0.1
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '.':
                continue
            box((u, 0.3, u), ((c - 5) * u, 0, -r * u), mat=mats[ch], bevel=0, outline=False)


# ------------------------------------------------------------------ 장판: 슬라임 (가두고 터짐)
def arm_f_jelly():
    # 큰 초록 슬라임 덩어리 (얼굴 없음): 아래로 퍼진 몸 · 흘러내린 자락, 안에 갇힌 적의 검은 그림자 (팔 버둥),
    # 왼쪽 위 굵은 반짝 줄 · 몸 안 공기 방울. 카드는 둘레에 떠오르는 방울 몇 개 더
    J = JELLY['jel']
    body = M('px_j_body', J, 3)
    lo = F('px_j_lo', J, 2)
    inner = F('px_j_in', JELLY['inner'], 1)
    inner_d = F('px_j_in2', JELLY['inner'], 1)
    jeye = glow('px_j_eye', JELLY['eye'][1])
    shine = glow('px_j_shine', JELLY['shine'][1])
    bub = F('px_j_bub', J, 5)
    bub2 = F('px_j_bub2', J, 4)
    loft([((0, 0, 0.0), 1.16, 0.7), ((0, 0, 0.1), 1.2, 0.74), ((0.02, 0, 0.36), 1.1, 0.72), ((0.04, 0, 0.7), 0.9, 0.62),
          ((0.06, 0, 1.0), 0.64, 0.5), ((0.1, 0, 1.2), 0.38, 0.34), ((0.16, 0, 1.32), 0.14, 0.14),
          ((0.2, 0, 1.36), 0.03, 0.03)], body, n=20, axis='Z', smooth=True, jitter=0.03, seed=3)
    # 흘러내린 자락 (아래 가장자리 혹)
    for x, z, r in ((-1.05, 0.08, 0.2), (0.98, 0.1, 0.22), (-0.55, 0.0, 0.2), (0.45, -0.02, 0.22)):
        _ball((x, -0.2, z), r, lo, sq=(1.3, 1.0, 0.7))
    # 갇힌 적 그림자 (몸 앞면 바로 안쪽에 붙인 판)
    Y = -0.66
    cx, cz = -0.04, 0.5
    prism([(cx - 0.2, cz - 0.24), (cx + 0.2, cz - 0.24), (cx + 0.24, cz + 0.12), (cx + 0.12, cz + 0.22),
           (cx - 0.14, cz + 0.22), (cx - 0.24, cz + 0.1)], 0.02, inner, y=Y, bevel=0, outline=False)
    _ball((cx + 0.02, Y + 0.01, cz + 0.36), 0.15, inner, sq=(1, 0.1, 1))
    for sx in (-1, 1):
        prism([(cx + sx * 0.06, cz + 0.44), (cx + sx * 0.12, cz + 0.42), (cx + sx * 0.2, cz + 0.6)], 0.02, inner_d,
              y=Y - 0.005, bevel=0, outline=False)
        limb((cx + sx * 0.2, Y, cz + 0.08), (cx + sx * 0.36, Y, cz + 0.3), 0.065, 0.055, inner, n=4)
        limb((cx + sx * 0.36, Y, cz + 0.3), (cx + sx * 0.38, Y, cz + 0.5), 0.055, 0.045, inner, n=4)
        box((0.06, 0.02, 0.05), (cx + 0.02 + sx * 0.06, Y - 0.02, cz + 0.36), mat=jeye, bevel=0, outline=False)
        limb((cx + sx * 0.1, Y, cz - 0.22), (cx + sx * 0.24, Y, cz - 0.44), 0.06, 0.05, inner_d, n=4)
    # 반짝 줄 (왼쪽 위 굽은 띠) + 점 반짝
    pts = []
    for i in range(7):
        a = math.radians(118 + i * 12)
        pts.append((0.06 + math.cos(a) * 0.86, 0.3 + math.sin(a) * 0.86))
    for i in range(6, -1, -1):
        a = math.radians(118 + i * 12)
        pts.append((0.06 + math.cos(a) * 0.74, 0.3 + math.sin(a) * 0.74))
    prism(pts, 0.02, shine, y=-0.8, bevel=0, outline=False)
    box((0.1, 0.02, 0.1), (-0.12, -0.74, 1.08), mat=shine, bevel=0, outline=False)
    # 몸 안 방울
    for x, z, r in ((0.52, 0.66, 0.09), (0.66, 0.36, 0.06), (0.36, 0.92, 0.055), (-0.6, 0.3, 0.06)):
        _ball((x, -0.6, z), r, bub2, sq=(1, 0.3, 1))
        box((r * 0.7, 0.02, r * 0.7), (x - r * 0.35, -0.68, z + r * 0.35), mat=bub, bevel=0, outline=False)
    if not BOARD:
        for x, z, r in ((0.78, 1.22, 0.09), (1.0, 1.5, 0.06), (0.62, 1.62, 0.045)):
            torus(r, 0.03, (x, 0, z), rot=(90, 0, 0), mat=bub2, n=10, m=4)


# ------------------------------------------------------------------ 총: 쌍권총 (두 발 연사)
def _auto_pistol(steel, steel_d, grip, grip_d, brass):
    """자동 권총 (앞 +X): 슬라이드 · 톱니 · 몸통 · 비스듬한 손잡이 · 방아쇠울 · 공이치기. 총구 (0.66, 0.24)."""
    box((1.18, 0.2, 0.22), (0.06, 0, 0.24), mat=steel, bevel=0.02)                   # 슬라이드
    box((1.2, 0.12, 0.05), (0.06, 0, 0.37), mat=steel_d, bevel=0.005)                 # 위 줄 (가늠자 띠)
    for k in range(4):
        box((0.03, 0.22, 0.14), (-0.42 + k * 0.07, 0, 0.24), mat=steel_d, bevel=0)  # 미끄럼 톱니
    box((0.06, 0.08, 0.06), (0.6, 0, 0.42), mat=steel_d, bevel=0)                   # 가늠쇠
    box((0.06, 0.16, 0.1), (0.28, -0.02, 0.3), mat=steel_d, bevel=0)                # 탄피 구멍
    box((0.72, 0.17, 0.12), (0.06, 0, 0.07), mat=steel_d, bevel=0.01)                # 몸통
    prism([(-0.5, 0.12), (-0.2, 0.12), (-0.26, -0.2), (-0.36, -0.58), (-0.68, -0.58), (-0.6, -0.2)], 0.2, grip,
          bevel=0.02)                                                                # 손잡이
    prism([(-0.48, 0.02), (-0.3, 0.02), (-0.36, -0.22), (-0.42, -0.48), (-0.6, -0.48), (-0.55, -0.2)], 0.02,
          grip_d, y=-0.11, bevel=0, outline=False)
    box((0.36, 0.22, 0.08), (-0.53, 0, -0.6), rot=(0, -8, 0), mat=steel_d, bevel=0.01)  # 탄창 바닥
    torus(0.11, 0.03, (-0.06, 0, -0.06), rot=(90, 0, 0), mat=steel_d, sq=1.2, n=12, m=4)
    prism([(-0.56, 0.3), (-0.48, 0.3), (-0.62, 0.48), (-0.7, 0.44)], 0.08, steel_d, bevel=0)   # 공이치기
    cyl(0.05, 0.02, (-0.41, -0.11, -0.24), axis='Y', mat=brass, n=8, smooth=False)


def arm_dual():
    # 쌍권총: 두 자루를 엇갈려 (총구가 위 양쪽), 둘 다 쏘는 순간. 한 자루는 은빛, 한 자루는 검은 쇠 ·
    # 굵은 총구 불꽃 (별 둘 겹) · 튀는 놋쇠 탄피. 런앤건 게임 아이템처럼
    G, K, W, B, Fp = DUAL['steel'], DUAL['black'], DUAL['grip'], DUAL['brass'], DUAL['fire']
    sets = [
        (M('px_d_s', G, 4), F('px_d_sd', G, 3), M('px_d_w', W, 3), F('px_d_wd', W, 2)),
        (M('px_d_k', K, 3), F('px_d_kd', K, 2), M('px_d_w2', W, 2), F('px_d_wd2', W, 1)),
    ]
    brass = M('px_d_b', B, 3)
    fire = glow('px_d_fire', Fp[2])
    core = glow('px_d_core', Fp[3])
    outer = glow('px_d_fire0', Fp[1])
    A = 14 if not BOARD else 10
    flashes = []
    # 두 자루를 같은 쪽 (오른쪽) 으로, 뒤 자루는 위 오른쪽으로 비껴 겹침 (두 자루가 한눈에 보이게)
    for (dx, y, dz), mats in (((0.3, 0.24, 0.42), sets[1]), ((-0.1, -0.14, -0.1), sets[0])):
        b = _snap()
        _auto_pistol(*mats, brass)
        Mx = Matrix.Translation(Vector((dx, y, dz))) @ _R('Y', -A)
        _xf_new(b, Mx)
        flashes.append((Mx @ Vector((0.7, 0, 0.24)), y))
    s = 0.8 if BOARD else 1.0
    ca, sa = math.cos(math.radians(A)), math.sin(math.radians(A))
    for p, y in flashes:
        ux, uz = ca, sa
        star((p.x + ux * 0.2 * s, p.z + uz * 0.2 * s), 0.3 * s, 0.11 * s, 5, outer, y=y - 0.3, rot=A)
        star((p.x + ux * 0.14 * s, p.z + uz * 0.14 * s), 0.19 * s, 0.08 * s, 4, fire, y=y - 0.32, rot=A + 22)
        _ball((p.x + ux * 0.05, y - 0.35, p.z + uz * 0.05), 0.07 * s, core, sq=(1, 0.3, 1))
    if not BOARD:
        for x, z, r in ((0.1, 0.62, 30), (-0.12, 0.86, -50), (-0.34, 0.74, 70), (0.36, 0.98, 10)):
            cyl(0.035, 0.11, (x, -0.45, z), rot=(0, r, 0), mat=brass, n=8)


WEAPONS.update({
    'arm_ufo': (arm_ufo, (22 if BOARD else 14, 0), NAVY),
    'arm_sl_alien': (arm_sl_alien, (0, 0), NAVY),
    'arm_f_jelly': (arm_f_jelly, (10, 0), NAVY),
    'arm_dual': (arm_dual, (0, 0), NAVY),
})
