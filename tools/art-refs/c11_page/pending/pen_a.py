

# ===================================================================== c11 5차 (12-05 전부 굽기): 남은 펜 무기
# 카드 컷 = 대상 + 땅 그림자 · 먹 튐 · 움직임 선, 판 컷 (BOARD) = 대상만 굵게.
def _bolt(p0, d, L, segs, r, mat, rnd, jag=0.13):
    """흰 번개 획 (종이빛). 판 컷에서는 윤곽 없이 굵게."""
    pts = [Vector(p0)]
    d = Vector(d).normalized()
    side = d.cross(Vector((0, 1, 0))).normalized()
    for i in range(segs):
        pts.append(pts[-1] + d * (L / segs) + side * rnd.uniform(-1, 1) * L * jag)
    o_ = tube3(pts, [r * (1 - 0.7 * i / segs) for i in range(segs + 1)], mat, n=5, name='bolt')
    if BOARD:
        o_['noline'] = True
    return pts


def _wheel(cx, y, cz, R, rim, hub, spokes=12, rr=0.04):
    """옆에서 본 바퀴살 바퀴 (XZ 면)."""
    torus(R, rr, (cx, y, cz), rot=(90, 0, 0), mat=rim, n=36, m=6)
    torus(R - rr * 1.6, rr * 0.6, (cx, y, cz), rot=(90, 0, 0), mat=rim, n=36, m=5)
    cyl(R * 0.16, 0.12, (cx, y, cz), axis='Y', mat=hub, n=12, bevel=0.01)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        limb((cx + math.cos(a) * R * 0.14, y, cz + math.sin(a) * R * 0.14),
             (cx + math.cos(a) * (R - rr), y, cz + math.sin(a) * (R - rr)), rr * 0.55, rr * 0.4, rim, n=5)


# ------------------------------------------------------------------ 사냥용 산탄총 (공이치기 둘, 호두나무 개머리)
def arm_shotgun():
    iron = toon('hiron', '#8a8780', kind='metal', spec=0.5)
    iron2 = toon('hiron2', '#5f5c57', kind='metal', spec=0.4)
    plate = toon('hplate', '#c4bfb3', kind='metal', tex=0.6, spec=0.6, band=False)
    walnut = toon('hwal', '#8d8174', kind='fur', tex=1.5)
    hole = toon('hhole', INK, flag='ink', ao=False)
    leather = toon('hleather', '#7a7066', kind='leather')
    zc = 0.5
    # 총열 둘 (위아래) + 위 띠
    for dz in (0.075, -0.075):
        cyl(0.075, 1.72, (1.06, 0, zc + dz), axis='X', mat=iron, n=14)
        cyl(0.048, 0.02, (1.925, -0.0, zc + dz), axis='X', mat=hole, n=12)
    box((1.64, 0.035, 0.035), (1.08, 0, zc + 0.16), mat=iron2, bevel=0.006)
    ball((1.88, 0, zc + 0.19), 0.022, plate, n=8, rings=5)
    # 총열 끝 띠 + 멜빵 고리
    cyl(0.16 * 0.62, 0.05, (1.5, 0, zc), axis='X', mat=iron2, n=12, bevel=0.005) if False else None
    # 앞 손잡이 (나무)
    prism([(0.30, zc - 0.07), (1.0, zc - 0.10), (1.06, zc - 0.16), (0.98, zc - 0.23), (0.34, zc - 0.23)], 0.16,
          walnut, bevel=0.025)
    # 기관부 (밝은 쇠 판, 새긴 소용돌이)
    box((0.38, 0.18, 0.32), (0.12, 0, zc - 0.05), mat=plate, bevel=0.02)
    prism([(-0.26, zc + 0.03), (0.14, zc + 0.05), (0.2, zc - 0.12), (-0.24, zc - 0.17)], 0.02, plate, y=-0.1,
          bevel=0.004)
    if not BOARD:
        _stroke(spline([(-0.16, -0.115, zc - 0.02), (-0.06, -0.115, zc + 0.01), (0.04, -0.115, zc - 0.04),
                        (-0.02, -0.115, zc - 0.1), (-0.1, -0.115, zc - 0.07)], 3), 0.008, hole)
    # 공이치기 둘 (귀처럼 젖힘)
    for y in (-0.06, 0.06):
        horn((-0.1, y, zc + 0.04), (-0.22, y, zc + 0.27), 0.04, iron2, bend=(-0.06, 0, 0.0), n=5, segs=4)
    # 개머리 (호두나무)
    stock = [(-0.04, zc + 0.1), (-0.32, zc + 0.06), (-0.52, zc - 0.03), (-1.12, zc - 0.07), (-1.17, zc - 0.11),
             (-1.13, zc - 0.5), (-0.88, zc - 0.42), (-0.46, zc - 0.29), (-0.3, zc - 0.27), (-0.1, zc - 0.21)]
    prism(stock, 0.16, walnut, bevel=0.03)
    prism([(-1.13, zc - 0.07), (-1.19, zc - 0.09), (-1.19, zc - 0.5), (-1.13, zc - 0.5)], 0.17, iron2, bevel=0.006)
    # 방아쇠울 · 방아쇠 둘
    torus(0.095, 0.017, (0.02, 0, zc - 0.29), rot=(90, 0, 0), mat=iron2, sq=1.4, n=12)
    for x in (-0.01, 0.06):
        horn((x, 0, zc - 0.2), (x - 0.03, 0, zc - 0.33), 0.017, iron2, n=4, segs=2)
    if not BOARD:
        # 가죽 멜빵 (늘어짐)
        sp = spline([(1.32, -0.06, zc - 0.17), (0.8, -0.1, zc - 0.5), (0.0, -0.12, zc - 0.62),
                     (-0.8, -0.1, zc - 0.48)], 4)
        tube3(sp, 0.026, leather, n=6)
        # 총구 연기 (먹 획)
        for k in range(3):
            _stroke(spline([(1.98, -0.1, zc + 0.08 * (k - 1)), (2.15, -0.1, zc + 0.1 * (k - 1) + 0.05),
                            (2.3, -0.1, zc + 0.14 * (k - 1))], 3), 0.014, hole)


