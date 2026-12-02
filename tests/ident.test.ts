import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { IDENT } from '../src/data/fix-ident';
import { WEAPON_PALETTE, WeaponColors, identDE } from '../src/render/weaponColors';
import type { World } from '../src/sim/World';
import { sandbox, stepFor } from './helpers';

/** 개선 ident: 그리기만 바꾼다 — 색 고르기 규칙 · 판 결과 그대로 */
function arena(weapons: string[], fuse: [string, string][] = [], olds: string[] = []): World {
  const w = sandbox({ rules: { chaos: true }, olds });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  for (const id of weapons) w.augments.acquire(id, w);
  for (const [a, b] of fuse) expect(w.chaos!.fuse4(a, b)).toBe(true);
  return w;
}

function colorsOf(w: World): { wc: WeaponColors; roots: string[] } {
  const c = w.chaos!;
  const wc = new WeaponColors();
  wc.update(c);
  wc.identFix(c);
  return { wc, roots: c.owned().filter((id) => ARMS[id].cat !== 'passive' && c.rootOf(id) === id) };
}

describe('개선 ident: 무기 색 고르기', () => {
  it('같은 갈래 무기끼리는 먼 색 (팔레트에서 가장 가까운 짝 18.6 이던 법륜 · 화염륜)', () => {
    const w = arena(['arm_t_battery', 'arm_su_fox', 'arm_g_candy', 'arm_sp_wheel', 'arm_tr_lego', 'arm_r_hyper', 'arm_sl_crystal', 'arm_c_sled', 'arm_sp_firewheel', 'arm_t_frostshell']);
    const { wc, roots } = colorsOf(w);
    for (let i = 0; i < roots.length; i++)
      for (let j = i + 1; j < roots.length; j++) {
        if (ARMS[roots[i]].cat !== ARMS[roots[j]].cat) continue;
        expect(identDE(wc.of(roots[i])!, wc.of(roots[j])!), `${roots[i]} ~ ${roots[j]}`).toBeGreaterThanOrEqual(IDENT.sameCatDE);
      }
    expect(new Set(roots.map((r) => wc.of(r))).size).toBe(roots.length);
  });

  it('한 번 정한 색은 그대로 (다시 불러도 · 무기를 더 얻어도)', () => {
    const w = arena(['arm_pistol', 'arm_smg', 'arm_mortar']);
    const c = w.chaos!;
    const wc = new WeaponColors();
    wc.update(c);
    wc.identFix(c);
    const before = ['arm_pistol', 'arm_smg', 'arm_mortar'].map((id) => wc.of(id));
    w.augments.acquire('arm_g_carbine', w);
    for (let k = 0; k < 3; k++) {
      wc.update(c);
      wc.identFix(c);
    }
    expect(['arm_pistol', 'arm_smg', 'arm_mortar'].map((id) => wc.of(id))).toEqual(before);
    expect(WEAPON_PALETTE).toContain(wc.of('arm_g_carbine'));
  });

  it('색이 모자라면 (무기 12+) 같은 갈래끼리는 나눠 쓰지 않는다', () => {
    const w = arena(['arm_volcano', 'arm_tr_cheese', 'arm_f_flowers', 'arm_sw_butterfly', 'arm_water', 'arm_c_bumper', 'arm_flametower', 'arm_su_zombie', 'arm_th_curling', 'arm_bomb', 'arm_zap', 'arm_mine', 'arm_flame', 'arm_slash', 'arm_pistol']);
    const { wc, roots } = colorsOf(w);
    expect(roots.length).toBeGreaterThan(WEAPON_PALETTE.length);
    for (let i = 0; i < roots.length; i++)
      for (let j = i + 1; j < roots.length; j++)
        if (wc.of(roots[i]) === wc.of(roots[j])) expect(ARMS[roots[i]].cat, `${roots[i]} = ${roots[j]}`).not.toBe(ARMS[roots[j]].cat);
  });
});

describe('개선 ident: 판 결과는 전 (olds ident) 과 같다', () => {
  it('무기 열둘 · 합친 몸 둘: 피해 · 처치 같음', () => {
    const run = (olds: string[]) => {
      const w = arena(['arm_t_battery', 'arm_bomb', 'arm_su_fox', 'arm_a_boltrain', 'arm_g_candy', 'arm_sp_wheel', 'arm_tr_lego', 'arm_r_hyper', 'arm_sl_crystal', 'arm_c_sled', 'arm_sp_firewheel', 'arm_t_frostshell'], [['arm_t_battery', 'arm_bomb'], ['arm_su_fox', 'arm_a_boltrain']], olds);
      w.chaos!.fusion.drama = true;
      w.chaos!.fusion.v5 = true;
      for (let i = 0; i < 20; i++) w.spawnEnemy('normal', 30 + (i % 10) * 32, 120 + Math.floor(i / 10) * 60, 20);
      stepFor(w, 8);
      let dmg = 0;
      for (const v of w.chaos!.dmgBy.values()) dmg += v;
      return { kills: w.kills, dmg: Math.round(dmg) };
    };
    expect(run([])).toEqual(run(['ident']));
  });
});
