"""c11 `oil` 후처리: 유화 붓질.

1. 쿠와하라: 잔 결을 물감 덩어리로 뭉갬
2. 흐름 번짐: 모양의 결(구조 텐서) 을 따라 색을 끌어 붓이 지나간 방향을 남김
3. 붓털 줄: 잡음을 결 따라 길게 끌어(LIC) 명도를 조금씩 흔듦 + 굵은 붓 덩어리
4. 가장자리: 붓털 줄로 알파를 조금 흔들어 칼로 오린 테가 아니라 칠한 가장자리로
5. 색: 바니시 (따뜻한 노란 막) · 그늘은 고동 쪽 · 빛은 상아 · 살짝 S 곡선
6. 캔버스 결: 아주 옅은 짠 천 무늬
"""
import numpy as np
from PIL import Image

RNG = np.random.default_rng(11)


def _boxf(a, r, axis):
    """한 축 상자 평균 (float, 가장자리 늘이기)."""
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode='edge')
    s = p.cumsum(axis)
    k = 2 * r + 1
    hi = np.take(s, np.arange(k, s.shape[axis]), axis=axis)
    lo = np.take(s, np.arange(0, s.shape[axis] - k), axis=axis)
    return (hi - lo) / k


def blur(a, sigma):
    """가우스 근사 (상자 세 번)."""
    r = max(1, int(round(sigma * 0.85)))
    for _ in range(3):
        a = _boxf(a, r, 0)
        a = _boxf(a, r, 1)
    return a


def _box2(a, r):
    return _boxf(_boxf(a, r, 0), r, 1)


