/**
 * 체감 G 미리보기용: 봇 판 하나에서 실제로 뜬 레벨 업 카드 (거르기 전 → 뜬 카드 · 칩) 를 몇 장 뽑아 둔다.
 *   npx tsx tools/meeting/feel-g-cards.ts [씨앗=1] → tools/showcase/pages/feel-g-cards.ts
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { ARMS, CATEGORY_LABEL } from '../../src/data/chaos';
import { fuseName, parseFuse } from '../../src/data/combineV4';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';

const seed = Number(process.argv[2] ?? 1);
const want = [3, 8, 14, 18];
const w = new World({ ...createRunConfig(defaultSave(), 'endless', seed), recordEvents: false, rules: { chaos: true } });
const bot = new Bot({ seed, pressDelay: [0.12, 0.28] });
const c = w.chaos!;
const name = (id: string) => {
  const p = parseFuse(id);
  return p ? fuseName(p[0], p[1]) : ARMS[id]?.name ?? id;
};
const out: unknown[] = [];
let dropped: { name: string; est: number }[] = [];
const f = c.feelG as unknown as { filter: (o: string[], cand: { id: string; wt: number }[]) => void };
const of = f.filter.bind(c.feelG);
f.filter = (o, cand) => {
  const before = [...o];
  of(o, cand);
  dropped = before.filter((x) => !o.includes(x)).map((x) => ({ name: name(x), est: c.feelG.estimate(x)?.gain ?? 0 }));
};
let lastOffer: unknown = null;
for (let i = 0; i < 60 * 60 * 20 && w.phase !== 'ended' && out.length < want.length; i++) {
  if (w.offer && w.offer !== lastOffer && w.offer.kind !== 'starter') {
    lastOffer = w.offer;
    if (w.wave >= want[out.length]) {
      out.push({
        wave: w.wave,
        min: +(w.time / 60).toFixed(1),
        dropped,
        cards: w.offer.choices.map((id) => {
          const ci = c.feelG.chipInfo(id) ?? { text: '', tier: 1 };
          const p = parseFuse(id);
          const L = c.lv(id);
          const lv = p ? '합성' : ARMS[id] ? (L === 0 ? (ARMS[id].cat === 'passive' ? 'NEW' : `NEW → Lv ${c.feelG.catchUpLevel()}`) : `Lv ${L} → ${L + 1}`) : '';
          const note = p ? (c.fusion.kids.has(p[0]) ? '몸에 더함' : '새 합성 무기') : ARMS[id] ? CATEGORY_LABEL[ARMS[id].cat] : '';
          return { name: name(id), lv, chip: ci.text, tier: ci.tier, note };
        }),
      });
    }
  }
  w.step(FIXED_DT, bot.think(w, FIXED_DT));
}
writeFileSync('tools/showcase/pages/feel-g-cards.ts', `/** 봇 판(씨앗 ${seed})에서 뜬 레벨 업 카드 (tools/meeting/feel-g-cards.ts 가 만든다, 고치지 마라) */\nexport const CARDS: { wave: number; min: number; dropped: { name: string; est: number }[]; cards: { name: string; lv: string; chip: string; tier: number; note: string }[] }[] = ${JSON.stringify(out, null, 1)};\n`);
console.log(JSON.stringify(out, null, 1).slice(0, 3000));
