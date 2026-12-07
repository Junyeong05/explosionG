/**
 * 엔드리스 도파민 판 (봇 없이 권총 하나, 목숨 무한) 웨이브마다 새로 나온 적 종류 몫 (12-07 개선 ranks 확인).
 *   [SEC=300] [OLDS=ranks] npx tsx tools/meeting/wave-kinds.ts
 */
import { FIXED_DT } from '../../src/data/balance';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const SEC = +(process.env.SEC ?? 200);
const by = new Map<number, Map<string, number>>();
const seen = new Set<number>();
for (const seed of [1, 2, 3]) {
  const w = new World({ seed, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: true, olds: process.env.OLDS ? process.env.OLDS.split(',') : [] } as never);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string; life: number };
  const skip = () => {
    W.offerQueue.length = 0;
    if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  };
  w.augments.acquire('arm_pistol', w);
  for (let i = 0; i < Math.round(SEC / FIXED_DT); i++) {
    skip();
    w.step(FIXED_DT, []);
    W.life = w.stats.maxLife;
    for (const e of w.enemies) {
      if (seen.has(e.id)) continue;
      seen.add(e.id);
      const m = by.get(w.wave) ?? new Map();
      m.set(e.def.id, (m.get(e.def.id) ?? 0) + 1);
      by.set(w.wave, m);
    }
  }
}
for (const [wv, m] of [...by].sort((a, b) => a[0] - b[0])) {
  const tot = [...m.values()].reduce((a, b) => a + b, 0);
  console.log(wv, tot, [...m].map(([k, n]) => `${k}:${Math.round((100 * n) / tot)}%`).join(' '));
}
