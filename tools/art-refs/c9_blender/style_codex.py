"""c11 그림체 키트: 아즈텍 · 믹스텍 코덱스 (codex) — Codex Borgia / Zouche-Nuttall 풍.

알아보는 점
- 광물 안료 평면 색 (청록 · 진사 빨강 · 황토 노랑 · 마야 파랑 · 옥 초록 · 검정 · 석회 흰색), 명암 없음
- 모든 색 면에 같은 굵기의 검은 선 (코덱스 고유의 선, 바깥 스티커 테가 아님): 면마다 따로 둘러서
  겹친 곳에서는 위 면이 아래 선을 덮는다
- 모양은 각지고 말리는 양식: 계단 뇌문 · 불꽃 두루마리 · 깃털 · 기호 눈
- 판에서 떠 보이는 것은 테두리가 아니라 병풍처럼 접힌 사슴 가죽 책 조각 (style_codex_post)
모델은 samples_codex.py: 옆 윤곽을 평면으로 그려 카메라는 정옆 (0°, 0°).
"""
import bpy
from rig import _nodes, lin4, _MATS

# 안료 (Borgia 사본 사진에서 고른 값, 조금 눌러 둔 색)
C = {
    'black': '#1c1714',
    'white': '#f1e9d6',
    'red': '#bd3a26',      # 진사 / 코치닐
    'dred': '#8e2a22',
    'ochre': '#e2a632',    # 황토 노랑
    'turq': '#2f9e93',     # 청록
    'maya': '#4a8db8',     # 마야 파랑
    'jade': '#5c9a3e',     # 옥 초록
    'skin': '#c87a46',
    'brown': '#7a4a2a',
}


def flat(name, hx):
    """그림자 · 빛 없는 평면 색."""
    key = 'cx_' + name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def col(k):
    return flat(k, C[k])


def toon(name, base, *a, **kw):
    # 코덱스에는 명암이 없다: 다른 무기 모델이 들어와도 평면 색으로
    return flat('t_' + name, base)


def glow(name, color, core=None):
    return flat('g_' + name, color)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.2
