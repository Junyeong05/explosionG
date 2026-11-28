/**
 * 합성 순간 (체감 회의 F, 11-28): 봇 엔드리스 판에서 합성 카드를 고른 뒤
 *   그 짝 반응 이름이 처음 뜰 때까지 · 다음 카드 창까지 · 판 길이.
 * 전/후 비교는 같은 씨앗으로 두 저장소(또는 FXOLD=1)에서 돌려 본다.
 *   npx tsx tools/meeting/fuse-moment.ts <seed0> <n>
 */
import { FIXED_DT } from '../../src/data/balance';
import { parseFuse, reactName } from '../../src/data/combineV4';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';

const seed0 = Number(process.argv[2] ?? 1);
const n = Number(process.argv[3] ?? 24);
const react: number[] = [];
const next: number[] = [];
let waves = 0;
let mins = 0;
for (let s = seed0; s < seed0 + n; s++) {
  const w = new World({ ...createRunConfig(defaultSave(), 'endless', s), recordEvents: true, rules: { chaos: true }, fxOld: !!process.env.FXOLD });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const c = w.chaos!;
  const fz: { t: number; a: string; b: string; react?: number; next?: number }[] = [];
  for (let i = 0; i < 60 * 60 * 40 && w.phase !== 'ended'; i++) {
    const cmds = bot.think(w, FIXED_DT);
    const pick = cmds[0]?.t === 'choose' && w.offer ? w.offer.choices[(cmds[0] as { index: number }).index] : null;
    w.step(FIXED_DT, cmds);
    const p = pick ? parseFuse(pick) : null;
    if (p) fz.push({ t: w.time, a: p[0], b: p[1] });
    for (const ev of w.drainEvents()) {
      if (ev.type === 'offer') for (const f of fz) f.next ??= w.time - f.t;
      if (ev.type === 'react')
        for (const f of fz) if (f.react === undefined && c.rootOf(ev.src ?? '') === c.rootOf(f.a) && ev.text === `${reactName(f.b)}!`) f.react = w.time - f.t;
    }
  }
  for (const f of fz) {
    react.push(f.react ?? 99);
    next.push(f.next ?? 99);
  }
  waves += w.wave;
  mins += w.time / 60;
}
const q = (xs: number[], p: number) => [...xs].sort((a, b) => a - b)[Math.min(xs.length - 1, Math.floor(xs.length * p))] ?? NaN;
const pct = (xs: number[], f: (x: number) => boolean) => Math.round((100 * xs.filter(f).length) / Math.max(1, xs.length));
console.log(`판 ${n} · 웨이브 평균 ${(waves / n).toFixed(2)} · 분 평균 ${(mins / n).toFixed(2)} · 합성 ${react.length}`);
console.log(`그 짝 반응 이름까지: 가운데 ${q(react, 0.5).toFixed(2)}초 · p90 ${q(react, 0.9).toFixed(2)}초 · 2초 넘음 ${pct(react, (x) => x > 2)}%`);
console.log(`다음 카드 창까지: 가운데 ${q(next, 0.5).toFixed(2)}초 · 4.9초 안 ${pct(next, (x) => x < 4.9)}% · 2초 안 ${pct(next, (x) => x < 2)}%`);
