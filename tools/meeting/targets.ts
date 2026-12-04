/**
 * 한 방에 몇 마리 맞히나 (12-03 유저: "무기들이 타겟 유닛 수 제한이 없어서 오버밸런스급이 된다").
 * 모든 피해는 World.hitEnemy 를 지난다. 같은 스텝 · 같은 공격 (World.atkScope, 없으면 같은 무기) 으로 맞은 서로 다른 적 = 한 방으로 묶어 센다.
 * (chainId 로 묶으면 안 된다: 광역 공격 상당수가 맞는 적마다 newChain 을 새로 만든다)
 *   MODE=run  : 봇 엔드리스 판 (씨앗 1..N). 무기 (뿌리 몸) 별 · 갈래별로 한 방 크기 분포와 피해 몫
 *   MODE=solo : 무기 하나만 Lv L, 무리로 뭉친 적 30 마리 유지, 18초 (씨앗 셋)
 *   MODE=run MEET_OUT=<폴더> [OLDS=꼬리표] npx tsx tools/meeting/targets.ts <샤드> <샤드 수> [판 수=16]
 *   MODE=solo MEET_OUT=<폴더> [LV=3] npx tsx tools/meeting/targets.ts <샤드> <샤드 수>
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { ARMS, ATTACK_CATEGORIES } from '../../src/data/chaos';
import { FEEL_G } from '../../src/data/feel-g';
import { TCAP } from '../../src/data/fix-tcap';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { NO_META } from '../../src/sim/stats';
import type { Command, Enemy } from '../../src/sim/types';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

/** 한 방 크기 칸: 1 · 2 · 3 · 4 · 5-6 · 7-8 · 9-12 · 13-20 · 21+ */
export const BINS = [1, 2, 3, 4, 6, 8, 12, 20, Infinity];
const binOf = (n: number) => BINS.findIndex((b) => n <= b);

type Acc = { dmg: number[]; hits: number[]; shots: number };
const newAcc = (): Acc => ({ dmg: BINS.map(() => 0), hits: BINS.map(() => 0), shots: 0 });

/** World.hitEnemy 를 감싸 (스텝, chainId) 묶음을 센다. root(src) 로 무기 이름을 묶는다 */
function instrument(w: World, root: (src: string) => string, acc: Map<string, Acc>) {
  const W = w as unknown as { hitEnemy: (...a: unknown[]) => void; chainSrc: Map<number, string>; time: number; atkScope: number };
  const orig = W.hitEnemy.bind(w);
  let t = -1;
  // chainSrc 는 연쇄가 끝나면 지워지므로 맞은 순간에 무기 이름을 적어 둔다
  const groups = new Map<number | string, { n: number; d: number; src?: string; ids: Set<number> }>();
  const flush = () => {
    for (const g of groups.values()) {
      const src = g.src;
      if (!src || !ARMS[src]) continue;
      const k = root(src);
      const a = acc.get(k) ?? newAcc();
      const b = binOf(g.n);
      a.dmg[b] += g.d;
      a.hits[b] += g.n;
      a.shots++;
      acc.set(k, a);
    }
    groups.clear();
  };
  W.hitEnemy = (e: unknown, amount: unknown, source: unknown, chainId: unknown, ...rest: unknown[]) => {
    const en = e as Enemy;
    if (W.time !== t) {
      flush();
      t = W.time;
    }
    const hp0 = en.hp;
    const dead0 = en.dead;
    const src = W.chainSrc.get(chainId as number);
    const key = W.atkScope || `s:${src ?? ''}`;
    orig(e, amount, source, chainId, ...rest);
    if (dead0) return;
    const d = Math.max(0, Math.min(hp0, hp0 - en.hp));
    const g = groups.get(key) ?? { n: 0, d: 0, src, ids: new Set<number>() };
    if (!g.ids.has(en.id)) (g.ids.add(en.id), g.n++);
    g.d += d;
    groups.set(key, g);
  };
  return flush;
}

const ser = (acc: Map<string, Acc>) => Object.fromEntries([...acc].map(([k, a]) => [k, { dmg: a.dmg.map(Math.round), hits: a.hits, shots: a.shots }]));

const MODE = process.env.MODE ?? 'run';
const { i: shard, mine } = shardArgs();
const t0 = Date.now();
const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
// 상한 수치 바꿔 보기: TCAP='{"full":6,"pow":2,"floor":0.1}'
if (process.env.TCAP) Object.assign(TCAP as unknown as Record<string, unknown>, JSON.parse(process.env.TCAP));

