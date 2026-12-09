/**
 * 배선판 시안 (wire-board) 데이터: 판 하나에 가진 무기 열 (그림 · 이름 · 갈래 · 고유 색 · 보냄 · 받음 글).
 * npx tsx tools/showcase/wireboard/data.ts > (stdout JSON) — build.mjs 가 부른다
 */
import { ARMS, CATEGORY_LABEL } from '../../../src/data/chaos';
import { wireIn, wireOut } from '../../../src/data/wire';
import { C11_CARDS } from '../../../src/render/art/c11cards';
import { WEAPON_PALETTE } from '../../../src/render/weaponColors';

const IDS = ['arm_g_carbine', 'arm_cannon', 'arm_s_guitar', 'arm_sp_disc', 'arm_sw_mosquito', 'arm_tesla', 'arm_mortar', 'arm_sl_pumpkin', 'arm_meteor', 'arm_bell'];
const pics = new Map(C11_CARDS.map((c) => [c.id, c.src]));
const out = IDS.map((id, i) => {
  const s = ARMS[id];
  if (!s) throw new Error(`무기 없음 ${id}`);
  return { id, name: s.name, emoji: s.emoji, cat: CATEGORY_LABEL[s.cat], color: WEAPON_PALETTE[i % WEAPON_PALETTE.length], img: pics.get(id) ?? null, out: wireOut(s), in: wireIn(s) };
});
process.stdout.write(JSON.stringify(out));
