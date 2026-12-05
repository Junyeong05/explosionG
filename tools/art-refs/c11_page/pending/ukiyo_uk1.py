

# ===================================================================== 5차 (12-05 전부 굽기): 우키요에 배정 무기 20
def _card(sub, sky, aspect=1.0, seed=1, pos='tr', halo=('#d6dbd2', 0.85), moon=None, shape='rect',
          margin=(0.08, 0.06, 0.08, 0.05), ground_pat=None, sign='bl'):
    kw = dict(shape=shape, margin=margin, aspect=aspect, seed=seed, sky=sky,
              title={'pos': pos, 'text': '連鎖爆發', 'sub': sub, 'col': '#d9c37a', 'subcol': '#c9cfc4',
                     'w': 0.055, 'h': 0.3},
              sign={'pos': sign, 'text': '爆斎画', 'kiwame': False}, line=(1.0, 1.0), halo=halo)
    if moon:
        kw['moon'] = moon
    if ground_pat:
        kw['ground_pat'] = ground_pat
    _cfg(**kw)


def _ink(w=0.016):
    global INK_W
    INK_W = w
    INK2D[0] = True


def _tf(pts, dx=0.0, dz=0.0, s=1.0, ang=0.0, sx=1.0):
    a = math.radians(ang)
    c, s_ = math.cos(a), math.sin(a)
    return [(dx + (x * sx * c - z * s_) * s, dz + (x * sx * s_ + z * c) * s) for x, z in pts]


def _ell(cx, cz, rx, rz, n=28, a0=0.0, ang=0.0):
    pts = [(math.cos(2 * math.pi * i / n + a0) * rx, math.sin(2 * math.pi * i / n + a0) * rz) for i in range(n)]
    return _tf(pts, cx, cz, 1.0, ang)


def _star4(cx, cz, r, mats, y, ang=0.0, ink=None):
    """작은 사방 표창 (밝은 면 · 어두운 면)."""
    lit, shd = mats
    for k in range(4):
        a = ang + 90 * k
        tip = _tf([(r, 0)], cx, cz, 1, a)[0]
        sd = _tf([(r * 0.28, r * 0.2)], cx, cz, 1, a)[0]
        sd2 = _tf([(r * 0.28, -r * 0.2)], cx, cz, 1, a)[0]
        blob([(cx, cz), sd, tip], lit, y=y, ink=ink or INK_W * 0.7, corner=40)
        blob([(cx, cz), tip, sd2], shd, y=y, ink=ink or INK_W * 0.7, corner=40)
    disc(cx, cz, r * 0.14, U.sumi('st_hole'), y=y - 0.02, n=10, outline=False)


def _rain(rnd, n, mats, ang=-74, box_=(-1.05, 1.25, 1.35, 0.3), L=(0.9, 2.0)):
    for i in range(n):
        x = box_[0] + (box_[1] - box_[0]) * rnd.random()
        z0 = box_[2] - rnd.random() * box_[3]
        l_ = rnd.uniform(*L)
        a = math.radians(ang)
        x1, z1 = x + math.cos(a) * l_, z0 + math.sin(a) * l_
        strip([(x, z0), ((x + x1) / 2, (z0 + z1) / 2), (x1, z1)], [0.004, 0.006, 0.004], mats[i % len(mats)],
              0.3 if i % 2 else -0.3)


def _band(cen, f0=-0.5, f1=0.5):
    Lf, R = [], []
    for c, aa, t, wi in cen:
        nx, nz = -math.sin(aa), math.cos(aa)
        Lf.append((c.x + nx * wi * f1, c.y + nz * wi * f1)); R.append((c.x + nx * wi * f0, c.y + nz * wi * f0))
    return Lf + R[::-1]