def kuwahara(pm, r):
    lum = (pm[..., :3] @ np.array([0.3, 0.59, 0.11]))[..., None]
    st = np.concatenate([pm, lum, lum * lum], axis=2)
    hr = max(1, r // 2)
    m = _box2(st, hr)
    best = None; bestv = None
    for dy in (-hr, hr):
        for dx in (-hr, hr):
            sh = np.roll(np.roll(m, dy, 0), dx, 1)
            v = sh[..., 5] - sh[..., 4] ** 2
            if best is None:
                best = sh[..., :4].copy(); bestv = v
            else:
                k = v < bestv
                best[k] = sh[..., :4][k]; bestv = np.where(k, v, bestv)
    return best


def tangent(lum, sigma=7.0):
    g = blur(lum, 1.5)
    gy, gx = np.gradient(g)
    E = blur(gx * gx, sigma); F = blur(gx * gy, sigma); G = blur(gy * gy, sigma)
    th = 0.5 * np.arctan2(2 * F, E - G)      # 기울기 방향
    tx, ty = -np.sin(th), np.cos(th)          # 결 방향 (기울기에 수직)
    coh = np.sqrt((E - G) ** 2 + 4 * F * F) / (E + G + 1e-6)
    return tx, ty, np.clip(coh, 0, 1)


def flow(a, tx, ty, length, step=1.0, weight_fn=None):
    """a (H,W[,C]) 를 결 방향 직선으로 앞뒤 length 만큼 평균 (가장 가까운 칸 집기)."""
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    acc = a.astype(np.float32).copy(); wsum = 1.0
    n = int(length / step)
    for s in range(1, n + 1):
        w = 1.0 - s / (n + 1)
        for sg in (-1, 1):
            x = np.clip(np.rint(xx + tx * s * step * sg), 0, W - 1).astype(np.int32)
            y = np.clip(np.rint(yy + ty * s * step * sg), 0, H - 1).astype(np.int32)
            acc += a[y, x] * w
        wsum += 2 * w
    return acc / wsum


def grade(rgb, A):
    L = rgb @ np.array([0.3, 0.59, 0.11])
    t = np.clip(L, 0, 1)[..., None]
    # 그늘: 고동 (따뜻한 어둠), 빛: 상아
    sh = np.array([0.22, 0.17, 0.24]); hi = np.array([1.0, 0.92, 0.76])
    gm = sh * (1 - t) ** 1.4 + hi * (1 - (1 - t) ** 1.4)
    sl = (1 - 2 * gm) * rgb * rgb + 2 * gm * rgb       # 소프트 라이트
    rgb = rgb * 0.55 + sl * 0.45
    # 바니시 (노란 막 조금)
    rgb = rgb * np.array([1.03, 1.0, 0.9])
    L2 = (rgb @ np.array([0.3, 0.59, 0.11]))[..., None]
    rgb = L2 + (rgb - L2) * 0.96
    rgb = np.clip(rgb, 0, 1)
    rgb = rgb + (rgb - rgb * rgb) * (rgb - 0.45) * 0.5
    return np.clip(rgb, 0, 1)


def post(im):
    W0, H0 = im.size
    pad = 40
    big = Image.new('RGBA', (W0 + 2 * pad, H0 + 2 * pad), (0, 0, 0, 0))
    big.paste(im, (pad, pad))
    a = np.asarray(big, dtype=np.float32) / 255
    H, W = a.shape[:2]
    al = a[..., 3:4]
    pm = np.concatenate([a[..., :3] * al, al], axis=2)
    pm = kuwahara(pm, 8)
    al = pm[..., 3:4]
    rgb = np.where(al > 1e-3, pm[..., :3] / np.maximum(al, 1e-3), 0)
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    # 결 방향: 안쪽은 명도, 바깥 테는 알파 결도 섞어 가장자리를 따라 칠하게
    tx, ty, coh = tangent(lum * al[..., 0] + al[..., 0] * 0.5, 6.0)
    # 흐름 번짐 (색만, 미리 곱한 채로)
    pmf = flow(np.concatenate([rgb * al, al], -1), tx, ty, 7)
    alf = pmf[..., 3:4]
    rgb2 = np.where(alf > 1e-3, pmf[..., :3] / np.maximum(alf, 1e-3), 0)
    # 가장자리 모양은 원래 알파를 거의 지킴 (작게 봐도 실루엣 또렷)
    A = al[..., 0] * 0.75 + alf[..., 0] * 0.25
    rgb = rgb2
    # 붓털 줄
    nz = RNG.random((H, W)).astype(np.float32)
    nz = blur(nz, 2.2)
    nz = (nz - nz.mean()) / (nz.std() + 1e-6)
    st = flow(nz, tx, ty, 22, step=1.5)
    st = st / (st.std() + 1e-6)
    # 굵은 붓 덩어리 (명도 얼룩)
    cz = RNG.random((H // 8 + 1, W // 8 + 1)).astype(np.float32)
    cz = np.asarray(Image.fromarray((cz * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    cz = flow(cz - 0.5, tx, ty, 18, step=2.0)
    cz = cz / (cz.std() + 1e-6)
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    mid = 0.5 + 0.5 * np.clip(1 - np.abs(lum - 0.45) * 2.2, 0, 1)      # 가운데 톤에서 붓질이 가장 보임
    k = (st * 0.085 + cz * 0.055) * mid
    rgb = np.clip(rgb * (1 + k[..., None]), 0, 1)
    # 임파스토: 붓털 줄을 물감 높이로 보고 왼쪽 위 빛으로 살짝 돋움 (밝은 곳일수록 두껍게 칠함)
    h = blur(st + cz * 0.6, 1.0) * (0.4 + lum)
    gy, gx = np.gradient(h)
    relief = np.clip(-(gx * 0.7 + gy * 0.7), -1.5, 1.5) * 0.065
    rgb = np.clip(rgb + relief[..., None] * np.array([1.0, 0.95, 0.85]), 0, 1)
    # 가장자리 흔들기 (붓 끝)
    edge = np.clip(1 - np.abs(A - 0.5) * 2, 0, 1)
    A = np.clip(A + st * 0.12 * edge, 0, 1)
    rgb = grade(rgb, A)
    # 초점 가장자리 살리기 (명도만 살짝 언샵)
    lum2 = rgb @ np.array([0.3, 0.59, 0.11])
    det = lum2 - blur(lum2, 3.0)
    rgb = np.clip(rgb + det[..., None] * 0.6, 0, 1)
    # 캔버스 결
    yy, xx = np.mgrid[0:H, 0:W]
    cv = (np.sin(xx * 2 * np.pi / 7.0) * np.sin(yy * 2 * np.pi / 7.0)) * 0.02
    rgb = np.clip(rgb * (1 + cv[..., None]), 0, 1)
    A = np.where(A < 0.04, 0, A)
    o = np.concatenate([rgb, A[..., None]], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), 'RGBA')
