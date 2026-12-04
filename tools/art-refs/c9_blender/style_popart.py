"""c11 그림체 키트 `popart` — 팝아트 · 1960년대 미국 코믹 인쇄 (Lichtenstein 'Whaam!' · 전쟁 만화).

Blender 는 색을 칠하지 않고 세 통로에 정보를 실어 보낸다 (style_pen 과 같은 방식):
- R = Freestyle 붓 먹선 (빨강으로 그림 -> 후처리가 선 덮임으로 읽음)
- G = 밝기 (해 x 그림자), 반짝 = 1.0
- B = 판 번호 PAL (idx / NPAL): 어느 인쇄 잉크 · 어떤 칠 방식인지 (4차에 15 -> 20 으로 늘림)
후처리(style_popart_post)가 판마다 납작한 원색 · 벤데이 점 · 먹 그늘 · 흰 반짝 줄로 바꾼다.

알아보는 점
- 바랜 원색 넷 (빨강 · 노랑 · 청 · 먹) + 신문지 크림
- 중간 톤은 고른 벤데이 점 (흰 물건 · 살 · 쇠), 가장 어두운 데는 먹으로 메움 (spot black)
- 굵기가 바뀌는 붓 먹선 (윤곽 굵게, 안쪽 가늘게)
- 뒤에 만화 효과 도형: 폭발 별 · 속도선 · 소리 선 (모델 쪽에서 burst() 등으로 만든다)
"""
import bpy, math
from mathutils import Vector
import rig
from rig import _nodes, _m, hex3, _MATS

# 판 번호 (post 와 같게)
PAL = {
    'red': 1, 'yellow': 2, 'blue': 3, 'cream': 4, 'black': 5,
    'metal': 6,      # 크림 위 청 점 -> 청 -> 먹
    'flesh': 7,      # 크림 위 빨강 점 (살 · 분홍)
    'ydots': 8,      # 크림 위 노랑 점
    'fx_y': 9, 'fx_r': 10, 'fx_w': 11, 'fx_k': 12,   # 효과 도형: 음영 없는 납작한 색
    'glow': 13,      # 빛 (노랑, 가운데 크림)
    'rdots': 14,     # 빨강 위 먹 점 (어두운 빨강 쇠)
    'fx_bd': 16, 'fx_rd': 17,   # 4차: 효과 도형 = 종이 위 큰 청 / 빨강 벤데이 점 (연기 구름 · 점 원판)
}
NPAL = 20.0
SOFT = set()
L_POP = Vector((-0.5, 0.85, 0.95)).normalized()


def _nearest(h):
    r, g, b = hex3(h) if isinstance(h, str) else h
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    if lum < 0.16:
        return 'black'
    if r > 0.6 and g > 0.55 and b < 0.4:
        return 'yellow'
    if r > 0.5 and g < 0.4:
        return 'red'
    if b > r and b > 0.35:
        return 'blue'
    if lum > 0.7:
        return 'cream'
    return 'metal'


def _emit(m, N, L, out, gsock, idx, gconst=None):
    cc = N.new('ShaderNodeCombineColor')
    cc.inputs[0].default_value = 0.0
    if gsock is not None:
        L.new(gsock, cc.inputs[1])
    else:
        cc.inputs[1].default_value = gconst
    cc.inputs[2].default_value = idx / NPAL
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(cc.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])


def toon(name, base, *a, pal=None, spec=0.0, soft=False, lift=0.0, **kw):
    """pal: PAL 키 (없으면 base 색에서 고름). spec: 반짝 (흰 줄 덩어리). lift: 밝기 더함."""
    if name in _MATS:
        return _MATS[name]
    pal = pal or _nearest(base)
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    if pal.startswith('fx_'):
        _emit(m, N, L, out, None, PAL[pal], 0.6)
    else:
        dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1)
        s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
        bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
        v = _m(N, L, 'ADD', _m(N, L, 'MULTIPLY', bw.outputs[0], 0.9), 0.06 + lift)
        if spec > 0:
            gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.22
            gs = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], gs.inputs[0])
            gbw = N.new('ShaderNodeRGBToBW'); L.new(gs.outputs[0], gbw.inputs[0])
            gk = _m(N, L, 'GREATER_THAN', gbw.outputs[0], 0.55 - 0.25 * spec)
            v = _m(N, L, 'MAXIMUM', v, gk)
        v = _m(N, L, 'MINIMUM', v, 1.0)
        _emit(m, N, L, out, v, PAL[pal])
    if soft:
        SOFT.add(name)
    _MATS[name] = m
    return m