# ----------------------------------------------------------------- 고압 수포: 에도 소방 수총 (龍吐水) + 물줄기
def arm_water():
    _ink(0.016)
    b = _board()
    _card('龍吐水', [('#3a5675', 0.0, 0.24, 0.92, 0.0)], aspect=1.15, seed=101, pos='tl', sign='br',
          halo=('#c7d9de', 0.85), ground_pat=('seigaiha', '#9fb2b8', 0.12, 0.3))
    rnd = random.Random(101)
    wood = toon('w_wood', '#a0703f', pat='grain', pat_col='#7d5530', pat_map='xz', pat_scale=(2.0, 5.0), pat_amt=0.6,
                boka=('z', -0.2, -0.62, '#5e3d24', 0.7))
    wood2 = toon('w_wood2', '#7d5530')
    band = U.sumi('w_band')
    brass = toon('w_brass', U.KIHADA, boka=('z', 0.3, 0.0, U.OCHRE, 0.8))
    jet = toon('w_jet', U.BERO, boka=('x', -0.2, 0.9, U.AI, 0.5))
    foam = toon('w_foam', '#ece4d0')
    wl = toon('w_line', '#d9dfdc')
    crest = toon('w_crest', U.SHU)
    sm = U.sumi()
    # 물통 (앞면 · 윗면 · 옆면)
    blob([(-0.82, -0.72), (-0.12, -0.72), (-0.12, -0.18), (-0.82, -0.18)], wood, y=0.0)
    blob([(-0.82, -0.18), (-0.12, -0.18), (0.0, -0.08), (-0.7, -0.08)], wood2, y=0.0)
    blob([(-0.12, -0.72), (0.0, -0.62), (0.0, -0.08), (-0.12, -0.18)], wood2, y=0.0)
    for z in (-0.62, -0.32):
        blob([(-0.83, z - 0.03), (-0.11, z - 0.03), (-0.11, z + 0.03), (-0.83, z + 0.03)], band, y=-0.05,
             outline=False)
    # 가문 (주 동그라미 + 水)
    disc(-0.47, -0.47, 0.1, crest, y=-0.06, n=24, ink=INK_W * 0.7)
    stroke([(-0.47, -0.39), (-0.47, -0.56), (-0.5, -0.54)], 0.022, 0.01, sm, y=-0.08)
    stroke([(-0.53, -0.44), (-0.5, -0.48), (-0.55, -0.53)], 0.016, 0.008, sm, y=-0.08)
    stroke([(-0.42, -0.43), (-0.44, -0.47), (-0.4, -0.54)], 0.016, 0.008, sm, y=-0.08)
    # 펌프 기둥 + 지렛대
    blob([(-0.52, -0.12), (-0.42, -0.12), (-0.42, 0.22), (-0.52, 0.22)], wood2, y=-0.02)
    blob(_tf([(-0.5, -0.03), (0.5, -0.03), (0.5, 0.03), (-0.5, 0.03)], -0.47, 0.24, 1, 14), wood, y=-0.04)
    for sx in (-1, 1):
        cx, cz = _tf([(sx * 0.48, 0)], -0.47, 0.24, 1, 14)[0]
        blob([(cx - 0.035, cz), (cx + 0.035, cz), (cx + 0.035, cz - 0.16), (cx - 0.035, cz - 0.16)], wood2, y=-0.05)
    disc(-0.47, 0.24, 0.035, brass, y=-0.07, n=12, ink=INK_W * 0.6)
    # 놋쇠 관: 통 옆에서 위로 서서 오른쪽으로 꺾임
    limb([(-0.06, -0.3), (0.04, -0.1), (0.1, 0.12), (0.22, 0.22)], [0.07, 0.065, 0.06, 0.05], brass, y=-0.03)
    blob(_tf([(0.0, -0.04), (0.14, -0.03), (0.14, 0.03), (0.0, 0.04)], 0.2, 0.22, 1, 22), brass, y=-0.035)
    # 물줄기: 굵게 뻗다가 호쿠사이 손톱 물보라로 부서짐
    cen = curl_line(0.32, 0.27, 24, 1.05, 0.13, bend=0.25, curl=-0.35, n=40, pw=0.4, w_end=0.06)
    blob(_band(cen), jet, y=-0.02)
    for f in (0.2, -0.15):
        pts = [(c.x - math.sin(aa) * wi * f, c.y + math.cos(aa) * wi * f) for c, aa, t, wi in cen if 0.05 < t < 0.85]
        strip(pts, [0.012 * math.sin(math.pi * i / (len(pts) - 1)) + 0.002 for i in range(len(pts))], wl, -0.05)
    e = cen[-1][0]
    for k, (a, ln) in enumerate(((60, 0.26), (20, 0.3), (-20, 0.24), (100, 0.18), (-60, 0.18))):
        curl(e.x - 0.02, e.y, a, ln, ln * 0.4, foam, y=-0.06 - 0.005 * k, curl=-1.4 if a > 0 else 1.4, bend=0.4,
             n=12, ink=INK_W * 0.55)
    for _ in range(14 if not b else 8):
        a = math.radians(rnd.uniform(-70, 80)); d = rnd.uniform(0.2, 0.38)
        disc(e.x + math.cos(a) * d, e.y + math.sin(a) * d, rnd.uniform(0.012, 0.024), foam, y=-0.1, n=8, ink=0.004)
    if b:
        return
    blob([(-1.0, -0.8), (1.0, -0.8), (1.0, -0.7), (-1.0, -0.7)], toon('w_pool', U.SORA), y=0.1, outline=False)


