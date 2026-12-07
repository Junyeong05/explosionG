import { describe, expect, it } from 'vitest';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

function run(id: string, olds: string[] = [], sec = 8): { kinds: Map<string, number>; fallV: number[]; fallX0: number[] } {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  for (let i = 0; i < 24; i++) {
    const e = w.spawnEnemy('normal', 40 + (i % 8) * 40, 260 + Math.floor(i / 8) * 50);
    if (e) e.hp = e.maxHp = 999;
  }
  const kinds = new Map<string, number>();
  const fallV: number[] = [];
  const fallX0: number[] = [];
  const seen = new Set<number>();
  for (let t = 0; t < sec * 60; t++) {
    w.step(1 / 60);
    for (const a of w.chaos!.actors) {
      kinds.set(a.kind, (kinds.get(a.kind) ?? 0) + 1);
      if (a.kind === 'faller' && a.t > 0.2) fallV.push(Math.hypot(a.vx, a.vy));
      if (a.kind === 'faller' && !seen.has(a.id)) (seen.add(a.id), fallX0.push(a.x));
    }
  }
  return { kinds, fallV, fallX0 };
}

describe('개선 skyfall: 하늘 비 모양을 무기로', () => {
  it('낙하산은 같은 빠르기로 천천히 (전엔 가속해 900 까지)', () => {
    const now = run('arm_a_para');
    const old = run('arm_a_para', ['skyfall']);
    expect(Math.max(...now.fallV)).toBeLessThan(200);
    expect(Math.max(...old.fallV)).toBeGreaterThan(500);
  });
  it('폭격기는 비행기가 뜬다', () => {
    expect(run('arm_a_bomber').kinds.get('plane') ?? 0).toBeGreaterThan(0);
    expect(run('arm_a_bomber', ['skyfall']).kinds.get('plane') ?? 0).toBe(0);
  });
  it('급강하 편대는 화면 옆에서 들어온다', () => {
    const r = run('arm_a_ducks');
    expect(r.fallX0.length).toBeGreaterThan(0);
    for (const x of r.fallX0) expect(x < 0 || x > 300).toBe(true);
  });
});
