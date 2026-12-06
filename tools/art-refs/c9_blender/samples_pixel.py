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
    # 12-05 2차: 위 줄 · 미끄럼 톱니 · 탄피 구멍은 48px 에서 줄무늬 잡음이라 뺌 (윗변은 후처리 빛 테두리가 맡음)
    box((0.06, 0.08, 0.06), (0.6, 0, 0.38), mat=steel_d, bevel=0)                   # 가늠쇠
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
        (M('px_d_k', K, 3), F('px_d_kd', K, 2), M('px_d_w2', W, 3), F('px_d_wd2', W, 2)),
    ]
    brass = M('px_d_b', B, 3)
    fire = glow('px_d_fire', Fp[2])
    core = glow('px_d_core', Fp[3])
    outer = glow('px_d_fire0', Fp[1])
    # 12-05 2차: 기울기 atan(1/2) (계단이 2:1 로 고르게). 뒤 자루 (검은 쇠) 는 위 오른쪽으로 비껴 겹침
    A = math.degrees(math.atan(0.5))
    flashes = []
    for (dx, y, dz), mats in (((0.5, 0.3, 0.46), sets[1]), ((-0.1, -0.1, -0.06), sets[0])):
        b = _snap()
        _auto_pistol(*mats, brass)
        Mx = Matrix.Translation(Vector((dx, y, dz))) @ _R('Y', -A)
        _xf_new(b, Mx)
        flashes.append((Mx @ Vector((0.7, 0, 0.24)), y, 1))
    s = 0.85 if BOARD else 1.0
    ca, sa = math.cos(math.radians(A)), math.sin(math.radians(A))
    for p, y, sx in flashes:
        ux, uz = sx * ca, sa
        rot = A if sx > 0 else 180 - A
        star((p.x + ux * 0.2 * s, p.z + uz * 0.2 * s), 0.3 * s, 0.12 * s, 5, outer, y=-0.6, rot=rot)
        star((p.x + ux * 0.15 * s, p.z + uz * 0.15 * s), 0.18 * s, 0.08 * s, 4, fire, y=-0.62, rot=rot + 22)
        _ball((p.x + ux * 0.06, -0.65, p.z + uz * 0.06), 0.07 * s, core, sq=(1, 0.3, 1))
    if not BOARD:
        for x, z, r in ((-0.06, 0.86, 30), (0.2, 1.06, -40)):
            cyl(0.04, 0.12, (x, -0.6, z), rot=(0, r, 0), mat=brass, n=8)


WEAPONS.update({
    'arm_ufo': (arm_ufo, (22 if BOARD else 14, 0), NAVY),
    'arm_sl_alien': (arm_sl_alien, (0, 0), NAVY),
    'arm_f_jelly': (arm_f_jelly, (10, 0), NAVY),
    'arm_dual': (arm_dual, (0, 0), NAVY),
})


# ===================================================================== c11 5차 (12-05, 전부 굽기): 나머지 픽셀 무기 열
# 사다리는 style_pixel_post.PALS[id] (R 의 줄 + 강조색). 판 컷은 대상 하나 덩어리, 카드 컷은 움직임 (궤적 · 조각) 더함.
from style_pixel_post import PALS as _PALS


def _pal(wid):
    return _PALS[wid]


