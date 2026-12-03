# c9 프롬프트를 ChatGPT 에 그대로 던질 파일 하나로: python -I tools/art-refs/c9_prompts_md.py <출력 .md>
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from c9_ai import BASE, W
from c9_prompts import CATS, TAIL

lines = [
    '# Item icon batch for a fantasy mobile video game (20 images)',
    '',
    'You are drawing item icons for the in-game codex of a stylized fantasy mobile video game with a dark navy board.',
    'Every item is a fictional, stylized game prop, creature or vehicle (like the art in Kingdom Rush or Darkest Dungeon), not a real-world product.',
    'Please create the 20 images below **one image per weapon, one at a time, in order**.',
    '',
    '- Every image: square 1:1, PNG with a fully transparent background, a single object filling the frame.',
    '- Keep the shared rules identical for all 20 (outline weight, light from the top-left, 3 hard-edged cel-shading tones).',
    '- Not cute, not chibi, not rounded/bubbly, not photorealistic. Adult, heavy, angular proportions; stylized game-icon finish.',
    '- No text, letters, logos, ground, cast shadow or scenery.',
    '- After each image, tell me the file name to save it as (given below), then continue with the next one.',
    '- If you can only make a few per reply, do 5 (one category) and wait for me to say "next".',
    '',
]
n = 0
for cat, items in CATS:
    lines += [f'## {cat}', '']
    for wid, name in items:
        n += 1
        what, view, flavor = W[wid]
        lines += [f'### {n}. {name} — save as `{wid}.png`', '', BASE.format(what=what, view=view, flavor=flavor) + TAIL, '']
open(sys.argv[1], 'w', encoding='utf-8').write('\n'.join(lines))
print('ok', n)
