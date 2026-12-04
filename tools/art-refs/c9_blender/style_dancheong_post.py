"""c11 `dancheong` 후처리 (2차): 그림 · 널판 · 세월은 칠할 때 (style_dancheong · samples_dancheong) 다 넣었다.
여기서는 Blender 렌더에서 조금 무뎌진 붓 선만 살짝 세운다 (작게 줄였을 때 흰 선이 살게)."""
from PIL import Image, ImageFilter


def post(im):
    rgb = im.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
    out = rgb.convert('RGBA')
    out.putalpha(im.split()[3])
    return out
