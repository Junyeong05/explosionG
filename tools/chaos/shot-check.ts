// 총알 빠르기 낮추기 (data/fx-shots.ts) 봇: 총알을 쏘는 무기 하나만 Lv3 으로, 움직이는 적(일반 70 · 장갑 15 · 돌격 15)에
// 18초 동안 준 피해를 전 빠르기(shotOld)와 지금으로 견준다. 씨앗 여섯. 느려져 빗맞히는 몫이 3% 넘으면 SHOTS.dmg 로 되돌린다.
//   npx tsx tools/chaos/shot-check.ts [씨앗 수=6] [무기id,무기id…]
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { FEEL_G } from '../../src/data/feel-g';
import { SHOTS, shotClass, shotSpeed } from '../../src/data/fx-shots';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const SEC = 18;
const nSeeds = Number(process.argv[2] ?? 6);
const only = process.argv[3]?.split(',');
// SHOTS.dmg 를 빼고 잰다 (NODMG=1): 되돌릴 몫을 정할 때
// ART=1: 12-05 나는 것 빠르기 한 번 더 (fx-artpace.ts) 전(olds artpace) / 지금을 견준다
const ART = !!process.env.ART;
if (process.env.NODMG) for (const k of Object.keys(SHOTS.dmg)) delete SHOTS.dmg[k];

function sim(id: string, seed: number, shotOld: boolean): { dmg: number; kills: number; leaks: number } {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, shotOld: ART ? false : shotOld, olds: ART && shotOld ? ['artpace'] : [] });
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const hp = 12;
  let spawnT = 0;
  let kills = 0;
  let leaks = 0;
  for (let i = 0, steps = Math.round(SEC / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), hp);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    for (const ev of w.drainEvents()) {
      if (ev.type === 'kill') kills++;
      else if (ev.type === 'leak') leaks++;
    }
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  let dmg = 0;
  for (const v of w.chaos!.dmgBy.values()) dmg += v;
  return { dmg, kills, leaks };
}

const ids = Object.values(ARMS)
  .filter((s) => (s.kind === 'gun' || s.kind === 'drone') && !s.fusion && s.cat !== 'passive')
  .map((s) => s.id)
  .filter((id) => !only || only.includes(id));
const rows: { id: string; cls: string; from: number; to: number; old: number; now: number; k: number }[] = [];
for (const id of ids) {
  const p = ARMS[id].p;
  let old = 0;
  let now = 0;
  for (let s = 0; s < nSeeds; s++) {
    old += sim(id, 101 + s * 7, true).dmg;
    now += sim(id, 101 + s * 7, false).dmg;
  }
  rows.push({ id, cls: shotClass(p), from: p.speed ?? 800, to: Math.round(shotSpeed(p, false)), old, now, k: now / (old || 1) });
}
rows.sort((a, b) => a.k - b.k);
const med = (xs: number[]) => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)] ?? 1;
for (const r of rows) console.log(`${r.cls.padEnd(6)} ${ARMS[r.id].name.padEnd(10)} ${r.id.padEnd(18)} ${String(r.from).padStart(5)} → ${String(r.to).padStart(5)}  피해 ×${r.k.toFixed(3)}  (${Math.round(r.old)} → ${Math.round(r.now)})`);
for (const c of ['bullet', 'snipe', 'keep']) {
  const ks = rows.filter((r) => r.cls === c).map((r) => r.k);
  if (ks.length) console.log(`${c}: ${ks.length}개 가운데 ×${med(ks).toFixed(3)} · 가장 낮음 ×${Math.min(...ks).toFixed(3)}`);
}
