"""c10 그림체 키트: 미니어처 · 디오라마 (mini) — 함정 · 투척 갈래.

북극성: 탁상 위에 놓인 칠한 미니어처 (Bad North · Thronefall · Against the Storm).
- 렌더: Cycles (진짜 빛). 부드러운 그러데이션 그늘, 틈에 고이는 AO, 모서리 드라이브러시 (밝은 붓 자국).
- 재질: 무광 물감 (거칠기 높음), 채도를 빼고 따뜻한 회색 쪽으로 (차분한 팔레트). 금속은 살짝 윤기.
- 받침: 모든 물건 아래 작은 육각 받침 (짙은 돌색 옆면 + 모래 윗면, 윗모서리 밝게) = 놓인 말.
- 외곽선 없음. 대신 뒤 위에서 오는 테 빛 + 받침 모서리로 어두운 판에서 떠 보임.
"""
import math, colorsys
import bpy, bmesh
from mathutils import Vector
import rig
from rig import _nodes, _m, _mix, lin4, hex3

WARM_GREY = (0.56, 0.53, 0.48)
EDGE = (0.97, 0.93, 0.84)


def grade(c, sat=0.72):
    r, g, b = hex3(c) if isinstance(c, str) else c
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = s * sat
    v = min(1.0, v * 0.96 + 0.03)
    rgb = colorsys.hsv_to_rgb(h, s, v)
    return tuple(rgb[i] * 0.9 + WARM_GREY[i] * 0.1 for i in range(3))


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _paint(name, b, rough=0.78, spec_lvl=0.25, edge_amt=0.45, ao_amt=0.55, panel=None, bands=None,
           noise=0.0, metal=False):
    """칠한 미니어처 물감: Principled (무광) + AO 로 틈 어둡게 + Bevel 노멀로 모서리 밝게."""
    if name in rig._MATS:
        return rig._MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    cb = N.new('ShaderNodeRGB'); cb.outputs[0].default_value = lin4(b)
    col = cb.outputs[0]
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def lines(axes, spacing, width, off=0.0):
        mask = None
        for ax in axes:
            c = _m(N, L, 'ADD', sep.outputs['XYZ'.index(ax.upper())], off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spacing))
            k = _m(N, L, 'LESS_THAN', f, width / spacing)
            mask = k if mask is None else _m(N, L, 'MAXIMUM', mask, k)
        return mask
    if noise > 0:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14.0
        nz.inputs['Detail'].default_value = 4.0
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        k = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', nz.outputs['Fac'], 0.45), noise * 2.0)
        k = _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', k, 0.0), 1.0)
        col = _mix(N, L, k, col, _lerp(b, EDGE, 0.3))
    if panel:
        ax, sp, w = panel[:3]
        off = panel[3] if len(panel) > 3 else 0.0
        col = _mix(N, L, _m(N, L, 'MULTIPLY', lines(ax, sp, w, off), 0.6), col, _lerp(b, (0.08, 0.07, 0.07), 0.6))
    if bands:
        ax, sp, w, bc = bands
        col = _mix(N, L, lines(ax, sp, w), col, grade(bc))
    # 모서리 드라이브러시: Bevel 노멀과 면 노멀이 어긋나는 곳
    bev = N.new('ShaderNodeBevel'); bev.samples = 8; bev.inputs['Radius'].default_value = 0.025
    geo = N.new('ShaderNodeNewGeometry')
    dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
    L.new(bev.outputs[0], dp.inputs[0]); L.new(geo.outputs['Normal'], dp.inputs[1])
    e = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, dp.outputs['Value']), 9.0)
    e = _m(N, L, 'MINIMUM', e, 1.0)
    # 위를 향한 모서리만 (붓이 위에서 쓸고 지나간 자국)
    up = _m(N, L, 'MAXIMUM', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', _sepz(N, L, geo), 0.6), 0.55), 0.0)
    e = _m(N, L, 'MULTIPLY', e, _m(N, L, 'MINIMUM', up, 1.0))
    col = _mix(N, L, _m(N, L, 'MULTIPLY', e, edge_amt), col, _lerp(b, EDGE, 0.55))
    # AO: 틈에 고이는 짙은 물 (워시)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 12; ao.inputs['Distance'].default_value = 0.22
    aok = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), ao_amt)
    col = _mix(N, L, aok, col, _lerp(b, (0.1, 0.08, 0.09), 0.75))
    bs = N.new('ShaderNodeBsdfPrincipled')
    L.new(col, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Specular IOR Level'].default_value = spec_lvl
    if metal:
        bs.inputs['Metallic'].default_value = 0.35
    L.new(bs.outputs[0], out.inputs[0])
    rig._MATS[name] = m
    return m


def _sepz(N, L, geo):
    s = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], s.inputs[0])
    return s.outputs[2]


