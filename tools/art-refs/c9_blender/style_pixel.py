"""c10 그림체 키트 `pixel` — 3D -> 픽셀 (c11 2차: 렌더는 '자료'만, 색은 후처리가 손으로 찍듯).

12-05 2차 (유저: "도트라도 퀄리티가 있어야"): 렌더한 색을 줄여서 쓰지 않는다. Blender 는 화소마다
  R = 재질 번호 (1..)   G = 빛 받는 양 (Lambert, 해는 왼쪽 위 앞)   B = 깊이 (카메라에서 먼 정도, 0..1)
만 내보내고 (Raw 변환 · 안티에일리어싱 끔), 재질마다 어느 사다리의 몇 단인지는 옆 JSON 에 적는다.
style_pixel_post 가 그 자료로 고정 격자 (카드 48 · 판 30) 위에 사다리 단 · 테 · 빛 테두리를 직접 찍는다.
외곽선 (inverted hull) 은 빼고 후처리가 1px sel-out 을 두른다.
"""
import json
import bpy
import rig

finish_kw = {'no_outline': True}

REG = []          # 재질 번호 -1 -> 정보 (base · shadow · light hex, flat · glow · hl)
_MAPR = []        # 깊이 Map Range 노드 (카메라를 놓은 뒤 범위를 채움)
_DR = [0.0, 1.0]


def _hex(c):
    if isinstance(c, str):
        return c if c.startswith('#') else '#' + c
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(v * 255))) for v in c[:3])


def _enc(name, info):
    if name in rig._MATS:
        return rig._MATS[name]
    REG.append(dict(info, name=name))
    idx = len(REG)
    m = bpy.data.materials.new(name)
    nt, out = rig._nodes(m)
    N, L = nt.nodes, nt.links
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    cd = N.new('ShaderNodeCameraData')
    mr = N.new('ShaderNodeMapRange'); mr.clamp = True
    L.new(cd.outputs['View Z Depth'], mr.inputs['Value'])
    _MAPR.append(mr)
    cc = N.new('ShaderNodeCombineColor')
    cc.inputs[0].default_value = idx / 255.0
    L.new(bw.outputs[0], cc.inputs[1])
    L.new(mr.outputs['Result'], cc.inputs[2])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    rig._MATS[name] = m
    return m


def toon(name, base, shadow=None, light=None, spec=0.0, bands=None, grad=None, two_tone=False, hl=True, **kw):
    sh, b, li = rig.tones(base, shadow, light)
    flat = _hex(sh) == _hex(b) == _hex(li)
    return _enc(name, {'base': _hex(b), 'shadow': _hex(sh), 'light': _hex(li), 'flat': flat,
                       'two_tone': bool(two_tone), 'hl': bool(hl), 'glow': False})


def glow(name, color, core=None):
    return _enc(name, {'base': _hex(color), 'shadow': _hex(color), 'light': _hex(core or color), 'flat': True,
                       'two_tone': False, 'hl': False, 'glow': True})


def after_finish(cam):
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'Raw'
    sc.render.filter_size = 0.0
    sc.render.dither_intensity = 0.0
    sc.eevee.taa_render_samples = 1
    objs = [o for o in sc.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    iv = cam.matrix_world.inverted()
    zs = [-(iv @ p).z for p in rig._mesh_points(objs)]
    lo, hi = min(zs), max(zs)
    _DR[:] = [lo, hi]
    for mr in _MAPR:
        mr.inputs['From Min'].default_value = lo
        mr.inputs['From Max'].default_value = hi


_orig = getattr(rig, '_px_orig_render', None) or rig.render
rig._px_orig_render = _orig


def _render(path):
    _orig(path)
    with open(path[:-4] + '.json', 'w', encoding='utf-8') as f:
        json.dump({'mats': REG, 'depth': _DR}, f, ensure_ascii=False)
    REG.clear(); _MAPR.clear()


rig.render = _render
