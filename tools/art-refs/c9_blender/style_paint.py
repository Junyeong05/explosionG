"""c10 그림체 키트 `paint` — 핸드페인트 3D, Ori 결 (장판).

- 끊긴 셀 단 대신 부드러운 그러데이션: 깊고 차가운 그늘(남보라) -> 바탕 -> 따뜻한 빛(호박)
- 붓 자국: 물체 좌표 보로노이(노이즈로 비튼 칸)마다 밝기 · 색을 조금씩 흔들어 칠한 덩어리처럼
- 위는 밝고 아래는 깊게 (손으로 칠한 텍스처의 위 → 아래 그러데이션)
- 가장자리 빛 (프레넬) 로 역광 테
- 빛나는 것: 가운데로 갈수록 밝은 부드러운 빛 + 일렁이는 결. 번짐(bloom) · 빛 테는 후처리(style_paint_post)
- 검은 외곽선 없음
"""
import colorsys
import bpy
import rig
from rig import lin4, hex3, _nodes, _m, _mix, _MATS

finish_kw = {'no_outline': True}

DEEP = (0.63, 0.10)   # 그늘 쪽 색상(남보라) · 돌리는 양
WARM = (0.11, 0.05)   # 빛 쪽 색상(호박) · 돌리는 양


def _shift(rgb, h_to, amt, s_mul, v_mul, v_add=0.0):
    return rig._hsv_shift(rgb, h_to, amt, s_mul, v_mul, v_add)


def palette(base):
    b = hex3(base)
    h, s, v = colorsys.rgb_to_hsv(*b)
    deep = _shift(b, DEEP[0], DEEP[1] * 1.2, 1.2, 0.2)
    deep = tuple(deep[i] * 0.7 + (0.05, 0.08, 0.2)[i] * 0.3 for i in range(3))
    shade = _shift(b, DEEP[0], DEEP[1] * 0.8, 1.1, 0.5)
    b = _shift(b, 0.0, 0.0, 1.0, 0.9)
    light = _shift(b, WARM[0], WARM[1], 0.95, 1.12, 0.06)
    top = _shift(b, WARM[0], WARM[1] * 1.4, 0.6, 1.15, 0.22)
    tint = _shift(b, DEEP[0], 0.035, 1.1, 0.9)
    return deep, shade, b, light, top, tint


def _coord(N, L, kind='Object'):
    tc = N.new('ShaderNodeTexCoord')
    return tc.outputs[kind]


