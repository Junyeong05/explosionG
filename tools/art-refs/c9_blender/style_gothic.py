"""c10 그림체 키트: 다크 고딕 (gothic) — 소환 갈래.

북극성: Darkest Dungeon II. 형태의 절반을 삼키는 검은 그늘 덩어리, 그늘 가장자리는 판화처럼 가늘어지는 해칭,
뼈 · 녹 · 쇠의 빠진 색에 불씨/핏빛 하나 (눈 · 심지), 굵은 먹 외곽선, 그늘 쪽 가장자리에 흐린 뼈빛 테.

- toon: 빛 -> 거친 그늘 경계 (노이즈) -> 짙은 먹 / 판화 해칭 띠 / 바탕 / 좁은 밝음. 색은 채도를 뺀다 (붉은 악센트만 남김).
- glow: 모든 빛나는 것은 불씨색 하나로 (눈 · 심지 · 불꽃).
- 빛: 왼쪽 위에서 비스듬히 (옆빛에 가까워 그늘이 넓다).
"""
import math, colorsys
import bpy
from mathutils import Vector
import rig
from rig import _nodes, _m, _mix, lin4, hex3

INK = '#0a0807'
DEEP = '#120e0c'
BONE = '#d9cba8'
RIM = '#c9b287'
EMBER = '#c9472a'
EMBER_CORE = '#f4b26a'

# 그늘 문턱 (빛 세기 lv 기준): T0 아래 먹, T0~T1 해칭 띠, T1~T2 바탕, T2 위 밝음
T0, T1, T2 = 0.24, 0.40, 0.72


def grade(c):
    """뼈 · 녹 · 쇠 팔레트로: 채도를 크게 빼고 따뜻하게. 짙은 붉은색(피 · 녹)은 조금 남김."""
    r, g, b = hex3(c) if isinstance(c, str) else c
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    red = (h < 0.04 or h > 0.93) and s > 0.45
    if red:
        s = min(s * 0.85, 0.72); v = v * 0.82
    else:
        s = s * 0.42
        d = ((0.08 - h + 0.5) % 1.0) - 0.5
        h = (h + max(-0.05, min(0.05, d))) % 1.0
        v = min(1.0, v * 0.98)
    return colorsys.hsv_to_rgb(h, s, v)


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None,
         raw=False, **_):
    if name in rig._MATS:
        return rig._MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    b = hex3(base) if raw else grade(base)
    deep = _lerp(hex3(DEEP), b, 0.12)
    li = _lerp(b, hex3(BONE), 0.58)
    if light and not raw:
        li = _lerp(li, grade(light), 0.4)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    # 거친 그늘 경계 (물체 좌표 노이즈로 경계를 흔듦: 붓으로 칠한 그늘 덩어리)
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7.0
    nz.inputs['Detail'].default_value = 3.0; nz.inputs['Roughness'].default_value = 0.6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    lv = _m(N, L, 'ADD', lv, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.22))
    col_b = N.new('ShaderNodeRGB'); col_b.outputs[0].default_value = lin4(b)
    col = col_b.outputs[0]
    # 밝음 (좁게)
    if not two_tone:
        k = _m(N, L, 'GREATER_THAN', lv, T2)
        col = _mix(N, L, k, col, li)
    # 판 이음 · 무늬 띠 (rig 와 같은 뜻)
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def lines(axes, spacing, width, off=0.0):
        mask = None
        for ax in axes:
            c = _m(N, L, 'ADD', sep.outputs['XYZ'.index(ax.upper())], off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spacing))
            kk = _m(N, L, 'LESS_THAN', f, width / spacing)
            mask = kk if mask is None else _m(N, L, 'MAXIMUM', mask, kk)
        return mask
    if panel:
        ax, sp, w = panel[:3]
        off = panel[3] if len(panel) > 3 else 0.0
        col = _mix(N, L, _m(N, L, 'MULTIPLY', lines(ax, sp, w * 1.3, off), 0.9), col, deep)
    if bands:
        ax, sp, w, bc = bands
        col = _mix(N, L, lines(ax, sp, w), col, tuple(grade(bc)))
    if grain > 0:
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 2.4; wv.inputs['Distortion'].default_value = 2.2
        L.new(tc.outputs['Object'], wv.inputs['Vector'])
        kk = _m(N, L, 'GREATER_THAN', wv.outputs['Fac'], 0.88)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', kk, grain * 0.8), col, deep)
    if grad:
        ax, lo, hi, gc, amt = grad
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', sep.outputs['XYZ'.index(ax.upper())], lo), hi - lo)
        f = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', f, amt * 0.8), col, deep)
    # 판화 해칭: 화면 사선, 그늘 쪽으로 갈수록 선이 굵어져 먹 덩어리로 이어짐
    sw = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sw.inputs[0])
    n_lines = 46.0
    u = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', sw.outputs[0], _m(N, L, 'MULTIPLY', sw.outputs[1], 0.62)), n_lines))
    thr = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', T1, lv), T1 - T0)
    thr = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', thr, 0.0), 1.0)
    thr = _m(N, L, 'POWER', thr, 0.8)
    hmask = _m(N, L, 'LESS_THAN', u, thr)
    # 털 · 천 (hatch 가 있던 재질) 은 바탕에도 가는 해칭 한 겹
    if hatch > 0 or hatch_base > 0:
        thr2 = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', lv, T2 - 0.06), 0.1)
        hmask = _m(N, L, 'MAXIMUM', hmask, _m(N, L, 'LESS_THAN', u, thr2))
    col = _mix(N, L, hmask, col, deep)
    # 그늘 쪽 가장자리 흐린 뼈빛 테 (어두운 판에서 떠 보이게)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    edge = _m(N, L, 'GREATER_THAN', lw.outputs['Facing'], 0.42)
    rim = _m(N, L, 'MULTIPLY', edge, _m(N, L, 'LESS_THAN', lv, T2))
    col = _mix(N, L, _m(N, L, 'MULTIPLY', rim, 0.85), col, _lerp(hex3(RIM), b, 0.25))
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.22
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        kk = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.6)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', kk, min(1.0, spec)), col, _lerp(li, hex3(BONE), 0.6))
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    rig._MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛나는 것은 모두 불씨색 하나 (눈 · 심지)."""
    return rig.glow_base(name, EMBER, EMBER_CORE if core else None)


finish_kw = {'outline': INK, 'outline_k': 0.04}

# 빛: 카메라 기준 왼쪽 위, 거의 옆에서 (그늘이 형태의 반)
L_SIDE = Vector((-0.85, 0.95, 0.55)).normalized()


def after_finish(cam):
    lo = bpy.data.objects.get('key')
    if lo is None:
        return
    R = cam.rotation_quaternion.to_matrix()
    Lw = R @ L_SIDE
    lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
