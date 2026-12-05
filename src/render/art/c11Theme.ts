import { ARMS } from '../../data/chaos';
import type { ThemeSet, ThemeSprite } from '../themeSprites';
import { C11_STYLE, C11_WEAPONS } from './c11';
import { c9Theme, type EnemyLook } from './c9Theme';

/**
 * c11 그림체를 게임에 (12-05 유저: "실제 게임에 적용하게 다른 무기들도 다 똑같이 만들어서 실제로 적용해 봐 볼까?").
 * 무기마다 그림체 (style-map.json) 로 구운 판 컷 + 판 다듬기 (ThemeSet.art: 걸음 · 돌 받침 · 박힘 · 그림체 연출 결).
 * 무대 (판 · 적) 는 c9 그대로. 아직 안 구운 무기는 c9 Blender 그림 (있으면) 또는 이모지, 연출 결은 그래도 그림체를 따른다.
 * 미리보기 styles-c11 · c11-pass 와 같은 값 (받침 ×1.5 · 판 위 ×1.2). 데이터는 tools/art/gen-c11-game.py → c11.ts
 */

/** 돌려서 그리는 갈래 (위에서 본 날 · 던지는 것). 나머지는 옆모습이라 세운 채로 */
const ROTATE = new Set(['spinner', 'throw', 'trap']);

let sprites: Map<string, ThemeSprite> | null = null;
const STYLES: ReadonlyMap<string, string> = new Map(Object.entries(C11_STYLE));

function weaponSprites(look: EnemyLook): Map<string, ThemeSprite> {
  if (sprites) return sprites;
  // 아직 안 구운 무기는 c9 그림으로 (먼저 깔고 c11 로 덮는다)
  sprites = new Map(c9Theme(look).sprites);
  for (const a of C11_WEAPONS) {
    const img = new Image();
    img.src = a.src;
    sprites.set(a.id, { img, w: a.w, h: a.h, upright: !ROTATE.has(ARMS[a.id]?.cat ?? ''), face: 1, pixel: a.style === 'pixel' });
  }
  return sprites;
}

/** 게임 판 그림 한 벌: c11 무기 + c9 무대 + 판 다듬기 다 켬 */
export function c11Theme(look: EnemyLook): ThemeSet {
  const base = c9Theme(look);
  return {
    ...base,
    sprites: weaponSprites(look),
    art: { smooth: true, plinth: true, stick: true, styles: STYLES },
  };
}
