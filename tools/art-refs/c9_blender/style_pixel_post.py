"""`pixel` 후처리: raw 렌더 -> 진짜 픽셀 그림 (c10 떼 -> c11 무기마다 팔레트).

1) 긴 변 ART 픽셀로 줄임: 큰 그림을 팔레트로 바꾼 뒤 칸마다 다수결 (평균이 아니라 -> 손으로 찍은 듯 또렷)
2) 팔레트 = 색 사다리(ramp) 몇 줄. 사다리마다 [테, 그늘 .. 밝음]. 그늘은 남보라 쪽, 밝음은 노랑 쪽으로 돌린 색 (hue shift)
3) 외톨이 점 정리 (8 이웃에 같은 색이 없으면 이웃 다수 색으로) · 튀어나온 실루엣 점 지움
4) 왼쪽 위 가장자리만 한 단 밝힘 (빛 쪽 테두리 빛, 어두운 단은 그대로)
5) 1px sel-out: 테 색이 하나가 아니라 맞닿은 칸의 사다리에서 가장 어두운 색 (붉은 몸 옆은 검붉게, 쇠 옆은 남색).
   두꺼운 스티커 테 없음
6) 정수배 NEAREST 로 키움

post.py 는 자른 뒤 긴 변을 256 으로 LANCZOS 줄이는데, 자른 긴 변이 242 면 여백 7 을 더해 꼭 256 이 되어
크기가 안 바뀐다 (흐림 없음). 그래서 ART * SCALE = 240 으로 두고 양 끝에 거의 안 보이는 점(알파 9)을 찍어 242 로 맞춘다.

팔레트는 Blender 쪽 (samples_pixel) 도 읽는다 -> 이 파일 맨 위는 numpy 만 (PIL 은 post 안에서).
"""
import os
import sys
import numpy as np

ALPHA_CUT = 0.42

# ---------------------------------------------------------------- 팔레트 (사다리: [테, 어둠 -> 밝음])
# c10 떼 (박쥐 · 모기 · 까마귀) 그대로의 색, 테만 사다리별로
SWARM = {
    'gray': ['#17121c', '#2b2430', '#43394a', '#655a68', '#948a92', '#c9bfbd', '#efe7dc'],
    'blood': ['#1e0a14', '#5c1e2c', '#933a3a', '#c8664f', '#e7a37a'],
    'navy': ['#0c0e1e', '#232a45', '#3a4870', '#61729e', '#9aaccc'],
    'brown': ['#170e12', '#3e2a2a', '#64443a', '#8f6a50', '#bf9a72'],
    'gold': ['#2a1a10', '#d9b65a'],
    'glass': ['#1a2430', '#9ab4c2'],
}
# 권총: 푸른 쇠 · 붉은 나무 · 놋쇠
GUN = {
    'steel': ['#0d0c1a', '#22223a', '#3c4462', '#62708f', '#97a8bc', '#d7e0d8'],
    'wood': ['#1c0c14', '#45192a', '#712f2c', '#a0503a', '#cd7f4e'],
    'brass': ['#26120e', '#6a3620', '#a8682c', '#dba646', '#f6e092'],
}
# 늑대: 찬 그늘의 잿빛 털 · 따뜻한 크림 배 · 붉은 입 · 호박 눈
WOLF = {
    'fur': ['#0e0c18', '#23223a', '#3e4058', '#646880', '#9599a6', '#bfc0c4'],
    'cream': ['#1e1418', '#6e6460', '#a49a8c', '#d2c8b4', '#f0e8d2'],
    'mouth': ['#1a0812', '#4e1024', '#972636', '#d9584a'],
    'eye': ['#2a1206', '#ffc23a'],
}
# 드래곤: 핏빛 비늘 · 어두운 포도색 날개막 · 뼈빛 뿔/배 · 불 눈
DRAGON = {
    'scale': ['#13071a', '#33102e', '#621a34', '#9c2c36', '#cf5236', '#f08c4c'],
    'memb': ['#120818', '#2a1030', '#4a1a3c', '#722c48', '#a04a50'],
    'bone': ['#1c1016', '#54382e', '#8e6c4e', '#c6a676', '#efe0b0'],
    'fire': ['#3a1006', '#ff8a2a', '#ffe066'],
}
# c11 4차 --------------------------------------------------------------
# 비행 접시: 푸른 쇠 접시 · 하늘빛 유리 돔 · 노랑/빨강 등 · 초록 끌개 빛 · 붉은 작은 적
UFO = {
    'hull': ['#0d0c1a', '#22223a', '#3c4462', '#62708f', '#97a8bc', '#d7e0d8'],
    'dome': ['#081626', '#163a5a', '#2a6e96', '#56b2d6', '#a8e8f6'],
    'beam': ['#0a2418', '#1e6a3e', '#3cb866', '#8cf09a'],
    'imp': ['#1e0a14', '#7a2030', '#c84040', '#f07a52'],
    'lamp': ['#2a1206', '#ffd23a'],
    'lamp2': ['#2a0610', '#ff4a5a'],
}
# 게 외계인: 형광 연두 몸 (두 단) · 붉은 눈 · 쇠 레이저 구멍 · 분홍 레이저
ALIEN = {
    'body': ['#08160c', '#18402a', '#2c7a3c', '#58c048', '#a8ec6a'],
    'metal': ['#0d0c1a', '#3c4462', '#97a8bc'],
    'eye': ['#2a0610', '#ff3a4a'],
    'laser': ['#2a0620', '#ff5ad0', '#ffd0f4'],
}
# 슬라임: 초록 젤 사다리 · 안에 갇힌 적 그림자 (탁한 올리브) · 흰빛 반짝
JELLY = {
    'jel': ['#06140c', '#0f3a22', '#1a6234', '#2e9440', '#5cc84c', '#a6ec7c'],
    'inner': ['#0a1008', '#1a2c14', '#2a4220'],
    'shine': ['#0e2a18', '#eaffdc'],
    'eye': ['#2a0610', '#ff4a3a'],
}
# 쌍권총: 은빛 쇠 · 검은 쇠 · 붉은 나무 손잡이 · 놋쇠 · 총구 불꽃
DUAL = {
    'steel': ['#0d0c1a', '#2a3048', '#4c5878', '#8494b0', '#c4d0dc', '#eef2ea'],
    'black': ['#0a0a14', '#1c2034', '#30385a', '#4c5a86', '#7486b4'],
    'grip': ['#1c0c14', '#45192a', '#712f2c', '#a0503a', '#cd7f4e'],
    'brass': ['#26120e', '#6a3620', '#a8682c', '#dba646', '#f6e092'],
    'fire': ['#3a1006', '#ff7a1a', '#ffc23a', '#fff6b0'],
}
PALS = {'arm_pistol': GUN, 'arm_su_wolf': WOLF, 'arm_dragon': DRAGON,
        'arm_ufo': UFO, 'arm_sl_alien': ALIEN, 'arm_f_jelly': JELLY, 'arm_dual': DUAL}
