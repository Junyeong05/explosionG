"""c11 popart 샘플 모델: 급강하 폭격기 (Whaam! 제트) · 철권 고릴라 (POW 주먹) · 확성기 (소리 폭발).

형태: 1960년대 전쟁 · 모험 만화 — 날렵하고 각진 기계, 근육 덩어리 짐승, 큰 효과 도형.
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
효과 도형(폭발 별 · 속도선 · 소리 선)은 카메라를 보는 평면으로 물건 뒤에 둔다 (style_popart.facing).
"""
import math, random, os
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rivets, _link, NAVY
from weapons_a import _snap, _xf_new, ball, tube
import style_popart as SP


# ------------------------------------------------------------------ 효과 도형
def fxpoly(pts2, origin, view, mat, push=0.0, name='fx'):
    """카메라를 보는 평면 위 다각형 (pts2 = 화면 (오른쪽, 위) 좌표). push>0 이면 카메라에서 멀리."""
    u, w, d = SP.facing(view)
    o = Vector(origin) - d * push
    bm = bmesh.new()
    vs = [bm.verts.new(o + u * p[0] + w * p[1]) for p in pts2]
    c = bm.verts.new(o + u * (sum(p[0] for p in pts2) / len(pts2)) + w * (sum(p[1] for p in pts2) / len(pts2)))
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((c, a, b))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(d) < 0:
            f.normal_flip()
    ob = _link(bm, name, mat, smooth=False)
    return ob


def star(cx, cy, R, r, n, seed=0, jit=0.25, rot=0.0):
    """들쭉날쭉한 폭발 별 (화면 좌표)."""
    rnd = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = rot + math.pi * i / n
        rr = (R if i % 2 == 0 else r) * (1 + rnd.uniform(-jit, jit))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def burst(origin, view, R, r, n, seed=0, push=1.5, layers=('fx_y', 'fx_r'), k=0.62, cx=0.0, cy=0.0, rot=0.0):
    """겹친 폭발 별: 바깥 노랑 -> 안 빨강 (안쪽은 조금 앞)."""
    for i, p in enumerate(layers):
        s = k ** i
        fxpoly(star(cx, cy, R * s, r * s, n, seed + i * 7, rot=rot + i * 0.2), origin, view,
               toon('fx_' + p + str(i), '#000', pal=p), push=push - 0.05 * i, name='burst')


def speedlines(origin, view, lines, push=1.0, mat=None):
    """속도선: lines = [(x0, y, x1, 굵기)] 화면 좌표, 오른쪽 끝 굵고 왼쪽으로 가늘어짐."""
    mat = mat or toon('fx_k', '#000', pal='fx_k')
    for x0, y, x1, t in lines:
        fxpoly([(x0, y), (x1, y + t / 2), (x1, y - t / 2)], origin, view, mat, push=push, name='speed')


