/**
 * 단위 · 딜 고르기 실전 확인 (12-05, 유저: "실제 게임에 적용해 봐, 딜 낮춘 만큼 적 체력도 확실히").
 * 보통 엔드리스 봇 판 (protagonist 와 같은 봇 · 세이브). 웨이브 묶음마다: 새로 나온 적 체력 (보통 적 · 전체 평균) · 한 방 피해 (가운데 · 평균) ·
 * 초당 피해 · 적 하나가 나와서 죽을 때까지 걸린 시간 · 화면 피해 숫자 (가장 큰 · 90%) · 판 끝 웨이브.
 *   [OLDS=unit,norm] MEET_OUT=<폴더> npx tsx tools/meeting/unit-check.ts <샤드> <샤드 수> [판 수=16]
 */
import { writeFileSync } from 'node:fs';
import { FIXED_DT } from '../../src/data/balance';
import { defaultSave } from '../../src/meta/save';
import { createRunConfig } from '../../src/meta/progression';
import { Bot } from '../../src/sim/bot';
import { World } from '../../src/sim/World';
import { OUT, shardArgs } from './common';

const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const BANDS = [[1, 3], [4, 7], [8, 12], [13, 17], [18, 22], [23, 40]] as const;
const band = (wave: number) => BANDS.findIndex(([a, b]) => wave >= a && wave <= b);
const { i: shard, mine } = shardArgs();
const runs = Number(process.argv[4] ?? 16);
const rows: unknown[] = [];
for (const s of mine(Array.from({ length: runs }, (_, k) => k + 1))) {
  const cfg = createRunConfig(defaultSave(), 'endless', s);
  const w = new World({ ...cfg, recordEvents: true, rules: { chaos: true }, fuseRule: 'now', olds: OLDS });
  const bot = new Bot({ seed: s, pressDelay: [0.12, 0.28] });
  const B = BANDS.map(() => ({ hpN: [] as number[], hp: [] as number[], hit: [] as number[], dmg: 0, sec: 0, ttk: [] as number[], top: [] as [number, string][] }));
  const born = new Map<number, { t: number; b: number; boss: boolean; e: { dead: boolean; hp: number } }>();
  for (let i = 0; i < 60 * 60 * 30 && w.phase !== 'ended'; i++) {
    w.step(FIXED_DT, bot.think(w, FIXED_DT));
    const bi = band(w.wave);
    if (bi < 0) continue;
    B[bi].sec += FIXED_DT;
    for (const e of w.enemies) {
      if (!born.has(e.id)) {
        born.set(e.id, { t: w.time, b: bi, boss: !!e.def.boss, e });
        if (!e.def.boss) {
          B[bi].hp.push(e.maxHp);
          if (e.def.id === 'normal') B[bi].hpN.push(e.maxHp);
        }
      }
    }
    // 잡는 시간: 나온 뒤 쓰러질 때까지 (적 객체는 배열에서 빠져도 남는다. 체력 0 아래 = 잡힘, 새어 나간 건 뺌)
    if (i % 3 === 0)
      for (const o of born.values())
        if (o.t >= 0 && o.e.dead) {
          if (!o.boss && o.e.hp <= 0) B[o.b].ttk.push(w.time - o.t);
          o.t = -1;
        }
    for (const ev of w.drainEvents() as { type: string; amount?: number; src?: string }[]) {
      if (ev.type !== 'hit' || !(ev.amount! > 0)) continue;
      B[bi].dmg += ev.amount!;
      if (ev.src) B[bi].hit.push(ev.amount!);
      // 큰 한 방 출처 (무기 이름 없으면 연쇄 폭발 · 탭 등)
      const T = B[bi].top;
      if (T.length < 8 || ev.amount! > T[T.length - 1][0]) {
        T.push([+ev.amount!.toFixed(1), ev.src ?? `-${(ev as { source?: string }).source ?? ''}`]);
        T.sort((a, b) => b[0] - a[0]);
        T.length = Math.min(T.length, 8);
      }
    }
  }
  rows.push({ seed: s, wave: w.wave, min: +(w.time / 60).toFixed(2), bands: B });
}
const tag = OLDS.length ? `old-${OLDS.join('+')}` : 'now';
writeFileSync(`${OUT}/unit-${tag}-${shard}.json`, JSON.stringify(rows));
console.log(`unit-check ${tag} shard ${shard}: ${rows.length} 판`);
