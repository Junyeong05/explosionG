"""c11 그림체 키트 `oil` — 서양 판타지 유화 (D&D · MtG 카드 그림, Elmore / Lockwood 결).

- 외곽선 없음: 모양은 빛으로만. 따뜻한 해(왼쪽 위 앞) + 차가운 반사광(오른쪽 아래) + 강한 역광 테(오른쪽 위)
- 셀 단 없음: Eevee 실제 빛 + 부드러운 그림자, 재질은 거친 Principled (PBR 텍스처 없음)
- 물감 얼룩: 물체 좌표 노이즈로 명도 · 색을 조금씩 흔듦 (칠한 덩어리)
- 결: 비늘(dragon) · 나뭇결(wood) · 털 줄(fur) — 아주 옅게, 붓 자국은 후처리(style_oil_post)
- 역광 테 · 반사광은 카메라 공간 법선으로 셰이더 안에서 (어두운 판에서 떠 보이게, 스티커 테 대신)
"""
import math
import bpy
import rig
from rig import lin4, hex3, _nodes, _m, _mix, _MATS
from mathutils import Vector

finish_kw = {'no_outline': True}

RIM_DIR = (0.75, 0.66)      # 카메라 공간 역광 쪽 (오른쪽 위)
BOUNCE_DIR = (0.35, -0.94)  # 반사광 쪽 (아래, 조금 오른쪽)
RIM_COL = (1.0, 0.86, 0.62)     # 따뜻한 역광 (석양)
BOUNCE_COL = (0.36, 0.48, 0.62)  # 차가운 하늘 반사


def _sep(N, L, sock):
    s = N.new('ShaderNodeSeparateXYZ'); L.new(sock, s.inputs[0])
    return s.outputs


def _cam_normal(N, L):
    geo = N.new('ShaderNodeNewGeometry')
    vt = N.new('ShaderNodeVectorTransform')
    vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'
    L.new(geo.outputs['Normal'], vt.inputs[0])
    return _sep(N, L, vt.outputs[0])


def _smooth(N, L, x, lo, hi):
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    L.new(x, mr.inputs['Value'])
    return mr.outputs[0]


def _noise(N, L, scale, detail=3.0, rough=0.55, seed=0.0, stretch=(1, 1, 1)):
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (seed * 1.3, seed * 2.1, seed * 0.7)
    mp.inputs['Scale'].default_value = stretch
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = rough
    L.new(mp.outputs[0], nz.inputs['Vector'])
    return nz.outputs['Fac'], mp.outputs[0]


def _shift(rgb, h_to, amt, s_mul, v_mul, v_add=0.0):
    return rig._hsv_shift(rgb, h_to, amt, s_mul, v_mul, v_add)