def arc(origin, view, cx, cy, R, t, a0, a1, mat, push=0.6, n=14):
    """굵은 호 (소리 선)."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        tt = t * math.sin(math.pi * i / n) ** 0.5 + 0.004
        pts.append((cx + math.cos(a) * (R + tt / 2), cy + math.sin(a) * (R + tt / 2)))
    for i in range(n, -1, -1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        tt = t * math.sin(math.pi * i / n) ** 0.5 + 0.004
        pts.append((cx + math.cos(a) * (R - tt / 2), cy + math.sin(a) * (R - tt / 2)))
    fxpoly(pts, origin, view, mat, push=push, name='arc')


# ===================================================================== 폭격기: Whaam! 제트
V_JET = (22, 18)


def arm_a_bomber():
    # 1950년대 후퇴익 제트 전폭기: 뾰족한 코 · 물방울 조종석 · 뒤로 젖힌 날개와 꼬리,
    # 날개 밑 폭탄 둘, 꼬리 불꽃. 뒤에 속도선, 오른쪽 아래로 떨어진 폭탄의 폭발 별
    hull_m = toon('hull', '#c8ccd0', pal='metal', spec=0.6)
    red = toon('red', '#d03a2a', pal='red', spec=0.4)
    yel = toon('yel', '#f0c83a', pal='yellow')
    blk = toon('blk', '#111', pal='black', spec=0.5)
    canopy = toon('canopy', '#3a70b0', pal='blue', spec=0.9)
    before = _snap()
    # 동체: 뾰족한 코 -> 굵은 가운데 -> 배기구
    loft([((1.75, 0, 0.0), 0.012, 0.012), ((1.45, 0, 0.0), 0.14, 0.13), ((1.0, 0, 0.02), 0.27, 0.25),
          ((0.3, 0, 0.04), 0.34, 0.32), ((-0.6, 0, 0.04), 0.32, 0.3), ((-1.35, 0, 0.06), 0.22, 0.22),
          ((-1.5, 0, 0.06), 0.2, 0.2)], hull_m, n=12, smooth=True)
    # 코 빨강 고깔 + 줄무늬 띠
    loft([((1.76, 0, 0.0), 0.012, 0.012), ((1.45, 0, 0.0), 0.145, 0.135), ((1.3, 0, 0.005), 0.19, 0.18)],
         red, n=12, smooth=True)
    for x, w in ((-0.95, 0.12), (-1.15, 0.06)):
        loft([((x - w / 2, 0, 0.05), 0.275, 0.27), ((x + w / 2, 0, 0.05), 0.275, 0.27)], red, n=12, smooth=True)
    # 공기 흡입구 (옆 검은 구멍)
    for s in (-1, 1):
        hull([(0.55, s * 0.2, -0.08), (0.95, s * 0.17, -0.04), (0.95, s * 0.24, 0.06), (0.55, s * 0.3, 0.1),
              (0.55, s * 0.24, -0.06)], blk)
    # 배기구
    cyl(0.18, 0.12, (-1.53, 0, 0.06), axis='X', mat=blk, n=12)
    # 물방울 조종석
    loft([((1.05, 0, 0.22), 0.02, 0.02), ((0.85, 0, 0.27), 0.14, 0.14), ((0.5, 0, 0.32), 0.16, 0.17),
          ((0.15, 0, 0.3), 0.12, 0.11), ((-0.1, 0, 0.26), 0.03, 0.03)], canopy, n=10, smooth=True)
    box((0.035, 0.32, 0.05), (0.64, 0, 0.45), mat=blk, bevel=0.0)
    # 후퇴익 (XY 평면, 젖힌 각)
    for s in (-1, 1):
        prism([(0.55, 0.0), (0.2, s * 0.25), (-0.45, s * 1.55), (-0.78, s * 1.58), (-0.55, s * 0.25),
               (-0.5, 0.0)], 0.06, hull_m, plane='XY', y=0.0, bevel=0.012)
        # 날개 끝 노랑
        prism([(-0.4, s * 1.42), (-0.45, s * 1.55), (-0.78, s * 1.58), (-0.73, s * 1.44)], 0.07, yel,
              plane='XY', y=0.0, bevel=0.006)
        # 수평 꼬리날개
        prism([(-1.05, 0), (-1.15, s * 0.2), (-1.42, s * 0.68), (-1.6, s * 0.68), (-1.5, s * 0.2),
               (-1.45, 0)], 0.04, hull_m, plane='XY', y=0.12, bevel=0.008)
        # 날개 밑 폭탄 (먹, 노랑 띠) + 걸이
        y = s * 0.78
        box((0.3, 0.04, 0.12), (-0.25, y, -0.08), mat=blk, bevel=0.0)
        loft([((0.28, y, -0.2), 0.012, 0.012), ((0.15, y, -0.2), 0.09, 0.09), ((-0.45, y, -0.2), 0.1, 0.1),
              ((-0.62, y, -0.2), 0.04, 0.04)], blk, n=10, smooth=True)
        loft([((0.06, y, -0.2), 0.096, 0.096), ((0.0, y, -0.2), 0.096, 0.096)], yel, n=10, smooth=True)
        for a in (0, 90):
            box((0.16, 0.012, 0.2), (-0.62, y, -0.2), rot=(a, 0, 0), mat=blk, bevel=0)
    # 수직 꼬리 (젖힌 상어 지느러미) + 빨강 끝
    prism([(-0.85, 0.15), (-1.15, 0.72), (-1.42, 0.74), (-1.5, 0.15)], 0.05, hull_m, bevel=0.01)
    prism([(-1.1, 0.62), (-1.15, 0.72), (-1.42, 0.74), (-1.4, 0.63)], 0.055, red, bevel=0.005)
    # 꼬리 불꽃 (뒤로 뻗는 혀)
    f1 = toon('flameY', '#000', pal='fx_y'); f2 = toon('flameR', '#000', pal='fx_r')
    for i, (m, L, W) in enumerate(((f2, 0.95, 0.34), (f1, 0.62, 0.22))):
        pts = [(-1.56, 0.06 + W * 0.5), (-1.56 - L * 0.4, 0.06 + W * 0.62), (-1.56 - L * 0.62, 0.06 + W * 0.2),
               (-1.56 - L, 0.06), (-1.56 - L * 0.55, 0.06 - W * 0.15), (-1.56 - L * 0.75, 0.06 - W * 0.55),
               (-1.56 - L * 0.3, 0.06 - W * 0.5), (-1.56, 0.06 - W * 0.5)]
        slab(pts, 0.1 - 0.03 * i, m, y=-0.02 * i, inset=0.2)
    # 기수를 조금 들고 화면 쪽으로 돌림
    Rr = Matrix.Rotation(math.radians(30), 4, 'X')        # 날개 윗면이 보이게 기울여 돎
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Rr)
    _xf_new(before, ry=-12, rz=-6)
    # 뒤: 속도선 (왼쪽으로) + 오른쪽 아래 폭발 별
    o = (0, 0, 0)
    if os.environ.get('C11_CUT') == 'board':     # 판 컷: 제트만 (속도선 · 폭발 별 뺌)
        return
    speedlines(o, V_JET, [(-2.45, 0.42, -1.0, 0.07), (-2.6, 0.12, -1.3, 0.08), (-2.3, -0.2, -1.1, 0.07),
                          (-2.2, 0.7, -1.2, 0.05)], push=1.2)
    burst(o, V_JET, 1.15, 0.66, 11, seed=3, push=2.0, cx=0.35, cy=0.0)


# ===================================================================== 철권 고릴라
V_GOR = (8, 20)


def scr(p, view):
    u, w, d = SP.facing(view)
    return u.dot(Vector(p)), w.dot(Vector(p))


def blob(c, r, mat, n=12, rings=7, name='blob', **kw):
    """타원 덩어리 (근육 · 몸통): 낮은 면 수 + 매끈 음영 -> 후처리에서 둥근 색 띠."""
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r[2]), math.sin(t) * r[0], math.sin(t) * r[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, name=name, **kw)


def arm_su_gorilla():
    # 몸을 튼 고릴라가 먼 팔로 쇠 장갑 주먹을 앞으로 내지름 (가까운 팔은 주먹으로 땅을 짚음).
    # 얼굴이 보이게 3/4: 정수리 볏 · 두꺼운 눈두덩 · 노랑 눈 · 포효하는 빨강 입과 송곳니.
    # 털 = 만화식 검정 (먹 + 청 윤기), 얼굴 · 가슴 · 손발 = 쇠 점, 장갑 = 빨강 칠 + 쇠 + 노랑 리벳. 주먹 뒤 POW 별
    fur = toon('fur', '#111', pal='black')
    skin = toon('skin', '#888', pal='metal', lift=0.1)
    mouth = toon('mouth', '#c03030', pal='red')
    teeth = toon('teeth', '#eee', pal='cream', lift=0.2)
    eye = glow('eye', '#ffd040')
    steel = toon('steel', '#c8ccd0', pal='metal', spec=0.7, lift=0.16)
    gred = toon('gred', '#d03a2a', pal='red', spec=0.5, lift=0.12)
    gyel = toon('gyel', '#f0c83a', pal='yellow', spec=0.4, lift=0.2)
    sm = dict(smooth=True)
    # 몸통 덩어리: 가슴 · 등 혹 · 엉덩이
    blob((0.0, 0, 1.0), (0.55, 0.5, 0.52), fur)
    blob((0.3, 0, 1.08), (0.36, 0.46, 0.42), fur)
    blob((-0.12, 0, 1.4), (0.44, 0.4, 0.3), fur)
    blob((-0.42, 0, 0.68), (0.36, 0.36, 0.3), fur)
    blob((0.52, 0, 1.0), (0.16, 0.38, 0.32), skin, n=10, rings=6)          # 가슴 판
    # 머리 (만화식으로 조금 크게, 높이 앞으로): 원점 기준으로 만들고 옮겨 키움
    hb = _snap()
    blob((0, 0, 0), (0.25, 0.26, 0.24), fur)
    hull([(-0.08, -0.05, 0.32), (-0.08, 0.05, 0.32), (-0.3, 0, 0.16), (0.14, 0, 0.14), (-0.14, 0, 0.04)], fur)
    blob((0.22, 0, -0.1), (0.15, 0.21, 0.15), skin, n=10, rings=6)          # 주둥이
    box((0.17, 0.5, 0.1), (0.19, 0, 0.08), rot=(0, -14, 0), mat=fur, bevel=0.03)   # 눈두덩
    for k in (-1, 1):
        box((0.05, 0.11, 0.06), (0.25, k * 0.12, 0.0), mat=eye, bevel=0.0)
        cyl(0.03, 0.02, (0.36, k * 0.05, -0.06), axis='X', mat=fur, n=6)
    # 포효: 벌린 입 (빨강) + 아래턱 + 송곳니
    box((0.16, 0.3, 0.17), (0.29, 0, -0.25), mat=mouth, bevel=0.015)
    chunk((0.24, 0, -0.38), (0.22, 0.3, 0.1), skin, top=(1.0, 1.0), bot=(0.8, 0.8))
    for k in (-1, 1):
        hull([(0.34, k * 0.1, -0.16), (0.38, k * 0.135, -0.16), (0.37, k * 0.115, -0.3)], teeth)
        hull([(0.33, k * 0.06, -0.33), (0.37, k * 0.095, -0.33), (0.36, k * 0.075, -0.22)], teeth)
    _xf_new(hb, loc=(0.76, 0, 1.76), s=1.35)
    # 가까운 팔: 주먹으로 땅 짚기
    blob((0.2, -0.48, 1.26), (0.28, 0.26, 0.28), fur)
    limb((0.2, -0.52, 1.22), (0.22, -0.74, 0.7), 0.25, 0.2, fur, n=10, **sm)
    limb((0.22, -0.74, 0.7), (0.42, -0.7, 0.14), 0.2, 0.16, fur, n=10, **sm)
    chunk((0.46, -0.7, 0.09), (0.28, 0.26, 0.18), skin, **sm)
    # 다리 (짧고 굵게)
    for s in (-1, 1):
        limb((-0.42, s * 0.28, 0.7), (-0.12, s * 0.42, 0.4), 0.24, 0.18, fur, n=10, **sm)
        limb((-0.12, s * 0.42, 0.4), (-0.3, s * 0.42, 0.08), 0.17, 0.13, fur, n=10, **sm)
        chunk((-0.2, s * 0.42, 0.06), (0.38, 0.22, 0.12), skin, top=(0.8, 0.9), **sm)
    # 털 술 (등 · 어깨 · 팔꿈치)
    for (x, y, z, ang, L) in ((0.12, -0.84, 0.74, -170, 0.18), (0.1, -0.8, 0.86, 170, 0.16),
                              (0.05, -0.32, 1.66, 110, 0.2), (-0.25, -0.3, 1.62, 140, 0.2),
                              (-0.52, -0.28, 1.32, 165, 0.18), (-0.72, -0.25, 0.8, 200, 0.16)):
        a = math.radians(ang)
        hull([(x, y - 0.06, z), (x, y + 0.06, z), (x + 0.06 * math.sin(a), y, z - 0.06 * math.cos(a)),
              (x + math.cos(a) * L, y, z + math.sin(a) * L)], fur)
    # 먼 팔: 어깨 -> 위팔 -> 장갑 -> 큰 세운 주먹 (앞으로)
    Y = 0.5
    blob((0.3, 0.48, 1.32), (0.28, 0.26, 0.28), fur)
    limb((0.32, Y, 1.3), (0.8, Y - 0.05, 0.9), 0.25, 0.2, fur, n=10, **sm)
    loft([((0.76, Y - 0.05, 0.9), 0.21, 0.21), ((1.3, Y - 0.15, 0.9), 0.25, 0.25)], gred, n=12, smooth=True)
    loft([((1.2, Y - 0.13, 0.9), 0.28, 0.28), ((1.3, Y - 0.15, 0.9), 0.28, 0.28)], steel, n=12, smooth=True)
    F = (1.62, Y - 0.17, 0.9)
    # 주먹 = 모따기한 덩어리 하나 (선이 엉키지 않게) + 손가락 홈 (선 없는 먹 줄) + 엄지 + 손등 빨강 판
    chunk(F, (0.52, 0.62, 0.6), steel, top=(0.9, 0.92), bot=(0.92, 0.9), bevel=0.07)
    for dz in (-0.14, 0.0, 0.14):
        o = box((0.03, 0.5, 0.022), (F[0] + 0.262, F[1], F[2] + dz), mat=toon('groove', '#111', pal='black'), bevel=0)
        o['noline'] = True
    chunk((F[0] + 0.06, F[1] - 0.3, F[2] + 0.13), (0.34, 0.1, 0.15), steel, bevel=0.03)    # 엄지
    yf = F[1] - 0.315
    hull([(F[0] - 0.2, yf, F[2] + 0.2), (F[0] + 0.12, yf, F[2] + 0.18), (F[0] + 0.12, yf, F[2] - 0.22),
          (F[0] - 0.2, yf, F[2] - 0.2), (F[0] - 0.2, yf + 0.05, F[2] + 0.2), (F[0] + 0.12, yf + 0.05, F[2] + 0.18),
          (F[0] + 0.12, yf + 0.05, F[2] - 0.22), (F[0] - 0.2, yf + 0.05, F[2] - 0.2)], gred)
    for (dx, dz) in ((-0.15, -0.15), (0.07, -0.17), (-0.15, 0.0), (0.07, 0.0)):
        o = cyl(0.03, 0.03, (F[0] + dx, yf - 0.02, F[2] + dz), axis='Y', mat=gyel, n=8)
        o['noline'] = True
    # 뒤: POW 폭발 별 (주먹 뒤, 판 컷은 뺌)
    cx, cy = scr(F, V_GOR)
    if os.environ.get('C11_CUT') != 'board':
        burst((0, 0, 0), V_GOR, 0.8, 0.46, 11, seed=11, push=2.6, cx=cx + 0.12, cy=cy + 0.05)


# ===================================================================== 확성기
V_MEG = (10, 32)


def arm_s_megaphone():
    # 군용 확성기: 빨강 나팔 (안은 먹 + 크림 진동판) · 쇠 테 · 검은 몸통과 권총 손잡이 · 노랑 띠.
    # 앞에 들쭉날쭉한 소리 폭발 + 굵은 소리 호 셋
    red = toon('red', '#d03a2a', pal='red', spec=0.5)
    inner = toon('inner', '#3a70b0', pal='blue', lift=0.2)
    steel = toon('steel', '#c8ccd0', pal='metal', spec=0.7)
    blk = toon('blk', '#111', pal='black', spec=0.4)
    yel = toon('yel', '#f0c83a', pal='yellow')
    cream = toon('cream', '#eee', pal='cream')
    # 나팔: 바깥 빨강, 안 먹 (조금 작은 안쪽 원뿔)
    loft([((-0.1, 0, 0), 0.2, 0.2), ((0.5, 0, 0), 0.36, 0.36), ((1.05, 0, 0), 0.62, 0.62)], red, n=16,
         smooth=True, cap=False)
    loft([((1.04, 0, 0), 0.585, 0.585), ((0.45, 0, 0), 0.3, 0.3), ((0.2, 0, 0), 0.18, 0.18)], inner, n=16,
         smooth=True)
    torus(0.615, 0.04, (1.05, 0, 0), rot=(0, 90, 0), mat=steel, n=24, m=6)
    cyl(0.2, 0.02, (0.3, 0, 0), axis='X', mat=cream, n=12)
    # 띠
    loft([((0.18, 0, 0), 0.27, 0.27), ((0.3, 0, 0), 0.31, 0.31)], yel, n=16, smooth=True)
    # 뒤 몸통 (구동부) + 뚜껑
    loft([((-0.62, 0, 0), 0.21, 0.21), ((-0.55, 0, 0), 0.25, 0.25), ((-0.12, 0, 0), 0.25, 0.25),
          ((-0.05, 0, 0), 0.21, 0.21)], blk, n=14, smooth=True)
    cyl(0.14, 0.06, (-0.65, 0, 0), axis='X', mat=steel, n=12)
    for x in (-0.48, -0.36, -0.24):
        loft([((x - 0.015, 0, 0), 0.258, 0.258), ((x + 0.015, 0, 0), 0.258, 0.258)], steel, n=14, smooth=True)
    # 권총 손잡이 + 방아쇠 + 방아쇠울
    prism([(-0.42, -0.18), (-0.22, -0.18), (-0.3, -0.72), (-0.52, -0.72)], 0.16, blk, bevel=0.03)
    prism([(-0.2, -0.24), (-0.14, -0.24), (-0.16, -0.38), (-0.2, -0.38)], 0.05, steel, bevel=0.01)
    tube([(-0.05, -0.2), (-0.04, -0.36), (-0.12, -0.46), (-0.24, -0.45)], [0.022] * 4, steel, n=6)
    # 어깨끈 고리
    torus(0.06, 0.016, (-0.4, 0, 0.27), rot=(90, 0, 0), mat=steel, n=10, m=5)
    # 앞: 소리 폭발 별 + 소리 호
    o = (0, 0, 0)
    burst(o, V_MEG, 1.05, 0.62, 13, seed=21, push=1.8, cx=1.45, cy=0.05)
    k = toon('fx_k', '#000', pal='fx_k')
    for i, R in enumerate((0.95, 1.25, 1.55)):
        arc(o, V_MEG, 0.6, 0.0, R, 0.09 - 0.015 * i, -38, 38, k, push=0.6)


# ===================================================================== 4차 (12-05): 딱 맞는 무기 넷 + 판 컷
# 카드 컷 = 무기마다 다른 만화 뒤 도형 (폭발 별 · 점 구름 · 만화 칸 · 점 원판)
# 판 컷 (C11_CUT=board) = 대상만 + 몸에 붙은 작은 효과 (불씨 · 배기 · 포구 불), 큰 뒤 도형 없음
import os
BOARD = os.environ.get('C11_CUT') == 'board'


def cloud(cx, cy, rx, ry, bumps, seed=0, depth=0.22, k=4):
    """뭉게 구름 (화면 좌표): 타원 둘레에 둥근 혹 bumps 개."""
    rnd = random.Random(seed)
    pts = []
    for i in range(bumps):
        a0 = 2 * math.pi * i / bumps
        a1 = 2 * math.pi * (i + 1) / bumps
        h = depth * (1 + rnd.uniform(-0.3, 0.3))
        for j in range(k + 1):
            t = j / k
            a = a0 + (a1 - a0) * t
            bulge = 1 + h * math.sin(math.pi * t)
            pts.append((cx + math.cos(a) * rx * bulge, cy + math.sin(a) * ry * bulge))
    return pts


def disc2(cx, cy, r, n=40):
    return [(cx + math.cos(2 * math.pi * i / n) * r, cy + math.sin(2 * math.pi * i / n) * r) for i in range(n)]


def turn_new(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


# ===================================================================== 로켓 런처
V_RKT = (12, 24)


def arm_rocket():
    """어깨 로켓 발사기 (쇠 점 · 빨강 테 · 노랑 띠 · 먹 손잡이) 가 쏨: 빨강 로켓 + 빨강/크림 줄무늬 꼬리.
    카드 컷은 앞에 WHAAM 폭발 별, 판 컷은 포구 불 · 뒤 불만."""
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.6)
    red = toon('red', '#d03a2a', pal='red', spec=0.5)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.3)
    blk = toon('blk', '#111', pal='black', spec=0.4)
    blue = toon('blue', '#3a70b0', pal='blue', spec=0.6)
    before = _snap()
    # 발사관: 뒤 나팔 (먹) -> 관 (쇠) -> 앞 빨강 테
    loft([((-1.25, 0, 0), 0.26, 0.26), ((-1.05, 0, 0), 0.2, 0.2), ((-0.95, 0, 0), 0.17, 0.17)], blk, n=16,
         smooth=True, cap=False)
    loft([((-1.24, 0, 0), 0.23, 0.23), ((-0.98, 0, 0), 0.12, 0.12)], toon('hole', '#111', pal='fx_k'), n=16,
         smooth=True)
    loft([((-0.96, 0, 0), 0.165, 0.165), ((0.85, 0, 0), 0.165, 0.165)], metal, n=16, smooth=True)
    for x in (-0.7, 0.35):
        loft([((x, 0, 0), 0.175, 0.175), ((x + 0.12, 0, 0), 0.175, 0.175)], yel, n=16, smooth=True)
    loft([((0.82, 0, 0), 0.2, 0.2), ((1.0, 0, 0), 0.2, 0.2)], red, n=16, smooth=True)
    # 어깨 받침 · 손잡이 둘 · 방아쇠울 · 조준기
    chunk((-0.4, 0, -0.22), (0.4, 0.14, 0.14), blk, bevel=0.02)
    prism([(-0.12, -0.12), (0.04, -0.12), (0.0, -0.5), (-0.16, -0.5)], 0.12, blk, bevel=0.02)
    prism([(0.42, -0.12), (0.56, -0.12), (0.52, -0.42), (0.38, -0.42)], 0.11, blk, bevel=0.02)
    tube([(0.06, -0.16), (0.1, -0.3), (0.0, -0.36), (-0.06, -0.3)], [0.018] * 4, metal, n=6)
    box((0.3, 0.08, 0.16), (0.0, -0.12, 0.24), mat=yel, bevel=0.02)
    box((0.06, 0.06, 0.12), (0.62, 0, 0.24), mat=blk, bevel=0.01)
    box((0.06, 0.06, 0.1), (-0.32, 0, 0.23), mat=blk, bevel=0.01)
    # 로켓 (나가는 중): 빨강 몸 · 먹 코 · 노랑 날개
    rx = 1.12 if BOARD else 1.3
    TA = -28 if BOARD else -24          # 발사관을 오른쪽 위로 든 각
    loft([((rx, 0, 0), 0.1, 0.1), ((rx + 0.45, 0, 0), 0.13, 0.13), ((rx + 0.55, 0, 0), 0.12, 0.12)], red, n=12,
         smooth=True)
    loft([((rx + 0.55, 0, 0), 0.12, 0.12), ((rx + 0.75, 0, 0), 0.06, 0.06), ((rx + 0.82, 0, 0), 0.01, 0.01)], blue,
         n=12, smooth=True)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        prism([(rx - 0.05, 0.0), (rx + 0.18, 0.0), (rx + 0.05, 0.2), (rx - 0.1, 0.22)], 0.025, yel,
              plane='XZ', bevel=0, loc=(0, 0, 0), rot=(a, 0, 0))
    # 발사관을 들어 올림 (오른쪽 위로)
    turn_new(before, Matrix.Diagonal(Vector((1.0, 1.4, 1.4, 1.0))))    # 굵게 (작게 봐도 통이 읽히게)
    turn_new(before, Matrix.Rotation(math.radians(TA), 4, 'Y'))
    u, w, dd = SP.facing(V_RKT)
    o = (0, 0, 0)
    fy, fr, fw = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fw', '#000', pal='fx_w')
    mz = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((1.02, 0, 0)), V_RKT)
    rt = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((rx - 0.05, 0, 0)), V_RKT)
    bk = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((-1.28, 0, 0)), V_RKT)
    # 줄무늬 꼬리: 포구 -> 로켓 꼬리, 빨강 / 크림 번갈아 (가운데로 갈수록 굵게)
    n = 4 if BOARD else 6
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0 = (mz[0] + (rt[0] - mz[0]) * t0, mz[1] + (rt[1] - mz[1]) * t0)
        p1 = (mz[0] + (rt[0] - mz[0]) * t1, mz[1] + (rt[1] - mz[1]) * t1)
        h0, h1 = 0.08 + 0.07 * t0, 0.08 + 0.07 * t1
        fxpoly([(p0[0], p0[1] + h0), (p1[0], p1[1] + h1), (p1[0], p1[1] - h1), (p0[0], p0[1] - h0)], o, V_RKT,
               fr if i % 2 == 0 else fw, push=-0.3, name='trail')
    # 뒤 불 (발사관 뒤로 뿜음)
    fxpoly(star(bk[0] - 0.12, bk[1], 0.34, 0.17, 7, seed=4, rot=0.3), o, V_RKT, fy, push=0.4, name='blast')
    fxpoly(star(bk[0] - 0.08, bk[1], 0.2, 0.1, 7, seed=5, rot=0.5), o, V_RKT, fr, push=0.35, name='blast')
    if BOARD:
        fxpoly(star(mz[0] + 0.08, mz[1], 0.3, 0.15, 8, seed=6), o, V_RKT, fy, push=0.5, name='flash')
    else:
        # WHAAM: 로켓 코 앞 큰 폭발 별 (노랑 -> 빨강 -> 크림 속)
        tip = scr(Matrix.Rotation(math.radians(TA), 3, 'Y') @ Vector((rx + 1.25, 0, 0)), V_RKT)
        burst(o, V_RKT, 0.9, 0.5, 12, seed=31, push=1.6, cx=tip[0], cy=tip[1],
              layers=('fx_y', 'fx_r', 'fx_w'), k=0.6)


# ===================================================================== TNT 상자
V_TNT = (20, 32)


def _letter(ch, x0, z0, h, t, y, mat):
    """판 글자 (모난 막대). 왼쪽 아래 (x0, z0), 높이 h, 획 t, 면 y."""
    w = h * 0.72
    if ch == 'T':
        box((w, 0.03, t), (x0 + w / 2, y, z0 + h - t / 2), mat=mat, bevel=0)
        box((t, 0.03, h - t), (x0 + w / 2, y, z0 + (h - t) / 2), mat=mat, bevel=0)
    elif ch == 'N':
        box((t, 0.03, h), (x0 + t / 2, y, z0 + h / 2), mat=mat, bevel=0)
        box((t, 0.03, h), (x0 + w - t / 2, y, z0 + h / 2), mat=mat, bevel=0)
        L = math.hypot(w - t, h)
        ang = math.degrees(math.atan2(h, w - t))
        box((t * 1.1, 0.03, L), (x0 + w / 2, y, z0 + h / 2), rot=(0, -(90 - ang), 0), mat=mat, bevel=0)
    return w


def arm_tr_tnt():
    """나무 TNT 상자 (노랑 판 · 먹 모서리대 · 빨강 판 글자) + 위 다이너마이트 셋 + 불붙은 심지.
    카드 컷은 뒤에 벤데이 점 연기 구름 (폭발 별 아님), 판 컷은 심지 불씨만."""
    wood = toon('wood', '#f0c83a', pal='yellow')
    batt = toon('batt', '#111', pal='black', spec=0.3)
    red = toon('red', '#d03a2a', pal='red', spec=0.4)
    cream = toon('cream', '#eee', pal='cream', lift=0.1)
    seam = toon('seam', '#111', pal='fx_k')
    W, D, H = 1.3, 0.85, 0.85
    box((W, D, H), (0, 0, H / 2), mat=wood, bevel=0.015)
    # 판자 틈 (앞 · 옆 · 위)
    for z in (H / 3, 2 * H / 3):
        o = box((W - 0.06, 0.012, 0.018), (0, -D / 2 - 0.004, z), mat=seam, bevel=0); o['noline'] = True
        o = box((0.012, D - 0.06, 0.018), (W / 2 + 0.004, 0, z), mat=seam, bevel=0); o['noline'] = True
    for y in (-D / 6, D / 6):
        o = box((W - 0.06, 0.018, 0.012), (0, y, H + 0.004), mat=seam, bevel=0); o['noline'] = True
    # 모서리대 (먹, 세로 넷 + 위 테)
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            box((0.1, 0.1, H + 0.02), (x, y, H / 2), mat=batt, bevel=0.01)
    for y in (-D / 2, D / 2):
        box((W, 0.1, 0.08), (0, y, H - 0.03), mat=batt, bevel=0.01)
    for x in (-W / 2, W / 2):
        box((0.1, D, 0.08), (x, 0, H - 0.03), mat=batt, bevel=0.01)
    # 앞 판 글자 TNT (빨강)
    h, t = 0.4, 0.1
    x = -0.46
    for ch in 'TNT':
        x += _letter(ch, x, 0.17, h, t, -D / 2 - 0.02, red) + 0.06
    # 위: 다이너마이트 셋 (빨강 막대, 크림 끝) 을 묶은 끈
    for i, (yy, zz) in enumerate(((-0.15, 0.0), (0.0, 0.0), (0.15, 0.0), (-0.075, 0.13), (0.075, 0.13))):
        loft([((-0.42, yy, H + 0.09 + zz), 0.07, 0.07), ((0.42, yy, H + 0.09 + zz), 0.07, 0.07)], red, n=10,
             smooth=True)
        cyl(0.07, 0.02, (0.43, yy, H + 0.09 + zz), axis='X', mat=cream, n=10)
    for xx in (-0.22, 0.22):
        loft([((xx - 0.03, 0, H + 0.15), 0.23, 0.17), ((xx + 0.03, 0, H + 0.15), 0.23, 0.17)], batt, n=10,
             smooth=True)
    # 심지: 가운데 막대 끝에서 굽어 올라감
    pts = [(0.44, 0.0, H + 0.22), (0.62, 0.0, H + 0.36), (0.6, 0.0, H + 0.6), (0.78, 0.0, H + 0.78)]
    for p, q in zip(pts, pts[1:]):
        limb(p, q, 0.02, 0.02, batt, n=6)
    tip = pts[-1]
    o = (0, 0, 0)
    fy, fr, fw = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fw', '#000', pal='fx_w')
    cx, cy = scr(tip, V_TNT)
    fxpoly(star(cx, cy, 0.34, 0.12, 9, seed=8, jit=0.35), o, V_TNT, fy, push=-0.4, name='spark')
    fxpoly(star(cx, cy, 0.17, 0.07, 7, seed=9, jit=0.3), o, V_TNT, fw, push=-0.45, name='spark')['noline'] = True
    if not BOARD:
        # 뒤: 벤데이 점 연기 구름 둘 (청 점) + 작은 빨강 불꽃 혀 몇
        fxpoly(cloud(0.1, 0.35, 1.0, 0.72, 9, seed=3, depth=0.25), o, V_TNT, toon('smoke', '#000', pal='fx_bd'),
               push=1.6, name='cloud')
        fxpoly(cloud(0.55, 0.95, 0.5, 0.36, 7, seed=5, depth=0.3), o, V_TNT, toon('smoke2', '#000', pal='fx_bd'),
               push=1.7, name='cloud')


# ===================================================================== 오토바이 (초퍼)
V_BK = (8, 14)


def arm_c_bikers():
    """초퍼 오토바이가 몸을 눕혀 돎: 길게 뻗은 앞 포크 · 빨강 물방울 탱크 (노랑 줄) · 쇠 엔진 · 먹 실루엣 탄 사람.
    카드 컷은 기운 노랑 만화 칸 + 속도선 + 배기 별, 판 컷은 배기 불만."""
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.7)
    red = toon('red', '#d03a2a', pal='red', spec=0.6)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.3)
    tyre = toon('tyre', '#111', pal='black', spec=0.2)
    rider = toon('rider', '#111', pal='black', spec=0.35)
    jacket = toon('jacket', '#3a70b0', pal='blue', spec=0.5)
    helm = toon('helm', '#f0c83a', pal='yellow', spec=0.6)
    blue = rider
    lamp = glow('lamp', '#ffd040')
    before = _snap()
    # 바퀴: 뒤 굵게, 앞 가늘게 크게
    torus(0.3, 0.11, (-0.95, 0, 0.41), rot=(90, 0, 0), mat=tyre, n=24, m=8)
    annulus_f = [(-0.95 + math.cos(math.radians(a)) * 0.47, 0.41 + math.sin(math.radians(a)) * 0.47)
                 for a in range(20, 181, 16)]
    prism(annulus_f + [(x0 * 0.8 + (-0.95) * 0.2, z0 * 0.8 + 0.41 * 0.2) for x0, z0 in annulus_f[::-1]], 0.26,
          red, bevel=0.01)                                                                        # 뒤 흙받이 (빨강)
    cyl(0.2, 0.12, (-0.95, 0, 0.41), axis='Y', mat=metal, n=18)
    torus(0.33, 0.06, (1.3, 0, 0.39), rot=(90, 0, 0), mat=tyre, n=24, m=6)
    cyl(0.08, 0.08, (1.3, 0, 0.39), axis='Y', mat=metal, n=10)
    for k in range(8):
        a = math.radians(k * 22.5)
        o = limb((1.3, 0, 0.39), (1.3 + math.cos(a) * 0.28, 0, 0.39 + math.sin(a) * 0.28), 0.008, 0.008, metal, n=4)
        o['noline'] = True
    # 앞 포크 (길게 누운) · 핸들 (높이 솟은 손잡이) · 전조등
    for y in (-0.08, 0.08):
        limb((0.52, y, 1.02), (1.3, y, 0.39), 0.035, 0.03, metal, n=6, smooth=True)
    cyl(0.08, 0.16, (0.5, 0, 1.04), rot=(0, 40, 0), mat=metal, n=10)
    for s in (-1, 1):
        limb((0.48, 0.05 * s, 1.1), (0.42, 0.18 * s, 1.5), 0.022, 0.022, metal, n=6)
        limb((0.42, 0.18 * s, 1.5), (0.28, 0.36 * s, 1.52), 0.022, 0.022, metal, n=6)
        limb((0.28, 0.36 * s, 1.52), (0.16, 0.38 * s, 1.5), 0.034, 0.034, tyre, n=6)
    cyl(0.1, 0.1, (0.68, 0, 0.98), axis='X', mat=metal, n=14)
    cyl(0.085, 0.02, (0.74, 0, 0.98), axis='X', mat=lamp, n=14, smooth=False)
    # 뼈대 · 엔진 (쇠, V 자 실린더) · 탱크 · 안장 · 등받이 막대
    limb((0.5, 0, 1.0), (0.1, 0, 0.36), 0.04, 0.04, metal, n=6)
    limb((0.1, 0, 0.36), (-0.95, 0, 0.41), 0.035, 0.035, metal, n=6)
    limb((0.45, 0, 1.0), (-0.45, 0, 0.82), 0.035, 0.035, metal, n=6)
    chunk((-0.05, 0, 0.42), (0.42, 0.24, 0.26), metal, bevel=0.02)
    for a in (-28, 28):
        o0 = Vector((-0.05, 0, 0.5))
        dvec = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        p1 = o0 + dvec * 0.36
        cyl(0.11, 0.34, tuple((o0 + p1) / 2), rot=(0, a, 0), mat=metal, n=12)
        for k in range(3):
            q = o0 + dvec * (0.12 + 0.09 * k)
            cyl(0.14, 0.025, tuple(q), rot=(0, a, 0), mat=tyre, n=12, smooth=False)
    loft([((-0.2, 0, 0.88), 0.05, 0.05), ((0.0, 0, 0.95), 0.2, 0.16), ((0.3, 0, 1.0), 0.19, 0.16),
          ((0.5, 0, 1.02), 0.06, 0.06)], red, n=14, smooth=True)                                   # 물방울 탱크
    for s in (-1, 1):
        prism([(-0.05, 0.94), (0.38, 1.02), (0.44, 0.97), (0.0, 0.88)], 0.02, yel, y=0.17 * s, bevel=0)
    loft([((-0.75, 0, 0.82), 0.12, 0.04), ((-0.45, 0, 0.78), 0.17, 0.06), ((-0.15, 0, 0.84), 0.12, 0.05)], tyre,
         n=12, smooth=True)                                                                         # 안장
    limb((-0.8, 0, 0.82), (-0.88, 0, 1.38), 0.025, 0.025, metal, n=6)                              # 등받이 막대
    # 배기관 둘 (앞 -> 뒤로 길게, 카메라 쪽)
    for k, z in enumerate((0.3, 0.44)):
        limb((-0.05, -0.18, z + 0.12), (-0.3, -0.24, z), 0.04, 0.04, metal, n=8)
        limb((-0.3, -0.24, z), (-1.25, -0.26, z + 0.05 + 0.04 * k), 0.04, 0.05, metal, n=8)
    # 탄 사람: 먹 실루엣 (헬멧 · 몸 · 팔 뻗어 핸들), 청 바지 다리 앞으로
    limb((-0.42, 0, 0.92), (-0.36, 0, 1.38), 0.19, 0.17, jacket, n=10, smooth=True, sq=(1.0, 1.25))
    ball((-0.32, 0, 1.6), 0.16, helm)
    box((0.08, 0.22, 0.06), (-0.2, 0, 1.6), mat=yel, bevel=0.02)                                   # 고글
    for s in (-1, 1):
        limb((-0.33, 0.16 * s, 1.36), (-0.02, 0.3 * s, 1.36), 0.07, 0.06, jacket, n=8, smooth=True)
        limb((-0.02, 0.3 * s, 1.36), (0.16, 0.37 * s, 1.49), 0.06, 0.05, jacket, n=8, smooth=True)
        limb((-0.45, 0.12 * s, 0.9), (0.05, 0.18 * s, 0.86), 0.09, 0.08, blue, n=8, smooth=True)
        limb((0.05, 0.18 * s, 0.86), (0.35, 0.2 * s, 0.5), 0.075, 0.065, blue, n=8, smooth=True)
        chunk((0.4, 0.2 * s, 0.45), (0.18, 0.1, 0.1), tyre)
    # 몸을 눕힘 (돌기) + 조금 앞으로
    turn_new(before, Matrix.Rotation(math.radians(16), 4, 'X'))
    o = (0, 0, 0)
    fy, fr, fk = toon('fy', '#000', pal='fx_y'), toon('fr', '#000', pal='fx_r'), toon('fk', '#000', pal='fx_k')
    R16 = Matrix.Rotation(math.radians(16), 3, 'X')
    ex = scr(R16 @ Vector((-1.3, -0.26, 0.38)), V_BK)
    fxpoly(star(ex[0] - 0.12, ex[1], 0.3 if BOARD else 0.42, 0.14 if BOARD else 0.2, 8, seed=12, rot=0.2), o, V_BK,
           fy, push=-0.2 if BOARD else 0.6, name='exhaust')
    fxpoly(star(ex[0] - 0.08, ex[1], 0.17 if BOARD else 0.24, 0.08 if BOARD else 0.11, 7, seed=13), o, V_BK, fr,
           push=-0.25 if BOARD else 0.55, name='exhaust')
    if not BOARD:
        # 기운 노랑 만화 칸 (먹 테는 붓 선이 그림) + 왼쪽 속도선
        c, s_ = math.cos(math.radians(-7)), math.sin(math.radians(-7))
        pw, ph = 1.45, 1.05
        rect = [(-pw, -ph * 0.78), (pw, -ph * 0.78), (pw, ph), (-pw, ph)]
        fxpoly([(x * c - y * s_ + 0.05, x * s_ + y * c + 0.15) for x, y in rect], o, V_BK, fy, push=2.0, name='panel')
        speedlines(o, V_BK, [(-2.05, 0.95, -0.95, 0.06), (-2.2, 0.62, -1.15, 0.07), (-2.1, 0.25, -1.2, 0.07),
                             (-1.95, -0.08, -1.05, 0.05), (-2.25, 1.25, -1.0, 0.045)], push=1.2)


# ===================================================================== 거대 로봇
V_RB = (6, 30)


def arm_robot():
    """1950년대 양철 거대 로봇이 주먹을 내지름: 청 몸 (리벳 · 빨강 가슴판 · 노랑 계기), 아코디언 팔, 빨강 주먹.
    카드 컷은 뒤에 빨강 벤데이 점 원판 + 주먹 앞 작은 충격 별 + 움직임 선, 판 컷은 로봇만."""
    body = toon('body', '#3a70b0', pal='blue', spec=0.6)
    metal = toon('metal', '#c8ccd0', pal='metal', spec=0.7)
    red = toon('red', '#d03a2a', pal='red', spec=0.6)
    yel = toon('yel', '#f0c83a', pal='yellow', spec=0.4)
    blk = toon('blk', '#111', pal='black', spec=0.3)
    eye = glow('eye', '#ffd040')
    # 몸통: 통 (위 넓게) + 허리 + 골반
    loft([((0, 0, 1.0), 0.34, 0.3), ((0, 0, 1.15), 0.4, 0.34), ((0, 0, 1.55), 0.46, 0.38),
          ((0, 0, 1.72), 0.42, 0.34), ((0, 0, 1.78), 0.3, 0.24)], body, n=16, axis='Z', smooth=True)
    loft([((0, 0, 0.82), 0.3, 0.26), ((0, 0, 1.02), 0.32, 0.28)], metal, n=16, axis='Z', smooth=True)
    for z in (0.88, 0.95):
        loft([((0, 0, z), 0.325, 0.285), ((0, 0, z + 0.025), 0.325, 0.285)], blk, n=16, axis='Z', smooth=True)
    chunk((0, 0, 0.7), (0.62, 0.5, 0.22), body, top=(1.0, 1.0), bot=(0.85, 0.85), bevel=0.03)
    # 가슴판 (빨강, 앞 = +X) + 노랑 계기 둘 + 리벳
    hull([(0.4, -0.2, 1.22), (0.4, 0.2, 1.22), (0.43, -0.22, 1.55), (0.43, 0.22, 1.55),
          (0.34, -0.2, 1.22), (0.34, 0.2, 1.22), (0.37, -0.22, 1.55), (0.37, 0.22, 1.55)], red)
    for y in (-0.1, 0.1):
        cyl(0.065, 0.04, (0.44, y, 1.45), axis='X', mat=yel, n=12)
    for k in range(3):
        o = box((0.03, 0.07, 0.03), (0.43, -0.1 + 0.1 * k, 1.3), mat=blk, bevel=0); o['noline'] = True
    rivets((0.3, -0.36, 1.68), (0.3, 0.36, 1.68), 7, yel, r=0.025, axis='X')
    rivets((0.25, -0.3, 1.08), (0.25, 0.3, 1.08), 6, yel, r=0.022, axis='X')
    # 목 + 머리 (모난 통, 노랑 눈 · 먹 입살 · 귀 원통 · 안테나 빨강 공)
    cyl(0.12, 0.12, (0, 0, 1.84), mat=metal, n=12)
    chunk((0.02, 0, 2.08), (0.44, 0.46, 0.36), body, top=(0.86, 0.88), bevel=0.04)
    for y in (-0.11, 0.11):
        cyl(0.075, 0.05, (0.25, y, 2.12), axis='X', mat=eye, n=14)
        torus(0.08, 0.018, (0.26, y, 2.12), rot=(0, 90, 0), mat=metal, n=14, m=4)
    for k in range(4):
        o = box((0.02, 0.22, 0.022), (0.25, 0, 1.97 + 0.03 * k), mat=blk, bevel=0); o['noline'] = True
    for y in (-0.25, 0.25):
        cyl(0.08, 0.06, (0.02, y, 2.1), axis='Y', mat=red, n=12)
    limb((0.0, 0.0, 2.26), (-0.05, 0.0, 2.52), 0.015, 0.015, metal, n=5)
    ball((-0.05, 0, 2.55), 0.055, red)
    # 다리: 굵은 통 다리 (아코디언 무릎) + 큰 발, 앞다리 앞으로
    for s, fx in ((-1, 0.28), (1, -0.22)):
        y = 0.2 * s
        limb((0.0, y, 0.66), (fx * 0.6, y, 0.36), 0.13, 0.12, metal, n=12, smooth=True)
        for k in range(3):
            p = Vector((fx * 0.6, y, 0.36)) + (Vector((fx, y, 0.06)) - Vector((fx * 0.6, y, 0.36))) * (k / 3)
            loft([((p.x, p.y, p.z - 0.03), 0.14, 0.14), ((p.x, p.y, p.z + 0.03), 0.14, 0.14)], blk if k % 2 else metal,
                 n=12, axis='Z', smooth=True)
        chunk((fx + 0.1, y, 0.06), (0.42, 0.24, 0.12), body, top=(0.8, 0.9), bevel=0.02)
    # 어깨 공 · 아코디언 팔: 가까운 팔 (-Y) 은 앞으로 쭉 (주먹), 먼 팔은 뒤로 굽힘
    for s in (-1, 1):
        ball((0.0, 0.48 * s, 1.58), 0.14, metal)
    def accordion(p0, p1, r, n):
        p0, p1 = Vector(p0), Vector(p1)
        for k in range(n):
            a = p0 + (p1 - p0) * (k / n)
            b = p0 + (p1 - p0) * ((k + 1) / n)
            limb(tuple(a), tuple(b), r * (1.0 if k % 2 else 0.8), r * (0.8 if k % 2 else 1.0),
                 metal if k % 2 else body, n=12, smooth=True)
    accordion((0.05, -0.5, 1.56), (0.95, -0.55, 1.62), 0.11, 7)
    F = Vector((1.18, -0.56, 1.63))
    chunk(tuple(F), (0.34, 0.3, 0.32), red, bevel=0.06)                                     # 주먹
    for dz in (-0.08, 0.0, 0.08):
        o = box((0.03, 0.22, 0.02), (F.x + 0.172, F.y, F.z + dz), mat=blk, bevel=0); o['noline'] = True
    loft([((0.93, -0.56, 1.62), 0.15, 0.15), ((1.02, -0.56, 1.62), 0.15, 0.15)], yel, n=12, smooth=True)   # 손목 테
    accordion((-0.05, 0.5, 1.56), (-0.4, 0.55, 1.2), 0.1, 4)
    accordion((-0.4, 0.55, 1.2), (-0.15, 0.55, 0.92), 0.1, 3)
    chunk((-0.1, 0.55, 0.86), (0.22, 0.2, 0.22), red, bevel=0.05)
    o = (0, 0, 0)
    if not BOARD:
        fy, fk, fw = toon('fy', '#000', pal='fx_y'), toon('fk', '#000', pal='fx_k'), toon('fw', '#000', pal='fx_w')
        cx, cy = scr((0.05, 0, 1.45), V_RB)
        fxpoly(disc2(cx + 0.05, cy - 0.05, 1.12), o, V_RB, toon('dots', '#000', pal='fx_rd'), push=2.2, name='disc')
        fx_, fy_ = scr(tuple(F), V_RB)
        fxpoly(star(fx_ + 0.22, fy_, 0.42, 0.17, 9, seed=17, jit=0.3), o, V_RB, fy, push=0.4, name='pow')
        fxpoly(star(fx_ + 0.22, fy_, 0.22, 0.09, 7, seed=18, jit=0.3), o, V_RB, fw, push=0.35, name='pow')
        # 움직임 선: 주먹 뒤로 (팔 위아래)
        speedlines(o, V_RB, [(fx_ - 1.1, fy_ + 0.27, fx_ - 0.45, 0.04), (fx_ - 1.25, fy_ - 0.24, fx_ - 0.5, 0.045),
                             (fx_ - 0.95, fy_ + 0.42, fx_ - 0.5, 0.03)], push=-0.2)


WEAPONS = {
    'arm_a_bomber': (arm_a_bomber, V_JET, NAVY),
    'arm_su_gorilla': (arm_su_gorilla, V_GOR, NAVY),
    'arm_s_megaphone': (arm_s_megaphone, V_MEG, NAVY),
    'arm_rocket': (arm_rocket, V_RKT, NAVY),
    'arm_tr_tnt': (arm_tr_tnt, V_TNT, NAVY),
    'arm_c_bikers': (arm_c_bikers, V_BK, NAVY),
    'arm_robot': (arm_robot, V_RB, NAVY),
}




# ===================================================================== 5차 (12-05): 나머지 팝아트 무기 (pending/popart_pop5.py 에서 옮김)
# 4차와 같은 규칙: 카드 컷 = 무기마다 다른 만화 효과 (포구 별 · 탄피 · 속도선 · 점 구름 · 점 원판),
# 판 컷 (BOARD) = 대상만 + 몸에 붙은 작은 효과. 주색은 무기마다 바꿈 (먹 · 쇠 · 노랑 · 빨강 · 청).
def _mats():
    return dict(
        blk=toon('blk', '#111', pal='black', spec=0.45),
        metal=toon('metal', '#c8ccd0', pal='metal', spec=0.65),
        red=toon('red', '#d03a2a', pal='red', spec=0.5),
        yel=toon('yel', '#f0c83a', pal='yellow', spec=0.35),
        blue=toon('blue', '#3a70b0', pal='blue', spec=0.55),
        cream=toon('cream', '#eee', pal='cream', lift=0.1),
        wood=toon('wood', '#a03020', pal='rdots', spec=0.3),
        ywood=toon('ywood', '#e0c070', pal='ydots', spec=0.3),
        hole=toon('hole', '#111', pal='fx_k'),
        fy=toon('fy', '#000', pal='fx_y'), fr=toon('fr', '#000', pal='fx_r'),
        fw=toon('fw', '#000', pal='fx_w'), fk=toon('fk', '#000', pal='fx_k'),
        fbd=toon('fbd', '#000', pal='fx_bd'), frd=toon('frd', '#000', pal='fx_rd'),
    )


def _flash(V, c, R, seed=0, push=-0.3, n=9, white=True):
    """포구 불 (노랑 별 + 빨강 속 + 흰 심)."""
    M = _mats()
    o = (0, 0, 0)
    fxpoly(star(c[0], c[1], R, R * 0.45, n, seed=seed, jit=0.3), o, V, M['fy'], push=push, name='flash')
    fxpoly(star(c[0], c[1], R * 0.6, R * 0.27, n - 2, seed=seed + 1, jit=0.3), o, V, M['fr'], push=push - 0.03,
           name='flash')
    if white:
        fxpoly(star(c[0], c[1], R * 0.3, R * 0.15, 6, seed=seed + 2, jit=0.2), o, V, M['fw'], push=push - 0.06,
               name='flash')['noline'] = True


def _vlines(V, lines, push=1.0, mat=None):
    """세로 속도선: (x, y0, y1, 굵기) — y1 쪽이 굵음."""
    mat = mat or _mats()['fk']
    for x, y0, y1, t in lines:
        fxpoly([(x, y0), (x + t / 2, y1), (x - t / 2, y1)], (0, 0, 0), V, mat, push=push, name='speed')


def _bolt(pts, w, mat, y=0.0, depth=0.05):
    """번개 (XZ 평면 지그재그 띠): pts 중심선, w 굵기 (끝으로 갈수록 가늘게)."""
    L, R = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dz) or 1
        nx, nz = -dz / d, dx / d
        hw = w * (1 - 0.85 * i / (n - 1)) / 2
        L.append((p[0] + nx * hw, p[1] + nz * hw)); R.append((p[0] - nx * hw, p[1] - nz * hw))
    return prism(L + R[::-1], depth, mat, y=y, bevel=0)


def _grip(x0, z0, x1, z1, w, mat, depth=0.13):
    """권총 손잡이 (위 x0 -> 아래 x1)."""
    return prism([(x0 - w / 2, z0), (x0 + w / 2, z0), (x1 + w / 2, z1), (x1 - w / 2, z1)], depth, mat, bevel=0.025)


def _guard(x, z, mat):
    tube([(x + 0.1, z), (x + 0.1, z - 0.13), (x, z - 0.18), (x - 0.12, z - 0.15)], [0.018] * 4, mat, n=6)


# ===================================================================== 철구 (쇠 볼링공 + 튀는 핀)
V_BW = (14, 20)


def _pin(c, ang, s, M):
    """볼링 핀 (크림 몸 · 빨강 목 띠): c 바닥 가운데, ang 기울기 (Y 축)."""
    before = _snap()
    loft([((0, 0, 0.0), 0.12, 0.12), ((0, 0, 0.18), 0.19, 0.19), ((0, 0, 0.36), 0.15, 0.15),
          ((0, 0, 0.55), 0.075, 0.075), ((0, 0, 0.7), 0.1, 0.1), ((0, 0, 0.82), 0.07, 0.07), ((0, 0, 0.86), 0.02, 0.02)],
         M['cream'], n=14, axis='Z', smooth=True)
    for z in (0.5, 0.58):
        loft([((0, 0, z - 0.018), 0.09, 0.09), ((0, 0, z + 0.018), 0.083, 0.083)], M['red'], n=14, axis='Z',
             smooth=True)
    _xf_new(before, loc=c, ry=ang, s=s)


def arm_bowling():
    M = _mats()
    # 쇠공은 먹 (흰 반짝 줄) — 칼날 원반 (쇠 톱날) · 강철 추 (쇠) 와 주색을 가름
    metal = toon('bball', '#111', pal='black', spec=0.75)
    ball((0, 0, 0.6), 0.6, metal, n=24, rings=14)
    for (x, z) in ((0.12, 0.92), (-0.14, 0.88), (-0.02, 0.68)):                                   # 손가락 구멍
        p = Vector((x, 0, z)) - Vector((0, 0, 0.6))
        p = p.normalized() * 0.0 + Vector((x, 0, z))
        y = -math.sqrt(max(0.36 - x * x - (z - 0.6) ** 2, 0)) + 0.01
        o = cyl(0.065, 0.04, (x, y, z), rot=(90, 0, 0), mat=M['hole'], n=12)
    loft([((0, 0, 0.6 - 0.035), 0.605, 0.605), ((0, 0, 0.6 + 0.035), 0.605, 0.605)], M['red'], n=28, axis='Z',
         smooth=True)                                                                                  # 빨강 띠
    if not BOARD:          # 판 컷은 공 하나만 (떨어진 핀이 따로 놀지 않게)
        _pin((0.95, 0.1, 0.25), 38, 1.0, M)
        _pin((1.45, 0.25, 0.55), 75, 0.9, M)
        _pin((0.75, 0.3, 0.7), -25, 0.85, M)
    o = (0, 0, 0)
    if BOARD:
        return
    speedlines(o, V_BW, [(-1.6, 0.85, -0.55, 0.06), (-1.75, 0.55, -0.62, 0.07), (-1.65, 0.25, -0.6, 0.06),
                         (-1.5, -0.05, -0.55, 0.05)], push=0.5)
    burst(o, V_BW, 1.0, 0.55, 12, seed=131, push=2.0, cx=1.1, cy=0.75)


# ===================================================================== 산탄포 (먹 받침 · 빨강 포탑 · 쇠 포신 · 노랑 포탄 셋)
V_TC = (16, 24)


def _shell(p, ang, M, s=1.0):
    before = _snap()
    loft([((-0.18, 0, 0), 0.07, 0.07), ((0.05, 0, 0), 0.08, 0.08), ((0.15, 0, 0), 0.06, 0.06),
          ((0.22, 0, 0), 0.015, 0.015)], M['yel'], n=12, smooth=True)
    loft([((0.1, 0, 0), 0.075, 0.075), ((0.23, 0, 0), 0.01, 0.01)], M['red'], n=12, smooth=True)
    for a in (0, 90, 180, 270):
        prism([(-0.2, 0.0), (-0.1, 0.0), (-0.16, 0.12), (-0.24, 0.12)], 0.015, M['blk'], plane='XZ', bevel=0,
              rot=(a, 0, 0))
    _xf_new(before, loc=p, ry=-ang, s=s)


def arm_t_cluster():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    chunk((0, 0, 0.12), (1.2, 1.0, 0.24), blk, top=(0.85, 0.85), bevel=0.03)                       # 받침
    rivets((-0.45, -0.43, 0.12), (0.45, -0.43, 0.12), 6, yel, r=0.03, axis='Y')
    cyl(0.42, 0.12, (0, 0, 0.3), mat=metal, n=20)
    loft([((0, 0, 0.36), 0.46, 0.4), ((0, 0, 0.62), 0.42, 0.36), ((0, 0, 0.76), 0.3, 0.26)], red, n=16, axis='Z',
         smooth=True)                                                                                  # 포탑
    for s in (-1, 1):
        prism([(-0.15, 0.4), (0.25, 0.4), (0.3, 0.95), (0.05, 1.0)], 0.08, red, y=s * 0.3, bevel=0.015)   # 귀받침
    before = _snap()
    loft([((-0.2, 0, 0), 0.2, 0.2), ((0.0, 0, 0), 0.2, 0.2), ((0.9, 0, 0), 0.16, 0.16)], metal, n=16, smooth=True)
    loft([((0.82, 0, 0), 0.21, 0.21), ((0.98, 0, 0), 0.21, 0.21)], yel, n=16, smooth=True)
    cyl(0.15, 0.02, (0.99, 0, 0), axis='X', mat=M['hole'], n=16)
    cyl(0.07, 0.68, (0, 0, 0), axis='Y', mat=blk, n=10)
    _xf_new(before, loc=(0.1, 0, 0.78), ry=-42)
    mz = Matrix.Rotation(math.radians(-42), 3, 'Y') @ Vector((1.0, 0, 0)) + Vector((0.1, 0, 0.78))
    o = (0, 0, 0)
    for k, (dx, dz, a) in enumerate(((0.35, 0.55, 30), (0.7, 0.25, 15), (0.2, 0.95, 55))):
        _shell((mz.x + dx * (0.75 if BOARD else 1.0), -0.1, mz.z + dz * (0.75 if BOARD else 1.0)), a, M,
               s=1.1 if BOARD else 1.0)
    c = scr(mz, V_TC)
    if BOARD:
        _flash(V_TC, (c[0] + 0.06, c[1] + 0.06), 0.24, seed=141, white=False)
        return
    _flash(V_TC, (c[0] + 0.1, c[1] + 0.1), 0.38, seed=141)
    for k, (dx, dy) in enumerate(((1.25, 1.05), (1.6, 0.45), (0.75, 1.55))):                     # 흩어져 터지는 별 셋
        fxpoly(star(c[0] + dx, c[1] + dy, 0.34, 0.17, 9, seed=142 + k), o, V_TC, M['fy'], push=1.0, name='burst')
        fxpoly(star(c[0] + dx, c[1] + dy, 0.2, 0.1, 8, seed=152 + k), o, V_TC, M['fr'], push=0.95, name='burst')


# ===================================================================== 전기 바닥 (노랑 · 먹 경고 테 쇠판 + 솟는 번개)
V_SH = (32, 18)


def arm_tr_shock():
    M = _mats()
    blk, metal, yel, blue = M['blk'], M['metal'], M['yel'], M['blue']
    box((1.7, 1.3, 0.1), (0, 0, 0.05), mat=metal, bevel=0.01)                                       # 쇠판
    for k in range(5):                                                                                # 홈
        o = box((1.5, 0.025, 0.012), (0, -0.5 + k * 0.25, 0.103), mat=M['hole'], bevel=0); o['noline'] = True
    # 경고 테: 노랑 테 + 먹 빗금
    for (sx, sy, cx, cy) in ((1.9, 0.14, 0, -0.72), (1.9, 0.14, 0, 0.72), (0.14, 1.3, -0.92, 0), (0.14, 1.3, 0.92, 0)):
        box((sx, sy, 0.14), (cx, cy, 0.07), mat=yel, bevel=0.01)
    for k in range(9):
        x = -0.84 + k * 0.21
        o = box((0.06, 0.15, 0.02), (x, -0.72, 0.145), rot=(0, 0, 40), mat=blk, bevel=0); o['noline'] = True
    for (x, y) in ((-0.5, -0.3), (0.5, -0.3), (-0.5, 0.3), (0.5, 0.3)):                            # 전극
        cyl(0.09, 0.12, (x, y, 0.16), mat=blue, n=12)
        cyl(0.05, 0.05, (x, y, 0.24), mat=metal, n=8)
    # 솟는 번개 (노랑 지그재그)
    for (x, y, h, s) in ((-0.5, -0.3, 1.25, 1), (0.5, -0.3, 1.0, -1), (0.05, 0.25, 1.45, 1)):
        if BOARD and y > 0:
            continue
        pts = [(x, 0.25)]
        n = 5
        for i in range(1, n + 1):
            pts.append((x + (0.16 if i % 2 else -0.08) * s * (1 - i / (n + 2)), 0.25 + h * i / n))
        _bolt(pts, 0.17, yel, y=y - 0.05)
    o = (0, 0, 0)
    if BOARD:
        return
    fxpoly(cloud(0.0, 0.6, 1.3, 0.85, 10, seed=21, depth=0.25), o, V_SH, M['fbd'], push=2.0, name='cloud')
    for (cx, cy, k) in ((-0.65, 1.25, 0), (0.75, 1.05, 1)):
        fxpoly(star(cx, cy, 0.28, 0.1, 8, seed=161 + k, jit=0.35), o, V_SH, M['fw'], push=-0.3, name='spark')


# ===================================================================== 강철 추 (16 TON 쇳덩이)
V_PI = (12, 20)


def _seg_letter(ch, x0, z0, h, t, y, mat):
    """막대 글자 (1 · 6 · O · T · N)."""
    w = h * 0.62
    def bar(x, z, sx, sz):
        box((sx, 0.03, sz), (x0 + x, y, z0 + z), mat=mat, bevel=0)
    if ch == '1':
        bar(w * 0.55, h / 2, t, h); bar(w * 0.38, h - t * 0.7, t * 1.4, t * 0.8); bar(w * 0.55, t / 2, w * 0.7, t)
        return w
    if ch == '6':
        bar(t / 2, h / 2, t, h); bar(w / 2, h - t / 2, w, t); bar(w / 2, t / 2, w, t); bar(w / 2, h / 2, w, t)
        bar(w - t / 2, h / 4, t, h / 2)
        return w
    if ch == 'O':
        bar(t / 2, h / 2, t, h); bar(w - t / 2, h / 2, t, h); bar(w / 2, h - t / 2, w, t); bar(w / 2, t / 2, w, t)
        return w
    return _letter(ch, x0, z0, h, t, y, mat) * 0.88


def arm_a_piano():
    M = _mats()
    blk, metal = M['blk'], M['metal']
    chunk((0, 0, 0.55), (1.6, 0.8, 1.1), metal, top=(0.62, 1.0), bevel=0.03)                        # 쇳덩이
    chunk((0, 0, 0.05), (1.7, 0.85, 0.1), blk, bevel=0.01)                                          # 바닥 테
    box((0.3, 0.3, 0.12), (0, 0, 1.16), mat=blk, bevel=0.02)
    torus(0.24, 0.06, (0, 0, 1.44), rot=(90, 0, 0), mat=blk, n=20, m=6)                             # 고리
    y = -0.42
    x = -0.32
    for ch in '16':
        x += _seg_letter(ch, x, 0.62, 0.3, 0.08, y, blk) + 0.07
    x = -0.55
    for ch in 'TON':
        x += _seg_letter(ch, x, 0.16, 0.34, 0.09, y, blk) + 0.07
    o = (0, 0, 0)
    if BOARD:
        return
    _vlines(V_PI, [(-0.55, 2.4, 1.55, 0.07), (-0.2, 2.6, 1.75, 0.08), (0.25, 2.45, 1.75, 0.07),
                   (0.6, 2.3, 1.55, 0.06)], push=0.5)
    # 쿵: 바닥 양옆으로 튀는 먹 흙 조각 + 뒤 노랑 별
    burst(o, V_PI, 1.15, 0.65, 13, seed=171, push=2.0, cx=0.0, cy=0.15, layers=('fx_y', 'fx_r'), k=0.5)
    for s in (-1, 1):
        for k in range(3):
            cx, cy = s * (0.95 + k * 0.22), -0.05 + 0.18 * k
            fxpoly(star(cx, cy, 0.09, 0.05, 5, seed=181 + k), o, V_PI, M['fk'], push=-0.2, name='dust')


# ===================================================================== 방수 장갑차 (빨강 차 · 쇠 사다리 · 물대포)
V_FT = (10, 24)


def arm_c_firetruck():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    chunk((-0.25, 0, 0.62), (1.9, 0.8, 0.66), red, top=(0.98, 0.97), bevel=0.04)                   # 뒤 통
    chunk((0.95, 0, 0.6), (0.6, 0.78, 0.62), red, top=(0.7, 0.95), shift=(-0.08, 0), bevel=0.04)  # 앞 운전칸
    hull([(1.02, -0.4, 0.62), (1.02, -0.4, 0.82), (0.8, -0.4, 0.86), (0.8, -0.4, 0.62),
          (1.02, -0.38, 0.62), (1.02, -0.38, 0.82), (0.8, -0.38, 0.86), (0.8, -0.38, 0.62)], M['blue'])   # 창
    box((0.12, 0.84, 0.18), (1.28, 0, 0.36), mat=metal, bevel=0.02)                                 # 범퍼
    box((3.0, 0.03, 0.08), (0.0, -0.41, 0.48), mat=yel, bevel=0)                                     # 노랑 줄
    for k in range(5):                                                                                # 장갑 리벳 판
        o = box((0.02, 0.02, 0.5), (-1.0 + k * 0.38, -0.405, 0.62), mat=blk, bevel=0); o['noline'] = True
    for x in (-0.75, 0.85):                                                                           # 바퀴
        torus(0.2, 0.1, (x, -0.38, 0.28), rot=(90, 0, 0), mat=blk, n=20, m=8)
        cyl(0.12, 0.1, (x, -0.42, 0.28), axis='Y', mat=metal, n=12)
    for s in (-1, 1):                                                                                 # 위 사다리
        limb((-1.1, s * 0.22, 1.03), (0.4, s * 0.22, 1.03), 0.025, 0.025, metal, n=6)
    for k in range(8):
        x = -1.05 + k * 0.2
        limb((x, -0.22, 1.03), (x, 0.22, 1.03), 0.018, 0.018, metal, n=5)
    ball((0.95, 0, 0.98), 0.09, glow('siren', '#ffd040'))
    # 물대포: 뒤 위 받침 + 앞으로 든 쇠 관
    cyl(0.16, 0.14, (-0.55, 0, 1.02), mat=blk, n=14)
    before = _snap()
    loft([((0, 0, 0), 0.1, 0.1), ((0.55, 0, 0), 0.075, 0.075), ((0.7, 0, 0), 0.06, 0.06)], metal, n=12, smooth=True)
    loft([((0.62, 0, 0), 0.085, 0.085), ((0.72, 0, 0), 0.085, 0.085)], yel, n=12, smooth=True)
    _xf_new(before, loc=(-0.55, 0, 1.12), ry=-35)
    nz = Matrix.Rotation(math.radians(-35), 3, 'Y') @ Vector((0.72, 0, 0)) + Vector((-0.55, 0, 1.12))
    c = scr(nz, V_FT)
    o = (0, 0, 0)
    blue_fx = toon('water', '#3a70b0', pal='blue')
    L = 0.6 if BOARD else 1.4
    # 물줄기: 굵어지며 위로 휘는 청 띠 + 흰 속 줄
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((c[0] + L * t, c[1] + L * 0.55 * t - L * 0.25 * t * t))
    up = [(x, y + 0.05 + 0.12 * (i / 8) * (L / 2.2)) for i, (x, y) in enumerate(pts)]
    dn = [(x, y - 0.05 - 0.12 * (i / 8) * (L / 2.2)) for i, (x, y) in enumerate(pts)]
    fxpoly(up + dn[::-1], o, V_FT, blue_fx, push=-0.2, name='water')
    fxpoly([(x, y + 0.015) for x, y in pts[1:]] + [(x, y - 0.015) for x, y in pts[1:]][::-1], o, V_FT, M['fw'],
           push=-0.25, name='water')['noline'] = True
    if BOARD:
        return
    e = pts[-1]
    fxpoly(cloud(e[0] + 0.15, e[1], 0.45, 0.35, 8, seed=31, depth=0.35), o, V_FT, M['fw'], push=-0.3, name='splash')
    fxpoly(cloud(-0.2, 0.55, 1.8, 0.85, 10, seed=33, depth=0.2), o, V_FT, M['fbd'], push=2.2, name='cloud')


# ===================================================================== 로켓 썰매 (노랑 썰매 · 쇠 로켓 · 꼬리 불)
V_RC = (12, 22)


def arm_c_rocketcart():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    for s in (-1, 1):                                                                                 # 활주 날
        tube([(-1.1, 0.05), (0.8, 0.05), (1.05, 0.12), (1.15, 0.3)], [0.03] * 4, metal, n=6)
        for k, d in enumerate(((-0.8, 0.05), (0.0, 0.05), (0.7, 0.05))):
            limb((d[0], s * 0.32, 0.06), (d[0], s * 0.32, 0.25), 0.03, 0.03, blk, n=5)
    for o_ in [ob for ob in bpy.context.scene.objects if ob.name.startswith('tube')]:
        pass
    # 두 날을 양옆으로 (tube 는 y=0 이라 옆으로 옮김)
    tubes = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH' and ob.name.startswith('tube')]
    for ob, s in zip(tubes, (-1, 1)):
        ob.data.transform(Matrix.Translation(Vector((0, s * 0.32, 0))))
    chunk((0.0, 0, 0.3), (1.9, 0.78, 0.1), yel, bevel=0.02)                                          # 바닥 (노랑)
    prism([(-0.95, 0.3), (-0.95, 0.62), (-0.82, 0.62), (-0.82, 0.3)], 0.78, red, bevel=0.02)          # 뒤 받침
    # 로켓 (쇠 몸 · 빨강 코 · 노랑 날개 · 먹 띠 끈)
    loft([((-1.05, 0, 0.62), 0.2, 0.2), ((-0.9, 0, 0.62), 0.24, 0.24), ((0.6, 0, 0.62), 0.24, 0.24),
          ((0.85, 0, 0.62), 0.2, 0.2)], metal, n=16, smooth=True)
    loft([((0.85, 0, 0.62), 0.2, 0.2), ((1.1, 0, 0.62), 0.12, 0.12), ((1.28, 0, 0.62), 0.02, 0.02)], red, n=16,
         smooth=True)
    for x in (-0.4, 0.3):
        loft([((x - 0.04, 0, 0.62), 0.25, 0.25), ((x + 0.04, 0, 0.62), 0.25, 0.25)], blk, n=16, smooth=True)
    for a in (90, 210, 330):
        prism([(-1.0, 0.0), (-0.65, 0.0), (-0.95, 0.4), (-1.12, 0.4)], 0.04, yel, plane='XZ', bevel=0.005,
              rot=(a, 0, 0), loc=(0, 0, 0.62))
    cyl(0.17, 0.08, (-1.08, 0, 0.62), axis='X', mat=blk, n=14)
    o = (0, 0, 0)
    ex = scr((-1.15, 0, 0.62), V_RC)
    R0 = 0.32 if BOARD else 0.6
    fxpoly(star(ex[0] - R0 * 0.75, ex[1], R0, R0 * 0.45, 9, seed=191, rot=0.2), o, V_RC, M['fy'], push=0.3,
           name='flame')
    fxpoly(star(ex[0] - R0 * 0.55, ex[1], R0 * 0.55, R0 * 0.25, 8, seed=192), o, V_RC, M['fr'], push=0.25,
           name='flame')
    if BOARD:
        return
    speedlines(o, V_RC, [(-2.6, 0.9, -1.3, 0.06), (-2.8, 0.6, -1.7, 0.07), (-2.7, -0.15, -1.6, 0.06),
                         (-2.5, -0.4, -1.3, 0.05)], push=0.8)
    c, s_ = math.cos(math.radians(5)), math.sin(math.radians(5))
    rect = [(-1.7, -0.6), (1.6, -0.6), (1.6, 1.0), (-1.7, 1.0)]
    fxpoly([(x * c - y * s_, x * s_ + y * c + 0.1) for x, y in rect], o, V_RC, M['fr'], push=2.2, name='panel')


# ===================================================================== 앰프 (빨강 일렉 기타 + 소리 별)
V_GT = (6, 10)


def arm_s_guitar():
    M = _mats()
    blk, metal, red, cream = M['blk'], M['metal'], M['red'], M['cream']
    before = _snap()
    # 몸 (양쪽 잘록한 더블 컷어웨이, XZ 면)
    body = [(-0.95, 0.0), (-0.9, 0.3), (-0.7, 0.45), (-0.45, 0.4), (-0.25, 0.3), (-0.05, 0.38), (0.15, 0.5),
            (0.28, 0.45), (0.22, 0.28), (0.12, 0.15), (0.12, -0.12), (0.28, -0.32), (0.3, -0.45), (0.12, -0.45),
            (-0.1, -0.33), (-0.3, -0.38), (-0.6, -0.46), (-0.85, -0.35)]
    prism(body, 0.16, red, bevel=0.03)
    prism([(-0.75, 0.05), (-0.6, 0.3), (-0.2, 0.22), (0.02, 0.3), (0.05, -0.2), (-0.2, -0.28), (-0.62, -0.3)], 0.02,
          cream, y=-0.09, bevel=0)                                                                       # 긁힘막이
    for x in (-0.5, -0.3, -0.12):                                                                        # 픽업 셋
        box((0.07, 0.03, 0.2), (x, -0.105, 0.0), mat=blk, bevel=0.01)
    box((0.1, 0.04, 0.26), (-0.72, -0.1, 0.0), mat=metal, bevel=0.01)                                  # 브리지
    for z in (-0.28, -0.2):
        cyl(0.035, 0.03, (-0.5, -0.11, z - 0.05), axis='Y', mat=metal, n=8)
    box((1.4, 0.08, 0.15), (0.75, -0.02, 0.0), mat=M['ywood'], bevel=0.01)                              # 목
    box((1.25, 0.03, 0.13), (0.72, -0.07, 0.0), mat=blk, bevel=0)
    for k in range(9):
        o = box((0.012, 0.02, 0.13), (0.15 + k * 0.13, -0.09, 0.0), mat=metal, bevel=0); o['noline'] = True
    prism([(1.4, -0.08), (1.42, 0.1), (1.85, 0.2), (1.9, 0.08), (1.8, -0.12)], 0.06, blk, bevel=0.01)   # 머리
    for k in range(3):
        cyl(0.03, 0.08, (1.5 + k * 0.12, 0, 0.17 + k * 0.025), axis='Z', mat=metal, n=8)
    for z in (-0.045, -0.015, 0.015, 0.045):                                                              # 줄
        o = box((2.35, 0.006, 0.008), (0.55, -0.11, z), mat=metal, bevel=0); o['noline'] = True
    _xf_new(before, ry=-32)
    o = (0, 0, 0)
    if BOARD:
        return
    burst(o, V_GT, 1.05, 0.55, 12, seed=201, push=2.0, cx=-0.55, cy=-0.1, layers=('fx_y', 'fx_r'), k=0.6)
    for i, R in enumerate((0.95, 1.2)):
        arc(o, V_GT, -0.45, -0.1, R, 0.08 - 0.02 * i, 150, 230, M['fk'], push=0.3)
    for k, (cx, cy) in enumerate(((0.55, -0.65), (1.0, -0.35))):                                          # 음표
        fxpoly(disc2(cx, cy, 0.08, 12), o, V_GT, M['fk'], push=-0.2, name='note')
        fxpoly([(cx + 0.06, cy), (cx + 0.085, cy), (cx + 0.085, cy + 0.35), (cx + 0.06, cy + 0.35)], o, V_GT, M['fk'],
               push=-0.2, name='note')
        fxpoly([(cx + 0.085, cy + 0.35), (cx + 0.22, cy + 0.22), (cx + 0.2, cy + 0.18), (cx + 0.085, cy + 0.28)], o, V_GT,
               M['fk'], push=-0.2, name='note')


# ===================================================================== 칼날 원반 (쇠 톱날 · 빨강 속 · 노랑 고리)
V_FR = (38, 10)


def arm_sp_frisbee():
    M = _mats()
    blk, metal, red, yel = M['blk'], M['metal'], M['red'], M['yel']
    cyl(0.72, 0.1, (0, 0, 0), mat=metal, n=32)
    for k in range(14):                                                                               # 톱니
        a0 = 2 * math.pi * k / 14
        a1 = a0 + 2 * math.pi / 14 * 0.7
        p0 = (math.cos(a0) * 0.7, math.sin(a0) * 0.7)
        p1 = (math.cos(a1) * 0.7, math.sin(a1) * 0.7)
        tip = (math.cos(a0) * 0.98, math.sin(a0) * 0.98)
        hull([(p0[0], p0[1], -0.04), (p0[0], p0[1], 0.04), (p1[0], p1[1], -0.04), (p1[0], p1[1], 0.04),
              (tip[0], tip[1], 0.0)], metal)
    torus(0.48, 0.035, (0, 0, 0.055), mat=yel, n=32, m=5)
    cyl(0.28, 0.16, (0, 0, 0.02), mat=red, n=24)
    cyl(0.1, 0.2, (0, 0, 0.03), mat=blk, n=12)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        cyl(0.035, 0.03, (math.cos(a) * 0.19, math.sin(a) * 0.19, 0.11), mat=metal, n=8)
    o = (0, 0, 0)
    if BOARD:
        return
    for i, R in enumerate((1.15, 1.35)):
        arc(o, V_FR, 0.0, 0.0, R, 0.08 - 0.02 * i, 100 + 20 * i, 200 + 10 * i, M['fk'], push=0.4)
    for k, a in enumerate((20, 75, 300)):
        q = math.radians(a)
        fxpoly(star(math.cos(q) * 0.95, math.sin(q) * 0.55, 0.14, 0.05, 6, seed=211 + k), o, V_FR, M['fy'], push=-0.4,
               name='spark')
    fxpoly(disc2(0.0, 0.0, 1.3), o, V_FR, M['fbd'], push=2.2, name='disc')


# ===================================================================== 전기장 (테슬라 탑: 먹 받침 · 청 기둥 · 쇠 고리 · 노랑 번개)
V_EL = (8, 18)


def arm_f_electric():
    M = _mats()
    blk, metal, blue, yel = M['blk'], M['metal'], M['blue'], M['yel']
    chunk((0, 0, 0.12), (0.95, 0.95, 0.24), blk, top=(0.8, 0.8), bevel=0.03)
    rivets((-0.35, -0.43, 0.12), (0.35, -0.43, 0.12), 5, yel, r=0.03, axis='Y')
    loft([((0, 0, 0.24), 0.24, 0.24), ((0, 0, 1.15), 0.18, 0.18)], blue, n=16, axis='Z', smooth=True)
    for k in range(9):
        torus(0.22 - k * 0.006, 0.022, (0, 0, 0.36 + k * 0.09), mat=metal, n=20, m=5)
    cyl(0.08, 0.2, (0, 0, 1.22), mat=metal, n=10)
    torus(0.42, 0.14, (0, 0, 1.36), mat=metal, n=28, m=10)                                          # 꼭대기 고리
    ball((0, 0, 1.4), 0.12, glow('core', '#ffd040'))
    # 번개 (고리에서 밖으로)
    for (a, L) in (((15, 0.95), (165, 0.9), (60, 0.7), (120, 0.75)) if not BOARD else ((15, 0.7), (165, 0.65))):
        q = math.radians(a)
        ux, uz = math.cos(q), math.sin(q)
        nx, nz = -uz, ux
        pts = []
        for i in range(6):
            t = i / 5
            j = (0.09 if i % 2 else -0.09) * (1 if i not in (0, 5) else 0)
            pts.append((ux * (0.5 + L * t) + nx * j, 1.36 + uz * (0.15 + L * t) + nz * j))
        _bolt(pts, 0.14, yel, y=-0.1)
    o = (0, 0, 0)
    if BOARD:
        return
    fxpoly(cloud(0.0, 1.2, 1.45, 0.95, 11, seed=41, depth=0.22), o, V_EL, M['fbd'], push=2.2, name='cloud')


# ===================================================================== 파쇄 수류탄 (청 파인애플 · 노랑 손잡이 · 쇠 고리)
V_GR = (14, 20)


def arm_th_melon():
    M = _mats()
    blk, metal, yel, blue = M['blk'], M['metal'], M['yel'], M['blue']
    loft([((0, 0, 0.0), 0.05, 0.05), ((0, 0, 0.08), 0.3, 0.3), ((0, 0, 0.3), 0.42, 0.42), ((0, 0, 0.55), 0.42, 0.42),
          ((0, 0, 0.78), 0.32, 0.32), ((0, 0, 0.88), 0.16, 0.16)], blue, n=24, axis='Z', smooth=True)      # 몸
    for z, r in ((0.2, 0.39), (0.42, 0.43), (0.64, 0.4)):                                              # 가로 홈
        o = loft([((0, 0, z - 0.012), r, r), ((0, 0, z + 0.012), r, r)], blk, n=24, axis='Z', smooth=True)
        o['noline'] = True
    for k in range(8):                                                                                  # 세로 홈
        a = math.radians(k * 45 + 10)
        pts = []
        for z, r in ((0.08, 0.3), (0.3, 0.425), (0.55, 0.425), (0.78, 0.325)):
            pts.append((math.cos(a) * r, math.sin(a) * r, z))
        for p, q in zip(pts, pts[1:]):
            o = limb(p, q, 0.016, 0.016, blk, n=4); o['noline'] = True
    cyl(0.12, 0.2, (0, 0, 0.95), mat=metal, n=14)                                                       # 신관
    cyl(0.06, 0.1, (0.0, 0, 1.08), mat=metal, n=10)
    prism([(0.05, 1.08), (0.18, 1.08), (0.46, 0.75), (0.5, 0.35), (0.42, 0.35), (0.38, 0.72), (0.12, 0.98)], 0.14,
          yel, y=-0.0, bevel=0.01)                                                                       # 손잡이 (노랑)
    torus(0.15, 0.025, (-0.24, -0.05, 1.08), rot=(80, 0, 10), mat=metal, n=18, m=5)                   # 안전핀 고리
    limb((-0.1, 0, 1.03), (-0.12, -0.05, 1.05), 0.02, 0.02, metal, n=5)
    o = (0, 0, 0)
    if BOARD:
        return
    burst(o, V_GR, 1.15, 0.62, 13, seed=241, push=2.0, cx=0.05, cy=0.55, layers=('fx_y', 'fx_r', 'fx_w'), k=0.62)
    fxpoly(cloud(0.1, 0.55, 1.45, 0.9, 10, seed=61, depth=0.25), o, V_GR, M['fbd'], push=2.4, name='cloud')



WEAPONS.update({
    'arm_bowling': (arm_bowling, V_BW, NAVY),
    'arm_t_cluster': (arm_t_cluster, V_TC, NAVY),
    'arm_tr_shock': (arm_tr_shock, V_SH, NAVY),
    'arm_a_piano': (arm_a_piano, V_PI, NAVY),
    'arm_c_firetruck': (arm_c_firetruck, V_FT, NAVY),
    'arm_c_rocketcart': (arm_c_rocketcart, V_RC, NAVY),
    'arm_s_guitar': (arm_s_guitar, V_GT, NAVY),
    'arm_sp_frisbee': (arm_sp_frisbee, V_FR, NAVY),
    'arm_f_electric': (arm_f_electric, V_EL, NAVY),
    'arm_th_melon': (arm_th_melon, V_GR, NAVY),
})


# ===================================================================== 6차 (12-05 다시 배정): 팝아트로 온 무기 여섯
# 그릴 것 = 무기 그 자체. 카드 컷 = 실제 공격이 떠오르는 만화 효과, 판 컷 (BOARD) = 대상 + 몸에 붙은 작은 효과.
# 주색: 파쇄 기관총 먹+나무 · 공습 청 제트 · 핵 빨강/노랑 구름 · 분열탄 권총 청 · 철판 먹 팬 · 집속 수류탄 빨강 통
def _capsule(c, ang, L, w, mat, V, push=-0.3, name='bullet'):
    """화면 위 탄 (끝이 뾰족한 길쭉한 육각): c 가운데, ang 방향(도)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    pts = [(L / 2, 0), (L * 0.2, w / 2), (-L / 2, w / 2), (-L / 2, -w / 2), (L * 0.2, -w / 2)]
    return fxpoly([(c[0] + ux * x + nx * y, c[1] + uy * x + ny * y) for x, y in pts], (0, 0, 0), V, mat, push=push,
                  name=name)


