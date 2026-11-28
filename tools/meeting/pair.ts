/**
 * 짝 하나 자세히 (11-28 유저: "다연장 로켓 + 호랑이 합쳤는데 뭐가 달라졌는지 잘 모르겠다")
 * 따로 vs 합침: 처치 · 피해, B 가 낸 피해 몫, 반응 이름이 뜬 수, B 가 만든 물체 수 (종류별)
 *   npx tsx tools/meeting/pair.ts <A> <B> [레벨=3] [초=30]
 */
import { ARMS } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { fuseName, reactName } from '../../src/data/combineV4';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const [A, B] = [process.argv[2], process.argv[3]];
const L = Number(process.argv[4] ?? 3);
const SEC = Number(process.argv[5] ?? 30);
const FW = BALANCE.field.width;
function run(fuse: boolean, seed: number) {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', fxOld: !!process.env.FXOLD });
  const ch = w.chaos!;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const id of B === '-' ? [A] : [A, B]) for (let i = 0; i < L; i++) w.augments.acquire(id, w);
  if (fuse && !ch.fuse4(A, B)) throw new Error('못 합침');
  ch.fusion.drama = true;
  ch.fusion.v5 = true;
  const reacts: Record<string, number> = {};
  const made: Record<string, number> = {};
  const seen = new Set<number>();
  let kills = 0;
  let spawnT = 0;
  for (let i = 0; i < Math.round(SEC / FIXED_DT); i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 4 * L * 2);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    const evs = (w as unknown as { events: { type: string; text?: string }[] }).events;
    for (const ev of evs) {
      if (ev.type === 'react' && ev.text) reacts[ev.text] = (reacts[ev.text] ?? 0) + 1;
      if (ev.type === 'kill') kills++;
    }
    evs.length = 0;
    for (const a of ch.actors) if (!seen.has(a.id)) {
      seen.add(a.id);
      const k = `${ARMS[a.src]?.name ?? a.src}:${a.kind}`;
      made[k] = (made[k] ?? 0) + 1;
    }
    skip();
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  const by: Record<string, number> = {};
  let dmg = 0;
  for (const [k, v] of ch.dmgBy) ((by[ARMS[k]?.name ?? k] = Math.round(v)), (dmg += v));
  return { kills, dmg: Math.round(dmg), by, reacts, made };
}
if (B === '-') {
  for (const s of [12, 31]) console.log(ARMS[A].name, JSON.stringify(run(false, s)));
  process.exit(0);
}
console.log(`${ARMS[A].name}(${ARMS[A].cat}) + ${ARMS[B].name}(${ARMS[B].cat}) → ${fuseName(A, B)} · 반응 ${reactName(B)}`);
for (const f of [false, true]) {
  const r = run(f, 12);
  console.log(f ? '합침' : '따로', JSON.stringify(r));
}
