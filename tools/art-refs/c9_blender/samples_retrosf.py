"""c12 retrosf 샘플: 플라즈마건 · 은하 레이저 (모선) · 하이퍼 빔 (포대) · 드론 편대 — 70년대 SF 페이퍼백 에어브러시.

좌표: X = 앞(오른쪽), Z = 위, Y = 깊이 (카메라는 -Y 쪽). 실루엣은 각진 유선형.
- 플라즈마건: 옆으로 누운 권총 (ㄱ자) + 꼬리 지느러미 + 마젠타 약실
- 은하 레이저: 가로로 긴 크롬 모선 + 아래로 레이저 기둥 넷 (빗 모양)
- 하이퍼 빔: 겹 고리 포구의 포대가 비스듬히 위로 굵은 빔 (대각선 막대)
- 드론 편대: 위에서 본 삼각 날개 (카드: 셋이 V 대형, 판: 하나)
판 컷 (C11_CUT=board): 빔 · 기둥을 줄이고 잔 부품을 빼서 덩어리 하나로.
"""
import math, os
from rig import loft, cyl, hull, prism, torus, box, NAVY
from style_retrosf import chrome, paint, light, beam, flatc, SPACE, INDIGO, VIOLET, MAGENTA, PINK, CYAN, ICE, GUN

BOARD = os.environ.get('C11_CUT') == 'board'


def tube(secs, mat, n=28, name='tube'):
    """X 축을 따라 매끈한 관. secs: [(x, ry, rz)], 가운데 (y0, z0) 는 _C."""
    return loft([((x, _C[0], _C[1]), ry, rz) for x, ry, rz in secs], mat, n=n, smooth=True, name=name, axis='X')


_C = [0.0, 0.0]


def at(y, z):
    _C[0], _C[1] = y, z


def ball(c, r, mat, n=24, sq=(1, 1, 1), name='ball'):
    secs = []
    k = 10
    for i in range(k + 1):
        a = math.pi * i / k
        x = c[0] - r * sq[0] * math.cos(a)
        rr = max(1e-3, r * math.sin(a))
        secs.append(((x, c[1], c[2]), rr * sq[1], rr * sq[2]))
    return loft(secs, mat, n=n, smooth=True, name=name, axis='X')


def vtube(c, secs, mat, n=24, name='vtube'):
    """Z 축을 따라 (아래로 늘어진 기둥 · 빔). secs: [(z, r)]."""
    return loft([((c[0], c[1], z), r, r) for z, r in secs], mat, n=n, smooth=True, name=name, axis='Z')


def ring_x(x, R, r, mat, y=0.0, z=0.0, n=32):
    return torus(R, r, loc=(x, y, z), rot=(0, 90, 0), mat=mat, n=n, m=10, name='ring')


# ------------------------------------------------------------------ 플라즈마건
def arm_plasma():
    ch = chrome('gun', slope=0.15)
    chm = chrome('gunm', tint='#ffc2e6', amt=0.55, slope=0.1)
    body = paint('#6a4ad0', 'body', panel=(0.34, 0.012, 0.1))
    dark = paint('#3a2c86', 'grip', gloss=0.5, panel=(0.09, 0.012))
    stripe = paint(MAGENTA, 'stripe')
    at(0.0, 0.30)
    # 총열: 뒤가 굵고 앞으로 가늘어지는 크롬 관
    tube([(-0.2, 0.15, 0.17), (0.25, 0.15, 0.16), (0.9, 0.105, 0.11), (1.30, 0.085, 0.09), (1.42, 0.07, 0.075)], ch)
    # 포구 겹 고리 (각진 원반 셋)
    for k, (x, R) in enumerate(((1.06, 0.17), (1.20, 0.15), (1.34, 0.13))):
        cyl(R, 0.045, loc=(x, 0, 0.30), axis='X', mat=chm, n=32, bevel=0.0)
    # 포구 플라즈마 구슬
    ball((1.55, 0, 0.30), 0.11, light(MAGENTA, '#ffffff', 'muz', 0.35, width=0.2))
    # 몸통: 쐐기 (앞이 비스듬히 깎임)
    hull([(-0.62, -0.14, 0.06), (-0.62, 0.14, 0.06), (-0.70, -0.12, 0.44), (-0.70, 0.12, 0.44),
          (0.30, -0.14, 0.06), (0.30, 0.14, 0.06), (0.05, -0.13, 0.50), (0.05, 0.13, 0.50),
          (0.50, -0.10, 0.20), (0.50, 0.10, 0.20)], body, name='body')
    # 마젠타 줄 (몸 옆)
    box((0.86, 0.02, 0.05), loc=(-0.18, -0.145, 0.27), mat=stripe, bevel=0.0)
    # 약실: 위 뒤쪽 빛나는 관 + 크롬 마개
    at(0.0, 0.62)
    tube([(-0.52, 0.10, 0.10), (0.06, 0.10, 0.10)], light(MAGENTA, '#ffe0f4', 'cham', 0.45, width=0.12))
    for x in (-0.56, 0.08):
        cyl(0.13, 0.07, loc=(x, 0, 0.62), axis='X', mat=ch, n=28)
    # 등지느러미: 뒤로 날카롭게 젖힌 크롬 판
    prism([(-0.05, 0.70), (-0.45, 0.70), (-0.98, 1.10), (-0.82, 1.10)], 0.035, ch, name='fin')
    if not BOARD:
        prism([(0.70, 0.17), (0.52, 0.17), (0.40, -0.05), (0.48, -0.05)], 0.03, ch, name='fin2')
    # 손잡이: 뒤로 기운 각진 판, 끝에 크롬 받침
    prism([(-0.58, 0.08), (-0.18, 0.08), (-0.32, -0.70), (-0.70, -0.66)], 0.20, dark, name='grip')
    prism([(-0.72, -0.62), (-0.30, -0.66), (-0.28, -0.80), (-0.76, -0.76)], 0.22, ch, name='pommel')
    # 방아쇠 · 울
    prism([(-0.10, 0.06), (0.00, 0.06), (-0.06, -0.18), (-0.13, -0.16)], 0.05, ch, name='trig')
    # 뒤 마개
    ball((-0.70, 0, 0.30), 0.15, ch, sq=(0.6, 1, 1))


# ------------------------------------------------------------------ 은하 레이저 (모선)
def arm_a_galaxy():
    ch = chrome('hull', slope=0.1, panel=(0.42, 0.010, 0.1))
    chc = chrome('hullc', tint='#b8ecff', amt=0.5)
    hullp = paint('#4a3cb0', 'deck', panel=(0.26, 0.010))
    strip = paint(MAGENTA, 'strip')
    at(0.0, 0.0)
    # 긴 크롬 선체 (뒤 넓고 앞 뾰족)
    tube([(-1.75, 0.22, 0.20), (-1.55, 0.36, 0.30), (-0.6, 0.44, 0.32), (0.6, 0.40, 0.28),
          (1.35, 0.24, 0.17), (1.80, 0.06, 0.05)], ch, n=32)
    # 위 갑판 · 함교 (남보라 칠)
    hull([(-1.4, -0.26, 0.20), (-1.4, 0.26, 0.20), (0.9, -0.20, 0.16), (0.9, 0.20, 0.16),
          (-1.1, -0.16, 0.46), (-1.1, 0.16, 0.46), (0.2, -0.12, 0.38), (0.2, 0.12, 0.38)], hullp, name='deck')
    hull([(-0.95, -0.12, 0.40), (-0.95, 0.12, 0.40), (-0.45, -0.10, 0.40), (-0.45, 0.10, 0.40),
          (-0.90, -0.08, 0.66), (-0.90, 0.08, 0.66), (-0.62, -0.06, 0.62), (-0.62, 0.06, 0.62)], ch, name='bridge')
    box((2.1, 0.02, 0.04), loc=(-0.25, -0.405, 0.02), mat=strip, bevel=0.0)
    if not BOARD:
        # 앞쪽 창 몇 (청록 점) · 등 위 잔 부품 (포스 식)
        win = light(CYAN, '#ffffff', 'win', 0.5, width=0.3)
        for k in range(5):
            x = 0.55 + k * 0.13
            box((0.06, 0.02, 0.03), loc=(x, -0.395 + 0.10 * (x - 0.55), 0.10), mat=win, bevel=0.0)
        for k, (x, w, h) in enumerate(((-0.25, 0.22, 0.08), (0.02, 0.10, 0.06), (-1.30, 0.16, 0.10))):
            box((w, 0.18, h), loc=(x, 0.0, 0.36 + h / 2 - (0.04 if x > -0.1 else 0)), mat=ch, bevel=0.0)
    # 뒤 엔진 뭉치 (선체보다 굵은 각진 덩어리) + 노즐 넷
    hull([(-2.05, -0.52, -0.36), (-2.05, 0.52, -0.36), (-2.05, -0.52, 0.36), (-2.05, 0.52, 0.36),
          (-1.35, -0.46, -0.30), (-1.35, 0.46, -0.30), (-1.35, -0.42, 0.34), (-1.35, 0.42, 0.34),
          (-1.10, -0.30, -0.20), (-1.10, 0.30, -0.20), (-1.10, -0.28, 0.24), (-1.10, 0.28, 0.24)], hullp, name='engblk')
    for z in (0.16, -0.16):
        for y in (-0.24, 0.24):
            cyl(0.15, 0.16, loc=(-2.12, y, z), axis='X', mat=ch, n=24, r2=0.12)
            cyl(0.105, 0.04, loc=(-2.21, y, z), axis='X', mat=light(CYAN, '#ffffff', 'eng', width=0.3), n=24)
    # 꼬리 지느러미 (위로 젖힌 크롬 판)
    prism([(-1.35, 0.30), (-1.95, 0.30), (-2.25, 0.80), (-2.05, 0.80)], 0.05, ch, name='tail')
    # 레이저 기둥 넷: 아래 방사구 + 빛 기둥
    L = 0.85 if BOARD else 1.75
    for i, x in enumerate((-1.05, -0.40, 0.25, 0.90)):
        vtube((x, 0.0), [(-0.20, 0.13), (-0.38, 0.11), (-0.46, 0.06)], chc, name='pod')
        bm = beam('#ff4fb0' if i % 2 else MAGENTA, '#ffffff', 'col%d' % i, axis='Z', a0=-0.44 - L * 0.45, a1=-0.44 - L,
                  width=0.3)
        vtube((x, 0.0), [(-0.44, 0.08), (-0.44 - L * 0.5, 0.075), (-0.44 - L, 0.07)], bm, name='beam')


