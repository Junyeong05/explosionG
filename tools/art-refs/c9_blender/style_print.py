"""c10 그림체 키트 `print` — 판화 · 1비트 (마법).

- 색은 둘: 먹(INK) 과 종이(PAPER). 물건마다 많아야 하나의 납작한 강조색(accent, 필사본 안료: 황토 · 주홍 · 남동)
- 명암은 선으로만: 밝기(빛 x 재질 값) 가 낮을수록
  1) 물체를 따라 도는 판화 선(물체 좌표, hdir 에 수직인 줄)이 굵어지고
  2) 더 어두우면 화면 사선 엇갈림 선이 더해지고
  3) 가장 어두우면 먹으로 메운다
- 외곽선은 먹 (inverted hull). 후처리(style_print_post)가 종이로 오려 낸 테두리 · 종이 결을 더한다.
- 28px 에서도 읽히게 선 간격은 굵게 (물건 크기 2 에 25줄 남짓)
"""
import bpy
import rig
from rig import lin4, hex3, _nodes, _m, _mix, _MATS

INK = '#231a14'
PAPER = '#ecdfc2'
SPACING = 0.085       # 판화 선 간격 (물체 좌표)
CROSS_N = 26          # 화면 사선 엇갈림 수

finish_kw = {'outline': INK, 'outline_k': 0.026}


def _lum(h):
    r, g, b = hex3(h)
    return 0.3 * r + 0.59 * g + 0.11 * b


def toon(name, base, shadow=None, light=None, spec=0.0, accent=None, tone=None, hdir=(0, 0, 1), spacing=None,
         spiral=None, **kw):
    """base 는 밝기 값만 쓴다 (tone 으로 직접 줄 수도). accent: 종이 대신 깔 납작한 색."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    V = _lum(base) if tone is None else tone
    dif = N.new('ShaderNodeBsdfDiffuse')
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    if kw.get('dark'):    # 흑요석 · 먹빛: 거의 먹, 빛 받는 곳만 엇갈림 선
        t = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.42), -0.04)
    else:
        t = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.55 + 0.55 * V), 0.3 * V)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.2
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        t = _m(N, L, 'ADD', t, _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.5), spec))
    # 1) 판화 선: 물체 좌표를 hdir 로 잰 줄
    tc = N.new('ShaderNodeTexCoord')
    if spiral:
        # 소용돌이 선: 각도 x 팔 수 + 반지름 x 비틀기 (물체 원점 둘레, XY 평면)
        arms, twist = spiral
        so = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], so.inputs[0])
        ang = _m(N, L, 'ARCTAN2', so.outputs[1], so.outputs[0])
        rad = _m(N, L, 'SQRT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', so.outputs[0], so.outputs[0]),
                                    _m(N, L, 'MULTIPLY', so.outputs[1], so.outputs[1])))
        c1 = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', ang, arms / 6.2832), _m(N, L, 'MULTIPLY', rad, twist))
        f1 = _m(N, L, 'FRACT', c1)
    else:
        dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
        L.new(tc.outputs['Object'], dp.inputs[0]); dp.inputs[1].default_value = hdir
        f1 = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', dp.outputs['Value'], spacing or SPACING))
    tri1 = _m(N, L, 'ABSOLUTE', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', f1, 0.5), 2.0))
    w1 = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 0.8, t), 1.5)
    m1 = _m(N, L, 'GREATER_THAN', w1, tri1)
    # 2) 화면 사선 엇갈림
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])
    d2 = _m(N, L, 'SUBTRACT', sep.outputs[0], sep.outputs[1])
    f2 = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', d2, CROSS_N))
    tri2 = _m(N, L, 'ABSOLUTE', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', f2, 0.5), 2.0))
    w2 = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 0.42, t), 2.0)
    m2 = _m(N, L, 'GREATER_THAN', w2, tri2)
    # 3) 먹 메움
    m3 = _m(N, L, 'LESS_THAN', t, 0.1)
    ink = _m(N, L, 'MAXIMUM', _m(N, L, 'MAXIMUM', m1, m2), m3)
    fill = N.new('ShaderNodeRGB'); fill.outputs[0].default_value = lin4(accent or PAPER)
    col = fill.outputs[0]
    if accent:
        # 가장 밝은 곳은 종이로 (강조색 위 반짝)
        col = _mix(N, L, _m(N, L, 'GREATER_THAN', t, 0.86), col, PAPER)
    col = _mix(N, L, ink, col, INK)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛은 판화에서 비워 둔 종이."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(PAPER)
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def flat(name, color):
    """납작한 한 색 (먹 · 종이 · 강조색 칠)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(color)
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glass(name, edge=0.72):
    """유리: 속은 비치고 가장자리만 먹 선 + 왼쪽 위 반짝 (종이)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    rim = _m(N, L, 'GREATER_THAN', lw.outputs['Facing'], edge)
    ink = N.new('ShaderNodeEmission'); ink.inputs[0].default_value = lin4(INK)
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    L.new(rim, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(ink.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'
    _MATS[name] = m
    return m