def _seg(p0, p1, w, mat, y=-0.3):
    """앞면 판 위 굵은 직선 (궤적 · 속도선)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    prism([(p0[0] + nx, p0[1] + nz), (p1[0] + nx, p1[1] + nz), (p1[0] - nx, p1[1] - nz), (p0[0] - nx, p0[1] - nz)],
          0.04, mat, y=y, bevel=0, outline=False)


def _ring2d(c, r0, r1, mat, n=24, y=0.0, depth=0.12, a0=0.0, a1=360.0):
    """납작한 고리 (구멍 뚫린 판): 고리 조각 n 개."""
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n)
        t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        prism([(c[0] + math.cos(t0) * r1, c[1] + math.sin(t0) * r1), (c[0] + math.cos(t1) * r1, c[1] + math.sin(t1) * r1),
               (c[0] + math.cos(t1) * r0, c[1] + math.sin(t1) * r0), (c[0] + math.cos(t0) * r0, c[1] + math.sin(t0) * r0)],
              depth, mat, y=y, bevel=0, outline=False)


# ------------------------------------------------------------------ 총: 도탄총 (세 번 튕기는 금 공)
def arm_bouncer():
    # 짧고 굵은 원통 총열 (청록 쇠) · 놋쇠 총구 테 · 검은 각진 손잡이. 카드: 금 공이 지그재그로 세 번 튕긴 점 궤적
    P = _pal('arm_bouncer')
    T, K, B = P['teal'], P['black'], P['brass']
    body = M('px_bo_body', T, 3)
    body_d = F('px_bo_bd', T, 2)
    shine = F('px_bo_sh', T, 4)
    blk = M('px_bo_k', K, 2)
    blk_d = F('px_bo_kd', K, 1)
    brass = M('px_bo_b', B, 3)
    gold = glow('px_bo_gold', P['gold'][1])
    core = glow('px_bo_core', P['gold'][2])
    cyl(0.24, 0.86, (0.34, 0, 0.32), axis='X', mat=body, n=12)                   # 굵은 총열
    box((0.8, 0.02, 0.05), (0.32, -0.25, 0.44), mat=shine, bevel=0, outline=False)
    for x in (0.08, 0.5):
        cyl(0.27, 0.07, (x, 0, 0.32), axis='X', mat=body_d, n=12)                # 띠
    cyl(0.3, 0.14, (0.8, 0, 0.32), axis='X', mat=brass, n=12)                    # 놋쇠 총구 테
    prism([(-0.5, 0.58), (-0.06, 0.58), (-0.06, 0.06), (-0.5, 0.1)], 0.3, body_d, bevel=0.02)   # 몸통
    box((0.5, 0.12, 0.08), (-0.26, 0, 0.62), mat=blk_d, bevel=0)                  # 윗줄
    prism([(-0.62, 0.52), (-0.5, 0.52), (-0.5, 0.36), (-0.7, 0.62)], 0.12, blk, bevel=0)        # 공이치기
    prism([(-0.48, 0.12), (-0.14, 0.12), (-0.24, -0.62), (-0.62, -0.62)], 0.24, blk, bevel=0.02)  # 손잡이
    for k in range(3):
        box((0.3, 0.02, 0.04), (-0.4 + k * 0.025, -0.13, -0.1 - k * 0.16), mat=blk_d, bevel=0, outline=False)
    box((0.42, 0.26, 0.08), (-0.43, 0, -0.64), mat=brass, bevel=0.01)
    torus(0.12, 0.035, (0.0, 0, -0.04), rot=(90, 0, 0), mat=blk_d, sq=1.2, n=12, m=4)
    if BOARD:
        _ball((1.12, -0.2, 0.36), 0.15, gold, n=10, rings=5)
        return
    # 지그재그 궤적: 총구 -> 튕김 둘 -> 공 (점선, 튕긴 곳마다 놋쇠 불티)
    path = [(0.98, 0.36), (1.42, 0.92), (1.08, 1.34), (1.5, 1.76)]
    for a, b in zip(path, path[1:]):
        n = 3
        for i in range(n):
            t0, t1 = (i + 0.1) / n, (i + 0.65) / n
            _seg((a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                 (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1), 0.14, gold)
    for (x, z), s in zip(path[1:3], (1, -1)):
        for ang in (0, 50, -50):
            a = math.radians(ang + (0 if s > 0 else 180))
            _seg((x + math.cos(a) * 0.12, z + math.sin(a) * 0.12), (x + math.cos(a) * 0.3, z + math.sin(a) * 0.3),
                 0.09, brass)
    _ball((1.6, -0.3, 1.86), 0.2, gold, n=10, rings=5)
    _ball((1.56, -0.5, 1.9), 0.08, core, n=8, rings=4)


# ------------------------------------------------------------------ 장판: 거품 발생기 (거품에 가둔 적)
def arm_bubble():
    # 놋쇠 띠 두른 쇠 통 + 비스듬한 노즐이 큰 거품을 불어 냄, 거품 안에 버둥대는 붉은 적 · 왼쪽 위 굵은 반짝
    P = _pal('arm_bubble')
    S, B, G, E = P['steel'], P['brass'], P['glass'], P['imp']
    st = M('px_bu_st', S, 3)
    st_d = F('px_bu_sd', S, 2)
    brass = M('px_bu_b', B, 3)
    gl = F('px_bu_g', G, 2)
    rim = F('px_bu_rim', G, 3)
    hi = glow('px_bu_hi', G[4])
    bc = (0.42, 1.02) if not BOARD else (0.0, 0.0)
    Rb = 0.78
    cyl(Rb, 0.04, (bc[0], 0.1, bc[1]), axis='Y', mat=gl, n=28)
    _ring2d(bc, Rb - 0.1, Rb, rim, n=28, y=0.02, depth=0.1)
    _ring2d(bc, Rb - 0.26, Rb - 0.12, hi, n=6, y=-0.3, depth=0.04, a0=110, a1=165)
    box((0.12, 0.04, 0.12), (bc[0] - 0.3, -0.3, bc[1] + 0.32), mat=hi, bevel=0, outline=False)
    _imp(bc[0] + 0.02, bc[1] - 0.12, 1.55, M('px_bu_imp', E, 2), F('px_bu_impd', E, 1), glow('px_bu_eye', P['eye'][1]))
    if BOARD:
        # 거품 아래 붙은 짧은 놋쇠 노즐 하나
        limb((-0.62, 0, -0.78), (-0.36, 0, -0.52), 0.12, 0.09, brass, n=8)
        cyl(0.14, 0.08, (-0.66, 0, -0.82), rot=(0, 45, 0), mat=st_d, n=10)
        return
    # 통 (세로) · 놋쇠 띠 · 눈금 창
    cyl(0.34, 0.92, (-0.78, 0, -0.18), mat=st, n=14)
    for z in (-0.6, 0.24):
        cyl(0.37, 0.09, (-0.78, 0, z), mat=brass, n=14)
    cyl(0.2, 0.12, (-0.78, 0, 0.36), mat=st_d, n=12)
    box((0.12, 0.04, 0.3), (-0.9, -0.33, -0.16), mat=glow('px_bu_gauge', P['eye'][1]), bevel=0, outline=False)
    # 노즐 (통 꼭대기 -> 거품 밑)
    limb((-0.78, 0, 0.42), (-0.48, 0, 0.62), 0.09, 0.08, brass, n=8)
    limb((-0.48, 0, 0.62), (-0.12, 0, 0.5), 0.08, 0.13, brass, n=8)
    # 작은 거품 둘
    for (x, z, r) in ((-0.32, 1.42, 0.16), (-0.6, 1.08, 0.1)):
        _ring2d((x, z), r * 0.6, r, rim, n=14, y=0.0, depth=0.06)
        box((r * 0.4, 0.04, r * 0.4), (x - r * 0.3, -0.1, z + r * 0.3), mat=hi, bevel=0, outline=False)


# ------------------------------------------------------------------ 투척: 분열 폭탄 (갈라져 또 터짐)
def _mortar(s, body, seam, brass, fin):
    """박격포탄 (앞 +X): 각진 팔각 몸 · 놋쇠 띠 · 꼬리 깃. 원점 = 몸 가운데."""
    loft([((0.74 * s, 0, 0), 0.05 * s, 0.05 * s), ((0.62 * s, 0, 0), 0.17 * s, 0.17 * s),
          ((0.4 * s, 0, 0), 0.3 * s, 0.3 * s), ((0.08 * s, 0, 0), 0.33 * s, 0.33 * s),
          ((-0.24 * s, 0, 0), 0.25 * s, 0.25 * s), ((-0.46 * s, 0, 0), 0.11 * s, 0.11 * s)], body, n=8, axis='X')
    cyl(0.34 * s, 0.08 * s, (0.2 * s, 0, 0), axis='X', mat=brass, n=8, smooth=False)
    if seam is not None:
        for x in (-0.02, 0.44):
            box((0.025 * s, 0.02, 0.5 * s), (x * s, -0.3 * s, 0), mat=seam, bevel=0, outline=False)
    cyl(0.07 * s, 0.34 * s, (-0.6 * s, 0, 0), axis='X', mat=fin, n=8)
    for sz in (1, -1):
        prism([(-0.5 * s, sz * 0.06 * s), (-0.78 * s, sz * 0.06 * s), (-0.86 * s, sz * 0.32 * s),
               (-0.62 * s, sz * 0.3 * s)], 0.06 * s, fin, bevel=0)
    box((0.3 * s, 0.24 * s, 0.05 * s), (-0.7 * s, 0, 0), mat=fin, bevel=0)


def arm_banana():
    # 보라 박격포탄이 코를 아래로, 금 간 몸에서 작은 탄 셋이 불꽃과 함께 갈라져 나옴
    P = _pal('arm_banana')
    U, B, Fp = P['purple'], P['brass'], P['fire']
    body = M('px_ba_body', U, 3)
    seam = F('px_ba_seam', U, 1)
    brass = M('px_ba_b', B, 3)
    fin = M('px_ba_fin', U, 2)
    fire = glow('px_ba_fire', Fp[2])
    core = glow('px_ba_core', Fp[3])
    outer = glow('px_ba_f0', Fp[1])
    b = _snap()
    _mortar(1.0, body, seam, brass, fin)
    _xf_new(b, _R('Y', 45))       # 12-05 2차: 45° (계단 1:1)
    # 코 쪽 불꽃 (터지는 순간)
    nose = (0.74 * math.cos(math.radians(-45)), 0.74 * math.sin(math.radians(-45)))
    star((nose[0] + 0.1, nose[1] - 0.06), 0.34 if not BOARD else 0.26, 0.13, 6, outer, y=0.25)
    star((nose[0] + 0.08, nose[1] - 0.05), 0.2 if not BOARD else 0.16, 0.08, 5, fire, y=0.2, rot=20)
    if BOARD:
        return
    _ball((nose[0] + 0.06, 0.15, nose[1] - 0.04), 0.07, core, sq=(1, 0.3, 1))
    # 갈라진 작은 탄 셋 (보라, 꼬리 불티)
    for (x, z, ang) in ((1.22, -0.36, 0), (0.98, -1.04, -45), (0.3, -1.28, -90)):
        b = _snap()
        _mortar(0.42, M('px_ba_s%d' % int(x * 10), U, 3), None, brass, fin)
        _xf_new(b, Matrix.Translation(Vector((x, -0.2, z))) @ _R('Y', -ang))
        a = math.radians(ang + 180)
        _seg((x + math.cos(a) * 0.2, z + math.sin(a) * 0.2), (x + math.cos(a) * 0.5, z + math.sin(a) * 0.5), 0.07,
             fire, y=-0.1)


# ------------------------------------------------------------------ 총: 분열탄 권총 (네 조각)
def arm_g_candy():
    # 각진 주황 블래스터: 앞이 위아래 두 갈래 집게 (검은 쇠), 사이에 분홍 탄. 카드: 탄이 X 자 네 조각으로 갈라짐
    P = _pal('arm_g_candy')
    O, K, W, L = P['orange'], P['black'], P['white'], P['laser']
    body = M('px_ca_body', O, 3)
    body_d = F('px_ca_bd', O, 2)
    blk = M('px_ca_k', K, 2)
    blk_d = F('px_ca_kd', K, 1)
    wht = F('px_ca_w', W, 3)
    pink = glow('px_ca_pink', L[2])
    pcore = glow('px_ca_core', L[3])
    pdark = glow('px_ca_p0', L[1])
    # 몸통: 위가 길고 앞이 비스듬한 상자
    prism([(-0.7, 0.6), (0.42, 0.6), (0.56, 0.4), (0.56, 0.1), (-0.06, 0.04), (-0.7, 0.16)], 0.34, body, bevel=0.02)
    box((0.9, 0.02, 0.06), (-0.12, -0.18, 0.34), mat=wht, bevel=0, outline=False)            # 흰 줄
    box((0.4, 0.36, 0.12), (-0.34, 0, 0.66), mat=blk, bevel=0.01)                              # 위 조준 틀
    for k in range(3):
        box((0.05, 0.36, 0.2), (-0.62 + k * 0.1, 0, 0.36), mat=body_d, bevel=0)               # 냉각 홈
    # 앞 집게 (두 갈래)
    for sz in (1, -1):
        zc = 0.32 + sz * 0.2
        prism([(0.5, zc - 0.07), (0.94, zc - 0.03 + sz * 0.06), (1.02, zc + sz * 0.16), (0.5, zc + 0.07)], 0.2, blk,
              bevel=0.01)
    box((0.1, 0.24, 0.3), (0.52, 0, 0.32), mat=blk_d, bevel=0)
    # 손잡이 (곧게 아래, 검은 쇠) · 방아쇠
    prism([(-0.56, 0.14), (-0.22, 0.12), (-0.28, -0.6), (-0.62, -0.6)], 0.26, blk, bevel=0.02)
    box((0.42, 0.28, 0.08), (-0.45, 0, -0.62), mat=body_d, bevel=0.01)
    prism([(-0.12, 0.06), (-0.02, 0.06), (-0.08, -0.16), (-0.16, -0.14)], 0.06, blk_d, bevel=0)
    # 집게 사이 분홍 탄
    _ball((0.96, -0.2, 0.32), 0.15 if not BOARD else 0.17, pink, n=10, rings=5)
    _ball((0.94, -0.36, 0.34), 0.06, pcore, n=8, rings=4)
    if BOARD:
        return
    # 앞에서 갈라지는 네 조각 (X 자) + 가운데 터짐
    c = (1.72, 0.32)
    star(c, 0.22, 0.08, 4, pdark, y=-0.1, rot=45)
    _seg((1.12, 0.32), (1.5, 0.32), 0.08, pdark, y=-0.05)
    for ang in (35, -35, 70, -70):
        a = math.radians(ang)
        tip = (c[0] + math.cos(a) * 0.62, c[1] + math.sin(a) * 0.62)
        _seg((c[0] + math.cos(a) * 0.2, c[1] + math.sin(a) * 0.2), tip, 0.06, pdark, y=-0.08)
        prism([(tip[0] + math.cos(a) * 0.12, tip[1] + math.sin(a) * 0.12),
               (tip[0] + math.cos(a + 1.9) * 0.1, tip[1] + math.sin(a + 1.9) * 0.1),
               (tip[0] - math.cos(a) * 0.06, tip[1] - math.sin(a) * 0.06),
               (tip[0] + math.cos(a - 1.9) * 0.1, tip[1] + math.sin(a - 1.9) * 0.1)], 0.06, pink, y=-0.2, bevel=0,
              outline=False)


# ------------------------------------------------------------------ 함정: 미끄럼 기름 (쓰러진 드럼통)
def arm_tr_peel():
    # 옆으로 쓰러진 붉은 드럼통 (노란 위험 띠 · 쇠 테) 입구에서 검은 기름이 쏟아져 바닥에 번짐, 무지갯빛 기름 빛
    P = _pal('arm_tr_peel')
    Rr, S, Oi, Y = P['red'], P['steel'], P['oil'], P['yellow']
    drum = M('px_pe_drum', Rr, 3)
    rim = M('px_pe_rim', S, 3)
    band = F('px_pe_band', Y, 3)
    lid = F('px_pe_lid', Rr, 1)
    hole = F('px_pe_hole', Oi, 1)
    oil = F('px_pe_oil', Oi, 2)
    oil_hi = F('px_pe_oilh', Oi, 3)
    sh1 = glow('px_pe_sh1', P['shine'][1])
    sh2 = glow('px_pe_sh2', P['shine'][2])
    b = _snap()
    cyl(0.42, 1.0, (0, 0, 0), axis='X', mat=drum, n=16)
    for x in (-0.5, 0.0, 0.5):
        torus(0.43, 0.035, (x, 0, 0), rot=(0, 90, 0), mat=rim, n=16, m=4)
    cyl(0.435, 0.16, (-0.24, 0, 0), axis='X', mat=band, n=16)
    cyl(0.4, 0.02, (0.51, 0, 0), axis='X', mat=lid, n=16)
    cyl(0.1, 0.03, (0.53, 0, 0.18), axis='X', mat=hole, n=8)
    _xf_new(b, Matrix.Translation(Vector((-0.3, 0, 0.42))) @ _R('Z', -32))
    # 쏟아지는 기름 (입구 -> 바닥) · 바닥 웅덩이 (납작, 위에서 조금 보임)
    mx, my = -0.3 + 0.53 * math.cos(math.radians(-32)), 0.53 * math.sin(math.radians(32))
    limb((mx + 0.02, my - 0.1, 0.56), (mx + 0.3, my - 0.2, 0.02), 0.07, 0.11, oil, n=8)
    sc = 1.0 if not BOARD else 0.8
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        r = 1.0 + 0.16 * math.sin(3 * a + 0.6) + 0.08 * math.sin(5 * a)
        pts.append((0.5 + math.cos(a) * 1.05 * r * sc, -0.1 + math.sin(a) * 0.62 * r * sc, -0.01))
    pts += [(p[0], p[1], 0.03) for p in pts]
    hull(pts, oil, smooth=False)
    # 기름 빛 (무지갯빛 띠 둘)
    for (x0, x1, y0, m) in ((0.12, 0.62, -0.42, sh1), (0.7, 1.12, -0.18, sh2), (0.42, 0.7, 0.18, oil_hi)):
        box((x1 - x0, 0.06, 0.02), ((x0 + x1) / 2, y0, 0.05), mat=m, bevel=0, outline=False)


# ------------------------------------------------------------------ 돌격: 돌격 차량 (옆모습 구급차)
def arm_c_ambulance():
    # 흰 각진 승합차 옆모습 (오른쪽으로 달림): 붉은 띠 · 붉은 십자 · 파란 경광등 · 큰 검은 바퀴 · 뒤 속도선
    P = _pal('arm_c_ambulance')
    W, Rr, K, G = P['white'], P['red'], P['black'], P['glass']
    body = M('px_am_body', W, 3)
    body_d = F('px_am_bd', W, 2)
    red = M('px_am_red', Rr, 3)
    tire = M('px_am_tire', K, 2)
    hub = F('px_am_hub', W, 2)
    glass = F('px_am_glass', G, 2)
    glass_h = F('px_am_gh', G, 3)
    blue = glow('px_am_blue', P['lamp'][1])
    redl = glow('px_am_redl', P['fire'][1])
    # 몸: 뒤 상자 + 앞 운전석 (비스듬한 앞유리) + 보닛
    prism([(-1.2, 0.0), (-1.2, 0.92), (0.42, 0.92), (0.72, 0.56), (1.18, 0.46), (1.22, 0.0)], 0.6, body, bevel=0.03)
    box((2.42, 0.62, 0.12), (0.0, 0, 0.04), mat=body_d, bevel=0)                       # 밑단
    box((2.4, 0.04, 0.12), (0.0, -0.31, 0.38), mat=red, bevel=0, outline=False)          # 붉은 띠
    for (w, h) in ((0.34, 0.1), (0.1, 0.34)):
        box((w, 0.04, h), (-0.5, -0.32, 0.64), mat=red, bevel=0, outline=False)        # 십자
    prism([(0.44, 0.84), (0.66, 0.58), (0.66, 0.5), (0.3, 0.5), (0.3, 0.84)], 0.04, glass, y=-0.31, bevel=0,
          outline=False)                                                                   # 옆 창
    box((0.08, 0.04, 0.16), (0.38, -0.33, 0.72), mat=glass_h, bevel=0, outline=False)
    box((0.1, 0.04, 0.1), (1.16, -0.31, 0.32), mat=glow('px_am_head', P['lamp'][2]), bevel=0, outline=False)
    # 경광등 (지붕 앞: 파랑 · 빨강)
    box((0.2, 0.3, 0.14), (0.08, 0, 1.0), mat=blue, bevel=0.01)
    box((0.2, 0.3, 0.14), (-0.14, 0, 1.0), mat=redl, bevel=0.01)
    # 바퀴
    for x in (-0.72, 0.72):
        cyl(0.27, 0.3, (x, -0.2, 0.0), axis='Y', mat=tire, n=14)
        cyl(0.12, 0.04, (x, -0.36, 0.0), axis='Y', mat=hub, n=10)
    # 뒤 속도선
    lines = ((0.8, 0.5), (0.5, 0.2)) if BOARD else ((0.7, 0.78), (1.0, 0.5), (0.8, 0.22), (0.5, 0.95))
    for L, z in lines:
        _seg((-1.32, z), (-1.32 - L, z), 0.07, body_d, y=0.0)


# ------------------------------------------------------------------ 회전체: 쌍날 원반 (둥근 톱 둘)
def _saw(c, R0, teeth, steel, steel_d, hub, bolt, y=0.0, rot=0.0):
    pts = []
    for i in range(teeth):
        a = rot + 2 * math.pi * i / teeth
        a2 = rot + 2 * math.pi * (i + 0.72) / teeth
        pts.append((c[0] + math.cos(a) * R0 * 0.84, c[1] + math.sin(a) * R0 * 0.84))
        pts.append((c[0] + math.cos(a2) * R0, c[1] + math.sin(a2) * R0))
    prism(pts, 0.08, steel, y=y, bevel=0)
    _ring2d(c, R0 * 0.52, R0 * 0.6, steel_d, n=20, y=y - 0.05, depth=0.02)
    cyl(R0 * 0.3, 0.1, (c[0], y - 0.06, c[1]), axis='Y', mat=hub, n=14)
    cyl(R0 * 0.1, 0.04, (c[0], y - 0.12, c[1]), axis='Y', mat=bolt, n=8)
    for k in range(3):
        a = rot + 2 * math.pi * k / 3 + 0.5
        box((R0 * 0.08, 0.02, R0 * 0.08), (c[0] + math.cos(a) * R0 * 0.42, y - 0.06, c[1] + math.sin(a) * R0 * 0.42),
            mat=bolt, bevel=0, outline=False)


def arm_sp_yoyo():
    # 붉은 축의 은빛 둥근 톱 둘이 겹쳐 돎 (이 갈고리 모양 = 도는 쪽). 카드: 도는 자국 호
    P = _pal('arm_sp_yoyo')
    S, Rr, K = P['silver'], P['red'], P['black']
    st = M('px_yo_s', S, 3)
    st_d = F('px_yo_sd', S, 2)
    hub = M('px_yo_hub', Rr, 3)
    bolt = F('px_yo_bolt', K, 1)
    st2 = M('px_yo_s2', S, 2)
    _saw((0.42, 0.36), 0.62, 14, st2, F('px_yo_sd2', S, 1), M('px_yo_hub2', Rr, 2), bolt, y=0.2, rot=0.2)
    _saw((-0.3, -0.3), 0.72, 16, st, st_d, hub, bolt, y=0.0)
    if BOARD:
        return
    sw = F('px_yo_sw', S, 4)
    _ring2d((-0.3, -0.3), 0.86, 0.92, sw, n=8, y=-0.1, depth=0.02, a0=150, a1=230)
    _ring2d((0.42, 0.36), 0.74, 0.8, sw, n=8, y=-0.1, depth=0.02, a0=-20, a1=60)


# ------------------------------------------------------------------ 회전체: 강철 구 (묵직한 쇠공)
def arm_sp_basket():
    # 놋쇠 띠 · 리벳 박은 무쇠 공 + 위 쇠고리 (철거용 쇠공). 카드: 바닥을 찍고 튀어 오름 (금 간 바닥 · 불티 · 튐 자국)
    P = _pal('arm_sp_basket')
    I, B, Gd, Fp = P['iron'], P['brass'], P['ground'], P['fire']
    iron = M('px_bk_iron', I, 3)
    iron_d = F('px_bk_ird', I, 2)
    brass = M('px_bk_b', B, 3)
    zc = 0.0 if BOARD else 0.9
    _ball((0, 0, zc), 0.62, iron, n=16, rings=8)
    b = _snap()
    torus(0.62, 0.05, (0, 0, 0), rot=(90, 0, 0), mat=brass, n=20, m=4)
    _xf_new(b, Matrix.Translation(Vector((0, 0, zc))) @ _R('X', 72) @ _R('Y', 18))
    for a in (-60, -25, 10, 45):
        r = math.radians(a)
        cyl(0.05, 0.04, (math.cos(r) * 0.5, -0.38, zc + math.sin(r) * 0.12 - 0.1 + 0.002 * a), axis='Y', mat=brass,
            n=8, smooth=False)
    torus(0.15, 0.05, (0, 0, zc + 0.72), rot=(0, 0, 0), mat=iron_d, n=12, m=4)
    torus(0.15, 0.05, (0, 0, zc + 0.72), rot=(90, 0, 0), mat=iron, n=12, m=4)
    if BOARD:
        return
    # 바닥 금 · 패인 곳 · 불티
    gd = F('px_bk_gd', Gd, 2)
    gd2 = F('px_bk_gd2', Gd, 1)
    prism([(-1.0, -0.12), (1.0, -0.12), (0.86, -0.28), (-0.9, -0.28)], 0.3, gd, bevel=0)
    for a, b2 in (((-0.1, -0.12), (-0.5, -0.24)), ((0.1, -0.12), (0.46, -0.26)), ((0.0, -0.12), (0.08, -0.28))):
        _seg(a, b2, 0.05, gd2, y=-0.2)
    fire = glow('px_bk_fire', Fp[2])
    for ang in (160, 130, 50, 20):
        a = math.radians(ang)
        _seg((math.cos(a) * 0.6, -0.1 + math.sin(a) * 0.2), (math.cos(a) * 0.9, -0.05 + math.sin(a) * 0.4), 0.05,
             fire, y=-0.4)


# ------------------------------------------------------------------ 회전체: 고리 칼날 (차크람 둘)
def _chakram(c, R0, outer, inner, wrap, y=0.0, rot=0.0):
    """가운데 뚫린 고리 + 바깥 갈고리 날 여섯 + 손잡이 감은 검은 띠 둘."""
    _ring2d(c, R0 * 0.56, R0 * 0.8, inner, n=24, y=y, depth=0.08)
    _ring2d(c, R0 * 0.78, R0 * 0.9, outer, n=24, y=y + 0.01, depth=0.06)
    for i in range(6):
        a = rot + 2 * math.pi * i / 6
        p = lambda r, d: (c[0] + math.cos(a + d) * r, c[1] + math.sin(a + d) * r)
        prism([p(R0 * 0.86, -0.22), p(R0 * 1.3, 0.12), p(R0 * 0.88, 0.2)], 0.06, outer, y=y + 0.01, bevel=0)
    for k in (0, 3):
        a = rot + 2 * math.pi * (k + 0.5) / 6
        _ring2d(c, R0 * 0.52, R0 * 0.84, wrap, n=2, y=y - 0.06, depth=0.02,
                a0=math.degrees(a) - 9, a1=math.degrees(a) + 9)


def arm_sp_donut():
    # 놋쇠 고리 · 은빛 갈고리 날의 차크람 둘 (가운데가 뚫려 고리로 읽힘), 엇갈려 굴러감. 카드: 굴러간 자국
    P = _pal('arm_sp_donut')
    B, S, K = P['brass'], P['silver'], P['black']
    _chakram((0.0, 0.0), 0.62, M('px_do_s', S, 3), M('px_do_b', B, 3), F('px_do_k', K, 1), y=0.0)
    _chakram((1.0, 0.62), 0.48, M('px_do_s2', S, 2), M('px_do_b2', B, 2), F('px_do_k2', K, 1), y=0.3, rot=0.4)
    if BOARD:
        return
    tr = F('px_do_tr', B, 4)
    _ring2d((0.0, 0.0), 0.98, 1.04, tr, n=8, y=-0.1, depth=0.02, a0=160, a1=250)
    _ring2d((1.0, 0.62), 0.78, 0.84, tr, n=8, y=-0.1, depth=0.02, a0=170, a1=240)


# ------------------------------------------------------------------ 투척: 냉각탄 (얼려 붙임)
def arm_th_cake():
    # 쇠 통 냉각 수류탄: 흰 뚜껑 · 안전손잡이 · 파랗게 빛나는 세로 창 셋, 몸에 얼음 가시. 카드: 얼음 조각 터짐
    P = _pal('arm_th_cake')
    W, S, I = P['white'], P['steel'], P['ice']
    st = M('px_ck_st', S, 3)
    st_d = F('px_ck_sd', S, 2)
    wht = M('px_ck_w', W, 3)
    ice = M('px_ck_ice', I, 3)
    ice_h = F('px_ck_ih', I, 4)
    win = glow('px_ck_win', P['eye'][1])
    wcore = glow('px_ck_wc', P['eye'][2])
    b = _snap()
    cyl(0.36, 0.86, (0, 0, 0), mat=st, n=14)
    for z in (-0.44, 0.4):
        cyl(0.39, 0.1, (0, 0, z), mat=st_d, n=14)
    cyl(0.28, 0.2, (0, 0, 0.56), mat=wht, n=12)                                   # 흰 뚜껑
    cyl(0.12, 0.12, (0, 0, 0.72), mat=st_d, n=10)
    # 12-05 2차: 안전손잡이는 어두운 쇠 (흰 뚜껑과 갈라지게), 핀 고리는 48px 에서 잡음이라 뺌
    prism([(0.04, 0.8), (0.2, 0.82), (0.48, 0.3), (0.38, 0.24)], 0.12, st_d, bevel=0)  # 안전손잡이
    for x in (-0.18, 0.0, 0.18):
        box((0.08, 0.04, 0.5), (x, -0.36 + abs(x) * 0.35, 0.0), mat=win, bevel=0, outline=False)
    box((0.04, 0.04, 0.3), (0.0, -0.4, 0.02), mat=wcore, bevel=0, outline=False)
    # 얼음 가시 (몸 아래 · 옆에 붙음)
    for (x, z, ang, L) in ((-0.36, -0.3, 200, 0.34), (0.36, -0.36, -20, 0.3), (-0.1, -0.5, 250, 0.3),
                           (0.38, 0.1, 10, 0.22)):
        a = math.radians(ang)
        prism([(x + math.cos(a + 1.6) * 0.08, z + math.sin(a + 1.6) * 0.08), (x + math.cos(a) * L, z + math.sin(a) * L),
               (x + math.cos(a - 1.6) * 0.08, z + math.sin(a - 1.6) * 0.08)], 0.14, ice, y=-0.1, bevel=0)
    _xf_new(b, _R('Y', -math.degrees(math.atan(0.5))))    # 12-05 2차: atan(1/2) 기울기 (계단 2:1)
    if BOARD:
        return
    # 얼음 조각 터짐 (뒤 오른쪽 아래)
    for (x, z, ang, L) in ((0.9, -0.6, -30, 0.5), (0.5, -1.0, -80, 0.44), (1.1, -0.1, 10, 0.36),
                           (-0.2, -1.04, -120, 0.36)):
        a = math.radians(ang)
        prism([(x + math.cos(a + 1.7) * 0.1, z + math.sin(a + 1.7) * 0.1), (x + math.cos(a) * L, z + math.sin(a) * L),
               (x + math.cos(a - 1.7) * 0.1, z + math.sin(a - 1.7) * 0.1), (x - math.cos(a) * 0.1, z - math.sin(a) * 0.1)],
              0.1, ice_h if L < 0.4 else ice, y=0.2, bevel=0)


WEAPONS.update({
    'arm_bouncer': (arm_bouncer, (0, 0), NAVY),
    'arm_bubble': (arm_bubble, (0, 0), NAVY),
    'arm_banana': (arm_banana, (0, 0), NAVY),
    'arm_g_candy': (arm_g_candy, (0, 0), NAVY),
    'arm_tr_peel': (arm_tr_peel, (26, 0), NAVY),
    'arm_c_ambulance': (arm_c_ambulance, (0, 12), NAVY),
    'arm_sp_yoyo': (arm_sp_yoyo, (0, 0), NAVY),
    'arm_sp_basket': (arm_sp_basket, (0, 0), NAVY),
    'arm_sp_donut': (arm_sp_donut, (0, 0), NAVY),
    'arm_th_cake': (arm_th_cake, (8, 0), NAVY),
})


# ===================================================================== 12-05 다시 배정: 픽셀로 온 무기 일곱
# 5차 본보기 그대로: 굵은 덩어리 · 2:1 기울기 · 잔 무늬 없음. 판 컷은 대상 하나, 카드 컷은 공격 (탄 · 터짐) 더함.
# ------------------------------------------------------------------ 총: 펄스 소총 (세 마리를 꿰는 빛)
def arm_g_pulse():
    # 흰 각진 소총 몸 · 짙은 쇠 총열 덮개에 청록 빛 홈 셋 · 아래 빛 탄창. 2:1 로 들림.
    # 카드: 총구에서 굵은 청록 빛줄기가 뻗고 빛 고리 셋 (꿴 자리) 이 줄기를 감음
    P = _pal('arm_g_pulse')
    W, S, L = P['white'], P['slate'], P['laser']
    body = M('px_pu_w', W, 3)
    body_d = F('px_pu_wd', W, 2)
    sl = M('px_pu_s', S, 3)
    sl_d = F('px_pu_sd', S, 2)
    beam = glow('px_pu_beam', L[2])
    core = glow('px_pu_core', L[3])
    dim = glow('px_pu_dim', L[1])
    A = math.degrees(math.atan(0.5))
    b = _snap()
    prism([(-0.72, 0.0), (0.36, 0.0), (0.46, 0.1), (0.46, 0.36), (-0.6, 0.36), (-0.72, 0.26)], 0.32, body,
          bevel=0.02)                                                                   # 흰 몸
    box((0.9, 0.04, 0.05), (-0.16, -0.17, 0.1), mat=body_d, bevel=0, outline=False)     # 아래 이음 줄
    box((0.62, 0.2, 0.12), (-0.22, 0, 0.44), mat=sl, bevel=0.01)                        # 위 레일
    box((0.92, 0.26, 0.26), (0.9, 0, 0.18), mat=sl, bevel=0.015)                        # 총열 덮개
    for x in (0.64, 0.88, 1.12):
        box((0.1, 0.04, 0.16), (x, -0.14, 0.18), mat=beam, bevel=0, outline=False)     # 빛 홈 셋
    cyl(0.11, 0.12, (1.42, 0, 0.18), axis='X', mat=sl_d, n=10)                          # 총구
    cyl(0.07, 0.04, (1.49, 0, 0.18), axis='X', mat=core, n=8)
    prism([(-0.7, 0.32), (-1.32, 0.24), (-1.38, -0.12), (-1.2, -0.14), (-0.7, 0.04)], 0.26, sl, bevel=0.02)  # 개머리
    prism([(-0.5, 0.02), (-0.26, 0.02), (-0.36, -0.5), (-0.58, -0.5)], 0.22, sl, bevel=0.02)                # 손잡이
    box((0.24, 0.22, 0.4), (0.08, 0, -0.16), mat=sl_d, bevel=0.01)                      # 빛 탄창
    box((0.12, 0.04, 0.26), (0.08, -0.12, -0.16), mat=beam, bevel=0, outline=False)
    _xf_new(b, _R('Y', -A))
    ca, sa = math.cos(math.radians(A)), math.sin(math.radians(A))
    mx, mz = 1.52 * ca - 0.18 * sa, 1.52 * sa + 0.18 * ca
    if BOARD:
        star((mx + 0.08 * ca, mz + 0.08 * sa), 0.2, 0.08, 4, dim, y=-0.4, rot=A)
        return
    # 12-05: 이어진 빛줄기는 2:1 계단에서 깃털처럼 보여서 -> 따로 끊긴 빛 탄 셋 (펄스) + 총구 빛
    star((mx + 0.06 * ca, mz + 0.06 * sa), 0.26, 0.1, 4, dim, y=-0.4, rot=A)
    for t0 in (0.32, 0.9, 1.48):
        t1 = t0 + 0.4
        _seg((mx + ca * t0, mz + sa * t0), (mx + ca * t1, mz + sa * t1), 0.22, dim, y=-0.25)
        _seg((mx + ca * (t0 + 0.06), mz + sa * (t0 + 0.06)), (mx + ca * (t1 - 0.04), mz + sa * (t1 - 0.04)), 0.1,
             beam, y=-0.3)


# ------------------------------------------------------------------ 총: 확산총 (부채꼴로 넓게)
def arm_g_spread():
    # 콘트라 확산총: 붉은 각진 몸 · 쇠 총열 · 앞에 놋쇠 통에서 부채꼴로 벌어진 짧은 총열 다섯.
    # 카드: 다섯 총열 끝에서 분홍 탄 다섯이 부채꼴로 날아감
    P = _pal('arm_g_spread')
    Rr, S, B, K, Lz = P['red'], P['steel'], P['brass'], P['black'], P['laser']
    body = M('px_sp_r', Rr, 3)
    body_d = F('px_sp_rd', Rr, 2)
    st = M('px_sp_s', S, 3)
    blk = M('px_sp_k', K, 2)
    brass = M('px_sp_b', B, 3)
    pink = glow('px_sp_p', Lz[2])
    pcore = glow('px_sp_pc', Lz[3])
    pdark = glow('px_sp_pd', Lz[1])
    prism([(-0.86, 0.0), (0.32, 0.0), (0.32, 0.42), (-0.62, 0.42), (-0.86, 0.3)], 0.34, body, bevel=0.02)  # 몸
    box((1.0, 0.04, 0.06), (-0.26, -0.18, 0.2), mat=body_d, bevel=0, outline=False)
    box((0.5, 0.2, 0.12), (-0.3, 0, 0.5), mat=blk, bevel=0.01)                         # 위 손잡이 틀
    box((0.36, 0.26, 0.24), (0.48, 0, 0.21), mat=st, bevel=0.015)                     # 쇠 총열 뿌리
    cyl(0.2, 0.2, (0.74, 0, 0.21), axis='X', mat=brass, n=12)                         # 놋쇠 통
    hub = (0.8, 0.21)
    angs = (-40, -20, 0, 20, 40) if BOARD else (-34, -17, 0, 17, 34)
    rb = 0.095 if BOARD else 0.075
    for ang in angs:
        a = math.radians(ang)
        limb((hub[0], 0, hub[1]), (hub[0] + math.cos(a) * 0.56, 0, hub[1] + math.sin(a) * 0.56), rb, rb * 0.93, st,
             n=8)
        cyl(rb, 0.05, (hub[0] + math.cos(a) * 0.58, -0.02, hub[1] + math.sin(a) * 0.58), rot=(0, -ang, 0),
            axis='X', mat=blk, n=8)
    prism([(-0.62, 0.04), (-0.36, 0.04), (-0.46, -0.5), (-0.7, -0.5)], 0.24, blk, bevel=0.02)  # 손잡이
    prism([(0.1, 0.04), (0.3, 0.04), (0.26, -0.34), (0.08, -0.34)], 0.22, blk, bevel=0.02)     # 앞 손잡이
    prism([(-0.86, 0.36), (-1.32, 0.3), (-1.36, 0.0), (-0.86, 0.06)], 0.26, body_d, bevel=0.02)  # 개머리
    if BOARD:
        return
    for ang in (-34, -17, 0, 17, 34):
        a = math.radians(ang)
        r0, r1 = 0.78, 1.9
        tip = (hub[0] + math.cos(a) * r1, hub[1] + math.sin(a) * r1)
        _seg((hub[0] + math.cos(a) * r0, hub[1] + math.sin(a) * r0),
             (hub[0] + math.cos(a) * (r1 - 0.24), hub[1] + math.sin(a) * (r1 - 0.24)), 0.06, pdark, y=-0.2)
        _ball((tip[0], -0.3, tip[1]), 0.15, pink, n=10, rings=5)
        _ball((tip[0] - 0.03, -0.45, tip[1] + 0.03), 0.06, pcore, n=8, rings=4)


# ------------------------------------------------------------------ 함정: 점착 지대 (끈끈이 쟁반)
def arm_tr_glue():
    # 위에서 비스듬히 본 쇠 쟁반에 호박빛 끈끈이가 가득 차 앞 테를 넘어 흘러내림, 굵은 거품 둘.
    # 카드: 발이 박힌 작은 적이 팔을 허우적, 발에서 끈끈이 줄이 늘어남
    P = _pal('arm_tr_glue')
    G, I, E = P['glue'], P['iron'], P['imp']
    iron = M('px_gl_i', I, 3)
    iron_d = F('px_gl_id', I, 2)
    glue = M('px_gl_g', G, 2)
    glue_h = F('px_gl_gh', G, 4)
    glue_d = F('px_gl_gd', G, 2)
    shine = glow('px_gl_sh', P['shine'][1])
    box((2.0, 1.4, 0.08), (0, 0, 0.0), mat=iron_d, bevel=0.01)
    for (sx, sy, x, y) in ((2.0, 0.12, 0, -0.64), (2.0, 0.12, 0, 0.64), (0.12, 1.4, -0.94, 0), (0.12, 1.4, 0.94, 0)):
        box((sx, sy, 0.2), (x, y, 0.1), mat=iron, bevel=0.01)
    pts = []
    for i in range(20):
        a = 2 * math.pi * i / 20
        r = 1.0 + 0.05 * math.sin(3 * a + 0.4)
        pts.append((math.cos(a) * 0.86 * r, math.sin(a) * 0.56 * r, 0.16))
    pts += [(p[0] * 0.8, p[1] * 0.8, 0.24) for p in pts]
    hull(pts, glue, smooth=True)
    # 앞 테 넘어 흐르는 한 장 (짧은 방울 끝 둘) — 12-05: 긴 줄기는 탁자 다리처럼 보여 짧게
    prism([(-0.62, 0.24), (0.4, 0.24), (0.36, 0.12), (0.2, 0.08), (0.12, 0.12), (-0.3, 0.12), (-0.4, 0.04),
           (-0.5, 0.1), (-0.62, 0.12)], 0.06, glue, y=-0.72, bevel=0)
    for (x, y, r) in ((-0.36, 0.12, 0.17), (0.42, 0.2, 0.12)):                         # 거품
        dome((x, y, 0.2), r, glue_h, sq=(1, 1, 0.8), n=10, rings=3)
    box((0.4, 0.04, 0.03), (-0.2, -0.3, 0.26), mat=shine, bevel=0, outline=False)
    if BOARD:
        return
    b = _snap()
    _imp(0.12, 0.6, 1.65, M('px_gl_imp', E, 3), F('px_gl_impd', E, 1), glow('px_gl_impe', P['eye'][1]))
    _xf_new(b, Matrix.Translation(Vector((0, 0.42, 0))))
    for x0, x1 in ((-0.1, -0.24), (0.34, 0.48)):
        limb((x0, -0.08, 0.22), (x1, -0.06, 0.5), 0.08, 0.035, glue_h, n=6)


# ------------------------------------------------------------------ 함정: 얼음 함정 (얼음 덩이에 갇힘)
def arm_tr_ice():
    # 쇠 발판 위 큰 얼음 덩이 (모서리 깎임), 안에 언 작은 적 그림자 · 빗긴 반짝 줄, 발판 앞 붉은 등.
    # 카드: 발판 둘레로 얼음 가시가 솟고 얼음 조각이 튐
    P = _pal('arm_tr_ice')
    I, S = P['ice'], P['steel']
    st = M('px_ti_s', S, 3)
    st_d = F('px_ti_sd', S, 2)
    ice = M('px_ti_i', I, 3)
    ice_h = F('px_ti_ih', I, 5)
    lamp = glow('px_ti_l', P['lamp'][1])
    box((1.8, 1.8, 0.2), (0, 0, 0.1), mat=st, bevel=0.02)
    box((1.92, 1.92, 0.06), (0, 0, 0.02), mat=st_d, bevel=0.0)
    box((0.16, 0.06, 0.08), (0.0, -0.93, 0.12), mat=lamp, bevel=0, outline=False)
    box((1.24, 1.24, 1.2), (0, 0, 0.8), mat=ice, bevel=0.08)
    # 안에 언 적 (앞면 바로 안쪽 그림자)
    b = _snap()
    _imp(0.0, 0.8, 2.1, F('px_ti_imp', I, 1), F('px_ti_imp2', I, 1), F('px_ti_impe', I, 1))
    _xf_new(b, Matrix.Translation(Vector((0, -0.12, 0))))
    for (x0, z0, x1, z1) in ((-0.5, 1.26, -0.2, 1.36), (0.34, 0.36, 0.52, 0.5)):
        _seg((x0, z0), (x1, z1), 0.07, ice_h, y=-0.66)
    if BOARD:
        return
    # 12-05: 가는 가시는 발처럼 보여서 -> 발판 귀퉁이에 굵은 얼음 결정 무리 (각진 기둥 둘씩) + 위로 튄 조각 둘
    for (x, y) in ((-0.82, -0.82), (0.82, -0.82), (0.82, 0.82)):
        for (dx, dy, h, r) in ((0, 0, 0.62, 0.16), (0.12 * (1 if x > 0 else -1), 0.1, 0.4, 0.12)):
            hull([(x + dx + r * math.cos(t), y + dy + r * math.sin(t), 0.2) for t in (0, 2.1, 4.2)] +
                 [(x + dx + r * 0.3, y + dy, 0.2 + h)], ice, smooth=False)


# ------------------------------------------------------------------ 하늘: 보급 폭탄 (낙하산 상자)
def _crate(c, s, wood, wood_d, band):
    """나무 보급 상자: 앞 · 옆면 굵은 테 + 앞 빗장 + 가운데 쇠 띠."""
    x, y, z = c
    box((s, s, s), (x, y, z), mat=wood, bevel=0.02 * s)
    t = 0.14 * s
    for (dx, dz, w, h) in ((0, s / 2 - t / 2, s, t), (0, -s / 2 + t / 2, s, t), (-s / 2 + t / 2, 0, t, s),
                           (s / 2 - t / 2, 0, t, s)):
        box((w, 0.04, h), (x + dx, y - s / 2 - 0.01, z + dz), mat=wood_d, bevel=0, outline=False)
        box((0.04, w, h), (x + s / 2 + 0.01, y + dx, z + dz), mat=wood_d, bevel=0, outline=False)
    box((s * 1.2, 0.04, t), (x, y - s / 2 - 0.02, z), rot=(0, 45, 0), mat=wood_d, bevel=0, outline=False)
    box((s + 0.03, s * 0.16, s + 0.03), (x, y, z), mat=band, bevel=0)                  # 쇠 띠


def arm_a_gifts():
    # 붉은 · 흰 낙하산 아래 쇠 띠 두른 나무 보급 상자 (줄 넷). 카드: 먼저 떨어진 상자가 바닥에서 쾅 (불꽃 · 조각)
    P = _pal('arm_a_gifts')
    C, S, Rr, W, Fp = P['crate'], P['steel'], P['red'], P['white'], P['fire']
    wood = M('px_gf_w', C, 3)
    wood_d = F('px_gf_wd', C, 2)
    band = M('px_gf_b', S, 3)
    red = M('px_gf_r', Rr, 3)
    wht = M('px_gf_wh', W, 3)
    line = F('px_gf_l', W, 2)
    zc = 0.0
    _crate((0, 0, zc), 0.9, wood, wood_d, band)
    # 낙하산: 둥근 갓을 조각 여덟 (빨강 · 흰 번갈아)
    Z0, R0 = zc + 1.45, 1.0
    for i in range(8):
        a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
        pts = []
        for a in (a0, a1):
            for k in range(5):
                t = math.pi / 2 * k / 4
                pts.append((-math.cos(a) * math.cos(t) * R0, -math.sin(a) * math.cos(t) * R0 * 0.5,
                            Z0 + math.sin(t) * R0 * 0.62))
            pts.append((-math.cos(a) * R0 * 0.92, -math.sin(a) * R0 * 0.46, Z0 - 0.12))
        pts.append((0, 0, Z0 - 0.05))
        hull(pts, red if i % 2 == 0 else wht, smooth=True)
    for sx in (-1, 1):
        limb((sx * 0.92, -0.25, Z0 - 0.1), (sx * 0.42, -0.42, zc + 0.46), 0.025, 0.025, line, n=4)
        limb((sx * 0.5, -0.1, Z0 - 0.08), (sx * 0.2, -0.42, zc + 0.46), 0.022, 0.022, line, n=4)
    if BOARD:
        return
    # 먼저 떨어진 상자: 오른쪽 아래 바닥에서 터짐
    fire = glow('px_gf_f', Fp[2])
    core = glow('px_gf_fc', Fp[3])
    outer = glow('px_gf_fo', Fp[1])
    cx, cz = 1.55, -1.25
    star((cx, cz + 0.1), 0.78, 0.36, 7, outer, y=-0.5, rot=12)
    star((cx, cz + 0.1), 0.48, 0.22, 6, fire, y=-0.55, rot=30)
    _ball((cx, -0.6, cz + 0.1), 0.16, core, sq=(1, 0.3, 1))
    for (x, z, ang) in ((cx - 0.9, cz + 0.6, 30), (cx + 0.86, cz + 0.7, -20), (cx + 0.2, cz + 1.0, 60)):
        box((0.22, 0.06, 0.1), (x, -0.7, z), rot=(0, ang, 0), mat=wood, bevel=0)
    for x in (-0.3, 0.3):
        _seg((x, zc - 0.55), (x, zc - 0.95), 0.05, line, y=0.2)


# ------------------------------------------------------------------ 하늘: 급강하 편대 (1942 위에서 본 폭격기)
def _plane(cx, cz, s, body, body_d, nose, glass, prop, stripe):
    """위에서 본 프로펠러 폭격기 (기수가 아래 -Z). 화면 평면 (XZ) 위."""
    b = _snap()
    loft([((0, 0, -0.86), 0.1, 0.1), ((0, 0, -0.7), 0.17, 0.15), ((0, 0, -0.3), 0.18, 0.16),
          ((0, 0, 0.3), 0.13, 0.12), ((0, 0, 0.82), 0.05, 0.05)], body, n=10, axis='Z', smooth=True)
    loft([((0, 0, -0.92), 0.12, 0.12), ((0, 0, -0.66), 0.18, 0.16)], nose, n=10, axis='Z', smooth=True)
    prism([(-1.0, -0.36), (1.0, -0.36), (0.96, -0.12), (-0.96, -0.12)], 0.08, body, y=0.02, bevel=0.02)
    prism([(-0.62, -0.5), (0.62, -0.5), (0.62, -0.42), (-0.62, -0.42)], 0.08, body_d, y=0.0, bevel=0)
    for sx in (-1, 1):
        box((0.12, 0.09, 0.24), (sx * 0.9, -0.02, -0.24), mat=stripe, bevel=0, outline=False)
    prism([(-0.4, 0.64), (0.4, 0.64), (0.36, 0.78), (-0.36, 0.78)], 0.06, body, y=0.02, bevel=0.01)
    _ball((0, -0.12, -0.36), 0.1, glass, sq=(0.9, 0.6, 1.5), n=10, rings=5)
    box((0.62, 0.04, 0.05), (0, -0.2, -0.96), mat=prop, bevel=0, outline=False)
    _xf_new(b, Matrix.Translation(Vector((cx, 0, cz))) @ Matrix.Diagonal(Vector((s, s, s, 1))))


def arm_a_ducks():
    # 위에서 본 올리브 폭격기 (노란 기수 · 날개 끝 노란 띠 · 하늘빛 덮개), 기수가 아래로 내리꽂힘.
    # 카드: 셋이 V 편대로 함께 내리꽂힘 (뒤로 흰 속도선). 판: 한 대
    P = _pal('arm_a_ducks')
    O, Y, S = P['olive'], P['yellow'], P['silver']
    mats = (M('px_dk_o', O, 3), F('px_dk_od', O, 2), M('px_dk_y', Y, 3), glow('px_dk_g', P['glass'][2]),
            F('px_dk_p', S, 4), F('px_dk_ys', Y, 3))
    if BOARD:
        _plane(0, 0, 1.0, *mats)
        return
    sh = glow('px_dk_sh', P['shine'][1])
    for (x, z, s) in ((0.0, -0.5, 1.0), (-1.45, 0.75, 0.8), (1.45, 0.75, 0.8)):
        _plane(x, z, s, *mats)
        for sx in (-1, 1):
            _seg((x + sx * 0.85 * s, z + 0.1 * s), (x + sx * 0.85 * s, z + 0.8 * s), 0.05, sh, y=0.3)


# ------------------------------------------------------------------ 장판: 산성 웅덩이 (좁고 독하게)
def _blob(rx, ry, z0, z1, mat, ph=0.0):
    pts = []
    for i in range(22):
        a = 2 * math.pi * i / 22
        r = 1.0 + 0.12 * math.sin(3 * a + ph) + 0.06 * math.sin(5 * a + 1.3 * ph)
        pts.append((math.cos(a) * rx * r, math.sin(a) * ry * r, z0))
    pts += [(p[0] * 0.92, p[1] * 0.92, z1) for p in pts]
    hull(pts, mat, smooth=False)


def arm_f_acid():
    # 비스듬히 위에서 본 작은 보라 산 웅덩이: 녹아 팬 갈색 땅 테 · 끓는 거품 · 반쯤 녹은 뼈.
    # 카드: 보라 김이 위로 피어오름
    P = _pal('arm_f_acid')
    A_, G, C = P['acid'], P['ground'], P['cream']
    acid = M('px_ac_a', A_, 3)
    acid_h = F('px_ac_ah', A_, 4)
    acid_d = F('px_ac_ad', A_, 2)
    gd = M('px_ac_g', G, 2)
    bone = M('px_ac_b', C, 3)
    sh = glow('px_ac_sh', P['shine'][1])
    _blob(1.12, 0.78, -0.04, 0.02, gd, 0.5)
    _blob(0.92, 0.62, 0.0, 0.06, acid_d, 0.5)
    _blob(0.74, 0.48, 0.02, 0.08, acid, 0.9)
    limb((-0.42, 0.12, 0.04), (0.2, -0.16, 0.22), 0.07, 0.06, bone, n=8)               # 반쯤 잠긴 뼈
    for (x, y, z) in ((0.22, -0.18, 0.24), (0.28, -0.08, 0.26)):
        _ball((x, y, z), 0.09, bone, n=8, rings=4)
    for (x, y, r) in ((-0.34, -0.22, 0.15), (0.46, 0.14, 0.12)):
        dome((x, y, 0.06), r, acid_h, sq=(1, 1, 0.9), n=10, rings=3)
    box((0.3, 0.04, 0.02), (-0.46, -0.06, 0.1), mat=sh, bevel=0, outline=False)
    if BOARD:
        return
    # 12-05: 김 줄기는 촉수처럼 보여서 -> 위로 떠오르는 거품 방울 (작아지며) + 튄 방울
    for (x, z, r) in ((-0.3, 1.0, 0.16), (-0.12, 1.42, 0.11), (0.36, 1.12, 0.12), (0.28, 1.6, 0.08)):
        _ring2d((x, z), r * 0.5, r, acid_h, n=12, y=0.0, depth=0.04)


WEAPONS.update({
    'arm_g_pulse': (arm_g_pulse, (0, 0), NAVY),
    'arm_g_spread': (arm_g_spread, (0, 0), NAVY),
    'arm_tr_glue': (arm_tr_glue, (36, 18), NAVY),
    'arm_tr_ice': (arm_tr_ice, (28, 38), NAVY),
    'arm_a_gifts': (arm_a_gifts, (10, 26), NAVY),
    'arm_a_ducks': (arm_a_ducks, (0, 0), NAVY),
    'arm_f_acid': (arm_f_acid, (44, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 · 대상만, 정면 평판 (깊이 차는 DTH 0.14 보다 작게: 층 사이에 깊이 금이 안 생기게).
# fx_* 는 style_pixel_post.PALS 에 없어서 기본 사다리 SWARM (잿빛 · 핏빛 · 남색 · 갈색 · 금 · 유리) 으로 줄인다 ->
# 재질 색도 SWARM 단을 그대로 써서 색이 안 흔들리게.
import random
from style_pixel_post import SWARM as _SW

_GR, _BL, _AU = _SW['gray'], _SW['blood'], _SW['gold']


def _poly_r(c, radii, rot=0.0, sq=(1.0, 1.0)):
    n = len(radii)
    return [(c[0] + math.cos(math.radians(rot) + 2 * math.pi * i / n) * r * sq[0],
             c[1] + math.sin(math.radians(rot) + 2 * math.pi * i / n) * r * sq[1]) for i, r in enumerate(radii)]


def fx_shot_pixel():
    """탄: 옆에서 본 금빛 탄 (머리 오른쪽, 위에 흰 빛줄) + 뒤로 핏빛 · 주황 불꼬리 두 단."""
    ember = F('px_fs_e', _BL, 2)
    flame = F('px_fs_f', _BL, 3)
    peach = F('px_fs_p', _BL, 4)
    gold = glow('px_fs_g', _AU[1])
    shine = F('px_fs_w', _GR, 6)
    prism([(0.30, 0.30), (-0.30, 0.22), (-1.18, 0.04), (-1.18, -0.04), (-0.30, -0.22), (0.30, -0.30)], 0.04, ember,
          y=0.04, bevel=0, outline=False)
    prism([(0.30, 0.22), (-0.20, 0.15), (-0.72, 0.03), (-0.72, -0.03), (-0.20, -0.15), (0.30, -0.22)], 0.04, flame,
          y=0.02, bevel=0, outline=False)
    prism([(0.30, 0.11), (-0.30, 0.02), (-0.30, -0.02), (0.30, -0.11)], 0.04, peach, y=0.0, bevel=0, outline=False)
    prism([(1.02, 0.06), (1.02, -0.06), (0.86, -0.24), (0.20, -0.30), (0.12, -0.20), (0.12, 0.20), (0.20, 0.30),
           (0.86, 0.24)], 0.04, gold, y=-0.02, bevel=0, outline=False)
    prism([(0.86, 0.20), (0.30, 0.22), (0.30, 0.10), (0.84, 0.08)], 0.04, shine, y=-0.04, bevel=0, outline=False)


def fx_beam_pixel():
    """광선 한 토막 (4 : 1, 좌우 잘린 띠): 흰 심 · 금 · 주황 · 핏빛 가장자리 (단마다 한 줄, 손으로 찍은 띠)."""
    X0, X1 = -2.0, 2.0
    for (h, mat, y) in ((0.36, F('px_fb_e', _BL, 2), 0.04), (0.26, F('px_fb_f', _BL, 3), 0.02),
                        (0.17, glow('px_fb_g', _AU[1]), 0.0), (0.08, F('px_fb_w', _GR, 6), -0.02)):
        prism([(X0, h), (X1, h), (X1, -h), (X0, -h)], 0.04, mat, y=y, bevel=0, outline=False)


def fx_boom_pixel():
    """폭발 한 송이 (정면): 들쭉날쭉한 핏빛 별 -> 주황 -> 금 -> 흰 심, 둘레 잿빛 연기 덩이 셋 · 금 불티 넷."""
    rnd = random.Random(9)
    smoke = F('px_fx_s', _GR, 4)
    smoke_d = F('px_fx_sd', _GR, 3)
    for (c, r, m) in (((-0.62, 0.52), 0.30, smoke), ((0.66, 0.46), 0.26, smoke_d), ((0.48, -0.66), 0.27, smoke)):
        prism(_poly_r(c, [r] * 12), 0.04, m, y=0.06, bevel=0, outline=False)
    n = 11
    outer = [(1.0 if i % 2 == 0 else 0.56) * rnd.uniform(0.86, 1.05) for i in range(2 * n)]
    prism(_poly_r((0, 0), outer, rot=8), 0.04, F('px_fx_e', _BL, 2), y=0.04, bevel=0, outline=False)
    mid = [(0.78 if i % 2 == 0 else 0.46) * rnd.uniform(0.88, 1.05) for i in range(2 * n)]
    prism(_poly_r((0, 0), mid, rot=24), 0.04, F('px_fx_f', _BL, 3), y=0.02, bevel=0, outline=False)
    inner = [(0.54 if i % 2 == 0 else 0.34) * rnd.uniform(0.9, 1.05) for i in range(16)]
    prism(_poly_r((0, 0), inner, rot=0), 0.04, glow('px_fx_g', _AU[1]), y=0.0, bevel=0, outline=False)
    prism(_poly_r((0.02, 0.03), [0.24] * 12), 0.04, F('px_fx_w', _GR, 6), y=-0.02, bevel=0, outline=False)
    for (x, z) in ((1.12, 0.10), (-1.10, -0.18), (-0.20, 1.12), (0.12, -1.12)):
        prism([(x - 0.07, z - 0.07), (x + 0.07, z - 0.07), (x + 0.07, z + 0.07), (x - 0.07, z + 0.07)], 0.04,
              glow('px_fx_sp', _AU[1]), y=0.0, bevel=0, outline=False)


def fx_smoke_pixel():
    """연기 덩이: 잿빛 둥근 덩이 셋 (그늘 단은 오른쪽 아래, 밝은 단은 왼쪽 위에 찍음)."""
    base = F('px_fk_b', _GR, 4)
    dark = F('px_fk_d', _GR, 3)
    lite = F('px_fk_l', _GR, 5)
    blobs = (((-0.34, -0.14), 0.42), ((0.38, -0.20), 0.36), ((0.02, 0.24), 0.46))
    for (c, r) in blobs:
        prism(_poly_r((c[0] + 0.06, c[1] - 0.06), [r] * 16), 0.04, dark, y=0.04, bevel=0, outline=False)
    for (c, r) in blobs:
        prism(_poly_r(c, [r * 0.90] * 16), 0.04, base, y=0.02, bevel=0, outline=False)
    for (c, r) in blobs:
        prism(_poly_r((c[0] - r * 0.28, c[1] + r * 0.28), [r * 0.42] * 12), 0.04, lite, y=0.0, bevel=0,
              outline=False)


def fx_ring_pixel():
    """충격파 고리 (위에서 본): 흰 단 고리 (바깥 반은 한 단 어둡게), 가운데는 비움. 테 굵기 반지름 15%."""
    _ring2d((0, 0), 0.925, 1.0, F('px_fr_o', _GR, 5), n=40, y=0.02, depth=0.04)
    _ring2d((0, 0), 0.85, 0.925, F('px_fr_i', _GR, 6), n=40, y=0.0, depth=0.04)


WEAPONS.update({
    'fx_shot_pixel': (fx_shot_pixel, (0, 0), NAVY),
    'fx_beam_pixel': (fx_beam_pixel, (0, 0), NAVY),
    'fx_boom_pixel': (fx_boom_pixel, (0, 0), NAVY),
    'fx_smoke_pixel': (fx_smoke_pixel, (0, 0), NAVY),
    'fx_ring_pixel': (fx_ring_pixel, (0, 0), NAVY),
})