# ------------------------------------------------------------------ 하이퍼 빔 (포대)
def arm_r_hyper():
    ch = chrome('can', slope=0.0, panel=(0.30, 0.010, 0.05))
    chc = chrome('canc', tint='#bff0ff', amt=0.45)
    chm = chrome('canm', tint='#ffc6ea', amt=0.5)
    turret = paint('#6a4ad0', 'turret', panel=(0.22, 0.010))
    strip = paint(MAGENTA, 'strip')
    at(0.0, 0.0)
    # 포대 받침 (뒤 아래, 각진 남보라) + 크롬 멍에
    hull([(-1.15, -0.42, -0.62), (-1.15, 0.42, -0.62), (0.05, -0.42, -0.62), (0.05, 0.42, -0.62),
          (-1.05, -0.36, -0.12), (-1.05, 0.36, -0.12), (-0.25, -0.30, -0.08), (-0.25, 0.30, -0.08)], turret,
         name='base')
    prism([(-0.75, -0.15), (-0.20, -0.15), (-0.32, 0.12), (-0.62, 0.12)], 0.08, ch, y=-0.33, name='yoke')
    if not BOARD:
        box((1.0, 0.02, 0.05), loc=(-0.55, -0.425, -0.36), mat=strip, bevel=0.0)
    # 포신: 굵은 크롬 관
    tube([(-1.05, 0.20, 0.20), (-0.75, 0.25, 0.25), (0.30, 0.25, 0.25)], ch, n=32)
    # 방열판 (얇은 원판 겹)
    for x in ((-0.42, -0.16, 0.10) if not BOARD else (-0.30, 0.02)):
        cyl(0.42, 0.07, loc=(x, 0, 0), axis='X', mat=chm, n=6, smooth=False)
    # 나팔 포구 (앞으로 벌어지는 크롬 뿔)
    tube([(0.25, 0.27, 0.27), (0.55, 0.33, 0.33), (0.80, 0.48, 0.48), (0.92, 0.64, 0.64), (0.96, 0.66, 0.66)], chc, n=40)
    # 포구 안 빛 원판 + 심
    cyl(0.60, 0.02, loc=(0.975, 0, 0), axis='X', mat=light(CYAN, '#ffffff', 'mouth', 0.3, width=0.5), n=40)
    # 굵은 빔 + 둘레 에너지 고리
    L = 1.15 if BOARD else 2.2
    bm = beam(CYAN, '#ffffff', 'beam', axis='X', a0=0.96 + L * 0.55, a1=0.96 + L, width=0.45)
    tube([(0.96, 0.50, 0.50), (1.20, 0.44, 0.44), (0.96 + L, 0.40, 0.40)], bm, n=40)
    torus(0.56, 0.03, loc=(1.30, 0, 0), rot=(0, 90, 0), mat=light(MAGENTA, '#ffd6f0', 'erg', 0.5, width=0.1),
          n=40, m=8, name='erg')


# ------------------------------------------------------------------ 드론 편대
def _drone(dx=0.0, dy=0.0, dz=0.0, s=1.0, lead=False):
    ch = chrome('dr', slope=0.2)
    wing = paint('#3d2bb0' if lead else '#33259a', 'wingL' if lead else 'wing', gloss=0.55, panel=(0.22, 0.008, 0.05),
                 wgrad=0.6, dark='#0c0722')
    edge = paint(MAGENTA, 'edge', gloss=0.6)
    def P(x, y, z=0.0):
        return (dx + x * s, dy + y * s, dz + z * s)
    # 삼각 날개: 가운데 등이 솟은 쐐기 (위에서 봄: XY 평면)
    out = [(0.70, 0.0), (-0.40, 0.66), (-0.58, 0.60), (-0.46, 0.0), (-0.58, -0.60), (-0.40, -0.66)]
    for sg in (1, -1):
        half = [(0.70, 0.0), (-0.40, 0.66 * sg), (-0.58, 0.60 * sg), (-0.46, 0.0)]
        pts = [P(x, y, 0.012) for x, y in half] + [P(x, y, -0.012) for x, y in half] +               [P(0.55, 0.0, 0.07), P(-0.40, 0.0, 0.09), P(0.55, 0.0, -0.03), P(-0.40, 0.0, -0.04)]
        hull(pts, wing, name='wing')
        e = [P(0.70, 0.0, 0.0), P(-0.40, 0.66 * sg, 0.0), P(-0.36, 0.585 * sg, 0.0), P(0.58, 0.0, 0.0)]
        hull([(x, y, z + 0.016 * s) for x, y, z in e] + [(x, y, z - 0.016 * s) for x, y, z in e], edge, name='edge')
    # 몸통 (크롬, 뾰족한 코)
    at(dy, dz + 0.05 * s)
    tube([(dx - 0.55 * s, 0.10 * s, 0.08 * s), (dx - 0.2 * s, 0.14 * s, 0.12 * s), (dx + 0.35 * s, 0.11 * s, 0.10 * s),
          (dx + 0.85 * s, 0.015 * s, 0.015 * s)], ch)
    # 렌즈 눈 (마젠타)
    ball((dx + 0.22 * s, dy, dz + 0.15 * s), 0.065 * s, light(MAGENTA, '#ffffff', 'eye', 0.4, width=0.15))
    # 쌍 꼬리 지느러미 (바깥으로 기움)
    for sg in (1, -1):
        hull([P(-0.15, 0.20 * sg, 0.05), P(-0.50, 0.24 * sg, 0.05), P(-0.62, 0.34 * sg, 0.30), P(-0.48, 0.32 * sg, 0.30),
              P(-0.15, 0.215 * sg, 0.05), P(-0.50, 0.255 * sg, 0.05)], ch, name='tailfin')
    # 날개 끝 포드 + 청록 불
    for sg in (1, -1):
        at(dy + 0.62 * sg * s, dz)
        tube([(dx - 0.62 * s, 0.045 * s, 0.045 * s), (dx - 0.2 * s, 0.05 * s, 0.05 * s), (dx + 0.05 * s, 0.01 * s, 0.01 * s)], ch,
             n=16)
        ball((dx - 0.64 * s, dy + 0.62 * sg * s, dz), 0.045 * s, light(CYAN, '#ffffff', 'tip'))
    # 꼬리 엔진 + 뒤로 사라지는 불꽃 꼬리
    ball((dx - 0.58 * s, dy, dz + 0.05 * s), 0.10 * s, light(CYAN, '#ffffff', 'eng', width=0.3), sq=(0.5, 1, 0.8))
    if not BOARD:
        tl = 0.9 * s
        at(dy, dz + 0.05 * s)
        tube([(dx - 0.60 * s - tl, 0.02 * s, 0.02 * s), (dx - 0.60 * s, 0.085 * s, 0.07 * s)],
             beam(CYAN, '#ffffff', 'trail', axis='X', a0=dx - 0.6 * s, a1=dx - 0.6 * s - tl, width=0.3), n=20)


