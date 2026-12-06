import { describe, expect, it } from 'vitest';
import { ARMS } from '../src/data/chaos';
import { THIN } from '../src/data/fix-thin';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

function sandbox(ids: string[], olds: string[] = [], L = 1): World {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (const id of ids) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  return w;
}

describe('개선 thin: 레벨이 낮을수록 수 · 발사 속도 · 남는 시간을 줄이고 한 발을 세게', () => {
  it('Lv1: 수는 0.55 배 (반올림, 1 아래로는 안 감), 쿨다운 ×1.15, 피해는 더 세다', () => {
    const now = sandbox(['arm_su_wolf', 'arm_pistol']);
    const old = sandbox(['arm_su_wolf', 'arm_pistol'], ['thin']);
    const wolf = ARMS.arm_su_wolf;
    expect(old.chaos!.eff(wolf).p.count).toBe(3);
    expect(now.chaos!.eff(wolf).p.count).toBe(2);
    expect(now.chaos!.cooldownOf('arm_pistol')).toBeCloseTo(old.chaos!.cooldownOf('arm_pistol') * THIN.cd[0], 5);
    expect(now.chaos!.dmgMul(wolf)).toBeGreaterThan(old.chaos!.dmgMul(wolf));
  });

  it('Lv5 는 예전 그대로', () => {
    const now = sandbox(['arm_su_wolf'], [], 5);
    const old = sandbox(['arm_su_wolf'], ['thin'], 5);
    const wolf = ARMS.arm_su_wolf;
    expect(now.chaos!.eff(wolf).p.count).toBe(old.chaos!.eff(wolf).p.count);
    expect(now.chaos!.cooldownOf('arm_su_wolf')).toBeCloseTo(old.chaos!.cooldownOf('arm_su_wolf'), 5);
    expect(now.chaos!.dmgMul(wolf)).toBeCloseTo(old.chaos!.dmgMul(wolf), 5);
  });

  it('합친 몸은 낮은 레벨이어도 그대로 (합성하면 뿜어낸다)', () => {
    const now = sandbox(['arm_th_axe', 'arm_tr_cheese']);
    const old = sandbox(['arm_th_axe', 'arm_tr_cheese'], ['thin']);
    expect(now.chaos!.fuse4('arm_th_axe', 'arm_tr_cheese')).toBe(true);
    expect(old.chaos!.fuse4('arm_th_axe', 'arm_tr_cheese')).toBe(true);
    expect(now.chaos!.cooldownOf('arm_th_axe')).toBeCloseTo(old.chaos!.cooldownOf('arm_th_axe'), 5);
  });

  it('손 무기는 쿨다운 그대로', () => {
    const now = sandbox(['arm_zap']);
    const old = sandbox(['arm_zap'], ['thin']);
    expect(now.chaos!.cooldownOf('arm_zap')).toBeCloseTo(old.chaos!.cooldownOf('arm_zap'), 5);
  });
});