# ------------------------------------------------------------------ 개틀링 (크랭크 돌리는 19세기 기관총, 바퀴 포가)
def arm_gatling():
    brass = toon('gbrass', '#cfc9bb', kind='metal', spec=0.6, tex=0.7)
    iron = toon('giron', '#7d7a73', kind='metal', spec=0.5)
    iron2 = toon('giron2', '#5b5853', kind='metal', spec=0.3)
    wood = toon('gwood', '#958a7c', kind='fur', tex=1.3)
    hole = toon('ghole', INK, flag='ink', ao=False)
    zc = 1.06
    # 총열 여섯 (축 둘레)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        y, z = math.cos(a) * 0.12, zc + math.sin(a) * 0.12
        cyl(0.04, 1.42, (0.86, y, z), axis='X', mat=iron, n=8)
        cyl(0.024, 0.02, (1.575, y, z), axis='X', mat=hole, n=8)
    cyl(0.05, 1.42, (0.86, 0, zc), axis='X', mat=iron2, n=8)
    # 고리판 셋
    for x, r in ((1.46, 0.19), (0.86, 0.18), (0.22, 0.21)):
        cyl(r, 0.06, (x, 0, zc), axis='X', mat=brass, n=20, bevel=0.008)
    # 뒤 놋쇠 통 + 꼭지 + 리벳
    box((0.56, 0.44, 0.46), (-0.1, 0, zc), mat=brass, bevel=0.035)
    ball((-0.43, 0, zc), 0.075, brass, n=10, rings=6)
    for x in (-0.3, 0.1):
        for z in (zc - 0.15, zc + 0.15):
            cyl(0.022, 0.03, (x, -0.225, z), axis='Y', mat=iron2, n=6, smooth=False)
    # 탄창 (위로 꽂힌 상자)
    box((0.16, 0.11, 0.46), (0.02, 0, zc + 0.45), rot=(0, -8, 0), mat=iron2, bevel=0.01)
    # 크랭크 (카메라 쪽)
    cyl(0.04, 0.1, (-0.08, -0.27, zc), axis='Y', mat=iron2, n=8)
    box((0.05, 0.04, 0.34), (-0.08, -0.31, zc - 0.14), rot=(0, 18, 0), mat=iron, bevel=0.01)
    cyl(0.035, 0.18, (-0.13, -0.38, zc - 0.29), axis='Y', mat=wood, n=8)
    # 포가: 멍에 · 굴대 · 꼬리 들보
    box((0.42, 0.34, 0.22), (0.3, 0, zc - 0.27), mat=wood, bevel=0.02)
    cyl(0.04, 0.96, (0.3, 0, 0.47), axis='Y', mat=iron2, n=8)
    prism([(0.24, 0.62), (0.42, 0.6), (0.42, 0.44), (-0.6, 0.18), (-1.3, 0.02), (-1.36, 0.1), (-0.6, 0.32)], 0.2,
          wood, bevel=0.02)
    box((0.12, 0.24, 0.06), (-1.3, 0, 0.03), mat=iron2, bevel=0.01)
    # 바퀴 (먼 쪽 · 가까운 쪽)
    if not BOARD:
        _wheel(0.3, 0.44, 0.47, 0.47, wood, iron2)
    _wheel(0.3, -0.44, 0.47, 0.47, wood, iron2, rr=0.045 if not BOARD else 0.06)
    if not BOARD:
        # 총구 불 (먹 획 · 별) + 땅
        for k in range(5):
            a = math.radians(-40 + k * 20)
            _stroke([(1.62, -0.1, zc), (1.62 + math.cos(a) * 0.22, -0.1, zc + math.sin(a) * 0.22),
                     (1.62 + math.cos(a) * 0.42, -0.1, zc + math.sin(a) * 0.42)], 0.018, hole)
        ground(-1.5, 1.9, -0.7, 0.6)


