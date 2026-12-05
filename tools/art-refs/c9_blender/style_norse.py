"""c12 그림체 키트: 노르드 목각 (norse) — 우르네스 · 링에리케 · 맘멘 결 바이킹 나무 조각.

알아보는 점
- 판자에서 파낸 돋을새김: 옆모습 짐승이 판 위로 솟고, 모서리는 끌로 비스듬히 깎은 면 (모따기)
- 나뭇결 (가로 물결 줄) + 끌 · 자귀 자국 (작은 오목 비늘 면, 빛에 따라 얼룩)
- 얽힘 띠 (끝이 가늘어지는 리본이 몸을 감고 넘나듦) · 관절의 소용돌이 · 아몬드 눈
- 칠은 붉은 오커 · 검정 · 흰 납 조금, 오래돼 닳음 (튀어나온 모서리 · 얼룩진 곳은 나무가 드러남)
- 쇠 (철퇴): 바랜 무쇠 + 녹 + 은 상감 매듭
- 어두운 판과 떨어뜨리는 것은 공통 테두리가 아니라 나무 조각 둘레 (style_norse_post 판 컷)
모델은 samples_norse.py: XZ 평면 윤곽을 앞(-Y)으로 밀어 낸 돋을새김, 카메라 정옆 (0°, 0°).

재질은 빛을 받되 (해 하나 + 그림자) 결과를 손으로 고른 색 위에 곱한다:
  색 = 바탕 (나무 / 칠 / 쇠) x (어둠 바닥 + 확산 빛) x 틈 그늘 (AO) + 쇠 반짝
"""
import math
import bpy
import rig
from rig import _nodes, lin4, hex3, _MATS

# 나무 · 칠 · 쇠 (오래된 바랜 색)
WOOD = '#8c5e36'     # 참나무 (판 · 몸)
WOOD_D = '#61402a'   # 그늘진 판 (배경 판자)
WOOD_L = '#b48352'   # 새로 깎은 결
RED = '#9a2f1d'      # 붉은 오커 칠
BLACK = '#211915'    # 숯 검정 칠
WHITE = '#d8cbaa'    # 흰 납 칠 (누렇게 바램)
YEL = '#b8862e'      # 노란 오커 (조금)
IRON = '#46423e'     # 바랜 무쇠 (12-05: 회청 -> 따뜻한 먹쇠)
RUST = '#6e3b1f'     # 녹
SILVER = '#cfc8b4'   # 은 상감

AMB = 0.26           # 빛 안 드는 곳 밝기 바닥 (검게 죽지 않게)
GAIN = 1.30          # 확산 빛 세기 (비스듬한 빛이라 앞면은 ~0.5)
L_KEY = (-0.66, 0.66, 0.42)   # 카메라 공간 빛 (rig 보다 비스듬히: 돋을새김 · 끌 면이 서게)


def _tex_pos(N, L, scale):
    """세계 좌표 x scale (나뭇결 · 끌 자국 크기를 무기마다 같게)."""
    g = N.new('ShaderNodeNewGeometry')
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'
    L.new(g.outputs['Position'], vm.inputs[0]); vm.inputs['Scale'].default_value = scale
    return vm.outputs[0]


