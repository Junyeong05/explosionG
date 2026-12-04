"""c11 그림체 키트 blueprint — 청사진 · 기술 도면 (특허 도면 · 공장 설계도).

Blender 는 '값'만 그린다. 세 통로:
- R = Freestyle 선 덮임 (굵은 윤곽 · 가는 안쪽 선 · 점선 숨은 선, 세기는 선 알파)
- G = 밝기 (해 x 가림, 후처리가 세 단 파랑으로 끊음)
- B = 표지: 0 보통 · 0.25 단면(빗금) · 0.5 어둠(구멍 · 태양판) · 1 밝음(렌즈 · 빛)
주석(중심선 · 치수 · 번호 동그라미 · 빨간 연필)은 꼭짓점만 있는 메시 'ann' 로 모델에 박아 두고
after_finish 에서 화면 좌표로 바꿔 PNG 메타데이터 'Note' 로 후처리에 넘긴다.

알아보는 점
- 짙은 프러시안 파랑 종이 조각 (찢긴 가장자리 · 접힌 귀퉁이 · 옅은 모눈) 이 받침
- 흰 하늘빛 선: 굵은 바깥 윤곽 / 가는 안쪽 선 / 점선 숨은 선 의 선 굵기 위계
- 일점쇄선 중심선 · 화살표 치수 · 번호 동그라미 지시선 · 단면 빗금
- 빨간 연필 고침 한 군데
"""
import bpy, math, json, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import bmesh
import rig
from rig import _nodes, _m, hex3, _MATS

FLAG = {'section': 0.25, 'dark': 0.5, 'light': 1.0}
L_BP = Vector((-0.75, 1.0, 0.75)).normalized()
CFG = {}


def _lum(h):
    r, g, b = hex3(h) if isinstance(h, str) else h
    return 0.3 * r + 0.59 * g + 0.11 * b