def _dabs(N, L, scale, stretch, seed):
    """붓 자국 칸: 노이즈로 비튼 보로노이 -> 칸마다 무작위 값 (0..1) 둘."""
    co = _coord(N, L)
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    mp.inputs['Rotation'].default_value = (0.3 * seed, 0.7 * seed, 1.1 * seed)
    mp.inputs['Location'].default_value = (seed * 1.7, seed * 0.9, seed * 2.3)
    L.new(co, mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 2.2
    nz.inputs['Detail'].default_value = 2.0
    L.new(mp.outputs[0], nz.inputs['Vector'])
    # 좌표 + 노이즈 색 (비틀기)
    wv = N.new('ShaderNodeVectorMath'); wv.operation = 'MULTIPLY_ADD'
    L.new(nz.outputs['Color'], wv.inputs[0])
    wv.inputs[1].default_value = (0.55, 0.55, 0.55)
    L.new(mp.outputs[0], wv.inputs[2])
    vo = N.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = scale
    vo.inputs['Randomness'].default_value = 1.0
    L.new(wv.outputs[0], vo.inputs['Vector'])
    sp = N.new('ShaderNodeSeparateColor')
    L.new(vo.outputs['Color'], sp.inputs[0])
    return sp.outputs[0], sp.outputs[1], nz.outputs['Fac']


def toon(name, base, shadow=None, light=None, spec=0.0, **kw):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    deep, shade, b, li, top, tint = palette(base)
    if light:   # 모델이 준 빛 색은 따뜻한 쪽으로 반만 섞음
        lc = hex3(light)
        li = tuple((li[i] + lc[i]) / 2 for i in range(3))
    dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    r1, r2, nf = _dabs(N, L, 7.0, (1.0, 1.0, 2.6), (sum(map(ord, name)) % 7) + 1)
    # 밝기 흔들기: 붓 칸 + 노이즈
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', r1, 0.5), 0.22))
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nf, 0.5), 0.18))
    # 위 밝고 아래 깊게 (물체마다 Generated Z)
    gsep = N.new('ShaderNodeSeparateXYZ'); L.new(_coord(N, L, 'Generated'), gsep.inputs[0])
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', gsep.outputs[2], 0.5), 0.22))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = 0.12; els[0].color = lin4(deep)
    els[1].position = 0.4; els[1].color = lin4(shade)
    e = els.new(0.66); e.color = lin4(b)
    e = els.new(0.9); e.color = lin4(li)
    e = els.new(1.0); e.color = lin4(top)
    L.new(lv, ramp.inputs[0])
    col = ramp.outputs[0]
    # 색 흔들기: 몇몇 붓 칸은 옆 색으로
    k = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', r2, 0.62), 0.35)
    col = _mix(N, L, k, col, tint)
    # 역광 테 (프레넬)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.25
    rim = _m(N, L, 'POWER', lw.outputs['Fresnel'], 2.2)
    col = _mix(N, L, _m(N, L, 'MINIMUM', _m(N, L, 'MULTIPLY', rim, 0.55), 0.55), col, top)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.3
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        sk = _m(N, L, 'MULTIPLY', _m(N, L, 'POWER', gbw.outputs[0], 1.6), spec * 0.7)
        col = _mix(N, L, _m(N, L, 'MINIMUM', sk, 0.8), col, '#fff4d8')
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛나는 것: 바깥 color -> 가운데 core (부드럽게) + 일렁이는 결."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = hex3(color)
    c = rig._hsv_shift(c, 0.0, 0.0, 0.95, 1.0)     # 네온 덜어 냄
    k = hex3(core) if core else tuple(c[i] + (1 - c[i]) * 0.55 for i in range(3))
    edge = rig._hsv_shift(c, 0.0, 0.03, 1.1, 0.62)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    r1, r2, nf = _dabs(N, L, 3.0, (1.0, 1.0, 1.0), (sum(map(ord, name)) % 5) + 2)
    f = _m(N, L, 'ADD', lw.outputs['Facing'], _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nf, 0.5), 1.1))
    f = _m(N, L, 'ADD', f, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', r1, 0.5), 0.3))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = 0.05; els[0].color = lin4(k)
    els[1].position = 0.35; els[1].color = lin4(c)
    e = els.new(0.75); e.color = lin4(edge)
    L.new(f, ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def fog(name, color, core=None, alpha=0.8):
    """빛 머금은 안개 (독구름): 가운데 밝고 가장자리 투명해지는 빛 덩이."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = hex3(color)
    k = hex3(core) if core else tuple(c[i] + (1 - c[i]) * 0.5 for i in range(3))
    edge = rig._hsv_shift(c, DEEP[0], 0.05, 1.1, 0.55)
    dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.45
    r1, r2, nf = _dabs(N, L, 1.2, (0.6, 0.6, 0.6), (sum(map(ord, name)) % 5) + 3)
    f = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', lw.outputs['Facing'], 0.6), _m(N, L, 'MULTIPLY', bw.outputs[0], -0.55))
    f = _m(N, L, 'ADD', f, 0.45)
    f = _m(N, L, 'ADD', f, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nf, 0.5), 0.3))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'LINEAR'
    els = ramp.color_ramp.elements
    els[0].position = 0.1; els[0].color = lin4(k)
    els[1].position = 0.45; els[1].color = lin4(c)
    e = els.new(0.8); e.color = lin4(edge)
    L.new(f, ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0])
    # 가장자리로 갈수록 투명
    tr = N.new('ShaderNodeBsdfTransparent')
    fa = _m(N, L, 'MINIMUM', _m(N, L, 'MULTIPLY', _m(N, L, 'POWER', lw.outputs['Facing'], 1.4), 1.0 - alpha + 0.55), 1.0)
    mx = N.new('ShaderNodeMixShader')
    L.new(fa, mx.inputs[0]); L.new(em.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'
    m.use_backface_culling = True
    _MATS[name] = m
    return m

