"""glass 후처리: 조각 색 그림 -> 스테인드글라스.

입력 (Blender): 조각마다 정확한 한 색, 그리자유 = GRIS 색, 덧그은 납선 = LEADKEY 색.
1. 유리 조각 = 같은 색으로 이어진 덩어리 (LEADKEY 가 가름). 조각 경계 = 납선, 고른 굵기로 불림.
   바깥 테도 같은 납 (스티커 테 없음)
2. 유리: 조각마다 색 · 밝기 조금씩 다름, 줄무늬 · 얼룩 결, 납 가까이 갈색 바림 (매팅), 가운데 흰빛
3. 그리자유: 갈색 붓선 + 둘레 옅은 바림
4. 납: 어두운 쇠빛 + 가운데 가는 밝은 등
5. 어두운 판 위에서 은은한 색 번짐 (불 켠 창)
"""
import os
import numpy as np
from PIL import Image, ImageFilter

GRIS = (0x2b, 0x1a, 0x10)
LEADKEY = (255, 0, 255)
PAINT = (36, 22, 12)
MATTE = (70, 40, 20)
LEAD = (14, 14, 18)
RIDGE = (44, 44, 52)
K_LEAD = 0.0088     # 납 반폭 / 긴 변
K_DIST = 0.022      # 납에서 이 거리까지 바림
K_HALO = 0.012      # 번짐 / 긴 변

DIRS4 = ((0, 1), (0, -1), (1, 0), (-1, 0))
DIRS8 = DIRS4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _sh(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)


def _dil1(m, i):
    out = m.copy()
    for dy, dx in (DIRS8 if i % 2 else DIRS4):
        out |= _sh(m, dy, dx)
    return out


def _dilate(m, r):
    for i in range(r):
        m = _dil1(m, i)
    return m


def _blur(a, s):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s))).astype(np.float32) / 255


def _noise(h, w, gh, gw, seed, rot=0):
    rnd = np.random.RandomState(seed)
    S = int(max(h, w) * 1.5)
    small = Image.fromarray((rnd.rand(gh, gw) * 255).astype(np.uint8))
    big = small.resize((S, S), Image.BICUBIC)
    if rot:
        big = big.rotate(rot, Image.BICUBIC)
    y0 = (S - h) // 2; x0 = (S - w) // 2
    return np.asarray(big.crop((x0, y0, x0 + w, y0 + h))).astype(np.float32) / 255


def _components(valid, key):
    """같은 key 로 4-이웃 이어진 덩어리 번호 (가장 작은 화소 번호)."""
    H, W = valid.shape
    BIG = H * W
    idx = np.arange(H * W, dtype=np.int64).reshape(H, W)
    lbl = np.where(valid, idx, BIG)
    same = []
    for dy, dx in DIRS4:
        same.append(valid & _sh(valid, dy, dx) & (key == _sh(key, dy, dx)))
    for _ in range(400):
        old = lbl
        for (dy, dx), sm in zip(DIRS4, same):
            lbl = np.where(sm, np.minimum(lbl, _sh(lbl, dy, dx)), lbl)
        flat = lbl.ravel()
        for _ in range(4):
            ok = flat < BIG
            nf = flat.copy()
            nf[ok] = flat[flat[ok]]
            flat = nf
        lbl = flat.reshape(H, W)
        if np.array_equal(lbl, old):
            break
    return np.where(valid, lbl, -1)


