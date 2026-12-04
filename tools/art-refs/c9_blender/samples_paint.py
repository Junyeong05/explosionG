"""c10 `paint` 샘플 모델: 독가스탑 (새로). 용암 웅덩이 · 성역은 weapons_c 그대로 (재질만 키트가 바꿈)."""
import math
from rig import toon, glow, box, cyl, torus, loft, chunk, limb, NAVY
from weapons import V
from weapons_a import ball


def blob(elems, mat, res=0.06, thresh=0.6, name='blob'):
    """메타볼 덩이 -> 메시 (서로 녹아 붙은 구름). elems: [((x,y,z), 반지름), ...]."""
    import bpy
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    for c, r in elems:
        e = mb.elements.new(); e.co = c; e.radius = r
    ob = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o2 = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o2)
    o2['outline'] = False
    return o2


def arm_gas():
    # 독가스탑: 돌 받침 위 땅딸막한 구리 탑 · 빛나는 통풍 틈 · 굴뚝, 굴뚝에서 솟은 독구름이 바닥으로 넓게 깔림
    import style_paint as SP
    stone = toon('stone', '#7d7a70', light='#b0aa96')
    stone2 = toon('stone2', '#5f5c56')
    metal = toon('metal', '#7a5e44', spec=0.5, light='#b08c60')
    verd = toon('verd', '#5a8a76', light='#9cc0a0')
    dark = toon('dark', '#3a3532')
    slot = glow('slot', '#a6c24e', core='#eef4c0')
    gas = SP.fog('gas', '#5f7e4a', core='#a8be7c', alpha=0.85)
    gas2 = SP.fog('gas2', '#526e44', core='#94ac6c', alpha=0.75)
    # 받침
    cyl(0.9, 0.18, (0, 0, 0.09), mat=stone2, n=8, smooth=False, bevel=0.03)
    cyl(0.72, 0.14, (0, 0, 0.25), mat=stone, n=8, smooth=False, bevel=0.03)
    # 탑 (아래 넓고 위 좁게) + 띠
    cyl(0.5, 0.86, (0, 0, 0.75), r2=0.36, mat=metal, n=14, bevel=0.02)
    for z, r in ((0.4, 0.52), (0.72, 0.45), (1.06, 0.39)):
        torus(r, 0.04, (0, 0, z), mat=verd, n=20, m=5)
    for k, ang in enumerate((-130, -90, -50)):
        a = math.radians(ang)
        box((0.07, 0.05, 0.2), (math.cos(a) * 0.47, math.sin(a) * 0.47, 0.56), rot=(0, 0, ang + 90),
            mat=slot, bevel=0, outline=False)
        box((0.06, 0.05, 0.18), (math.cos(a) * 0.415, math.sin(a) * 0.415, 0.89), rot=(0, 0, ang + 90),
            mat=slot, bevel=0, outline=False)
    # 갓 + 굴뚝
    cyl(0.44, 0.1, (0, 0, 1.22), r2=0.26, mat=verd, n=14, bevel=0.02)
    cyl(0.15, 0.26, (0, 0, 1.38), mat=dark, n=10)
    cyl(0.19, 0.05, (0, 0, 1.52), mat=metal, n=10)
    # 옆 관
    limb((0.44, -0.1, 0.5), (0.8, -0.24, 0.3), 0.07, 0.07, metal, n=8)
    cyl(0.1, 0.06, (0.84, -0.25, 0.28), axis='X', mat=dark, n=8)
    # 굴뚝에서 솟은 기둥 + 바닥에 넓게 깔린 구름 (메타볼로 녹아 붙은 한 덩이)
    plume = [((0.0, 0.0, 1.7), 0.34), ((0.14, 0.0, 1.98), 0.44), ((0.46, 0.02, 2.14), 0.48),
             ((0.82, 0.04, 2.16), 0.44), ((1.08, 0.04, 2.06), 0.34), ((0.3, 0.0, 2.4), 0.36),
             ((0.68, 0.02, 2.44), 0.34), ((-0.14, 0.0, 2.2), 0.3)]
    blob(plume, gas2, thresh=1.0, name='plume')
    ring = []
    for k in range(16):
        a = math.radians(k * 360 / 16)
        rr = 1.2 + 0.14 * math.sin(k * 2.3)
        ring.append(((math.cos(a) * rr, math.sin(a) * rr * 0.75, 0.2 + 0.05 * math.sin(k * 1.3)),
                     0.5 + 0.1 * math.cos(k * 1.7)))
    blob(ring, gas, name='ring')


WEAPONS = {
    'arm_gas': (arm_gas, (30, 16), NAVY),
}
