

# ===================================================================== 5차 (12-05): 나머지 팝아트 무기 전부
# 4차와 같은 규칙: 카드 컷 = 무기마다 다른 만화 효과 (포구 별 · 탄피 · 속도선 · 점 구름 · 점 원판),
# 판 컷 (BOARD) = 대상만 + 몸에 붙은 작은 효과. 주색은 무기마다 바꿈 (먹 · 쇠 · 노랑 · 빨강 · 청).
def _mats():
    return dict(
        blk=toon('blk', '#111', pal='black', spec=0.45),
        metal=toon('metal', '#c8ccd0', pal='metal', spec=0.65),
        red=toon('red', '#d03a2a', pal='red', spec=0.5),
        yel=toon('yel', '#f0c83a', pal='yellow', spec=0.35),
        blue=toon('blue', '#3a70b0', pal='blue', spec=0.55),
        cream=toon('cream', '#eee', pal='cream', lift=0.1),
        wood=toon('wood', '#a03020', pal='rdots', spec=0.3),
        ywood=toon('ywood', '#e0c070', pal='ydots', spec=0.3),
        hole=toon('hole', '#111', pal='fx_k'),
        fy=toon('fy', '#000', pal='fx_y'), fr=toon('fr', '#000', pal='fx_r'),
        fw=toon('fw', '#000', pal='fx_w'), fk=toon('fk', '#000', pal='fx_k'),
        fbd=toon('fbd', '#000', pal='fx_bd'), frd=toon('frd', '#000', pal='fx_rd'),
    )


def _flash(V, c, R, seed=0, push=-0.3, n=9, white=True):
    """포구 불 (노랑 별 + 빨강 속 + 흰 심)."""
    M = _mats()
    o = (0, 0, 0)
    fxpoly(star(c[0], c[1], R, R * 0.45, n, seed=seed, jit=0.3), o, V, M['fy'], push=push, name='flash')
    fxpoly(star(c[0], c[1], R * 0.6, R * 0.27, n - 2, seed=seed + 1, jit=0.3), o, V, M['fr'], push=push - 0.03,
           name='flash')
    if white:
        fxpoly(star(c[0], c[1], R * 0.3, R * 0.15, 6, seed=seed + 2, jit=0.2), o, V, M['fw'], push=push - 0.06,
               name='flash')['noline'] = True


def _vlines(V, lines, push=1.0, mat=None):
    """세로 속도선: (x, y0, y1, 굵기) — y1 쪽이 굵음."""
    mat = mat or _mats()['fk']
    for x, y0, y1, t in lines:
        fxpoly([(x, y0), (x + t / 2, y1), (x - t / 2, y1)], (0, 0, 0), V, mat, push=push, name='speed')


def _bolt(pts, w, mat, y=0.0, depth=0.05):
    """번개 (XZ 평면 지그재그 띠): pts 중심선, w 굵기 (끝으로 갈수록 가늘게)."""
    L, R = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dz) or 1
        nx, nz = -dz / d, dx / d
        hw = w * (1 - 0.85 * i / (n - 1)) / 2
        L.append((p[0] + nx * hw, p[1] + nz * hw)); R.append((p[0] - nx * hw, p[1] - nz * hw))
    return prism(L + R[::-1], depth, mat, y=y, bevel=0)


def _grip(x0, z0, x1, z1, w, mat, depth=0.13):
    """권총 손잡이 (위 x0 -> 아래 x1)."""
    return prism([(x0 - w / 2, z0), (x0 + w / 2, z0), (x1 + w / 2, z1), (x1 - w / 2, z1)], depth, mat, bevel=0.025)


def _guard(x, z, mat):
    tube([(x + 0.1, z), (x + 0.1, z - 0.13), (x, z - 0.18), (x - 0.12, z - 0.15)], [0.018] * 4, mat, n=6)


# ===================================================================== 기관단총 (톰슨: 원통 탄창 · 지느러미 총열)
V_SMG = (10, 22)


def arm_smg():
    M = _mats()
    blk, metal, wood = M['blk'], M['metal'], M['wood']
    before = _snap()
    box((0.95, 0.17, 0.24), (0.05, 0, 0.0), mat=blk, bevel=0.02)                       # 몸통
    box((0.5, 0.12, 0.08), (0.02, 0, 0.15), mat=blk, bevel=0.01)                        # 위 덮개
    loft([((0.5, 0, 0.04), 0.06, 0.06), ((1.45, 0, 0.04), 0.06, 0.06)], metal, n=12, smooth=True)
    for k in range(9):                                                                   # 냉각 지느러미
        x = 0.55 + k * 0.055
        cyl(0.1, 0.022, (x, 0, 0.04), axis='X', mat=blk if k % 2 else metal, n=12)
    loft([((1.42, 0, 0.04), 0.085, 0.085), ((1.6, 0, 0.04), 0.085, 0.085)], blk, n=12, smooth=True)   # 소염기
    box((0.06, 0.05, 0.08), (1.48, 0, 0.15), mat=blk, bevel=0)                         # 가늠쇠
    box((0.08, 0.06, 0.1), (-0.3, 0, 0.17), mat=blk, bevel=0)
    _grip(0.68, -0.06, 0.64, -0.46, 0.13, wood)                                         # 앞 손잡이
    for dz in (-0.18, -0.28, -0.38):
        o = box((0.02, 0.14, 0.03), (0.74, 0, dz), mat=M['hole'], bevel=0); o['noline'] = True
    _grip(-0.2, -0.08, -0.3, -0.52, 0.15, wood)                                         # 권총 손잡이
    _guard(-0.12, -0.1, metal)
    prism([(-0.4, 0.1), (-0.4, -0.12), (-1.3, -0.34), (-1.36, -0.24), (-1.3, 0.04)], 0.13, wood, bevel=0.025)  # 개머리
    prism([(-1.3, 0.04), (-1.36, -0.24), (-1.42, -0.24), (-1.38, 0.05)], 0.135, blk, bevel=0.01)
    cyl(0.34, 0.2, (0.28, 0, -0.38), axis='Y', mat=blk, n=24)                          # 원통 탄창
    torus(0.31, 0.025, (0.28, -0.1, -0.38), rot=(90, 0, 0), mat=metal, n=24, m=5)
    cyl(0.09, 0.22, (0.28, 0, -0.38), axis='Y', mat=metal, n=12)
    cyl(0.04, 0.05, (0.28, -0.12, -0.38), axis='Y', mat=M['red'], n=8)
    _xf_new(before, ry=-8)
    R = Matrix.Rotation(math.radians(-8), 3, 'Y')
    mz = scr(R @ Vector((1.62, 0, 0.04)), V_SMG)
    if BOARD:
        _flash(V_SMG, (mz[0] + 0.22, mz[1]), 0.3, seed=41)
        return
    _flash(V_SMG, (mz[0] + 0.42, mz[1]), 0.55, seed=41, n=11)
    # 튀는 탄피 (노랑 통) + 작은 움직임 선
    ej = R @ Vector((0.05, 0, 0.2))
    for k, (dx, dz, a) in enumerate(((0.05, 0.42, 30), (0.32, 0.62, -20), (-0.22, 0.7, 70))):
        cyl(0.035, 0.12, (ej.x + dx, -0.15, ej.z + dz), rot=(0, a, 0), mat=M['yel'], n=8)
    speedlines((0, 0, 0), V_SMG, [(-2.0, 0.2, -1.45, 0.05), (-2.1, -0.05, -1.5, 0.06), (-1.9, -0.3, -1.45, 0.045)],
               push=0.8)


# ===================================================================== 미니건 (회전 총열 여섯 · 먹 몸 · 노랑 탄띠)
V_MINI = (12, 22)


def arm_minigun():
    M = _mats()
    blk, metal, yel = M['blk'], M['metal'], M['yel']
    before = _snap()
    for k in range(6):                                                                    # 총열 여섯
        a = math.radians(k * 60 + 15)
        y, z = math.cos(a) * 0.13, math.sin(a) * 0.13
        limb((0.25, y, z), (1.65, y, z), 0.04, 0.04, metal, n=8, smooth=True)
    for x, r in ((0.95, 0.2), (1.55, 0.19)):
        loft([((x - 0.04, 0, 0), r, r), ((x + 0.04, 0, 0), r, r)], blk, n=16, smooth=True)
    cyl(0.07, 1.4, (0.95, 0, 0), axis='X', mat=blk, n=10)
    loft([((-0.6, 0, 0), 0.22, 0.24), ((-0.5, 0, 0), 0.26, 0.28), ((0.2, 0, 0), 0.26, 0.28),
          ((0.3, 0, 0), 0.2, 0.2)], blk, n=16, smooth=True)                               # 몸 (모터)
    loft([((-0.66, 0, 0), 0.15, 0.15), ((-0.58, 0, 0), 0.2, 0.2)], metal, n=14, smooth=True)
    for x in (-0.35, -0.2, -0.05):
        loft([((x - 0.02, 0, 0), 0.27, 0.29), ((x + 0.02, 0, 0), 0.27, 0.29)], metal, n=16, smooth=True)
    tube([(-0.35, 0.28), (-0.3, 0.5), (0.15, 0.5), (0.2, 0.28)], [0.035] * 4, metal, n=8)   # 위 손잡이
    for s in (-1, 1):                                                                        # 뒤 삽 손잡이
        limb((-0.62, s * 0.12, 0.05), (-0.85, s * 0.18, 0.22), 0.04, 0.04, metal, n=6)
        limb((-0.85, s * 0.18, 0.22), (-0.85, s * 0.18, -0.1), 0.06, 0.06, blk, n=8)
    box((0.22, 0.12, 0.14), (-0.15, -0.32, -0.05), mat=yel, bevel=0.02)                    # 노랑 급탄 상자
    # 탄띠: 몸 아래에서 뒤로 늘어짐 (노랑 탄 · 먹 띠)
    pts = [(-0.15, -0.3), (-0.3, -0.5), (-0.55, -0.62), (-0.85, -0.6), (-1.1, -0.48)]
    tube(pts, [0.03] * 5, blk, n=6)
    for i in range(len(pts) - 1):
        for t in (0.15, 0.5, 0.85):
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
            z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
            cyl(0.035, 0.16, (x, -0.02, z), axis='Y', mat=yel, n=8)
    _xf_new(before, ry=-6)
    R = Matrix.Rotation(math.radians(-6), 3, 'Y')
    mz = scr(R @ Vector((1.68, 0, 0)), V_MINI)
    if BOARD:
        _flash(V_MINI, (mz[0] + 0.2, mz[1]), 0.3, seed=51)
        return
    burst((0, 0, 0), V_MINI, 0.8, 0.42, 14, seed=52, push=-0.3, cx=mz[0] + 0.55, cy=mz[1],
          layers=('fx_y', 'fx_r', 'fx_w'), k=0.6)
    speedlines((0, 0, 0), V_MINI, [(mz[0] + 0.9, mz[1] + 0.5, mz[0] + 2.0, 0.06),
                                   (mz[0] + 1.0, mz[1] - 0.45, mz[0] + 2.0, 0.06)], push=0.6)
    fxpoly(cloud(-0.2, 0.0, 1.5, 0.75, 10, seed=7, depth=0.2), (0, 0, 0), V_MINI, M['fbd'], push=2.0, name='cloud')