ART = {'arm_pistol': 40, 'arm_su_wolf': 40, 'arm_dragon': 40, 'arm_sw_bats': 40,       # 긴 변 픽셀 (x 240/ART 배로 키움)
       'arm_ufo': 42, 'arm_sl_alien': 35, 'arm_f_jelly': 40, 'arm_dual': 42}
# 판 컷 (C11_CUT=board): 28px 받침에서 그림 한 칸 ≈ 화면 한 칸. 외계인은 칸 하나 = 2px (11칸 x2 + 테 2)
ART_BOARD = {'arm_ufo': 28, 'arm_sl_alien': 24, 'arm_f_jelly': 26, 'arm_dual': 28}

# c11 5차 (12-05, 전부 굽기): 무기마다 사다리 몇 줄. 같은 사다리를 여러 무기가 나눠 씀
R = {
    'steel': GUN['steel'], 'black': DUAL['black'], 'silver': DUAL['steel'], 'brass': GUN['brass'],
    'wood': GUN['wood'], 'fire': DUAL['fire'],
    'red': ['#1e0a14', '#5c1424', '#9a2232', '#d43c3c', '#f47a5a'],
    'ice': ['#0a1a2a', '#1e4a6e', '#3a86b0', '#74c6e6', '#c4f2fa', '#f4feff'],
    'pink': ['#2a0620', '#a01a78', '#ff5ad0', '#ffd0f4'],
    'cyan': ['#06202a', '#1aa0c8', '#7ae8ff', '#e4fcff'],
    'yellow': ['#2a1a06', '#8a5a10', '#d8a020', '#ffe050', '#fff8b0'],
    'purple': ['#140a22', '#2e1a4a', '#4e2e7a', '#7a4ab0', '#b07ae0', '#e0c0ff'],
    'orange': ['#2a0e06', '#7a2e10', '#c45a1a', '#f08a2a', '#ffc060'],
    'white': ['#14121c', '#5a5a70', '#9a9aae', '#d6d6de', '#fafaf4'],
    'teal': ['#06181a', '#124a4a', '#1e7a72', '#3cb0a0', '#8ae6cc'],
    'olive': ['#10140a', '#2a3418', '#465a26', '#6e8a36', '#a8c060'],
    'navy': ['#06080f', '#141a2a', '#26304a', '#3e4c6e', '#6a7ca0'],
    'slate': ['#0c0a18', '#1e1c34', '#34345a', '#525a86', '#8090b8'],
    'tan': ['#1a120a', '#5a4428', '#8e7044', '#c0a066', '#e6d6a0'],
    'crate': ['#1a0e08', '#4a2c14', '#7a4c22', '#ae7836', '#dcae5c'],
    'oil': ['#05040a', '#14101e', '#241c34', '#3a2e52'],
    'iron': ['#08080e', '#1a1a26', '#2e2e40', '#4a4a60', '#7a7a90', '#b0b0c0'],
    'copper': ['#1a0a06', '#5a2a14', '#9a4e24', '#d48040', '#f4c080'],
    'acid': ['#120620', '#3a1060', '#6a20a0', '#a050e0', '#d8a0ff'],
    'ground': ['#0c0a0a', '#2a2220', '#463a34', '#6a5a4e'],
    'cream': WOLF['cream'],
    'chitin': ['#14060a', '#3a0e12', '#6a1a1a', '#9a2e22', '#c85a3a'],
    'imp': UFO['imp'],
}
_G = {'laser': ['#2a0620', '#ff5ad0', '#ffd0f4'], 'gold': ['#2a1a06', '#ffd36b', '#fff6b0'],
      'eye': ['#06202a', '#7ae8ff', '#e4fcff'], 'lamp': ['#2a0610', '#ff4a5a'],
      'shine': ['#0e1a2a', '#eaffff'], 'fire': DUAL['fire']}


