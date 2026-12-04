"""시스템 파이썬: raw 렌더 -> 최종 PNG (자르고 3% 여백, 긴 변 256) + 대조표.

  py -3 -I post.py --raw DIR --out DIR [--sheet PATH] [id ...]

대조표 한 줄 = 무기 하나: 24px 검은 실루엣 | 받침(34px 원 + 금 테) 안 28px | 그 3배 확대 | 40 | 72 | 128 (판 #1a1d25 위)
"""
import sys, os, argparse, glob
from PIL import Image, ImageDraw, ImageFont

BOARD = (26, 29, 37, 255)
ORDER = ['arm_shotgun', 'arm_sniper', 'arm_minigun', 'arm_rocket', 'arm_crossbow',
         'arm_a_bomber', 'arm_satellite', 'arm_volcano', 'arm_eagle', 'arm_a_anchor',
         'arm_knight', 'arm_rhino', 'arm_train', 'arm_c_bikers', 'arm_c_dozer',
         'arm_robot', 'arm_bear', 'arm_su_wolf', 'arm_su_crab', 'arm_su_kangaroo']

def trim(im, pad=0.03, size=256):
    a = im.split()[3].point(lambda v: 255 if v > 8 else 0)
    bb = a.getbbox()
    im = im.crop(bb)
    w, h = im.size
    p = int(round(max(w, h) * pad))
    out = Image.new('RGBA', (w + 2 * p, h + 2 * p), (0, 0, 0, 0))
    out.paste(im, (p, p))
    w, h = out.size
    s = size / max(w, h)
    return out.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)

def fit(im, box):
    w, h = im.size
    s = box / max(w, h)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)

def paste_c(dst, im, cx, cy):
    dst.alpha_composite(im, (int(cx - im.size[0] / 2), int(cy - im.size[1] / 2)))

def pedestal(im, ring=(201, 165, 74, 255)):
    S = 4  # 고운 원을 위해 크게 그려 줄임
    c = Image.new('RGBA', (34 * S, 34 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.ellipse((0, 0, 34 * S - 1, 34 * S - 1), fill=ring)
    d.ellipse((2 * S, 2 * S, 32 * S - 1, 32 * S - 1), fill=(38, 42, 54, 255))
    c = c.resize((34, 34), Image.LANCZOS)
    paste_c(c, fit(im, 28), 17, 17)
    return c

def sheet(ims, path):
    cols = [('sil', 40), ('ped28', 50), ('ped x3', 112), ('40', 60), ('72', 92), ('128', 150)]
    rowh = 150
    labw = 130
    W = labw + sum(w for _, w in cols)
    H = 24 + rowh * len(ims)
    sh = Image.new('RGBA', (W, H), BOARD)
    d = ImageDraw.Draw(sh)
    try:
        f = ImageFont.truetype('arial.ttf', 12)
    except Exception:
        f = ImageFont.load_default()
    x = labw
    for name, w in cols:
        d.text((x + 4, 5), name, fill=(150, 156, 170, 255), font=f)
        x += w
    for r, (wid, im) in enumerate(ims):
        y0 = 24 + r * rowh
        cy = y0 + rowh // 2
        d.text((6, cy - 6), wid, fill=(210, 214, 224, 255), font=f)
        x = labw
        # 실루엣 (밝은 칸 위 검정)
        sil = fit(im, 24)
        blk = Image.new('RGBA', sil.size, (0, 0, 0, 255))
        blk.putalpha(sil.split()[3])
        d.rectangle((x + 4, cy - 16, x + 36, cy + 16), fill=(200, 200, 200, 255))
        paste_c(sh, blk, x + 20, cy); x += 40
        ped = pedestal(im)
        paste_c(sh, ped, x + 25, cy); x += 50
        big = ped.resize((102, 102), Image.NEAREST)
        paste_c(sh, big, x + 56, cy); x += 112
        for sz, w in ((40, 60), (72, 92), (128, 150)):
            paste_c(sh, fit(im, sz), x + w // 2, cy); x += w
        d.line((0, y0, W, y0), fill=(40, 44, 54, 255))
    sh.save(path)

def grid(ims, path, cell=200, cols=5):
    rows = (len(ims) + cols - 1) // cols
    g = Image.new('RGBA', (cell * cols, cell * rows), BOARD)
    for i, (wid, im) in enumerate(ims):
        cx = (i % cols) * cell + cell // 2
        cy = (i // cols) * cell + cell // 2
        paste_c(g, fit(im, cell - 16), cx, cy)
    g.save(path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sheet')
    ap.add_argument('--style')
    ap.add_argument('ids', nargs='*')
    a = ap.parse_args()
    # c10 그림체 키트의 후처리 (style_<키>_post.py 의 post(im) -> im, 자르기 전 raw 에)
    stpost = None
    if a.style:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            stpost = __import__('style_' + a.style + '_post').post
        except ModuleNotFoundError:
            stpost = None
    ids = a.ids or ORDER
    os.makedirs(a.out, exist_ok=True)
    ims = []
    for wid in ids:
        p = os.path.join(a.raw, wid + '.png')
        if not os.path.exists(p):
            print('missing', wid); continue
        im = Image.open(p).convert('RGBA')
        if stpost:
            im = stpost(im)
        im = trim(im)
        im.save(os.path.join(a.out, wid + '.png'))
        ims.append((wid, im))
    if a.sheet:
        # 대조표는 늘 전부 (out 폴더에서)
        allims = []
        order = ORDER + sorted(os.path.basename(q)[:-4] for q in glob.glob(os.path.join(a.out, '*.png'))
                               if os.path.basename(q)[:-4] not in ORDER)
        if a.ids:
            order = [w for w in order if w in a.ids]
        for wid in order:
            p = os.path.join(a.out, wid + '.png')
            if os.path.exists(p):
                allims.append((wid, Image.open(p).convert('RGBA')))
        half = (len(allims) + 1) // 2
        base, ext = os.path.splitext(a.sheet)
        sheet(allims[:half], base + '_a' + ext)
        sheet(allims[half:], base + '_b' + ext)
        grid(allims, base + '_grid' + ext)
        print('sheet', base + '_a' + ext, base + '_b' + ext, base + '_grid' + ext)

if __name__ == '__main__':
    main()
