"""c11 그림체 키트 glass — 중세 스테인드글라스 (12~13세기 고딕 성당 창, 샤르트르).

알아보는 점
- 물건을 납작한 유리 조각으로 자름: 코발트 · 루비 · 에메랄드 · 호박(금) · 보라 · 흰 유리
- 조각 사이는 고른 굵기의 납선 (선 = 납 그물, 스티커 외곽선 없음). 바깥 테도 같은 납선
- 빛이 뒤에서 비침: 조각마다 가운데가 밝고 납 쪽이 어두움, 줄무늬 · 기포, 어두운 판 위에서 은은히 번짐
- 그 위에 그리자유 (갈색 물감) 로 얼굴 · 털 · 비늘 · 무늬를 가늘게
- 꼴은 문장(紋章) 짐승: 납작한 옆모습, 일어선 늑대 · 와이번, 장식 소용돌이

Blender 는 조각마다 정확한 한 색 (빛 · 그늘 없음, 앤티에일리어싱 · 디더 끔) 으로만 그린다.
색이 바뀌는 곳 = 납선 자리. 납 · 유리 결 · 빛은 모두 style_glass_post.py 가 그린다.
같은 hex 로 그린 조각들은 한 유리로 합쳐진다 (납 없음). 그리자유는 GRIS 한 색.
"""
import bpy, colorsys
import rig
from rig import hex3, glow_base

GRIS = '#2b1a10'
JEWELS = ['#2453c4', '#c01a2c', '#1e9a4c', '#e9a722', '#7b3a96', '#c3cfdc']

finish_kw = {'no_outline': True}


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(c * 255)))) for c in rgb)


def _jewelize(base):
    """기본 모델 색을 가장 가까운 보석 유리 색으로 (샘플 밖 모델이 그려질 때)."""
    h, s, v = colorsys.rgb_to_hsv(*hex3(base))
    if s < 0.18:
        return '#c3cfdc' if v > 0.35 else '#5a4a8c'
    best = min(JEWELS[:5], key=lambda j: min(abs(colorsys.rgb_to_hsv(*hex3(j))[0] - h),
                                             1 - abs(colorsys.rgb_to_hsv(*hex3(j))[0] - h)))
    return best


def toon(name, base, *a, **kw):
    return glow_base('gl_' + name, _jewelize(base))


def glow(name, color, core=None):
    return glow_base('gl_' + name, color)


def after_finish(cam):
    sc = bpy.context.scene
    # 조각 색이 화소마다 정확히 같아야 후처리가 납선을 찾는다
    sc.eevee.taa_render_samples = 1
    sc.render.filter_size = 0.0
    sc.render.dither_intensity = 0.0
