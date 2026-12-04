"""c11 그림체 키트 gameicon — 손그림 RPG 아이템 아이콘 (Diablo · PoE · WoW 아이콘, 하스스톤 카드 그림 결).

알아보는 점
- 원근 있는 3/4 영웅 각도 (정사영 대신 원근 카메라, 가까운 쪽이 크게)
- 값 대비가 큼: 그라데이션 맵 다섯 단 (깊은 그늘 남보라 · 그늘 · 바탕 · 밝음 · 하이라이트 노랑빛),
  매끈하게 이어 칠한 붓 그라데이션 + 위가 밝고 아래가 어두운 아이콘식 세로 그라데이션 + 붓 얼룩 잡음
- 재질 읽힘: 쇠는 하늘 비침 띠 + 또렷한 반짝 (흰 점), 가죽 · 나무는 무른 반짝, 털은 결 잡음
- 그늘 쪽 가장자리에 차가운 테 빛 (rim, 재질마다 색), 맞닿은 틈은 AO 로 어둡게
- 빛나는 심 (glow): 가운데 하얗게 끓는 심 + 바깥 색. 후처리가 번짐 · 기운 (aura) 을 더함
- 공통 외곽선 없음: 판에서 떠 보이는 것은 테 빛 + 뒤의 부드러운 검은 후광 (style_gameicon_post)

4차 (유저: "너무 입체입체한 느낌이 별로") — 손그림 2D 아이콘 쪽으로
- 원근 줄임 (PERSP_K 2.3 -> 4.5)
- 값 덩어리: 그라데이션 맵을 넓은 판 넷 (깊은 그늘 · 그늘 · 바탕 · 밝음) + 하이라이트로, 사이는 짧게 (flat=True)
  쇠 하늘 비침도 판 셋으로. AO 약하게. 반짝은 더 또렷하게 자름
- engrave: 칠한 홈 (덩굴 고리 · 띠), glass: 비치는 칠한 유리, gem: 면마다 값 하나 + 안에서 비치는 심

재질 인자 (samples_gameicon 에서 씀)
  toon(name, base, shadow=None, light=None, spec=0.0, metal=False, rough=0.2, rim=None, rim_k=0.55,
       soft=False, mottle=0.06, deep=None, hi=None, ao=0.6, sat=1.0)
"""
import bpy, math, colorsys
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, lin4, _MATS, _hsv_shift

SOFT = {}
L_KEY = Vector((-0.62, 0.9, 0.62)).normalized()   # 카메라 공간: 왼쪽 위 앞
PERSP_K = 4.5     # 카메라 거리 / 물건 크기 (작을수록 원근이 셈). 4차: 원근을 줄여 평면 그림 쪽으로
PAD = 0.05


def _tones(base, shadow=None, light=None, deep=None, hi=None, sat=1.0):
    b = hex3(base)
    if sat != 1.0:
        h, s, v = colorsys.rgb_to_hsv(*b)
        b = colorsys.hsv_to_rgb(h, min(1, s * sat), v)
    sh = hex3(shadow) if shadow else _hsv_shift(b, 0.70, 0.06, 1.12, 0.52)
    dp = hex3(deep) if deep else _hsv_shift(sh, 0.72, 0.05, 1.05, 0.42)
    li = hex3(light) if light else _hsv_shift(b, 0.12, 0.035, 0.85, 1.2, 0.08)
    hc = hex3(hi) if hi else _hsv_shift(li, 0.13, 0.03, 0.55, 1.15, 0.2)
    return dp, sh, b, li, hc


def _cam_normal(N, L):
    gm = N.new('ShaderNodeNewGeometry')
    vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'
    vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
    L.new(gm.outputs['Normal'], vt.inputs[0])
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], sp.inputs[0])
    return sp


