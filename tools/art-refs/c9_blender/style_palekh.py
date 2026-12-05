"""c12 그림체 키트: 러시아 팔레흐 칠기 세밀화 (palekh).

알아보는 점
- 검은 옻칠 바탕 위 템페라: 덩어리마다 어두운 밑칠 -> 밝은 겹칠 -> 흰 빛 (층층이 '플라브' 겹칠)
- 머리카락처럼 가는 금선 ('아시스트'): 갈기 · 옷 주름 · 눈송이 · 테두리 무늬
- 길쭉하고 우아한 인물 · 말 (작은 머리, 가는 다리), 보석 물감 (진홍 · 청록 · 군청 · 흰 눈)
- 어두운 판과 떨어뜨리는 것은 스티커 테가 아니라 옻칠 판 (카드 컷: 금 테 두 줄 + 모서리 덩굴 무늬 + 칠 광택)
  판 컷은 옻칠 바탕을 빼고 실루엣 둘레 금선 한 줄 (style_palekh_post)
모델은 samples_palekh.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
import bpy
import rig
from rig import _nodes, lin4, _MATS

# 물감 (템페라: 보석빛, 옻칠 검정 위에서 빛나게)
LAQ = '#0d0a09'      # 옻칠 검정
GOLD = '#d6a84c'     # 금 (선)
GOLD_L = '#f2d27e'   # 밝은 금
RED = '#b3202b'      # 진홍
RED_D = '#6a1018'
CIN = '#d4552f'      # 주홍 (진사)
TEAL = '#1d8079'     # 청록
TEAL_D = '#0d4a48'
TEAL_L = '#4fb6a8'
BLUE = '#2353a3'     # 군청
BLUE_D = '#132f66'
BLUE_L = '#5a8fd0'
SNOW = '#f3f0e6'     # 흰 눈
ICE = '#bfe0e6'      # 얼음빛
ICE_D = '#6f9fb6'
OCHRE = '#c78a2c'
SKIN = '#f0d6c2'
SKIN_D = '#c4917a'
HAIR = '#2a1912'


def flat(hx):
    """그림자 · 빛 없는 평면 물감 (빛깔 그대로; 명암은 모델의 겹칠로)."""
    key = 'pk_' + hx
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
    # 세밀화에는 빛 계산 명암이 없다: 받은 바탕색을 그대로 평면 물감으로
    return flat(base if isinstance(base, str) else ICE)


def glow(name, color, core=None):
    return flat(GOLD_L)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.1
