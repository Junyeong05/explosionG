import type { EnemySprite, StageArt, ThemeSet, ThemeSprite } from '../themeSprites';
import { C9_STAGE, C9_WEAPONS, type C9Pic } from './c9';

/**
 * c9 그림체를 게임에 (12-03 유저: "실제 게임에 저거 적용도 한번 해놔보면은 좋겠어 디자인한거").
 * 디자인 미리보기 stage-c9 · fx-c9 가 쓰는 ThemeSet 그대로: Blender 무기 20 (받침 ×1.5 · 판 위 ×1.2) + 무대 (판 그림 · 적 그림).
 * 적 결 둘: 중간 (다듬은 도형 tok_*, bg_mid, ×1.12) · 전부 (생물 beast_*, bg_full, ×1.3, 흔들림). 아직 유저가 안 골랐다.
 * 그림은 브라우저에서만 만든다 (테스트 · 봇은 부르지 않음). 데이터는 tools/art/gen-c9-game.py → c9.ts
 */
export type EnemyLook = 'mid' | 'full';

/** 돌려서 그리는 갈래 (위에서 본 날 · 던지는 것). 나머지는 옆모습이라 세운 채로 (themes-art.ts 와 같다) */
const ROTATE = new Set(['spinner', 'throw', 'trap']);

function img(p: C9Pic | undefined): HTMLImageElement | null {
  if (!p) return null;
  const i = new Image();
  i.src = p.src;
  return i;
}

/** 종류별 그림 + 흰 실루엣 (맞을 때) */
function enemySet(pics: Record<string, C9Pic>): Map<string, EnemySprite> {
  const m = new Map<string, EnemySprite>();
  for (const [kind, p] of Object.entries(pics)) {
    const i = img(p)!;
    const sp: EnemySprite = { img: i, white: null, w: p.w, h: p.h };
    i.onload = () => {
      const c = document.createElement('canvas');
      c.width = i.naturalWidth;
      c.height = i.naturalHeight;
      const g = c.getContext('2d')!;
      g.drawImage(i, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = '#ffffff';
      g.fillRect(0, 0, c.width, c.height);
      sp.white = c;
    };
    m.set(kind, sp);
  }
  return m;
}

let weapons: Map<string, ThemeSprite> | null = null;
const stages = new Map<EnemyLook, StageArt>();

function weaponSprites(): Map<string, ThemeSprite> {
  if (weapons) return weapons;
  weapons = new Map();
  for (const a of C9_WEAPONS) weapons.set(a.id, { img: img(a)!, w: a.w, h: a.h, upright: !ROTATE.has(a.cat), face: a.face });
  return weapons;
}

function stageArt(look: EnemyLook): StageArt {
  let s = stages.get(look);
  if (s) return s;
  s = look === 'mid'
    ? { key: 'mid', bg: img(C9_STAGE.bg.mid), enemies: enemySet(C9_STAGE.tok), scale: 1.12 }
    : { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
  stages.set(look, s);
  return s;
}

/** 게임 판 그림 한 벌 (그림은 처음 부를 때 한 번만 읽는다) */
export function c9Theme(look: EnemyLook): ThemeSet {
  return { sprites: weaponSprites(), mount: 1.5, unit: 1.2, stage: stageArt(look) };
}
