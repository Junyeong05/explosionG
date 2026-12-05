/**
 * 합성 순간 딜 점프 (12-05, 유저: "합성되면 딜이 생각지 못하게 훅 뛴다. 합성 딜 계산이 어떻게 되나").
 * 보통 엔드리스 봇 판. 합성 (fusion 이벤트) 마다: 합치기 전 15초 두 무기 초당 딜 (넘친 피해 뺀 dmgBy) vs 합친 뒤 0~15 · 15~30초 몸 초당 딜,
 * 같은 때 나머지 무기 딜 변화 (자연 성장 비교), 두 무기 레벨 합 전 → 뒤 (따라잡기), 판 전체 딜에서 몸 몫.
 *   [OLDS=..] MEET_OUT=<폴더> npx tsx tools/meeting/fuse-jump.ts <샤드> <샤드 수> [판 수=48]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 48);
const rows: unknown[] = [];
const SPS = Math.round(1 / FIXED_DT);
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: true, rules: { chaos: true }, fuseRule: 'now', olds: OLDS });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  // 1초마다 무기별 누적 피해 · 레벨
  const snaps: { t: number; d: Map<string, number>; lv: Map<string, number> }[] = [];
  const evs: { t: number; a: string; b: string; wave: number; k: number }[] = [];
  for (let i = 0; i < 60 * 60 * 30 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    for (const ev of w.drainEvents() as { type: string; a?: string; b?: string; pick?: boolean }[])
      if (ev.type === 'fusion' && ev.a && ev.b && !evs.some((x) => x.a === ev.a && x.b === ev.b)) evs.push({ t: w.time, a: ev.a, b: ev.b, wave: w.wave, k: snaps.length });
    if (i % SPS === 0) snaps.push({ t: w.time, d: new Map(c.dmgBy), lv: new Map(c.owned().map((id) => [id, c.lv(id)])) });
  }
  const at = (k: number) => snaps[Math.max(0, Math.min(snaps.length - 1, k))];
  const sum = (m: Map<string, number>, ids: string[] | null, not?: string[]) =>
    [...m].filter(([id]) => (ids ? ids.includes(id) : !not!.includes(id))).reduce((t, [, v]) => t + v, 0);
  const out = [];
  for (const e of evs) {
    if (e.k + 30 >= snaps.length || e.k < 16) continue;
    const ids = [e.a, e.b];
    const b0 = at(e.k - 16), b1 = at(e.k - 1), a1 = at(e.k + 15), a2 = at(e.k + 30);
    const pre = (sum(b1.d, ids) - sum(b0.d, ids)) / 15;
    const post1 = (sum(a1.d, ids) - sum(b1.d, ids)) / 16;
    const post2 = (sum(a2.d, ids) - sum(a1.d, ids)) / 15;
    const oPre = (sum(b1.d, null, ids) - sum(b0.d, null, ids)) / 15;
    const oPost = (sum(a1.d, null, ids) - sum(b1.d, null, ids)) / 16;
    const preA = ((b1.d.get(e.a) ?? 0) - (b0.d.get(e.a) ?? 0)) / 15;
    const preB = ((b1.d.get(e.b) ?? 0) - (b0.d.get(e.b) ?? 0)) / 15;
    out.push({ wave: e.wave, a: e.a, b: e.b, pre, preA, preB, post1, post2, oPre, oPost,
      lvPre: (b1.lv.get(e.a) ?? 0) + (b1.lv.get(e.b) ?? 0), lvPost: (at(e.k + 1).lv.get(e.a) ?? 0) + (at(e.k + 1).lv.get(e.b) ?? 0) });
  }
  rows.push({ seed: s, wave: w.wave, fus: out });
}
const tag = OLDS.length ? `old-${OLDS.join('+')}` : 'now';
writeFileSync(`${OUT}/fj-${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`fuse-jump ${tag} ${shard}: ${rows.length}`);
