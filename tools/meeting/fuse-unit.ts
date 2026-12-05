/**
 * 합성 한 장의 값 쪼개 보기 (12-06, 유저: "합성되면 딜이 훅 뛴다"). 같은 판 (Lv3 둘, 적 14 유지, 18초, 씨앗 둘) 에서
 * 따로 가진 판 vs 합친 판 피해 (넘친 피해 뺀 dmgBy). 합친 판은 넷: full (극적 + v5) · nov5 (극적만) · plain (v4 만) · noover (v5 인데 가득 차면 몸 빨리 돌리기 끔).
 *   [OLDS=..] MEET_OUT=<폴더> npx tsx tools/meeting/fuse-unit.ts <샤드> <샤드 수> [짝 수=160]
 */
import { writeFileSync } from 'node:fs';
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { FEEL_G } from '../../src/data/feel-g';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';
import { rng } from './harness';

(FEEL_G as { on: boolean }).on = false;
const FW = BALANCE.field.width;
const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
type Mode = 'sep' | 'full' | 'nov5' | 'plain';
/** 이번 판 화면 피해 숫자 (한 방) */
let HITS: number[] = [];
function sim(a: string, b: string, mode: Mode, seed: number): number {
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true, fuseRule: 'now', olds: OLDS });
  const ch = w.chaos!;
  const W = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string; events: unknown[]; life: number; recomputeStats(): void };
  const skip = () => {
    W.offerQueue.length = 0;
    if (W.phase === 'choosing') ((W.offer = null), (W.phase = 'playing'));
  };
  skip();
  for (const id of [a, b]) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
  W.recomputeStats();
  if (mode !== 'sep') {
    if (!ch.fuse4(a, b)) return NaN;
    ch.fusion.drama = mode !== 'plain';
    ch.fusion.v5 = mode === 'full';
  }
  let spawnT = 0;
  for (let i = 0, steps = Math.round(18 / FIXED_DT); i < steps; i++) {
    spawnT -= FIXED_DT;
    if (spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = w.rng.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 24);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    for (const ev of W.events as { type: string; amount?: number }[]) if (ev.type === 'hit' && ev.amount! > 0) HITS.push(ev.amount!);
    W.events.length = 0;
    W.life = w.stats.maxLife;
  }
  let d = 0;
  for (const v of ch.dmgBy.values()) d += v;
  return d;
}
const CATS = (ATTACK_CATEGORIES as readonly string[]).filter((c) => c !== 'hand');
const ALL = Object.values(ARMS).filter((w) => CATS.includes(w.cat) && !w.fusion).map((w) => w.id).sort();
const R = rng(20261206);
const N = Number(process.argv[4] ?? 160);
const pairs: [string, string][] = process.env.PAIRS ? process.env.PAIRS.split(',').map((x) => x.split(':') as [string, string]) : [];
while (pairs.length < N && !process.env.PAIRS) {
  const a = ALL[Math.floor(R.next() * ALL.length)];
  const b = ALL[Math.floor(R.next() * ALL.length)];
  if (ARMS[a].cat !== ARMS[b].cat) pairs.push([a, b]);
}
const { i: shard, mine } = shardArgs();
const rows = [];
for (const [a, b] of mine(pairs)) {
  const r: Record<string, number | string> = { a, b };
  for (const m of (process.env.MODES ?? 'sep,full,nov5,plain').split(',') as Mode[]) {
    HITS = [];
    r[m] = Math.round(sim(a, b, m, 12) + sim(a, b, m, 31));
    // 한 방 숫자: 가운데 · 90% · 가장 큰 (같은 단위, 1 = 기본 피해)
    const hs = HITS.sort((x, y) => x - y);
    const q = (p: number) => +(hs[Math.min(hs.length - 1, Math.floor(hs.length * p))] ?? 0).toFixed(2);
    r[`${m}H`] = `${q(0.5)}/${q(0.9)}/${q(0.99)}/${+(hs[hs.length - 1] ?? 0).toFixed(1)}`;
  }
  rows.push(r);
}
const tag = OLDS.length ? `old-${OLDS.join('+')}` : 'now';
writeFileSync(`${OUT}/fu-${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`fuse-unit ${tag} ${shard}: ${rows.length}`);