def _shard(c, ang, L, w, mat, V, push=-0.3, seed=0):
    """튀는 파편 (날카로운 삼각 조각)."""
    rnd = random.Random(seed)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    pts = [(L * 0.6, 0), (-L * 0.4, w * (0.5 + rnd.uniform(0, 0.3))), (-L * 0.25, -w * (0.5 + rnd.uniform(0, 0.3)))]
    return fxpoly([(c[0] + ux * x + nx * y, c[1] + uy * x + ny * y) for x, y in pts], (0, 0, 0), V, mat, push=push,
                  name='shard')


# ===================================================================== 파쇄 기관총 (먹 몸 · 나무 개머리 · 빨강 드럼 탄창)
V_PC = (8, 12)


def arm_popcorn():
    M = _mats()
    blk, metal, red, ywood = M['blk'], M['metal'], M['red'], M['ywood']
    before = _snap()
    box((0.95, 0.15, 0.22), (0.0, 0, 0.0), mat=blk, bevel=0.015)                                      # 기관부
    box((0.5, 0.155, 0.05), (-0.05, 0, 0.13), mat=metal, bevel=0.005)                                # 장전 덮개
    cyl(0.035, 0.06, (0.05, -0.09, 0.13), axis='Y', mat=metal, n=8)                                  # 장전 손잡이
    cyl(0.055, 0.95, (0.95, 0, 0.03), axis='X', mat=blk, n=12)                                       # 총열
    for k in range(7):                                                                                # 냉각 핀
        cyl(0.085, 0.035, (0.6 + k * 0.08, 0, 0.03), axis='X', mat=metal, n=12)
    box((0.16, 0.13, 0.15), (1.5, 0, 0.04), mat=blk, bevel=0.01)                                      # 보정기
    cyl(0.04, 0.02, (1.585, 0, 0.04), axis='X', mat=M['hole'], n=10)
    box((0.04, 0.04, 0.1), (1.48, 0, 0.16), mat=blk, bevel=0)                                         # 가늠쇠
    box((0.08, 0.06, 0.08), (-0.36, 0, 0.16), mat=blk, bevel=0)                                       # 가늠자
    # 드럼 탄창 (빨강, 먹 가운데)
    cyl(0.3, 0.16, (0.18, 0, -0.32), axis='Y', mat=red, n=24)
    cyl(0.1, 0.18, (0.18, 0, -0.32), axis='Y', mat=blk, n=12)
    torus(0.29, 0.025, (0.18, -0.08, -0.32), rot=(90, 0, 0), mat=metal, n=24, m=5)
    # 개머리 · 권총 손잡이 · 앞 손잡이 (나무)
    prism([(-0.45, 0.1), (-1.2, 0.02), (-1.24, -0.3), (-1.12, -0.32), (-0.45, -0.08)], 0.12, ywood, bevel=0.02)
    box((0.06, 0.13, 0.36), (-1.25, 0, -0.14), mat=blk, bevel=0.01)                                  # 개머리 판
    _grip(-0.3, -0.1, -0.4, -0.5, 0.13, ywood)
    _grip(0.72, -0.02, 0.76, -0.36, 0.11, ywood, depth=0.11)
    _guard(-0.14, -0.1, metal)
    turn_new(before, Matrix.Diagonal(Vector((1.0, 1.25, 1.3, 1.0))))
    TA = -24 if BOARD else -16
    turn_new(before, Matrix.Rotation(math.radians(TA), 4, 'Y'))
    R = Matrix.Rotation(math.radians(TA), 3, 'Y')
    mz = scr(R @ Vector((1.64, 0, 0.04)), V_PC)
    o = (0, 0, 0)
    if BOARD:
        _flash(V_PC, (mz[0] + 0.14, mz[1]), 0.24, seed=301, white=False)
        return
    _flash(V_PC, (mz[0] + 0.3, mz[1]), 0.55, seed=301)
    # 맞은 자리 폭발 별 -> 먹 파편 넷이 사방으로 (가까이, 총이 크게 보이게)
    a = math.radians(-TA)
    _capsule((mz[0] + 0.95 * math.cos(a), mz[1] + 0.95 * math.sin(a)), -TA, 0.34, 0.14, M['fy'], V_PC, push=-0.3)
    hx, hy = mz[0] + 1.75 * math.cos(a), mz[1] + 1.75 * math.sin(a) + 0.1
    burst(o, V_PC, 0.75, 0.4, 10, seed=303, push=0.6, cx=hx, cy=hy, layers=('fx_y', 'fx_r', 'fx_w'), k=0.6)
    for k, ang in enumerate((45, 135, 225, 315)):
        q = math.radians(ang)
        _shard((hx + math.cos(q) * 0.98, hy + math.sin(q) * 0.98), ang, 0.46, 0.24, M['fk'], V_PC, push=-0.4,
               seed=310 + k)


