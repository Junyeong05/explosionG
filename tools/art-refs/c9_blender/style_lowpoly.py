"""c10 그림체 키트 lowpoly — 각진 로우폴리 (Deep Rock Galactic · Risk of Rain 2 · Gunfire Reborn).

알아보는 점
- 면마다 한 색: 평면 음영 + 촘촘한 메시는 줄여(삼각 면) 깎은 면이 보이게, 모따기는 넓게 (빛을 받는 띠)
- 무늬 · 해칭 · 이음선 없음, 빛으로만: 따뜻한 주광 + 차가운 보조광 + 뒤 테두리 빛, 면 밝기를 4단으로 끊음
- 외곽선 없음 (판에서 떨어지는 건 차가운 테두리 빛 + 아주 옅은 밖 테)
- 색은 깨끗하고 조금 진하게 (게임 모델 같은)
"""
import bpy, colorsys, math
from mathutils import Vector
import rig
from rig import _nodes, _m, _mix, lin4, hex3, _MATS

KEY = '#fff0d8'
FILL = '#5d7fc4'
RIM = '#bfe0ff'
LEVELS = 5.0      # 밝기 단계 (빛 세기 끊기)

def _clean(base):
    h, s, v = colorsys.rgb_to_hsv(*hex3(base))
    s = min(1, s * 0.92 + 0.04)
    v = min(1, 0.16 + v * 0.9)
    return colorsys.hsv_to_rgb(h, s, v)

def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None, **kw):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    rgb = _clean(base)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    # 빛 (색 있음) 을 밝기 단계로 끊음: 색은 유지, 세기만 계단
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    q = _m(N, L, 'DIVIDE', _m(N, L, 'ROUND', _m(N, L, 'MULTIPLY', lv, LEVELS)), LEVELS)
    q = _m(N, L, 'MAXIMUM', q, 0.2)
    ratio = _m(N, L, 'DIVIDE', q, _m(N, L, 'MAXIMUM', lv, 0.001))
    light_rgb = N.new('ShaderNodeVectorMath'); light_rgb.operation = 'SCALE'
    L.new(s2r.outputs[0], light_rgb.inputs[0]); L.new(ratio, light_rgb.inputs['Scale'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    mul.inputs[6].default_value = lin4(rgb)
    L.new(light_rgb.outputs[0], mul.inputs[7])
    col = mul.outputs[2]
    if spec > 0:
        # 면마다 하나: 정사영이라 평면 면의 반짝은 면 전체가 같은 값 -> 빛 받는 깎은 면
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.3
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        g = _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.35), spec * 0.45)
        col = _mix(N, L, g, col, '#fff6e6')
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m

def glow(name, color, core=None):
    return rig.glow_base(name, color, None)

finish_kw = {'no_outline': True}

def after_build(objs):
    for o in list(objs):
        # 리벳은 지움 (로우폴리는 잔 점 없이)
        if o.name.startswith('rivet'):
            bpy.data.objects.remove(o)
            objs.remove(o)
            continue
        me = o.data
        for p in me.polygons:
            p.use_smooth = False
        nf = len(me.polygons)
        dims = sorted(o.dimensions) if any(o.dimensions) else [0.1] * 3
        md_min = max(0.02, dims[0] if dims[0] > 0.01 else dims[1])
        bev = [md for md in o.modifiers if md.type == 'BEVEL']
        if bev:
            md = bev[0]
        else:
            md = o.modifiers.new('bev', 'BEVEL')
            md.segments = 1; md.limit_method = 'ANGLE'; md.use_clamp_overlap = True
            md.width = 0.0
        # 넓은 모따기: 깎은 면이 빛을 받아 띠로 보이게
        md.angle_limit = math.radians(32)
        md.width = min(max(md.width * 2.5, md_min * 0.14), md_min * 0.3, 0.07)
        md.harden_normals = False
        if nf > 70:
            d = o.modifiers.new('dec', 'DECIMATE')
            d.decimate_type = 'COLLAPSE'
            d.ratio = max(0.3, 60.0 / nf)
            d.use_collapse_triangulate = True

def _sun(name, d_cam, color, energy, R):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.use_shadow = False; ld.angle = 0.0
    ld.color = lin4(color)[:3]
    ld.specular_factor = 0.0
    lo = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(lo)
    Lw = R @ Vector(d_cam).normalized()
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    return lo

def after_finish(cam):
    sc = bpy.context.scene
    R = cam.rotation_quaternion.to_matrix()
    key = bpy.data.objects['key']
    key.data.color = lin4(KEY)[:3]
    key.data.energy = math.pi * 1.2
    _sun('fill', (1.0, -0.3, 0.6), FILL, 1.9, R)       # 오른쪽 아래 앞: 차가운 보조
    _sun('rim', (0.7, 0.6, -0.8), RIM, 3.2, R)         # 뒤에서: 테두리 빛
    w = sc.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = lin4('#46526a')
    bg.inputs[1].default_value = 1.0
