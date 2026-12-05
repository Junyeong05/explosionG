/**
 * 개선 spirit 점검: 정령이 몸 · 재료인 합성 (Lv3, 30초, 씨앗 셋) 피해 · 처치 전 (OLDS=spirit) / 지금.
 *   npx tsx tools/meeting/spirit-fuse.ts <shard> <n>  → JSON 줄
 */
import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
import { shardArgs } from './common';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const SP = Object.keys(ARMS).filter((id) => ARMS[id].cat === 'spirit');
const OTH = ['arm_shotgun', 'arm_tr_mines', 'arm_laser', 'arm_dog', 'arm_cannon', 'arm_meteor'].filter((id) => ARMS[id]);
function run(a: string, b: string, olds: string[], seed: number) {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds });
  const ch = w.chaos!;
  const skip = () => {
    const x = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    x.offerQueue.length = 0;
    if (x.phase === 'choosing') ((x.offer = null), (x.phase = 'playing'));
  };
  skip();
  for (const id of [a, b]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const [A, B] = ch.fusion.order5(a, b);
  if (!ch.fuse4(A, B)) return null;
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  let spawnT = 0;
  for (let i = 0; i < Math.round(30 / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) ((spawnT = 1 / 8), w.spawnEnemy('normal', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24));
    }
    skip();
    w.step(FIXED_DT, []);
    skip();
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  let d = 0;
  for (const v of ch.dmgBy.values()) d += v;
  return d;
}
const jobs: [string, string][] = [];
for (const s of SP) for (const o of OTH) jobs.push([s, o]);
const { mine } = shardArgs();
for (const [s, o] of mine(jobs)) {
  const r = (olds: string[]) => [12, 31, 47].map((sd) => run(s, o, olds, sd) ?? 0).reduce((x, y) => x + y, 0);
  console.log(JSON.stringify({ s, o, old: Math.round(r(['spirit'])), now: Math.round(r([])) }));
}