def _p(*keys, **glows):
    """사다리 R[키] 들 + 강조색 (이름이 ACCENTS 에 든 것)."""
    out = {k: R[k] for k in keys}
    out.update(glows)
    return out


PALS.update({
    'arm_laser': _p('slate', 'white', laser=['#2a0620', '#a01a78', '#ff5ad0', '#ffd0f4']),
    'arm_bouncer': _p('teal', 'black', 'brass', gold=_G['gold']),
    'arm_bubble': _p('steel', 'brass', 'imp', glass=['#0a1a2a', '#2a6e96', '#56b2d6', '#a8e8f6', '#eaffff'],
                     eye=['#2a0610', '#ffd23a']),
    'arm_penguin': _p('navy', 'white', 'orange', 'ice', shine=['#0e1a2a', '#ffffff']),
    'arm_drone': _p('steel', 'orange', 'white', eye=['#06202a', '#7ae8ff', '#e4fcff'], lamp=['#2a0610', '#ff4a5a']),
    'arm_banana': _p('purple', 'brass', fire=DUAL['fire']),
    'arm_g_burst': _p('black', 'tan', 'brass', fire=['#3a1006', '#ffc23a', '#fff6b0']),
    'arm_g_spread': _p('red', 'steel', 'brass', laser=['#2a0620', '#ff9ad5', '#ffe8f6']),
    'arm_g_candy': _p('orange', 'black', 'white', laser=['#2a0620', '#e0408a', '#ff9ac8', '#ffe8f2']),
    'arm_m_lasergrid': _p('steel', 'black', laser=['#2a0610', '#c8102a', '#ff4a5a', '#ffd0d4'],
                          lamp=['#2a1206', '#ffd23a']),
    'arm_tr_ice': _p('ice', 'steel', lamp=['#2a0610', '#ff4a5a']),
    'arm_tr_peel': _p('red', 'steel', 'oil', 'yellow', shine=['#0e1a2a', '#7ae0ff', '#e0a0ff']),
    'arm_a_cluster': _p('olive', 'black', 'yellow', fire=DUAL['fire']),
    'arm_a_gifts': _p('crate', 'steel', 'red', 'white'),
    'arm_a_balloons': _p('black', 'red', 'brass', 'tan'),
    'arm_c_ambulance': _p('white', 'red', 'black', glass=['#081626', '#2a6e96', '#56b2d6', '#a8e8f6'],
                          lamp=['#06102a', '#3a8aff', '#c0e0ff'], fire=['#2a0610', '#ff4a5a']),
    'arm_c_skate': _p('yellow', 'black', 'silver', fire=DUAL['fire'], glass=['#081626', '#56b2d6', '#a8e8f6']),
    'arm_c_sled': _p('red', 'black', 'ice', 'silver', glass=['#081626', '#56b2d6', '#a8e8f6']),
    'arm_s_woofer': _p('purple', 'black', 'silver', 'brass', shine=['#1a0a2a', '#c8a0ff', '#f0e4ff']),
    'arm_sp_yoyo': _p('silver', 'red', 'black'),
    'arm_sp_basket': _p('iron', 'brass', 'ground', fire=['#3a1006', '#ff7a1a', '#ffc23a']),
    'arm_sp_donut': _p('brass', 'silver', 'black'),
    'arm_f_acid': _p('acid', 'ground', 'cream', shine=['#1a0a2a', '#f0d8ff']),
    'arm_r_ion': _p('steel', 'copper', eye=['#06202a', '#1aa0c8', '#7ae8ff', '#e4fcff']),
    'arm_r_hyper': _p('orange', 'steel', fire=['#3a2a06', '#ffd23a', '#fff7a8', '#ffffff']),
    'arm_th_cake': _p('white', 'steel', 'ice', eye=['#06202a', '#7ae8ff', '#e4fcff']),
    'arm_sw_ants': _p('chitin', 'black', shine=['#2a1206', '#ffb060']),
    'arm_sw_ladybug': _p('red', 'black', 'brass', fire=DUAL['fire']),
    'arm_sl_spark': _p('yellow', 'purple', eye=['#2a1a06', '#ffffff'], fire=['#3a2a06', '#ffeb3c', '#fffbd0']),
    # 12-05 다시 배정 (픽셀로 온 무기)
    'arm_g_pulse': _p('white', 'slate', laser=['#062a22', '#14b890', '#3cffd0', '#d8fff4']),
    'arm_tr_glue': _p('iron', 'imp', glue=['#1e0c04', '#5e300a', '#a0620e', '#dc9a1c', '#ffcc48', '#fff0a8'],
                      shine=['#2a1a06', '#fff8d8'], eye=['#2a1206', '#ffd23a']),
    'arm_a_ducks': _p('olive', 'yellow', 'silver', glass=['#081626', '#2a6e96', '#a8e8f6'],
                      shine=['#0e1a2a', '#eaf4e0']),
})
PALS['arm_tr_ice'] = _p('ice', 'steel', 'imp', lamp=['#2a0610', '#ff4a5a'])
PALS['arm_a_gifts'] = _p('crate', 'steel', 'red', 'white', fire=DUAL['fire'])
PALS['arm_g_spread'] = _p('red', 'steel', 'brass', 'black', laser=['#2a0620', '#e0408a', '#ff9ad5', '#ffe8f6'])
PALS['arm_f_acid'] = _p('acid', 'ground', 'cream', shine=['#1a0a2a', '#f0d8ff'])
ART.update({k: 40 for k in PALS if k not in ART})
ART.update({'arm_sw_mosquito': 36, 'arm_laser': 46, 'arm_r_hyper': 46, 'arm_r_ion': 44, 'arm_m_lasergrid': 42,
            'arm_c_ambulance': 42, 'arm_c_skate': 42, 'arm_c_sled': 42})
