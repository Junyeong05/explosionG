"""c10 그림체 키트: 애니 셀 (anime) — 정령 · 회전체 갈래.

북극성: Guilty Gear -Strive-. 또렷한 두 톤 셀 (딱 끊긴 그늘, 그늘은 남보라 쪽으로 돈 색),
금속 · 머리칼에 날카로운 반짝 줄, 색이 든 선 (부분마다 그 색의 짙은 색으로 외곽선),
그늘 쪽 가장자리에 테 빛, 채도는 있되 네온은 아님.

- toon: 빛 lv < T 면 그늘색, 아니면 바탕 (두 톤). 금속 (spec) 은 위에 반짝 줄 (화면 사선으로 끊음).
- 외곽선: after_build 가 물체마다 자기 재질의 선 색 (재질 'line') 으로 inverted hull 을 붙인다.
"""
import math, colorsys
import bpy
from mathutils import Vector
import rig
from rig import _nodes, _m, _mix, lin4, hex3

T = 0.42
RIM_C = (1.0, 0.96, 0.9)


def grade(c):
    r, g, b = hex3(c) if isinstance(c, str) else c
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = min(0.78, s * 1.08)
    return colorsys.hsv_to_rgb(h, s, v)


def _shift(rgb, target, amt, s_mul, v_mul):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    d = ((target - h + 0.5) % 1.0) - 0.5
    h = (h + max(-amt, min(amt, d))) % 1.0
    return colorsys.hsv_to_rgb(h, min(1, s * s_mul + 0.08), max(0, min(1, v * v_mul)))


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(int(max(0, min(1, c)) * 255 + 0.5) for c in rgb)


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def line_of(rgb):
    """선 색: 그 부분 색의 짙은 색 (검정 아님)."""
    return _hex(_shift(rgb, 0.72, 0.05, 1.25, 0.34))


def toon(name, base, shadow=None, light=None, spec=0.0, hatch=0.0, hatch_n=48, hatch_base=0.0,
         steps=None, two_tone=False, outline=None, hl=True, panel=None, grain=0.0, bands=None, grad=None,
         raw=False, **_):
    if name in rig._MATS:
        return rig._MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    b = hex3(base) if raw else grade(base)
    sh = _shift(b, 0.72, 0.06, 1.12, 0.62)
    if shadow and raw:
        sh = hex3(shadow)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    cb = N.new('ShaderNodeRGB'); cb.outputs[0].default_value = lin4(sh)
    lit = _m(N, L, 'GREATER_THAN', lv, T)
    col = _mix(N, L, lit, cb.outputs[0], b)
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def lines(axes, spacing, width, off=0.0):
        mask = None
        for ax in axes:
            c = _m(N, L, 'ADD', sep.outputs['XYZ'.index(ax.upper())], off)
            f = _m(N, L, 'FRACT', _m(N, L, 'DIVIDE', c, spacing))
            k = _m(N, L, 'LESS_THAN', f, width / spacing)
            mask = k if mask is None else _m(N, L, 'MAXIMUM', mask, k)
        return mask
    lc = hex3(line_of(b))
    if panel:
        ax, sp, w = panel[:3]
        off = panel[3] if len(panel) > 3 else 0.0
        col = _mix(N, L, lines(ax, sp, w * 0.8, off), col, lc)
    if bands:
        ax, sp, w, bc = bands
        col = _mix(N, L, lines(ax, sp, w), col, grade(bc))
    # 그늘 쪽 테 빛 (가장자리)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    edge = _m(N, L, 'GREATER_THAN', lw.outputs['Facing'], 0.48)
    rim = _m(N, L, 'MULTIPLY', edge, _m(N, L, 'LESS_THAN', lv, T))
    col = _mix(N, L, rim, col, _lerp(b, RIM_C, 0.5))
    if spec > 0:
        # 밝은 단 하나 + 날카로운 반짝 줄 (화면 사선으로 끊어 붓 자국처럼)
        k2 = _m(N, L, 'GREATER_THAN', lv, 0.82)
        col = _mix(N, L, k2, col, _lerp(b, (1, 1, 1), 0.35))
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.3
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        kk = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.32)
        sw = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sw.inputs[0])
        u = _m(N, L, 'FRACT', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', sw.outputs[0], _m(N, L, 'MULTIPLY', sw.outputs[1], 1.6)), 9.0))
        st = _m(N, L, 'LESS_THAN', u, 0.42)
        kk = _m(N, L, 'MULTIPLY', kk, st)
        if spec >= 0.8:
            # 넓은 면에 그어진 사선 반짝 둘 (애니 금속의 키라)
            ub = _m(N, L, 'FRACT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', sw.outputs[0], _m(N, L, 'MULTIPLY', sw.outputs[1], 0.9)), 2.2), 0.15))
            bar = _m(N, L, 'MAXIMUM', _m(N, L, 'LESS_THAN', ub, 0.05),
                     _m(N, L, 'MULTIPLY', _m(N, L, 'GREATER_THAN', ub, 0.09), _m(N, L, 'LESS_THAN', ub, 0.11)))
            kk = _m(N, L, 'MAXIMUM', kk, _m(N, L, 'MULTIPLY', bar, lit))
        col = _mix(N, L, _m(N, L, 'MULTIPLY', kk, min(1.0, 0.4 + spec)), col, (1.0, 0.99, 0.96))
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    m['line'] = line_of(b)
    rig._MATS[name] = m
    return m


def glow(name, color, core=None):
    if name in rig._MATS:
        return rig._MATS[name]
    m = rig.glow_base(name, _hex(grade(color)), _hex(grade(core)) if core else None)
    m['line'] = _hex(_shift(grade(color), 0.72, 0.04, 1.2, 0.55))
    return m


K_LINE = 0.018


def after_build(objs):
    """색 선: 물체마다 자기 재질 선 색으로 외곽선."""
    xs, ys, zs = [], [], []
    for ob in objs:
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    ext = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    th = ext * K_LINE
    for ob in objs:
        if not ob.get('outline', True) or not ob.data.materials:
            ob['outline'] = False
            continue
        mat = ob.data.materials[0]
        lc = mat.get('line', '#1c1626') if mat else '#1c1626'
        om = rig.outline_mat(lc)
        nslots = len(ob.data.materials)
        ob.data.materials.append(om)
        md = ob.modifiers.new('outline', 'SOLIDIFY')
        md.thickness = th * ob.get('ol_mul', 1.0)
        md.offset = 1.0
        md.use_flip_normals = True
        md.use_rim = False
        md.use_even_offset = False
        md.use_quality_normals = True
        md.material_offset = nslots
        ob['outline'] = False


finish_kw = {}
