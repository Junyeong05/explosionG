/**
 * 성장 체감 측정 (11-28 체감 구현 G, 회의 growth.ts 를 고친 것): 보통 엔드리스 봇 판 (세이브 기본 = 폭=칸).
 * 레벨 업마다 그 순간의 빌드를 샌드박스에 다시 세워 전 vs 뜬 카드 셋 각각을 그 웨이브의 적 체력으로 12초 두 판 → 카드 한 장의 걸음.
 * 새 무기 카드는 따라잡기 레벨로 잰다. 카드마다 게임의 어림(feelG.estimate)도 같이 적는다 (칩 · 거르기가 맞나).
 *   [BEFORE=1] [HPG=1.03] [HPW=0.4] [SEED0=0] MEET_OUT=<폴더> npx tsx tools/meeting/growth-g.ts <shard> <n> [판 수=16] [k번째 레벨 업마다=1]
 * BEFORE=1: 체감 G 를 끈 판 (몫 상한 · 따라잡기 · 거르기 끔, 등급 표 · 적 체력 복리 1.03 전으로). HPG/HPW: 적 체력 복리 · 웨이브당 더하기.
 * NOFILTER=1: 거르기만 끔 · G_<FEEL_G 키>=<값>: 수치 바꿔 보기 (예 G_cap=0.45)
 * 분석: python3 tools/meeting/growth-g.py <폴더>...
 */
import { writeFileSync } from 'node:fs';
import { BALANCE, FIXED_DT, enemyHp } from '../../src/data/balance';
import { ARMS, MAX_LEVEL } from '../../src/data/chaos';
import { FEEL_G, GRADE_MUL_OLD } from '../../src/data/feel-g';
import { GRADE_MUL } from '../../src/data/fuseRules';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';
import { rng } from './harness';

const mut = <T extends object>(o: T) => o as unknown as Record<string, number | boolean>;
const BEFORE = process.env.BEFORE === '1';
if (BEFORE) {
  mut(FEEL_G).on = false;
  Object.assign(GRADE_MUL, GRADE_MUL_OLD);
  // 체감 G 전 적 체력 복리 (balance.ts enemyHpGrowth 는 이제 1.1)
  mut(BALANCE.chaos).enemyHpGrowth = 1.03;
}
if (process.env.NOFILTER === '1') mut(FEEL_G).filter = false;
for (const k of ['capMaxBoost', 'capMinF', 'cap', 'capEase', 'floor', 'newA', 'catchUp'] as const) if (process.env['G_' + k]) mut(FEEL_G)[k] = Number(process.env['G_' + k]);
if (process.env.FBEST) mut(FEEL_G).fallbackBest = process.env.FBEST === '1';
if (process.env.HPG) mut(BALANCE.chaos).enemyHpGrowth = Number(process.env.HPG);
if (process.env.HPW) mut(BALANCE.chaos).enemyHpPerWave = Number(process.env.HPW);

/** 그 웨이브의 일반 적 체력 ÷ 샌드박스(웨이브 1) */
function hpMulAt(w: World): number {
  const C = BALANCE.chaos;
  const late = w.chaos!.lateHpTerm(w.wave);
  return (enemyHp(w.wave) / enemyHp(1)) * (C.enemyHpMul + C.enemyHpPerWave * (w.wave - 1) + late) * Math.pow(C.enemyHpGrowth, w.wave - 1);
}

interface Build { arms: [string, number][]; fuses: string[]; runMult: number; hpMul: number; rule: string }

