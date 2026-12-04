"""c10 `pixel` 샘플 모델: 박쥐 떼 (새로). 모기 · 까마귀는 weapons_b 그대로 (재질 · 마감만 키트가 바꿈)."""
import math
from rig import toon, glow, slab, limb, chunk, loft, prism, NAVY
from weapons_b import _ball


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


WEAPONS = {
    'arm_sw_bats': (arm_sw_bats, (8, 0), NAVY),
    'arm_sw_sparrows': (arm_sw_sparrows, (10, 0), NAVY),
}
