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


WEAPONS = {
    'arm_plasma': (arm_plasma, (6, 16), NAVY),
    'arm_a_galaxy': (arm_a_galaxy, (-12, 26), NAVY),
    'arm_r_hyper': (arm_r_hyper, (10, 22), NAVY, 32),
    'arm_drone': (arm_drone, (58, 12), NAVY),
}
