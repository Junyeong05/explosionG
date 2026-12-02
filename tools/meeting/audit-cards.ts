/**
 * 레벨 업 카드에 실제로 뜨는 단계 (개선 2라운드 audit): 엔드리스 봇 판 (meta-power 와 같은 판 · 같은 봇) 에서
 * 카드를 띄울 때마다 거르기 (feelG.filter) 전 · 뒤를 적는다. 레벨 업 카드는 그 단계 효과 키 (dmg · cd · freeze …) 로 묶는다.
 *   MEET_OUT=<폴더> [OLDS=<꼬리표>] npx tsx tools/meeting/audit-cards.ts <샤드> <샤드 수> [판 수=32]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { parseFuse } from '../../src/data/combineV4';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 32);
const rows: unknown[] = [];
const t0 = Date.now();
type Tally = Record<string, number>;
const add = (t: Tally, k: string, n = 1) => (t[k] = (t[k] ?? 0) + n);

for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: false, rules: { chaos: true }, olds: (process.env.OLDS ?? '').split(',').filter(Boolean) });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  /** 단계 키 (레벨 업 카드) · 새 무기 · 강화 · 합성 */
  const keyOf = (id: string): string => {
    if (parseFuse(id)) return 'fuse';
    const spec = ARMS[id];
    if (!spec) return 'aug';
    const L = c.lv(id);
    if (L <= 0) return spec.cat === 'passive' ? 'newPassive' : 'new';
    if (spec.cat === 'passive') return 'passiveUp';
    const up = c.lvfixUp(spec).up[L - 1];
    const ks = Object.keys(up?.d ?? {}).sort();
    return ks.length ? ks.join('+') : '(none)';
  };
  const before: Tally = {};
  const shown: Tally = {};
  const dropped: Tally = {};
  const picked: Tally = {};
  const est: Record<string, number[]> = {};
  let offers = 0;
  const f = c.feelG as unknown as { filter: (o: string[], cand: { id: string; wt: number }[]) => void };
  const of = f.filter.bind(c.feelG);
  f.filter = (o, cand) => {
    const b = [...o];
    const bk = b.map(keyOf);
    for (let k = 0; k < b.length; k++) {
      add(before, bk[k]);
      const g = c.feelG.estimate(b[k])?.gain;
      if (g !== undefined && ARMS[b[k]] && c.lv(b[k]) > 0) (est[bk[k]] ??= []).push(+g.toFixed(3));
    }
    of(o, cand);
    offers++;
    for (const x of o) add(shown, keyOf(x));
    for (let k = 0; k < b.length; k++) if (!o.includes(b[k])) add(dropped, bk[k]);
  };
  let lastOffer: unknown = null;
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    const cmds = bot.think(w, FIXED_DT);
    if (w.offer && w.offer !== lastOffer && cmds.length && cmds[0].t === 'choose') {
      lastOffer = w.offer;
      const id = w.offer.choices[(cmds[0] as { index: number }).index];
      if (id) add(picked, keyOf(id));
    }
    w.step(FIXED_DT, cmds);
  }
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), offers, before, shown, dropped, picked, est });
}
writeFileSync(`${OUT}/cards-${shard}.json`, JSON.stringify(rows));
console.log(`cards shard ${shard}: ${rows.length} runs, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