# ===================================================================== 유탄발사기 (노랑 회전 탄창 · 굵은 먹 총열)
V_GL = (10, 24)


def arm_glauncher():
    M = _mats()
    blk, metal, yel, red = M['blk'], M['metal'], M['yel'], M['red']
    before = _snap()
    loft([((-0.2, 0, -0.05), 0.33, 0.33), ((-0.15, 0, -0.05), 0.36, 0.36), ((0.35, 0, -0.05), 0.36, 0.36),
          ((0.4, 0, -0.05), 0.33, 0.33)], yel, n=6, smooth=False)                         # 회전 탄창 (육각)
    for k in range(6):
        a = math.radians(k * 60)
        cyl(0.075, 0.03, (0.41, math.cos(a) * 0.2, -0.05 + math.sin(a) * 0.2), axis='X', mat=blk, n=10)
    loft([((-0.28, 0, -0.05), 0.2, 0.2), ((-0.2, 0, -0.05), 0.2, 0.2)], metal, n=12, smooth=True)
    box((0.95, 0.16, 0.12), (0.1, 0, 0.36), mat=blk, bevel=0.02)                             # 위 틀
    loft([((0.35, 0, 0.18), 0.15, 0.15), ((1.25, 0, 0.18), 0.15, 0.15)], blk, n=14, smooth=True)   # 총열
    loft([((1.18, 0, 0.18), 0.17, 0.17), ((1.3, 0, 0.18), 0.17, 0.17)], metal, n=14, smooth=True)
    cyl(0.11, 0.02, (1.31, 0, 0.18), axis='X', mat=M['hole'], n=14)
    box((0.12, 0.08, 0.14), (0.55, 0, 0.5), mat=red, bevel=0.02)                             # 조준경 (빨강)
    box((0.3, 0.1, 0.06), (0.55, 0, 0.43), mat=blk, bevel=0)
    _grip(0.85, 0.02, 0.8, -0.36, 0.14, blk)                                                 # 앞 손잡이
    _grip(-0.38, -0.05, -0.48, -0.5, 0.16, blk)
    _guard(-0.3, -0.08, metal)
    for z in (0.3, 0.08):                                                                     # 접이 개머리 (쇠 관)
        limb((-0.4, 0, z), (-1.15, 0, z - 0.04), 0.035, 0.035, metal, n=6)
    prism([(-1.1, 0.4), (-1.25, 0.4), (-1.28, -0.12), (-1.12, -0.12)], 0.16, blk, bevel=0.03)
    _xf_new(before, ry=-10)
    R = Matrix.Rotation(math.radians(-10), 3, 'Y')
    mz = scr(R @ Vector((1.32, 0, 0.18)), V_GL)
    if BOARD:
        _flash(V_GL, (mz[0] + 0.18, mz[1]), 0.26, seed=61, white=False)
        return
    # 날아가는 유탄 (노랑 달걀 + 빨강 띠) + 뒤 연기 점 구름 + 앞 폭발 별
    g = R @ Vector((1.85, 0, 0.18))
    loft([((g.x - 0.18, -0.2, g.z), 0.02, 0.02), ((g.x - 0.12, -0.2, g.z), 0.12, 0.12),
          ((g.x + 0.05, -0.2, g.z), 0.14, 0.14), ((g.x + 0.2, -0.2, g.z), 0.06, 0.06)], yel, n=12, smooth=True)
    loft([((g.x - 0.04, -0.2, g.z), 0.145, 0.145), ((g.x + 0.02, -0.2, g.z), 0.145, 0.145)], red, n=12, smooth=True)
    gc = scr(g, V_GL)
    speedlines((0, 0, 0), V_GL, [(gc[0] - 0.75, gc[1] + 0.1, gc[0] - 0.22, 0.05),
                                 (gc[0] - 0.65, gc[1] - 0.1, gc[0] - 0.22, 0.05)], push=0.4)
    burst((0, 0, 0), V_GL, 0.62, 0.34, 11, seed=63, push=1.4, cx=gc[0] + 0.55, cy=gc[1] + 0.05)
    fxpoly(cloud(gc[0] + 0.5, gc[1] + 0.1, 0.8, 0.6, 8, seed=9, depth=0.3), (0, 0, 0), V_GL, M['fbd'], push=2.0,
           name='cloud')


# ===================================================================== 플라즈마건 (50년대 광선총: 빨강 몸 · 노랑 고리 · 지느러미)
V_PL = (10, 22)


def arm_plasma():
    M = _mats()
    blk, metal, yel, red = M['blk'], M['metal'], M['yel'], M['red']
    before = _snap()
    loft([((-0.62, 0, 0.1), 0.05, 0.05), ((-0.55, 0, 0.1), 0.16, 0.16), ((-0.35, 0, 0.1), 0.27, 0.27),
          ((-0.05, 0, 0.1), 0.3, 0.3), ((0.25, 0, 0.1), 0.22, 0.22), ((0.5, 0, 0.1), 0.1, 0.1)], red, n=16,
         smooth=True)                                                                            # 몸 (물방울)
    loft([((-0.12, 0, 0.1), 0.305, 0.305), ((0.0, 0, 0.1), 0.305, 0.305)], metal, n=16, smooth=True)
    loft([((0.45, 0, 0.1), 0.07, 0.07), ((1.15, 0, 0.1), 0.05, 0.05)], metal, n=12, smooth=True)   # 총열
    for x, r in ((0.62, 0.2), (0.82, 0.16), (1.0, 0.12)):                                       # 고리 셋
        torus(r, 0.03, (x, 0, 0.1), rot=(0, 90, 0), mat=yel, n=20, m=6)
        for a in (90, 210, 330):
            q = math.radians(a)
            limb((x, 0, 0.1), (x, math.cos(q) * r, 0.1 + math.sin(q) * r), 0.012, 0.012, metal, n=4)
    ball((1.2, 0, 0.1), 0.09, glow('tip', '#ffd040'))
    for (pts, plane) in (([(-0.25, 0.35), (-0.52, 0.65), (-0.68, 0.62), (-0.55, 0.3)], 'XZ'),):   # 위 지느러미
        prism(pts, 0.05, yel, bevel=0.008)
    for s in (-1, 1):                                                                            # 옆 지느러미
        prism([(-0.3, s * 0.22), (-0.55, s * 0.5), (-0.7, s * 0.48), (-0.55, s * 0.18)], 0.05, yel, plane='XY',
              y=0.1, bevel=0.008)
    ball((0.05, 0, 0.42), 0.11, M['cream'])                                                     # 유리 돔
    _grip(-0.2, -0.12, -0.35, -0.62, 0.17, blk)
    for dz in (-0.25, -0.35, -0.45):
        o = box((0.18, 0.18, 0.025), (-0.27 - (dz + 0.12) * -0.3, 0, dz), mat=metal, bevel=0); o['noline'] = True
    _guard(-0.08, -0.16, metal)
    _xf_new(before, ry=-8)
    R = Matrix.Rotation(math.radians(-8), 3, 'Y')
    tp = scr(R @ Vector((1.2, 0, 0.1)), V_PL)
    o = (0, 0, 0)
    if BOARD:
        fxpoly(disc2(tp[0] + 0.05, tp[1], 0.16, 16), o, V_PL, M['fw'], push=0.3, name='glow')
        return
    # 앞으로 퍼지는 고리 셋 + 에너지 공 (흰 속 노랑 별) + 뒤 빨강 점 원판
    for i, rr in enumerate((0.22, 0.34, 0.46)):
        arc(o, V_PL, tp[0] + 0.25 + i * 0.3, tp[1], rr, 0.06, -60, 60, M['fk'], push=-0.2)
    fxpoly(star(tp[0] + 1.25, tp[1], 0.4, 0.2, 10, seed=71, jit=0.2), o, V_PL, M['fy'], push=-0.3, name='ball')
    fxpoly(disc2(tp[0] + 1.25, tp[1], 0.17, 20), o, V_PL, M['fw'], push=-0.35, name='ball')
    cx, cy = scr(R @ Vector((0.1, 0, 0.0)), V_PL)
    fxpoly(disc2(cx, cy, 1.0), o, V_PL, M['frd'], push=2.2, name='disc')