# ----------------------------------------------------------------- 화염탑: 가가리비 (세 발 쇠 화톳불) + 치솟는 불기둥
def arm_flametower():
    _ink(0.016)
    b = _board()
    _card('篝火', [('#262b3b', 0.0, 0.8, 0.96, 0.2)], aspect=0.74, seed=103, halo=('#efb56a', 0.9))
    iron = U.sumi('ft_iron')
    iron2 = toon('ft_iron2', '#4a4f5a')
    fo = toon('ft_o', U.SHU, boka=('z', 0.4, 1.4, '#d8463a', 0.7))
    fm = toon('ft_m', U.TAN)
    fi = toon('ft_i', U.KIHADA)
    steam = toon('ft_steam', '#d9d4c6', boka=('z', 0.0, 1.0, U.SORA, 0.6))
    for p0, p1 in (((-0.5, -0.9), (0.12, -0.02)), ((0.5, -0.9), (-0.12, -0.02)), ((0.0, -0.92), (0.0, -0.05))):
        limb([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], [0.045, 0.04, 0.035],
             iron if p0[0] else iron2, y=0.05 if p0[0] == 0 else 0.0)
    blob([(-0.12, -0.38), (0.12, -0.38), (0.12, -0.32), (-0.12, -0.32)], iron2, y=-0.03)
    bas = [(-0.36, 0.12), (0.36, 0.12), (0.22, -0.12), (-0.22, -0.12)]
    blob(bas, toon('ft_glow', U.TAN), y=0.02)
    for i in range(6):
        x0 = -0.3 + 0.12 * i
        blob([(x0 - 0.018, 0.12), (x0 + 0.018, 0.12), (x0 * 0.62 + 0.014, -0.12), (x0 * 0.62 - 0.014, -0.12)], iron,
             y=-0.02, outline=False)
    for z, w in ((0.1, 0.36), (-0.02, 0.3), (-0.11, 0.23)):
        blob([(-w, z - 0.022), (w, z - 0.022), (w, z + 0.022), (-w, z + 0.022)], iron, y=-0.03, outline=False)
    for (x, z, s_, a) in ((0.0, 0.1, 0.78, 90), (0.04, 0.62, 0.62, 95), (-0.03, 1.02, 0.42, 85)):
        flame(x, z, s_, (fo, fi), y=0.03 - z * 0.02, ang=a)
        blob(closed([(x + px * s_ * 0.7, z + 0.05 + pz * s_ * 0.7) for px, pz in FLAME], 4), fm,
             y=0.02 - z * 0.02, outline=False)
    for x0, z0, a, sc in ((-0.32, 0.2, 125, 0.3), (0.32, 0.22, 55, 0.3), (-0.22, 0.6, 115, 0.22),
                          (0.24, 0.66, 62, 0.2)):
        flame(x0, z0, sc, (fo, fi), y=0.04, ang=a)
    rnd = random.Random(103)
    for _ in range(10):
        a = math.radians(rnd.uniform(40, 140)); d = rnd.uniform(0.5, 1.0)
        disc(math.cos(a) * d * 0.55, 0.6 + math.sin(a) * d * 0.7, rnd.uniform(0.012, 0.022), fi, y=-0.1, n=10,
             ink=INK_W * 0.4)
    if b:
        return
    for x0 in (-0.7, -0.55, 0.58, 0.72):
        pts = [(x0 + 0.05 * math.sin(i * 0.9), -0.4 + i * 0.09) for i in range(9)]
        strip(pts, [0.03 * (1 - i / 9) + 0.006 for i in range(9)], steam, -0.05)