# ===================================================================== 공습 (청 델타 제트 · 폭탄 줄줄이)
V_AS = (14, 16)


def _bomb(p, ang, M, s=1.0):
    """먹 폭탄 (노랑 띠 · 꼬리 날개 넷), 코 = +X, ang 만큼 코를 아래로."""
    before = _snap()
    loft([((0.34, 0, 0), 0.015, 0.015), ((0.24, 0, 0), 0.09, 0.09), ((0.0, 0, 0), 0.11, 0.11),
          ((-0.24, 0, 0), 0.09, 0.09), ((-0.34, 0, 0), 0.04, 0.04)], M['blk'], n=12, smooth=True)
    loft([((0.1, 0, 0), 0.113, 0.113), ((0.04, 0, 0), 0.113, 0.113)], M['yel'], n=12, smooth=True)
    for a in (0, 90):
        box((0.18, 0.012, 0.26), (-0.36, 0, 0), rot=(a, 0, 0), mat=M['blk'], bevel=0)
    _xf_new(before, loc=p, ry=ang, s=s)


def arm_airstrike():
    M = _mats()
    blue, blk, metal, yel, red = M['blue'], M['blk'], M['metal'], M['yel'], M['red']
    before = _snap()
    # 동체 (청): 뾰족 코 -> 배기구
    loft([((1.7, 0, 0.0), 0.01, 0.01), ((1.35, 0, 0.0), 0.12, 0.12), ((0.8, 0, 0.02), 0.24, 0.24),
          ((0.0, 0, 0.04), 0.3, 0.28), ((-0.9, 0, 0.05), 0.26, 0.24), ((-1.4, 0, 0.06), 0.17, 0.17)], blue, n=12,
         smooth=True)
    loft([((1.71, 0, 0.0), 0.01, 0.01), ((1.45, 0, 0.0), 0.09, 0.09)], blk, n=12, smooth=True)          # 먹 코끝
    cyl(0.15, 0.1, (-1.43, 0, 0.06), axis='X', mat=blk, n=12)
    # 조종석 (먹 + 흰 반짝)
    loft([((0.95, 0, 0.2), 0.02, 0.02), ((0.75, 0, 0.26), 0.12, 0.12), ((0.4, 0, 0.29), 0.13, 0.13),
          ((0.1, 0, 0.24), 0.04, 0.04)], toon('cnp', '#111', pal='black', spec=0.95), n=10, smooth=True)
    # 델타 날개 (청) + 노랑 날개 끝 + 표지 (크림 원 · 빨강 속)
    for s in (-1, 1):
        prism([(0.6, 0.0), (-0.75, s * 1.45), (-1.0, s * 1.45), (-0.9, 0.0)], 0.07, blue, plane='XY', y=-0.02,
              bevel=0.01)
        prism([(-0.6, s * 1.24), (-0.75, s * 1.45), (-1.0, s * 1.45), (-0.98, s * 1.24)], 0.08, yel, plane='XY',
              y=-0.02, bevel=0.005)
        cyl(0.16, 0.085, (-0.5, s * 0.75, -0.02), mat=M['cream'], n=16)
        cyl(0.08, 0.09, (-0.5, s * 0.75, -0.02), mat=red, n=10)
    # 수직 꼬리 (청) + 빨강 끝
    prism([(-0.7, 0.18), (-1.12, 0.78), (-1.38, 0.8), (-1.42, 0.18)], 0.06, blue, bevel=0.01)
    prism([(-1.04, 0.66), (-1.12, 0.78), (-1.38, 0.8), (-1.39, 0.67)], 0.065, red, bevel=0.005)
    # 배 밑 폭탄 걸이
    box((0.9, 0.12, 0.08), (-0.2, 0, -0.27), mat=metal, bevel=0.01)
    if BOARD:      # 판 컷: 날개 밑에 달린 폭탄 둘 (떨어지는 줄 대신)
        for s in (-1, 1):
            box((0.24, 0.04, 0.1), (-0.25, s * 0.55, -0.09), mat=blk, bevel=0)
            _bomb((-0.25, s * 0.55, -0.26), 0, M, s=0.9)
    # 날개 윗면이 보이게 기울임 + 조금 내려 감
    turn_new(before, Matrix.Rotation(math.radians(34), 4, 'X'))
    _xf_new(before, ry=6, rz=-8)
    o = (0, 0, 0)
    if BOARD:
        return
    # 떨어지는 폭탄 줄 (뒤로 처지며 코를 숙임) -> 아래에 줄줄이 터지는 별
    for k in range(3):
        _bomb((-0.45 - 0.62 * k, -0.2, -0.6 - 0.42 * k), 20 + 16 * k, M, s=1.35)
    for k in range(3):
        cx, cy = scr((0.3 - 0.95 * k, 0, -2.05 + 0.12 * k), V_AS)
        R0 = 0.6 - 0.08 * k
        fxpoly(star(cx, cy, R0, R0 * 0.5, 10, seed=321 + k), o, V_AS, M['fy'], push=1.6, name='burst')
        fxpoly(star(cx, cy, R0 * 0.58, R0 * 0.28, 9, seed=331 + k), o, V_AS, M['fr'], push=1.55, name='burst')
    speedlines(o, V_AS, [(-2.5, 0.75, -1.4, 0.07), (-2.65, 0.4, -1.6, 0.08)], push=1.2)