def toon(name, base, shadow=None, light=None, spec=0.0, metal=False, rough=0.2, rim=None, rim_k=0.55,
         soft=False, mottle=0.06, deep=None, hi=None, ao=0.35, sat=1.0, glint=None, vgrad=0.35, strokes=None,
         engrave=None, flat=True, **kw):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dp, sh, b, li, hc = _tones(base, shadow, light, deep, hi, sat)
    # --- 빛 값 (램버트)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    cn = None
    if metal:
        # 하늘 비침: 위 면 밝게 · 옆 어두운 띠 · 아래 되비침 (부드럽게 이어 칠함)
        cn = _cam_normal(N, L)
        rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'EASE' if not flat else 'LINEAR'
        e = rp.color_ramp.elements
        if flat:
            # 칠한 하늘 비침: 넓은 판 셋 (땅 되비침 · 어두운 지평 띠 · 하늘) 사이가 짧게 이어짐
            e[0].position = 0.0; e[0].color = (0.3, 0.3, 0.3, 1)
            e[1].position = 0.3; e[1].color = (0.3, 0.3, 0.3, 1)
            for pos, v in ((0.37, 0.0), (0.47, 0.0), (0.54, 0.42), (0.66, 0.42), (0.73, 1.0)):
                x = e.new(pos); x.color = (v, v, v, 1)
        else:
            e[0].position = 0.0; e[0].color = (0.32, 0.32, 0.32, 1)
            e[1].position = 0.40; e[1].color = (0.0, 0.0, 0.0, 1)
            e3 = e.new(0.52); e3.color = (0.35, 0.35, 0.35, 1)
            e4 = e.new(0.78); e4.color = (1.0, 1.0, 1.0, 1)
        L.new(_m(N, L, 'ADD', _m(N, L, 'MULTIPLY', cn.outputs[1], 0.5), 0.5), rp.inputs[0])
        bwr = N.new('ShaderNodeRGBToBW'); L.new(rp.outputs[0], bwr.inputs[0])
        lv = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', lv, 0.55), _m(N, L, 'MULTIPLY', bwr.outputs[0], 0.5))
    # --- 틈 (AO)
    if ao > 0:
        aon = N.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.16
        aon.samples = 8
        lv = _m(N, L, 'MULTIPLY', lv, _m(N, L, 'ADD', 1.0 - ao, _m(N, L, 'MULTIPLY', aon.outputs['AO'], ao)))
    # --- 아이콘식 세로 그라데이션 (화면 위 밝게, 아래 어둡게)
    tc = N.new('ShaderNodeTexCoord')
    win = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], win.inputs[0])
    if vgrad:
        g = _m(N, L, 'ADD', 1.0 - vgrad * 0.6, _m(N, L, 'MULTIPLY', win.outputs[1], vgrad))
        lv = _m(N, L, 'MULTIPLY', lv, g)
    # --- 붓 얼룩 (물체 좌표 잡음)
    if mottle > 0:
        nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 7.0
        nz.inputs['Detail'].default_value = 3.0
        nz.inputs['Roughness'].default_value = 0.55
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz.outputs['Fac'], 0.5), mottle * 2))
    # --- 붓결 (털 · 나뭇결): 물체 좌표를 한 축으로 늘인 잡음. strokes = (세기, (sx, sy, sz))
    if strokes:
        amt, scl = strokes
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scl
        L.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz2 = N.new('ShaderNodeTexNoise')
        nz2.inputs['Scale'].default_value = 1.0
        nz2.inputs['Detail'].default_value = 4.0
        nz2.inputs['Roughness'].default_value = 0.6
        nz2.inputs['Distortion'].default_value = 0.4
        L.new(mp.outputs[0], nz2.inputs['Vector'])
        st = N.new('ShaderNodeMapRange')
        st.inputs['From Min'].default_value = 0.35; st.inputs['From Max'].default_value = 0.65
        st.inputs['To Min'].default_value = -1.0; st.inputs['To Max'].default_value = 1.0
        L.new(nz2.outputs['Fac'], st.inputs['Value'])
        lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', st.outputs['Result'], amt))
    # --- 새김 (칠한 홈): engrave = (종류, 배율, 세기[, 축])  'rings' 덩굴 고리 · 'bands' 축 따라 띠 · 'runes' 칸
    if engrave:
        kind, esc, ek = engrave[:3]
        if kind == 'rings':
            wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'
            wv.inputs['Scale'].default_value = esc
            wv.inputs['Distortion'].default_value = 7.0
            wv.inputs['Detail'].default_value = 1.5
            L.new(tc.outputs['Object'], wv.inputs['Vector'])
            g0 = N.new('ShaderNodeMapRange')
            g0.inputs['From Min'].default_value = 0.82; g0.inputs['From Max'].default_value = 0.92
            L.new(wv.outputs['Fac'], g0.inputs['Value'])
            line = g0.outputs['Result']
        else:
            ax = engrave[3] if len(engrave) > 3 else 'z'
            sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
            c = sp.outputs['XYZ'.index(ax.upper())]
            fr = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', c, esc))
            g0 = N.new('ShaderNodeMapRange')
            g0.inputs['From Min'].default_value = 0.0; g0.inputs['From Max'].default_value = 0.14
            L.new(fr, g0.inputs['Value'])
            line = _m(N, L, 'SUBTRACT', 1.0, g0.outputs['Result'])
        lv = _m(N, L, 'SUBTRACT', lv, _m(N, L, 'MULTIPLY', line, ek))
    # --- 그라데이션 맵: 4차는 넓은 값 덩어리 넷 (깊은 그늘 · 그늘 · 바탕 · 밝음) + 하이라이트, 사이는 짧게
    ramp = N.new('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    if flat:
        ramp.color_ramp.interpolation = 'LINEAR'
        els[0].position = 0.0; els[0].color = lin4(dp)
        els[1].position = 0.13; els[1].color = lin4(dp)
        for pos, c in ((0.2, sh), (0.35, sh), (0.43, b), (0.62, b), (0.69, li), (0.84, li), (0.93, hc)):
            e = els.new(pos); e.color = lin4(c)
    else:
        ramp.color_ramp.interpolation = 'EASE'
        els[0].position = 0.0; els[0].color = lin4(dp)
        els[1].position = 0.2; els[1].color = lin4(sh)
        e = els.new(0.5); e.color = lin4(b)
        e = els.new(0.82); e.color = lin4(li)
        e = els.new(1.0); e.color = lin4(hc)
    L.new(lv, ramp.inputs[0])
    col = ramp.outputs[0]
    # --- 반짝 (glossy 를 또렷하게 자름)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gr = N.new('ShaderNodeMapRange')
        gr.inputs['From Min'].default_value = 0.42; gr.inputs['From Max'].default_value = 0.5
        L.new(gbw.outputs[0], gr.inputs['Value'])
        gk = _m(N, L, 'MULTIPLY', gr.outputs['Result'], spec)
        gc = hex3(glint) if glint else tuple(hc[i] + (1.0 - hc[i]) * 0.7 for i in range(3))
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(gk, mx.inputs['Factor'])
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(gc)
        col = mx.outputs[2]
    # --- 테 빛 (그늘 쪽 가장자리, 차가운 색)
    if rim_k > 0:
        if cn is None:
            cn = _cam_normal(N, L)
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
        fr = N.new('ShaderNodeMapRange')
        fr.inputs['From Min'].default_value = 0.68; fr.inputs['From Max'].default_value = 0.84
        L.new(lw.outputs['Facing'], fr.inputs['Value'])
        # 오른쪽 · 위쪽 가장자리 (빛 반대 = 뒤 테 빛)
        side = _m(N, L, 'ADD', cn.outputs[0], _m(N, L, 'MULTIPLY', cn.outputs[1], 0.25))
        side = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', side, 0.15), 2.5), 0.0), 1.0)
        rk = _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', fr.outputs['Result'], side), rim_k)
        rc = hex3(rim) if rim else (0.62, 0.8, 1.0)
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'SCREEN'
        L.new(rk, mx.inputs['Factor'])
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(rc)
        col = mx.outputs[2]
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    if soft:
        SOFT[name] = soft if isinstance(soft, int) and soft > 1 else 1
    _MATS[name] = m
    return m


def glow(name, color, core=None, edge=None, swirl=0.0):
    """빛나는 심: 화면을 향한 가운데는 core (하얗게 끓음), 가장자리로 갈수록 color, 끝은 edge (짙게)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = hex3(color)
    core = core or '#ffffff'
    edge = edge or '#%02x%02x%02x' % tuple(int(v * 255) for v in _hsv_shift(c, 0.7, 0.04, 1.1, 0.55))
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = lin4(core)
    e[1].position = 0.38; e[1].color = lin4(color)
    e3 = e.new(0.9); e3.color = lin4(edge)
    L.new(lw.outputs['Facing'], ramp.inputs[0])
    col = ramp.outputs[0]
    if swirl:
        # 안에서 도는 기운: 일그러진 고리 무늬를 밝은 색으로 (가운데 쪽일수록)
        tc = N.new('ShaderNodeTexCoord')
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'
        wv.inputs['Scale'].default_value = 1.4
        wv.inputs['Distortion'].default_value = 11.0
        wv.inputs['Detail'].default_value = 3.0
        wv.inputs['Detail Scale'].default_value = 1.5
        L.new(tc.outputs['Object'], wv.inputs['Vector'])
        k = N.new('ShaderNodeMapRange')
        k.inputs['From Min'].default_value = 0.72; k.inputs['From Max'].default_value = 0.92
        L.new(wv.outputs['Fac'], k.inputs['Value'])
        f = _m(N, L, 'MULTIPLY', k.outputs['Result'], _m(N, L, 'SUBTRACT', 1.0, lw.outputs['Facing']))
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'SCREEN'
        L.new(_m(N, L, 'MULTIPLY', f, swirl), mx.inputs['Factor'])
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(core)
        col = mx.outputs[2]
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glass(name, tint, edge='#e8fbff', alpha=0.18, hi=0.9):
    """칠한 유리: 가운데는 비치고 (뒤 · 안이 보임) 가장자리 · 찍은 반짝만 칠함."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    f = N.new('ShaderNodeMapRange')
    f.inputs['From Min'].default_value = 0.5; f.inputs['From Max'].default_value = 0.8
    L.new(lw.outputs['Facing'], f.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(f.outputs['Result'], mx.inputs['Factor'])
    mx.inputs[6].default_value = lin4(tint); mx.inputs[7].default_value = lin4(edge)
    col = mx.outputs[2]
    a = _m(N, L, 'ADD', alpha, _m(N, L, 'MULTIPLY', f.outputs['Result'], 0.75 - alpha))
    if hi:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.08
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gr = N.new('ShaderNodeMapRange')
        gr.inputs['From Min'].default_value = 0.3; gr.inputs['From Max'].default_value = 0.4
        L.new(gbw.outputs[0], gr.inputs['Value'])
        hk = _m(N, L, 'MULTIPLY', gr.outputs['Result'], hi)
        mx2 = N.new('ShaderNodeMix'); mx2.data_type = 'RGBA'
        L.new(hk, mx2.inputs['Factor']); L.new(col, mx2.inputs[6]); mx2.inputs[7].default_value = (1, 1, 1, 1)
        col = mx2.outputs[2]
        a = _m(N, L, 'MAXIMUM', a, hk)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent')
    ms = N.new('ShaderNodeMixShader')
    L.new(a, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    try:
        m.blend_method = 'BLEND'
    except Exception:
        pass
    m.use_backface_culling = False
    _MATS[name] = m
    return m


def gem(name, base, deep, light, core='#ffffff', rim='#ffffff', facet_k=0.5, core_k=0.5):
    """깎은 보석: 면마다 값 하나 (평평한 칸) + 안에서 비치는 심 (가운데 면일수록 core)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    cn = _cam_normal(N, L)
    # 면 값: 빛 + 카메라 법선 x 로 흔들어 면마다 또렷이 다르게
    v = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], (1.0 - facet_k) * 0.6),
           _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', cn.outputs[0], -0.5), 0.5), facet_k * 0.8))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = lin4(deep)
    e[1].position = 0.22; e[1].color = lin4(base)
    x = e.new(0.44); x.color = lin4(light)
    x = e.new(0.64); x.color = lin4(rim)
    L.new(v, ramp.inputs[0])
    col = ramp.outputs[0]
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.45
    k = N.new('ShaderNodeMapRange')
    k.inputs['From Min'].default_value = 0.35; k.inputs['From Max'].default_value = 0.05
    L.new(lw.outputs['Facing'], k.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'SCREEN'
    L.new(_m(N, L, 'MULTIPLY', k.outputs['Result'], core_k), mx.inputs['Factor'])
    L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(core)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(mx.outputs[2], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


finish_kw = {'no_outline': True}


def after_build(objs):
    for o in objs:
        mats = [s.name for s in o.data.materials if s]
        if mats and mats[0] in SOFT:
            for p in o.data.polygons:
                p.use_smooth = True
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = SOFT[mats[0]]; md.render_levels = SOFT[mats[0]]


def after_finish(cam):
    """정사영 -> 원근 (3/4 영웅 각도), 빛 방향 다시."""
    sc = bpy.context.scene
    R = cam.rotation_quaternion.to_matrix()
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = R @ L_KEY
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    objs = [o for o in sc.objects if o.type == 'MESH']
    pts = rig._mesh_points(objs)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    ext = (hi - lo).length
    fwd = R @ Vector((0, 0, -1))
    D = ext * PERSP_K
    cam.location = centre - fwd * D
    cd = cam.data
    cd.type = 'PERSP'
    cd.sensor_fit = 'AUTO'
    cd.sensor_width = 36.0
    cd.clip_start = 0.01
    # 투영해서 화면 맞춤
    Ri = R.transposed()
    us, vs = [], []
    for p in pts:
        q = Ri @ (p - cam.location)
        z = -q.z
        us.append(q.x / z); vs.append(q.y / z)
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    w, h = u1 - u0, v1 - v0
    big = max(w, h) * (1 + PAD * 2)
    cd.lens = 36.0 / big
    res = max(sc.render.resolution_x, sc.render.resolution_y)
    if w >= h:
        sc.render.resolution_x = res; sc.render.resolution_y = max(64, int(res * (h + big - w) / big))
    else:
        sc.render.resolution_y = res; sc.render.resolution_x = max(64, int(res * (w + big - h) / big))
    cd.shift_x = (u0 + u1) / 2 / big
    cd.shift_y = (v0 + v1) / 2 / big
