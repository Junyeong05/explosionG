"""c12 그림체 키트 stencil — 스텐실 그래피티 (잘라 낸 판에 스프레이, 거리 벽).

알아보는 점
- 사진을 문턱으로 끊어 오린 판 2~3 장: 검정 · 칠한 회색 · 흰색 세 단 덩어리 (그라데이션 없음)
  면 경계는 사진을 딴 듯 살짝 울퉁불퉁 (물체 좌표 노이즈로 문턱을 흔듦), 드리운 그림자도 검정 판
- 그림마다 형광 하나 (청록 · 독한 연두 · 자홍): set_spot() 으로 정하고 toon(spot=True) · glow 가 씀
  (12-05 유저: 검정 + 빨강 · 주황이 포스터 · 느와르와 비슷해 보임 → 빨강 계열 뺌)
- 바깥 테 없음. 판끼리 이은 다리 (bridge) · 가장자리 분사 번짐 · 흘러내린 방울 하나 · 콘크리트 벽은
  후처리 (style_stencil_post)
모델은 samples_stencil.py: 정옆에 가까운 납작한 시점 (스텐실은 사진을 딴 평면 그림).
"""
import bpy, math
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, lin4, _MATS

BLACK = '#121212'
GREY = '#6f6e6a'      # 칠한 회색 (벽 콘크리트보다 어둡고 차갑게)
WHITE = '#ecebe4'
SPOT = {'cyan': '#14d4ff', 'lime': '#b8ff14', 'magenta': '#ff1fc8'}
T1, T2 = 0.30, 0.62   # 검정 | 회색 | 흰색 문턱
L_ST = Vector((-0.72, 0.62, 0.32)).normalized()

_spot = ['cyan']
_light = [None]


def set_spot(key):
    """그림 하나의 형광 (samples 의 build 맨 앞에서 부름)."""
    _spot[0] = key
    _light[0] = None


def set_light(v):
    _light[0] = Vector(v).normalized()


def _val(hx):
    r, g, b = hex3(hx) if isinstance(hx, str) else hx
    return 0.3 * r + 0.59 * g + 0.11 * b


def _flat(key, hx):
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(hx)
    em.inputs[1].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def toon(name, base, *a, spot=False, bias=None, ao=True, wobble=0.09, wscale=3.0, t1=None, t2=None, **kw):
    """세 판 (검정 · 회색 · 흰색). 바탕색이 어두우면 문턱을 내려 검정 · 회색 쪽으로 (bias 로 직접).
    spot=True 면 두 판 (검정 · 형광)."""
    key = name + ('_' + _spot[0] if spot else '')
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    if not spot:
        b = (_val(base) - 0.5) * 0.7 if bias is None else bias
        lv = _m(N, L, 'ADD', lv, b)
    if wobble > 0:
        # 사진을 딴 경계: 문턱을 물체 좌표 노이즈로 흔듦
        tc = N.new('ShaderNodeTexCoord')
        nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = wscale
        nz.inputs['Detail'].default_value = 3.0
        nz.inputs['Roughness'].default_value = 0.6
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz.outputs['Fac'], 0.5), wobble * 2))
    if ao:
        aon = N.new('ShaderNodeAmbientOcclusion')
        aon.inputs['Distance'].default_value = 0.08
        aon.samples = 8
        k = _m(N, L, 'LESS_THAN', aon.outputs['AO'], 0.45)
        lv = _m(N, L, 'MULTIPLY', lv, _m(N, L, 'SUBTRACT', 1.0, k))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(BLACK)
    if spot:
        els[1].position = t1 if t1 is not None else 0.2; els[1].color = lin4(SPOT[_spot[0]])
    else:
        els[1].position = t1 if t1 is not None else T1; els[1].color = lin4(GREY)
        e = els.new(t2 if t2 is not None else T2); e.color = lin4(WHITE)
    L.new(lv, ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def glow(name, color=None, core=None):
    """빛 · 불 = 형광 판 그대로 (core 면 흰 판)."""
    if core:
        return _flat('st_white', WHITE)
    return _flat('st_spot_' + _spot[0], SPOT[_spot[0]])


def ink(name='ink'):
    return _flat('st_black', BLACK)


def paint(which):
    """판 하나 그대로: 'black' · 'grey' · 'white' · 'spot'."""
    if which == 'spot':
        return glow('spot')
    return _flat('st_' + which, {'black': BLACK, 'grey': GREY, 'white': WHITE}[which])


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ (_light[0] or L_ST)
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
    sc.render.filter_size = 0.7
    sc.eevee.taa_render_samples = 16