# ===================================================================== 핵 (원자 시대 버섯구름)
V_NK = (6, 10)


def arm_nuke():
    from rig import rock
    M = _mats()
    red, yel, blk = M['red'], M['yel'], M['blk']
    stem = toon('nstem', '#e0c070', pal='ydots', lift=0.1)
    dust = toon('ndust', '#c8ccd0', pal='metal')
    # 바닥 먼지 둔덕 (쇠 점): 넓게 깔린 낮은 언덕 + 모난 흙덩이
    loft([((0, 0, 0.0), 1.25, 0.95), ((0, 0, 0.16), 0.95, 0.72), ((0, 0, 0.32), 0.45, 0.38), ((0, 0, 0.4), 0.3, 0.28)],
         dust, n=18, axis='Z', smooth=True)
    for k in range(7):
        q = 2 * math.pi * k / 7 + 0.3
        rock((math.cos(q) * 0.95, math.sin(q) * 0.7, 0.12), (0.5, 0.42, 0.32), dust, seed=400 + k, n=12, flat=0.4)
    # 기둥 (노랑 점): 아래 퍼지고 가늘게 솟다가 위에서 벌어짐
    loft([((0, 0, 0.2), 0.42, 0.4), ((0, 0, 0.45), 0.22, 0.21), ((0, 0, 1.1), 0.17, 0.17), ((0, 0, 1.8), 0.22, 0.22),
          ((0, 0, 2.06), 0.38, 0.36)], stem, n=14, axis='Z', smooth=True)
    torus(0.34, 0.06, (0, 0, 1.15), mat=red, n=18, m=6)                                                # 응결 고리
    # 머리: 아래 말리는 고리 (노랑) + 위 빨강 갓 + 갓 위 모난 혹 (빨강) — 둥근 공이 아니라 깎인 덩이
    torus(0.8, 0.32, (0, 0, 2.14), mat=yel, n=22, m=8)
    loft([((0, 0, 2.08), 0.95, 0.9), ((0, 0, 2.45), 1.12, 1.07), ((0, 0, 2.85), 0.95, 0.9), ((0, 0, 3.12), 0.52, 0.5),
          ((0, 0, 3.2), 0.06, 0.06)], red, n=18, axis='Z', smooth=True)
    for k in range(9):
        q = 2 * math.pi * k / 9 + 0.15
        rock((math.cos(q) * 0.78, math.sin(q) * 0.74, 2.75 + 0.07 * (k % 2)), (0.55, 0.5, 0.42), red, seed=410 + k,
             n=12)
    for k in range(4):
        q = 2 * math.pi * k / 4 + 0.6
        rock((math.cos(q) * 0.32, math.sin(q) * 0.3, 3.08), (0.5, 0.46, 0.36), red, seed=420 + k, n=12)
    cyl(0.4, 0.05, (0, 0, 2.0), mat=glow('ncore', '#ffd040'), n=16)                                  # 갓 밑 불빛
    o = (0, 0, 0)
    if BOARD:
        return
    # 뒤: 큰 섬광 별 (노랑 -> 빨강 -> 크림) + 땅 선 + 양옆으로 퍼지는 충격 선
    cx, cy = scr((0, 0, 2.4), V_NK)
    burst(o, V_NK, 2.1, 1.25, 14, seed=341, push=2.6, cx=cx, cy=cy, layers=('fx_y', 'fx_r', 'fx_w'), k=0.68)
    gx, gy = scr((0, 0, 0.0), V_NK)
    fxpoly([(gx - 2.3, gy - 0.06), (gx + 2.3, gy - 0.06), (gx + 2.3, gy - 0.14), (gx - 2.3, gy - 0.14)], o, V_NK,
           M['fk'], push=-0.3, name='ground')
    for s_ in (-1, 1):
        for k, (y, L, t) in enumerate(((0.12, 0.9, 0.07), (0.32, 0.7, 0.06))):
            x0 = gx + s_ * 1.3
            fxpoly([(x0, gy + y + t / 2), (x0, gy + y - t / 2), (x0 + s_ * L, gy + y)], o, V_NK, M['fk'], push=-0.3,
                   name='surge')