def post(im):
    # 판 컷 (C11_CUT=board): 창 없이 대상만. 28px 에서 조각 색이 살게 바림은 옅게, 불 켠 창 번짐은 크게
    board = os.environ.get('C11_CUT') == 'board'
    k_halo = K_HALO * (2.0 if board else 1.0)
    matte = 0.26 if board else 0.42
    W0, H0 = im.size
    L = max(W0, H0)
    r = max(2, int(round(L * K_LEAD)))
    P = r + int(L * 0.05)
    src = np.zeros((H0 + 2 * P, W0 + 2 * P, 4), np.uint8)
    src[P:P + H0, P:P + W0] = np.asarray(im.convert('RGBA'))
    H, W = src.shape[:2]
    rgb = src[..., :3].astype(np.int32)
    A0 = src[..., 3] > 127
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    gris = A0 & (np.abs(rgb - np.array(GRIS)).max(-1) <= 3)
    cutm = A0 & (np.abs(rgb - np.array(LEADKEY)).max(-1) <= 3)
    A = A0 & ~cutm
    # 덧그은 납이 윤곽 밖으로 삐져나온 건 버림
    cutm &= _dilate(A, 5)
    A = A | (cutm & _dilate(A & ~cutm, 2))
    A |= cutm
    # 그리자유 · 덧그은 납 밑의 유리 = 둘레 유리 색으로 채움
    lab = np.where(A & ~gris & ~cutm, key, -1)
    unk = A & (gris | cutm)
    for _ in range(80):
        if not unk.any():
            break
        for dy, dx in DIRS4:
            s = _sh(lab, dy, dx)
            take = unk & (s >= 0)
            lab = np.where(take, s, lab)
            unk &= ~take
    # 유리 조각 = 같은 색 덩어리 (덧그은 납에서 끊김)
    comp = _components(A & ~cutm & (lab >= 0), lab)
    # 납선
    b = cutm.copy()
    for dy, dx in DIRS4:
        b |= (comp != _sh(comp, dy, dx)) & (comp >= 0)
    lead = _dilate(b, r)
    ridge = _dilate(b, max(1, r // 4)) & lead
    alpha = A | lead
    glass = A & ~lead
    base = np.stack([(lab >> 16) & 255, (lab >> 8) & 255, lab & 255], -1).astype(np.float32)
    # 조각마다 밝기 · 색 흔들기
    ids, inv = np.unique(np.where(glass, comp, -1), return_inverse=True)
    inv = inv.reshape(H, W)
    rnd = np.random.RandomState(5)
    pv = 1 + rnd.uniform(-0.09, 0.09, len(ids)).astype(np.float32)
    pt = rnd.uniform(-1, 1, (len(ids), 3)).astype(np.float32) * 6
    base = base * pv[inv][..., None] + pt[inv]
    # 조각마다 두께 차 (한쪽이 조금 진함)
    ang = rnd.uniform(0, 2 * np.pi, len(ids)).astype(np.float32)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    ph = (X * np.cos(ang)[inv] + Y * np.sin(ang)[inv]) / (L * 0.12)
    base = base * (1 + 0.10 * np.sin(ph + ang[inv] * 3))[..., None]
    # 납에서의 거리 -> 바림 (가장자리 갈색으로 어둡게)
    D = max(4, int(L * K_DIST))
    d = np.zeros((H, W), np.float32)
    cur = lead | ~A
    for i in range(D):
        cur = _dil1(cur, i)
        d += ~cur
    g = np.clip(d / D, 0, 1)
    g = g * g * (3 - 2 * g)
    streak = _noise(H, W, 9, 80, 3, rot=24)
    streak2 = _noise(H, W, 7, 110, 13, rot=-38)
    mott = _noise(H, W, 16, 16, 7)
    fine = _noise(H, W, 70, 70, 11)
    tex = 1 + 0.20 * (streak - 0.5) + 0.12 * (streak2 - 0.5) + 0.18 * (mott - 0.5) + 0.10 * (fine - 0.5)
    col = base * tex[..., None]
    # 바림: 납 쪽으로 갈색 물감
    m = (matte * (1 - g))[..., None]
    col = col * (1 - m) + np.array(MATTE, np.float32) * m * 0.6 + col * m * 0.25
    # 빛: 가운데 흰빛 + 밝은 얼룩
    hot = np.clip((mott - 0.55) * 3, 0, 1) * 0.10 + 0.10 * g ** 2
    col = col + (255 - col) * hot[..., None]
    # 그리자유: 바림 + 붓선
    gm = gris.astype(np.float32)
    wash = _blur(gm, L * 0.008)
    wk = (0.5 * np.clip(wash * 1.8, 0, 1))[..., None]
    col = col * (1 - wk) + np.array(MATTE, np.float32) * wk * 0.5
    ga = np.clip(_blur(gm, 0.9) * 1.25, 0, 1) * 0.94
    col = col * (1 - ga[..., None]) + np.array(PAINT, np.float32) * ga[..., None]
    col = np.clip(col, 0, 255)
    # 납
    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = np.where(glass[..., None], col, np.array(LEAD, np.float32))
    out[..., :3] = np.where((ridge & lead)[..., None], np.array(RIDGE, np.float32), out[..., :3])
    # 밝은 유리 빛이 납 가장자리로 살짝 번짐
    lit0 = np.where(glass[..., None], col, 0) / 255
    bl = np.stack([_blur(lit0[..., i], r * 0.6) for i in range(3)], -1)
    out[..., :3] = np.where(lead[..., None] & A[..., None], out[..., :3] + bl * 255 * 0.55, out[..., :3])
    a_soft = np.clip(_blur(alpha.astype(np.float32), 0.8) * 1.15, 0, 1)
    out[..., 3] = np.where(alpha, 1.0, a_soft) * 255
    # 불 켠 창 번짐 (바깥만, 옅게)
    lit = np.where(glass[..., None], col, 0) / 255
    s = L * k_halo
    ha = _blur(glass.astype(np.float32), s)
    hc = np.stack([_blur(lit[..., i], s) for i in range(3)], -1) / np.maximum(ha, 1e-3)[..., None]
    hc = np.clip(hc * 1.3, 0, 1)
    halo_a = np.clip(ha * (0.95 if board else 0.7) - 0.05, 0, 1)
    fa = out[..., 3:4] / 255
    hA = halo_a[..., None]
    ta = fa + hA * (1 - fa)
    comp_rgb = (out[..., :3] * fa + hc * 255 * hA * (1 - fa)) / np.maximum(ta, 1e-4)
    res = np.concatenate([comp_rgb, ta * 255], -1)
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), 'RGBA')