def arm_drone():
    if BOARD:
        _drone(lead=True)
        return
    _drone(0.55, 0.0, 0.10, 1.0, lead=True)
    _drone(-0.85, 1.05, 0.0, 0.8)
    _drone(-0.85, -1.05, 0.0, 0.8)



# ===================================================================== 12-05 굽기 (옮겨 온 무기 여덟)
from style_retrosf import ORANGE


def bolt(pts, w, mat, y=-0.02):
    """번개 지그재그 (XZ 평면, 끝으로 가늘어짐)."""
    n = len(pts)
    for i in range(n - 1):
        (x0, z0), (x1, z1) = pts[i], pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        d = math.hypot(dx, dz) or 1
        nx, nz = -dz / d, dx / d
        w0 = w * (1 - 0.6 * i / (n - 1)); w1 = w * (1 - 0.6 * (i + 1) / (n - 1))
        prism([(x0 + nx * w0, z0 + nz * w0), (x1 + nx * w1, z1 + nz * w1), (x1 - nx * w1, z1 - nz * w1),
               (x0 - nx * w0, z0 - nz * w0)], 0.03, mat, y=y, bevel=0.0, name='bolt')


# ------------------------------------------------------------------ 레이저 소총 (긴 저격 결 + 가는 마젠타 빛줄기)
def arm_laser():
    ch = chrome('lr', slope=0.12)
    body = paint(VIOLET, 'lrbody', panel=(0.3, 0.012, 0.1))
    dark = paint('#2c2366', 'lrdark', gloss=0.5, panel=(0.1, 0.012))
    strip = paint(MAGENTA, 'lrstrip')
    at(0.0, 0.3)
    tube([(0.2, 0.07, 0.07), (1.45, 0.055, 0.055), (1.7, 0.045, 0.045)], ch)
    # 총열 덮개 (앞이 낮아지는 쐐기)
    hull([(0.1, -0.11, 0.18), (0.1, 0.11, 0.18), (0.1, -0.11, 0.44), (0.1, 0.11, 0.44),
          (1.05, -0.07, 0.24), (1.05, 0.07, 0.24), (1.05, -0.07, 0.36), (1.05, 0.07, 0.36)], body, name='shroud')
    # 몸 (쐐기)
    hull([(-0.82, -0.13, 0.12), (-0.82, 0.13, 0.12), (-0.72, -0.12, 0.48), (-0.72, 0.12, 0.48),
          (0.15, -0.13, 0.12), (0.15, 0.13, 0.12), (0.15, -0.12, 0.48), (0.15, 0.12, 0.48)], body, name='recv')
    box((1.4, 0.02, 0.035), loc=(-0.2, -0.135, 0.3), mat=strip, bevel=0.0)
    # 조준경 (크롬 관 + 청록 렌즈)
    at(0.0, 0.64)
    tube([(-0.5, 0.075, 0.075), (-0.35, 0.06, 0.06), (0.05, 0.06, 0.06), (0.18, 0.085, 0.085)], ch)
    cyl(0.07, 0.02, loc=(0.19, 0, 0.64), axis='X', mat=light(CYAN, '#ffffff', 'lrlens', 0.4, width=0.2), n=24)
    for x in (-0.3, 0.0):
        box((0.06, 0.06, 0.12), loc=(x, 0, 0.53), mat=ch, bevel=0.0)
    # 개머리 (뒤로 각진 판, 가운데 뚫린 듯 어두운 판) + 손잡이
    prism([(-0.8, 0.46), (-1.5, 0.36), (-1.56, 0.02), (-1.42, -0.04), (-1.0, 0.12), (-0.8, 0.14)], 0.18, dark,
          name='stock')
    if not BOARD:
        prism([(-1.08, 0.3), (-1.36, 0.26), (-1.38, 0.1), (-1.12, 0.18)], 0.2, flatc('#0b0716'), name='stockhole')
    prism([(-0.55, 0.14), (-0.32, 0.14), (-0.44, -0.38), (-0.68, -0.34)], 0.16, dark, name='grip')
    # 전지 (몸 아래 빛나는 관)
    at(0.0, 0.06)
    tube([(-0.22, 0.07, 0.07), (0.1, 0.07, 0.07)], light(MAGENTA, '#ffe0f4', 'lrcell', 0.45, width=0.12))
    # 빛줄기
    L = 0.8 if BOARD else 1.7
    bm = beam(MAGENTA, '#ffffff', 'lrbeam', axis='X', a0=1.75 + L * 0.5, a1=1.75 + L, width=0.35)
    at(0.0, 0.3)
    tube([(1.7, 0.045, 0.045), (1.75 + L, 0.035, 0.035)], bm, n=20)
    ball((1.76, 0, 0.3), 0.075, light(MAGENTA, '#ffffff', 'lrmuz', 0.35, width=0.25))


# ------------------------------------------------------------------ 냉동총 (위에 냉각 통 · 팔각 나팔 · 얼음 빛 원뿔)
def arm_freezegun():
    ch = chrome('fz', slope=0.1)
    chc = chrome('fzc', tint='#b8ecff', amt=0.55)
    body = paint('#2a86b4', 'fzbody', panel=(0.3, 0.012, 0.1))
    dark = paint('#1f2a6a', 'fzdark', gloss=0.5)
    at(0.0, 0.3)
    hull([(-0.62, -0.17, 0.04), (-0.62, 0.17, 0.04), (-0.7, -0.15, 0.48), (-0.7, 0.15, 0.48),
          (0.38, -0.16, 0.1), (0.38, 0.16, 0.1), (0.3, -0.15, 0.5), (0.3, 0.15, 0.5)], body, name='body')
    tube([(0.3, 0.12, 0.12), (0.9, 0.1, 0.1)], ch)
    for x in (0.48, 0.6, 0.72):
        cyl(0.18, 0.045, loc=(x, 0, 0.3), axis='X', mat=chc, n=8, smooth=False)
    # 팔각 나팔 + 빛 입
    cyl(0.12, 0.26, loc=(1.0, 0, 0.3), axis='X', mat=chc, n=8, r2=0.32, smooth=False)
    cyl(0.29, 0.02, loc=(1.135, 0, 0.3), axis='X', mat=light(CYAN, '#ffffff', 'fzmouth', 0.3, width=0.5), n=8)
    # 위 냉각 통 (빛나는 유리 관 + 크롬 마개 + 받침)
    at(0.0, 0.7)
    tube([(-0.5, 0.12, 0.12), (0.18, 0.12, 0.12)], light(CYAN, ICE, 'fztank', 0.45, width=0.15))
    for x in (-0.54, 0.22):
        cyl(0.15, 0.08, loc=(x, 0, 0.7), axis='X', mat=ch, n=24)
    for x in (-0.36, 0.04):
        box((0.08, 0.1, 0.14), loc=(x, 0, 0.55), mat=ch, bevel=0.0)
    # 손잡이 · 뒤 지느러미
    prism([(-0.5, 0.06), (-0.26, 0.06), (-0.38, -0.5), (-0.62, -0.46)], 0.2, dark, name='grip')
    if not BOARD:
        prism([(-0.62, 0.5), (-0.9, 0.5), (-1.08, 0.82), (-0.94, 0.82)], 0.04, ch, name='fin')
    # 얼음 빛 원뿔 + 얼음 조각
    L = 0.85 if BOARD else 1.5
    bm = beam(CYAN, '#ffffff', 'fzbeam', axis='X', a0=1.14 + L * 0.35, a1=1.14 + L, width=0.3)
    at(0.0, 0.3)
    tube([(1.14, 0.22, 0.22), (1.14 + L * 0.5, 0.36, 0.36), (1.14 + L, 0.48, 0.48)], bm, n=32)
    if not BOARD:
        ice = chrome('fzice', tint='#d6f6ff', amt=0.7)
        for k, (x, z, s) in enumerate(((1.6, 0.5, 0.09), (1.9, 0.12, 0.07), (2.25, 0.58, 0.06), (1.45, 0.08, 0.06))):
            hull([(x - s, 0, z), (x + s, 0, z), (x, -s * 0.6, z + s * 1.6), (x, -s * 0.6, z - s * 1.6),
                  (x, s * 0.6, z)], ice, name='ice')