# ===================================================================== 분열탄 권총 (청 자동 권총 · 나무 손잡이)
V_GC = (8, 14)


def arm_g_candy():
    M = _mats()
    blue, blk, metal, ywood = M['blue'], M['blk'], M['metal'], M['ywood']
    before = _snap()
    box((1.15, 0.16, 0.24), (0.15, 0, 0.12), mat=blue, bevel=0.02)                                   # 슬라이드
    for k in range(6):                                                                               # 톱니 홈
        o = box((0.018, 0.17, 0.16), (-0.33 + k * 0.045, 0, 0.13), mat=blk, bevel=0); o['noline'] = True
    box((0.95, 0.15, 0.12), (0.05, 0, -0.06), mat=blue, bevel=0.01)                                  # 몸틀
    cyl(0.07, 0.02, (0.73, 0, 0.1), axis='X', mat=M['hole'], n=12)                                   # 총구
    box((0.05, 0.05, 0.06), (0.66, 0, 0.27), mat=blk, bevel=0)                                       # 가늠쇠
    box((0.07, 0.1, 0.06), (-0.36, 0, 0.27), mat=blk, bevel=0)                                       # 가늠자
    prism([(-0.5, 0.18), (-0.62, 0.24), (-0.66, 0.16), (-0.52, 0.06)], 0.06, blk, bevel=0.005)      # 공이치기
    prism([(-0.42, -0.02), (-0.1, -0.02), (-0.22, -0.62), (-0.58, -0.62)], 0.15, blue, bevel=0.03)  # 손잡이 틀
    prism([(-0.38, -0.08), (-0.14, -0.08), (-0.24, -0.56), (-0.52, -0.56)], 0.17, ywood, bevel=0.02)
    for (x, z) in ((-0.28, -0.18), (-0.36, -0.48)):
        cyl(0.025, 0.18, (x, 0, z), axis='Y', mat=metal, n=8)
    _guard(0.0, -0.1, blue)
    prism([(-0.04, -0.1), (0.02, -0.1), (0.0, -0.24), (-0.05, -0.22)], 0.04, metal, bevel=0)        # 방아쇠
    turn_new(before, Matrix.Diagonal(Vector((1.0, 1.3, 1.0, 1.0))))
    TA = -12
    turn_new(before, Matrix.Rotation(math.radians(TA), 4, 'Y'))
    R = Matrix.Rotation(math.radians(TA), 3, 'Y')
    mz = scr(R @ Vector((0.76, 0, 0.1)), V_GC)
    o = (0, 0, 0)
    if BOARD:
        _flash(V_GC, (mz[0] + 0.12, mz[1]), 0.2, seed=351, white=False)
        return
    _flash(V_GC, (mz[0] + 0.16, mz[1]), 0.3, seed=351)
    # 큰 탄 하나 -> 쪼개지는 별 -> 부채꼴로 퍼지는 작은 탄 넷 (뒤 빨강 점 원판)
    d = math.radians(-TA)
    b0 = (mz[0] + 0.62 * math.cos(d), mz[1] + 0.62 * math.sin(d))
    _capsule(b0, -TA, 0.36, 0.15, M['fy'], V_GC, push=-0.3)
    sp = (mz[0] + 1.15 * math.cos(d), mz[1] + 1.15 * math.sin(d))
    fxpoly(star(sp[0], sp[1], 0.3, 0.13, 8, seed=353, jit=0.3), o, V_GC, M['fy'], push=-0.25, name='split')
    fxpoly(star(sp[0], sp[1], 0.16, 0.07, 6, seed=354, jit=0.2), o, V_GC, M['fr'], push=-0.3, name='split')
    for k, da in enumerate((-40, -13, 13, 40)):
        a = -TA + da
        r = math.radians(a)
        c = (sp[0] + 0.78 * math.cos(r), sp[1] + 0.78 * math.sin(r))
        _capsule(c, a, 0.3, 0.13, M['fy'], V_GC, push=-0.3)
    fxpoly(disc2(sp[0] + 0.35, sp[1], 1.0), o, V_GC, M['frd'], push=2.2, name='disc')


