"""c11 그림체 키트 noir — 하드 섀도 코믹 (Mignola 헬보이 · Hades 캐릭터 그림 · Sin City 별색).

알아보는 점
- 형태의 반을 먹는 통짜 검은 그늘: 해 하나를 옆에서 세게 (그림자 켬, 해 각도 0) -> 그늘 · 드리운 그림자가
  그라데이션 없이 그래픽 덩어리로 끊김
- 빛 받는 색은 두 단 (바탕 · 밝음) + 검정. 색은 눌러 둔 탁한 색
- 그림마다 별색 하나 (피빨강 · 유황노랑 · 유령청록): set_spot() 로 정하고 glow / toon(spot=True) 가 씀
- 안쪽 선은 거의 없음 (검은 덩어리가 형태를 그림). 바깥 테 없음
- 판(#1a1d25)에서 떠 보이는 법은 후처리(style_noir_post): 빛 쪽 가장자리에 가는 밝은 테,
  검은 쪽 가장자리에는 별색 되비침 (Hades 식 역광) — 고른 외곽선이 아니라 빛 방향에 따라 갈림
모델은 samples_noir.py: 각지게 단순화 (hull · prism, smooth 끔).
"""
import bpy, math
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, lin4, _MATS, _hsv_shift

BLACK = '#0a090c'
# 해: 카메라 기준 왼쪽 위, 앞에서는 조금만 -> 형태의 오른쪽 반이 검정
L_NOIR = Vector((-0.8, 0.52, 0.3)).normalized()
T_DARK, T_LIT = 0.42, 0.8          # 검정 | 바탕 | 밝음 문턱

SPOT = {'red': ('#b3121b', '#e8352a'), 'sulphur': ('#d9a412', '#ffe04a'), 'teal': ('#1a9e98', '#5ff0de')}
_spot = ['red']


def set_spot(key):
    """그림 하나의 별색 (samples 의 build 맨 앞에서 부름). 후처리 역광 색도 이것."""
    _spot[0] = key
    _light[0] = None
    SOFT.clear()


_light = [None]
SOFT = set()


def set_light(v):
    """이 그림만 해 방향 (카메라 공간 x 오른쪽 · y 위 · z 보는 사람 쪽)."""
    _light[0] = Vector(v).normalized()


def _lit_of(b):
    return _hsv_shift(b, 0.12, 0.03, 0.82, 1.22, 0.07)


CUT = 0.40          # 그린 그늘: 물체마다 오른쪽 아래를 비스듬한 면으로 잘라 검정 (Mignola 식 설계된 그늘)
CUT_TILT = 0.32     # 자르는 면의 기울기 (0 = 수평, 클수록 오른쪽이 더 많이 먹힘)


def toon(name, base, *a, light=None, spot=False, dark=None, lit=None, ao=True, soft=False, cut=None, **kw):
    """그늘 = 검정, 빛 = 두 단. spot=True 면 별색 두 단. dark/lit: 이 재질만 문턱 바꿈.
    cut: 물체 범위(Generated) 안에서 오른쪽 아래를 검게 자르는 문턱 (0 이면 끔, None 이면 CUT)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    if spot:
        b, li = (hex3(c) for c in SPOT[_spot[0]])
    else:
        b = hex3(base)
        li = hex3(light) if light else _lit_of(b)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    if ao:
        # 맞닿은 틈은 검정으로 (먹이 고이는 곳)
        aon = N.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.10
        aon.samples = 8
        k = _m(N, L, 'LESS_THAN', aon.outputs['AO'], 0.5)
        lv = _m(N, L, 'MULTIPLY', lv, _m(N, L, 'SUBTRACT', 1.0, k))
    c = CUT if cut is None else cut
    if c > 0:
        tc = N.new('ShaderNodeTexCoord')
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
        score = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', sp.outputs[2], 1 - CUT_TILT),
                   _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, sp.outputs[0]), CUT_TILT))
        lv = _m(N, L, 'MULTIPLY', lv, _m(N, L, 'GREATER_THAN', score, c))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(BLACK)
    els[1].position = dark if dark is not None else T_DARK; els[1].color = lin4(b)
    e = els.new(lit if lit is not None else T_LIT); e.color = lin4(li)
    L.new(lv, ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    if soft:
        SOFT.add(name)
    _MATS[name] = m
    return m


def glow(name, color=None, core=None):
    """빛나는 것 = 별색 그대로 (그늘 없음). core=True/색 이면 밝은 별색."""
    key = name + '_' + _spot[0]
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = lin4(SPOT[_spot[0]][1 if core else 0])
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def ink(name='ink'):
    """그늘과 같은 통짜 검정 (입 속 · 총구 · 틈)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(BLACK)
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


finish_kw = {'no_outline': True}


def after_build(objs):
    # 각진 면: 전부 평평한 음영
    # 각진 면 (기계) / 매끈 음영 (몸: 실루엣은 각지고 그늘 경계는 한 줄로 이어짐)
    for o in objs:
        mats = [m_.name for m_ in o.data.materials if m_]
        sm = bool(mats) and mats[0] in SOFT
        for p in o.data.polygons:
            p.use_smooth = sm
        if sm:
            # 생물: 둥글게 (각진 로우폴리가 아니라 매끈한 몸 위에 설계한 검은 덩어리)
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = 2; md.render_levels = 2


def after_finish(cam):
    sc = bpy.context.scene
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ (_light[0] or L_NOIR)
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    for ld in bpy.data.lights:
        ld.use_shadow = True
        ld.angle = 0.0
    try:
        sc.eevee.use_shadows = True
        sc.eevee.shadow_ray_count = 1
        sc.eevee.shadow_step_count = 6
    except Exception:
        pass
    sc.render.use_freestyle = False
    sc.render.filter_size = 0.8
    sc.eevee.taa_render_samples = 16