def glow(name, color=None, core=None):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    # 화면을 향할수록 밝게 (가운데 크림)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.4
    v = _m(N, L, 'SUBTRACT', 1.0, lw.outputs['Facing'])
    _emit(m, N, L, out, v, PAL['glow'])
    _MATS[name] = m
    return m


finish_kw = {'no_outline': True}


def after_build(objs):
    col = bpy.data.collections.get('noline') or bpy.data.collections.new('noline')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    thin = bpy.data.collections.get('thin') or bpy.data.collections.new('thin')
    if thin.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(thin)
    for o in objs:
        if o.get('noline'):
            col.objects.link(o)
        mats = [s.name for s in o.data.materials if s]
        if mats and mats[0] in SOFT:
            for p in o.data.polygons:
                p.use_smooth = True
            md = o.modifiers.new('sub', 'SUBSURF')
            md.levels = 2; md.render_levels = 2


LINE = 11.0      # 윤곽 굵기 (1024 raw px)
CREASE = 5.0


def after_finish(cam):
    sc = bpy.context.scene
    key = bpy.data.objects.get('key')
    if key is not None:
        Lw = cam.rotation_quaternion.to_matrix() @ L_POP
        key.rotation_mode = 'QUATERNION'
        key.rotation_quaternion = (-Lw).to_track_quat('-Z', 'Y')
    # 그림자 없음: 떨어진 그림자가 쇠 주먹 · 얼굴을 먹으로 덮어 버려서 (먹은 재질 어둠만)
    for ld in bpy.data.lights:
        ld.use_shadow = False
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(128)
    fs.use_culling = False
    fs.use_smoothness = True
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)

    def lineset(name, thick, sil):
        ls = fs.linesets.new(name)
        ls.select_by_visibility = True
        ls.visibility = 'VISIBLE'
        ls.select_by_edge_types = True
        ls.select_silhouette = sil
        ls.select_border = sil
        ls.select_external_contour = sil
        ls.select_crease = not sil
        ls.select_material_boundary = not sil
        ls.select_by_collection = True
        ls.collection = bpy.data.collections['noline']
        ls.collection_negation = 'EXCLUSIVE'
        st = ls.linestyle
        st.color = (1.0, 0.0, 0.0)
        st.alpha = 1.0
        st.thickness = thick
        st.thickness_position = 'CENTER'
        st.caps = 'ROUND'
        st.chaining = 'PLAIN'
        st.use_same_object = True
        # 붓 획: 들어갈 때 가늘고 가운데 굵게, 끝에서 빠짐
        tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE')
        tm.mapping = 'CURVE'
        cv = tm.curve
        pts = cv.curves[0].points
        pts[0].location = (0.0, 0.35); pts[1].location = (1.0, 0.3)
        pts.new(0.2, 1.0); pts.new(0.75, 0.95)
        cv.update()
        tm.blend = 'MULTIPLY'
        nm = st.thickness_modifiers.new('jit', 'NOISE')
        nm.amplitude = thick * 0.25; nm.period = 40.0; nm.blend = 'ADD'
        st.use_split_length = True; st.split_length = 420.0
        st.use_length_min = True; st.length_min = 8.0
        return ls

    lineset('contour', LINE, True)
    lineset('crease', CREASE, False)


# ---------------------------------------------------------------- 효과 도형 (모델 쪽에서 부름)
def facing(view):
    """view=(고도°, 방위°) 카메라를 바라보는 평면 기저 (u 오른쪽, w 위, d 카메라 쪽)."""
    el, az = math.radians(view[0]), math.radians(view[1])
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    u = Vector((0, 0, 1)).cross(d).normalized()
    if u.length < 0.5:
        u = Vector((1, 0, 0))
    w = d.cross(u).normalized()
    return u, w, d