# ------------------------------------------------------------------ 펄스 소총 (마젠타 불펍 + 세 줄로 나가는 청록 펄스)
def arm_g_pulse():
    ch = chrome('pr', slope=0.12)
    body = paint(MAGENTA, 'prbody', panel=(0.28, 0.012, 0.1))
    dark = paint('#2c2366', 'prdark', gloss=0.5)
    at(0.0, 0.3)
    hull([(-0.95, -0.13, 0.06), (-0.95, 0.13, 0.06), (-0.88, -0.12, 0.5), (-0.88, 0.12, 0.5),
          (0.55, -0.12, 0.16), (0.55, 0.12, 0.16), (0.3, -0.11, 0.5), (0.3, 0.11, 0.5)], body, name='body')
    prism([(-0.5, 0.5), (-0.45, 0.68), (0.22, 0.68), (0.27, 0.5), (0.14, 0.5), (0.12, 0.6), (-0.33, 0.6),
           (-0.36, 0.5)], 0.08, ch, name='handle')
    tube([(0.5, 0.08, 0.08), (1.0, 0.07, 0.07)], ch)
    ring = light(CYAN, '#ffffff', 'prring', 0.4, width=0.2)
    for x in (0.72, 0.83, 0.94):
        cyl(0.12, 0.03, loc=(x, 0, 0.3), axis='X', mat=ring, n=24)
    prism([(-0.15, 0.08), (0.04, 0.08), (-0.06, -0.4), (-0.24, -0.36)], 0.16, dark, name='grip')
    prism([(-0.75, 0.08), (-0.5, 0.08), (-0.52, -0.34), (-0.74, -0.3)], 0.14, ch, name='mag')
    n = 2 if BOARD else 3
    pm = light(CYAN, '#ffffff', 'prb', 0.45, width=0.3)
    for k in range(n):
        x = 1.35 + 0.5 * k
        at(0.0, 0.3)
        tube([(x - 0.24, 0.01, 0.01), (x - 0.06, 0.075, 0.075), (x + 0.1, 0.065, 0.065), (x + 0.17, 0.01, 0.01)], pm,
             n=20)


# ------------------------------------------------------------------ 초신성 (흰 심 별 + 가시 빛살 + 기운 충격 고리)
def arm_m_supernova():
    ball((0, 0, 0), 0.55, light(ORANGE, '#ffffff', 'snc', 0.5, width=0.5), n=32)
    K = 8 if BOARD else 12
    for i in range(K):
        a = math.radians(i * 360 / K + 15)
        L = (1.65 if i % 2 == 0 else 1.05) * (0.85 if BOARD else 1.0)
        w = 0.15 if i % 2 == 0 else 0.11
        if BOARD:
            w *= 1.3
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa, ca
        m = light(MAGENTA if i % 2 == 0 else ORANGE, PINK if i % 2 == 0 else '#ffd2a8', 'snsp%d' % (i % 2), 0.5, width=0.12)
        hull([(ca * 0.35 + nx * w, -0.05, sa * 0.35 + nz * w), (ca * 0.35 - nx * w, -0.05, sa * 0.35 - nz * w),
              (ca * L, -0.02, sa * L), (ca * 0.35, -0.1, sa * 0.35), (ca * 0.35, 0.02, sa * 0.35)], m, name='spike')
    torus(1.05, 0.045 if not BOARD else 0.07, loc=(0, 0, 0), rot=(72, 0, 18),
          mat=light(CYAN, ICE, 'snring', 0.5, width=0.1), n=48, m=8, name='ring')
    if not BOARD:
        # 앞 아래 타 들어가는 행성 (어두운 칠, 별 쪽 가장자리만 빛)
        ball((-0.95, -1.2, -0.95), 0.42, paint('#2a2470', 'planet', gloss=0.3), n=28)


# ------------------------------------------------------------------ 레이저 그물 (오벨리스크 둘 + 가로 빛줄 일곱)
def arm_m_lasergrid():
    ch = chrome('lg', slope=0.1, panel=(0.3, 0.010, 0.1))
    base = paint(VIOLET, 'lgbase', panel=(0.24, 0.010))
    em = light(CYAN, '#ffffff', 'lgem', 0.4, width=0.25)
    H = 2.0
    for sx in (-1, 1):
        x = sx * 1.0
        hull([(x - 0.2, -0.2, 0), (x + 0.2, -0.2, 0), (x - 0.2, 0.2, 0), (x + 0.2, 0.2, 0),
              (x - 0.09, -0.09, H), (x + 0.09, -0.09, H), (x - 0.09, 0.09, H), (x + 0.09, 0.09, H)], ch, name='pylon')
        hull([(x - 0.11, -0.11, H), (x + 0.11, -0.11, H), (x - 0.11, 0.11, H), (x + 0.11, 0.11, H),
              (x, 0, H + 0.32)], base, name='cap')
        hull([(x - 0.3, -0.3, -0.12), (x + 0.3, -0.3, -0.12), (x - 0.3, 0.3, -0.12), (x + 0.3, 0.3, -0.12),
              (x - 0.22, -0.22, 0.1), (x + 0.22, -0.22, 0.1), (x - 0.22, 0.22, 0.1), (x + 0.22, 0.22, 0.1)], base,
             name='foot')
    zs = [0.3 + 0.25 * k for k in range(7)] if not BOARD else [0.35 + 0.42 * k for k in range(4)]
    r = 0.03 if not BOARD else 0.05
    for k, z in enumerate(zs):
        m = light(CYAN if k % 2 == 0 else MAGENTA, '#ffffff', 'lgl%d' % (k % 2), 0.5, width=0.3)
        _C[0], _C[1] = 0.0, z
        tube([(-0.95, r, r), (0.95, r, r)], m, n=12)
        for sx in (-1, 1):
            cyl(0.05 if not BOARD else 0.07, 0.04, loc=(sx * (1.0 - 0.13 + 0.06 * (H - z) / H), 0, z), axis='X',
                mat=em, n=12)


# ------------------------------------------------------------------ 이온 광선 (위성: 세운 날개 판 둘 + 방사기 + 번개 튀는 빔)
def arm_r_ion():
    ch = chrome('ion', slope=0.1, panel=(0.3, 0.010, 0.1))
    pnl = paint('#3d2bb0', 'ionpanel', gloss=0.6, panel=(0.14, 0.012, 0.05), dark='#0c0722')
    at(0.0, 0.0)
    cyl(0.3, 0.7, loc=(-0.2, 0, 0), axis='X', mat=ch, n=8, smooth=False)
    cyl(0.24, 0.08, loc=(-0.6, 0, 0), axis='X', mat=pnl, n=8, smooth=False)
    # 날개 판 (위 · 아래로 세움) + 버팀대
    for sg in (1, -1):
        z0, z1 = sg * 0.38, sg * (1.35 if not BOARD else 1.1)
        box((0.04, 0.04, abs(z1 - z0) + 0.1), loc=(-0.2, 0, (z0 + z1) / 2), mat=ch, bevel=0.0)
        zz0, zz1 = sg * 0.5, sg * (1.45 if not BOARD else 1.2)
        prism([(-0.55, zz0), (0.15, zz0), (0.15, zz1), (-0.55, zz1)], 0.04, pnl, y=0.06, name='panel')
    # 방사기: 앞으로 가늘어지는 크롬 + 빛 고리
    tube([(0.12, 0.2, 0.2), (0.55, 0.13, 0.13), (0.95, 0.08, 0.08)], ch)
    rg = light(CYAN, '#ffffff', 'ionring', 0.4, width=0.2)
    for x in ((0.45, 0.62, 0.79) if not BOARD else (0.5, 0.75)):
        cyl(0.18, 0.035, loc=(x, 0, 0), axis='X', mat=rg, n=24)
    # 빔 + 번개
    L = 0.9 if BOARD else 1.7
    bm = beam(CYAN, '#ffffff', 'ionbeam', axis='X', a0=1.0 + L * 0.55, a1=1.0 + L, width=0.4)
    tube([(0.95, 0.1, 0.1), (1.0 + L, 0.08, 0.08)], bm, n=24)
    zm = light(MAGENTA, '#ffffff', 'ionzap', 0.5, width=0.3)
    zaps = [[(1.3, 0.05), (1.4, 0.3), (1.33, 0.38), (1.5, 0.62)], [(1.7, -0.05), (1.78, -0.3), (1.7, -0.36), (1.88, -0.6)],
            [(2.1, 0.05), (2.2, 0.26), (2.14, 0.32), (2.3, 0.48)]]
    for zp in (zaps if not BOARD else [[(1.25, 0.05), (1.36, 0.32), (1.28, 0.4), (1.46, 0.66)],
                                       [(1.45, -0.05), (1.56, -0.3), (1.48, -0.38), (1.66, -0.62)]]):
        bolt(zp, 0.04 if not BOARD else 0.06, zm)


