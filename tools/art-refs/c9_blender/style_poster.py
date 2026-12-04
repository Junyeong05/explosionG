"""c11 그림체 키트 `poster` — 구성주의 · 선전 포스터 (Rodchenko · El Lissitzky · Stenberg 형제 결).

알아보는 점
- 잉크 넷뿐: 신호 빨강 · 검정 · 크림 종이 · 황토 하나. 재질마다 잉크 하나 (ink='red'|'black'|'cream'|'ochre')
- 명암은 세 판: 검정 메움 | 망점(하프톤, 화면 45도 격자) | 그 잉크 바탕. 검정 잉크는 빛 받는 곳에 크림 망점
  (석판 · 오프셋 인쇄 결). 중간 회색 그러데이션은 없음
- 해 그림자를 켜서 날카로운 기하학 그림자 (아래 낮은 각에서 올려다보는 구도와 함께)
- 바깥 선 없음. 판에서 떠 보이는 것은 후처리 (style_poster_post) 의 빨간 원 · 크림 빛살 쐐기와
  그 위에 떨어지는 단단한 검정 그림자. 빨강 판은 살짝 어긋나게 찍힘 (인쇄 어긋남)

재질 인자 (samples_poster 에서 씀)
  toon(name, base, ink=None, spec=0.0, dark=0.12, ht=0.40, glint=None)
  ink 를 안 주면 base 색에 가장 가까운 잉크. dark/ht: 검정 메움 · 망점 끝 문턱 (빛 값)
  hi0: 검정 잉크에서 크림 망점이 시작하는 빛 값 · hmax: 그 망점 덮임 상한 (4차, 검정이 검정으로 남게)
  기준점: samples 가 anchor_<이름> 점 메시를 두면 Note 의 '@이름' 이 화면 좌표로 바뀜. rig.POSTER_LIGHT (카메라 공간 빛)
  flat(name, ink): 명암 없는 잉크 한 색 (불꽃 · 소리 쐐기 · 띠)
"""
import bpy, math
from mathutils import Vector, Matrix
import rig
from rig import _nodes, _m, _mix, hex3, lin4, _MATS

RED = '#cf2a1e'
BLACK = '#17130f'
CREAM = '#ece1c6'
OCHRE = '#c99332'
INKS = {'red': RED, 'black': BLACK, 'cream': CREAM, 'ochre': OCHRE}
PERIOD = 15.0           # 망점 간격 (1024 렌더 픽셀) -> 256 에서 약 3.7px
L_POS = Vector((-0.45, 1.0, 0.55)).normalized()   # 빛 (카메라 공간): 왼쪽 위, 조금 앞
_RES = []               # 망점용 해상도 값 노드 (after_finish 에서 채움)


def _nearest(base):
    b = hex3(base)
    best, bd = 'black', 9
    for k, h in INKS.items():
        c = hex3(h)
        d = sum((b[i] - c[i]) ** 2 for i in range(3))
        if d < bd:
            best, bd = k, d
    return best