# ===================================================================== 네일건 (청 공구 몸 · 쇠 코 · 못 띠)
V_NG = (10, 22)


def arm_nailgun():
    M = _mats()
    blk, metal, yel, blue = M['blk'], M['metal'], M['yel'], M['blue']
    before = _snap()
    prism([(-0.55, 0.42), (0.35, 0.42), (0.55, 0.3), (0.6, 0.05), (0.45, -0.08), (-0.1, -0.08), (-0.4, 0.05),
           (-0.62, 0.25)], 0.32, blue, bevel=0.05)                                                # 몸 (청)
    prism([(-0.2, 0.42), (0.3, 0.42), (0.3, 0.47), (-0.2, 0.47)], 0.2, yel, bevel=0.01)           # 위 노랑 띠
    loft([((0.55, 0, 0.12), 0.09, 0.09), ((1.0, 0, 0.12), 0.07, 0.07), ((1.12, 0, 0.12), 0.05, 0.05)], metal, n=12,
         smooth=True)                                                                              # 쇠 코
    box((0.12, 0.14, 0.2), (1.05, 0, 0.12), mat=blk, bevel=0.02)                                  # 접촉 끝
    prism([(-0.4, 0.08), (-0.18, 0.02), (-0.5, -0.5), (-0.72, -0.44)], 0.2, blk, bevel=0.04)     # 손잡이 (먹 고무)
    for k in range(3):
        o = box((0.02, 0.21, 0.04), (-0.45 - k * 0.07, 0, -0.12 - k * 0.12), rot=(0, -30, 0), mat=metal, bevel=0)
        o['noline'] = True
    _guard(-0.12, -0.08, metal)
    cyl(0.05, 0.12, (-0.66, 0, -0.55), axis='Z', mat=metal, n=8)                                  # 공기 이음
    # 못 띠 (코 아래에서 손잡이 끝으로): 쇠 상자 + 노랑 못 머리 줄
    prism([(0.95, 0.0), (1.0, -0.08), (-0.6, -0.6), (-0.62, -0.5)], 0.12, metal, bevel=0.01)
    for k in range(10):
        t = k / 9
        x = 0.85 + (-0.5 - 0.85) * t
        z = -0.04 + (-0.53 + 0.04) * t
        o = cyl(0.035, 0.02, (x, -0.065, z), axis='Y', mat=yel, n=8); o['noline'] = True
    _xf_new(before, ry=-4)
    R = Matrix.Rotation(math.radians(-4), 3, 'Y')
    tp = R @ Vector((1.12, 0, 0.12))
    o = (0, 0, 0)
    if BOARD:
        _flash(V_NG, scr(R @ Vector((1.2, 0, 0.12)), V_NG), 0.2, seed=81, white=False)
        return
    # 튀어 나가는 못 셋 + 속도선 + 박힌 자리 별
    for k, (dx, dz, a) in enumerate(((0.55, 0.0, 0), (1.15, 0.22, -6), (1.75, -0.12, 4))):
        p = (tp.x + dx, -0.2, tp.z + dz)
        limb((p[0] - 0.3, p[1], p[2]), (p[0] + 0.05, p[1], p[2]), 0.022, 0.022, metal, n=6)
        hull([(p[0] + 0.05, p[1] - 0.02, p[2] + 0.02), (p[0] + 0.05, p[1] + 0.02, p[2] - 0.02),
              (p[0] + 0.05, p[1] - 0.02, p[2] - 0.02), (p[0] + 0.05, p[1] + 0.02, p[2] + 0.02),
              (p[0] + 0.14, p[1], p[2])], metal)
        cyl(0.055, 0.025, (p[0] - 0.31, p[1], p[2]), axis='X', mat=metal, n=10)
        c = scr(p, V_NG)
        speedlines(o, V_NG, [(c[0] - 0.75, c[1], c[0] - 0.35, 0.045)], push=0.3)
    c = scr((tp.x + 2.0, 0, tp.z - 0.12), V_NG)
    burst(o, V_NG, 0.36, 0.17, 9, seed=83, push=0.8, cx=c[0], cy=c[1])
    fxpoly(cloud(0.1, 0.0, 1.2, 0.75, 9, seed=13, depth=0.22), o, V_NG, M['frd'], push=2.2, name='cloud')


# ===================================================================== 냉동총 (크림 몸 · 청 통 · 고드름 · 나팔 방사구)
V_FZ = (12, 22)


def arm_freezegun():
    M = _mats()
    blk, metal, blue, cream = M['blk'], M['metal'], M['blue'], M['cream']
    before = _snap()
    loft([((-0.6, 0, 0.05), 0.18, 0.2), ((-0.45, 0, 0.05), 0.24, 0.26), ((0.3, 0, 0.05), 0.24, 0.26),
          ((0.45, 0, 0.05), 0.16, 0.18)], cream, n=8, smooth=False)                                # 몸 (팔각)
    for x in (-0.3, 0.1):
        loft([((x - 0.03, 0, 0.05), 0.25, 0.27), ((x + 0.03, 0, 0.05), 0.25, 0.27)], blue, n=8, smooth=False)
    loft([((-0.5, 0, 0.42), 0.13, 0.13), ((0.25, 0, 0.42), 0.13, 0.13)], blue, n=14, smooth=True)  # 위 냉매 통
    for x in (-0.5, 0.25):
        ball((x, 0, 0.42), 0.13, blue)
    cyl(0.08, 0.04, (-0.1, -0.13, 0.42), axis='Y', mat=metal, n=14)                               # 계기
    o = box((0.012, 0.01, 0.06), (-0.09, -0.155, 0.43), rot=(0, 30, 0), mat=M['red'], bevel=0); o['noline'] = True
    limb((-0.4, 0, 0.3), (-0.4, 0, 0.22), 0.04, 0.04, metal, n=6)
    limb((0.15, 0, 0.3), (0.15, 0, 0.22), 0.04, 0.04, metal, n=6)
    loft([((0.42, 0, 0.05), 0.08, 0.08), ((0.85, 0, 0.05), 0.08, 0.08), ((1.15, 0, 0.05), 0.24, 0.24),
          ((1.2, 0, 0.05), 0.25, 0.25)], metal, n=16, smooth=True, cap=False)                      # 나팔 방사구
    cyl(0.22, 0.02, (1.19, 0, 0.05), axis='X', mat=blue, n=16)
    for x in (0.6, 0.75):
        torus(0.1, 0.022, (x, 0, 0.05), rot=(0, 90, 0), mat=blue, n=14, m=5)
    for x, L in ((0.55, 0.22), (0.72, 0.14), (0.9, 0.28), (1.08, 0.18), (-0.25, 0.16), (0.05, 0.24)):   # 고드름
        zb = -0.02 if x > 0.5 else -0.2
        hull([(x - 0.045, -0.04, zb), (x + 0.045, -0.04, zb), (x - 0.045, 0.04, zb), (x + 0.045, 0.04, zb),
              (x + 0.01, 0, zb - L)], cream)
    _grip(-0.3, -0.18, -0.42, -0.62, 0.16, blk)
    _guard(-0.18, -0.2, metal)
    _xf_new(before, ry=-6)
    R = Matrix.Rotation(math.radians(-6), 3, 'Y')
    tp = scr(R @ Vector((1.22, 0, 0.05)), V_FZ)
    o = (0, 0, 0)
    if BOARD:
        fxpoly(star(tp[0] + 0.12, tp[1], 0.26, 0.08, 6, seed=91, jit=0.05), o, V_FZ, M['fw'], push=-0.2, name='ice')
        return
    # 냉동 광선: 지그재그 청 띠 + 흰 속, 끝에 얼음 결정 별 (가는 여섯 갈래)
    ray = [(tp[0] + 0.05, tp[1] + 0.2), (tp[0] + 0.45, tp[1] + 0.05), (tp[0] + 0.8, tp[1] + 0.22),
           (tp[0] + 1.2, tp[1] + 0.0), (tp[0] + 1.2, tp[1] - 0.12), (tp[0] + 0.8, tp[1] + 0.06),
           (tp[0] + 0.45, tp[1] - 0.12), (tp[0] + 0.05, tp[1] - 0.2)]
    fxpoly(ray, o, V_FZ, toon('ice_b', '#3a70b0', pal='blue'), push=-0.1, name='ray')
    c = (tp[0] + 1.45, tp[1] - 0.05)
    fxpoly(star(c[0], c[1], 0.55, 0.11, 6, seed=93, jit=0.0), o, V_FZ, M['fw'], push=-0.2, name='crystal')
    fxpoly(star(c[0], c[1], 0.3, 0.07, 6, seed=94, jit=0.0, rot=math.pi / 6), o, V_FZ, M['fw'], push=-0.25,
           name='crystal')
    fxpoly(cloud(0.3, 0.05, 1.5, 0.8, 10, seed=17, depth=0.2), o, V_FZ, M['fbd'], push=2.2, name='cloud')


# ===================================================================== 파쇄 기관총 (루이스: 굵은 냉각 통 · 빨강 원판 탄창 · 양각대)
V_LW = (12, 22)