# ----------------------------------------------------------------- 닌자 (표창수 · 분신이 함께 씀)
def _ninja(cloth, cloth2, skin, scarf, pose='throw', y=0.0, ox=0.0, oz=0.0, s=1.0, outline=True, ink=None):
    sm = U.sumi('nj_eye')
    T = lambda pts: _tf(pts, ox, oz, s)
    kw = dict(outline=outline, ink=ink)
    if pose == 'throw':
        blob(T([(-0.42, 0.62), (-0.38, 0.66), (0.18, -0.02), (0.14, -0.06)]), sm, y=y + 0.08, **kw)
        limb(T([(-0.06, -0.04), (-0.32, -0.3), (-0.6, -0.54), (-0.7, -0.58)]), [0.18 * s, 0.13 * s, 0.08 * s, 0.07 * s],
             cloth2, y=y + 0.05, **kw)
        limb(T([(-0.04, 0.3), (-0.26, 0.18), (-0.44, 0.26)]), [0.1 * s, 0.08 * s, 0.07 * s], cloth2, y=y + 0.04, **kw)
        blob(T(closed([(0.02, 0.42), (0.2, 0.36), (0.24, 0.12), (0.14, -0.08), (-0.12, -0.08), (-0.18, 0.12),
                       (-0.1, 0.36)], 5)), cloth, y=y, **kw)
        limb(T([(0.08, -0.04), (0.34, -0.2), (0.36, -0.56), (0.48, -0.62)]), [0.18 * s, 0.14 * s, 0.09 * s, 0.08 * s],
             cloth, y=y - 0.03, **kw)
        limb(T([(0.12, 0.3), (0.36, 0.33), (0.6, 0.4)]), [0.1 * s, 0.085 * s, 0.07 * s], cloth, y=y - 0.04, **kw)
        cx, cz = T([(0.64, 0.41)])[0]
        disc(cx, cz, 0.045 * s, skin, y=y - 0.05, n=12, **kw)
        hx, hz = 0.18, 0.54
    else:
        for sx in (-1, 1):
            limb(T([(sx * 0.12, -0.2), (sx * 0.17, -0.55), (sx * 0.2, -0.8)]), [0.15 * s, 0.11 * s, 0.09 * s],
                 cloth2 if sx < 0 else cloth, y=y + 0.03, **kw)
        blob(T(closed([(-0.17, 0.42), (0.17, 0.42), (0.22, 0.0), (0.27, -0.26), (-0.27, -0.26), (-0.22, 0.0)], 4)),
             cloth, y=y, **kw)
        for sx in (-1, 1):
            limb(T([(sx * 0.18, 0.36), (sx * 0.25, 0.16), (sx * 0.04, 0.17)]), [0.1 * s, 0.085 * s, 0.07 * s],
                 cloth2, y=y - 0.03, **kw)
        blob(T([(-0.045, 0.14), (0.045, 0.14), (0.04, 0.24), (0.02, 0.34), (-0.02, 0.34), (-0.04, 0.24)]), skin,
             y=y - 0.05, **kw)
        hx, hz = 0.0, 0.58
    cx, cz = T([(hx, hz)])[0]
    disc(cx, cz, 0.14 * s, cloth, y=y - 0.01, n=24, **kw)
    d = 1 if pose == 'throw' else 0
    blob(T([(hx - 0.1 + 0.08 * d, hz - 0.01), (hx + 0.13 + 0.02 * d, hz + 0.01), (hx + 0.12 + 0.02 * d, hz + 0.06),
            (hx - 0.1 + 0.08 * d, hz + 0.05)]), skin, y=y - 0.03, outline=False)
    for ex in ((0.07, 0.12) if d else (-0.05, 0.05)):
        cx, cz = T([(hx + ex, hz + 0.03)])[0]
        disc(cx, cz, 0.014 * s, sm, y=y - 0.04, n=8, outline=False)
    stroke(T([(hx - 0.08 + 0.1 * d, hz + 0.1), (hx + 0.12, hz + 0.075)]), 0.02 * s, 0.006 * s, sm, y=y - 0.04)
    if scarf is not None:
        sd = -1 if pose == 'throw' else 1
        limb(T([(hx - 0.02, hz - 0.12), (hx + sd * 0.3, hz - 0.05), (hx + sd * 0.55, hz - 0.16),
                (hx + sd * 0.82, hz - 0.02)]), [0.07 * s, 0.08 * s, 0.06 * s, 0.015 * s], scarf, y=y + 0.06, **kw)


