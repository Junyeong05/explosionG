import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { SPIRIT } from '../src/data/fix-spirit';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 spirit · mhand (12-05 6라운드, data/fix-spirit.ts · fix-mhand.ts) */
const make = (olds: string[] = []) => {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds });
  const skip = () => {
    const x = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    x.offerQueue.length = 0;
    if (x.phase === 'choosing') ((x.offer = null), (x.phase = 'playing'));
  };
  skip();
  return { w, skip };
};
const run = (w: World, skip: () => void, sec: number, cmds: (i: number) => { t: 'press' | 'release'; x: number; y: number }[] = () => []) => {
  const evs: { type: string; [k: string]: unknown }[] = [];
  for (let i = 0; i < Math.round(sec / FIXED_DT); i++) {
    skip();
    w.step(FIXED_DT, cmds(i) as never);
    evs.push(...(w.drainEvents() as never[]));
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  return evs;
};

describe('개선 spirit: 정령', () => {
  it('정령은 둘까지 (꼬리표 spirit 이면 레벨대로 셋)', () => {
    for (const [olds, n] of [[[], SPIRIT.maxDrones], [['spirit'], 3]] as const) {
      const { w, skip } = make([...olds, 'thin']);
      for (let i = 0; i < 5; i++) w.augments.acquire('arm_sl_fairy', w);
      run(w, skip, 1);
      expect(w.chaos!.actors.filter((a) => a.kind === 'drone' && a.src === 'arm_sl_fairy').length).toBe(n);
    }
  });

  it('번개 정령은 탄 없이 번개를 바로 꽂는다', () => {
    const { w, skip } = make();
    for (let i = 0; i < 3; i++) w.augments.acquire('arm_sl_spark', w);
    for (let k = 0; k < 8; k++) w.spawnEnemy('normal', 60 + k * 35, 260 + (k % 3) * 20, 40);
    let bullets = 0;
    const evs: { type: string }[] = [];
    for (let i = 0; i < Math.round(6 / FIXED_DT); i++) {
      evs.push(...run(w, skip, FIXED_DT));
      bullets += w.chaos!.actors.filter((a) => a.kind === 'bullet' && a.src === 'arm_sl_spark').length;
    }
    expect(bullets).toBe(0);
    expect(evs.some((e) => e.type === 'bolt')).toBe(true);
  });
});

describe('개선 mhand: 미사일 손', () => {
  it('빈 곳을 눌러도 누른 자리에서 터진다 (꼬리표 mhand 이면 적을 쫓아간다)', () => {
    const tap = { x: 90, y: 230 };
    for (const old of [false, true]) {
      const { w, skip } = make(old ? ['mhand'] : []);
      for (let i = 0; i < 3; i++) w.augments.acquire('arm_missile', w);
      // 적은 누른 자리에서 먼 곳에만
      for (let k = 0; k < 4; k++) w.spawnEnemy('normal', 300 + k * 15, 140, 400);
      const evs = run(w, skip, 3, (i) => (i === 10 ? [{ t: 'press', ...tap }, { t: 'release', ...tap }] : []));
      const booms = evs.filter((e) => e.type === 'explosion' && e.src === 'arm_missile') as unknown as { x: number; y: number }[];
      expect(booms.length).toBeGreaterThan(0);
      const near = booms.filter((b) => Math.hypot(b.x - tap.x, b.y - tap.y) < 40).length;
      if (old) expect(near).toBe(0);
      else expect(near).toBe(booms.length);
    }
  });
});
