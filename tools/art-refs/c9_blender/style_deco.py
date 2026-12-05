"""c12 그림체 키트: 아르데코 (deco) — 1920~30 년대 유선형 기계 · 재즈 포스터 (카상드르 · 크라이슬러 빌딩 결).

알아보는 점
- 납작한 면: 명암은 부드러운 그늘이 아니라 '계단 띠' (같은 색이 2~4 단으로 끊어짐)
- 크롬: 에어브러시 크롬의 수평선 반사 (밝은 하늘 띠 → 검은 수평선 → 아래 밝아짐) 를 끊긴 띠로
- 금 · 놋쇠: 짙은 금 → 금 → 밝은 금 → 상아 번쩍 띠
- 방사 대칭 · 계단 단 (지구라트) · 유선형 속도 줄 · 해살 무늬
- 색: 검정 · 크림 + 금 + 청록 · 진홍 (무기마다 주색 하나)
- 어두운 판과 떨어뜨리는 것은 공통 스티커 테가 아니라 아르데코 금 띠 (각진 계단 테) — style_deco_post
모델은 samples_deco.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
import bpy
import rig
from rig import _nodes, lin4, _MATS

BLACK = '#141416'
INK = '#22232a'
CREAM = '#efe5cb'
IVORY = '#f8f2e2'
GOLD_D = '#7a5a19'
GOLD = '#c99a33'
GOLD_L = '#efcd72'
GOLD_W = '#fbf0c8'
TEAL_D = '#0d3b3a'
TEAL = '#1b7a74'
TEAL_L = '#5fb9ac'
CRIM_D = '#560e16'
CRIM = '#9f1f2b'
CRIM_L = '#cf4a4f'
CH0 = '#1d2126'
CH1 = '#4a535a'
CH2 = '#8b969c'
CH3 = '#c9d2d5'
CH4 = '#f3f6f6'

# 계단 띠 (아래 0 -> 위 1)
CHROME = [(0.0, CH1), (0.16, CH2), (0.32, CH3), (0.47, CH0), (0.56, CH1), (0.70, CH2), (0.84, CH3), (0.94, CH4)]
GOLDS = [(0.0, GOLD_D), (0.26, GOLD), (0.55, GOLD_L), (0.80, GOLD_W), (0.90, GOLD_L)]
CRIMS = [(0.0, CRIM_D), (0.30, CRIM), (0.78, CRIM_L)]
TEALS = [(0.0, TEAL_D), (0.40, TEAL), (0.80, TEAL_L)]


def flat(hx):
    """빛 없는 평면 색."""
    key = 'dc_' + hx
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def grad(stops, p0, p1, interp='CONSTANT'):
    """p0 -> p1 (XZ 평면, 세계 좌표) 방향의 계단 띠 (CONSTANT) 나 에어브러시 (LINEAR)."""
    key = 'dcg_%s_%.4f_%.4f_%.4f_%.4f_%s' % (hash(tuple(stops)) & 0xffffff, p0[0], p0[1], p1[0], p1[1], interp)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key[:60])
    nt, out = _nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (p0[0], 0.0, p0[1])
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L2 = dx * dx + dz * dz or 1.0
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (dx / L2, 0.0, dz / L2)
    nt.links.new(tc.outputs['Object'], sub.inputs[0])
    nt.links.new(sub.outputs[0], dot.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.interpolation = interp
    els = cr.elements
    st = sorted(stops)
    els[0].position = 0.0; els[0].color = lin4(st[0][1])
    els[1].position = max(st[1][0], 1e-3) if len(st) > 1 else 1.0
    els[1].color = lin4(st[1][1] if len(st) > 1 else st[0][1])
    for pos, hx in st[2:]:
        e = els.new(pos); e.color = lin4(hx)
    nt.links.new(dot.outputs['Value'], ramp.inputs['Fac'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def toon(name, base, *a, **kw):
    # 포스터 판화: 부드러운 그늘 대신 받은 바탕색 평면 그대로
    return flat(base if isinstance(base, str) else GOLD)


def glow(name, color, core=None):
    return flat(GOLD_L)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.0
