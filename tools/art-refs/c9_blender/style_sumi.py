"""c11 그림체 키트 sumi — 수묵화 (먹 · 화선지 · 붉은 낙관).

Blender 는 색을 칠하지 않고 '먹 정보' 만 낸다 (방출 RGB = 자료):
  R = 먹 농도 (재질 농도 + 빛 받는 쪽 옅게 · 그늘 진하게 + 틈(AO) 진하게 + 무늬)
  G = 붓결 잡음 (붓 가는 방향으로 길게 늘인 잡음: 마른 붓 · 비백 자리)
  B = 비스듬한 정도 (윤곽 쪽 1: 붓 끝 · 마른 테)
그림은 style_sumi_post.py 가 만든다: 농담 몇 단 · 번짐 · 비백 · 찢은 화선지 조각 · 낙관.
무기마다 후처리 설정은 CFG (dict) → PNG 메타데이터 'Note' 로 넘긴다.
"""
import bpy, math, json, colorsys
import rig
from rig import _nodes, _m, _MATS, hex3

CFG = {}

# 원래 외곽선(뒤집은 껍질)은 끈다: 수묵은 선이 아니라 먹의 농담으로 형태를 만든다
finish_kw = {'no_outline': True}


def ink(name, dens, shade=0.3, streak='x', along=1.6, across=34.0, ao=0.3, flat=False, scales=None,
        dry=1.4, wet=None, load=None, grad=None):
    """먹 재질.
    dens  : 바탕 먹 농도 0(종이) .. 1(진먹)
    shade : 빛 받는 쪽 / 그늘 차이 (작게: 그림은 평면)
    streak: 붓결 방향 'x'|'y'|'z' (물체 좌표) · 'uv' (sweep 관: u = 길이, v = 둘레)
    along / across: 붓결 잡음 배율 (붓 방향 / 가로)
    dry   : 붓결 세기 (클수록 비백이 많음)
    load  : (fade, dryup) 획을 따라 먹이 마름: 시작은 진하고 끝은 옅고 비백 많게.
            uv 관은 UVn (0..1), 아니면 (fade, dryup, 축, 시작, 끝)
    grad  : (축, 시작, 끝, 더할 농도) 물체 좌표를 따라 농도 더함 (늑대 등 진하게 · 배 옅게)
    scales: (간격, 둘레 위치, 폭, 세기) 배 쪽 비늘 (uv 관에서만)
    """
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    obc = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], obc.inputs[0])
    def axis01(ax, lo, hi):
        f = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', obc.outputs['xyz'.index(ax)], lo), hi - lo)
        return _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0)
    # --- 빛 (램버트)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    if flat:
        D = _m(N, L, 'ADD', 0.0, dens)
    else:
        D = _m(N, L, 'ADD', dens, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 0.55, lv), shade))
    if grad:
        ax, lo, hi, amt = grad
        D = _m(N, L, 'ADD', D, _m(N, L, 'MULTIPLY', axis01(ax, lo, hi), amt))
    # --- 틈 (AO): 겹친 곳 · 오목한 곳에 먹이 고임
    if ao > 0 and not flat:
        aon = N.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 0.2
        D = _m(N, L, 'ADD', D, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, aon.outputs['AO']), ao))
    # --- 붓결 좌표
    if streak == 'uv':
        uv = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], uv.inputs[0])
        cu, cv = uv.outputs[0], uv.outputs[1]
        vec = N.new('ShaderNodeCombineXYZ')
        L.new(_m(N, L, 'MULTIPLY', cu, along), vec.inputs[0])
        L.new(_m(N, L, 'MULTIPLY', cv, across * 0.6), vec.inputs[1])
    else:
        vec = N.new('ShaderNodeCombineXYZ')
        for i, ax in enumerate('xyz'):
            k = along if ax == streak else across
            L.new(_m(N, L, 'MULTIPLY', obc.outputs[i], k), vec.inputs[i])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 2.0; nz.inputs['Roughness'].default_value = 0.55
    L.new(vec.outputs[0], nz.inputs['Vector'])
    G = nz.outputs['Fac']
    gk = dry
    # --- 획을 따라 마름
    if load:
        fade, dryup = load[:2]
        if len(load) > 2:
            tl = axis01(*load[2:5])
        else:
            un = N.new('ShaderNodeUVMap'); un.uv_map = 'UVn'
            sn = N.new('ShaderNodeSeparateXYZ'); L.new(un.outputs[0], sn.inputs[0])
            tl = sn.outputs[0]
        D = _m(N, L, 'MULTIPLY', D, _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'MULTIPLY', tl, fade)))
        gk = _m(N, L, 'ADD', dry, _m(N, L, 'MULTIPLY', tl, dryup))
    G = _m(N, L, 'ADD', 0.5, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', G, 0.5), gk))
    # --- 배 비늘 (uv 관): 초승달 호를 종이색으로 뺌 (두 줄 엇갈림)
    if scales and streak == 'uv':
        sp, v0, bw_, amt = scales
        vv = _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', cv, v0), bw_)
        row = _m(N, L, 'LESS_THAN', vv, 0.0)
        cell = _m(N, L, 'FRACT', _m(N, L, 'ADD', _m(N, L, 'DIVIDE', cu, sp), _m(N, L, 'MULTIPLY', row, 0.5)))
        vr = _m(N, L, 'SUBTRACT', _m(N, L, 'MULTIPLY', _m(N, L, 'ABSOLUTE', vv), 2.0), 1.0)
        arc = _m(N, L, 'ADD', 0.3, _m(N, L, 'MULTIPLY', _m(N, L, 'MULTIPLY', vr, vr), 0.35))
        dist = _m(N, L, 'ABSOLUTE', _m(N, L, 'SUBTRACT', cell, arc))
        inb = _m(N, L, 'LESS_THAN', _m(N, L, 'ABSOLUTE', vr), 0.9)
        mk = _m(N, L, 'MULTIPLY', _m(N, L, 'LESS_THAN', dist, 0.1), inb)
        D = _m(N, L, 'SUBTRACT', D, _m(N, L, 'MULTIPLY', mk, amt))
    D = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', D, 0.0), 1.0)
    # --- 비스듬함 (윤곽)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    E = lw.outputs['Facing']
    if wet is not None:   # 젖은 붓: 윤곽 마른 테를 덜
        E = _m(N, L, 'MULTIPLY', E, wet)
    cc = N.new('ShaderNodeCombineColor')
    L.new(D, cc.inputs[0]); L.new(G, cc.inputs[1]); L.new(E, cc.inputs[2])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def toon(name, base, *a, **kw):
    """다른 키트의 모델이 불러도 먹으로: 바탕색 밝기 → 먹 농도."""
    r, g, b = hex3(base)
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    return ink('k_' + name, max(0.08, min(0.95, 1.05 - lum * 1.1)))


def glow(name, color, core=None):
    # 빛나는 것 = 비워 둔 종이 (먹을 안 댄 자리)
    return ink('g_' + name, 0.0, flat=True)


def after_finish(cam):
    sc = bpy.context.scene
    # 후처리 설정을 PNG 메타데이터로 (그림 위에 찍지는 않음)
    sc.render.use_stamp = False
    for k in ('date', 'time', 'render_time', 'frame', 'frame_range', 'memory', 'hostname', 'camera', 'lens',
              'scene', 'marker', 'filename', 'sequencer_strip', 'note'):
        try:
            setattr(sc.render, 'use_stamp_' + k, False)
        except Exception:
            pass
    sc.render.use_stamp_note = True
    sc.render.stamp_note_text = json.dumps(CFG)
    sc.eevee.taa_render_samples = 32
