"""c11 그림체 키트 nouveau — 아르누보 (알폰스 무하 포스터 · 라리크 보석).

알아보는 점
- 채색 석판화: 칸마다 한 색, 차분한 어울림 (세이지 · 먼지 장미 · 황토 금 · 상아 · 청록) + 금속 금
- 선: 따뜻한 짙은 갈색, 굵기가 흐르듯 바뀜 (바깥 윤곽 · 그늘 쪽은 굵고, 안쪽 · 빛 쪽은 가늘게, 끝은 가늘어짐)
- 채찍 곡선 (whiplash): 머리카락 · 덩굴 · 더듬이가 S 자로 휘어 말림
- 판에서 떼어 주는 것 = 테두리가 아니라 무늬 후광 (금 테 · 모자이크 고리 · 점 · 덩굴), 그림이 후광 밖으로 비어져 나옴

Blender 는 칸마다 정확한 한 색 (빛 · 그늘 없음, 앤티에일리어싱 끔) 만 그린다.
색이 바뀌는 곳 = 갈색 선 자리. 선 · 석판 결 · 금속 금은 style_nouveau_post.py 가 그린다.
LINE 색은 손으로 그은 선 (머리카락 결 · 잎맥 · 눈썹), GOLD 색 칸은 금속 금이 된다.
모델은 samples_nouveau.py (정면 평면 그림, 카메라 (0°, 0°)).
"""
import bpy, colorsys
import rig
from rig import _nodes, lin4, hex3, _MATS

# 팔레트 (후처리가 이 hex 를 알아본다: LINE · GOLD · GOLD2)
LINE = '#38200f'
GOLD = '#c9a24a'
GOLD2 = '#a8843a'     # 어두운 금 (테 바깥 줄)
IVORY = '#efe3c8'
CREAM = '#e6d3a8'
SAGE = '#9fae8a'
SAGE_D = '#6f8466'
ROSE = '#d6a39a'
ROSE_D = '#a8655f'
TEAL = '#4f8a88'
TEAL_D = '#2f5d63'
TEAL_L = '#8fbcb1'
SKIN = '#f0d6be'
HAIR = '#a85a36'
HAIR_D = '#7d4128'
MAUVE = '#8e6a8c'
NIGHT = '#33475f'
NIGHT_D = '#24344a'
OPAL = '#d9e6dc'

PALETTE = [IVORY, SAGE, SAGE_D, ROSE, ROSE_D, TEAL, TEAL_D, HAIR, MAUVE, GOLD]

finish_kw = {'no_outline': True}


def flat(name, hx):
    """빛 · 그늘 없는 한 색 (결은 후처리)."""
    key = 'nv_' + name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def C(hx):
    """hex 하나 -> 그 색 평면 재질 (같은 hex 는 같은 재질)."""
    return flat(hx.lstrip('#'), hx)


def _nearest(base):
    r, g, b = hex3(base)
    return min(PALETTE, key=lambda p: sum((x - y) ** 2 for x, y in zip(hex3(p), (r, g, b))))


def toon(name, base, *a, **kw):
    # 샘플 밖 모델: 가장 가까운 팔레트 색 한 칸으로
    return C(_nearest(base))


def glow(name, color, core=None):
    return C(GOLD)


def after_finish(cam):
    sc = bpy.context.scene
    # 칸 색이 화소마다 정확히 같아야 후처리가 선 자리를 찾는다
    sc.eevee.taa_render_samples = 1
    sc.render.filter_size = 0.0
    sc.render.dither_intensity = 0.0
