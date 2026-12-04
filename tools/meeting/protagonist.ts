/**
 * 판의 주인공 (12-04 유저: "결국 dominant 한 합성 하나가 다 잡아먹고 나머지는 묵살되는 구조로 늘 잡히지 않을까")
 * 보통 엔드리스 봇 판. 30초 창마다 몸(뿌리) 피해 몫 1·2·3등 · 몸 수 · 2% 못 내는 몸 · 화면 물체 몫.
 * 흡수형 (몸 자리): SLOTS=n 이면 몸이 n 개 차면 새 무기 카드 없음 · 합성 카드 확정 (chaos.ts slotCap, 몸 최대 SLOT_BODY)
 *   SLOTS=0|5|6 PER_BOSS=0|1 BODY=3 (몸 최대) SPREAD=1 (작은 몸에 카드 더) NOCAP=1 (몫 상한 끔) MEET_OUT=<폴더> npx tsx tools/meeting/protagonist.ts <shard> <n> [판 수=24]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS, MAX_LEVEL } from '../../src/data/chaos';
import { OFFER5, parseFuse } from '../../src/data/combineV4';
import { FEEL_G } from '../../src/data/feel-g';
import { Chaos } from '../../src/sim/chaos';
import { FeelG } from '../../src/sim/feelG';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const SLOTS = Number(process.env.SLOTS ?? 0);
const PER_BOSS = Number(process.env.PER_BOSS ?? 0);
const BODY = Number(process.env.BODY ?? 0);
const SPREAD = process.env.SPREAD === '1';
const NOCAP = process.env.NOCAP === '1';
if (NOCAP) (FEEL_G as { capOn: boolean }).capOn = false;
// P5 (회의 3판): 카드 거르기가 가진 무기 레벨 업은 거르지 않음 (합성 재료 Lv2 를 채워 둘째 합성이 오게)
const P5 = process.env.P5 === '1';
if (P5) {
  const of = FeelG.prototype.filter;
  FeelG.prototype.filter = function (this: FeelG, out, cand) {
    const c = (this as unknown as { c: Chaos }).c;
    const oe = this.estimate;
    (this as unknown as { estimate: typeof oe }).estimate = (id: string) => (ARMS[id] && ARMS[id].cat !== 'passive' && c.lv(id) > 0 ? { gain: Infinity } : oe.call(this, id));
    try {
      of.call(this, out, cand);
    } finally {
      delete (this as unknown as { estimate?: unknown }).estimate;
    }
  };
}
// 합성 따라잡기: 새로 생긴 합친 몸은 안 무기 레벨을 다른 합친 몸에서 가장 높은 레벨까지 (둘째 주인공이 첫째를 따라오게)
const CATCH = Number(process.env.CATCH ?? 0) > 0;
/** CATCH=1 → 가장 높은 레벨까지, CATCH=2 → 그보다 1 낮게, CATCH=3 → 2 낮게 */
const CATCH_OFF = Math.max(0, Number(process.env.CATCH ?? 0) - 1);
if (CATCH) {
  const oa = Chaos.prototype.applyFuse;
  Chaos.prototype.applyFuse = function (this: Chaos, id: string) {
    const p = parseFuse(id);
    const fresh = !!p && !this.fusion.kids.has(p[0]) && !this.fusion.kids.has(p[1]) && !this.parent.has(p[0]) && !this.parent.has(p[1]);
    const ok = oa.call(this, id);
    if (!ok || !fresh || !p) return ok;
    const r = this.rootOf(p[0]);
    let top = 0;
    for (const o of this.attackOwned()) if (this.rootOf(o) !== r && this.bodyMembers(this.rootOf(o)).length > 1) top = Math.max(top, this.lv(o));
    const w = (this as unknown as { w: World }).w;
    for (const m of this.bodyMembers(r)) for (let k = this.lv(m); k < Math.min(MAX_LEVEL, top - CATCH_OFF); k++) w.augments.acquire(m, w);
    return ok;
  };
}
// 칸 없이 합성 자주 (12-05 유저: "무기를 많이 풀고 합성을 새로운 걸 주로 던져 주면"): RULE=now (칸 문 없음) · FCH=합성 카드 확률 · FREST=합성 뒤 쉬는 레벨 업 수
const RULE = process.env.RULE ?? '';
const FCH = process.env.FCH;
const FREST = process.env.FREST;
const O5 = OFFER5 as { chance: number; rest: number };
if (FCH) O5.chance = Number(FCH);
if (FREST) O5.rest = Number(FREST);
const tag = `hero-${SLOTS}-${PER_BOSS}-b${BODY}-${SPREAD ? 's' : 'n'}${NOCAP ? '-nocap' : ''}${P5 ? '-p5' : ''}${CATCH ? '-catch' + (CATCH_OFF ? CATCH_OFF : '') : ''}${RULE ? '-r' + RULE : ''}${FCH ? '-c' + FCH : ''}${FREST ? '-rs' + FREST : ''}${process.env.OLDS ? '-old' + process.env.OLDS : ''}`;
/** 장면용 가진 것을 뜨는 판 시간 (초, 판이 먼저 끝나면 끝에서) */
const SNAPAT = Number(process.env.SNAPAT ?? 360);
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 24);
const rows: unknown[] = [];
const t0 = Date.now();
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({
    ...cfg,
    recordEvents: false,
    rules: { chaos: true },
    ...(SLOTS ? { weaponSlots: SLOTS, slotsPerBoss: PER_BOSS || undefined } : {}),
    ...(BODY ? { heroBody: BODY } : {}),
    ...(SPREAD ? { heroSpread: true } : {}),
    ...(RULE ? { fuseRule: RULE as never } : {}),
    ...(process.env.OLDS ? { olds: process.env.OLDS.split(','), ...(RULE ? {} : { fuseRule: 'width' as const }) } : {}),
  });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  const samples: unknown[] = [];
  let lastDmg = new Map<string, number>();
  let actorAcc = new Map<string, number>();
  let acc = 0;
  // 6분쯤 가진 것 (미리보기 장면용): 무기 · 레벨 · 합친 순서 [몸, 재료]
  let snap: unknown = null;
  const take = () => ({
    min: +(w.time / 60).toFixed(1),
    wave: w.wave,
    level: w.level,
    levels: Object.fromEntries(c.attackOwned().map((id) => [id, c.lv(id)])),
    fuse: [...c.parent].map(([kid, root]) => [root, kid]),
  });
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    if (i % 6 === 0)
      for (const a of c.actors)
        if (a.t >= 0 && a.src && ARMS[a.src]) {
          const r = c.rootOf(a.src);
          actorAcc.set(r, (actorAcc.get(r) ?? 0) + 1);
        }
    acc += FIXED_DT;
    if (acc < 30) continue;
    acc = 0;
    const dmg = new Map<string, number>();
    for (const [k, v] of c.dmgBy) if (ARMS[k]) dmg.set(c.rootOf(k), (dmg.get(c.rootOf(k)) ?? 0) + v);
    const win = new Map<string, number>();
    let tot = 0;
    for (const [k, v] of dmg) {
      const d = v - (lastDmg.get(k) ?? 0);
      if (d > 0) (win.set(k, d), (tot += d));
    }
    lastDmg = dmg;
    const roots = c.owned().filter((id) => ARMS[id].cat !== 'passive' && c.rootOf(id) === id);
    const sh = roots.map((r) => (win.get(r) ?? 0) / Math.max(1, tot)).sort((a, b) => b - a);
    let aTot = 0;
    for (const v of actorAcc.values()) aTot += v;
    const ash = [...actorAcc.values()].map((v) => v / Math.max(1, aTot)).sort((a, b) => b - a);
    samples.push({
      min: +(w.time / 60).toFixed(1),
      wave: w.wave,
      bodies: roots.length,
      weapons: c.attackOwned().length,
      maxBody: Math.max(1, ...roots.map((r) => c.bodyMembers(r).length)),
      s: sh.slice(0, 4).map((x) => +x.toFixed(3)),
      a: ash.slice(0, 3).map((x) => +x.toFixed(3)),
      idle: sh.filter((x) => x < 0.02).length,
      // 합친 몸 수 · 합친 몸들 몫 (큰 순)
      fb: roots.filter((r) => c.bodyMembers(r).length > 1).length,
      fs: roots.filter((r) => c.bodyMembers(r).length > 1).map((r) => +((win.get(r) ?? 0) / Math.max(1, tot)).toFixed(3)).sort((a, b) => b - a),
      // 15% 넘는 몸 수 (주인공 수)
      heroes: sh.filter((x) => x >= 0.15).length,
    });
    actorAcc = new Map();
    if (!snap && w.time >= SNAPAT) snap = take();
  }
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), fused: c.parent.size, samples, snap: snap ?? take() });
}
writeFileSync(`${OUT}/${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`${tag} shard ${shard}: ${rows.length} runs ${((Date.now() - t0) / 1000).toFixed(0)}s`);
