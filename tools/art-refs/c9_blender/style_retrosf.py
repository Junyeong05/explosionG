"""c12 그림체 키트 retrosf — 70년대 SF 페이퍼백 표지 에어브러시 (크리스 포스 · 피터 엘슨 · 존 버키 결).

알아보는 점
- 크롬: 지평선 반사 (위는 흰빛 -> 하늘 청 -> 남보라, 지평선 바로 아래 가장 어두운 띠 -> 아래로 자줏빛 땅 반사)
  를 매끈한 그러데이션으로. 선 없음, 명암 단 없음 (툰이 아님)
- 칠한 선체: 남보라 · 마젠타 · 청록 칠, 아래로 갈수록 어두워지는 에어브러시 바림 + 부드러운 광택
- 날카로운 반사 줄과 별빛 반짝 (네 갈래 십자) 은 style_retrosf_post.py 가 얹는다
- 빛 (플라즈마 · 엔진 · 빔): 가운데 흰 심 -> 마젠타 / 청록, 바깥으로 번짐 (post)
- 받침 매체 (카드 컷): 남보라 우주 + 성운 띠 + 별 + 행성 가장자리 (post)

finish_kw: 외곽선 없음 (테두리는 post 의 빛 번짐).
재질은 모두 Emission (빛 계산은 노드 안에서): 카메라 공간 법선으로 크롬 반사 지도를 만든다.
"""
import bpy, colorsys
import rig
from rig import _nodes, lin4, hex3, _MATS, _m

# 팔레트
SPACE = '#140f38'     # 남보라 우주
INDIGO = '#2a2470'
VIOLET = '#5b3fae'
MAGENTA = '#e0389a'
PINK = '#ff7ac8'
CYAN = '#38d6f0'
ICE = '#bff4ff'
ORANGE = '#ff8a3c'    # 아주 조금 (엔진 불꽃 끝)
GUN = '#3a3550'       # 어두운 쇠

# 크롬 반사 지도 (아래 -> 위). (위치, 색). 지평선 = 0.47
CHROME_MAP = [
    (0.00, '#d77fb8'),   # 맨 아래 가장자리: 땅에서 튄 마젠타 빛
    (0.12, '#6a3d86'),
    (0.34, '#2c1a4e'),
    (0.455, '#0b0716'),  # 지평선 바로 아래 가장 어두움
    (0.468, '#0b0716'),
    (0.478, '#ffffff'),  # 지평선 위 흰빛 (날카로운 경계)
    (0.56, '#e6f7ff'),
    (0.70, '#8fc8ec'),
    (0.86, '#4a54b4'),
    (0.97, '#1d1a5c'),
    (1.00, '#3a3f9a'),
]


def _ramp(N, mapping, interp='LINEAR'):
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    els[0].position = mapping[0][0]; els[0].color = lin4(mapping[0][1])
    els[1].position = mapping[-1][0]; els[1].color = lin4(mapping[-1][1])
    for p, c in mapping[1:-1]:
        e = els.new(p); e.color = lin4(c)
    return r


def _cam_normal(N, L):
    geo = N.new('ShaderNodeNewGeometry')
    vt = N.new('ShaderNodeVectorTransform')
    vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
    L.new(geo.outputs['Normal'], vt.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(vt.outputs[0], sep.inputs[0])
    return sep.outputs[0], sep.outputs[1], sep.outputs[2]


def _win_y(N, L):
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sep.inputs[0])
    return sep.outputs[1]


def _spec(N, L, rough, lo, hi):
    """날카로운 해 반사 (0..1 세기)."""
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough
    gl.inputs[0].default_value = (1, 1, 1, 1)
    gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], bw.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi
    L.new(bw.outputs[0], mr.inputs[0])
    return mr.outputs[0]


def _screen(N, L, col, k):
    """col 위에 흰빛 k 만큼 (screen)."""
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'SCREEN'
    L.new(k, mx.inputs['Factor'])
    L.new(col, mx.inputs[6]); mx.inputs[7].default_value = (1, 1, 1, 1)
    return mx.outputs[2]


def _tint(N, L, col, hx, amt):
    if not hx or amt <= 0:
        return col
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = amt
    L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(hx)
    return mx.outputs[2]