def arm_ninja():
    _ink(0.015)
    b = _board()
    _card('手裏剣', [('#2c3646', 0.0, 0.7, 0.95, 0.1)], aspect=1.15, seed=107, moon=(0.25, 0.28, 0.16, '#eddcab'),
          halo=('#c7d6da', 0.85))
    cloth = toon('nj_cloth', U.AI, boka=('z', 0.4, -0.3, '#1f2c40', 0.6))
    cloth2 = toon('nj_cloth2', '#223047')
    skin = toon('nj_skin', '#e3c59c')
    scarf = toon('nj_scarf', U.BENI, pat='shima', pat_col='#7a2528', pat_map='xz', pat_scale=(18, 1))
    _ninja(cloth, cloth2, skin, scarf, 'throw', y=0.0, ox=-0.2, oz=0.0)
    lit = toon('nj_lit', '#b8bec2', boka=('x', 0.3, 0.95, '#e1e1d8', 0.6))
    shd = toon('nj_shd', '#4b5462')
    trail = toon('nj_trail', '#cfdcdf' if b else U.SORA)
    for (x, z, a) in ((0.72, 0.68, 15), (0.84, 0.4, 40), (0.72, 0.12, 70)):
        _star4(x, z, 0.1, (lit, shd), y=-0.1, ang=a)
        dx, dz = x - 0.46, z - 0.4
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        pts = [(0.46 + ux * L * (0.25 + 0.55 * i / 8), 0.4 + uz * L * (0.25 + 0.55 * i / 8)) for i in range(9)]
        strip(pts, [0.004 + 0.014 * i / 8 for i in range(9)], trail, -0.06)
    if b:
        return
    blob([(-1.0, -0.86), (1.0, -0.86), (1.0, -0.66), (0.4, -0.64), (-0.3, -0.68), (-1.0, -0.64)],
         toon('nj_roof', '#55606a', pat='stripe', pat_col='#3c4650', pat_map='xz', pat_scale=(10, 1.0)), y=0.2)


