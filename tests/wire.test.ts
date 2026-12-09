import { describe, expect, it } from 'vitest';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';
import { WIRE, WIRE_CARD } from '../src/data/wire';
import { opensOf } from '../tools/meeting/wire-carry';

function sandbox(ids: string[], wire = true): World {
  const w = new World({ seed: 3, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', wire });
  for (const id of ids) w.augments.acquire(id, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  return w;
}

describe('배선 테스트 (data/wire.ts)', () => {
  it('이을 수 있는 것: 같은 갈래도 되고, B 하나에 A 하나, 고리 없음, 4단까지', () => {
    const ids = ['arm_g_carbine', 'arm_cannon', 'arm_dog', 'arm_s_guitar', 'arm_f_lava', 'arm_laser'];
    const c = sandbox(ids).chaos!;
    expect(c.applyWire('arm_g_carbine', 'arm_cannon')).toBe(true);
    expect(c.canAttach('arm_dog', 'arm_cannon')).toBe(false); // B 는 A 하나
    expect(c.canAttach('arm_cannon', 'arm_g_carbine')).toBe(false); // 고리
    expect(c.applyWire('arm_cannon', 'arm_dog')).toBe(true);
    expect(c.applyWire('arm_dog', 'arm_s_guitar')).toBe(true);
    expect(c.depthOf('arm_s_guitar')).toBe(WIRE.maxDepth);
    expect(c.canAttach('arm_s_guitar', 'arm_f_lava')).toBe(false); // 다섯째 단
    expect(c.applyWire('arm_g_carbine', 'arm_f_lava')).toBe(true); // 갈라지기
    expect(c.wires()).toHaveLength(4);
  });

  it('이은 B 도 원래대로 쏜다 (몸 안에 들지 않는다)', () => {
    const w = sandbox(['arm_f_lava', 'arm_cannon']);
    const c = w.chaos!;
    c.applyWire('arm_f_lava', 'arm_cannon');
    for (let i = 0; i < 12; i++) w.spawnEnemy('normal', 40 + i * 25, 200);
    let own = 0;
    for (let t = 0; t < 360; t++) {
      w.step(1 / 60);
      for (const a of c.actors) if (a.src === 'arm_cannon' && a.depth === 0) own++;
    }
    expect(own).toBeGreaterThan(0);
    expect(c.isInside('arm_cannon')).toBe(false);
  });

  it('갈래마다 대표 무기가 A 로 이으면 실제로 연다', () => {
    for (const id of ['arm_g_carbine', 'arm_cannon', 'arm_dog', 'arm_tr_mines', 'arm_c_bikers', 'arm_sp_disc', 'arm_f_lava', 'arm_laser', 'arm_sw_mosquito', 'arm_sniper', 'arm_a_moon'])
      expect(opensOf(id), id).toBeGreaterThan(0);
  });

  it('배선 판에는 합성 카드 대신 잇기 카드가 뜬다', () => {
    const w = sandbox(['arm_g_carbine', 'arm_cannon', 'arm_dog']);
    const c = w.chaos!;
    const seen = new Set<string>();
    for (let i = 0; i < 40; i++) for (const id of c.roll('level')) seen.add(id);
    expect(seen.has(WIRE_CARD)).toBe(true);
    expect([...seen].some((id) => id.startsWith('fuse:'))).toBe(false);
    const n = sandbox(['arm_g_carbine', 'arm_cannon', 'arm_dog'], false).chaos!;
    for (let i = 0; i < 40; i++) expect(n.roll('level')).not.toContain(WIRE_CARD);
  });
});
