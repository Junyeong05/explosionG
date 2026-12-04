"""c11 그림체 키트: 고대 그리스 흑회식 도기 (greek) — Exekias 풍 아티카 흑회식.

알아보는 점
- 그림은 옆모습 하나의 검은 광택 실루엣 (입체 명암 없음, 평면 발광 재질)
- 속 선은 검정을 긁어낸 '새김선': 렌더에서는 키 색 (#00ff00) 으로 그리고, 후처리가 구멍으로 바꿔
  아래 도기 흙 (주황) 이 비치게 한다 (style_greek_post)
- 덧칠은 조금만: 자줏빛 빨강 (갈기 · 수염 · 띠) 과 흰색 (이빨 · 점)
- 어두운 판과 떨어뜨리는 것은 테두리가 아니라 깨진 도기 조각 (모양 들쭉날쭉 + 곡면 그늘 + 뇌문 띠 조각)
모델은 samples_greek.py: 옆 윤곽을 평면으로 그려 (prism 대신 납작한 면 · 띠) 카메라는 정옆 (0°, 0°).
"""
import bpy
import rig
from rig import _nodes, lin4, _MATS

BLACK = '#16110e'
KEY = '#00ff00'      # 새김선 (후처리에서 구멍)
RED = '#7e2a2a'      # 덧칠 자줏빛 빨강
WHITE = '#ebe1cb'    # 덧칠 흰색


def flat(name, hx):
    """그림자 · 빛 없는 평면 색 (검은 광택은 후처리에서)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def toon(name, base, *a, **kw):
    # 흑회식에는 명암이 없다: 어떤 툰 재질도 검은 실루엣으로
    return flat('blk', BLACK)


def glow(name, color, core=None):
    return flat('red', RED)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.2