const FW = BALANCE.field.width;
function sim(b: Build, seed: number, seconds = 12, jitter = 0): { tot: number; by: Map<string, number>; root: Map<string, number>; sat: number } {
  // 적 줄기는 전투 난수와 따로 (카드 하나가 적 위치를 바꾸지 않게)
  const SR = rng(seed * 7919 + 17);
  const w = new World({ seed, mode: 'chapter', chapterId: 'ch1', meta: createRunConfig(defaultSave(), 'endless', 1).meta, sandbox: true, rules: { chaos: true }, recordEvents: false, fuseRule: b.rule as never });
  const ch = w.chaos!;
  const skip = () => {
    const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
    a.offerQueue.length = 0;
    if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
  };
  skip();
  for (const [id, lv] of b.arms) for (let i = 0; i < lv; i++) w.augments.acquire(id, w);
  for (const f of b.fuses) ch.applyFuse(f);
  (w as unknown as { runMult: number }).runMult = b.runMult;
  (w as unknown as { recomputeStats: () => void }).recomputeStats();
  for (let k = 0; k < jitter; k++) w.rng.next();
  let spawnT = 0;
  let thin = 0;
  const N = Math.round(seconds / FIXED_DT);
  for (let i = 0; i < N; i++) {
    spawnT -= FIXED_DT;
    let alive = 0;
    for (const e of w.enemies) if (!e.dead) alive++;
    if (alive < 9) thin++;
    if (spawnT <= 0) {
      if (alive < 14) {
        spawnT = 1 / 8;
        const r = SR.next();
        w.spawnEnemy(r < 0.7 ? 'normal' : r < 0.85 ? 'armored' : 'rusher', 30 + SR.next() * (FW - 60), 90 + SR.next() * (BALANCE.field.height * 0.52 - 90), b.hpMul);
      }
    }
    skip();
    w.step(FIXED_DT, []);
    skip();
    (w as unknown as { life: number }).life = w.stats.maxLife;
  }
  let tot = 0;
  const root = new Map<string, number>();
  for (const [k, v] of ch.dmgBy) {
    tot += v;
    if (ARMS[k]) root.set(ch.rootOf(k), (root.get(ch.rootOf(k)) ?? 0) + v);
  }
  return { tot, by: new Map(ch.dmgBy), root, sat: thin / N };
}
const SEC = Number(process.env.SEC ?? 12);
const sim2 = (b: Build, s1 = 12, s2 = 31, jit = 0) => {
  const a = sim(b, s1, SEC, jit);
  const c = sim(b, s2, SEC, jit);
  const by = new Map<string, number>();
  const root = new Map<string, number>();
  for (const m of [a, c]) {
    for (const [k, v] of m.by) by.set(k, (by.get(k) ?? 0) + v);
    for (const [k, v] of m.root) root.set(k, (root.get(k) ?? 0) + v);
  }
  return { tot: a.tot + c.tot, by, root, sat: (a.sat + c.sat) / 2 };
};

/** 빌드에 카드 하나 (레벨 n 번) 얹기 */
function withCard(b: Build, id: string, n = 1): Build {
  const arms = b.arms.map(([a, l]) => [a, l] as [string, number]);
  if (id.startsWith('fuse:')) {
    const [x, y] = id.slice(5).split('>');
    for (let k = 1; k < n; k++) {
      const ix = arms.findIndex(([a]) => a === x);
      const iy = arms.findIndex(([a]) => a === y);
      const lo = arms[ix][1] <= arms[iy][1] ? ix : iy;
      if (arms[lo][1] < MAX_LEVEL) arms[lo][1]++;
    }
    return { ...b, arms, fuses: [...b.fuses, id] };
  }
  const i = arms.findIndex(([a]) => a === id);
  if (i >= 0) arms[i][1] = Math.min(MAX_LEVEL, arms[i][1] + n);
  else arms.push([id, Math.min(MAX_LEVEL, n)]);
  return { ...b, arms };
}