def arm_popcorn():
    M = _mats()
    blk, metal, red, wood = M['blk'], M['metal'], M['red'], M['wood']
    before = _snap()
    loft([((0.1, 0, 0.05), 0.2, 0.2), ((1.15, 0, 0.05), 0.2, 0.2), ((1.3, 0, 0.05), 0.1, 0.1),
          ((1.55, 0, 0.05), 0.05, 0.05)], metal, n=16, smooth=True)                                # 냉각 통
    for x in (0.3, 0.55, 0.8, 1.05):
        loft([((x - 0.015, 0, 0.05), 0.205, 0.205), ((x + 0.015, 0, 0.05), 0.205, 0.205)], blk, n=16, smooth=True)
    loft([((1.52, 0, 0.05), 0.07, 0.07), ((1.62, 0, 0.05), 0.07, 0.07)], blk, n=12, smooth=True)
    box((0.7, 0.18, 0.26), (-0.22, 0, 0.02), mat=blk, bevel=0.02)                                   # 몸
    cyl(0.42, 0.11, (-0.12, 0, 0.27), mat=red, n=28)                                                 # 원판 탄창
    cyl(0.1, 0.14, (-0.12, 0, 0.29), mat=metal, n=12)
    for k in range(10):
        a = math.radians(k * 36)
        o = box((0.3, 0.025, 0.02), (-0.12 + math.cos(a) * 0.25, math.sin(a) * 0.25, 0.33), rot=(0, 0, k * 36),
                mat=blk, bevel=0)
        o['noline'] = True
    _grip(-0.35, -0.1, -0.45, -0.5, 0.15, wood)
    _guard(-0.27, -0.12, metal)
    prism([(-0.55, 0.12), (-0.55, -0.08), (-1.25, -0.22), (-1.3, 0.0), (-1.22, 0.1)], 0.13, wood, bevel=0.025)
    for s in (-1, 1):                                                                                 # 양각대
        limb((1.2, s * 0.05, -0.1), (1.45, s * 0.32, -0.62), 0.03, 0.025, blk, n=6)
        box((0.1, 0.06, 0.03), (1.47, s * 0.34, -0.63), mat=blk, bevel=0)
    _xf_new(before, ry=-5)
    R = Matrix.Rotation(math.radians(-5), 3, 'Y')
    mz = scr(R @ Vector((1.64, 0, 0.05)), V_LW)
    o = (0, 0, 0)
    if BOARD:
        _flash(V_LW, (mz[0] + 0.18, mz[1]), 0.28, seed=101)
        return
    _flash(V_LW, (mz[0] + 0.35, mz[1]), 0.45, seed=101)
    # 파편 넷: 맞은 자리 한 점에서 네 갈래로 튀는 작은 별 + 각진 파편 + 선
    hc = (mz[0] + 1.35, mz[1] + 0.05)
    fxpoly(star(hc[0], hc[1], 0.2, 0.09, 7, seed=102), o, V_LW, M['fw'], push=-0.2, name='hit')
    for k, a in enumerate((50, 140, 220, 320)):
        q = math.radians(a)
        c = (hc[0] + math.cos(q) * 0.55, hc[1] + math.sin(q) * 0.45)
        fxpoly([(hc[0] + math.cos(q) * 0.15, hc[1] + math.sin(q) * 0.12),
                (c[0] - math.sin(q) * 0.03, c[1] + math.cos(q) * 0.03),
                (c[0] + math.sin(q) * 0.03, c[1] - math.cos(q) * 0.03)], o, V_LW, M['fk'], push=0.1, name='frag')
        fxpoly(star(c[0], c[1], 0.2, 0.09, 7, seed=103 + k, jit=0.35), o, V_LW, M['fy'], push=-0.2, name='frag')
        fxpoly(star(c[0], c[1], 0.1, 0.05, 6, seed=113 + k), o, V_LW, M['fr'], push=-0.25, name='frag')


# ===================================================================== 자동 산탄총 (먹 몸 · 노랑 나무 · 빨강 탄 다섯)
V_SG = (10, 24)


def arm_g_autoshot():
    M = _mats()
    blk, metal, red, yw = M['blk'], M['metal'], M['red'], M['ywood']
    before = _snap()
    box((0.75, 0.17, 0.3), (-0.05, 0, 0.0), mat=blk, bevel=0.02)                                    # 몸
    loft([((0.3, 0, 0.08), 0.06, 0.06), ((1.55, 0, 0.08), 0.06, 0.06)], metal, n=12, smooth=True)   # 총열
    loft([((0.3, 0, -0.06), 0.055, 0.055), ((1.4, 0, -0.06), 0.055, 0.055)], blk, n=12, smooth=True)  # 관 탄창
    loft([((1.5, 0, 0.08), 0.075, 0.075), ((1.6, 0, 0.08), 0.075, 0.075)], blk, n=12, smooth=True)
    prism([(0.4, -0.12), (0.95, -0.12), (0.98, 0.06), (0.4, 0.06)], 0.2, yw, bevel=0.03)             # 앞 손받침
    for x in (0.52, 0.62, 0.72, 0.82):
        o = box((0.02, 0.21, 0.14), (x, 0, -0.03), mat=M['hole'], bevel=0); o['noline'] = True
    _grip(-0.25, -0.12, -0.36, -0.5, 0.15, blk)
    _guard(-0.17, -0.14, metal)
    prism([(-0.42, 0.14), (-0.42, -0.12), (-1.25, -0.3), (-1.3, -0.16), (-1.25, 0.1)], 0.14, yw, bevel=0.03)  # 개머리
    prism([(-1.25, 0.1), (-1.3, -0.16), (-1.25, -0.3), (-1.36, -0.3), (-1.36, 0.1)], 0.145, blk, bevel=0.01)
    for k in range(5):                                                                                # 옆 탄 다섯
        x = -0.3 + k * 0.1
        cyl(0.04, 0.2, (x, -0.1, 0.0), axis='Z', mat=red, n=10)
        cyl(0.042, 0.05, (x, -0.1, -0.11), axis='Z', mat=M['yel'], n=10)
    box((0.06, 0.05, 0.08), (1.52, 0, 0.17), mat=blk, bevel=0)
    _xf_new(before, ry=-6)
    R = Matrix.Rotation(math.radians(-6), 3, 'Y')
    mz = scr(R @ Vector((1.62, 0, 0.08)), V_SG)
    o = (0, 0, 0)
    if BOARD:
        _flash(V_SG, (mz[0] + 0.2, mz[1]), 0.28, seed=121)
        return
    # 연달아 셋: 포구 불 + 앞으로 갈수록 작은 불 별 둘, 사이에 흩어지는 산탄 점
    for k, (dx, R0) in enumerate(((0.35, 0.42), (0.95, 0.3), (1.45, 0.22))):
        _flash(V_SG, (mz[0] + dx, mz[1] + 0.03 * k), R0, seed=122 + k * 3, push=-0.3 - 0.05 * k)
    import random as _r
    rnd = _r.Random(5)
    for i in range(10):
        x = mz[0] + 0.5 + rnd.uniform(0, 1.3)
        y = mz[1] + rnd.uniform(-0.32, 0.32) * (x - mz[0]) / 1.3
        fxpoly(disc2(x, y, 0.035, 8), o, V_SG, M['fk'], push=0.2, name='pellet')


# ===================================================================== 철구 (쇠 볼링공 + 튀는 핀)
V_BW = (14, 20)


def _pin(c, ang, s, M):
    """볼링 핀 (크림 몸 · 빨강 목 띠): c 바닥 가운데, ang 기울기 (Y 축)."""
    before = _snap()
    loft([((0, 0, 0.0), 0.12, 0.12), ((0, 0, 0.18), 0.19, 0.19), ((0, 0, 0.36), 0.15, 0.15),
          ((0, 0, 0.55), 0.075, 0.075), ((0, 0, 0.7), 0.1, 0.1), ((0, 0, 0.82), 0.07, 0.07), ((0, 0, 0.86), 0.02, 0.02)],
         M['cream'], n=14, axis='Z', smooth=True)
    for z in (0.5, 0.58):
        loft([((0, 0, z - 0.018), 0.09, 0.09), ((0, 0, z + 0.018), 0.083, 0.083)], M['red'], n=14, axis='Z',
             smooth=True)
    _xf_new(before, loc=c, ry=ang, s=s)


def arm_bowling():
    M = _mats()
    metal = M['metal']
    ball((0, 0, 0.6), 0.6, metal, n=24, rings=14)
    for (x, z) in ((0.12, 0.92), (-0.14, 0.88), (-0.02, 0.68)):                                   # 손가락 구멍
        p = Vector((x, 0, z)) - Vector((0, 0, 0.6))
        p = p.normalized() * 0.0 + Vector((x, 0, z))
        y = -math.sqrt(max(0.36 - x * x - (z - 0.6) ** 2, 0)) + 0.01
        o = cyl(0.065, 0.04, (x, y, z), rot=(90, 0, 0), mat=M['hole'], n=12)
    loft([((0, 0, 0.6 - 0.035), 0.605, 0.605), ((0, 0, 0.6 + 0.035), 0.605, 0.605)], M['red'], n=28, axis='Z',
         smooth=True)                                                                                  # 빨강 띠
    _pin((0.95, 0.1, 0.25), 38, 1.0, M)
    if not BOARD:
        _pin((1.45, 0.25, 0.55), 75, 0.9, M)
        _pin((0.75, 0.3, 0.7), -25, 0.85, M)
    o = (0, 0, 0)
    if BOARD:
        return
    speedlines(o, V_BW, [(-1.6, 0.85, -0.55, 0.06), (-1.75, 0.55, -0.62, 0.07), (-1.65, 0.25, -0.6, 0.06),
                         (-1.5, -0.05, -0.55, 0.05)], push=0.5)
    burst(o, V_BW, 1.0, 0.55, 12, seed=131, push=2.0, cx=1.1, cy=0.75)