# ----------------------------------------------------------------- 번개 폭풍: 먹구름 + 벼락 셋 + 소나기 사선
def arm_storm():
    _ink(0.016)
    b = _board()
    _card('雷雨', [('#2b303d', 0.0, 0.7, 0.96, 0.25), ('#6d7a84', 0.7, 0.95, 0.5, 0.0)], aspect=0.9, seed=109,
          pos='tl', sign='br', halo=('#ead79a', 0.9))
    rnd = random.Random(109)
    cl = toon('st_cloud', '#4a5060', boka=('z', 0.4, 0.75, '#2b2f3a', 0.8))
    cl2 = toon('st_cloud2', '#646a78', boka=('z', 0.3, 0.6, '#3c414c', 0.6))
    bo = toon('st_bolt', '#f0d77a', boka=('z', 0.6, -0.6, '#f4e7b8', 0.5))
    bi = toon('st_bolt_i', '#fbf5df')
    kumo([(-0.7, 0.52, 0.2), (-0.42, 0.62, 0.28), (-0.06, 0.66, 0.3), (0.3, 0.62, 0.26), (0.62, 0.52, 0.2)], cl,
         y=0.0, flat=0.45)
    kumo([(-0.5, 0.4, 0.14), (-0.22, 0.44, 0.18), (0.12, 0.43, 0.17), (0.42, 0.38, 0.13)], cl2, y=-0.04, flat=0.4)
    bolt([(-0.32, 0.36), (-0.44, 0.08), (-0.34, 0.02), (-0.5, -0.36), (-0.4, -0.42), (-0.56, -0.78)], 0.1, 0.03, bo,
         bi, y=-0.1, branches=([(-0.34, 0.02), (-0.18, -0.16), (-0.22, -0.26)],))
    bolt([(0.1, 0.38), (0.0, 0.12), (0.12, 0.06), (0.02, -0.3), (0.1, -0.34), (-0.02, -0.66)], 0.08, 0.025, bo, bi,
         y=-0.11)
    bolt([(0.46, 0.34), (0.38, 0.12), (0.48, 0.06), (0.36, -0.22), (0.46, -0.26), (0.34, -0.5)], 0.07, 0.02, bo, bi,
         y=-0.12)
    rain = toon('st_rain', '#54606c'); rain2 = toon('st_rain2', '#9aa6ae')
    if b:
        for i in range(10):
            x = -0.7 + 1.4 * i / 9 + rnd.uniform(-0.05, 0.05)
            strip([(x, 0.3), (x - 0.12, -0.12)], [0.012, 0.008], rain2 if i % 2 else rain, -0.06)
        return
    _rain(rnd, 50, (rain, rain2), ang=-72, box_=(-1.0, 1.3, 0.5, 0.2), L=(0.7, 1.4))