ART_BOARD.update({k: 27 for k in PALS if k not in ART_BOARD})
ART_BOARD.update({'arm_sw_mosquito': 26, 'arm_laser': 30, 'arm_r_hyper': 30, 'arm_r_ion': 30, 'arm_c_ambulance': 28,
                  'arm_c_skate': 28, 'arm_c_sled': 28, 'arm_g_burst': 28, 'arm_g_spread': 28})
ACCENTS = {'gold', 'glass', 'eye', 'fire', 'lamp', 'lamp2', 'shine', 'laser'}   # 작아도 살리는 색 (눈빛)
N4 = ((-1, 0), (1, 0), (0, -1), (0, 1))
N8 = N4 + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _hex(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def _wid():
    """post.py 가 부르는 곳의 무기 id (post(im) 에는 이미지만 오므로)."""
    f = sys._getframe(1)
    while f is not None:
        if 'wid' in f.f_locals:
            return f.f_locals['wid']
        f = f.f_back
    return None


def _lab(rgb):
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _build(pal):
    """팔레트 표: 색 · 사다리 번호 · 사다리 안 단 · 테 여부 · 강조색 · 한 단 밝은 색 · 그 사다리 테."""
    cols, ramp, step, isout, acc = [], [], [], [], []
    for r, (key, hs) in enumerate(pal.items()):
        for k, h in enumerate(hs):
            cols.append(_hex(h)); ramp.append(r); step.append(k); isout.append(k == 0); acc.append(key in ACCENTS)
    cols, ramp, step = np.array(cols), np.array(ramp), np.array(step)
    n = len(cols)
    up, outc = np.arange(n), np.zeros(n, int)
    for i in range(n):
        same = np.where(ramp == ramp[i])[0]
        outc[i] = same[step[same].argmin()]
        nxt = same[step[same] == step[i] + 1]
        if len(nxt) and step[i] >= 1:
            up[i] = nxt[0]
    return cols, ramp, step, np.array(isout), np.array(acc), up, outc


def _quant(rgb, cols, isout):
    d = ((_lab(rgb)[..., None, :] - _lab(cols)) ** 2).sum(-1)
    d[..., isout] += 1e9          # 테 색은 안쪽에 안 씀
    return d.argmin(-1)


def _nb(I, offs):
    H, W = I.shape
    P = np.pad(I, 1, constant_values=-1)
    return [P[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy, dx in offs]


def _post_legacy(im):
    from PIL import Image
    wid = _wid()
    pal = PALS.get(wid, SWARM)
    art = ART.get(wid, 30)
    if os.environ.get('C11_CUT') == 'board':
        art = ART_BOARD.get(wid, art)
    scale = 240 // art
    cols, ramp, step, isout, acc, up, outc = _build(pal)
    a = np.asarray(im, dtype=np.float32) / 255
    ys, xs = np.where(a[..., 3] > 0.03)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape[:2]
    s = (art - 2) / max(w, h)                         # 테 1px 씩
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    full = _quant(np.clip(a[..., :3], 0, 1), cols, isout)
    op = a[..., 3] > 0.5
    yy = (np.arange(h) * th // h)[:, None].repeat(w, 1)
    xx = (np.arange(w) * tw // w)[None, :].repeat(h, 0)
    cnt = np.zeros((th, tw, len(cols)), np.float32)
    wgt = np.where(acc[full], 3.0, 1.0).astype(np.float32)
    np.add.at(cnt, (yy[op], xx[op], full[op]), wgt[op])
    tot = np.zeros((th, tw), np.float32)
    np.add.at(tot, (yy, xx), 1.0)
    cov = np.zeros((th, tw), np.float32)
    np.add.at(cov, (yy[op], xx[op]), 1.0)
    mask = cov / np.maximum(tot, 1) > ALPHA_CUT
    H, W = th + 2, tw + 2
    I = np.full((H, W), -1, int)
    I[1:-1, 1:-1] = np.where(mask, cnt.argmax(-1), -1)
    # 외톨이 점: 8 이웃에 같은 색이 하나도 없으면 (눈빛 같은 강조색 빼고) 이웃에서 가장 많은 색으로
    for _ in range(2):
        nbs = np.stack(_nb(I, N8))
        lone = (I >= 0) & ((nbs == I[None]).sum(0) == 0) & ~acc[np.maximum(I, 0)]
        for y, x in zip(*np.where(lone)):
            v = nbs[:, y, x]
            v = v[v >= 0]
            if len(v):
                vals, c = np.unique(v, return_counts=True)
                I[y, x] = vals[c.argmax()]
    # 혼자 튀어나온 실루엣 점 (4 이웃이 다 빈칸) 지움
    near = sum((q >= 0).astype(int) for q in _nb(I, N4))
    I = np.where((I >= 0) & (near == 0), -1, I)
    # 빛 쪽 (위 · 왼쪽) 가장자리만 한 단 밝힘. 어두운 두 단은 그대로 (빛이 안 닿는 곳, 테처럼 둘러지지 않게)
    upn, dnn, lfn, rtn = _nb(I, N4)
    k = np.maximum(I, 0)
    edge = (I >= 0) & ((upn < 0) | (lfn < 0)) & (step[k] >= 3) & ~acc[k]
    I = np.where(edge, up[k], I)
    # sel-out: 빈칸 중 네 이웃에 그림이 있으면 -> 맞닿은 칸 사다리의 테 색 (여럿이면 많은 쪽, 같으면 어두운 칸 쪽)
    nbs = np.stack(_nb(I, N4))
    ring = (I < 0) & (nbs >= 0).any(0)
    for y, x in zip(*np.where(ring)):
        v = nbs[:, y, x]
        v = v[v >= 0]
        vals, c = np.unique(ramp[v], return_counts=True)
        best = vals[c == c.max()]
        r = best[0] if len(best) == 1 else ramp[v[step[v].argmin()]]
        I[y, x] = outc[np.where(ramp == r)[0][0]]
    out = np.zeros((H, W, 4), np.uint8)
    o = I >= 0
    out[o, :3] = (cols[I[o]] * 255 + 0.5).astype(np.uint8)
    out[o, 3] = 255
    img = Image.fromarray(out, 'RGBA').resize((W * scale, H * scale), Image.NEAREST)
    # 자른 긴 변이 242 가 되게 (post.py 가 256 으로 크기를 안 바꾸게)
    L = max(W, H) * scale
    pad = (242 - L) // 2 if L <= 242 else 0
    cw, ch = W * scale + (2 * pad if W >= H else 0), H * scale + (2 * pad if H > W else 0)
    can = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ox, oy = (pad if W >= H else 0), (pad if H > W else 0)
    can.paste(img, (ox, oy))
    if pad:
        c = can.load()
        if W >= H:
            c[0, ch // 2] = (23, 18, 28, 9); c[cw - 1, ch // 2] = (23, 18, 28, 9)
        else:
            c[cw // 2, 0] = (23, 18, 28, 9); c[cw // 2, ch - 1] = (23, 18, 28, 9)
    return can


# ===================================================================== c11 2차 (12-05): 자료 렌더 -> 손 찍기
# style_pixel.py 가 R=재질 번호 · G=빛 · B=깊이 로 렌더하고 옆 JSON 에 재질마다 base/shadow/light 색을 적는다.
# 여기서 고정 격자 위에 사다리 단을 직접 찍는다:
#   1) 격자: 카드 48 (x5) · 판 30 (x8) 고정 (한 칸 크기가 모든 무기에서 같게). 격자 위상 16 가지 중 칸이 가장 깨끗한 것
#   2) 칸마다 재질 다수결 (강조색 x3) -> 그 재질 화소의 빛 단 다수결 (그늘 | 바탕 | 밝음 [| 반짝])
#   3) 다듬기: 실루엣 홈 메움 · 외톨이 칸 · 외톨이 단 (같은 재질 안 이웃에 같은 단이 없으면)
#   4) 깊이 금: 앞 물체 뒤로 넘어가는 칸은 그 사다리 가장 어두운 안쪽 단 (겹친 두 물체가 갈라져 보이게)
#   5) 빛 테두리: 위 · 왼쪽이 빈칸 (또는 뒤 물체) 인 칸은 한 단 밝게 (그늘 단은 그대로)
#   6) sel-out 1px: 맞닿은 칸 사다리의 테 색 (검정 하나가 아님)
GRID = {'card': 48, 'board': 30}
FIX = {'card': {'arm_sl_alien': 46}, 'board': {'arm_sl_alien': 24}}   # 칸 그림 (외계인 11칸) 은 칸 배수로
T1, T2, THL = 0.26, 0.64, 0.86    # 빛 문턱: 그늘 | 바탕 | 밝음 | 반짝 (hl 재질만)
DTH = 0.14                         # 깊이 금 문턱 (월드 단위, 모델 긴 변 ~2)
ACC_W = 3.0
SELOUT_LIT = os.environ.get('PX_SELOUT', '1') == '1'   # 빛 쪽 테 한 단 밝게


def _find_local(name, pred=lambda v: True):
    f = sys._getframe(1)
    while f is not None:
        v = f.f_locals.get(name)
        if v is not None and pred(v):
            return v
        f = f.f_back
    return None


def _ramps(pal):
    keys = list(pal)
    return keys, [np.array([_hex(h) for h in pal[k]]) for k in keys]


def _match(hexc, keys, ramps, prefer=None):
    """색 -> (사다리, 단). 똑같은 색이 있으면 그것, 없으면 Lab 가장 가까운 (테 단 빼고)."""
    c = np.array(_hex(hexc))
    order = ([prefer] if prefer is not None else []) + [r for r in range(len(ramps)) if r != prefer]
    for r in order:
        d = np.abs(ramps[r] - c).max(1)
        if d.min() < 1.5 / 255:
            return r, int(d.argmin())
    if prefer is not None:
        d = ((_lab(ramps[prefer][1:]) - _lab(c)) ** 2).sum(-1)
        return prefer, int(d.argmin()) + 1
    best = (1e9, 0, 1)
    for r, rc in enumerate(ramps):
        d = ((_lab(rc[1:]) - _lab(c)) ** 2).sum(-1)
        if d.min() < best[0]:
            best = (d.min(), r, int(d.argmin()) + 1)
    return best[1], best[2]


def _mat_table(mats, keys, ramps):
    n = len(mats) + 1
    R_ = np.zeros(n, int); KS = np.ones(n, int); KB = np.ones(n, int); KL = np.ones(n, int); KH = np.ones(n, int)
    GL = np.zeros(n, bool); FL = np.zeros(n, bool)
    for i, m in enumerate(mats, 1):
        acc = bool(m['glow'])
        r, kb = _match(m['base'], keys, ramps)
        if keys[r] in ACCENTS:
            acc = True
        _, ks = _match(m['shadow'], keys, ramps, prefer=r)
        _, kl = _match(m['light'], keys, ramps, prefer=r)
        top = len(ramps[r]) - 1
        R_[i], KB[i], KS[i], KL[i] = r, kb, max(1, ks), kl
        KH[i] = min(top, kl + 1)          # 빛을 바로 받는 좁은 곳 (원통 윗줄) 은 한 단 더
        GL[i], FL[i] = acc, bool(m['flat'])
        if m.get('two_tone'):
            KL[i] = KH[i] = kb
    return R_, KS, KB, KL, KH, GL, FL


def _grid(mid, op, s, oy, ox, nm, wgt):
    ys, xs = np.nonzero(op)
    cy = np.floor(ys * s + oy).astype(int)
    cx = np.floor(xs * s + ox).astype(int)
    th, tw = cy.max() + 1, cx.max() + 1
    cell = cy * tw + cx
    m = mid[ys, xs]
    cnt = np.bincount(cell * nm + m, weights=wgt[m], minlength=th * tw * nm).reshape(th * tw, nm)
    raw = np.bincount(cell * nm + m, minlength=th * tw * nm).reshape(th * tw, nm)
    win = cnt.argmax(1)
    tot = raw.sum(1)
    area = 1.0 / (s * s)
    imp = (tot - raw[np.arange(len(win)), win]).sum() + np.minimum(tot, np.maximum(area - tot, 0)).sum()
    return dict(th=th, tw=tw, cell=cell, ys=ys, xs=xs, m=m, win=win, tot=tot, area=area, imp=imp)


def _nbs(A, offs, fill=-1):
    H, W = A.shape
    P = np.pad(A, 1, constant_values=fill)
    return [P[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy, dx in offs]


def post(im):
    wid = _wid()
    rawp = _find_local('p', lambda v: isinstance(v, str) and v.endswith('.png'))
    jp = rawp[:-4] + '.json' if rawp else None
    if not jp or not os.path.exists(jp):
        return _post_legacy(im)
    import json
    meta = json.load(open(jp, encoding='utf-8'))
    cut = 'board' if os.environ.get('C11_CUT') == 'board' else 'card'
    art = FIX[cut].get(wid, GRID[cut])
    scale = 240 // GRID[cut]
    pal = PALS.get(wid, SWARM)
    keys, ramps = _ramps(pal)
    Rm, KS, KB, KL, KH, GL, FL = _mat_table(meta['mats'], keys, ramps)
    nm = len(Rm)
    d0, d1 = meta['depth']

    a = np.asarray(im.convert('RGBA'))
    op = a[..., 3] > 127
    ys, xs = np.where(op)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    op = a[..., 3] > 127
    mid = np.where(op, np.clip(a[..., 0].astype(int), 0, nm - 1), 0)
    lv = a[..., 1] / 255.0
    dep = d0 + a[..., 2] / 255.0 * (d1 - d0)
    h, w = op.shape
    # 화소마다 단 (빛 문턱)
    stp = np.where(lv < T1, KS[mid], np.where(lv < T2, KB[mid], np.where(lv < THL, KL[mid], KH[mid])))
    stp = np.where(FL[mid], KB[mid], stp)
    wgt = np.where(GL, ACC_W, 1.0)
    exact = wid in FIX[cut]              # 칸 그림: 칸 배수로 딱 (위상 찾기 없음)
    s = (art - 2) / max(w, h) * 0.9999 if exact else (art - 3) / max(w, h)
    best = None
    phases = (0.0,) if exact else (0.0, 0.25, 0.5, 0.75)
    for oy in phases:
        for ox in phases:
            g = _grid(mid, op, s, oy, ox, nm, wgt)
            if best is None or g['imp'] < best['imp']:
                best = g
    g = best
    th, tw = g['th'], g['tw']
    nc = th * tw
    win = g['win']
    mask = g['tot'] / g['area'] > ALPHA_CUT
    # 이긴 재질 화소만으로 단 다수결 · 깊이 평균
    sel = g['m'] == win[g['cell']]
    sv = stp[g['ys'], g['xs']][sel]
    cs = g['cell'][sel]
    sc_ = np.bincount(cs * 8 + sv, minlength=nc * 8).reshape(nc, 8)
    S = sc_.argmax(1)
    dsum = np.bincount(cs, weights=dep[g['ys'], g['xs']][sel], minlength=nc)
    dn = np.bincount(cs, minlength=nc)
    D = dsum / np.maximum(dn, 1)
    H, W = th + 2, tw + 2
    Mi = np.zeros((H, W), int)
    St = np.zeros((H, W), int)
    Dp = np.full((H, W), 1e9)
    Mi[1:-1, 1:-1] = np.where(mask, win, 0).reshape(th, tw)
    St[1:-1, 1:-1] = S.reshape(th, tw)
    Dp[1:-1, 1:-1] = D.reshape(th, tw)

    def nb_major(y, x, offs=N8):
        vs = [(Mi[y + dy, x + dx], St[y + dy, x + dx], Dp[y + dy, x + dx]) for dy, dx in offs
              if 0 <= y + dy < H and 0 <= x + dx < W and Mi[y + dy, x + dx] > 0]
        if not vs:
            return None
        ms = [v[0] for v in vs]
        mm = max(set(ms), key=ms.count)
        ss = [v[1] for v in vs if v[0] == mm]
        return mm, max(set(ss), key=ss.count), min(v[2] for v in vs if v[0] == mm)

    # 3) 실루엣 홈 메움 (네 이웃 중 셋 이상이 그림) · 혼자 뜬 칸 지움 (강조색은 둠)
    for _ in range(2):
        n4 = sum((q > 0).astype(int) for q in _nbs(Mi, N4, 0))
        for y, x in zip(*np.where((Mi == 0) & (n4 >= 3))):
            r = nb_major(y, x, N4)
            if r:
                Mi[y, x], St[y, x], Dp[y, x] = r
    n4 = sum((q > 0).astype(int) for q in _nbs(Mi, N4, 0))
    Mi[(Mi > 0) & (n4 == 0) & ~GL[Mi]] = 0
    # 외톨이 재질 칸 (8 이웃에 같은 재질 없음, 강조색 빼고)
    for _ in range(2):
        same = sum((q == Mi).astype(int) for q in _nbs(Mi, N8, -5))
        for y, x in zip(*np.where((Mi > 0) & (same == 0) & ~GL[Mi])):
            r = nb_major(y, x)
            if r:
                Mi[y, x], St[y, x], Dp[y, x] = r
    # 외톨이 단: 같은 재질 이웃이 셋 이상인데 같은 단이 하나도 없으면 -> 그 이웃들의 다수 단
    for _ in range(2):
        nM = np.stack(_nbs(Mi, N8, -5)); nS = np.stack(_nbs(St, N8, -5))
        sm = nM == Mi[None]
        ss = sm & (nS == St[None])
        bad = (Mi > 0) & (sm.sum(0) >= 3) & (ss.sum(0) == 0)
        for y, x in zip(*np.where(bad)):
            v = nS[:, y, x][sm[:, y, x]]
            vals, c = np.unique(v, return_counts=True)
            St[y, x] = vals[c.argmax()]
    # 바둑판 단 (45° 빗면에서 생김): 같은 재질 네 이웃 중 셋 이상이 다른 한 단이면 그 단으로 (차례로 고쳐 번지지 않게)
    for _ in range(2):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                m = Mi[y, x]
                if m <= 0:
                    continue
                ks = [St[y + dy, x + dx] for dy, dx in N4 if Mi[y + dy, x + dx] == m]
                if len(ks) >= 3:
                    vals, c = np.unique(ks, return_counts=True)
                    if c.max() >= 3 and vals[c.argmax()] != St[y, x]:
                        St[y, x] = vals[c.argmax()]
    o = Mi > 0
    R = Rm[Mi]
    # 4) 깊이 금: 4 이웃 중 훨씬 앞 (DTH 보다 가까움) 인 칸이 있으면 이 칸은 뒤 -> 가장 어두운 안쪽 단
    #    비스듬히 보이는 면 (깊이가 고르게 늘어남) 은 금이 아님: 반대쪽 이웃과의 기울기만큼 문턱을 올림
    def jump(dy, dx):
        q, qd = _nbs(Mi, ((dy, dx),), 0)[0], _nbs(Dp, ((dy, dx),), 1e9)[0]
        pm, pd = _nbs(Mi, ((-dy, -dx),), 0)[0], _nbs(Dp, ((-dy, -dx),), 1e9)[0]
        grad = np.where(pm > 0, np.abs(pd - Dp), 0.0)
        return (q > 0) & (Dp - qd > DTH + 1.5 * grad), q
    behind = np.zeros_like(o)
    for dy, dx in N4:
        j, q = jump(dy, dx)
        behind |= o & j & ~GL[q]
    behind &= ~GL[Mi]
    St = np.where(behind, np.maximum(1, np.minimum(St - 2, 1)), St)
    # 5) 빛 테두리: 위 · 왼쪽이 빈칸이거나 뒤 물체면 한 단 밝게 (바탕 단 이상만, 평평한 재질 · 강조색 빼고)
    up_m = _nbs(Mi, ((-1, 0),), 0)[0]
    lf_m = _nbs(Mi, ((0, -1),), 0)[0]
    # 위 · 왼쪽 이웃이 뒤 물체 (그 이웃이 이 칸 때문에 깊이 금을 받은 칸)
    up_back = (up_m > 0) & _nbs(behind, ((-1, 0),), False)[0]
    lf_back = (lf_m > 0) & _nbs(behind, ((0, -1),), False)[0]
    rim = o & ((up_m == 0) | up_back | (lf_m == 0) | lf_back)
    rim &= ~GL[Mi] & ~FL[Mi] & (St >= KB[Mi]) & ~behind
    top = np.array([len(r) - 1 for r in ramps])
    GLR = np.array([keys[i] in ACCENTS for i in range(len(ramps))])
    St = np.where(rim, np.minimum(St + 1, top[R]), St)
    # 5b) 그늘 테두리: 아래 · 오른쪽이 빈칸이면 한 단 어둡게 (판판한 옆면도 부피가 보이게)
    dn_m = _nbs(Mi, ((1, 0),), 0)[0]
    rt_m = _nbs(Mi, ((0, 1),), 0)[0]
    shade = o & ((dn_m == 0) | (rt_m == 0)) & ~rim & ~behind & ~GL[Mi] & ~FL[Mi] & (St > KS[Mi])
    St = np.where(shade, np.maximum(St - 1, KS[Mi]), St)
    # 6) sel-out: 빈칸 중 네 이웃에 그림 -> 그 사다리 테 (여럿이면 많은 쪽, 같으면 어두운 칸 쪽)
    OUT = np.full((H, W), -1, int)          # 테 칸의 사다리
    nM = np.stack(_nbs(Mi, N4, 0)); nS = np.stack(_nbs(St, N4, 99))
    ring = ~o & (nM > 0).any(0)
    for y, x in zip(*np.where(ring)):
        m = nM[:, y, x]; k = nS[:, y, x]
        keep = m > 0
        rr = Rm[m[keep]]; kk = k[keep]
        vals, c = np.unique(rr, return_counts=True)
        bestr = vals[c == c.max()]
        OUT[y, x] = bestr[0] if len(bestr) == 1 else rr[kk.argmin()]
    out = np.zeros((H, W, 4), np.uint8)
    for y, x in zip(*np.where(o)):
        out[y, x, :3] = (ramps[R[y, x]][St[y, x]] * 255 + 0.5).astype(np.uint8); out[y, x, 3] = 255
    # 빛 쪽 (그림의 위 · 왼쪽에 붙은) 테는 사다리 한 단 위 (sel-out: 빛 받는 쪽 테는 덜 검게)
    dn_o = _nbs(Mi, ((1, 0),), 0)[0] > 0
    rt_o = _nbs(Mi, ((0, 1),), 0)[0] > 0
    up_o = _nbs(Mi, ((-1, 0),), 0)[0] > 0
    lf_o = _nbs(Mi, ((0, -1),), 0)[0] > 0
    lit_side = (dn_o | rt_o) & ~up_o & ~lf_o
    for y, x in zip(*np.where(OUT >= 0)):
        k = 1 if (SELOUT_LIT and lit_side[y, x] and not GLR[OUT[y, x]]) else 0
        out[y, x, :3] = (ramps[OUT[y, x]][k] * 255 + 0.5).astype(np.uint8); out[y, x, 3] = 255
    return _place(out, scale)


def _place(out, scale):
    """정수배 NEAREST 로 키우고, 긴 변이 꼭 242 가 되게 양 끝에 알파 9 점 (post.py 가 크기를 안 바꾸게: 흐림 없음)."""
    from PIL import Image
    H, W = out.shape[:2]
    img = Image.fromarray(out, 'RGBA').resize((W * scale, H * scale), Image.NEAREST)
    L = max(W, H) * scale
    extra = max(0, 242 - L)
    p0 = extra // 2
    cw, ch = W * scale + (extra if W >= H else 0), H * scale + (extra if H > W else 0)
    can = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    can.paste(img, ((p0 if W >= H else 0), (p0 if H > W else 0)))
    if extra:
        c = can.load()
        if W >= H:
            c[0, ch // 2] = (23, 18, 28, 9); c[cw - 1, ch // 2] = (23, 18, 28, 9)
        else:
            c[cw // 2, 0] = (23, 18, 28, 9); c[cw // 2, ch - 1] = (23, 18, 28, 9)
    return can