def toon(name, base, *a, flag=0.0, **kw):
    """값 재질: 바탕색 밝기를 조금만 섞음 (부품끼리 단이 살짝 다르게)."""
    key = 'bp_' + name
    if key in _MATS:
        return _MATS[key]
    if isinstance(flag, str):
        flag = FLAG[flag]
    m = bpy.data.materials.new(key)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    alb = _lum(base)
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    light = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.8), 0.2)
    aon = N.new('ShaderNodeAmbientOcclusion')
    aon.inputs['Distance'].default_value = 0.12
    aon.samples = 8
    light = _m(N, L, 'MULTIPLY', light, _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', aon.outputs['AO'], 0.3), 0.7))
    v = _m(N, L, 'MULTIPLY', light, 0.72 + 0.28 * alb)
    cc = N.new('ShaderNodeCombineColor')
    cc.inputs[0].default_value = 0.0
    L.new(v, cc.inputs[1])
    cc.inputs[2].default_value = flag
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def glow(name, color=None, core=None):
    return toon('glow_' + name, '#ffffff', flag='light')


# ---------------------------------------------------------------- 주석 (모델이 부름)
def _ann(kind, pts, **props):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    me = bpy.data.meshes.new('ann')
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('ann_' + kind, me)
    bpy.context.scene.collection.objects.link(ob)
    ob['ann'] = json.dumps(dict(kind=kind, **props))
    ob['outline'] = False
    return ob


def centre(p0, p1, ext=0.08):
    """일점쇄선 중심선 (양끝을 ext 비율만큼 더 늘림)."""
    return _ann('cl', [p0, p1], ext=ext)


def cross(c, r):
    """둥근 것 가운데 열십자 중심선 (화면 기준 가로 · 세로, r = 월드 반지름)."""
    return _ann('cx', [c], r=r)


def dim(p0, p1, label, off=0.07):
    """치수: p0-p1 나란히, 화면 비율 off 만큼 (부호 = 왼쪽 법선 쪽) 띄운 화살표 선 + 숫자."""
    return _ann('dim', [p0, p1], label=label, off=off)


def callout(p, n, d=(1.0, -1.0), L=0.12):
    """번호 동그라미: 점 p 에서 화면 방향 d (x 오른쪽, y 아래) 로 길이 L (화면 비율) 지시선."""
    return _ann('co', [p], n=n, d=list(d), L=L)


def red(p, r=0.06, text='', d=(1.0, -1.0)):
    """빨간 연필: 점 p 둘레 흘린 동그라미 (r = 화면 비율) + 짧은 글."""
    return _ann('red', [p], r=r, text=text, d=list(d))


def red_angle(c, a, b, text):
    """빨간 연필 각도 호: 중심 c, 기준 a, 끝 b."""
    return _ann('ang', [c, a, b], text=text)


def title(text, no):
    CFG['title'] = text
    CFG['no'] = no


def parts(rows):
    """부품표 (표제란 위): [(번호, 이름), ...]. c11 4차."""
    CFG['parts'] = [list(r) for r in rows]


def field(pts):
    """자기력선 · 궤적: 점들을 잇는 점선 곡선 + 가운데 화살촉."""
    return _ann('fl', pts)


def label(p, text):
    """글자 하나 (극 N · S 등) 를 점 p 에."""
    return _ann('tx', [p], text=text)


finish_kw = {'no_outline': True}


def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in objs:
        if o.get('ann') or o.get('noline'):
            col.objects.link(o)


def _anns(cam):
    sc = bpy.context.scene
    W, H = sc.render.resolution_x, sc.render.resolution_y
    dg = bpy.context.evaluated_depsgraph_get()
    out = []

    def px(w):
        v = world_to_camera_view(sc, cam, w)
        return [v.x, 1.0 - v.y]

    R = cam.rotation_quaternion.to_matrix()
    for ob in sc.objects:
        if ob.type != 'MESH' or not ob.get('ann'):
            continue
        d = json.loads(ob['ann'])
        ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
        d['p'] = [px(w) for w in ws]
        if d['kind'] == 'cx':
            # 반지름을 화면 비율로
            right = R @ Vector((1, 0, 0))
            q = px(ws[0] + right * d['r'])
            d['rr'] = abs(q[0] - d['p'][0][0])
        out.append(d)
    return out, W, H


def after_finish(cam):
    sc = bpy.context.scene
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ L_BP
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    for ld in bpy.data.lights:
        ld.use_shadow = True
        ld.angle = math.radians(1.0)
    anns, W, H = _anns(cam)
    cfg = dict(CFG)
    cfg['ann'] = anns
    cfg['wh'] = [W, H]
    CFG.clear()
    sc.render.use_stamp = False
    for k in ('date', 'time', 'render_time', 'frame', 'frame_range', 'memory', 'hostname', 'camera', 'lens',
              'scene', 'marker', 'filename', 'sequencer_strip', 'note'):
        try:
            setattr(sc.render, 'use_stamp_' + k, False)
        except Exception:
            pass
    # 메모 칸은 512 자까지라 주석은 임시 파일에 두고 그 경로만 넘김
    import tempfile, uuid, os
    d = os.path.join(tempfile.gettempdir(), 'bp_ann')
    os.makedirs(d, exist_ok=True)
    fp = os.path.join(d, uuid.uuid4().hex[:12] + '.json')
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(cfg, f)
    sc.render.use_stamp_note = True
    sc.render.stamp_note_text = json.dumps({'file': fp})
    sc.eevee.taa_render_samples = 16

    # --- Freestyle: 선 굵기 위계
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(140)
    fs.use_culling = False
    fs.use_smoothness = False
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    noline = bpy.data.collections['noline']

    def lineset(name, thick, vis='VISIBLE', types=(), alpha=1.0, dash=None):
        ls = fs.linesets.new(name)
        ls.select_by_visibility = True
        ls.visibility = vis
        ls.select_by_edge_types = True
        for t in ('silhouette', 'border', 'external_contour', 'crease', 'material_boundary', 'contour'):
            setattr(ls, 'select_' + t, t in types)
        ls.select_by_collection = True
        ls.collection = noline
        ls.collection_negation = 'EXCLUSIVE'
        st = ls.linestyle
        st.color = (1.0, 0.0, 0.0)
        st.alpha = alpha
        st.thickness = thick
        st.thickness_position = 'CENTER'
        st.caps = 'ROUND' if not dash else 'BUTT'
        st.chaining = 'PLAIN'
        st.use_same_object = False
        if dash:
            st.use_dashed_line = True
            st.dash1, st.gap1 = dash
        return ls

    if os.environ.get('C11_CUT') == 'board':
        # 판 컷: 28px 에서 남도록 선을 굵게, 숨은 선 (점선) 은 뺌
        lineset('detail', 4.0, 'VISIBLE', ('material_boundary', 'border'), alpha=0.75)
        lineset('sil', 7.0, 'VISIBLE', ('silhouette', 'contour'))
        lineset('outer', 16.0, 'VISIBLE', ('external_contour',))
        return
    lineset('hidden', 2.0, 'HIDDEN', ('silhouette', 'border', 'external_contour'), alpha=0.5, dash=(11, 8))
    lineset('detail', 2.4, 'VISIBLE', ('crease', 'material_boundary', 'border'))
    lineset('sil', 3.6, 'VISIBLE', ('silhouette', 'contour'))
    lineset('outer', 8.0, 'VISIBLE', ('external_contour',))