# ------------------------------------------------------------------ 번개총 (테슬라식 코일 총)
def arm_teslagun():
    brass = toon('tbrass', '#d6d0c2', kind='metal', spec=0.6, tex=0.5, band=False)
    iron = toon('tiron', '#77746d', kind='metal', spec=0.4)
    copper = toon('tcop', '#a29c90', kind='metal', tex=0.6, spec=0.4, band=False)
    wood = toon('twood', '#8e8477', kind='fur', tex=1.4)
    glass = toon('tglass', '#ece8de', ao=False)
    hole = toon('thole', INK, flag='ink', ao=False)
    arc = toon('tarc', '#ffffff', flag='white', ao=False)
    rnd = random.Random(3)
    zc = 0.5
    # 손잡이 (나무, 뒤로 기울어짐) + 쇠 밑동
    prism([(-0.26, zc - 0.06), (0.0, zc - 0.06), (-0.12, zc - 0.66), (-0.38, zc - 0.66)], 0.15, wood, bevel=0.03)
    box((0.3, 0.17, 0.06), (-0.25, 0, zc - 0.68), mat=iron, bevel=0.01)
    # 몸통 (배불뚝 원통) + 코일 고리
    loft([((x, 0, zc), r, r) for x, r in ((-0.42, 0.1), (-0.3, 0.15), (0.0, 0.17), (0.34, 0.15), (0.46, 0.1))],
         iron, n=14, smooth=True)
    for k in range(7 if not BOARD else 4):
        x = -0.2 + k * (0.08 if not BOARD else 0.13)
        o_ = torus(0.175, 0.024 if not BOARD else 0.035, (x, 0, zc), rot=(0, 90, 0), mat=copper, n=20, m=5)
    # 뒤 냉각 날개
    for k in range(3):
        slab([(-0.42 - k * 0.0, zc + 0.05), (-0.58, zc + 0.2 - k * 0.12), (-0.62, zc + 0.12 - k * 0.12),
              (-0.44, zc - 0.02)], 0.03, brass, y=-0.02 + k * 0.02, inset=0.2)
    # 위 유리 전구 (안에 필라멘트)
    cyl(0.06, 0.1, (0.02, 0, zc + 0.19), mat=brass, n=10)
    ball((0.02, 0, zc + 0.34), 0.13, glass, n=14, rings=8)
    _stroke([(-0.04, -0.13, zc + 0.26), (0.0, -0.13, zc + 0.4), (0.04, -0.13, zc + 0.28), (0.08, -0.13, zc + 0.4)],
            0.012, hole)
    # 총구: 놋쇠 깔때기 + 갈퀴 셋
    cyl(0.12, 0.2, (0.56, 0, zc), axis='X', r2=0.06, mat=brass, n=14)
    for dz in (-1, 0, 1):
        horn((0.62, 0, zc + dz * 0.07), (1.02, 0, zc + dz * 0.2), 0.035, iron, bend=(0.0, 0, dz * 0.1), n=5, segs=5)
        ball((1.02, 0, zc + dz * 0.2), 0.04, brass, n=8, rings=5)
    # 방아쇠
    torus(0.08, 0.016, (-0.02, 0, zc - 0.24), rot=(90, 0, 0), mat=iron, sq=1.3, n=12)
    horn((0.0, 0, zc - 0.14), (-0.04, 0, zc - 0.28), 0.018, iron, n=4, segs=2)
    # 번개: 갈퀴 끝 사이 + 앞으로 뻗음 (흰 획)
    r0 = 0.07 if BOARD else 0.045
    P = _bolt((1.04, -0.08, zc), (1.0, 0, 0.05), 0.9 if not BOARD else 0.7, 7, r0, arc, rnd)
    _bolt((1.02, -0.08, zc + 0.2), (1.0, 0, -0.1), 0.35, 4, r0 * 0.6, arc, rnd)
    _bolt((1.02, -0.08, zc - 0.2), (1.0, 0, 0.1), 0.35, 4, r0 * 0.6, arc, rnd)
    if not BOARD:
        _bolt(tuple(P[4]), (0.6, 0, -0.8), 0.4, 4, 0.02, arc, rnd)
        _bolt(tuple(P[3]), (0.6, 0, 0.8), 0.35, 4, 0.02, arc, rnd)


