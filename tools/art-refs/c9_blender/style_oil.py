"""c11 그림체 키트 `oil` (2차) — 서양 판타지 유화 (D&D · MtG 카드 그림, Elmore / Lockwood 결).

1차 (찰흙 같다는 평) 에서 바꾼 것:
- 렌더한 음영이 아니라 '칠한 명암': Diffuse -> Shader to RGB 로 빛 양만 재서, 화가가 정한 색
  (그늘 핵 · 반사광 · 하늘빛 · 중간 · 밝음 · 가장 밝음) 으로 칠함. 명암 경계(터미네이터)는 좁고 또렷하게,
  잡음으로 경계를 흔들어 어떤 곳은 날카롭고 어떤 곳은 풀림 (lost edge)
- 그늘 속 색: 아래를 보는 면은 따뜻한 반사광, 위를 보는 면은 차가운 하늘빛 (그늘이 회색 찰흙이 아니게)
- 하이라이트는 Glossy 를 재서 문턱으로 끊은 '찍은 반짝' (부드러운 CG 광택 아님)
- 금속은 카메라 법선으로 하늘 / 지평선 / 땅 반사 띠를 칠함 (그림 속 쇠붙이 식)
- 결은 범프로: 비늘 칸 · 나뭇결 · 털 줄 · 새김 무늬가 빛을 받아 또렷한 세부가 됨
- 역광 테 · 반사광은 카메라 공간 법선 (어두운 판에서 떠 보이게, 스티커 테 대신)
- 붓질 · 후광은 style_oil_post (방향장 따라 크기가 다른 붓 획)
"""
import math, os
import bpy
import rig
from rig import lin4, hex3, _nodes, _m, _mix, _MATS
from mathutils import Vector

finish_kw = {'no_outline': True}

RIM_DIR = (0.78, 0.62)      # 카메라 공간 역광 쪽 (오른쪽 위)
RIM_COL = (1.0, 0.80, 0.52)  # 따뜻한 역광 (석양)
SKY = (0.42, 0.52, 0.70)     # 그늘 속 위를 보는 면
BOUNCE = (0.75, 0.42, 0.24)  # 그늘 속 아래를 보는 면 (땅 · 불빛 반사)


def _sep(N, L, sock):
    s = N.new('ShaderNodeSeparateXYZ'); L.new(sock, s.inputs[0])
    return s.outputs


def _cam_normal(N, L, nrm=None):
    vt = N.new('ShaderNodeVectorTransform')
    vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
    L.new(nrm if nrm is not None else N.new('ShaderNodeNewGeometry').outputs['Normal'], vt.inputs[0])
    return _sep(N, L, vt.outputs[0])


def _smooth(N, L, x, lo, hi):
    # 거꾸로 범위 (lo > hi) 는 Blender smoothstep 이 뒤집어 주지 않으므로 1 - smoothstep(hi, lo)
    if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and lo > hi:
        return _m(N, L, 'SUBTRACT', 1.0, _smooth(N, L, x, hi, lo))
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    if isinstance(lo, (int, float)):
        mr.inputs['From Min'].default_value = lo
    else:
        L.new(lo, mr.inputs['From Min'])
    if isinstance(hi, (int, float)):
        mr.inputs['From Max'].default_value = hi
    else:
        L.new(hi, mr.inputs['From Max'])
    L.new(x, mr.inputs['Value'])
    return mr.outputs[0]


def _noise(N, L, scale, detail=3.0, rough=0.55, seed=0.0, stretch=(1, 1, 1)):
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (seed * 1.3, seed * 2.1, seed * 0.7)
    mp.inputs['Scale'].default_value = stretch
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = rough
    L.new(mp.outputs[0], nz.inputs['Vector'])
    return nz.outputs['Fac']


def _hsv(rgb, h_to, amt, s_mul, v_mul, v_add=0.0):
    return rig._hsv_shift(rgb, h_to, amt, s_mul, v_mul, v_add)


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _objc(N, L, stretch=(1, 1, 1)):
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs[0]