# ----------------------------------------------------------------- 화산: 붉은 후지 (가이후카이세이) 가 터짐
def arm_volcano():
    _ink(0.016)
    b = _board()
    _card('噴火', [('#3a5675', 0.0, 0.3, 0.9, 0.0), ('#c9d4d0', 0.3, 0.65, 0.4, 0.0)], aspect=1.25, seed=113,
          halo=('#efc68a', 0.85), sign='br', pos='tl')
    rnd = random.Random(113)
    mt = toon('v_mt', '#9a4b33', boka=('z', 0.1, -0.7, '#5a2e24', 0.8), boka2=('z', 0.25, 0.45, '#b8654a', 0.6))
    snow = toon('v_snow', U.GOFUN)
    lava = toon('v_lava', U.SHU, boka=('z', 0.0, 1.0, U.TAN, 0.6))
    fo = toon('v_fo', U.SHU); fi = toon('v_fi', U.KIHADA)
    smoke = toon('v_smoke', '#6f6a66', boka=('z', 0.8, 1.3, '#3f3b3a', 0.7))
    tree = toon('v_tree', '#3f5a48')
    W0, top = 1.05, 0.28

    def side(t):
        return top - (top + 0.75) * (t ** 0.62)
    cone = [(-0.14 - (W0 - 0.14) * i / 20, side(i / 20)) for i in range(21)][::-1]
    cone = cone + [(0.14 + (W0 - 0.14) * i / 20, side(i / 20)) for i in range(21)]
    blob(cone, mt, y=0.0)
    for x0, L, a in ((-0.1, 0.32, -110), (-0.03, 0.22, -98), (0.05, 0.3, -82), (0.12, 0.2, -70), (-0.16, 0.18, -125)):
        curl(x0, top - 0.01, a, L, 0.05, snow, y=-0.03, curl=0.0, bend=0.1, n=10, pw=1.0, ink=INK_W * 0.5)
    for pts in ([(-0.06, 0.26), (-0.16, 0.02), (-0.3, -0.2), (-0.36, -0.42)],
                [(0.08, 0.26), (0.2, 0.0), (0.26, -0.24), (0.4, -0.5)]):
        limb(pts, [0.06, 0.05, 0.035, 0.015], lava, y=-0.04, ink=INK_W * 0.6)
    flame(0.0, top - 0.02, 0.55, (fo, fi), y=-0.02, ang=90)
    for x0, a, sc in ((-0.12, 120, 0.3), (0.12, 60, 0.3)):
        flame(x0, top, sc, (fo, fi), y=-0.01, ang=a)
    for k in range(9):
        a = math.radians(30 + 120 * k / 8 + rnd.uniform(-6, 6)); d = rnd.uniform(0.62, 0.92)
        x, z = math.cos(a) * d * 0.9, top + 0.3 + math.sin(a) * d * 0.62
        disc(x, z, rnd.uniform(0.03, 0.05), lava, y=-0.1, n=12, ink=INK_W * 0.6)
        disc(x, z, 0.014, fi, y=-0.12, n=8, outline=False)
    if b:
        return
    kumo([(-0.3, 1.05, 0.14), (-0.08, 1.12, 0.18), (0.18, 1.08, 0.15), (0.36, 1.02, 0.1)], smoke, y=0.1)
    for i in range(16):
        x = -1.05 + 2.1 * i / 15
        disc(x, -0.72 + rnd.uniform(-0.02, 0.04), rnd.uniform(0.07, 0.1), tree, y=-0.2, n=14, sx=0.8, ink=INK_W * 0.6)


