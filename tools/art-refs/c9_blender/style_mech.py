"""c10 그림체 키트 mech — 메카 · 택티컬 (Mechabellum · Into the Breach · Mindustry).

알아보는 점
- 차가운 건메탈 · 강철 · 올리브 + 신호색 하나 (호박 노랑). 따뜻하고 진한 색은 모두 신호색으로 모임
- 어디에나 판 이음선 (면 방향에 맞춘 격자) + 위 · 왼쪽 모따기에 밝은 모서리 단 + 날카로운 흰 반짝
- 경고 줄무늬 · 스텐실 숫자 (samples_mech 의 hazard() · stencil())
- 가늘고 또렷한 어두운 외곽선 + 바깥에 가는 차가운 회색 테 (어두운 판에서 떨어져 보이게)
"""
import bpy, colorsys, math
import rig
from rig import _nodes, _m, _mix, lin4, hex3, _MATS

LINE = '#0f1216'
SIGNAL = '#e0a13a'
STEPS = (0.22, 0.58)
HL = 0.84
PANEL = 0.30      # 판 이음 간격 (물체 좌표)

def _hsv(rgb):
    return colorsys.rgb_to_hsv(*rgb)

def _rgb(h, s, v):
    return colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v)))

def remap(base):
    """아무 색 -> mech 팔레트 (sRGB 튜플)."""
    h, s, v = _hsv(hex3(base))
    if s > 0.42 and v > 0.4 and (h < 0.16 or h > 0.93):
        # 따뜻하고 진한 색 -> 신호색 (밝기만 조금 따름)
        sh, ss, sv = _hsv(hex3(SIGNAL))
        return _rgb(sh, ss, sv * (0.85 + 0.15 * min(1, v / 0.8)))
    if 0.16 <= h < 0.45 and s > 0.2:
        # 초록 · 노랑 초록 -> 올리브 드랩
        return _rgb(0.19, 0.30, v * 0.82)
    # 나머지 -> 푸른 회색 강철 (채도 거의 없앰)
    return _rgb(0.58, min(0.14, s * 0.5 + 0.05), v * 0.92)

def _shade(rgb, vm, sm=1.0, vadd=0.0, hue_to=None, amt=0.0):
    h, s, v = _hsv(rgb)
    if hue_to is not None:
        d = ((hue_to - h + 0.5) % 1.0) - 0.5
        h = h + max(-amt, min(amt, d))
    return _rgb(h, s * sm, v * vm + vadd)

def mech_mat(name, rgb, spec=0.0, panel=True, hl=True, decal=None, hazard=None, flat=False, edge=True):
    """mech 재질: rgb(sRGB 튜플) 를 3단 + 모서리 단 + 반짝으로. hazard=(색a, 색b, 간격) 줄무늬."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    sh = _shade(rgb, 0.46, 1.1, 0.0, 0.62, 0.03)
    li = _shade(rgb, 1.16, 0.85, 0.06)
    hi = _shade(rgb, 1.0, 0.4, 0.38)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])

    def ramp_of(sh_, b_, li_, hi_):
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
        els = r.color_ramp.elements
        els[0].position = 0.0; els[0].color = lin4(sh_)
        els[1].position = STEPS[0]; els[1].color = lin4(b_)
        if not flat:
            e = els.new(STEPS[1]); e.color = lin4(li_)
            if hl:
                e = els.new(HL); e.color = lin4(hi_)
        L.new(lv, r.inputs[0])
        return r.outputs[0]
    col = ramp_of(sh, rgb, li, hi)
    if hazard:
        ca, cb, spc = hazard
        ra, rb = hex3(ca), hex3(cb)
        col_b = ramp_of(_shade(rb, 0.6), rb, _shade(rb, 1.3, 1, 0.06), _shade(rb, 1, 0.4, 0.3))
        col_a = ramp_of(_shade(ra, 0.5, 1.05), ra, _shade(ra, 1.12, 0.85, 0.06), _shade(ra, 1, 0.4, 0.36))
        u = _m(N, L, 'ADD', _m(N, L, 'ADD', sep.outputs[0], sep.outputs[1]), sep.outputs[2])
        k = _m(N, L, 'LESS_THAN', _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', u, spc)), 0.5)
        col = _mix(N, L, k, col_b, col_a)
    if panel:
        # 면 방향에 맞춘 판 이음선: 각 축 선은 그 축과 거의 평행한 면에만
        geo = N.new('ShaderNodeNewGeometry')
        nsep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nsep.inputs[0])
        mask = None
        for i, (spc, off) in enumerate(((PANEL, 0.07), (PANEL * 1.4, 0.11), (PANEL * 0.9, 0.03))):
            c = _m(N, L, 'ADD', sep.outputs[i], off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spc))
            k = _m(N, L, 'LESS_THAN', f, 0.02 / spc)
            ok = _m(N, L, 'LESS_THAN', _m(N, L, 'ABSOLUTE', nsep.outputs[i]), 0.6)
            k = _m(N, L, 'MULTIPLY', k, ok)
            mask = k if mask is None else _m(N, L, 'MAXIMUM', mask, k)
        col = _mix(N, L, mask, col, _shade(sh, 0.5))
    # 아주 옅은 때 (아래쪽 · 잡음) -> 사진처럼 안 되게 끊어서
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0; nz.inputs['Detail'].default_value = 3.0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    gk = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', nz.outputs['Fac'], 0.64), _m(N, L, 'LESS_THAN', lv, STEPS[1]))
    col = _mix(N, L, _m(N, L, 'MULTIPLY', gk, 0.35), col, _shade(sh, 0.8))
    if edge:
        # 빛 쪽 가장자리 밝은 테 (프레넬 + 빛 받는 면만)
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.2
        ek = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', lw.outputs['Facing'], 0.82),
                _m(N, L, 'GREATER_THAN', lv, STEPS[1] - 0.12))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', ek, 0.7), col, hi)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.12
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        g = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.62)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', g, min(1, spec * 1.1)), col, '#f4f6f8')
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None, **kw):
    rgb = remap(base)
    big = hl and not two_tone
    return mech_mat(name, rgb, spec=max(spec, 0.0), panel=kw.get('mech_panel', True), hl=big)

def glow(name, color, core=None):
    h, s, v = _hsv(hex3(color))
    if 0.4 < h < 0.75:
        c, k = '#a9d3e4', '#f2fbff'     # 전기 · 빛: 얼음빛 흰색
    else:
        c, k = SIGNAL, '#ffe7b0'
    return rig.glow_base(name, c, k)

finish_kw = {'outline': LINE, 'outline_k': 0.016}