# ------------------------------------------------------------------ 플라즈마 커터 (짧은 공구 몸 + 짧고 굵은 날 불꽃 + 불똥)
def arm_r_cutter():
    ch = chrome('ct', slope=0.15)
    gun = paint('#3a3550', 'ctbody', gloss=0.6, panel=(0.2, 0.012, 0.08), dark='#0c0820')
    warn = paint(ORANGE, 'ctwarn', gloss=0.5)
    at(0.0, 0.3)
    tube([(-0.6, 0.15, 0.15), (0.2, 0.15, 0.15)], ch, n=24)
    hull([(-0.15, -0.2, 0.1), (-0.15, 0.2, 0.1), (-0.15, -0.2, 0.52), (-0.15, 0.2, 0.52),
          (0.32, -0.15, 0.16), (0.32, 0.15, 0.16), (0.32, -0.15, 0.44), (0.32, 0.15, 0.44)], gun, name='guard')
    box((0.4, 0.02, 0.05), loc=(0.08, -0.205, 0.44), mat=warn, bevel=0.0)
    # 노즐 (길게 가늘어짐) + 고리
    tube([(0.3, 0.11, 0.11), (0.62, 0.08, 0.08), (0.9, 0.045, 0.045)], ch)
    for x in (0.4, 0.5):
        cyl(0.13, 0.03, loc=(x, 0, 0.3), axis='X', mat=gun, n=6, smooth=False)
    # 손잡이 · 뒤 가스 통 · 호스
    prism([(-0.42, 0.16), (-0.18, 0.16), (-0.3, -0.38), (-0.52, -0.34)], 0.18, gun, name='grip')
    cyl(0.11, 0.42, loc=(-0.62, 0, 0.0), rot=(0, 70, 0), axis='X', mat=chrome('ctank', tint='#ffc6ea', amt=0.4), n=20)
    # 날 불꽃 (짧고 굵음, 끝이 뾰족)
    L = 0.6 if BOARD else 0.75
    bm = beam(MAGENTA, '#ffffff', 'ctblade', axis='X', a0=0.9 + L * 0.6, a1=0.92 + L, width=0.45)
    tube([(0.9, 0.05, 0.05), (1.02, 0.1, 0.1), (0.92 + L, 0.012, 0.012)], bm, n=24)
    ball((0.93, 0, 0.3), 0.06, light(PINK, '#ffffff', 'ctmuz', 0.35, width=0.3))
    if not BOARD:
        sp = light(ORANGE, '#fff2d6', 'ctspark', 0.5, width=0.3)
        for (x, z, a, Ls) in ((1.45, 0.12, -35, 0.22), (1.55, 0.2, -60, 0.18), (1.35, 0.05, -80, 0.2),
                              (1.62, 0.36, 20, 0.14), (1.28, 0.0, -110, 0.16)):
            r = math.radians(a)
            bolt([(x, z), (x + math.cos(r) * Ls, z + math.sin(r) * Ls)], 0.018, sp)


# ------------------------------------------------------------------ 번개 정령 (빛 결정 심 + 크롬 날개 셋 + 마젠타 번개)
def arm_sl_spark():
    ch = chrome('spk', slope=0.15)
    core = light(CYAN, '#e8fbff', 'skcore', 0.5, width=0.12)
    # 길쭉한 결정 (여덟 면)
    hull([(0, 0, 0.82), (0, 0, -0.82), (0.3, 0, 0), (-0.3, 0, 0), (0, 0.3, 0), (0, -0.3, 0),
          (0.2, 0.2, 0.25), (-0.2, -0.2, 0.25), (0.2, -0.2, -0.25), (-0.2, 0.2, -0.25)], core, name='core')
    # 크롬 날개 셋: 결정을 둘러싼 갈고리 판 (120° 씩)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa, ca

        def P(r, t):
            return (ca * r + nx * t, sa * r + nz * t)
        prism([P(0.45, -0.1), P(0.62, -0.18), P(1.0, 0.18), P(0.86, 0.32), P(0.7, 0.1), P(0.5, 0.06)], 0.05, ch,
              y=0.04, name='blade')
    torus(0.52, 0.03 if not BOARD else 0.05, loc=(0, 0, 0), rot=(68, 0, 0), mat=ch, n=40, m=8, name='halo')
    # 번개 (결정에서 바깥으로)
    zm = light(MAGENTA, PINK, 'skzap', 0.5, width=0.12)
    bolts = [[(0.2, 0.3), (0.55, 0.5), (0.48, 0.62), (0.95, 0.9)], [(-0.2, -0.3), (-0.6, -0.45), (-0.52, -0.6), (-1.0, -0.8)],
             [(0.25, -0.2), (0.7, -0.3), (0.64, -0.46), (1.12, -0.55)], [(-0.22, 0.25), (-0.62, 0.32), (-0.58, 0.48), (-1.0, 0.6)]]
    for b in (bolts if not BOARD else bolts[:2]):
        bolt(b, 0.045 if not BOARD else 0.065, zm, y=-0.12)


WEAPONS = {
    'arm_plasma': (arm_plasma, (6, 16), NAVY),
    'arm_a_galaxy': (arm_a_galaxy, (-12, 26), NAVY),
    'arm_r_hyper': (arm_r_hyper, (10, 22), NAVY, 32),
    'arm_drone': (arm_drone, (58, 12), NAVY),
    'arm_laser': (arm_laser, (6, 16), NAVY, 10 if BOARD else 0),
    'arm_freezegun': (arm_freezegun, (8, 20), NAVY),
    'arm_g_pulse': (arm_g_pulse, (6, 18), NAVY, 8 if BOARD else 0),
    'arm_m_supernova': (arm_m_supernova, (6, 0), NAVY),
    'arm_m_lasergrid': (arm_m_lasergrid, (10, 14), NAVY),
    'arm_r_ion': (arm_r_ion, (12, 22), NAVY),
    'arm_r_cutter': (arm_r_cutter, (6, 18), NAVY),
    'arm_sl_spark': (arm_sl_spark, (6, 10), NAVY),
}



# ===================================================================== 12-05 다시 배정 (옮겨 온 무기 일곱)
import bpy
from mathutils import Matrix, Vector
from rig import limb


def _snap():
    return {o.name for o in bpy.context.scene.objects}


