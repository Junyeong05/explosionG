/**
 * 총 발사 간격 표 (12-07, 유저: "총 쪽 발사 간격 확 줄여봐, 아직도 제대로 안 되어 있다").
 * 총 갈래 무기마다 Lv1 · 3 · 5 의 실제 쿨다운 (eff: 레벨 효과 + thin + gun) · 한 번 수 · 연발 → 초당 발사 탄 수.
 *   [OLDS=..] npx tsx tools/meeting/gun-rate.ts
 */
import { ARMS } from '../../src/data/chaos';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const OLDS = (process.env.OLDS ?? '').split(',').filter(Boolean);
const rows: [string, string, number[], number[]][] = [];
for (const spec of Object.values(ARMS)) {
  if (spec.cat !== 'gun' || spec.kind !== 'gun') continue;
  const cds: number[] = [];
  const per: number[] = [];
  for (const L of [1, 3, 5]) {
    const w = new World({ seed: 1, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, olds: OLDS });
    for (let i = 0; i < L; i++) w.augments.acquire(spec.id, w);
    const e = w.chaos!.eff(spec);
    const n = (e.p.count ?? 1) * (e.p.burst ?? 1);
    const cd = w.chaos!.cooldownOf(spec.id);
    cds.push(cd);
    per.push(n / cd);
  }
  rows.push([spec.id, spec.name, cds, per]);
}
rows.sort((a, b) => b[3][2] - a[3][2]);
const f = (x: number) => x.toFixed(2);
for (const [id, name, cds, per] of rows) console.log(`${id}\t${name}\tcd ${cds.map(f).join(' / ')}\t발/초 ${per.map(f).join(' / ')}`);
const med = (k: number) => { const v = rows.map((r) => r[3][k]).sort((a, b) => a - b); return v[v.length >> 1]; };
const mcd = (k: number) => { const v = rows.map((r) => r[2][k]).sort((a, b) => a - b); return v[v.length >> 1]; };
console.log(`총 ${rows.length}개 · 중간값 cd ${f(mcd(0))} / ${f(mcd(1))} / ${f(mcd(2))} · 발/초 ${f(med(0))} / ${f(med(1))} / ${f(med(2))}`);