# ===================================================================== 산탄포 (먹 받침 · 빨강 포탑 · 쇠 포신 · 노랑 포탄 셋)
V_TC = (16, 24)


def _shell(p, ang, M, s=1.0):
    before = _snap()
    loft([((-0.18, 0, 0), 0.07, 0.07), ((0.05, 0, 0), 0.08, 0.08), ((0.15, 0, 0), 0.06, 0.06),
          ((0.22, 0, 0), 0.015, 0.015)], M['yel'], n=12, smooth=True)
    loft([((0.1, 0, 0), 0.075, 0.075), ((0.23, 0, 0), 0.01, 0.01)], M['red'], n=12, smooth=True)
    for a in (0, 90, 180, 270):
        prism([(-0.2, 0.0), (-0.1, 0.0), (-0.16, 0.12), (-0.24, 0.12)], 0.015, M['blk'], plane='XZ', bevel=0,
              rot=(a, 0, 0))
    _xf_new(before, loc=p, ry=-ang, s=s)


def arm_t_cluster():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    chunk((0, 0, 0.12), (1.2, 1.0, 0.24), blk, top=(0.85, 0.85), bevel=0.03)                       # 받침
    rivets((-0.45, -0.43, 0.12), (0.45, -0.43, 0.12), 6, yel, r=0.03, axis='Y')
    cyl(0.42, 0.12, (0, 0, 0.3), mat=metal, n=20)
    loft([((0, 0, 0.36), 0.46, 0.4), ((0, 0, 0.62), 0.42, 0.36), ((0, 0, 0.76), 0.3, 0.26)], red, n=16, axis='Z',
         smooth=True)                                                                                  # 포탑
    for s in (-1, 1):
        prism([(-0.15, 0.4), (0.25, 0.4), (0.3, 0.95), (0.05, 1.0)], 0.08, red, y=s * 0.3, bevel=0.015)   # 귀받침
    before = _snap()
    loft([((-0.2, 0, 0), 0.2, 0.2), ((0.0, 0, 0), 0.2, 0.2), ((0.9, 0, 0), 0.16, 0.16)], metal, n=16, smooth=True)
    loft([((0.82, 0, 0), 0.21, 0.21), ((0.98, 0, 0), 0.21, 0.21)], yel, n=16, smooth=True)
    cyl(0.15, 0.02, (0.99, 0, 0), axis='X', mat=M['hole'], n=16)
    cyl(0.07, 0.68, (0, 0, 0), axis='Y', mat=blk, n=10)
    _xf_new(before, loc=(0.1, 0, 0.78), ry=-42)
    mz = Matrix.Rotation(math.radians(-42), 3, 'Y') @ Vector((1.0, 0, 0)) + Vector((0.1, 0, 0.78))
    o = (0, 0, 0)
    for k, (dx, dz, a) in enumerate(((0.35, 0.55, 30), (0.7, 0.25, 15), (0.2, 0.95, 55))):
        _shell((mz.x + dx * (0.75 if BOARD else 1.0), -0.1, mz.z + dz * (0.75 if BOARD else 1.0)), a, M,
               s=1.1 if BOARD else 1.0)
    c = scr(mz, V_TC)
    if BOARD:
        _flash(V_TC, (c[0] + 0.06, c[1] + 0.06), 0.24, seed=141, white=False)
        return
    _flash(V_TC, (c[0] + 0.1, c[1] + 0.1), 0.38, seed=141)
    for k, (dx, dy) in enumerate(((1.25, 1.05), (1.6, 0.45), (0.75, 1.55))):                     # 흩어져 터지는 별 셋
        fxpoly(star(c[0] + dx, c[1] + dy, 0.34, 0.17, 9, seed=142 + k), o, V_TC, M['fy'], push=1.0, name='burst')
        fxpoly(star(c[0] + dx, c[1] + dy, 0.2, 0.1, 8, seed=152 + k), o, V_TC, M['fr'], push=0.95, name='burst')


# ===================================================================== 전기 바닥 (노랑 · 먹 경고 테 쇠판 + 솟는 번개)
V_SH = (32, 18)


def arm_tr_shock():
    M = _mats()
    blk, metal, yel, blue = M['blk'], M['metal'], M['yel'], M['blue']
    box((1.7, 1.3, 0.1), (0, 0, 0.05), mat=metal, bevel=0.01)                                       # 쇠판
    for k in range(5):                                                                                # 홈
        o = box((1.5, 0.025, 0.012), (0, -0.5 + k * 0.25, 0.103), mat=M['hole'], bevel=0); o['noline'] = True
    # 경고 테: 노랑 테 + 먹 빗금
    for (sx, sy, cx, cy) in ((1.9, 0.14, 0, -0.72), (1.9, 0.14, 0, 0.72), (0.14, 1.3, -0.92, 0), (0.14, 1.3, 0.92, 0)):
        box((sx, sy, 0.14), (cx, cy, 0.07), mat=yel, bevel=0.01)
    for k in range(9):
        x = -0.84 + k * 0.21
        o = box((0.06, 0.15, 0.02), (x, -0.72, 0.145), rot=(0, 0, 40), mat=blk, bevel=0); o['noline'] = True
    for (x, y) in ((-0.5, -0.3), (0.5, -0.3), (-0.5, 0.3), (0.5, 0.3)):                            # 전극
        cyl(0.09, 0.12, (x, y, 0.16), mat=blue, n=12)
        cyl(0.05, 0.05, (x, y, 0.24), mat=metal, n=8)
    # 솟는 번개 (노랑 지그재그)
    for (x, y, h, s) in ((-0.5, -0.3, 1.25, 1), (0.5, -0.3, 1.0, -1), (0.05, 0.25, 1.45, 1)):
        if BOARD and y > 0:
            continue
        pts = [(x, 0.25)]
        n = 5
        for i in range(1, n + 1):
            pts.append((x + (0.16 if i % 2 else -0.08) * s * (1 - i / (n + 2)), 0.25 + h * i / n))
        _bolt(pts, 0.17, yel, y=y - 0.05)
    o = (0, 0, 0)
    if BOARD:
        return
    fxpoly(cloud(0.0, 0.6, 1.3, 0.85, 10, seed=21, depth=0.25), o, V_SH, M['fbd'], push=2.0, name='cloud')
    for (cx, cy, k) in ((-0.65, 1.25, 0), (0.75, 1.05, 1)):
        fxpoly(star(cx, cy, 0.28, 0.1, 8, seed=161 + k, jit=0.35), o, V_SH, M['fw'], push=-0.3, name='spark')


# ===================================================================== 강철 추 (16 TON 쇳덩이)
V_PI = (12, 20)


def _seg_letter(ch, x0, z0, h, t, y, mat):
    """막대 글자 (1 · 6 · O · T · N)."""
    w = h * 0.62
    def bar(x, z, sx, sz):
        box((sx, 0.03, sz), (x0 + x, y, z0 + z), mat=mat, bevel=0)
    if ch == '1':
        bar(w * 0.55, h / 2, t, h); bar(w * 0.38, h - t * 0.7, t * 1.4, t * 0.8); bar(w * 0.55, t / 2, w * 0.7, t)
        return w
    if ch == '6':
        bar(t / 2, h / 2, t, h); bar(w / 2, h - t / 2, w, t); bar(w / 2, t / 2, w, t); bar(w / 2, h / 2, w, t)
        bar(w - t / 2, h / 4, t, h / 2)
        return w
    if ch == 'O':
        bar(t / 2, h / 2, t, h); bar(w - t / 2, h / 2, t, h); bar(w / 2, h - t / 2, w, t); bar(w / 2, t / 2, w, t)
        return w
    return _letter(ch, x0, z0, h, t, y, mat) * 0.88


def arm_a_piano():
    M = _mats()
    blk, metal = M['blk'], M['metal']
    chunk((0, 0, 0.55), (1.6, 0.8, 1.1), metal, top=(0.62, 1.0), bevel=0.03)                        # 쇳덩이
    chunk((0, 0, 0.05), (1.7, 0.85, 0.1), blk, bevel=0.01)                                          # 바닥 테
    box((0.3, 0.3, 0.12), (0, 0, 1.16), mat=blk, bevel=0.02)
    torus(0.24, 0.06, (0, 0, 1.44), rot=(90, 0, 0), mat=blk, n=20, m=6)                             # 고리
    y = -0.42
    x = -0.32
    for ch in '16':
        x += _seg_letter(ch, x, 0.62, 0.3, 0.08, y, blk) + 0.07
    x = -0.55
    for ch in 'TON':
        x += _seg_letter(ch, x, 0.16, 0.34, 0.09, y, blk) + 0.07
    o = (0, 0, 0)
    if BOARD:
        return
    _vlines(V_PI, [(-0.55, 2.4, 1.55, 0.07), (-0.2, 2.6, 1.75, 0.08), (0.25, 2.45, 1.75, 0.07),
                   (0.6, 2.3, 1.55, 0.06)], push=0.5)
    # 쿵: 바닥 양옆으로 튀는 먹 흙 조각 + 뒤 노랑 별
    burst(o, V_PI, 1.15, 0.65, 13, seed=171, push=2.0, cx=0.0, cy=0.15, layers=('fx_y', 'fx_r'), k=0.5)
    for s in (-1, 1):
        for k in range(3):
            cx, cy = s * (0.95 + k * 0.22), -0.05 + 0.18 * k
            fxpoly(star(cx, cy, 0.09, 0.05, 5, seed=181 + k), o, V_PI, M['fk'], push=-0.2, name='dust')