# ===================================================================== 철판 투척 (주물 팬 · 땡!)
V_PN = (18, 10)


def arm_th_pan():
    M = _mats()
    iron = toon('iron', '#111', pal='black', spec=0.5, lift=-0.4)
    inner = toon('iinner', '#111', pal='black', spec=0.9, lift=-0.05)
    metal = M['metal']
    before = _snap()
    # 팬: 바닥 -> 벌어진 옆벽 (겉 먹 · 안 먹, 흰 반짝 줄)
    loft([((0, 0, 0.0), 0.62, 0.62), ((0, 0, 0.05), 0.66, 0.66), ((0, 0, 0.27), 0.8, 0.8), ((0, 0, 0.31), 0.82, 0.82)],
         iron, n=32, axis='Z', smooth=True, cap=False)
    cyl(0.62, 0.04, (0, 0, 0.02), mat=iron, n=32)
    loft([((0, 0, 0.3), 0.77, 0.77), ((0, 0, 0.08), 0.6, 0.6)], inner, n=32, axis='Z', smooth=True)
    torus(0.805, 0.03, (0, 0, 0.305), mat=iron, n=32, m=5)
    # 주물 손잡이 (굵게 붙어 가늘어지고 끝에 걸이 구멍, 왼쪽) + 맞은편 보조 손잡이
    prism([(-0.74, -0.13), (-1.8, -0.08), (-1.88, 0.0), (-1.8, 0.08), (-0.74, 0.13)], 0.1, iron, plane='XY', y=0.25,
          bevel=0.02)
    cyl(0.045, 0.12, (-1.74, 0, 0.25), mat=M['hole'], n=12)
    prism([(0.78, -0.16), (1.02, -0.12), (1.02, 0.12), (0.78, 0.16)], 0.08, iron, plane='XY', y=0.25, bevel=0.015)
    # 안이 보이게 카메라 쪽으로 숙이고, 날아가듯 조금 기울임
    turn_new(before, Matrix.Rotation(math.radians(12), 4, 'X'))
    _xf_new(before, ry=-14, rz=-8)
    Rt = (Matrix.Rotation(math.radians(-8), 3, 'Z') @ Matrix.Rotation(math.radians(-14), 3, 'Y')
          @ Matrix.Rotation(math.radians(12), 3, 'X'))
    rim = scr(Rt @ Vector((0.82, 0, 0.31)), V_PN)
    hd = scr(Rt @ Vector((-1.88, 0, 0.25)), V_PN)
    o = (0, 0, 0)
    if BOARD:
        fxpoly(star(rim[0] + 0.1, rim[1] + 0.05, 0.34, 0.14, 8, seed=361, jit=0.3), o, V_PN, M['fy'], push=-0.4,
               name='clang')
        return
    # 땡!: 오른쪽 가장자리에 부딪친 큰 별 (노랑 -> 흰) + 먹 느낌표 + 떨림 호, 손잡이 뒤로 속도선
    cx, cy = rim[0] + 0.62, rim[1] + 0.3
    fxpoly(star(cx, cy, 0.8, 0.42, 11, seed=363, jit=0.25), o, V_PN, M['fy'], push=-0.5, name='clang')
    fxpoly(star(cx, cy, 0.52, 0.27, 9, seed=364, jit=0.2), o, V_PN, M['fw'], push=-0.55, name='clang')
    fxpoly([(cx - 0.08, cy + 0.36), (cx + 0.1, cy + 0.36), (cx + 0.04, cy - 0.06), (cx - 0.03, cy - 0.06)], o, V_PN,
           M['fk'], push=-0.6, name='bang')
    fxpoly(disc2(cx + 0.005, cy - 0.2, 0.075, 12), o, V_PN, M['fk'], push=-0.6, name='bang')
    for i, R in enumerate((1.05, 1.25)):
        arc(o, V_PN, cx, cy, R * 0.85, 0.045, -35 + 6 * i, 35 - 6 * i, M['fk'], push=0.3)
    speedlines(o, V_PN, [(hd[0] - 0.45, hd[1] + 0.3, hd[0] + 0.25, 0.06), (hd[0] - 0.55, hd[1] + 0.02, hd[0] + 0.15, 0.07),
                         (hd[0] - 0.4, hd[1] - 0.25, hd[0] + 0.3, 0.05)], push=0.6)