def _halftone(N, L, cov):
    """화면 45도 격자 망점: cov(0..1 소켓) 만큼 덮는 점 마스크 (1 = 점)."""
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Window'], sp.inputs[0])
    rx = N.new('ShaderNodeValue'); rx.outputs[0].default_value = 1024.0
    ry = N.new('ShaderNodeValue'); ry.outputs[0].default_value = 1024.0
    _RES.append((rx, ry))
    px = _m(N, L, 'MULTIPLY', sp.outputs[0], rx.outputs[0])
    py = _m(N, L, 'MULTIPLY', sp.outputs[1], ry.outputs[0])
    k = 1.0 / (PERIOD * math.sqrt(2.0))
    u = _m(N, L, 'MULTIPLY', _m(N, L, 'ADD', px, py), k)
    v = _m(N, L, 'MULTIPLY', _m(N, L, 'SUBTRACT', px, py), k)
    fu = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', u), 0.5)
    fv = _m(N, L, 'SUBTRACT', _m(N, L, 'FRACT', v), 0.5)
    d = _m(N, L, 'SQRT', _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', fu, fu), _m(N, L, 'MULTIPLY', fv, fv)))
    r = _m(N, L, 'MULTIPLY', _m(N, L, 'SQRT', _m(N, L, 'MAXIMUM', cov, 0.0)), 0.71)
    return _m(N, L, 'LESS_THAN', d, r)


def _clamp01(N, L, s):
    return _m(N, L, 'MINIMUM', _m(N, L, 'MAXIMUM', s, 0.0), 1.0)


def toon(name, base, shadow=None, light=None, spec=0.0, ink=None, dark=0.12, ht=0.40, glint=None, hi0=0.62, hmax=1.0,
         **kw):
    if name in _MATS:
        return _MATS[name]
    ink = ink or _nearest(base)
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    lv = bw.outputs[0]
    if ink == 'black':
        # 검정 잉크: 거의 메움, 가장 밝은 면만 크림 망점 (밝을수록 커져 크림 띠로)
        cov = _clamp01(N, L, _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', lv, hi0), 1.02 - hi0))
        if hmax < 1.0:      # 4차: 검정이 크림으로 뒤집히지 않게 망점 크기 상한
            cov = _m(N, L, 'MULTIPLY', cov, hmax)
        dots = _halftone(N, L, cov)
        bk = N.new('ShaderNodeRGB'); bk.outputs[0].default_value = lin4(BLACK)
        col = _mix(N, L, dots, bk.outputs[0], CREAM)
    else:
        # 색 잉크: 빛 문턱 dark 아래 검정, dark..ht 검정 망점 (어두울수록 큼), 그 위 바탕
        t = _clamp01(N, L, _m(N, L, 'DIVIDE', _m(N, L, 'SUBTRACT', ht, lv), ht - dark))
        cov = _m(N, L, 'MULTIPLY', t, 0.85)
        dots = _halftone(N, L, cov)
        solid = _m(N, L, 'LESS_THAN', lv, dark)
        blk = _m(N, L, 'MAXIMUM', dots, solid)
        bc = N.new('ShaderNodeRGB'); bc.outputs[0].default_value = lin4(INKS[ink])
        col = _mix(N, L, blk, bc.outputs[0], BLACK)
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.12
        gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
        gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
        gk = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 1.0 - 0.5 * spec)
        col = _mix(N, L, gk, col, glint or CREAM)
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(col, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def flat(name, ink):
    """명암 없는 잉크 한 색."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = lin4(INKS.get(ink, ink))
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def glow(name, color, core=None):
    """빛 · 불은 납작한 잉크 (가장 가까운 잉크, 검정이면 크림)."""
    k = _nearest(color)
    return flat(name, 'cream' if k == 'black' else k)


finish_kw = {'no_outline': True}


def after_build(objs):
    """기준점 메시 (anchor_<이름>, 점 하나) 의 자리를 적어 두고 지움 (화면 맞춤에 안 끼게)."""
    global _ANCH
    _ANCH = {}
    for o in list(objs):
        if o.name.startswith('anchor_'):
            _ANCH[o.name[7:].split('.')[0]] = o.matrix_world @ o.data.vertices[0].co
            objs.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)


_ANCH = {}


def _fill_note(note, cam):
    """'@이름' -> 'x,y' (렌더 긴 변 = 1, 가운데 원점, y 아래). '@a>b' -> a 에서 b 쪽 화면 각 (도)."""
    import re
    sc = bpy.context.scene
    R = cam.rotation_quaternion.to_matrix()
    rt, up = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    tilt = getattr(rig, 'POSTER_TILT', 0.0)
    R0 = Matrix.Rotation(math.radians(-tilt), 3, 'Y')
    ext = cam.data.ortho_scale
    P = {}
    for k, p in _ANCH.items():
        q = R0 @ p - cam.location
        P[k] = (q.dot(rt) / ext, -q.dot(up) / ext)

    def ang(m):
        a, b = P[m.group(1)], P[m.group(2)]
        return '%.2f' % math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    note = re.sub(r'@(\w+)>(\w+)', ang, note)
    return re.sub(r'@(\w+)', lambda m: '%.4f,%.4f' % P[m.group(1)], note)


def after_finish(cam):
    sc = bpy.context.scene
    sc.render.use_freestyle = False
    sc.render.filter_size = 0.8
    for rx, ry in _RES:
        rx.outputs[0].default_value = float(sc.render.resolution_x)
        ry.outputs[0].default_value = float(sc.render.resolution_y)
    _RES.clear()
    R = cam.rotation_quaternion.to_matrix()
    key = bpy.data.objects.get('key')
    if key is not None:
        lp = Vector(getattr(rig, 'POSTER_LIGHT', None) or L_POS).normalized()
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-(R @ lp)).to_track_quat('-Z', 'Y')
        key.data.use_shadow = True
        key.data.angle = math.radians(0.3)
    # 포스터 뒤 판 (후처리가 PNG 메타데이터 'Note' 로 읽음): samples 가 rig.POSTER_NOTE 에 넣음
    note = _fill_note(getattr(rig, 'POSTER_NOTE', ''), cam)
    print('@@ note', note, flush=True)
    sc.render.use_stamp_note = True
    sc.render.stamp_note_text = note
    sc.render.use_stamp = False
    for a in ('date', 'time', 'render_time', 'frame', 'frame_range', 'memory', 'hostname', 'camera', 'lens',
              'scene', 'marker', 'filename', 'sequencer_strip'):
        try:
            setattr(sc.render, 'use_stamp_' + a, False)
        except Exception:
            pass
    rig.POSTER_NOTE = ''
    rig.POSTER_LIGHT = None
    rig.POSTER_TILT = 0.0