def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None,
         sat=0.72, noise=0.0, **_):
    b = grade(base, sat)
    if spec >= 0.6:
        return _paint(name, b, rough=0.42, spec_lvl=0.5, edge_amt=0.6, panel=panel, bands=bands, metal=True)
    if spec > 0:
        return _paint(name, b, rough=0.6, spec_lvl=0.35, edge_amt=0.5, panel=panel, bands=bands)
    return _paint(name, b, panel=panel, bands=bands, noise=noise or (0.15 if grain else 0.0))


def glow(name, color, core=None):
    if name in rig._MATS:
        return rig._MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    c = grade(color, 1.0)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.1
    if core:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
        ramp = N.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = lin4(grade(core, 0.9))
        ramp.color_ramp.elements[1].position = 0.6
        ramp.color_ramp.elements[1].color = lin4(c)
        L.new(lw.outputs['Facing'], ramp.inputs[0]); L.new(ramp.outputs[0], em.inputs[0])
    else:
        em.inputs[0].default_value = lin4(c)
    L.new(em.outputs[0], out.inputs[0])
    rig._MATS[name] = m
    return m


# ---------------------------------------------------------------- 받침
BASE_SIDE = '#3a3c42'
BASE_TOP = '#6f6a55'


def after_build(objs):
    """모든 물건 아래 육각 받침 (objs 에 넣어 화면 맞춤에 들어가게)."""
    if not objs:
        return
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for ob in objs:
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    h = max(zs) - min(zs)
    R = 0
    for x, y, z in zip(xs, ys, zs):
        if z < min(zs) + h * 0.35:
            R = max(R, math.hypot(x - cx, y - cy))
    R = R * 1.03 + 0.04
    R = max(R, 0.2 * h)
    t = 0.07 + 0.05 * R
    z0 = min(zs) + 0.005
    side = _paint('base_side', grade(BASE_SIDE, 1.0), rough=0.6, edge_amt=1.0, ao_amt=0.3)
    top = _paint('base_top', grade(BASE_TOP, 1.0), rough=0.95, edge_amt=0.0, ao_amt=0.8, noise=0.35)
    b1 = rig.cyl(R, t, (cx, cy, z0 - t / 2), mat=side, n=6, r2=R * 0.94, smooth=False, bevel=0.012,
                 name='base', rot=(0, 0, 30))
    b2 = rig.cyl(R * 0.9, 0.01, (cx, cy, z0), mat=top, n=6, smooth=False, name='base_top', rot=(0, 0, 30))
    objs.extend([b1, b2])


finish_kw = {'no_outline': True}


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 48
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = True
    sc.render.filter_size = 1.2
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.view_settings.exposure = 0.35
    w = sc.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = lin4('#aab2c4')
    bg.inputs[1].default_value = 0.55
    R = cam.rotation_quaternion.to_matrix()
    lo = bpy.data.objects.get('key')
    if lo is not None:
        ld = lo.data
        ld.energy = 3.6; ld.angle = math.radians(14); ld.use_shadow = True
        ld.color = (1.0, 0.95, 0.86)
        Lw = R @ Vector((-0.75, 1.25, 0.65)).normalized()
        lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    # 테 빛: 뒤 위에서 (윤곽 밝게)
    rd = bpy.data.lights.new('rim', 'SUN'); rd.energy = 2.4; rd.angle = math.radians(8)
    rd.color = (0.86, 0.92, 1.0)
    ro = bpy.data.objects.new('rim', rd); sc.collection.objects.link(ro)
    Lr = R @ Vector((0.55, 0.9, -0.9)).normalized()
    ro.rotation_mode = 'QUATERNION'; ro.rotation_quaternion = (-Lr).to_track_quat('-Z', 'Y')