def toon(name, base, shadow=None, light=None, spec=0.0, rough=None, var=0.16, pat=None, pat_k=0.5,
         pat_scale=None, belly=None, rim=1.0, sheen=0.0, **kw):
    var = var * 0.6
    """유화 재질.
    spec : 금속 · 비늘 반짝 (0..1) — 높을수록 매끈하고 하이라이트가 또렷
    pat  : 'scales' (비늘 칸) · 'wood' (나뭇결) · 'fur' (털 줄) · 'engrave' (새김 무늬) · None
    belly: (축, 값, 색) 축 좌표가 값보다 작은 쪽을 색으로 (배 비늘 · 날개 안쪽)
    light: 밝은 쪽 색 (얼룩 색으로 섞음)
    """
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    b = hex3(base)
    seed = (sum(map(ord, name)) % 13) * 0.37
    warm = _shift(b, 0.08, 0.05, 1.05, 1.12, 0.02)
    cool = _shift(b, 0.62, 0.06, 0.85, 0.82)
    if light:
        lc = hex3(light)
        warm = tuple(warm[i] * 0.5 + lc[i] * 0.5 for i in range(3))
    # 물감 얼룩: 큰 덩어리 노이즈로 따뜻한/차가운 바탕 사이
    n1, vec = _noise(N, L, 2.2, detail=2.0, seed=seed)
    n2, _ = _noise(N, L, 7.0, detail=1.0, seed=seed + 3.1)
    f = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', n1, 0.5), 2.2 * var / 0.16 * 0.5), 0.5)
    f = _m(N, L, 'ADD', f, _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', n2, 0.5), 0.5 * var / 0.16 * 0.5))
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = 0.2; els[0].color = lin4(cool)
    els[1].position = 0.8; els[1].color = lin4(warm)
    e = els.new(0.5); e.color = lin4(b)
    L.new(_m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', f, 0.0), 1.0), ramp.inputs[0])
    col = ramp.outputs[0]
    obj = _sep(N, L, N.new('ShaderNodeTexCoord').outputs['Object'])
    if belly:
        ax, v, bc = belly
        k = _smooth(N, L, obj['XYZ'.index(ax.upper())], v + 0.02, v - 0.02)
        col = _mix(N, L, k, col, bc)
    crev = None   # 0..1, 1 = 틈 (어둡게 · 거칠게)
    if pat == 'scales':
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs['Scale'].default_value = pat_scale or 14.0
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.6)
        L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        L.new(mp.outputs[0], vo.inputs['Vector'])
        crev = _smooth(N, L, vo.outputs['Distance'], 0.09, 0.0)
        # 비늘 가운데 볼록 반짝 (한 칸 안 밝기)
        hi = _smooth(N, L, vo.outputs['Distance'], 0.12, 0.3)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', hi, 0.18), col, tuple(min(1, c * 1.35 + 0.04) for c in b))
    elif pat == 'wood':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.inputs['Scale'].default_value = pat_scale or 3.0
        wv.inputs['Distortion'].default_value = 6.0
        wv.inputs['Detail'].default_value = 2.0
        wv.inputs['Detail Scale'].default_value = 1.5
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 1.0, 1.6)
        L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        L.new(mp.outputs[0], wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.55, 0.9), 0.8)
    elif pat == 'fur':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.inputs['Scale'].default_value = pat_scale or 9.0
        wv.inputs['Distortion'].default_value = 9.0
        wv.inputs['Detail'].default_value = 1.5
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 0.35)
        L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        L.new(mp.outputs[0], wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.6, 0.95), 0.9)
    elif pat == 'plates':
        ax = kw.get('pat_axis', 'x')
        sp = pat_scale or 0.1
        c = obj['XYZ'.index(ax.upper())]
        fr = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, sp))
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, fr, 0.22, 0.0), 1.0)
        hi = _smooth(N, L, fr, 0.25, 0.75)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', hi, 0.25), col, tuple(min(1, c_ * 1.2 + 0.05) for c_ in b))
    elif pat == 'engrave':
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'
        wv.inputs['Scale'].default_value = pat_scale or 9.0
        wv.inputs['Distortion'].default_value = 7.0
        wv.inputs['Detail'].default_value = 1.0
        L.new(N.new('ShaderNodeTexCoord').outputs['Object'], wv.inputs['Vector'])
        crev = _m(N, L, 'MULTIPLY', _smooth(N, L, wv.outputs['Fac'], 0.75, 0.95), 0.7)
    if crev is not None:
        dk = _shift(b, 0.02, 0.04, 1.15, 0.38)
        col = _mix(N, L, _m(N, L, 'MULTIPLY', crev, pat_k), col, dk)
    # 바탕 셰이더: 거친 Principled
    pb = N.new('ShaderNodeBsdfPrincipled')
    L.new(col, pb.inputs['Base Color'])
    r = rough if rough is not None else (0.75 - 0.5 * spec)
    if crev is not None and spec > 0:
        rr = _m(N, L, 'ADD', r, _m(N, L, 'MULTIPLY', crev, 0.35))
        L.new(rr, pb.inputs['Roughness'])
    else:
        pb.inputs['Roughness'].default_value = r
    pb.inputs['Specular IOR Level'].default_value = 0.25 + spec * 0.9
    try:
        pb.inputs['Specular Tint'].default_value = lin4(tuple(0.6 + 0.4 * c for c in warm))
    except Exception:
        pass
    if sheen:
        pb.inputs['Sheen Weight'].default_value = sheen
        pb.inputs['Sheen Roughness'].default_value = 0.4
    # 역광 테 + 반사광 (카메라 공간 법선)
    if rim > 0:
        n = _cam_normal(N, L)
        edge = _m(N, L, 'SUBTRACT', 1.0, _m(N, L, 'ABSOLUTE', n[2]))
        side = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', n[0], RIM_DIR[0]), _m(N, L, 'MULTIPLY', n[1], RIM_DIR[1]))
        rk = _m(N, L, 'MULTIPLY', _smooth(N, L, edge, 0.45, 0.92), _smooth(N, L, side, 0.05, 0.6))
        bside = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', n[0], BOUNCE_DIR[0]), _m(N, L, 'MULTIPLY', n[1], BOUNCE_DIR[1]))
        bk = _m(N, L, 'MULTIPLY', _smooth(N, L, edge, 0.3, 0.9), _smooth(N, L, bside, 0.1, 0.8))
        rc = tuple(RIM_COL[i] * (0.55 + 0.45 * min(1.0, b[i] * 1.6)) for i in range(3))
        blk = N.new('ShaderNodeRGB'); blk.outputs[0].default_value = (0, 0, 0, 1)
        rim_c = _mix(N, L, _m(N, L, 'MINIMUM', _m(N, L, 'MULTIPLY', rk, rim * (1.0 + spec * 0.6)), 1.0),
                     blk.outputs[0], rc)
        bc = tuple(BOUNCE_COL[i] * (0.35 + 0.65 * b[i]) for i in range(3))
        bnc = _mix(N, L, _m(N, L, 'MULTIPLY', bk, 0.45), blk.outputs[0], bc)
        add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'
        add.inputs['Factor'].default_value = 1.0
        L.new(rim_c, add.inputs[6]); L.new(bnc, add.inputs[7])
        L.new(add.outputs[2], pb.inputs['Emission Color'])
        pb.inputs['Emission Strength'].default_value = 1.0
    L.new(pb.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛나는 것 (눈 · 불씨 · 불꽃): 가운데 core 로 부드럽게."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = hex3(color)
    k = hex3(core) if core else tuple(c[i] + (1 - c[i]) * 0.6 for i in range(3))
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = 0.1; els[0].color = lin4(k)
    els[1].position = 0.7; els[1].color = lin4(c)
    L.new(lw.outputs['Facing'], ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.3
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def _sun(name, cam, dir_cam, energy, color, angle=2.0, shadow=True):
    R = cam.rotation_quaternion.to_matrix()
    d = R @ Vector(dir_cam).normalized()
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = color
    ld.use_shadow = shadow; ld.angle = math.radians(angle)
    lo = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(lo)
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    return ld


def after_finish(cam):
    sc = bpy.context.scene
    # finish() 의 해는 지우고 새로
    for o in list(sc.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o)
    # 따뜻한 해: 왼쪽 위 앞
    _sun('key', cam, (-0.8, 1.0, 0.7), 3.9, (1.0, 0.85, 0.66), angle=3.0)
    # 역광: 오른쪽 위 뒤 (반짝 · 등 테)
    _sun('rim', cam, (0.9, 0.7, -0.9), 4.0, (1.0, 0.9, 0.72), angle=2.0, shadow=False)
    # 차가운 채움: 오른쪽 아래 앞
    _sun('fill', cam, (0.6, -0.5, 0.6), 0.28, (0.55, 0.68, 0.95), angle=10.0, shadow=False)
    # 둘레 빛: 아주 옅은 따뜻한 회갈 (그늘이 새까맣지 않게)
    w = sc.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.30, 0.25, 0.22, 1)
    bg.inputs[1].default_value = 0.16
    try:
        sc.eevee.use_shadows = True
        sc.eevee.shadow_ray_count = 2
        sc.eevee.shadow_step_count = 8
    except Exception:
        pass
    try:
        sc.eevee.use_gtao = True
        sc.eevee.gtao_distance = 0.3
    except Exception:
        pass
    sc.eevee.taa_render_samples = 48
