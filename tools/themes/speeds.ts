// 판 위를 나는 것의 화면 빠르기 (px/초): npx tsx tools/themes/speeds.ts [무기 id…]
// 12-05 유저 "총알 속도가 너무 빠른 느낌이 들 때가 있다": c11 대표 무기 64 (없으면 인자) 를 Lv3 혼자 20초씩 돌려
// 액터 종류마다 한 프레임 이동의 90번째 · 최고 빠르기를 잰다. 빠른 순으로.
import { readFileSync } from 'node:fs';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const SHOW = JSON.parse(readFileSync('tools/art-refs/c11_page/showcase.json', 'utf8')) as Record<string, { id: string }[]>;
const ids = process.argv.slice(2).length ? process.argv.slice(2) : Object.values(SHOW).flat().map((x) => x.id);
const FW = BALANCE.field.width;
const old = !!process.env.OLD;
const olds = (process.env.OLDS ?? '').split(',').filter(Boolean);
type A = { id: number; kind: string; x: number; y: number; src: string; t: number };
const rows: { id: string; name: string; kind: string; p90: number; max: number; n: number }[] = [];
for (const id of ids) {
  if (!ARMS[id]) continue;
  const w = new World({ seed: 7, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, shotOld: old, olds });
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  const last = new Map<number, { x: number; y: number }>();
  const sp = new Map<string, number[]>();
  let spawnT = 0;
  for (let f = 0; f < 60 * 20; f++) {
    spawnT -= FIXED_DT;
    let alive = 0;
    for (const e of w.enemies) if (!e.dead) alive++;
    if (spawnT <= 0 && alive < 14) ((spawnT = 1 / 8), w.spawnEnemy('normal', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 3));
    skip();
    w.step(FIXED_DT, []);
    (w as unknown as { life: number }).life = w.stats.maxLife;
    const seen = new Set<number>();
    for (const a of (w.chaos as unknown as { actors: A[] }).actors) {
      if (a.t < 0) continue;
      seen.add(a.id);
      const q = last.get(a.id);
      if (q) {
        const v = Math.hypot(a.x - q.x, a.y - q.y) / FIXED_DT;
        if (v > 1 && v < 6000) {
          let l = sp.get(a.kind);
          if (!l) sp.set(a.kind, (l = []));
          l.push(v);
        }
      }
      last.set(a.id, { x: a.x, y: a.y });
    }
    for (const k of last.keys()) if (!seen.has(k)) last.delete(k);
  }
  for (const [kind, l] of sp) {
    if (l.length < 20) continue;
    l.sort((a, b) => a - b);
    rows.push({ id, name: ARMS[id].name, kind, p90: Math.round(l[Math.floor(l.length * 0.9)]), max: Math.round(l[l.length - 1]), n: l.length });
  }
}
rows.sort((a, b) => b.p90 - a.p90);
for (const r of rows) console.log(`${String(r.p90).padStart(5)} ${String(r.max).padStart(5)}  ${r.kind.padEnd(9)} ${r.id.padEnd(18)} ${r.name}  (${r.n})`);
