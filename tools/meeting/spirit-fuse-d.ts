import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const [a, b] = process.argv.slice(2);
for (const olds of [['spirit'], []]) {
  const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds });
  const ch = w.chaos!;
  const skip = () => { const x = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string }; x.offerQueue.length = 0; if (x.phase === 'choosing') ((x.offer = null), (x.phase = 'playing')); };
  skip();
  for (const id of [a, b]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const [A, B] = ch.fusion.order5(a, b);
  ch.fuse4(A, B); ch.fusion.drama = true; ch.fusion.v5 = true;
  let spawnT = 0, reacts = 0;
  for (let i = 0; i < Math.round(30 / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) { let alive = 0; for (const e of w.enemies) if (!e.dead) alive++; if (alive < 14) ((spawnT = 1 / 8), w.spawnEnemy('normal', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24)); }
    skip(); w.step(FIXED_DT, []); skip();
    for (const ev of w.drainEvents()) if (ev.type === 'react') reacts++;
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  const by: Record<string, number> = {};
  for (const [k, v] of ch.dmgBy) by[ARMS[k]?.name ?? k] = Math.round(v);
  console.log(olds.length ? '전' : '지금', 'body', ARMS[A].name, 'reacts', reacts, JSON.stringify(by), 'drones', ch.actors.filter((x) => x.kind === 'drone').length);
}
