import { describe, expect, it } from 'vitest';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

function sandbox(id: string, olds: string[] = []): World {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  return w;
}

/** 6초 동안 이 정령이 낸 물체 종류 (무기 id 로) */
function kinds(id: string, olds: string[] = []): Set<string> {
  const w = sandbox(id, olds);
  for (let i = 0; i < 24; i++) {
    const e = w.spawnEnemy('normal', 40 + (i % 8) * 40, 300 + Math.floor(i / 8) * 50);
    if (e) e.hp = e.maxHp = 999;
  }
  const seen = new Set<string>();
  for (let t = 0; t < 360; t++) {
    w.step(1 / 60);
    for (const a of w.chaos!.actors) if (a.src === id) seen.add(a.kind);
  }
  return seen;
}

describe('개선 spirit2: 정령 공격이 정령에서 나가 보인다', () => {
  it('외계인 · 수정 · 지니는 정령에서 줄이 이어진다, 전엔 없었다', () => {
    for (const id of ['arm_sl_alien', 'arm_sl_crystal', 'arm_sl_genie']) {
      expect(kinds(id).has('tether'), id).toBe(true);
      expect(kinds(id, ['spirit2']).has('tether'), id).toBe(false);
    }
    expect(kinds('arm_sl_crystal').has('mark')).toBe(true);
  });
  it('서리 정령은 얼음 창 (탄) 을 떨어뜨린다', () => {
    expect(kinds('arm_sl_frost').has('bullet')).toBe(true);
  });
});