const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 16);
const every = Number(process.argv[5] ?? 1);
const tag = `growthg-${BEFORE ? 'before' : 'g'}${process.env.NOFILTER === '1' ? '-nofilter' : ''}${process.env.FBEST ? '-fbest' + process.env.FBEST : ''}${Object.keys(process.env).filter((k) => k.startsWith('G_')).map((k) => '-' + k.slice(2) + process.env[k]).join('')}${process.env.HPG ? '-hpg' + process.env.HPG : ''}${process.env.HPW ? '-hpw' + process.env.HPW : ''}`;
const rows: unknown[] = [];
const t0 = Date.now();
const seed0 = Number(process.env.SEED0 ?? 0);
for (const s of mine(Array.from({ length: runs }, (_, k) => seed0 + k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true } });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  const fuses: string[] = [];
  const of = c.applyFuse.bind(c);
  c.applyFuse = (id: string) => {
    const ok = of(id);
    if (ok) fuses.push(id);
    return ok;
  };
  const picks: unknown[] = [];
  const windows: unknown[] = [];
  let lastOffer: unknown = null;
  let nOffer = 0;
  let acc = 0;
  let lastDmg = new Map<string, number>();
  const gotAt = new Map<string, number>();
  let level0 = w.level;
  let capOn = 0;
  let capN = 0;
  let capF = 0;
  let boostS = 0;
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    const acts = bot.think(w, FIXED_DT);
    if (w.offer && w.offer !== lastOffer && w.offer.kind !== 'starter') {
      lastOffer = w.offer;
      nOffer++;
      const choose = acts.find((a) => (a as { t: string }).t === 'choose') as { index: number } | undefined;
      const pick = choose ? w.offer.choices[choose.index] : null;
      if (nOffer % every === 0) {
        const b: Build = {
          arms: c.owned().map((id) => [id, c.lv(id)] as [string, number]),
          fuses: [...fuses], runMult: (w as unknown as { runMult: number }).runMult, hpMul: hpMulAt(w), rule: c.fuseRule,
        };
        const base = sim2(b);
        const nul = sim2(b, 12, 31, 1);
        const top = [...base.root].sort((p, q) => q[1] - p[1])[0];
        const roots = c.attackOwned().filter((x) => !c.parent.has(x));
        const fusedRoots = roots.filter((r) => c.bodyMembers(r).length > 1);
        const ev: Record<string, unknown> = {};
        const kindOf = (id: string) => (id.startsWith('fuse:') ? (c.fusion.kids.has(id.slice(5).split('>')[0]) ? 'fuseGrow' : 'fuseNew') : !ARMS[id] ? 'other' : ARMS[id].cat === 'passive' ? 'passive' : c.lv(id) > 0 ? (c.parent.has(id) || c.fusion.kids.has(id) ? 'upBody' : 'upSep') : 'new');
        // 새 공격 무기 카드는 게임처럼 따라잡기 레벨로
        const Lc = FEEL_G.on ? c.feelG.catchUpLevel() : 1;
        for (const ch of w.offer.choices) {
          const k = kindOf(ch);
          const r = sim2(withCard(b, ch, k === 'new' && !ARMS[ch].fusion ? Lc : 1));
          const est = c.feelG.estimate(ch);
          ev[ch] = { kind: k, hand: ARMS[ch]?.cat === 'hand' || undefined, step: r.tot / base.tot - 1, share: ARMS[ch] && c.lv(ch) === 0 ? (r.by.get(ch) ?? 0) / r.tot : undefined, est: est?.gain, body: est?.body, chip: c.feelG.chip(ch) ?? undefined, fz: ch.startsWith('fuse:') ? c.feelG.debugFuse(ch.slice(5).split('>')[0], ch.slice(5).split('>')[1]) : undefined, sh: ARMS[ch] && c.lv(ch) > 0 ? c.feelG.debugShare(ch) : undefined };
        }
        picks.push({
          noise: nul.tot / base.tot - 1, sat: +base.sat.toFixed(2),
          t: +w.time.toFixed(1), wave: w.wave, level: w.level, hpMul: +b.hpMul.toFixed(1), runMult: b.runMult, Lc,
          weapons: c.attackOwned().length, bodies: roots.length, fusedBodies: fusedRoots.length,
          topShare: top ? top[1] / base.tot : 0, topSize: top ? c.bodyMembers(top[0]).length : 0,
          pick, pickKind: pick ? kindOf(pick) : null, ev, roots: c.feelG.debugRoots().map((x) => [x.rate / Math.max(1e-9, x.T), x.L, x.n]),
        });
      }
    }
    w.step(FIXED_DT, acts);
    for (const id of c.attackOwned()) if (!gotAt.has(id)) gotAt.set(id, w.time);
    capN++;
    if (c.feelG.capped) capOn++;
    capF += c.feelG.capF;
    boostS += c.feelG.boost;
    acc += FIXED_DT;
    if (acc >= 30) {
      acc = 0;
      const win = new Map<string, number>();
      let tot = 0;
      for (const [k, v] of c.dmgBy) {
        if (!ARMS[k]) continue;
        const d = v - (lastDmg.get(k) ?? 0);
        if (d > 0) (win.set(k, d), (tot += d));
      }
      lastDmg = new Map(c.dmgBy);
      const rootWin = new Map<string, number>();
      for (const [k, v] of win) rootWin.set(c.rootOf(k), (rootWin.get(c.rootOf(k)) ?? 0) + v);
      const top = [...rootWin].sort((p, q) => q[1] - p[1])[0];
      // 이 30초 직전 30초 안에 얻은 새 무기 (아직 따로) 의 몫
      const fresh = c.attackOwned().filter((id) => w.time - gotAt.get(id)! <= 60 && w.time - gotAt.get(id)! > 0 && !c.parent.has(id) && !c.fusion.kids.has(id));
      windows.push({
        min: +(w.time / 60).toFixed(1), wave: w.wave, level: w.level, levelUps: w.level - level0, bodies: rootWin.size,
        topShare: top ? top[1] / tot : 0, topSize: top ? c.bodyMembers(top[0]).length : 0,
        fresh: fresh.map((id) => (win.get(id) ?? 0) / Math.max(1, tot)), cap: capOn / Math.max(1, capN), capF: capF / Math.max(1, capN), boost: boostS / Math.max(1, capN), roots: c.attackOwned().filter((x) => !c.parent.has(x)).length,
      });
      capOn = 0;
      capN = 0;
      capF = 0;
      boostS = 0;
      level0 = w.level;
    }
  }
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), level: w.level, fuses: fuses.length, picks, windows });
  console.log(`seed ${s}: wave ${w.wave} ${(w.time / 60).toFixed(1)}분 level ${w.level} picks ${picks.length} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
writeFileSync(`${OUT}/${tag}${seed0 ? '-s' + seed0 : ''}-${shard}.json`, JSON.stringify(rows));
console.log(`${tag} shard ${shard}: ${rows.length} runs, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