def _math(N, L, op, a, b=None, clamp=False):
    n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def _mixc(N, L, fac, a, b, blend='MIX'):
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend
    for sock, v in ((mx.inputs['Factor'], fac), (mx.inputs[6], a), (mx.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, str):
            sock.default_value = lin4(v)
        elif isinstance(v, tuple):
            sock.default_value = v
        else:
            L.new(v, sock)
    return mx.outputs[2]


def _ramp(N, L, src, stops):
    r = N.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    for i, (p, v) in enumerate(stops):
        e = el[i] if i < 2 else el.new(p)
        e.position = p
        e.color = (v, v, v, 1) if isinstance(v, (int, float)) else lin4(v)
    L.new(src, r.inputs[0])
    return r.outputs[0]


def nmat(key, tone=WOOD, paint=None, cover=0.88, metal=False, chisel=1.0, grain=1.0, edge_wear=1.0):
    """나무 (paint 없으면) · 칠한 나무 · 쇠 (metal) 재질.
    cover : 칠이 남은 비율 (0..1, 클수록 덜 닳음)
    chisel: 끌 자국 세기, grain: 나뭇결 세기
    """
    name = 'no_' + key
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links

    P = _tex_pos(N, L, 1.0)
    # ---- 나뭇결: 가로로 흐르는 물결 줄 (가는 어두운 줄 + 큰 얼룩)
    # 결: 결 방향 (X) 으로 길게 늘인 노이즈의 등고선 (나이테를 비스듬히 켠 판의 흐르는 줄)
    gs = N.new('ShaderNodeVectorMath'); gs.operation = 'MULTIPLY'
    L.new(P, gs.inputs[0]); gs.inputs[1].default_value = (0.32, 2.0, 7.5)
    gn = N.new('ShaderNodeTexNoise'); L.new(gs.outputs[0], gn.inputs['Vector'])
    gn.inputs['Scale'].default_value = 1.6; gn.inputs['Detail'].default_value = 6.0
    gn.inputs['Roughness'].default_value = 0.5
    rings = _math(N, L, 'FRACT', _math(N, L, 'MULTIPLY', gn.outputs['Fac'], 16.0))
    gline = _ramp(N, L, rings, [(0.0, 1 - 0.46 * grain), (0.10, 1 - 0.10 * grain), (0.75, 1.03), (1.0, 1 - 0.06 * grain)])
    class _W:   # 범프에 넘길 결 값
        outputs = {'Fac': rings}
    wv = _W
    big = N.new('ShaderNodeTexNoise'); L.new(P, big.inputs['Vector'])
    big.inputs['Scale'].default_value = 1.6; big.inputs['Detail'].default_value = 3.0
    blot = _ramp(N, L, big.outputs['Fac'], [(0.3, 0.84), (0.7, 1.10)])
    wood = _mixc(N, L, 1.0, tone, gline, 'MULTIPLY')
    wood = _mixc(N, L, 1.0, wood, blot, 'MULTIPLY')

    if metal:
        # 녹 얼룩 + 거친 무쇠
        rn = N.new('ShaderNodeTexNoise'); L.new(P, rn.inputs['Vector'])
        rn.inputs['Scale'].default_value = 5.0; rn.inputs['Detail'].default_value = 8.0
        rn.inputs['Roughness'].default_value = 0.65
        # 12-05 고침: 예전엔 녹 (갈색) 을 회청 쇠에 반쯤 섞어 (기울기 5) 넓은 분홍 보랏빛 얼룩이 되고,
        # 쇠 면은 결이 거의 없어 (낟알 0.80~1.08 · 범프 0.08) '텍스처 빠진 빈 면' 으로 보였다.
        # -> 녹은 끊긴 덩어리 (기울기 14, 따뜻한 녹), 쇠는 두드린 오목 자국 · 짙은 얼룩 · 닳아 밝은 날
        rmask = _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', rn.outputs['Fac'], 0.56), 14.0, clamp=True)
        sp = N.new('ShaderNodeTexNoise'); L.new(P, sp.inputs['Vector'])
        sp.inputs['Scale'].default_value = 18.0; sp.inputs['Detail'].default_value = 4.0
        pit = _ramp(N, L, sp.outputs['Fac'], [(0.30, 0.60), (0.70, 1.18)])
        base = _mixc(N, L, 1.0, tone, pit, 'MULTIPLY')
        lwm = N.new('ShaderNodeLayerWeight'); lwm.inputs['Blend'].default_value = 0.35
        rim = _ramp(N, L, lwm.outputs['Facing'], [(0.0, 1.15), (0.5, 1.0), (1.0, 0.60)])
        base = _mixc(N, L, 1.0, base, rim, 'MULTIPLY')
        base = _mixc(N, L, rmask, base, '#7c4320')
    elif paint:
        # 칠: 얼룩 노이즈로 닳고, 모서리 (비스듬한 면) 는 더 닳음
        ps = N.new('ShaderNodeVectorMath'); ps.operation = 'MULTIPLY'
        L.new(P, ps.inputs[0]); ps.inputs[1].default_value = (0.5, 1.0, 1.8)   # 결 따라 길쭉하게 벗겨짐
        pn = N.new('ShaderNodeTexNoise'); L.new(ps.outputs[0], pn.inputs['Vector'])
        pn.inputs['Scale'].default_value = 11.0; pn.inputs['Detail'].default_value = 10.0
        pn.inputs['Roughness'].default_value = 0.62
        thr = 0.70 - 0.40 * cover
        pm = _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', pn.outputs['Fac'], thr), 18.0, clamp=True)
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        ew = _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', lw.outputs['Facing'], 0.22), 4.0 * edge_wear, clamp=True)
        pm = _math(N, L, 'MULTIPLY', pm, _math(N, L, 'SUBTRACT', 1.0, ew), clamp=True)
        # 칠 속에 결이 살짝 비침
        pc = _mixc(N, L, 1.0, paint, _mixc(N, L, 0.55, gline, (1, 1, 1, 1)), 'MULTIPLY')
        base = _mixc(N, L, pm, wood, pc)
    else:
        base = wood

    # ---- 끌 · 자귀 자국 (보로노이 오목 면) + 결 조금 -> 범프
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.distance = 'EUCLIDEAN'
    vs = N.new('ShaderNodeVectorMath'); vs.operation = 'MULTIPLY'
    # 나무는 결 방향 (X) 으로 길쭉한 끌 자국, 쇠는 둥근 망치 자국
    L.new(P, vs.inputs[0]); vs.inputs[1].default_value = (9.0, 9.0, 9.0) if metal else (3.2, 9.0, 8.0)
    L.new(vs.outputs[0], vo.inputs['Vector'])
    vo.inputs['Randomness'].default_value = 0.9
    h = _math(N, L, 'POWER', vo.outputs['Distance'], 0.7)
    if not metal:
        h = _math(N, L, 'ADD', h, _math(N, L, 'MULTIPLY', wv.outputs['Fac'], 0.06 * grain))
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = (0.30 if metal else 0.24) * chisel
    bump.inputs['Distance'].default_value = 0.03
    L.new(h, bump.inputs['Height'])

    # ---- 빛: 흰 확산 (그림자 포함) -> 밝기 -> 바닥 올림 · 살짝 계단
    df = N.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (1, 1, 1, 1)
    L.new(bump.outputs['Normal'], df.inputs['Normal'])
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(df.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs['Color'], bw.inputs[0])
    v = bw.outputs[0]
    step = _math(N, L, 'DIVIDE', _math(N, L, 'FLOOR', _math(N, L, 'MULTIPLY', v, 5.0)), 5.0)
    v = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', v, 0.7), _math(N, L, 'MULTIPLY', step, 0.3))
    lit = _math(N, L, 'ADD', AMB, _math(N, L, 'MULTIPLY', v, GAIN))
    # 틈 그늘 (파낸 골 · 몸과 판 사이)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.09
    ao.samples = 8
    L.new(bump.outputs['Normal'], ao.inputs['Normal'])
    aof = _math(N, L, 'ADD', 0.45, _math(N, L, 'MULTIPLY', ao.outputs['AO'], 0.55))
    lit = _math(N, L, 'MULTIPLY', lit, aof)
    col = _mixc(N, L, 1.0, base, (1, 1, 1, 1), 'MULTIPLY')
    lv = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(lit, lv.inputs[i])
    col = _mixc(N, L, 1.0, col, lv.outputs[0], 'MULTIPLY')
    if metal:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.45
        gl.inputs['Color'].default_value = (1, 1, 1, 1)
        L.new(bump.outputs['Normal'], gl.inputs['Normal'])
        g2 = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], g2.inputs[0])
        gb = N.new('ShaderNodeRGBToBW'); L.new(g2.outputs['Color'], gb.inputs[0])
        gv = _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', gb.outputs[0], 0.45), 0.18, clamp=True)
        gv = _math(N, L, 'MULTIPLY', gv, _math(N, L, 'SUBTRACT', 1.0, rmask))
        gc = N.new('ShaderNodeCombineColor')
        for i in range(3):
            L.new(gv, gc.inputs[i])
        col = _mixc(N, L, 1.0, col, gc.outputs[0], 'ADD')
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    L.new(col, em.inputs['Color'])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def wood(key='wood', tone=WOOD, **kw):
    return nmat(key, tone=tone, **kw)