# ------------------------------------------------------------------ 슬러그 산탄총 (짧고 투박한 펌프, 굵은 총열)
def arm_g_slug():
    iron = toon('siron', '#7c7972', kind='metal', spec=0.5, tex=1.3)
    iron2 = toon('siron2', '#5a5752', kind='metal', spec=0.3, tex=1.4)
    wood = toon('swood', '#968b7d', kind='fur', tex=1.5)
    rag = toon('srag', '#bab5a9', kind='cloth')
    shell = toon('sshell', '#d9d3c5', kind='metal', tex=0.4, spec=0.5, band=False)
    hull_m = toon('shull', '#8f8a80', kind='cloth', tex=0.8)
    hole = toon('shole', INK, flag='ink', ao=False)
    zc = 0.5
    # 굵은 총열 + 총구 제퇴기 (구멍 줄)
    cyl(0.1, 1.06, (0.6, 0, zc + 0.04), axis='X', mat=iron, n=14)
    cyl(0.125, 0.22, (1.12, 0, zc + 0.04), axis='X', mat=iron2, n=8, smooth=False, bevel=0.01)
    for x in (1.06, 1.12, 1.18):
        box((0.035, 0.02, 0.12), (x, -0.125, zc + 0.04), mat=hole, bevel=0)
    cyl(0.07, 0.02, (1.235, 0, zc + 0.04), axis='X', mat=hole, n=14)
    # 아래 탄창관 + 펌프 손잡이 (홈)
    cyl(0.065, 0.78, (0.48, 0, zc - 0.15), axis='X', mat=iron2, n=10)
    cyl(0.1, 0.4, (0.58, 0, zc - 0.15), axis='X', mat=wood, n=12, smooth=False, bevel=0.01)
    for x in (0.44, 0.52, 0.6, 0.68):
        torus(0.1, 0.014, (x, 0, zc - 0.15), rot=(0, 90, 0), mat=iron2, n=14, m=4)
    # 기관부 (네모 상자, 리벳) + 탄 배출구
    box((0.5, 0.22, 0.4), (-0.12, 0, zc - 0.02), mat=iron2, bevel=0.02)
    box((0.18, 0.02, 0.1), (-0.06, -0.115, zc + 0.04), mat=hole, bevel=0)
    for x in (-0.3, 0.06):
        cyl(0.022, 0.03, (x, -0.12, zc - 0.14), axis='Y', mat=iron, n=6, smooth=False)
    # 권총 손잡이 (넝마 감김) — 개머리는 잘라냄
    prism([(-0.3, zc - 0.18), (-0.1, zc - 0.18), (-0.2, zc - 0.7), (-0.42, zc - 0.7)], 0.15, wood, bevel=0.03)
    for t in (0.3, 0.55):
        z = zc - 0.18 - 0.52 * t
        x = -0.2 - 0.1 * t
        box((0.24, 0.17, 0.07), (x, 0, z), rot=(0, 12, 0), mat=rag, bevel=0.01)
    box((0.12, 0.17, 0.2), (-0.42, 0, zc + 0.0), mat=iron2, bevel=0.01)
    # 방아쇠울
    torus(0.085, 0.017, (-0.03, 0, zc - 0.28), rot=(90, 0, 0), mat=iron2, sq=1.3, n=12)
    horn((-0.02, 0, zc - 0.2), (-0.06, 0, zc - 0.32), 0.018, iron2, n=4, segs=2)
    if not BOARD:
        # 큰 슬러그 탄 하나 (앞에 굴러 있음) + 화약 연기
        cyl(0.11, 0.06, (1.56, -0.1, 0.12), axis='X', mat=shell, n=14, bevel=0.01)
        cyl(0.1, 0.34, (1.76, -0.1, 0.12), axis='X', mat=hull_m, n=14)
        for x in (1.66, 1.78, 1.88):
            torus(0.1, 0.008, (x, -0.1, 0.12), rot=(0, 90, 0), mat=hole, n=14, m=4)
        for k in range(3):
            _stroke(spline([(1.3, -0.1, zc + 0.04 + 0.06 * (k - 1)), (1.48, -0.1, zc + 0.08 * (k - 1) + 0.08),
                            (1.66, -0.1, zc + 0.12 * (k - 1) + 0.04)], 3), 0.016, hole)


