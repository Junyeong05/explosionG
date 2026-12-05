"""c12 그림체 키트: 페르시아 세밀화 (persian) — 사파비 · 티무르 필사본 그림 (베흐자드 · 레자 압바시 결).

알아보는 점
- 평평한 원근: 높은 지평선, 금박 하늘, 땅은 옅은 초록 위 꽃 덤불 · 해면 같은 바위 (라벤더 · 분홍)
- 아주 가는 윤곽 (먹 갈색 머리카락 선), 명암 없음
- 옷 · 깔개는 무늬 가득 (금 점 · 네 잎 꽃 · 마름모 그물): 재질 pat() 이 면 안에 무늬를 깐다
- 색: 청금석 파랑 · 금 · 터키석 · 주홍 · 흰, 그리고 분홍 · 라벤더 · 옅은 초록
- 카드 컷: 그림 칸은 색 줄 테 (자드발) 안, 무기가 테를 뚫고 나옴 · 바깥은 금가루 뿌린 물들인 종이 (style_persian_post)
- 판 컷: 금박 둘레 + 그 바깥 청금석 가는 빛살 (샴사 메달리온 가장자리의 '티그')
모델은 samples_persian.py: XZ 평면의 납작한 면 · 띠, 카메라 정옆 (0°, 0°).
"""
import bpy
from rig import _nodes, lin4, _MATS, _m, _mix

LAPIS = '#1d3a8a'     # 청금석
ULTRA = '#3156b0'     # 군청 (밝은 파랑)
TURQ = '#2fa39a'      # 터키석
GOLD = '#d2a845'      # 금 (장식)
SKY = '#c99d42'       # 금박 하늘
VERM = '#cf3f24'      # 주홍
CRIM = '#a8233a'      # 진홍
PINK = '#e8a7a0'      # 분홍
LAV = '#a99ac8'       # 라벤더 (바위)
WHITE = '#f4eddc'     # 연백
GREEN = '#4f8a4a'     # 잎 초록
SAGE = '#9fb57e'      # 땅 (옅은 초록)
DGREEN = '#2c5a3c'    # 짙은 초록 (사이프러스)
OCHRE = '#c98a36'     # 황토
BROWN = '#7a4a2c'
GREY = '#8a8e98'      # 코끼리 회색
SKIN = '#f0d2b4'
INK = '#2a1a12'       # 윤곽 (먹 갈색)


def flat(hx):
    """그림자 · 빛 없는 평면 안료."""
    key = 'pe_' + hx
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def pat(base, fg, kind='dots', cell=0.07, r=0.16, c2=None):
    """면 안에 까는 잔 무늬 (세상 좌표 XZ 에 고정된 반복):
    dots  = 엇갈린 점 · flower = 네 잎 꽃 (+ 가운데 c2) · diaper = 마름모 그물 + 가운데 점 · stripe = 빗금."""
    key = f'pp_{kind}_{base}_{fg}_{cell}_{r}_{c2}'
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    x, z = sep.outputs[0], sep.outputs[2]
    v = _m(N, L, 'MULTIPLY', z, 1.0 / cell)
    row = _m(N, L, 'FLOOR', v)
    odd = _m(N, L, 'FLOORED_MODULO', row, 2.0)
    u = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', x, 1.0 / cell), _m(N, L, 'MULTIPLY', odd, 0.5))
    fx = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', u), 0.5)
    fz = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', v), 0.5)
    ax, az = _m(N, L, 'ABSOLUTE', fx), _m(N, L, 'ABSOLUTE', fz)

    def dist(a, b, ox, oz):
        dx = _m(N, L, 'SUBTRACT', a, ox); dz = _m(N, L, 'SUBTRACT', b, oz)
        return _m(N, L, 'SQRT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', dx, dx), _m(N, L, 'MULTIPLY', dz, dz)))

    centre = None
    if kind == 'dots':
        mask = _m(N, L, 'LESS_THAN', dist(ax, az, 0.0, 0.0), r)
    elif kind == 'flower':
        pd = _m(N, L, 'MINIMUM', dist(ax, az, 0.2, 0.0), dist(ax, az, 0.0, 0.2))
        mask = _m(N, L, 'LESS_THAN', pd, r)
        centre = _m(N, L, 'LESS_THAN', dist(ax, az, 0.0, 0.0), r * 0.55)
    elif kind == 'diaper':
        dd = _m(N, L, 'ABSOLUTE', _m(N, L, 'SUBTRACT', _m(N, L, 'ADD', ax, az), 0.5))
        mask = _m(N, L, 'LESS_THAN', dd, r * 0.35)
        centre = _m(N, L, 'LESS_THAN', dist(ax, az, 0.0, 0.0), r * 0.75)
    else:  # stripe
        s = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', x, z), 1.0 / cell))
        mask = _m(N, L, 'LESS_THAN', s, r)
    rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = lin4(base)
    col = _mix(N, L, mask, rgb.outputs[0], fg)
    if centre is not None:
        col = _mix(N, L, centre, col, c2 or fg)
    em = N.new('ShaderNodeEmission'); L.new(col, em.inputs[0]); em.inputs[1].default_value = 1.0
    L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def mat(spec):
    """hex 문자열 -> 평면 안료, ('pat', base, fg, kind, cell, r, c2) 튜플 -> 무늬."""
    if isinstance(spec, str):
        return flat(spec)
    return pat(*spec[1:])


def toon(name, base, *a, **kw):
    # 세밀화에는 명암이 없다: 받은 바탕색을 그대로 평면 안료로
    return flat(base if isinstance(base, str) else GOLD)


def glow(name, color, core=None):
    return flat(GOLD)


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 0.9      # 머리카락 선이 뭉개지지 않게
    sc.eevee.taa_render_samples = 32