# ===================================================================== 방수 장갑차 (빨강 차 · 쇠 사다리 · 물대포)
V_FT = (10, 24)


def arm_c_firetruck():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    chunk((-0.25, 0, 0.62), (1.9, 0.8, 0.66), red, top=(0.98, 0.97), bevel=0.04)                   # 뒤 통
    chunk((0.95, 0, 0.6), (0.6, 0.78, 0.62), red, top=(0.7, 0.95), shift=(-0.08, 0), bevel=0.04)  # 앞 운전칸
    hull([(1.02, -0.4, 0.62), (1.02, -0.4, 0.82), (0.8, -0.4, 0.86), (0.8, -0.4, 0.62),
          (1.02, -0.38, 0.62), (1.02, -0.38, 0.82), (0.8, -0.38, 0.86), (0.8, -0.38, 0.62)], M['blue'])   # 창
    box((0.12, 0.84, 0.18), (1.28, 0, 0.36), mat=metal, bevel=0.02)                                 # 범퍼
    box((3.0, 0.03, 0.08), (0.0, -0.41, 0.48), mat=yel, bevel=0)                                     # 노랑 줄
    for k in range(5):                                                                                # 장갑 리벳 판
        o = box((0.02, 0.02, 0.5), (-1.0 + k * 0.38, -0.405, 0.62), mat=blk, bevel=0); o['noline'] = True
    for x in (-0.75, 0.85):                                                                           # 바퀴
        torus(0.2, 0.1, (x, -0.38, 0.28), rot=(90, 0, 0), mat=blk, n=20, m=8)
        cyl(0.12, 0.1, (x, -0.42, 0.28), axis='Y', mat=metal, n=12)
    for s in (-1, 1):                                                                                 # 위 사다리
        limb((-1.1, s * 0.22, 1.03), (0.4, s * 0.22, 1.03), 0.025, 0.025, metal, n=6)
    for k in range(8):
        x = -1.05 + k * 0.2
        limb((x, -0.22, 1.03), (x, 0.22, 1.03), 0.018, 0.018, metal, n=5)
    ball((0.95, 0, 0.98), 0.09, glow('siren', '#ffd040'))
    # 물대포: 뒤 위 받침 + 앞으로 든 쇠 관
    cyl(0.16, 0.14, (-0.55, 0, 1.02), mat=blk, n=14)
    before = _snap()
    loft([((0, 0, 0), 0.1, 0.1), ((0.55, 0, 0), 0.075, 0.075), ((0.7, 0, 0), 0.06, 0.06)], metal, n=12, smooth=True)
    loft([((0.62, 0, 0), 0.085, 0.085), ((0.72, 0, 0), 0.085, 0.085)], yel, n=12, smooth=True)
    _xf_new(before, loc=(-0.55, 0, 1.12), ry=-35)
    nz = Matrix.Rotation(math.radians(-35), 3, 'Y') @ Vector((0.72, 0, 0)) + Vector((-0.55, 0, 1.12))
    c = scr(nz, V_FT)
    o = (0, 0, 0)
    blue_fx = toon('water', '#3a70b0', pal='blue')
    L = 0.6 if BOARD else 2.2
    # 물줄기: 굵어지며 위로 휘는 청 띠 + 흰 속 줄
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((c[0] + L * t, c[1] + L * 0.55 * t - L * 0.25 * t * t))
    up = [(x, y + 0.05 + 0.12 * (i / 8) * (L / 2.2)) for i, (x, y) in enumerate(pts)]
    dn = [(x, y - 0.05 - 0.12 * (i / 8) * (L / 2.2)) for i, (x, y) in enumerate(pts)]
    fxpoly(up + dn[::-1], o, V_FT, blue_fx, push=-0.2, name='water')
    fxpoly([(x, y + 0.015) for x, y in pts[1:]] + [(x, y - 0.015) for x, y in pts[1:]][::-1], o, V_FT, M['fw'],
           push=-0.25, name='water')['noline'] = True
    if BOARD:
        return
    e = pts[-1]
    fxpoly(cloud(e[0] + 0.15, e[1], 0.45, 0.35, 8, seed=31, depth=0.35), o, V_FT, M['fw'], push=-0.3, name='splash')
    fxpoly(cloud(-0.2, 0.55, 1.8, 0.85, 10, seed=33, depth=0.2), o, V_FT, M['fbd'], push=2.2, name='cloud')


# ===================================================================== 로켓 썰매 (노랑 썰매 · 쇠 로켓 · 꼬리 불)
V_RC = (12, 22)


def arm_c_rocketcart():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    for s in (-1, 1):                                                                                 # 활주 날
        tube([(-1.1, 0.05), (0.8, 0.05), (1.05, 0.12), (1.15, 0.3)], [0.03] * 4, metal, n=6)
        for k, d in enumerate(((-0.8, 0.05), (0.0, 0.05), (0.7, 0.05))):
            limb((d[0], s * 0.32, 0.06), (d[0], s * 0.32, 0.25), 0.03, 0.03, blk, n=5)
    for o_ in [ob for ob in bpy.context.scene.objects if ob.name.startswith('tube')]:
        pass
    # 두 날을 양옆으로 (tube 는 y=0 이라 옆으로 옮김)
    tubes = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH' and ob.name.startswith('tube')]
    for ob, s in zip(tubes, (-1, 1)):
        ob.data.transform(Matrix.Translation(Vector((0, s * 0.32, 0))))
    chunk((0.0, 0, 0.3), (1.9, 0.78, 0.1), yel, bevel=0.02)                                          # 바닥 (노랑)
    prism([(-0.95, 0.3), (-0.95, 0.62), (-0.82, 0.62), (-0.82, 0.3)], 0.78, red, bevel=0.02)          # 뒤 받침
    # 로켓 (쇠 몸 · 빨강 코 · 노랑 날개 · 먹 띠 끈)
    loft([((-1.05, 0, 0.62), 0.2, 0.2), ((-0.9, 0, 0.62), 0.24, 0.24), ((0.6, 0, 0.62), 0.24, 0.24),
          ((0.85, 0, 0.62), 0.2, 0.2)], metal, n=16, smooth=True)
    loft([((0.85, 0, 0.62), 0.2, 0.2), ((1.1, 0, 0.62), 0.12, 0.12), ((1.28, 0, 0.62), 0.02, 0.02)], red, n=16,
         smooth=True)
    for x in (-0.4, 0.3):
        loft([((x - 0.04, 0, 0.62), 0.25, 0.25), ((x + 0.04, 0, 0.62), 0.25, 0.25)], blk, n=16, smooth=True)
    for a in (90, 210, 330):
        prism([(-1.0, 0.0), (-0.65, 0.0), (-0.95, 0.4), (-1.12, 0.4)], 0.04, yel, plane='XZ', bevel=0.005,
              rot=(a, 0, 0), loc=(0, 0, 0.62))
    cyl(0.17, 0.08, (-1.08, 0, 0.62), axis='X', mat=blk, n=14)
    o = (0, 0, 0)
    ex = scr((-1.15, 0, 0.62), V_RC)
    R0 = 0.32 if BOARD else 0.6
    fxpoly(star(ex[0] - R0 * 0.75, ex[1], R0, R0 * 0.45, 9, seed=191, rot=0.2), o, V_RC, M['fy'], push=0.3,
           name='flame')
    fxpoly(star(ex[0] - R0 * 0.55, ex[1], R0 * 0.55, R0 * 0.25, 8, seed=192), o, V_RC, M['fr'], push=0.25,
           name='flame')
    if BOARD:
        return
    speedlines(o, V_RC, [(-2.6, 0.9, -1.3, 0.06), (-2.8, 0.6, -1.7, 0.07), (-2.7, -0.15, -1.6, 0.06),
                         (-2.5, -0.4, -1.3, 0.05)], push=0.8)
    c, s_ = math.cos(math.radians(5)), math.sin(math.radians(5))
    rect = [(-1.7, -0.6), (1.6, -0.6), (1.6, 1.0), (-1.7, 1.0)]
    fxpoly([(x * c - y * s_, x * s_ + y * c + 0.1) for x, y in rect], o, V_RC, M['fr'], push=2.2, name='panel')


# ===================================================================== 음파 스피커 (청 통 · 먹 울림판 둘 + 동심원)
V_SP = (8, 18)


