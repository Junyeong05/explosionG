"""c12 그림체 키트: 중국 전지 (papercut) — 붉은 종이 한 장을 칼로 오린 것.

알아보는 점
- 붉은 종이 하나 (+ 금종이 조금): 명암 · 빛 없음, 평면 색
- 오린 구멍: 렌더에서는 키 색 (#0000ff) 으로 그리고 후처리가 구멍으로 바꿈 (style_papercut_post)
  -> 판 컷에서는 어두운 판이 그대로 비침 (진짜 오린 종이처럼)
- 무늬 말: 锯齿纹 (톱니 · 털) · 月牙纹 (초승달 · 비늘) · 云纹 (구름 소용돌이) · 团花 (둥근 꽃) · 이어진 선
- 띄우기: 카드 컷은 금박 뿌린 선지 (洒金宣) 위에 붙인 종이 + 아주 옅은 그림자 + 낙관 하나,
  판 컷은 종이 그 자체 (붉은 실루엣 + 아주 옅은 그림자)
모델은 samples_papercut.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
import bpy
import rig
from rig import _nodes, lin4, _MATS

RED = '#c0141c'      # 붉은 종이 (中国红)
GOLD = '#d6a316'     # 금종이 (파란 기가 거의 없게: 키 색과 섞이지 않도록)
HOLE = '#0000ff'     # 오린 구멍 (후처리에서 알파 0)


def flat(hx):
    key = 'pc_' + hx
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
    # 전지에는 명암이 없다: 어떤 재질도 붉은 종이로
    return flat(RED)


def glow(name, color, core=None):
    return flat(GOLD)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.2
