import { describe, expect, it } from 'vitest';
import { FIXED_DT } from '../src/data/balance';
import { ARMS } from '../src/data/chaos';
import { TCAP, tcapMul } from '../src/data/fix-tcap';
import { NO_META } from '../src/sim/stats';
import type { Enemy } from '../src/sim/types';
import { World } from '../src/sim/World';

/** 도파민 모드 빈 판 + 한 자리에 뭉친 적 n 마리 (체력 넉넉히) */
function pile(n: number, olds: string[] = []): { w: World; es: Enemy[] } {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  const es: Enemy[] = [];
  for (let i = 0; i < n; i++) es.push(w.spawnEnemy('normal', 180 + (i % 6) * 6, 300 + Math.floor(i / 6) * 6, 1000)!);
  return { w, es };
}

/** 폭발 하나를 무기 이름을 달고 터뜨리고, 적마다 깎인 체력 (많이 깎인 순) */
function blast(w: World, es: Enemy[], src: string): number[] {
  const hp0 = es.map((e) => e.hp);
  w.spawnExplosion({ x: 195, y: 312, radius: 200, damage: 100, chainId: w.newChainBy(src, 1), source: 'exp' });
  // 폭발은 큐에 들어갔다가 터진다
  for (let i = 0; i < 12; i++) w.step(FIXED_DT, []);
  return es.map((e, i) => Math.round((hp0[i] - e.hp) * 1000) / 1000).sort((a, b) => b - a);
}

describe('개선 tcap: 한 방에 맞는 적 수 상한', () => {
  it('k 번째 배율: full 까지는 1, 넘으면 (full/k)² 로 줄고 바닥 아래로는 안 내려간다', () => {
    expect(tcapMul(1, 8)).toBe(1);
    expect(tcapMul(8, 8)).toBe(1);
    expect(tcapMul(16, 8)).toBeCloseTo(Math.max(TCAP.floor, 0.25));
    expect(tcapMul(200, 8)).toBe(TCAP.floor);
    for (let k = 9; k < 60; k++) expect(tcapMul(k + 1, 8)).toBeLessThanOrEqual(tcapMul(k, 8));
  });

  it('뭉친 적 30 에 큰 폭발 하나: 가까운 8 마리는 다 맞고, 그 너머는 덜 맞는다 (전에는 모두 같게)', () => {
    const src = 'arm_mortar';
    expect(ARMS[src]).toBeTruthy();
    const now = pile(30);
    const d = blast(now.w, now.es, src);
    expect(d.filter((x) => x > 0)).toHaveLength(30); // 모두 맞기는 한다 (얼림 · 불 · 그림은 그대로)
    expect(d.slice(0, 8).every((x) => x === d[0])).toBe(true);
    expect(d[29]).toBeLessThan(d[0] * 0.5);
    const old = pile(30, ['tcap']);
    const o = blast(old.w, old.es, src);
    expect(o.every((x) => x === o[0])).toBe(true);
    expect(d.reduce((a, b) => a + b, 0)).toBeLessThan(o.reduce((a, b) => a + b, 0) * 0.6);
  });

  it('쿨이 긴 큰 한 방 (핵) 과 음파는 더 넉넉하다', () => {
    const ch = pile(1).w.chaos!;
    expect(ch.tcapFull('arm_mortar')).toBe(TCAP.full);
    expect(ch.tcapFull('arm_nuke')).toBe(TCAP.bigFull);
    const sound = Object.values(ARMS).find((a) => a.cat === 'sound' && a.cd <= TCAP.bigCd)!;
    expect(ch.tcapFull(sound.id)).toBe(16);
  });

  it('작은 무리 (8 마리 이하) 에는 그대로', () => {
    const { w, es } = pile(8);
    const d = blast(w, es, 'arm_mortar');
    expect(d.every((x) => x === d[0] && x > 0)).toBe(true);
  });
});
