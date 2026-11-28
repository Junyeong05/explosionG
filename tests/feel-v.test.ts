import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { BOSSES } from '../src/data/bosses';
import { effective, ARMS } from '../src/data/chaos';
import { ENEMIES } from '../src/data/enemies';
import { WEAPON_PALETTE } from '../src/render/weaponColors';
import type { World } from '../src/sim/World';
import { freeze, sandbox, stepFor } from './helpers';

/** sRGB #rrggbb → CIE L*a*b* (D65) */
function lab(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const r = lin((n >> 16) & 255);
  const g = lin((n >> 8) & 255);
  const b = lin(n & 255);
  const x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047;
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  const z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883;
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return [116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))];
}
/** ΔE (CIE76) */
function dE(a: string, b: string): number {
  const p = lab(a);
  const q = lab(b);
  return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
}

const ENEMY_COLORS = [...Object.values(ENEMIES), ...Object.values(BOSSES)].map((d) => d.color);

describe('체감 (V): 무기 고유 색 팔레트 (D7)', () => {
  it('모든 무기 색이 모든 적 색(보스 포함)과 ΔE 25 이상', () => {
    for (const p of WEAPON_PALETTE) for (const e of ENEMY_COLORS) expect(dE(p, e), `${p} ~ ${e}`).toBeGreaterThanOrEqual(25);
  });

  it('흰색(옅은 무채색)이 없다: 채도 C* 30 이상', () => {
    for (const p of WEAPON_PALETTE) {
      const [, a, b] = lab(p);
      expect(Math.hypot(a, b), p).toBeGreaterThanOrEqual(30);
    }
  });

  it('무기 색끼리도 서로 갈린다 (ΔE 20 이상, 같은 색 없음)', () => {
    expect(new Set(WEAPON_PALETTE).size).toBe(WEAPON_PALETTE.length);
    for (let i = 0; i < WEAPON_PALETTE.length; i++)
      for (let j = i + 1; j < WEAPON_PALETTE.length; j++) expect(dE(WEAPON_PALETTE[i], WEAPON_PALETTE[j]), `${WEAPON_PALETTE[i]} ~ ${WEAPON_PALETTE[j]}`).toBeGreaterThanOrEqual(20);
  });
});

/** 적을 깔아 둔 도파민 모드 판 (시작 카드는 건너뜀) */
function arena(fxOld = false): World {
  const w = sandbox({ rules: { chaos: true }, fxOld });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  for (let i = 0; i < 16; i++) w.spawnEnemy('normal', 40 + (i % 8) * 40, 380 + Math.floor(i / 8) * 50, 50);
  freeze(w);
  return w;
}

/** 레벨 업 카드 한 장을 띄우고 고른다 (World.choose 흐름 그대로). more = 그 뒤에 기다리는 카드 수 */
function pickLevelUp(w: World, id: string, more = 0): void {
  const a = w as unknown as { offer: unknown; phase: string; offerQueue: string[] };
  a.offer = { kind: 'level', choices: [id] };
  a.phase = 'choosing';
  for (let i = 0; i < more; i++) a.offerQueue.push('level');
  w.step(FIXED_DT, [{ t: 'choose', index: 0 }]);
}

describe('체감 (V): 광선 굵기 = 레벨 (D1)', () => {
  it('줄기 굵기가 지금 레벨 수치를 따르고, 레벨이 오르면 있던 줄기도 굵어진다', () => {
    const w = arena();
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_laser', w);
    stepFor(w, 0.5);
    const rays = () => w.chaos!.actors.filter((a) => a.kind === 'ray' && a.src === 'arm_laser');
    expect(rays().length).toBeGreaterThan(0);
    expect(rays()[0].r).toBe(effective(ARMS.arm_laser, 3).p.width);
    w.augments.acquire('arm_laser', w);
    stepFor(w, 0.1);
    const L4 = effective(ARMS.arm_laser, 4).p.width!;
    expect(L4).toBeGreaterThan(ARMS.arm_laser.p.width!);
    for (const a of rays()) expect(a.r).toBe(L4);
  });

  it('전 모습(fxOld)은 예전처럼 Lv1 굵기', () => {
    const w = arena(true);
    for (let i = 0; i < 4; i++) w.augments.acquire('arm_laser', w);
    stepFor(w, 0.5);
    for (const a of w.chaos!.actors) if (a.kind === 'ray') expect(a.r).toBe(ARMS.arm_laser.p.width);
  });
});

describe('체감 (V): 레벨 업 고른 순간 바로 쏜다', () => {
  const ID = 'arm_sniper';
  /** 한 번 쏘고 쿨이 한참 남은 판 */
  function cooling(fxOld = false): World {
    const w = arena(fxOld);
    w.augments.acquire(ID, w);
    stepFor(w, 1.2);
    expect(w.chaos!.cooldowns.get(ID)!).toBeGreaterThan(0.5);
    return w;
  }

  it('쿨이 남아 있어도 레벨 업을 고르면 그 자리에서 쏜다', () => {
    const w = cooling();
    pickLevelUp(w, ID);
    expect(w.augments.stacks(ID)).toBe(2);
    expect(w.chaos!.firedAt.get(ID)).toBe(w.time);
  });

  it('다음 카드가 기다리면 안 한다', () => {
    const w = cooling();
    const before = w.chaos!.cooldowns.get(ID)!;
    pickLevelUp(w, ID, 1);
    expect(w.augments.stacks(ID)).toBe(2);
    expect(w.chaos!.cooldowns.get(ID)).toBe(before);
  });

  it('전 모습(fxOld)은 쿨 그대로', () => {
    const w = cooling(true);
    const before = w.chaos!.firedAt.get(ID);
    pickLevelUp(w, ID);
    expect(w.chaos!.firedAt.get(ID)).toBe(before);
  });
});