def paint(color, cover=0.88, tone=WOOD, **kw):
    return nmat('p_' + color + '_%d' % int(cover * 100), tone=tone, paint=color, cover=cover, **kw)


def iron(key='iron', tone=IRON, **kw):
    return nmat(key, tone=tone, metal=True, **kw)


# ---- rig.STYLE 갈고리: c9 모델을 이 키트로 구울 때 (툰 색 -> 가까운 나무 · 칠)
_PAL = {WOOD: None, RED: RED, BLACK: BLACK, WHITE: WHITE, YEL: YEL}


def _near(hx):
    c = hex3(hx)
    best, bd = WOOD, 9
    for k in _PAL:
        d = sum((a - b) ** 2 for a, b in zip(c, hex3(k)))
        if d < bd:
            best, bd = k, d
    return best


def toon(name, base, *a, **kw):
    b = base if isinstance(base, str) else WOOD
    k = _near(b)
    if kw.get('spec', 0) > 0.3:
        return iron()
    if _PAL[k] is None:
        return wood()
    return paint(_PAL[k])


def glow(name, color, core=None):
    return paint(RED, cover=0.8)


finish_kw = {'no_outline': True}


def after_build(objs):
    # 파내는 칼 (불리언 자르개) 은 렌더에서 숨김
    for o in objs:
        if o.get('cutter'):
            o.hide_render = True


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 1.2
    sc.eevee.taa_render_samples = 48
    for attr, v in (('use_shadows', True), ('shadow_ray_count', 2), ('shadow_step_count', 8)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, v)
    lo = bpy.data.objects.get('key')
    if lo:
        from mathutils import Vector
        R = cam.rotation_quaternion.to_matrix()
        Lw = R @ Vector(L_KEY).normalized()
        lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
        lo.data.use_shadow = True
        lo.data.angle = math.radians(3.0)
