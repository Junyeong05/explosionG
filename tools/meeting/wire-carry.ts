/**
 * 배선 테스트 (data/wire.ts): 무기마다 A 로 이었을 때 실제로 내보내나 (8초 동안 연 수). 0 이면 그 무기는 이음이 안 열린다.
 *   npx tsx tools/meeting/wire-carry.ts [무기 id 들 (없으면 전부)]
 */
import { ARMS } from '../../src/data/chaos';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

export function opensOf(id: string, payload = 'arm_s_guitar', sec = 8, lv = 3): number {
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', wire: true });
  const B = id === payload ? 'arm_f_lava' : payload;
  for (let i = 0; i < lv; i++) w.augments.acquire(id, w);
  w.augments.acquire(B, w);
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  W.offerQueue.length = 0;
  if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  const c = w.chaos!;
  if (!c.applyWire(id, B)) return -1;
  const spawn = () => {
    const alive = w.enemies.filter((e) => !e.dead).length;
    for (let i = alive; i < 24; i++) {
      const e = w.spawnEnemy('normal', 30 + w.rng.range(0, 330), 160 + w.rng.range(0, 260));
      if (e) e.hp = e.maxHp = 40;
    }
  };
  for (let t = 0; t < sec * 60; t++) {
    if (t % 30 === 0) spawn();
    // 손공격은 탭해야 연다: 1초마다 가장 가까운 적 자리를 탭
    if (ARMS[id].cat === 'hand' && t % 60 === 0) {
      const e = w.enemies.find((q) => !q.dead);
      if (e) w.step(1 / 60, [{ t: 'press', x: e.x, y: e.y }, { t: 'release', x: e.x, y: e.y }]);
      else w.step(1 / 60);
    } else w.step(1 / 60);
  }
  return c.opened.get(`${id}>${B}`) ?? 0;
}

if (process.argv[1]?.includes('wire-carry')) {
  const ids = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(ARMS).filter((id) => ARMS[id].cat !== 'passive' && !ARMS[id].fusion && ARMS[id].cat !== 'wall');
  const zero: string[] = [];
  const byCat = new Map<string, number[]>();
  for (const id of ids) {
    const n = opensOf(id);
    const arr = byCat.get(ARMS[id].cat) ?? [];
    arr.push(n);
    byCat.set(ARMS[id].cat, arr);
    if (n <= 0) zero.push(`${id} ${ARMS[id].name} (${ARMS[id].cat}/${ARMS[id].kind}) ${n}`);
  }
  for (const [cat, ns] of byCat) console.log(`${cat}: ${ns.length} 무기, 0 인 것 ${ns.filter((n) => n <= 0).length}, 가운데 ${[...ns].sort((a, b) => a - b)[Math.floor(ns.length / 2)]}`);
  console.log(`\n안 열리는 무기 ${zero.length}:`);
  for (const z of zero) console.log('  ' + z);
}
