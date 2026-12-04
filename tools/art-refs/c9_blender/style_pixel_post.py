"""c10 `pixel` 후처리: raw 렌더 -> 진짜 픽셀 그림.

1) 긴 변 ART 픽셀로 줄임 (미리 곱한 평균) -> 알파 문턱으로 딱 떨어진 실루엣
2) 정해진 팔레트(떼 가족 공용, 탁한 색 20)로 가장 가까운 색 (Lab)
3) 외톨이 픽셀 정리 -> 1px 어두운 테 -> 왼쪽 위 가장자리 1px 밝힘
4) 정수배 NEAREST 로 키움

post.py 는 자른 뒤 긴 변을 256 으로 LANCZOS 줄이는데, 자른 긴 변이 242 면 여백 7 을 더해 꼭 256 이 되어
크기가 안 바뀐다 (흐림 없음). 그래서 ART * SCALE = 240 으로 두고 양 끝에 거의 안 보이는 점(알파 9)을 찍어 242 로 맞춘다.
"""
import numpy as np
from PIL import Image

ART, SCALE = 30, 8          # 30px 그림 x8 = 240
ALPHA_CUT = 0.42

PAL_HEX = [
    '#17121c',                                  # 테 (보라 먹)
    '#2b2430', '#43394a', '#655a68', '#948a92', '#c9bfbd', '#efe7dc',   # 회보라 단
    '#5c1e2c', '#933a3a', '#c8664f', '#e7a37a',                         # 핏빛 단
    '#232a45', '#3a4870', '#61729e', '#9aaccc',                         # 까마귀 남청 단
    '#3e2a2a', '#64443a', '#8f6a50', '#bf9a72',                         # 박쥐 밤색 단
    '#d9b65a', '#9ab4c2',                                               # 눈 금빛 · 날개 유리
]
PAL = np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in PAL_HEX])
OUT_I = 0
ACCENT = [PAL_HEX.index('#d9b65a')]   # 눈빛


def _lab(rgb):
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


PAL_LAB = _lab(PAL)


def _quant(rgb):
    lab = _lab(rgb)
    d = ((lab[..., None, :] - PAL_LAB) ** 2).sum(-1)
    d[..., OUT_I] += 400          # 테 색은 테에만 (안쪽 깊은 그늘이 다 먹으로 가지 않게)
    return d.argmin(-1)


def post(im):
    a = np.asarray(im, dtype=np.float32) / 255
    al = a[..., 3]
    ys, xs = np.where(al > 0.03)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape[:2]
    inner = ART - 2                                  # 테 1px 씩
    s = inner / max(w, h)
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    # 큰 그림을 먼저 팔레트로 -> 칸마다 가장 많은 색 (평균이 아니라 다수결: 손으로 찍은 듯 또렷하게).
    # 눈빛 같은 작은 강조색은 무게를 더 줘서 살림
    full = _quant(np.clip(a[..., :3], 0, 1))
    op = a[..., 3] > 0.5
    yy = (np.arange(h) * th // h)[:, None].repeat(w, 1)
    xx = (np.arange(w) * tw // w)[None, :].repeat(h, 0)
    P = len(PAL)
    cnt = np.zeros((th, tw, P), np.float32)
    wgt = np.where(np.isin(full, ACCENT), 3.0, 1.0).astype(np.float32)
    np.add.at(cnt, (yy[op], xx[op], full[op]), wgt[op])
    tot = np.zeros((th, tw), np.float32)
    np.add.at(tot, (yy, xx), 1.0)
    cov = np.zeros((th, tw), np.float32)
    np.add.at(cov, (yy[op], xx[op]), 1.0)
    mask = cov / np.maximum(tot, 1) > ALPHA_CUT
    idx = cnt.argmax(-1)
    # 테를 둘 자리
    H, W = th + 2, tw + 2
    I = np.full((H, W), -1, int)
    I[1:-1, 1:-1] = np.where(mask, idx, -1)
    # 외톨이 정리: 네 이웃이 모두 같은 색인데 혼자 다르면 그 색으로
    for _ in range(2):
        P = np.pad(I, 1, constant_values=-1)
        up, dn, lf, rt = P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]
        dl = ((PAL_LAB[np.maximum(I, 0)] - PAL_LAB[np.maximum(up, 0)]) ** 2).sum(-1)
        same = (up == dn) & (dn == lf) & (lf == rt) & (I != up) & (I >= 0) & (up >= 0) & (dl < 30 ** 2)
        I = np.where(same, up, I)
    # 혼자 튀어나온 실루엣 점 (이웃 셋 이상이 빈칸) 지움
    P = np.pad(I, 1, constant_values=-1)
    nb = sum((P[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] >= 0).astype(int)
             for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    I = np.where((I >= 0) & (nb == 0), -1, I)
    # 왼쪽 위 가장자리 밝힘: 위나 왼쪽이 빈칸인 픽셀은 한 단 밝은 이웃 색으로
    P = np.pad(I, 1, constant_values=-1)
    edge = (I >= 0) & ((P[:-2, 1:-1] < 0) | (P[1:-1, :-2] < 0))
    lab = PAL_LAB
    bright = np.arange(len(PAL))
    for k in range(len(PAL)):
        # 같은 색 갈래에서 가장 가까운 한 단 밝은 색
        cand = [j for j in range(len(PAL)) if j != OUT_I and lab[j, 0] > lab[k, 0] + 6]
        if cand:
            dd = [((lab[j, 1:] - lab[k, 1:]) ** 2).sum() * 2 + (lab[j, 0] - lab[k, 0] - 14) ** 2 for j in cand]
            bright[k] = cand[int(np.argmin(dd))]
    I = np.where(edge, bright[np.maximum(I, 0)], I)
    # 1px 테 (네 이웃)
    P = np.pad(I, 1, constant_values=-1)
    near = sum((P[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] >= 0).astype(int)
               for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    I = np.where((I < 0) & (near > 0), OUT_I, I)
    out = np.zeros((H, W, 4), np.uint8)
    o = I >= 0
    out[o, :3] = (PAL[I[o]] * 255 + 0.5).astype(np.uint8)
    out[o, 3] = 255
    img = Image.fromarray(out, 'RGBA').resize((W * SCALE, H * SCALE), Image.NEAREST)
    # 자른 긴 변이 242 가 되게 (post.py 가 256 으로 크기를 안 바꾸게)
    L = max(W, H) * SCALE
    pad = (242 - L) // 2 if L <= 242 else 0
    cw, ch = W * SCALE + (2 * pad if W >= H else 0), H * SCALE + (2 * pad if H > W else 0)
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