# ===================================================================== 집속 수류탄 (빨강 통 · 아래가 터져 자탄 쏟아짐)
V_CG = (12, 18)


def _bomblet(p, ang, M, s=1.0):
    """자탄: 노랑 통 + 먹 띠 + 먹 꼬리 리본."""
    before = _snap()
    cyl(0.1, 0.22, (0, 0, 0), mat=M['yel'], n=12)
    cyl(0.103, 0.05, (0, 0, 0.03), mat=M['blk'], n=12)
    cyl(0.06, 0.05, (0, 0, -0.13), r2=0.1, mat=M['blk'], n=10)
    prism([(-0.02, 0.11), (0.02, 0.11), (0.08, 0.26), (-0.08, 0.26)], 0.02, M['blk'], bevel=0)
    _xf_new(before, loc=p, ry=ang, s=s)


def arm_th_pinata():
    M = _mats()
    red, blk, metal, yel = M['red'], M['blk'], M['metal'], M['yel']
    before = _snap()
    cyl(0.34, 0.95, (0, 0, 0.0), mat=red, n=20)                                                      # 통
    for z in (-0.3, 0.32):
        cyl(0.35, 0.05, (0, 0, z), mat=blk, n=20)
    cyl(0.352, 0.14, (0, 0, 0.0), mat=yel, n=20)                                                     # 노랑 띠
    cyl(0.3, 0.06, (0, 0, 0.5), mat=metal, n=18)                                                     # 위 덮개
    cyl(0.13, 0.16, (0, 0, 0.6), mat=metal, n=14)                                                    # 신관
    prism([(0.1, 0.66), (0.22, 0.66), (0.38, 0.35), (0.38, -0.15), (0.32, -0.15), (0.32, 0.33), (0.12, 0.6)], 0.12,
          blk, y=0.0, bevel=0.01)                                                                     # 안전 손잡이 (먹)
    torus(0.12, 0.022, (-0.2, -0.04, 0.66), rot=(75, 0, 10), mat=metal, n=16, m=5)                  # 안전핀 고리
    # 아래 뚜껑이 열림 (벌어진 쇠 판 넷)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        box((0.22, 0.03, 0.2), (math.cos(a) * 0.3, math.sin(a) * 0.3, -0.56), rot=(0, 0, math.degrees(a) + 90),
            mat=metal, bevel=0)
    _xf_new(before, loc=(0, 0, 0.6), ry=28)
    o = (0, 0, 0)
    bot = scr(Matrix.Rotation(math.radians(28), 3, 'Y') @ Vector((0, 0, -0.55)) + Vector((0, 0, 0.6)), V_CG)
    # 쏟아지는 자탄 (판 컷은 셋만 가까이): 노랑 통 · 먹 띠, 크게
    lets = (((-0.5, -0.15, -0.12), 150), ((-0.12, -0.15, -0.42), 200), ((-0.72, -0.15, 0.25), 115))
    if not BOARD:
        lets += (((-0.95, -0.15, -0.35), 140), ((0.32, -0.15, -0.6), 235))
    for k, (p, a) in enumerate(lets):
        _bomblet(p, a, M, s=1.15 if BOARD else 1.2)
    if BOARD:
        fxpoly(star(bot[0], bot[1], 0.32, 0.14, 9, seed=371, jit=0.3), o, V_CG, M['fy'], push=0.5, name='pop')
        return
    burst(o, V_CG, 1.0, 0.52, 12, seed=373, push=1.8, cx=bot[0] - 0.3, cy=bot[1] - 0.25,
          layers=('fx_y', 'fx_r'), k=0.6)
    fxpoly(cloud(bot[0] + 0.1, bot[1] + 0.45, 1.55, 1.1, 10, seed=71, depth=0.22), o, V_CG, M['fbd'], push=2.4,
           name='cloud')


WEAPONS.update({
    'arm_popcorn': (arm_popcorn, V_PC, NAVY),
    'arm_airstrike': (arm_airstrike, V_AS, NAVY),
    'arm_nuke': (arm_nuke, V_NK, NAVY),
    'arm_g_candy': (arm_g_candy, V_GC, NAVY),
    'arm_th_pan': (arm_th_pan, V_PN, NAVY),
    'arm_th_pinata': (arm_th_pinata, V_CG, NAVY),
})


# ===================================================================== 공격 그림 (판 컷 · 대상만)
# atk_electric: 코믹 ZAP 번개 줄기 하나 (글자 없이). 게임이 장판 안에 여럿 흩뿌려 깜박임.
_ZAP = [(-0.05, 1.05), (0.30, 1.05), (0.10, 0.42), (0.32, 0.44), (0.02, -0.18), (0.22, -0.16), (-0.22, -1.12),
        (-0.10, -0.34), (-0.30, -0.36), (-0.06, 0.22), (-0.27, 0.20)]
_ZAP_B1 = [(0.26, 0.44), (0.40, 0.44), (0.36, 0.20), (0.50, 0.22), (0.66, -0.30), (0.40, 0.06), (0.26, 0.04)]
_ZAP_B2 = [(-0.27, -0.36), (-0.14, -0.35), (-0.30, -0.56), (-0.20, -0.56), (-0.56, -0.86), (-0.38, -0.58),
           (-0.46, -0.58)]


def atk_electric():
    M = _mats()
    s = 1.0
    sc = lambda P, dx=0.0, dz=0.0: [((x + dx) * s, (z + dz) * s) for x, z in P]
    # 뒤: 벤데이 점 그림자 (오른쪽 아래로 어긋난 같은 꼴) = 전기 빛
    for P in (_ZAP_B1, _ZAP_B2, _ZAP):
        prism(sc(P, 0.09, -0.07), 0.04, M['fbd'], y=0.12, bevel=0)
    # 앞: 노랑 번개 (가지 먼저, 줄기가 맨 앞)
    for P in (_ZAP_B1, _ZAP_B2):
        prism(sc(P), 0.05, M['fy'], y=0.0, bevel=0)
    prism(sc(_ZAP), 0.05, M['fy'], y=-0.04, bevel=0)
    # 흰 반짝 (줄기 왼쪽 위 날)
    o = prism(sc([(-0.02, 0.98), (0.10, 0.98), (-0.04, 0.46), (-0.12, 0.44)]), 0.02, M['fw'], y=-0.1, bevel=0)
    o['noline'] = True


WEAPONS.update({
    'atk_electric': (atk_electric, (0, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 (대상만). 정옆 (0°, 0°), XZ 평면의 납작한 효과 판 (앞 = -Y). 둘레 먹선은 Freestyle 붓 선.
V_FX = (0, 0)


def _ring_mesh(r0, r1, mat, y=0.0, n=96, name='ring'):
    """구멍 뚫린 납작한 고리 (XZ 평면): 안 · 밖 가장자리 모두 먹선이 붙음."""
    bm = bmesh.new()
    O = [bm.verts.new((math.cos(2 * math.pi * i / n) * r1, y, math.sin(2 * math.pi * i / n) * r1)) for i in range(n)]
    I = [bm.verts.new((math.cos(2 * math.pi * i / n) * r0, y, math.sin(2 * math.pi * i / n) * r0)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((I[i], I[j], O[j], O[i]))
    return _link(bm, name, mat, smooth=False)


def fx_shot_popart():
    """탄: 만화 총알 — 노랑 탄두 · 빨강 탄피 띠 (먹선), 뒤로 흰 속도선 셋 (먹선 없이 종이 흰 줄). 머리 오른쪽."""
    M = _mats()
    for z, x0, t in ((0.12, -0.30, 0.09), (0.0, -0.44, 0.12), (-0.12, -0.26, 0.09)):
        o = prism([(x0, z), (0.10, z + t / 2), (0.10, z - t / 2)], 0.03, M['fw'], y=0.06, bevel=0)
        o['noline'] = True                       # 가는 쐐기라 먹선이 덮어 버림: 흰 종이 줄만
    prism([(1.0, 0.0), (0.86, 0.13), (0.62, 0.19), (0.34, 0.19), (0.34, -0.19), (0.62, -0.19), (0.86, -0.13)],
          0.05, M['fy'], y=0.0, bevel=0)
    prism([(0.06, 0.19), (0.34, 0.19), (0.34, -0.19), (0.06, -0.19)], 0.05, M['fr'], y=0.0, bevel=0)
    o = prism([(0.50, 0.15), (0.84, 0.10), (0.84, 0.06), (0.50, 0.10)], 0.02, M['fw'], y=-0.05, bevel=0)
    o['noline'] = True


def fx_beam_popart():
    """광선 한 토막: 흰 심 · 노랑 띠 · 빨강 띠 · 위아래 먹 가장자리 (먹선은 직접 그린 띠라 좌우 끝엔 선 없음),
    빨강 띠 위에 벤데이 점. 길이 4 · 높이 1, 좌우 끝은 그냥 잘림."""
    M = _mats()
    X0, X1 = -2.0, 2.0
    R = lambda z0, z1: [(X0, z0), (X1, z0), (X1, z1), (X0, z1)]
    for (z0, z1), m, y in (((-0.5, 0.5), 'fk', 0.0), ((-0.43, 0.43), 'frd', -0.01), ((-0.27, 0.27), 'fy', -0.02),
                           ((-0.11, 0.11), 'fw', -0.03)):
        o = prism(R(z0, z1), 0.01, M[m], y=y, bevel=0)
        o['noline'] = True
    for s in (1, -1):
        o = prism(R(min(s * 0.255, s * 0.285), max(s * 0.255, s * 0.285)), 0.01, M['fk'], y=-0.04, bevel=0)
        o['noline'] = True


def fx_boom_popart():
    """폭발: 'Whaam!' 식 — 노랑 톱니 별 · 빨강 별 · 흰 심 (겹마다 붓 먹선), 뒤로 청 벤데이 점 연기 혹."""
    M = _mats()
    fxpoly(cloud(0.0, 0.0, 0.70, 0.66, 9, seed=3, depth=0.28), (0, 0, 0), V_FX, M['fbd'], push=0.4, name='smoke')
    fxpoly(star(0.0, 0.0, 1.0, 0.56, 13, seed=11, jit=0.22), (0, 0, 0), V_FX, M['fy'], push=0.3, name='burst')
    fxpoly(star(0.0, 0.0, 0.66, 0.36, 11, seed=12, jit=0.25, rot=0.15), (0, 0, 0), V_FX, M['fr'], push=0.2,
           name='burst')
    fxpoly(star(0.0, 0.0, 0.34, 0.20, 8, seed=13, jit=0.2, rot=0.3), (0, 0, 0), V_FX, M['fw'], push=0.1,
           name='core')


def fx_smoke_popart():
    """연기 덩이: 흰 종이 뭉게구름 (붓 먹선) + 오른쪽 아래로 청 벤데이 점 그늘 구름."""
    M = _mats()
    fxpoly(cloud(0.08, -0.08, 0.76, 0.66, 10, seed=8, depth=0.17), (0, 0, 0), V_FX, M['fbd'], push=0.3, name='shade')
    fxpoly(cloud(0.0, 0.0, 0.72, 0.62, 10, seed=8, depth=0.17), (0, 0, 0), V_FX, M['fw'], push=0.2, name='puff')


def fx_ring_popart():
    """충격파 고리 (위에서 봄): 노랑 테 (반지름의 13%) 안팎 붓 먹선 + 테 위 빨강 조각 넷. 가운데는 빔."""
    M = _mats()
    _ring_mesh(0.87, 1.0, M['fy'], y=0.0)
    for i in range(4):
        a0 = math.radians(90 * i + 30)
        a1 = a0 + math.radians(28)
        P = [(math.cos(a0 + (a1 - a0) * k / 8) * 0.985, math.sin(a0 + (a1 - a0) * k / 8) * 0.985) for k in range(9)]
        P += [(math.cos(a1 - (a1 - a0) * k / 8) * 0.885, math.sin(a1 - (a1 - a0) * k / 8) * 0.885) for k in range(9)]
        o = prism(P, 0.01, M['fr'], y=-0.02, bevel=0)
        o['noline'] = True


WEAPONS.update({
    'fx_shot_popart': (fx_shot_popart, V_FX, NAVY),
    'fx_beam_popart': (fx_beam_popart, V_FX, NAVY),
    'fx_boom_popart': (fx_boom_popart, V_FX, NAVY),
    'fx_smoke_popart': (fx_smoke_popart, V_FX, NAVY),
    'fx_ring_popart': (fx_ring_popart, V_FX, NAVY),
})