def arm_s_speaker():
    M = _mats()
    blk, metal, blue, cream = M['blk'], M['metal'], M['blue'], M['cream']
    box((0.95, 0.65, 1.45), (0, 0, 0.78), mat=blue, bevel=0.04)                                     # 통
    for (z, r) in ((1.18, 0.27), (0.5, 0.36)):                                                      # 울림판 둘 (앞 -Y)
        torus(r, 0.04, (0, -0.33, z), rot=(90, 0, 0), mat=metal, n=24, m=6)
        loft([((0, -0.33, z), r - 0.02, r - 0.02), ((0, -0.2, z), r * 0.45, r * 0.45)], blk, n=20, axis='X',
             smooth=True)
        _cone = bpy.context.scene.objects[-1] if False else None
        cyl(r * 0.32, 0.08, (0, -0.25, z), axis='Y', mat=cream, n=16)
    # loft 축 X 를 Y 로 쓰려고 직접 원뿔 판으로: 위 loft 는 X 축이라 아래에서 돌림
    for (x, z) in ((-0.38, 1.45), (0.38, 1.45), (-0.38, 0.1), (0.38, 0.1)):
        cyl(0.04, 0.02, (x, -0.33, z), axis='Y', mat=metal, n=8)
    box((0.95, 0.05, 0.08), (0, -0.33, 0.82), mat=M['yel'], bevel=0)                                # 노랑 띠
    for x in (-0.3, 0.3):
        box((0.14, 0.5, 0.06), (x, 0, 0.03), mat=blk, bevel=0.01)                                   # 발
    o = (0, 0, 0)
    if BOARD:
        return
    for i, R in enumerate((0.75, 1.0, 1.25)):
        arc(o, V_SP, 0.0, 0.78, R, 0.1 - 0.02 * i, -45, 45, M['fk'], push=0.3)
        arc(o, V_SP, 0.0, 0.78, R, 0.1 - 0.02 * i, 135, 225, M['fk'], push=0.3)
    fxpoly(disc2(0.0, 0.8, 1.2), o, V_SP, M['fy'], push=2.2, name='disc')
    fxpoly(disc2(0.0, 0.8, 0.95), o, V_SP, M['frd'], push=2.1, name='disc')


# ===================================================================== 앰프 (빨강 일렉 기타 + 소리 별)
V_GT = (6, 10)


def arm_s_guitar():
    M = _mats()
    blk, metal, red, cream = M['blk'], M['metal'], M['red'], M['cream']
    before = _snap()
    # 몸 (양쪽 잘록한 더블 컷어웨이, XZ 면)
    body = [(-0.95, 0.0), (-0.9, 0.3), (-0.7, 0.45), (-0.45, 0.4), (-0.25, 0.3), (-0.05, 0.38), (0.15, 0.5),
            (0.28, 0.45), (0.22, 0.28), (0.12, 0.15), (0.12, -0.12), (0.28, -0.32), (0.3, -0.45), (0.12, -0.45),
            (-0.1, -0.33), (-0.3, -0.38), (-0.6, -0.46), (-0.85, -0.35)]
    prism(body, 0.16, red, bevel=0.03)
    prism([(-0.75, 0.05), (-0.6, 0.3), (-0.2, 0.22), (0.02, 0.3), (0.05, -0.2), (-0.2, -0.28), (-0.62, -0.3)], 0.02,
          cream, y=-0.09, bevel=0)                                                                       # 긁힘막이
    for x in (-0.5, -0.3, -0.12):                                                                        # 픽업 셋
        box((0.07, 0.03, 0.2), (x, -0.105, 0.0), mat=blk, bevel=0.01)
    box((0.1, 0.04, 0.26), (-0.72, -0.1, 0.0), mat=metal, bevel=0.01)                                  # 브리지
    for z in (-0.28, -0.2):
        cyl(0.035, 0.03, (-0.5, -0.11, z - 0.05), axis='Y', mat=metal, n=8)
    box((1.4, 0.08, 0.15), (0.75, -0.02, 0.0), mat=M['ywood'], bevel=0.01)                              # 목
    box((1.25, 0.03, 0.13), (0.72, -0.07, 0.0), mat=blk, bevel=0)
    for k in range(9):
        o = box((0.012, 0.02, 0.13), (0.15 + k * 0.13, -0.09, 0.0), mat=metal, bevel=0); o['noline'] = True
    prism([(1.4, -0.08), (1.42, 0.1), (1.85, 0.2), (1.9, 0.08), (1.8, -0.12)], 0.06, blk, bevel=0.01)   # 머리
    for k in range(3):
        cyl(0.03, 0.08, (1.5 + k * 0.12, 0, 0.17 + k * 0.025), axis='Z', mat=metal, n=8)
    for z in (-0.045, -0.015, 0.015, 0.045):                                                              # 줄
        o = box((2.35, 0.006, 0.008), (0.55, -0.11, z), mat=metal, bevel=0); o['noline'] = True
    _xf_new(before, ry=-32)
    o = (0, 0, 0)
    if BOARD:
        return
    burst(o, V_GT, 1.05, 0.55, 12, seed=201, push=2.0, cx=-0.55, cy=-0.1, layers=('fx_y', 'fx_r'), k=0.6)
    for i, R in enumerate((0.95, 1.2)):
        arc(o, V_GT, -0.45, -0.1, R, 0.08 - 0.02 * i, 150, 230, M['fk'], push=0.3)
    for k, (cx, cy) in enumerate(((0.55, -0.65), (1.0, -0.35))):                                          # 음표
        fxpoly(disc2(cx, cy, 0.08, 12), o, V_GT, M['fk'], push=-0.2, name='note')
        fxpoly([(cx + 0.06, cy), (cx + 0.085, cy), (cx + 0.085, cy + 0.35), (cx + 0.06, cy + 0.35)], o, V_GT, M['fk'],
               push=-0.2, name='note')
        fxpoly([(cx + 0.085, cy + 0.35), (cx + 0.22, cy + 0.22), (cx + 0.2, cy + 0.18), (cx + 0.085, cy + 0.28)], o, V_GT,
               M['fk'], push=-0.2, name='note')


# ===================================================================== 칼날 원반 (쇠 톱날 · 빨강 속 · 노랑 고리)
V_FR = (38, 10)


def arm_sp_frisbee():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    cyl(0.72, 0.1, (0, 0, 0), mat=metal, n=32)
    for k in range(14):                                                                               # 톱니
        a0 = 2 * math.pi * k / 14
        a1 = a0 + 2 * math.pi / 14 * 0.7
        p0 = (math.cos(a0) * 0.7, math.sin(a0) * 0.7)
        p1 = (math.cos(a1) * 0.7, math.sin(a1) * 0.7)
        tip = (math.cos(a0) * 0.98, math.sin(a0) * 0.98)
        hull([(p0[0], p0[1], -0.04), (p0[0], p0[1], 0.04), (p1[0], p1[1], -0.04), (p1[0], p1[1], 0.04),
              (tip[0], tip[1], 0.0)], metal)
    torus(0.48, 0.035, (0, 0, 0.055), mat=yel, n=32, m=5)
    cyl(0.28, 0.16, (0, 0, 0.02), mat=red, n=24)
    cyl(0.1, 0.2, (0, 0, 0.03), mat=blk, n=12)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        cyl(0.035, 0.03, (math.cos(a) * 0.19, math.sin(a) * 0.19, 0.11), mat=metal, n=8)
    o = (0, 0, 0)
    if BOARD:
        return
    for i, R in enumerate((1.15, 1.35)):
        arc(o, V_FR, 0.0, 0.0, R, 0.08 - 0.02 * i, 100 + 20 * i, 200 + 10 * i, M['fk'], push=0.4)
    for k, a in enumerate((20, 75, 300)):
        q = math.radians(a)
        fxpoly(star(math.cos(q) * 0.95, math.sin(q) * 0.55, 0.14, 0.05, 6, seed=211 + k), o, V_FR, M['fy'], push=-0.4,
               name='spark')
    fxpoly(disc2(0.0, 0.0, 1.3), o, V_FR, M['fbd'], push=2.2, name='disc')


# ===================================================================== 전기장 (테슬라 탑: 먹 받침 · 청 기둥 · 쇠 고리 · 노랑 번개)
V_EL = (8, 18)


def arm_f_electric():
    M = _mats()
    blk, metal, blue, yel = M['blk'], M['metal'], M['blue'], M['yel']
    chunk((0, 0, 0.12), (0.95, 0.95, 0.24), blk, top=(0.8, 0.8), bevel=0.03)
    rivets((-0.35, -0.43, 0.12), (0.35, -0.43, 0.12), 5, yel, r=0.03, axis='Y')
    loft([((0, 0, 0.24), 0.24, 0.24), ((0, 0, 1.15), 0.18, 0.18)], blue, n=16, axis='Z', smooth=True)
    for k in range(9):
        torus(0.22 - k * 0.006, 0.022, (0, 0, 0.36 + k * 0.09), mat=metal, n=20, m=5)
    cyl(0.08, 0.2, (0, 0, 1.22), mat=metal, n=10)
    torus(0.42, 0.14, (0, 0, 1.36), mat=metal, n=28, m=10)                                          # 꼭대기 고리
    ball((0, 0, 1.4), 0.12, glow('core', '#ffd040'))
    # 번개 (고리에서 밖으로)
    for (a, L) in (((15, 0.95), (165, 0.9), (60, 0.7), (120, 0.75)) if not BOARD else ((15, 0.7), (165, 0.65))):
        q = math.radians(a)
        ux, uz = math.cos(q), math.sin(q)
        nx, nz = -uz, ux
        pts = []
        for i in range(6):
            t = i / 5
            j = (0.09 if i % 2 else -0.09) * (1 if i not in (0, 5) else 0)
            pts.append((ux * (0.5 + L * t) + nx * j, 1.36 + uz * (0.15 + L * t) + nz * j))
        _bolt(pts, 0.14, yel, y=-0.1)
    o = (0, 0, 0)
    if BOARD:
        return
    fxpoly(cloud(0.0, 1.2, 1.45, 0.95, 11, seed=41, depth=0.22), o, V_EL, M['fbd'], push=2.2, name='cloud')


# ===================================================================== 플라즈마 커터 (노랑 손잡이 · 쇠 목 · 짧은 흰 불꽃 + 불똥)
V_CT = (10, 24)