def _move(before, ry=0.0, rz=0.0, rx=0.0, pivot=(0, 0, 0), loc=None, s=1.0):
    """before 뒤에 만든 메시만 pivot 둘레로 돌리고 (loc 로) 옮김."""
    pv = Vector(pivot)
    M = (Matrix.Translation(Vector(loc if loc is not None else pivot)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
         @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X')
         @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-pv))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def _shard(c, s, mat, ang=0.0, name='shard'):
    """뾰족한 여덟 면 결정 (XZ 에서 ang 방향으로 길쭉)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    x, y, z = c
    return hull([(x + ca * s * 1.8, y, z + sa * s * 1.8), (x - ca * s * 0.9, y, z - sa * s * 0.9),
                 (x - sa * s * 0.55, y, z + ca * s * 0.55), (x + sa * s * 0.55, y, z - ca * s * 0.55),
                 (x, y - s * 0.55, z), (x, y + s * 0.55, z)], mat, name=name)


# ------------------------------------------------------------------ 중력 폭탄 (빛나는 보라 구체 + 크롬 띠 · 꼬리 날개, 아래로 짓누르는 중력 고리)
def arm_whale():
    ch = chrome('gb', slope=0.1)
    chv = chrome('gbv', tint='#c9b4ff', amt=0.45)
    core = light('#7a3cff', '#f4ecff', 'gbcore', 0.3, width=0.1)
    R = 0.62
    ball((0, 0, 0), R, core, n=40)
    # 적도 띠 (굵은 크롬 고리) + 자오선 띠 둘 (구를 꽉 쥔 쇠틀)
    torus(R * 1.02, 0.07, loc=(0, 0, 0), rot=(0, 0, 0), mat=ch, n=48, m=12, name='belt')
    for rz in (25, -55):
        torus(R * 1.01, 0.035, loc=(0, 0, 0), rot=(90, 0, rz), mat=chv, n=48, m=8, name='mer')
    # 꼬리 (위: 아래로 떨어짐): 크롬 목 + 십자 날개 넷 (각진 판)
    vtube((0.0, 0.0), [(R * 0.82, 0.22), (R + 0.18, 0.16), (R + 0.55, 0.12), (R + 0.62, 0.15)], ch, name='neck')
    for k in range(4):
        a = math.radians(45 + 90 * k)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(0.10, R + 0.10), (0.10, R + 0.72), (0.42, R + 0.95), (0.46, R + 0.55)]
        hull([(ca * u - sa * 0.02, sa * u + ca * 0.02, z) for u, z in pts] +
             [(ca * u + sa * 0.02, sa * u - ca * 0.02, z) for u, z in pts], ch, name='fin')
    # 코 (아래): 짧은 크롬 꼭지
    vtube((0.0, 0.0), [(-R * 0.86, 0.2), (-R - 0.1, 0.12), (-R - 0.2, 0.04)], chv, name='nose')
    # 짓누르는 중력 고리 (아래로 갈수록 납작하고 넓게)
    rings = ((-R - 0.42, 0.62, 0.05), (-R - 0.78, 0.92, 0.035), (-R - 1.08, 1.18, 0.025)) if not BOARD else \
        ((-R - 0.34, 0.66, 0.065),)
    for k, (z, rr, w) in enumerate(rings):
        torus(rr, w, loc=(0, 0, z), rot=(0, 0, 0), mat=light(MAGENTA if k % 2 == 0 else '#a070ff', '#ffffff',
                                                                'gbr%d' % (k % 2), 0.5, width=0.15),
              n=56, m=8, name='gring')


# ------------------------------------------------------------------ 냉각포 (낮은 육각 받침 + 가파르게 든 짧은 포 + 얼음 포탄)
def arm_t_frostshell():
    ch = chrome('fs', slope=0.1)
    chc = chrome('fsc', tint='#b8ecff', amt=0.55)
    shell = paint('#dceefa', 'fsbody', gloss=0.9, panel=(0.24, 0.010, 0.08), dark='#1a2a5a')
    cool = light(CYAN, '#ffffff', 'fscool', 0.45, width=0.2)
    # 받침: 낮은 육각 판 + 위로 좁아지는 포탑
    cyl(0.95, 0.22, loc=(0, 0, -0.62), mat=paint('#5a6fb8', 'fsbase', gloss=0.6, panel=(0.2, 0.01)), n=6,
        smooth=False, r2=0.85)
    cyl(0.62, 0.42, loc=(0, 0, -0.32), mat=shell, n=6, smooth=False, r2=0.5)
    # 포 (X 를 따라 만들고 48° 들어 올림)
    b0 = _snap()
    at(0.0, 0.0)
    tube([(-0.55, 0.36, 0.36), (-0.2, 0.40, 0.40), (0.35, 0.36, 0.36), (0.55, 0.30, 0.30)], shell, n=32)
    for x in ((0.62, 0.76, 0.90) if not BOARD else (0.66, 0.86)):
        cyl(0.36, 0.06, loc=(x, 0, 0), axis='X', mat=chc, n=8, smooth=False)
    tube([(0.55, 0.26, 0.26), (1.05, 0.24, 0.24), (1.18, 0.30, 0.30)], ch, n=32)
    cyl(0.25, 0.02, loc=(1.19, 0, 0), axis='X', mat=cool, n=32)
    tube([(-0.45, 0.405, 0.405), (0.05, 0.405, 0.405)], cool, n=32)          # 빛나는 냉각 띠
    _move(b0, ry=-48, pivot=(0, 0, 0), loc=(-0.05, 0, 0.0))
    # 크롬 멍에 (포 옆 귀)
    prism([(-0.35, -0.12), (0.30, -0.12), (0.18, 0.28), (-0.22, 0.28)], 0.1, ch, y=-0.46, name='yoke')
    # 얼음 포탄 (날아가는 결정) + 서리 꼬리
    ice = chrome('fsice', tint='#d6f6ff', amt=0.7)
    if BOARD:
        _shard((1.12, 0, 1.18), 0.16, ice, ang=48)
        return
    _shard((1.55, 0, 1.75), 0.18, ice, ang=40)
    bm = beam(CYAN, '#ffffff', 'fstrail', axis='Z', a0=1.6, a1=0.95, width=0.3)
    loft([((0.86, 0, 0.98), 0.03, 0.03), ((1.15, 0, 1.36), 0.07, 0.07), ((1.45, 0, 1.66), 0.09, 0.09)], bm, n=16,
         smooth=True, axis='Z', name='trail')
    for (x, z, s) in ((1.0, 1.45, 0.05), (1.3, 1.25, 0.04), (0.82, 1.2, 0.035)):
        _shard((x, -0.05, z), s, ice, ang=60)


# ------------------------------------------------------------------ 전기포 (테슬라 코일 감은 포 + 꼭대기 방전 고리 + 번개 포탄)
def arm_t_shockshell():
    ch = chrome('ss', slope=0.1)
    chm = chrome('ssm', tint='#ffc6ea', amt=0.5)
    gun = paint(GUN, 'ssbody', gloss=0.6, panel=(0.22, 0.012, 0.08), dark='#0c0820')
    warn = paint(ORANGE, 'sswarn', gloss=0.5)
    zap = light(MAGENTA, PINK, 'sszap', 0.5, width=0.12)
    # 받침: 각진 두 단 + 기둥
    hull([(-0.85, -0.5, -0.95), (0.7, -0.5, -0.95), (-0.85, 0.5, -0.95), (0.7, 0.5, -0.95),
          (-0.6, -0.38, -0.62), (0.45, -0.38, -0.62), (-0.6, 0.38, -0.62), (0.45, 0.38, -0.62)], gun, name='base')
    box((1.2, 0.02, 0.06), loc=(-0.08, -0.47, -0.8), mat=warn, bevel=0.0)
    cyl(0.2, 0.5, loc=(-0.1, 0, -0.38), mat=ch, n=24)
    # 포: 굵은 뒤 몸통 (마젠타 감은 코일) + 가는 앞 포신
    b0 = _snap()
    at(0.0, 0.0)
    tube([(-0.9, 0.30, 0.30), (-0.2, 0.32, 0.32), (0.1, 0.26, 0.26)], gun, n=32)
    for k in range(5 if not BOARD else 3):
        x = -0.75 + k * (0.17 if not BOARD else 0.28)
        torus(0.34, 0.045, loc=(x, 0, 0), rot=(0, 90, 0), mat=chm, n=32, m=8, name='coil')
    tube([(0.1, 0.14, 0.14), (1.05, 0.11, 0.11)], ch, n=24)
    for x in (0.55, 0.85):
        cyl(0.17, 0.05, loc=(x, 0, 0), axis='X', mat=chm, n=24)
    ball((1.12, 0, 0), 0.1, light(MAGENTA, '#ffffff', 'ssmuz', 0.35, width=0.25))
    # 꼭대기 방전 고리 (테슬라 토로이드) + 막대
    cyl(0.04, 0.4, loc=(-0.45, 0, 0.45), mat=ch, n=12)
    torus(0.26, 0.085, loc=(-0.45, 0, 0.68), mat=ch, n=40, m=12, name='toroid')
    _move(b0, ry=-14, pivot=(0, 0, 0), loc=(0, 0, 0.0))
    # 번개: 토로이드 위 + 포구 앞 포탄
    if BOARD:
        bolt([(-0.25, 0.75), (-0.05, 0.98), (-0.18, 1.05), (0.08, 1.3)], 0.06, zap, y=-0.1)
        return
    for b in ([(-0.2, 0.82), (0.0, 1.05), (-0.12, 1.12), (0.12, 1.42)],
              [(-0.75, 0.88), (-0.95, 1.1), (-0.85, 1.18), (-1.1, 1.4)],
              [(-0.6, 0.35), (-0.45, 0.55), (-0.55, 0.6)]):
        bolt(b, 0.045, zap, y=-0.4)
    # 날아가는 번개 포탄 (빛 구슬 + 사방 번개)
    c = (1.75, 0.55)
    ball((c[0], -0.1, c[1]), 0.14, light(MAGENTA, '#ffffff', 'ssball', 0.4, width=0.3))
    for a in (20, 110, 200, 290):
        r = math.radians(a)
        bolt([(c[0] + math.cos(r) * 0.12, c[1] + math.sin(r) * 0.12),
              (c[0] + math.cos(r + 0.4) * 0.28, c[1] + math.sin(r + 0.4) * 0.28),
              (c[0] + math.cos(r) * 0.42, c[1] + math.sin(r) * 0.42)], 0.03, zap, y=-0.15)


# ------------------------------------------------------------------ 웜홀 (안으로 빨려 드는 빛 고리 터널 + 흰 심)
def _wpath(t):
    """터널 가운데 (Z 를 따라 만들고 나중에 X 로 90° 눕힘: z=-깊이, y=높이)."""
    return (math.sin(t * 2.2) * 0.3 * t, -0.22 * t, -(0.15 + t * 2.6))


def _wr(t):
    return 1.25 * (1 - t) ** 1.35 + 0.1


def arm_m_wormhole():
    K = 9 if not BOARD else 5
    wall = paint('#3a2a90', 'whwall', gloss=0.4, dark='#07041a', wgrad=0.2)
    b0 = _snap()
    for i in range(K):
        t = i / (K - 1)
        c = _wpath(t)
        col = MAGENTA if i % 2 == 0 else CYAN
        w = (0.075 if not BOARD else 0.11) * (1 - 0.55 * t)
        torus(_wr(t), w, loc=c, mat=light(col, '#ffffff', 'whr%d' % (i % 2), 0.5, width=0.12), n=56, m=8,
              name='ring')
        if i < K - 1:
            t2 = (i + 1) / (K - 1)
            loft([(_wpath(t2), _wr(t2), _wr(t2)), (c, _wr(t), _wr(t))], wall, n=48, smooth=True, axis='Z', cap=False,
                 name='wall')
    ball(_wpath(1.0)[:2] + (_wpath(1.0)[2] - 0.1,), 0.16, light('#ffffff', '#ffffff', 'whcore', 0.5, width=0.6))
    _move(b0, rx=90)
    if BOARD:
        return
    # 빨려 드는 크롬 조각 · 별빛 줄 (입구 바깥에서 안으로)
    ch = chrome('whd', slope=0.2)
    for k, (x, z, s, a) in enumerate(((-1.55, 0.95, 0.09, -30), (1.6, -0.75, 0.08, 150), (1.35, 1.15, 0.06, -140),
                                      (-1.4, -1.05, 0.07, 40))):
        _shard((x, -0.2, z), s, ch, ang=a)
        r = math.radians(a)
        x1, z1 = x - math.cos(r) * 0.7, z - math.sin(r) * 0.7
        tr = light(PINK, '#ffffff', 'whtr', 0.5, width=0.3)
        limb((x, -0.2, z), (x1, -0.2, z1), 0.025, 0.004, tr, n=8, name='streak')


# ------------------------------------------------------------------ 로켓 썰매 (낮고 긴 주황 썰매 + 굵은 로켓 + 긴 불꽃)
def arm_c_rocketcart():
    ch = chrome('rc', slope=0.12, panel=(0.34, 0.010, 0.1))
    body = paint('#d0582a', 'rcbody', gloss=0.85, panel=(0.3, 0.012, 0.08), dark='#2a0c1a')
    dark = paint('#2c2366', 'rcdark', gloss=0.5)
    canopy = light(CYAN, '#e8fbff', 'rccan', 0.55, width=0.1)
    at(0.0, 0.0)
    # 몸: 앞이 낮고 뾰족한 쐐기
    hull([(-1.15, -0.32, -0.12), (-1.15, 0.32, -0.12), (-1.15, -0.28, 0.32), (-1.15, 0.28, 0.32),
          (0.9, -0.22, -0.12), (0.9, 0.22, -0.12), (0.3, -0.2, 0.26), (0.3, 0.2, 0.26),
          (1.55, -0.04, -0.06), (1.55, 0.04, -0.06)], body, name='body')
    box((2.3, 0.02, 0.05), loc=(0.15, -0.31, 0.06), mat=paint(MAGENTA, 'rcstrip'), bevel=0.0)
    # 조종석 덮개 (청록 빛 유리, 뒤로 젖힘)
    hull([(-0.55, -0.16, 0.28), (-0.55, 0.16, 0.28), (0.25, -0.12, 0.25), (0.25, 0.12, 0.25),
          (-0.35, -0.1, 0.5), (-0.35, 0.1, 0.5), (-0.65, -0.08, 0.42), (-0.65, 0.08, 0.42)], canopy, name='canopy')
    # 썰매 날 둘 (앞이 위로 말림) + 버팀대
    for y in (-0.3, 0.3):
        pts = [(-1.3, -0.38), (1.15, -0.38), (1.45, -0.32), (1.62, -0.16), (1.58, -0.1), (1.4, -0.25), (1.15, -0.31),
               (-1.3, -0.31)]
        prism(pts, 0.06, ch, y=y, name='runner')
        for x in (-0.8, 0.0, 0.75):
            box((0.06, 0.05, 0.24), loc=(x, y, -0.22), mat=ch, bevel=0.0)
    # 등 위 지느러미 (뒤로 젖힘)
    prism([(-0.75, 0.3), (-1.05, 0.3), (-1.4, 0.85), (-1.22, 0.85)], 0.05, ch, name='fin')
    # 뒤 로켓 (굵은 크롬 관 + 종 모양 노즐)
    tube([(-1.65, 0.27, 0.27), (-1.15, 0.3, 0.3), (-0.6, 0.27, 0.27)], ch, n=32)
    tube([(-1.62, 0.24, 0.24), (-1.82, 0.30, 0.30), (-1.95, 0.38, 0.38)], dark, n=32)
    cyl(0.33, 0.02, loc=(-1.94, 0, 0), axis='X', mat=light(ORANGE, '#fff4d8', 'rcmouth', 0.3, width=0.4), n=32)
    # 불꽃 (뒤로 길게, 끝 사라짐)
    L = 1.0 if BOARD else 2.1
    fl = beam(ORANGE, '#fff4d8', 'rcflame', axis='X', a0=-1.95 - L * 0.4, a1=-1.95 - L, width=0.4)
    tube([(-1.95, 0.34, 0.34), (-1.95 - L * 0.35, 0.3, 0.3), (-1.95 - L, 0.05, 0.05)], fl, n=32)
    if not BOARD:
        fl2 = beam(MAGENTA, '#ffd0ea', 'rcflame2', axis='X', a0=-2.1 - L * 0.3, a1=-2.1 - L * 0.9, width=0.2)
        tube([(-2.0, 0.42, 0.42), (-2.0 - L * 0.5, 0.36, 0.36), (-2.0 - L * 0.9, 0.06, 0.06)], fl2, n=32)


# ------------------------------------------------------------------ 칼날 원반 (갈고리 날 여덟 단 크롬 원반 + 청록 심, 위에서 비스듬히)
def arm_sp_frisbee():
    ch = chrome('fb', slope=0.3, wgrad=0.4)
    chm = chrome('fbm', tint='#ffc6ea', amt=0.45, slope=0.3)
    hub = light(CYAN, '#ffffff', 'fbhub', 0.3, width=0.08)
    # 원반 (XY 평면, 가운데 두툼)
    loft([((0, 0, -0.06), 0.82, 0.82), ((0, 0, 0.0), 0.86, 0.86), ((0, 0, 0.06), 0.7, 0.7), ((0, 0, 0.11), 0.42, 0.42)],
         ch, n=64, smooth=True, axis='Z', name='disc')
    # 갈고리 날 여덟 (돌아가는 쪽으로 휜 삼각 판)
    K = 8
    for k in range(K):
        a = 2 * math.pi * k / K

        def P(r, da):
            return (math.cos(a + da) * r, math.sin(a + da) * r)
        pts = [P(0.78, -0.18), P(1.32, 0.06), P(1.18, 0.12), P(0.84, 0.2)]
        prism(pts, 0.05, chm if k % 2 else ch, plane='XY', y=0.0, name='blade')
    # 마젠타 고리 + 청록 심
    torus(0.56, 0.035, loc=(0, 0, 0.08), mat=light(MAGENTA, PINK, 'fbring', 0.5, width=0.1), n=48, m=8, name='ring')
    cyl(0.31, 0.06, loc=(0, 0, 0.08), mat=ch, n=40)
    loft([((0, 0, 0.1), 0.26, 0.26), ((0, 0, 0.17), 0.2, 0.2), ((0, 0, 0.2), 0.1, 0.1)],
         chrome('fbhubc', tint='#9fe8ff', amt=0.6, slope=0.3), n=40, smooth=True, axis='Z', name='hubc')
    cyl(0.085, 0.04, loc=(0, 0, 0.2), mat=hub, n=24)
    if BOARD:
        return
    # 도는 결: 날 끝 뒤를 따르는 빛 호 셋
    tr = light(CYAN, '#ffffff', 'fbarc', 0.5, width=0.3)
    for k in range(3):
        a0 = 2 * math.pi * k / 3 + 0.4
        pts = []
        for i in range(12):
            aa = a0 - i / 11 * 1.1
            pts.append((math.cos(aa) * 1.45, math.sin(aa) * 1.45, 0.0))
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            r0 = 0.035 * (1 - i / 11) + 0.004
            limb(p0, p1, r0, r0 * 0.9, tr, n=8, name='arc')


# ------------------------------------------------------------------ 탐사 드론 (금박 육각 몸 + 큰 접시 안테나 + 긴 붐 + 아래 레이저 눈)
def arm_sl_alien():
    gold = paint('#c8962e', 'alg', gloss=0.95, panel=(0.16, 0.012, 0.06), dark='#2a1408')
    ch = chrome('al', slope=0.15)
    dish = chrome('aldish', tint='#e6f7ff', amt=0.3, slope=0.25)
    las = light('#7dff5a', '#f0ffe8', 'allas', 0.45, width=0.25)
    # 육각 몸 (금박) + 위아래 크롬 테
    cyl(0.5, 0.55, loc=(0, 0, 0), mat=gold, n=6, smooth=False)
    for z in (0.3, -0.3):
        cyl(0.53, 0.06, loc=(0, 0, z), mat=ch, n=6, smooth=False)
    # 큰 접시 안테나 (왼쪽 위를 봄): 오목 접시 + 가운데 뿔
    b0 = _snap()
    loft([((0, 0, 0.0), 0.06, 0.06), ((0, 0, 0.12), 0.45, 0.45), ((0, 0, 0.2), 0.75, 0.75), ((0, 0, 0.24), 0.86, 0.86)],
         dish, n=48, smooth=True, axis='Z', cap=True, name='dish')
    cyl(0.025, 0.55, loc=(0, 0, 0.42), mat=ch, n=10)
    ball((0, 0, 0.7), 0.05, ch, n=12)
    _move(b0, ry=-30, rx=42, pivot=(0, 0, 0), loc=(-0.12, 0, 0.42))
    # 긴 붐 (가는 크롬 막대 + 끝 장치)
    booms = [((0.45, -0.05, 0.1), (1.7, -0.25, 0.55)), ((-0.4, 0.05, -0.15), (-1.45, 0.2, -0.75)),
             ((0.3, -0.1, -0.25), (1.05, -0.3, -1.0))]
    for k, (p0, p1) in enumerate(booms if not BOARD else booms[:2]):
        limb(p0, p1, 0.025 if not BOARD else 0.04, 0.02 if not BOARD else 0.035, ch, n=6, name='boom')
        if k == 0:
            ball(p1, 0.08 if not BOARD else 0.11, paint(MAGENTA, 'altip'), n=16)
        elif k == 1:
            cyl(0.1, 0.16, loc=p1, mat=gold, n=6, smooth=False)
    # 태양 전지 판 (옆으로 하나)
    if not BOARD:
        hull([(-0.55, -0.02, 0.05), (-0.55, 0.02, 0.05), (-1.2, -0.02, 0.32), (-1.2, 0.02, 0.32),
              (-0.55, -0.02, -0.12), (-0.55, 0.02, -0.12), (-1.2, -0.02, 0.15), (-1.2, 0.02, 0.15)],
             paint('#3d2bb0', 'alpanel', gloss=0.6, panel=(0.1, 0.012, 0.05), dark='#0c0722'), name='panel')
    # 아래 레이저 눈 (크롬 통 + 초록 렌즈) + 빛줄기 (오른쪽 아래로)
    b1 = _snap()
    cyl(0.14, 0.3, loc=(0, 0, 0), axis='X', mat=ch, n=24)
    cyl(0.1, 0.02, loc=(0.16, 0, 0), axis='X', mat=las, n=24)
    L = 0.7 if BOARD else 1.5
    bm = beam('#7dff5a', '#eaffe0', 'albeam', axis='X', a0=0.2 + L * 0.5, a1=0.2 + L, width=0.12)
    at(0.0, 0.0)
    at(0.0, 0.0)
    tube([(0.17, 0.05, 0.05), (0.2 + L, 0.035, 0.035)], bm, n=16)
    _move(b1, ry=30, pivot=(0, 0, 0), loc=(0.15, -0.1, -0.42))


WEAPONS.update({
    'arm_whale': (arm_whale, (8, 12), NAVY),
    'arm_t_frostshell': (arm_t_frostshell, (12, 24), NAVY),
    'arm_t_shockshell': (arm_t_shockshell, (10, 22), NAVY),
    'arm_m_wormhole': (arm_m_wormhole, (12, 18), NAVY),
    'arm_c_rocketcart': (arm_c_rocketcart, (6, 14), NAVY),
    'arm_sp_frisbee': (arm_sp_frisbee, (52, 8), NAVY),
    'arm_sl_alien': (arm_sl_alien, (12, 26), NAVY),
})


# ===================================================================== 12-07 2차 공통 연출 (판 컷: 대상만, 투명 배경)
# 이 그림체 무기가 낸 탄 · 광선 · 폭발 · 연기 · 충격 고리. 에어브러시 결: 흰 심 -> 마젠타 · 청록 빛, 남보라 바림 연기.
from style_retrosf import ORANGE as _ORANGE


# ------------------------------------------------------------------ 탄: 플라즈마 탄 (둥근 머리 오른쪽, 뒤로 가늘어지는 꼬리)
def fx_shot_retrosf():
    at(0.0, 0.0)
    m = light(MAGENTA, PINK, 'fxshot', 0.4, width=0.05)
    tube([(-0.9, 0.012, 0.012), (-0.55, 0.06, 0.05), (-0.15, 0.15, 0.13), (0.25, 0.22, 0.2), (0.45, 0.2, 0.19),
          (0.58, 0.13, 0.12), (0.64, 0.04, 0.04)], m, n=28)
    # 흰 심 (앞, 머리 쪽이 굵게)
    at(-0.25, 0.01)
    tube([(-0.5, 0.008, 0.008), (-0.1, 0.035, 0.03), (0.3, 0.085, 0.075), (0.48, 0.07, 0.06), (0.56, 0.02, 0.02)],
         light('#ffffff', '#ffffff', 'fxshotc', 0.5, width=0.5), n=20)


# ------------------------------------------------------------------ 광선: 흰 심 -> 마젠타 빛 관 한 토막 (좌우는 잘린 끝)
def fx_beam_retrosf():
    at(0.0, 0.0)
    tube([(-1.2, 0.3, 0.3), (1.2, 0.3, 0.3)], beam(MAGENTA, PINK, 'fxbeam', axis='X', a0=50.0, a1=51.0,
                                                   width=0.05), n=32)
    at(-0.35, 0.0)
    tube([(-1.2, 0.07, 0.07), (1.2, 0.07, 0.07)], light('#ffffff', '#ffffff', 'fxbeamc', 0.5, width=0.5), n=20)


# ------------------------------------------------------------------ 폭발: 흰 심 불덩이 + 마젠타 · 주황 빛 가시 + 뒤 남보라 연기 덩이
def fx_boom_retrosf():
    at(0.0, 0.0)
    smoke = paint('#6a4ac0', 'fxbsm', gloss=0.0)
    for k in range(7):
        a = math.radians(k * 360 / 7 + 10)
        r = 0.34 + 0.06 * (k % 2)
        ball((math.cos(a) * 0.55, 0.3, math.sin(a) * 0.55), r, smoke, n=20)
    for i in range(8):
        a = math.radians(i * 45 + 22)
        L = 1.1 if i % 2 == 0 else 0.8
        w = 0.15 if i % 2 == 0 else 0.11
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa, ca
        mm = light(MAGENTA if i % 2 == 0 else _ORANGE, PINK if i % 2 == 0 else '#ffd2a8', 'fxbsp%d' % (i % 2), 0.5,
                   width=0.12)
        hull([(ca * 0.3 + nx * w, -0.1, sa * 0.3 + nz * w), (ca * 0.3 - nx * w, -0.1, sa * 0.3 - nz * w),
              (ca * L, -0.08, sa * L), (ca * 0.3, -0.16, sa * 0.3), (ca * 0.3, -0.04, sa * 0.3)], mm, name='spike')
    ball((0, -0.2, 0), 0.36, light(_ORANGE, '#ffffff', 'fxbcore', 0.4, width=0.3), n=32)


# ------------------------------------------------------------------ 연기: 남보라 에어브러시 연기 덩이 넷
def fx_smoke_retrosf():
    sm = paint('#7262b4', 'fxsm', gloss=0.0)
    for k, (x, z, r) in enumerate(((-0.42, -0.1, 0.42), (0.4, -0.14, 0.38), (0.0, 0.24, 0.5), (0.52, 0.3, 0.28))):
        ball((x, 0.05 * k, z), r, sm, n=24)


# ------------------------------------------------------------------ 충격 고리: 정면에서 본 청록 빛 고리 (흰 심, 굵기 = 반지름 13%)
def fx_ring_retrosf():
    torus(1.0, 0.065, loc=(0, 0, 0), rot=(90, 0, 0), mat=light(CYAN, '#7fe6f7', 'fxring', 0.4, width=0.05), n=72, m=12,
          name='ring')
    torus(0.995, 0.02, loc=(0, -0.07, 0), rot=(90, 0, 0), mat=light('#ffffff', '#ffffff', 'fxringc', 0.5, width=0.5),
          n=72, m=8, name='ringc')


WEAPONS.update({
    'fx_shot_retrosf': (fx_shot_retrosf, (0, 0), NAVY),
    'fx_beam_retrosf': (fx_beam_retrosf, (0, 0), NAVY),
    'fx_boom_retrosf': (fx_boom_retrosf, (0, 0), NAVY),
    'fx_smoke_retrosf': (fx_smoke_retrosf, (0, 0), NAVY),
    'fx_ring_retrosf': (fx_ring_retrosf, (0, 0), NAVY),
})