def toon(name, base, shadow=None, light=None, spec=0.0, gloss=0.35, rough=None, var=0.12, pat=None, pat_k=0.5,
         pat_scale=None, pat_axis='x', bump=None, belly=None, rim=1.0, metal=0.0, glowy=0.0, core=0.17,
         soft=0.03, hi=None, deco=None, shadow_cast=True, **kw):
    """유화 재질 (칠한 명암).
    base / light / shadow : 중간 · 밝음 · 그늘 핵 색 (없으면 base 에서 화가식으로 돌림)
    spec   : 찍은 반짝 세기 (0..1), gloss: 반짝 크기 (Glossy 거칠기)
    metal  : 하늘 / 지평선 / 땅 반사 띠 (0..1)
    pat    : 'scales' · 'wood' · 'fur' · 'engrave' · 'plates' · 'veins' · 'ridges' · 'cloth' · None (범프 + 틈 색)
    belly  : (축, 값, 색) 축 좌표가 값보다 작은 쪽을 색으로
    glowy  : 그늘이 덜 어두워짐 (비치는 날개 막 · 천)
    core   : 터미네이터 위치 (빛 양), soft: 경계 폭
    """
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    b = hex3(base)
    seed = (sum(map(ord, name)) % 13) * 0.37
    Lc = hex3(light) if light else _hsv(b, 0.11, 0.04, 0.85, 1.35, 0.08)
    Sc = hex3(shadow) if shadow else _hsv(b, 0.97, 0.05, 1.2, 0.26)
    Hc = hi if hi else tuple(min(1.0, 0.55 * Lc[i] + 0.5) for i in range(3))
    Hc = hex3(Hc) if isinstance(Hc, str) else Hc
    if glowy:
        Sc = _lerp(Sc, b, glowy)
    # ---- 결 (범프 높이 + 틈)
    crev = None; height = None
    if pat == 'scales':
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs['Scale'].default_value = pat_scale or 14.0
        L.new(_objc(N, L, (1.0, 1.0, 1.5)), vo.inputs['Vector'])
        d = vo.outputs['Distance']
        crev = _smooth(N, L, d, 0.07, 0.0)
        height = _smooth(N, L, d, 0.0, 0.22)
    elif pat == 'wood':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.inputs['Scale'].default_value = pat_scale or 3.0
        wv.inputs['Distortion'].default_value = 7.0
        wv.inputs['Detail'].default_value = 3.0
        wv.inputs['Detail Scale'].default_value = 2.0
        L.new(_objc(N, L, {'x': (0.2, 1.0, 1.6), 'z': (1.6, 1.0, 0.2), 'y': (1.6, 0.2, 1.0)}[pat_axis]),
              wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.6, 0.95), 0.8)
        height = _m(N, L, 'SUBTRACT', 1.0, crev)
    elif pat == 'fur':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.inputs['Scale'].default_value = pat_scale or 18.0
        wv.inputs['Distortion'].default_value = 4.0
        wv.inputs['Detail'].default_value = 2.0
        L.new(_objc(N, L, {'x': (1.0, 0.15, 0.15), 'z': (0.15, 0.15, 1.0), 'y': (0.15, 1.0, 0.15)}[pat_axis]),
              wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.55, 0.95), 0.9)
        height = _m(N, L, 'SUBTRACT', 1.0, crev)
    elif pat == 'plates':
        obj = _sep(N, L, N.new('ShaderNodeTexCoord').outputs['Object'])
        c = obj['XYZ'.index(pat_axis.upper())]
        fr = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, pat_scale or 0.1))
        crev = _smooth(N, L, fr, 0.16, 0.0)
        height = _smooth(N, L, fr, 0.0, 0.7)
    elif pat == 'engrave':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'
        wv.inputs['Scale'].default_value = pat_scale or 9.0
        wv.inputs['Distortion'].default_value = 8.0
        wv.inputs['Detail'].default_value = 2.0
        L.new(_objc(N, L), wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.8, 0.97), 0.8)
        height = _m(N, L, 'SUBTRACT', 1.0, crev)
    elif pat == 'veins':
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs['Scale'].default_value = pat_scale or 4.0
        vo.inputs['Randomness'].default_value = 1.0
        L.new(_objc(N, L, (1.0, 1.0, 0.6)), vo.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, vo.outputs['Distance'], 0.025, 0.0), 0.8)
        height = _m(N, L, 'SUBTRACT', 1.0, crev)
    elif pat == 'ridges':
        obj = _sep(N, L, N.new('ShaderNodeTexCoord').outputs['Object'])
        c = obj['XYZ'.index(pat_axis.upper())]
        s = _m(N, L, 'SINE', _m(N, L, 'MULTIPLY', c, pat_scale or 60.0))
        crev = _smooth(N, L, s, -0.4, -1.0)
        height = _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', s, 1.0), 0.5)
    elif pat == 'cloth':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.inputs['Scale'].default_value = pat_scale or 40.0
        wv.inputs['Distortion'].default_value = 0.5
        L.new(_objc(N, L), wv.inputs['Vector'])
        height = wv.outputs['Fac']
    nrm = None
    bstr = bump if bump is not None else (0.5 if height is not None else 0.0)
    if height is not None and bstr > 0:
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bstr
        bp.inputs['Distance'].default_value = 0.02
        L.new(height, bp.inputs['Height'])
        nrm = bp.outputs['Normal']
    # ---- 빛 양 (칠할 명암의 자료)
    # 큰 명암 덩어리는 범프 없는 법선으로 (결이 명암을 잘게 부수지 않게), 결은 따로 작은 오르내림으로
    def _light(nn):
        dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
        if nn is not None:
            L.new(nn, dif.inputs['Normal'])
        s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
        bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
        return bw.outputs[0]
    lv = _light(None)
    detail = None
    if nrm is not None:
        detail = _m(N, L, 'SUBTRACT', _light(nrm), lv)
    lv0 = lv
    # 경계 흔들기: 잔 잡음 (붓 자국 같은 경계) + 큰 잡음 (어디는 날카롭고 어디는 풀림)
    nz = _noise(N, L, 9.0, detail=4.0, rough=0.65, seed=seed, stretch=(1, 1, 2.2))
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz, 0.5), 0.14))
    big = _noise(N, L, 1.6, detail=1.0, seed=seed + 5.0)
    w = _m(N, L, 'ADD', soft * 0.4, _m(N, L, 'MULTIPLY', _smooth(N, L, big, 0.4, 0.62), soft * 2.4))
    # 그늘 / 빛 가르기 (sh = 1 이면 그늘)
    sh = _m(N, L, 'SUBTRACT', 1.0, _smooth(N, L, lv, _m(N, L, 'SUBTRACT', core, w), _m(N, L, 'ADD', core, w)))
    # 빛 쪽 안 (중간 -> 밝음 -> 가장 밝음)
    lit_t = _smooth(N, L, lv, core + 0.02, 0.5)
    top_t = _smooth(N, L, lv, 0.62, 0.92)
    mot = _noise(N, L, 2.6, detail=2.0, seed=seed + 2.0)
    geo = N.new('ShaderNodeNewGeometry')
    wn = _sep(N, L, nrm if nrm is not None else geo.outputs['Normal'])
    up = _smooth(N, L, wn[2], 0.1, 0.9)
    down = _smooth(N, L, wn[2], -0.15, -0.85)
    obj = _sep(N, L, N.new('ShaderNodeTexCoord').outputs['Object'])

    def paint(b, Lc, Sc, Hc):
        """색 하나를 칠한 명암으로 (얼룩 · 밝음 · 그늘 핵 · 하늘 / 반사)."""
        warm = _hsv(b, 0.07, 0.04, 1.08, 1.06)
        cool = _hsv(b, 0.62, 0.05, 0.86, 0.94)
        ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'LINEAR'
        els = ramp.color_ramp.elements
        els[0].position = 0.5 - var * 2.5; els[0].color = lin4(cool)
        els[1].position = 0.5 + var * 2.5; els[1].color = lin4(warm)
        L.new(mot, ramp.inputs[0])
        mid = ramp.outputs[0]
        lit = _mix(N, L, _m(N, L, 'MULTIPLY', lit_t, 0.85), mid, Lc)
        lit = _mix(N, L, _m(N, L, 'MULTIPLY', top_t, 0.55), lit, Hc)
        S_core = _mix(N, L, 0.86, mid, Sc)
        sky = tuple(Sc[i] * 0.75 + SKY[i] * 0.25 * (0.3 + b[i]) for i in range(3))
        bnc = tuple(Sc[i] * 0.7 + BOUNCE[i] * 0.3 * (0.3 + b[i]) for i in range(3))
        shc = _mix(N, L, _m(N, L, 'MULTIPLY', up, 0.6), S_core, sky)
        shc = _mix(N, L, _m(N, L, 'MULTIPLY', down, 0.6), shc, bnc)
        return _mix(N, L, sh, lit, shc), shc, bnc

    def tones(c):
        c = hex3(c) if isinstance(c, str) else c
        lc = _hsv(c, 0.11, 0.04, 0.85, 1.35, 0.08)
        return c, lc, _hsv(c, 0.97, 0.05, 1.2, 0.26), tuple(min(1.0, 0.55 * lc[i] + 0.5) for i in range(3))

    col, shc, bnc = paint(b, Lc, Sc, Hc)
    D = {'paint': col, 'shc': shc}
    if belly:
        ax, v, bc = belly
        k = _smooth(N, L, obj['XYZ'.index(ax.upper())], v + 0.02, v - 0.02)
        col = _mix(N, L, k, col, paint(*tones(bc))[0])
    # 무늬 색 (문장 · 줄무늬): deco = (종류, 둘째 색, 배율 …)
    if deco:
        kind, c2 = deco[0], deco[1]
        if kind == 'spiral':      # X 축 둘레 나선 (창 자루)
            ang = _m(N, L, 'DIVIDE', _m(N, L, 'ARCTAN2', obj[2], obj[1]), 2 * math.pi)
            f = _m(N, L, 'FRACT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', obj[0], deco[2]), ang))
            km = _m(N, L, 'MULTIPLY', _smooth(N, L, f, 0.47, 0.5), _smooth(N, L, f, 0.97, 0.94))
        elif kind == 'split':     # (split, 색, 축, 값): 축 값보다 큰 쪽
            km = _smooth(N, L, obj['XYZ'.index(deco[2].upper())], deco[3] - 0.004, deco[3] + 0.004)
        elif kind == 'band':      # (band, 색, 축, 아래, 위)
            c = obj['XYZ'.index(deco[2].upper())]
            km = _m(N, L, 'MULTIPLY', _smooth(N, L, c, deco[3] - 0.004, deco[3] + 0.004),
                    _smooth(N, L, c, deco[4] + 0.004, deco[4] - 0.004))
        elif kind == 'check':     # (check, 색, 배율)
            ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = deco[2]
            L.new(obj_v := N.new('ShaderNodeTexCoord').outputs['Object'], ck.inputs['Vector'])
            km = ck.outputs['Fac']
        col = _mix(N, L, km, col, paint(*tones(c2))[0])
    # 결 (범프) 의 작은 명암: 빛 쪽에서만 또렷하게 (그늘 속은 거의 평평)
    if detail is not None:
        dk_ = _m(N, L, 'MULTIPLY', _m(N, L, 'MAXIMUM', _m(N, L, 'MINIMUM', detail, 0.35), -0.35),
                 _m(N, L, 'ADD', 0.35, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, sh), 1.3)))
        dc = N.new('ShaderNodeMix'); dc.data_type = 'RGBA'
        L.new(_smooth(N, L, dk_, -0.01, 0.01), dc.inputs['Factor'])
        dc.inputs[6].default_value = lin4(_hsv(b, 0.98, 0.04, 1.1, 0.35))
        dc.inputs[7].default_value = lin4(tuple(min(1.0, 0.1 + 1.0 * Lc[i]) for i in range(3)))
        # 들어간 곳은 어두운 색, 솟은 곳은 밝은 색 쪽으로
        col = _mix(N, L, _m(N, L, 'MULTIPLY', _m(N, L, 'ABSOLUTE', dk_), 1.2), col, dc.outputs[2])
    D['detail'] = col
    # 틈 (AO): 겹친 곳 · 오목한 곳 어둡게 (따뜻한 어둠)
    aon = N.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 0.12
    aok = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, aon.outputs['AO']), 0.75)
    dk = _hsv(b, 0.98, 0.05, 1.2, 0.16)
    col = _mix(N, L, aok, col, dk)
    if crev is not None:
        col = _mix(N, L, _m(N, L, 'MULTIPLY', crev, pat_k), col, dk)
    # 금속: 하늘 / 지평선 / 땅 띠 (카메라 공간 법선 y)
    if metal > 0:
        cn = _cam_normal(N, L, nrm)
        ny = _m(N, L, 'ADD', cn[1], _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz, 0.5), 0.25))
        env = N.new('ShaderNodeValToRGB'); env.color_ramp.interpolation = 'LINEAR'
        e = env.color_ramp.elements
        e[0].position = 0.0; e[0].color = lin4(_lerp(Sc, BOUNCE, 0.25))
        e[1].position = 1.0; e[1].color = lin4(_lerp(Lc, SKY, 0.15))
        for pos, c in ((0.38, _lerp(b, BOUNCE, 0.15)), (0.47, _hsv(b, 0.95, 0.03, 1.1, 0.4)),
                       (0.52, _lerp(Sc, (0, 0, 0), 0.4)), (0.56, _lerp(b, Lc, 0.5)), (0.8, Lc)):
            x = e.new(pos); x.color = lin4(c)
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', ny, 0.5), 0.5), env.inputs[0])
        envc = _mix(N, L, sh, env.outputs[0], _mix(N, L, 0.45, env.outputs[0], shc))
        col = _mix(N, L, metal, col, envc)
    # 찍은 반짝: Glossy 를 문턱으로 끊음 (잡음으로 문턱 흔들어 붓으로 찍은 모양)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy')
        gl.inputs['Roughness'].default_value = rough if rough is not None else gloss
        gl.inputs[0].default_value = (1, 1, 1, 1)
        if nrm is not None:
            L.new(nrm, gl.inputs['Normal'])
        g2 = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], g2.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(g2.outputs[0], gbw.inputs[0])
        nz2 = _noise(N, L, 22.0, detail=2.0, seed=seed + 9.0)
        th = _m(N, L, 'ADD', 0.55, _m(N, L, 'MULTIPLY', nz2, 0.9))
        hk = _smooth(N, L, gbw.outputs[0], th, _m(N, L, 'ADD', th, 0.25))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', hk, min(1.0, spec)), col, Hc)
    D['prerim'] = col
    # 역광 테 (카메라 공간 법선 · 오른쪽 위) + 아래 반사 테
    if rim > 0:
        n = _cam_normal(N, L, nrm)
        edge = _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'ABSOLUTE', n[2]))
        side = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', n[0], RIM_DIR[0]), _m(N, L, 'MULTIPLY', n[1], RIM_DIR[1]))
        e1 = _m(N, L, 'ADD', 0.62, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz, 0.5), 0.3))
        rk = _m(N, L, 'MULTIPLY', _smooth(N, L, edge, e1, _m(N, L, 'ADD', e1, 0.12)), _smooth(N, L, side, 0.25, 0.6))
        rc = tuple(min(1.0, RIM_COL[i] * (0.5 + 0.7 * Lc[i]) + 0.12) for i in range(3))
        col = _mix(N, L, _m(N, L, 'MINIMUM', _m(N, L, 'MULTIPLY', rk, rim * 0.65), 1.0), col, rc)
        bside = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', n[0], 0.3), _m(N, L, 'MULTIPLY', n[1], -0.95))
        bk = _m(N, L, 'MULTIPLY', _smooth(N, L, edge, 0.5, 0.85), _smooth(N, L, bside, 0.3, 0.8))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', bk, 0.35 * rim), col, bnc)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    D.update({'lv': lv0, 'sh': sh}); dbg = D.get(os.environ.get('OIL_DEBUG'))
    L.new(dbg if dbg is not None else col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛나는 것 (눈 · 불씨): 가운데 core."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = hex3(color)
    k = hex3(core) if core else tuple(c[i] + (1 - c[i]) * 0.6 for i in range(3))
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'LINEAR'
    els = ramp.color_ramp.elements
    els[0].position = 0.15; els[0].color = lin4(k)
    els[1].position = 0.6; els[1].color = lin4(c)
    L.new(lw.outputs['Facing'], ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def _sun(name, cam, dir_cam, energy, color, angle=1.0, shadow=True):
    R = cam.rotation_quaternion.to_matrix()
    d = R @ Vector(dir_cam).normalized()
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = color
    ld.use_shadow = shadow; ld.angle = math.radians(angle)
    lo = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(lo)
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    return ld


KEY_DIR = (-0.85, 0.9, 0.2)   # 카메라 공간: 왼쪽 위, 조금 앞 (옆빛이 강해 명암 덩어리가 큼)


def after_finish(cam):
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o)
    # 빛 양만 재는 흰 해 하나 (색은 재질이 칠함). 세기 π -> 정면 1.0
    _sun('key', cam, KEY_DIR, math.pi, (1.0, 1.0, 1.0), angle=1.2)
    w = sc.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.0
    try:
        sc.eevee.use_shadows = True
        sc.eevee.shadow_ray_count = 1
        sc.eevee.shadow_step_count = 6
        sc.eevee.shadow_resolution_scale = 1.0
    except Exception:
        pass
    try:
        sc.eevee.use_gtao = True
        sc.eevee.gtao_distance = 0.15
    except Exception:
        pass
    sc.eevee.taa_render_samples = 32