if (MODE === 'run') {
  const runs = Number(process.argv[4] ?? 16);
  const rows: unknown[] = [];
  for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
    const cfg = createRunConfig(defaultSave(), 'endless', s);
    const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true }, olds: OLDS });
    const acc = new Map<string, Acc>();
    const flush = instrument(w, (src) => w.chaos!.rootOf(src), acc);
    // 웨이브 10 까지 따로 (유저: "웨이브 10 까지 한순간도 막히는 느낌이 없다")
    let early: unknown = null;
    const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
    for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
      w.step(FIXED_DT, bot.think(w, FIXED_DT));
      if (!early && w.wave > 10) {
        flush();
        early = ser(acc);
      }
    }
    flush();
    rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), early, all: ser(acc) });
  }
  writeFileSync(`${OUT}/targets-run${process.env.TAG ? "-" + process.env.TAG : ""}${OLDS.length ? '-' + OLDS.join('+') : ''}-${shard}.json`, JSON.stringify(rows));
  console.log(`targets run shard ${shard}: ${rows.length} 판, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
} else {
  (FEEL_G as { on: boolean }).on = false;
  const LV = Number(process.env.LV ?? 3);
  // 적 체력 (기본 40: 초반처럼 한 방에 죽음. 600: 후반처럼 단단해 넘친 피해에 막히지 않음)
  const SOLO_HP = Number(process.env.HP ?? 40);
  const FW = BALANCE.field.width;
  const FH = BALANCE.field.height;
  const ids = Object.values(ARMS)
    .filter((x) => (ATTACK_CATEGORIES as readonly string[]).includes(x.cat) && x.cat !== 'wall')
    .map((x) => x.id)
    .sort();
  const rows: unknown[] = [];
  for (const id of mine(ids)) {
    const acc = new Map<string, Acc>();
    for (const seed of [12, 47, 93]) {
      const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: 'now', olds: OLDS });
      const skip = () => {
        const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
        a.offerQueue.length = 0;
        if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
      };
      skip();
      for (let k = 0; k < LV; k++) w.augments.acquire(id, w);
      (w as unknown as { recomputeStats(): void }).recomputeStats();
      const flush = instrument(w, () => id, acc);
      const hand = ARMS[id].cat === 'hand';
      let spawnT = 0;
      let tapT = 0.3;
      for (let i = 0, steps = Math.round(18 / FIXED_DT); i < steps; i++) {
        spawnT -= FIXED_DT;
        if (spawnT <= 0) {
          let alive = 0;
          for (const e of w.enemies) if (!e.dead) alive++;
          spawnT = 0.5;
          // 무리: 6 마리씩 반경 45 안에 (지금 판처럼 뭉쳐 내려옴)
          if (alive <= 24) {
            const cx = w.rng.range(60, FW - 60);
            const cy = w.rng.range(110, FH * 0.5);
            for (let k = 0; k < 6; k++) {
              const r = w.rng.next();
              w.spawnEnemy(r < 0.75 ? 'normal' : r < 0.9 ? 'armored' : 'rusher', cx + w.rng.range(-45, 45), cy + w.rng.range(-35, 35), SOLO_HP);
            }
          }
        }
        const cmds: Command[] = [];
        if (hand) {
          tapT -= FIXED_DT;
          if (tapT <= 0) {
            tapT = 0.45;
            let best: { x: number; y: number } | null = null;
            for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
            if (best) cmds.push({ t: 'press', x: best.x, y: best.y } as Command, { t: 'release', x: best.x, y: best.y } as Command);
          }
        }
        skip();
        w.step(FIXED_DT, cmds);
        skip();
        (w as unknown as { life: number }).life = w.stats.maxLife;
      }
      flush();
    }
    rows.push({ id, cat: ARMS[id].cat, ...ser(acc)[id] });
  }
  writeFileSync(`${OUT}/targets-solo-L${LV}${process.env.TAG ? "-" + process.env.TAG : ""}${process.env.HP ? `-hp${process.env.HP}` : ""}${OLDS.length ? '-' + OLDS.join('+') : ''}-${shard}.json`, JSON.stringify(rows));
  console.log(`targets solo shard ${shard}: ${rows.length} 무기, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