# ----------------------------------------------------------------- 지진: 나마즈에 (큰 메기 + 가나메이시 돌)
def arm_quake():
    _ink(0.016)
    b = _board()
    _card('鯰', [('#5f747e', 0.0, 0.3, 0.8, 0.0)], aspect=1.3, seed=127, halo=('#d6d0b5', 0.85))
    body = toon('q_body', '#4e5946', boka=('z', 0.2, -0.05, '#323a2e', 0.7), pat='kanoko', pat_col='#3a4434',
                pat_map='xz', pat_scale=(5, 5), pat_amt=0.4)
    belly = toon('q_belly', '#c9bc94', boka=('z', -0.25, -0.1, '#a99a72', 0.6))
    fin = toon('q_fin', '#3a4434')
    eye = toon('q_eye', U.KIHADA)
    mouth = toon('q_mouth', '#9c3a2c')
    stone = toon('q_stone', '#8b8274', boka=('z', 0.5, 0.32, '#55504a', 0.8))
    rope = toon('q_rope', '#d6c08c', pat='rope', pat_col='#9a7a4a', pat_map='uv', pat_scale=(26, 1))
    shide = toon('q_shide', U.GOFUN)
    shake = toon('q_shake', '#e9dfc4' if b else U.AI)
    sm = U.sumi()
    blob(closed([(-0.82, 0.04), (-1.04, 0.22), (-1.1, 0.0), (-1.04, -0.2)], 4), fin, y=0.03)
    bd = closed([(0.78, 0.0), (0.72, 0.18), (0.5, 0.3), (0.1, 0.32), (-0.3, 0.22), (-0.65, 0.1), (-0.88, 0.05),
                 (-0.88, -0.06), (-0.6, -0.12), (-0.2, -0.22), (0.3, -0.24), (0.66, -0.16)], 8)
    blob(bd, body, y=0.0)
    blob(closed([(0.66, -0.12), (0.3, -0.2), (-0.2, -0.18), (-0.6, -0.09), (-0.2, -0.08), (0.3, -0.06),
                 (0.6, -0.04)], 6), belly, y=-0.03, outline=False)
    blob(closed([(-0.1, 0.3), (-0.02, 0.44), (0.1, 0.32)], 4), fin, y=0.02)
    blob(closed([(-0.62, 0.08), (-0.5, 0.2), (-0.36, 0.24), (-0.4, 0.14)], 4), fin, y=0.02)
    blob(closed([(0.2, -0.22), (0.1, -0.36), (0.32, -0.24)], 4), fin, y=-0.02)
    blob(closed([(0.79, 0.02), (0.6, -0.03), (0.52, -0.06), (0.62, -0.1), (0.76, -0.06)], 4), mouth, y=-0.04)
    disc(0.56, 0.14, 0.045, eye, y=-0.05, n=16, ink=INK_W * 0.7)
    disc(0.57, 0.14, 0.022, sm, y=-0.06, n=10, outline=False)
    stroke([(0.46, 0.2), (0.56, 0.21), (0.64, 0.18)], 0.02, 0.006, sm, y=-0.06)
    for x0, z0, a, L, c in ((0.74, 0.04, 60, 0.6, 1.1), (0.72, -0.06, -40, 0.62, -1.0), (0.6, 0.0, 120, 0.3, -0.6),
                            (0.62, -0.08, -110, 0.28, 0.6)):
        curl(x0, z0, a, L, 0.028, sm, y=-0.07, curl=c, bend=0.6, n=16, pw=1.1, outline=False)
    blob(closed([(0.2, 0.3), (0.16, 0.5), (0.26, 0.64), (0.44, 0.66), (0.54, 0.52), (0.5, 0.32)], 5), stone, y=-0.02)
    tube(spline([(0.16, -0.1, 0.46), (0.34, -0.1, 0.43), (0.54, -0.1, 0.46)], 5), 0.025, rope, n=8, name='rope')
    for x in (0.26, 0.42):
        blob([(x - 0.03, 0.43), (x + 0.03, 0.43), (x + 0.0, 0.36), (x + 0.04, 0.33), (x - 0.0, 0.28), (x - 0.04, 0.3),
              (x - 0.01, 0.35)], shide, y=-0.12, ink=INK_W * 0.5, corner=40)
    for r, a0 in ((0.62, 40), (0.74, 44), (0.62, 220), (0.74, 224)):
        pts = [(math.cos(math.radians(a0 + 100 * i / 14)) * r * 1.4, math.sin(math.radians(a0 + 100 * i / 14)) * r * 0.7)
               for i in range(15)]
        strip(pts, [0.016 * math.sin(math.pi * i / 14) + 0.003 for i in range(15)], shake, -0.08)
    if b:
        return
    blob([(-1.1, -0.95), (1.1, -0.95), (1.1, -0.5), (-1.1, -0.5)],
         toon('q_ground', '#a28a5e', boka=('z', -0.5, -0.95, '#6f5a3a', 0.6)), y=0.2)
    for pts in (((-0.6, -0.5), (-0.55, -0.66), (-0.62, -0.8)), ((0.3, -0.5), (0.36, -0.7), (0.3, -0.9))):
        stroke(list(pts), 0.02, 0.004, sm, y=0.1)


WEAPONS.update({
    'arm_water': (arm_water, (0, 0), NAVY),
    'arm_flametower': (arm_flametower, (0, 0), NAVY),
    'arm_ninja': (arm_ninja, (0, 0), NAVY),
    'arm_storm': (arm_storm, (0, 0), NAVY),
    'arm_volcano': (arm_volcano, (0, 0), NAVY),
    'arm_quake': (arm_quake, (0, 0), NAVY),
})