def _panel(N, L, col, panel, dark='#0d0820', k=0.75):
    """물체 좌표 X 로 가는 이음선 (에어브러시로 그은 가는 어두운 줄). panel = (간격, 굵기[, 밀기])"""
    if not panel:
        return col
    sp, w = panel[:2]
    off = panel[2] if len(panel) > 2 else 0.0
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', _m(N, L, 'ADD', sep.outputs[0], off), sp))
    d = _m(N, L, 'ABSOLUTE', _m(N, L, 'SUBTRACT', f, 0.5))
    # 선 가운데 진하고 양옆으로 부드럽게 (분사 선)
    mr = N.new('ShaderNodeMapRange'); mr.clamp = True
    mr.inputs[1].default_value = 0.5 - w / sp; mr.inputs[2].default_value = 0.5
    L.new(d, mr.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    L.new(_m(N, L, 'MULTIPLY', mr.outputs[0], k), mx.inputs['Factor'])
    L.new(col, mx.inputs[6]); mx.inputs[7].default_value = lin4(dark)
    return mx.outputs[2]


def chrome(name='chrome', tint=None, amt=0.0, horizon=0.0, slope=0.0, wgrad=0.55, spec=1.0, panel=None):
    """에어브러시 크롬. tint/amt: 색 크롬 (마젠타 · 청록 기운). horizon: 지평선 올리고 내림.
    slope: 지평선 기울기 (카메라 x 법선 섞기). wgrad: 평평한 면에 화면 세로 바림."""
    key = 'rs_ch_%s_%s_%.2f_%.2f_%.2f_%.2f' % (name, tint, amt, horizon, slope, wgrad)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    nx, ny, nz = _cam_normal(N, L)
    wy = _win_y(N, L)
    # t = 0.5 + 0.5*(ny*0.9 + nx*slope) + wgrad*(wy-0.5) + horizon
    t = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', ny, 0.9), _m(N, L, 'MULTIPLY', nx, slope))
    t = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', t, 0.5), 0.5)
    t = _m(N, L, 'ADD', t, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', wy, 0.5), wgrad))
    t = _m(N, L, 'SUBTRACT', t, horizon)
    r = _ramp(N, CHROME_MAP)
    L.new(t, r.inputs[0])
    col = _tint(N, L, r.outputs[0], tint, amt)
    col = _panel(N, L, col, panel)
    if spec > 0:
        col = _screen(N, L, col, _m(N, L, 'MULTIPLY', _spec(N, L, 0.06, 0.55, 0.75), spec))
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def paint(base, name='paint', gloss=0.8, dark=None, wgrad=0.35, panel=None):
    """에어브러시 칠: 빛 쪽 밝게 -> 아래 · 그늘 쪽 남보라로 매끈하게, 부드러운 광택 + 가는 반사."""
    key = 'rs_pt_%s_%s_%.2f' % (name, base, gloss)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    b = hex3(base)
    h, s, v = colorsys.rgb_to_hsv(*b)
    lo = dark or '#%02x%02x%02x' % tuple(int(c * 255) for c in colorsys.hsv_to_rgb(0.72, 0.75, 0.10))
    mid = '#%02x%02x%02x' % tuple(int(c * 255) for c in colorsys.hsv_to_rgb((h + 0.72) / 2 if abs(h - 0.72) < 0.5 else h, min(1, s * 1.05), v * 0.55))
    hi = '#%02x%02x%02x' % tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s * 0.55, min(1, v * 1.15 + 0.12)))
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    nx, ny, nz = _cam_normal(N, L)
    wy = _win_y(N, L)
    lv = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.7), _m(N, L, 'MULTIPLY', ny, 0.22))
    lv = _m(N, L, 'ADD', lv, 0.12)
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', wy, 0.5), wgrad))
    r = _ramp(N, [(0.0, lo), (0.10, lo), (0.34, mid), (0.62, base), (0.95, hi)])
    L.new(lv, r.inputs[0])
    col = _panel(N, L, r.outputs[0], panel, k=0.6)
    # 부드러운 광택 (넓게) + 날카로운 반사 (작게)
    col = _screen(N, L, col, _m(N, L, 'MULTIPLY', _spec(N, L, 0.28, 0.25, 0.9), 0.35 * gloss))
    col = _screen(N, L, col, _m(N, L, 'MULTIPLY', _spec(N, L, 0.05, 0.6, 0.8), gloss))
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def light(color, core='#ffffff', name='light', soft=0.5, width=0.35):
    """빛나는 것: 화면 쪽 가운데 흰 심 -> 가장자리 색 (매끈하게)."""
    key = 'rs_lt_%s_%s_%s_%.2f_%.2f' % (name, color, core, soft, width)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = soft
    r = _ramp(N, [(0.0, core), (width, core), (min(0.95, width + 0.4), color), (1.0, color)])
    L.new(lw.outputs['Facing'], r.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(r.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def beam(color, core='#ffffff', name='beam', axis='X', a0=0.0, a1=1.0, width=0.4):
    """에너지 빔: 가운데 흰 심 -> 색, 가장자리 반투명, a0 -> a1 (물체 좌표 axis) 로 가며 사라짐."""
    key = 'rs_bm_%s_%s_%s_%.2f_%.2f' % (name, color, axis, a0, a1)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    r = _ramp(N, [(0.0, core), (width, core), (min(0.95, width + 0.35), color), (1.0, color)])
    L.new(lw.outputs['Facing'], r.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(r.outputs[0], em.inputs[0])
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.clamp = True; mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs[1].default_value = a0; mr.inputs[2].default_value = a1
    mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
    L.new(sep.outputs['XYZ'.index(axis)], mr.inputs[0])
    edge = N.new('ShaderNodeMapRange'); edge.clamp = True
    edge.inputs[1].default_value = 1.0; edge.inputs[2].default_value = 0.55
    edge.inputs[3].default_value = 0.25; edge.inputs[4].default_value = 1.0
    L.new(lw.outputs['Facing'], edge.inputs[0])
    al = _m(N, L, 'MULTIPLY', mr.outputs[0], edge.outputs[0])
    tr = N.new('ShaderNodeBsdfTransparent')
    ms = N.new('ShaderNodeMixShader')
    L.new(al, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'
    _MATS[key] = m
    return m


def flatc(hx):
    key = 'rs_fl_' + hx
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


# ---------------------------------------------------------------- rig.STYLE 갈고리
def toon(name, base, *a, **kw):
    """샘플 밖 모델: 무채색 · 쇠는 크롬, 색 있는 것은 칠."""
    hx = base if isinstance(base, str) else '#808080'
    h, s, v = colorsys.rgb_to_hsv(*hex3(hx))
    if s < 0.22 or kw.get('spec', 0) > 0.3:
        return chrome(name)
    # 팔레트로 끌어당김: 따뜻한 색 -> 마젠타, 찬 색 -> 청록, 나머지 남보라
    if h < 0.12 or h > 0.85:
        return paint(MAGENTA, name)
    if 0.42 < h < 0.6:
        return paint(CYAN, name)
    return paint(VIOLET, name)


def glow(name, color, core=None):
    return light(color, core or '#ffffff', name)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.eevee.taa_render_samples = 32
    sc.render.filter_size = 1.2