# ------------------------------------------------------------------ 아크 건 (코일 소총, 쇠사슬 + 옮는 번개)
def arm_g_arc():
    iron = toon('airon', '#7a776f', kind='metal', spec=0.5)
    iron2 = toon('airon2', '#5a5752', kind='metal', spec=0.3)
    copper = toon('acop', '#a8a296', kind='metal', tex=0.6, spec=0.4, band=False)
    cer = toon('acer', '#e6e1d6', kind='bone', tex=0.5)
    wood = toon('awood', '#8f8578', kind='fur', tex=1.4)
    arc = toon('aarc', '#ffffff', flag='white', ao=False)
    rnd = random.Random(8)
    zc = 0.5
    # 총열 + 감은 코일
    cyl(0.055, 1.3, (0.75, 0, zc), axis='X', mat=iron, n=12)
    for k in range(10 if not BOARD else 6):
        x = 0.2 + k * (0.08 if not BOARD else 0.13)
        torus(0.085, 0.022 if not BOARD else 0.032, (x, 0, zc), rot=(0, 90, 0), mat=copper, n=16, m=5)
    # 위 애자 (흰 사기 접시 쌓음)
    for k in range(3):
        cyl(0.09 - k * 0.012, 0.035, (0.1, 0, zc + 0.16 + k * 0.06), mat=cer, n=14, bevel=0.008)
    ball((0.1, 0, zc + 0.36), 0.045, iron2, n=8, rings=5)
    # 총구: 쇠 집게
    cyl(0.1, 0.1, (1.42, 0, zc), axis='X', mat=iron2, n=10, smooth=False)
    for dz in (-1, 1):
        horn((1.46, 0, zc + dz * 0.06), (1.68, 0, zc + dz * 0.08), 0.03, iron2, bend=(0, 0, -dz * 0.05), n=5, segs=4)
    # 기관부 + 개머리
    box((0.46, 0.2, 0.3), (-0.12, 0, zc - 0.02), mat=iron2, bevel=0.02)
    prism([(-0.32, zc + 0.08), (-1.06, zc - 0.04), (-1.1, zc - 0.38), (-0.84, zc - 0.32), (-0.42, zc - 0.2),
           (-0.3, zc - 0.17)], 0.15, wood, bevel=0.03)
    prism([(-0.22, zc - 0.17), (-0.06, zc - 0.17), (-0.14, zc - 0.5), (-0.3, zc - 0.5)], 0.14, wood, bevel=0.02)
    # 쇠사슬: 총구에서 늘어져 개머리로 감김
    chain3([(1.4, -0.12, zc - 0.08), (1.1, -0.14, zc - 0.42), (0.55, -0.14, zc - 0.5), (0.1, -0.14, zc - 0.3)],
           iron2, R=0.05 if not BOARD else 0.065, r=0.015 if not BOARD else 0.022)
    # 옮는 번개: 총구에서 마디마디 튀어 나감 (마디마다 흰 공)
    r0 = 0.06 if BOARD else 0.04
    p = (1.7, -0.1, zc)
    dirs = ((1.0, 0, 0.3), (1.0, 0, -0.6), (1.0, 0, 0.5)) if not BOARD else ((1.0, 0, 0.3), (1.0, 0, -0.5))
    for d in dirs:
        P = _bolt(p, d, 0.42, 4, r0, arc, rnd, jag=0.2)
        p = tuple(P[-1])
        b_ = ball(p, r0 * 1.2, arc, n=8, rings=5)
        if BOARD:
            b_['noline'] = True
