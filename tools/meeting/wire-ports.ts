/**
 * 배선 트리거 셋 확인 (12-10): 🔫 쏠 때 · 🎯 맞을 때 · ◈ 표시 적 이음이 판에서 실제로 열리나.
 * npx tsx tools/meeting/wire-ports.ts [초=60]
 */
import { ARMS } from '../../src/data/chaos';
import { World } from '../../src/sim/World';
import { NO_META } from '../../src/sim/stats';

const SEC = Number(process.argv[2] ?? 60);
const W = ['arm_g_carbine', 'arm_cannon', 'arm_s_guitar', 'arm_sw_mosquito', 'arm_tesla', 'arm_mortar'];
const LINKS: [string, string, 'fire' | 'hit' | 'mark'][] = [
  ['arm_g_carbine', 'arm_cannon', 'hit'],
  ['arm_g_carbine', 'arm_sw_mosquito', 'fire'],
  ['arm_g_carbine', 'arm_tesla', 'hit'],
  ['arm_g_carbine', 'arm_mortar', 'mark'],
];
const w = new World({ seed: 7, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, wire: true });
const skip = () => {
  const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  a.offerQueue.length = 0;
  if (a.phase === 'choosing') { a.offer = null; a.phase = 'playing'; }
};
skip();
for (const id of W) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
for (const [a, b, t] of LINKS) if (!w.chaos!.applyWire(a, b, t)) throw new Error(`못 이음 ${a} ${t} ${b}`);
skip();
const DT = 1 / 60;
for (let i = 0; i < SEC * 60; i++) {
  w.step(DT, []);
  skip();
}
const c = w.chaos!;
for (const [a, b, t] of LINKS) console.log(`${ARMS[a].name} ${t} → ${ARMS[b].name}: 열림 ${c.opened.get(`${a}>${b}`) ?? 0}`);
console.log(`웨이브 ${w.wave} · 표시 ${c.wireMarks().length}`);
