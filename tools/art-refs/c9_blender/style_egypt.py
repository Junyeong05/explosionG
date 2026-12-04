"""c11 그림체 키트: 고대 이집트 벽화 · 색칠한 부조 (egypt) — 신왕국 무덤 벽화.

알아보는 점
- 옆모습 (합성 시점) 평면 그림: 명암 없는 흙 안료 (이집트 청 · 공작석 초록 · 붉은 · 노란 오커 · 검정 · 석고 흰 · 금)
- 가는 붉은 갈색 / 검정 테두리 (색 면마다)
- 날개 깃 띠 · 우라에우스 (코브라) · 앙크 · 스카라베 · 해 원반
- 어두운 판과 떨어뜨리는 것은 스티커 테가 아니라 색칠한 석회 벽 조각 (style_egypt_post):
  얕게 파낸 부조 가장자리 그늘 · 벗겨진 칠 · 깨진 모서리 · 아래 색 블록 띠
모델은 samples_egypt.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
import bpy
import rig
from rig import _nodes, lin4, _MATS

# 안료 (흙 · 광물 색: 채도 낮고 따뜻하게)
BLUE = '#2f6ca6'     # 이집트 청
LAPIS = '#1f3d78'    # 청금석
GREEN = '#3c8a68'    # 공작석
RED = '#b03c26'      # 붉은 오커
YEL = '#dba43c'      # 노란 오커
GOLD = '#e8bd4e'     # 금
BLACK = '#1b1613'    # 숯
WHITE = '#f1e8d2'    # 석고
BROWN = '#7a3a20'    # 갈색 (말)
OL = '#5e1f12'       # 테두리 (붉은 갈색)


def flat(hx):
    """그림자 · 빛 없는 평면 안료 (빛깔 그대로)."""
    key = 'eg_' + hx
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def toon(name, base, *a, **kw):
    # 벽화에는 명암이 없다: 받은 바탕색을 그대로 평면 안료로
    return flat(base if isinstance(base, str) else YEL)


def glow(name, color, core=None):
    return flat(GOLD)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.2
