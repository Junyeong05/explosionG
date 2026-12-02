import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { PUNCH, punchOnFor } from '../src/data/fix-punch';
import { Punch, type PunchWorld } from '../src/feedback/Punch';
import type { SimEvent } from '../src/sim/events';
import type { World } from '../src/sim/World';
import { sandbox, stepFor } from './helpers';

/** 개선 punch: 묵직한 순간 고르기 · 멈칫 간격 상한 · 판 결과 그대로 */
const kill = (chainKills: number, kind = 'normal', boss = false): SimEvent => ({ type: 'kill', x: 100, y: 200, kind, chainKills, boss });
const at = (t: number): PunchWorld => ({ time: t, activeBoss: () => null });
const S = PUNCH.stop;

describe('개선 punch: 멈칫 · 흔들림 고르기', () => {
  it('한꺼번에 여럿 잡으면 멈칫 (30~60ms) + 흔들림, 한 마리는 안 멈춤', () => {
    const p = new Punch();
    expect(p.step([kill(1)], at(1))).toBeNull();
    const m = p.step([kill(1), kill(2), kill(3)], at(2))!;
    expect(m.why).toBe('multi');
    expect(m.stop).toBeGreaterThanOrEqual(S.min);
    expect(m.stop).toBeLessThanOrEqual(S.max);
    expect(m.shake).toBeGreaterThan(0);
    expect(m.heavy).toBeGreaterThan(0);
    expect(p.update(0.01)).toBe(0);
  });

  it('멈칫이 끝나고 gap 초 안에는 다시 안 멈추고, 지나면 멈춘다', () => {
    const p = new Punch();
    const three = [kill(1), kill(2), kill(3)];
    expect(p.step(three, at(1))!.stop).toBeGreaterThan(0);
    // 멈칫이 끝날 때까지
    while (p.update(FIXED_DT) === 0);
    const again = p.step(three, at(1.1));
    expect(again?.stop ?? 0).toBe(0);
    for (let t = 0; t < S.gap + 0.05; t += FIXED_DT) p.update(FIXED_DT);
    expect(p.step(three, at(2))!.stop).toBeGreaterThan(0);
  });

  it('보스 처치는 간격 상한과 상관없이 길게 멈춘다', () => {
    const p = new Punch();
    p.step([kill(1), kill(2), kill(3)], at(1));
    const m = p.step([kill(1, 'proliferator', true), { type: 'bossKill', x: 0, y: 0, final: false }], at(1.02))!;
    expect(m.stop).toBe(S.bossKill);
    expect(m.heavy).toBe(3);
  });

  it('연쇄 이정표 (6 · 10 …) 에서 멈칫 · 큰 고리', () => {
    const p = new Punch();
    const m = p.step([kill(PUNCH.milestones[0])], at(1))!;
    expect(m.why).toBe('chain');
    expect(m.mile).toBe(PUNCH.milestones[0]);
    expect(m.stop).toBeGreaterThan(0);
  });

  it('잦아도 멈춘 시간은 길게 봐 share 몫 · 흔들림은 길게 봐 1초에 perSec (몰아서 두 배) 까지', () => {
    const p = new Punch();
    let frozen = 0;
    let shake = 0;
    let shake1 = 0;
    const T = 20;
    for (let k = 0; k * FIXED_DT < T; k++) {
      // 매 스텝 셋씩 잡는 난전
      if (p.update(FIXED_DT) === 0) frozen += FIXED_DT;
      const m = p.step([kill(1), kill(2), kill(3), kill(PUNCH.milestones[k % 3])], at(k * FIXED_DT));
      shake += m?.shake ?? 0;
      if (k * FIXED_DT < 1) shake1 += m?.shake ?? 0;
    }
    expect(frozen / T).toBeLessThanOrEqual(S.share + S.burst / T + 0.005);
    expect(shake / T).toBeLessThanOrEqual(PUNCH.shake.perSec + 0.05);
    expect(shake1).toBeLessThanOrEqual(2 * PUNCH.shake.perSec + 1e-9);
  });

  it('고치기 전 모습 (olds punch) · 다듬기 전 (fxOld) 이면 끈다', () => {
    expect(punchOnFor(sandbox({ rules: { chaos: true } }))).toBe(true);
    expect(punchOnFor(sandbox({ rules: { chaos: true }, olds: ['punch'] }))).toBe(false);
    expect(punchOnFor(sandbox({ rules: { chaos: true }, fxOld: true }))).toBe(false);
    expect(punchOnFor(null)).toBe(false);
  });
});

describe('개선 punch: 판 결과는 전 (olds punch) 과 같다 (그림 · 소리 · 화면 시간만)', () => {
  it('폭발 무기 셋 · 적 스무 마리: 처치 · 피해 같음', () => {
    const run = (olds: string[]) => {
      const w: World = sandbox({ rules: { chaos: true }, olds });
      (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
      for (const id of ['arm_mortar', 'arm_rocket', 'arm_whale']) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
      for (let i = 0; i < 20; i++) w.spawnEnemy(i % 4 ? 'normal' : 'armored', 30 + (i % 10) * 32, 120 + Math.floor(i / 10) * 60, 6);
      stepFor(w, 8);
      let dmg = 0;
      for (const v of w.chaos!.dmgBy.values()) dmg += v;
      return { kills: w.kills, dmg: Math.round(dmg), time: w.time };
    };
    expect(run([])).toEqual(run(['punch']));
  });
});
