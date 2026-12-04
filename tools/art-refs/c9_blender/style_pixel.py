"""c10 그림체 키트 `pixel` — 3D -> 픽셀 (떼).

Blender 쪽은 평평한 셀 3단 + 밝은 단(빛은 왼쪽 위)만 남기고 결 층(해칭 · 이음선 · 나뭇결)은 뺀다.
외곽선도 뺀다: 픽셀 크기로 줄인 뒤 후처리(style_pixel_post)에서 1px sel-out (맞닿은 색 사다리의 가장 어두운 색) 을 두른다.
c11: 무기마다 팔레트 (style_pixel_post.PALS), 모델 재질은 그 사다리 색을 그대로 쓴다 (samples_pixel.M).
"""
import rig

finish_kw = {'no_outline': True}


def toon(name, base, shadow=None, light=None, spec=0.0, bands=None, grad=None, two_tone=False, hl=True, **kw):
    # 가는 무늬 띠는 픽셀 하나보다 가늘어 지글거리므로 굵은 것만 남김
    if bands and bands[1] < 0.12:
        bands = None
    return rig.toon_base(name, base, shadow=shadow, light=light, spec=min(spec, 0.5), bands=bands, grad=grad,
                         two_tone=two_tone, hl=hl, steps=(0.3, 0.68))


def glow(name, color, core=None):
    return rig.glow_base(name, color, None)