def arm_r_cutter():
    M = _mats()
    blk, metal, yel, red = M['blk'], M['metal'], M['yel'], M['red']
    before = _snap()
    loft([((-0.75, 0, 0), 0.12, 0.12), ((-0.6, 0, 0), 0.15, 0.15), ((0.05, 0, 0), 0.14, 0.14),
          ((0.15, 0, 0), 0.11, 0.11)], yel, n=14, smooth=True)                                       # 손잡이 (노랑)
    for x in (-0.45, -0.3, -0.15):
        loft([((x - 0.025, 0, 0), 0.155, 0.155), ((x + 0.025, 0, 0), 0.155, 0.155)], blk, n=14, smooth=True)
    prism([(-0.25, -0.1), (-0.05, -0.1), (-0.08, -0.3), (-0.22, -0.3)], 0.1, red, bevel=0.02)       # 방아쇠 (빨강)
    tube([(0.12, 0), (0.45, 0.0), (0.7, -0.1), (0.85, -0.28)], [0.06, 0.055, 0.05, 0.05], metal, n=10)   # 굽은 목
    loft([((0.85, 0, -0.28), 0.08, 0.08), ((0.85, 0, -0.42), 0.09, 0.09), ((0.85, 0, -0.5), 0.05, 0.05)],
         red, n=12, axis='Z', smooth=True)                                                            # 노즐 (빨강)
    cyl(0.035, 0.08, (0.85, 0, -0.54), mat=metal, n=8)
    tube([(-0.75, 0), (-1.0, -0.05), (-1.15, -0.3), (-1.05, -0.6), (-1.3, -0.75)], [0.05] * 5, blk, n=8)   # 관
    _xf_new(before, ry=-12)
    R = Matrix.Rotation(math.radians(-12), 3, 'Y')
    tp = R @ Vector((0.85, 0, -0.58))
    c = scr(tp, V_CT)
    o = (0, 0, 0)
    blue_fx = toon('pjet', '#3a70b0', pal='blue')
    # 짧은 불꽃 (청 바깥 · 흰 속), 아래로
    L = 0.4 if BOARD else 0.55
    fxpoly([(c[0] - 0.07, c[1]), (c[0] + 0.07, c[1]), (c[0] + 0.02, c[1] - L), (c[0] - 0.01, c[1] - L)], o, V_CT,
           blue_fx, push=-0.2, name='jet')
    fxpoly([(c[0] - 0.03, c[1]), (c[0] + 0.03, c[1]), (c[0], c[1] - L * 0.7)], o, V_CT, M['fw'], push=-0.25,
           name='jet')['noline'] = True
    e = (c[0] + 0.01, c[1] - L)
    fxpoly(star(e[0], e[1], 0.22 if BOARD else 0.32, 0.08, 8, seed=221, jit=0.35), o, V_CT, M['fy'], push=-0.3,
           name='spark')
    if BOARD:
        return
    for k, (dx, dy) in enumerate(((0.35, 0.12), (0.55, -0.05), (-0.3, 0.1), (0.25, -0.25), (0.6, 0.25))):
        fxpoly(star(e[0] + dx, e[1] + dy, 0.08, 0.03, 5, seed=231 + k), o, V_CT, M['fy'], push=-0.3, name='spark')
        speedlines(o, V_CT, [(e[0] + dx * 0.4, e[1] + dy * 0.4, e[0] + dx * 0.9, 0.025)], push=-0.25)
    fxpoly(cloud(0.0, -0.2, 1.3, 0.8, 9, seed=51, depth=0.22), o, V_CT, M['frd'], push=2.2, name='cloud')


# ===================================================================== 파쇄 수류탄 (청 파인애플 · 노랑 손잡이 · 쇠 고리)
V_GR = (14, 20)


def arm_th_melon():
    M = _mats()
    blk, metal, yel, blue = M['blk'], M['metal'], M['yel'], M['blue']
    loft([((0, 0, 0.0), 0.05, 0.05), ((0, 0, 0.08), 0.3, 0.3), ((0, 0, 0.3), 0.42, 0.42), ((0, 0, 0.55), 0.42, 0.42),
          ((0, 0, 0.78), 0.32, 0.32), ((0, 0, 0.88), 0.16, 0.16)], blue, n=24, axis='Z', smooth=True)      # 몸
    for z, r in ((0.2, 0.39), (0.42, 0.43), (0.64, 0.4)):                                              # 가로 홈
        o = loft([((0, 0, z - 0.012), r, r), ((0, 0, z + 0.012), r, r)], blk, n=24, axis='Z', smooth=True)
        o['noline'] = True
    for k in range(8):                                                                                  # 세로 홈
        a = math.radians(k * 45 + 10)
        pts = []
        for z, r in ((0.08, 0.3), (0.3, 0.425), (0.55, 0.425), (0.78, 0.325)):
            pts.append((math.cos(a) * r, math.sin(a) * r, z))
        for p, q in zip(pts, pts[1:]):
            o = limb(p, q, 0.016, 0.016, blk, n=4); o['noline'] = True
    cyl(0.12, 0.2, (0, 0, 0.95), mat=metal, n=14)                                                       # 신관
    cyl(0.06, 0.1, (0.0, 0, 1.08), mat=metal, n=10)
    prism([(0.05, 1.08), (0.18, 1.08), (0.46, 0.75), (0.5, 0.35), (0.42, 0.35), (0.38, 0.72), (0.12, 0.98)], 0.14,
          yel, y=-0.0, bevel=0.01)                                                                       # 손잡이 (노랑)
    torus(0.15, 0.025, (-0.24, -0.05, 1.08), rot=(80, 0, 10), mat=metal, n=18, m=5)                   # 안전핀 고리
    limb((-0.1, 0, 1.03), (-0.12, -0.05, 1.05), 0.02, 0.02, metal, n=5)
    o = (0, 0, 0)
    if BOARD:
        return
    burst(o, V_GR, 1.15, 0.62, 13, seed=241, push=2.0, cx=0.05, cy=0.55, layers=('fx_y', 'fx_r', 'fx_w'), k=0.62)
    fxpoly(cloud(0.1, 0.55, 1.45, 0.9, 10, seed=61, depth=0.25), o, V_GR, M['fbd'], push=2.4, name='cloud')


# ===================================================================== 지뢰 띠 (먹 몸 · 노랑 뚜껑 · 쇠 누름판 셋)
V_MN = (30, 14)


def _mine(c, M):
    x, y = c
    cyl(0.38, 0.14, (x, y, 0.07), mat=M['blk'], n=24)
    cyl(0.32, 0.05, (x, y, 0.165), mat=M['yel'], n=24)
    cyl(0.13, 0.06, (x, y, 0.2), mat=M['metal'], n=16)
    for k in range(3):
        a = math.radians(k * 120 + 30)
        o = box((0.02, 0.18, 0.012), (x + math.cos(a) * 0.065, y + math.sin(a) * 0.065, 0.232), rot=(0, 0, k * 120),
                mat=M['blk'], bevel=0)
        o['noline'] = True
    cyl(0.03, 0.08, (x, y, 0.27), mat=M['red'], n=8)


def arm_wa_mines():
    M = _mats()
    pos = ((-0.95, 0.15), (0.0, -0.1), (0.95, 0.15))
    for p in pos:
        _mine(p, M)
    for s in (-1, 1):                                                                                 # 이은 줄
        o = limb((s * 0.6, 0.02 if s < 0 else 0.02, 0.06), (s * 0.35, -0.08, 0.06), 0.02, 0.02, M['red'], n=5)
    o = (0, 0, 0)
    if BOARD:
        return
    for k, p in enumerate(pos):
        cx, cy = scr((p[0], p[1], 0.3), V_MN)
        fxpoly(star(cx, cy + 0.5, 0.55, 0.3, 11, seed=251 + k), o, V_MN, M['fy'], push=1.5 + 0.05 * k, name='burst')
        fxpoly(star(cx, cy + 0.45, 0.32, 0.17, 9, seed=261 + k), o, V_MN, M['fr'], push=1.45 + 0.05 * k, name='burst')


WEAPONS.update({
    'arm_airstrike': (arm_a_bomber, V_JET, NAVY),
    'arm_smg': (arm_smg, V_SMG, NAVY),
    'arm_minigun': (arm_minigun, V_MINI, NAVY),
    'arm_glauncher': (arm_glauncher, V_GL, NAVY),
    'arm_plasma': (arm_plasma, V_PL, NAVY),
    'arm_nailgun': (arm_nailgun, V_NG, NAVY),
    'arm_freezegun': (arm_freezegun, V_FZ, NAVY),
    'arm_popcorn': (arm_popcorn, V_LW, NAVY),
    'arm_g_autoshot': (arm_g_autoshot, V_SG, NAVY),
    'arm_bowling': (arm_bowling, V_BW, NAVY),
    'arm_t_cluster': (arm_t_cluster, V_TC, NAVY),
    'arm_tr_shock': (arm_tr_shock, V_SH, NAVY),
    'arm_a_piano': (arm_a_piano, V_PI, NAVY),
    'arm_c_firetruck': (arm_c_firetruck, V_FT, NAVY),
    'arm_c_rocketcart': (arm_c_rocketcart, V_RC, NAVY),
    'arm_s_speaker': (arm_s_speaker, V_SP, NAVY),
    'arm_s_guitar': (arm_s_guitar, V_GT, NAVY),
    'arm_sp_frisbee': (arm_sp_frisbee, V_FR, NAVY),
    'arm_f_electric': (arm_f_electric, V_EL, NAVY),
    'arm_r_cutter': (arm_r_cutter, V_CT, NAVY),
    'arm_th_melon': (arm_th_melon, V_GR, NAVY),
    'arm_wa_mines': (arm_wa_mines, V_MN, NAVY),
})
