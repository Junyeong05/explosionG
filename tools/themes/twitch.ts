// 소환수가 한 프레임에 얼마나 튀나 (위치 · 방향): npx tsx tools/themes/twitch.ts
// 미리보기 refine 의 소환수 판과 같은 판을 돌려, 걷는 유닛마다 속도 급변 · 뒤로 튐 · 휙 꺾임을 센다 (지금 vs chaosDraw.follow 와 같은 식).
// KV · KC · HOLD 로 따라가는 세기를 바꿔 볼 수 있다 (기본 16 · 10 · 10 = 게임에 넣은 값).
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { NO_META } from '../../src/sim/stats';
import { World } from '../../src/sim/World';

const IDS = ['arm_soldier', 'arm_granny', 'arm_robot', 'arm_su_kangaroo', 'arm_su_gorilla', 'arm_dog', 'arm_su_wolf', 'arm_su_fox', 'arm_bear', 'arm_su_turtle'];
const w = new World({ seed: 12, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: false });
const skip = () => { const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string }; a.offerQueue.length = 0; if (a.phase === 'choosing') { a.offer = null; a.phase = 'playing'; } };
skip();
for (const id of IDS) for (let i = 0; i < 3; i++) w.augments.acquire(id, w);
const FW = BALANCE.field.width;
type P = { x: number; y: number; h: number; vx?: number; vy?: number };
const last = new Map<number, P>();
const sm = new Map<number, P>();
const stat = { frames: 0, jump: 0, turn: 0, smJump: 0, smTurn: 0, back: 0, smBack: 0, lag: 0 };
const lags: number[] = [];
const angd = (a: number, b: number) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
let spawnT = 0;
for (let f = 0; f < 60 * 20; f++) {
  spawnT -= FIXED_DT;
  let alive = 0;
  for (const e of w.enemies) if (!e.dead) alive++;
  if (spawnT <= 0 && alive < 18) { spawnT = 1 / 8; w.spawnEnemy('normal', w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 3); }
  skip();
  w.step(FIXED_DT, []);
  (w as unknown as { life: number }).life = w.stats.maxLife;
  const c = w.chaos!;
  const ufx = (c as unknown as { unitFx: Map<number, { head: number; wob: number }> }).unitFx;
  for (const a of (c as unknown as { actors: { id: number; kind: string; x: number; y: number; src: string }[] }).actors) {
    if (a.kind !== 'walker' || !ARMS[a.src]) continue;
    const s = ufx.get(a.id);
    if (!s) continue;
    // 지금 그림 (smooth 의 흔들림 상쇄만)
    const p: P = { x: a.x + Math.sin(s.head) * s.wob, y: a.y - Math.cos(s.head) * s.wob, h: s.head };
    const q = last.get(a.id);
    if (q) {
      p.vx = p.x - q.x;
      p.vy = p.y - q.y;
      stat.frames++;
      // 속도가 한 프레임에 2px/프레임 넘게 바뀜 (순간이동 · 급정거 · 급출발)
      if (q.vx !== undefined && Math.hypot(p.vx - q.vx, p.vy - (q.vy ?? 0)) > 2) stat.jump++;
      // 뒤로 물러남 (가던 쪽 반대로 1px 넘게)
      if (q.vx !== undefined && Math.hypot(q.vx, q.vy ?? 0) > 0.5 && (p.vx * q.vx + p.vy * (q.vy ?? 0)) < -1) stat.back++;
      if (Math.abs(angd(p.h, q.h)) > 0.25) stat.turn++;
    }
    last.set(a.id, p);
    // 따라가는 그림 (위치 18/s · 방향 12/s 로 쫓기)
    // chaosDraw.follow 와 같은 식: 빠르기를 10/s 로 따라가며 그만큼 가고, 남은 차이는 6/s 로 좁힌다.
    // 근접으로 붙어 치는 동안(쿨다운 중)은 그 자리에 둔다 (물러났다 달려드는 걸 안 보이게). 방향은 초당 8rad 까지
    const o = (sm.get(a.id) ?? { ...p, vx: (a as unknown as { vx: number }).vx, vy: (a as unknown as { vy: number }).vy }) as P & { vx: number; vy: number };
    const av = a as unknown as { vx: number; vy: number; cd: number; p?: { melee?: number } };
    const hold = !!av.p?.melee && av.cd > 0;
    const kv = 1 - Math.exp(-Number(process.env.KV ?? 16) * FIXED_DT);
    const kc = 1 - Math.exp(-Number(process.env.KC ?? 10) * FIXED_DT);
    const tvx = hold ? 0 : av.vx;
    const tvy = hold ? 0 : av.vy;
    const nvx = o.vx + (tvx - o.vx) * kv;
    const nvy = o.vy + (tvy - o.vy) * kv;
    let nx = o.x + nvx * FIXED_DT;
    let ny = o.y + nvy * FIXED_DT;
    const err = Math.hypot(p.x - nx, p.y - ny);
    if (!hold || err > Number(process.env.HOLD ?? 10)) {
      nx += (p.x - nx) * kc;
      ny += (p.y - ny) * kc;
    }
    const dh = Math.max(-8 * FIXED_DT, Math.min(8 * FIXED_DT, angd(p.h, o.h)));
    const n = { x: nx, y: ny, h: o.h + dh, vx: nvx, vy: nvy };
    if (sm.has(a.id)) {
      // 프레임당 움직임 (px/프레임) 으로 비교
      const dv = { x: n.x - o.x, y: n.y - o.y };
      const pv = (o as unknown as { dx?: number; dy?: number });
      if (pv.dx !== undefined && Math.hypot(dv.x - pv.dx, dv.y - (pv.dy ?? 0)) > 2) stat.smJump++;
      if (pv.dx !== undefined && Math.hypot(pv.dx, pv.dy ?? 0) > 0.5 && dv.x * pv.dx + dv.y * (pv.dy ?? 0) < -1) stat.smBack++;
      if (Math.abs(angd(n.h, o.h)) > 0.25) stat.smTurn++;
      (n as unknown as { dx: number; dy: number }).dx = dv.x;
      (n as unknown as { dx: number; dy: number }).dy = dv.y;
    }
    stat.lag = Math.max(stat.lag, Math.hypot(n.x - p.x, n.y - p.y));
    if (!hold) lags.push(Math.hypot(n.x - p.x, n.y - p.y));
    sm.set(a.id, n);
  }
}
const pct = (n: number) => `${((n / stat.frames) * 100).toFixed(1)}%`;
console.log(`유닛·프레임 ${stat.frames}`);
console.log(`지금: 속도 급변 ${stat.jump} (${pct(stat.jump)}) · 뒤로 물러남 ${stat.back} (${pct(stat.back)}) · 0.25rad 넘게 꺾임 ${stat.turn} (${pct(stat.turn)})`);
lags.sort((a, b) => a - b);
console.log(`그림과 시뮬 거리 (붙어 치는 동안 빼고): 가운데 ${lags[lags.length >> 1].toFixed(1)} · 95% ${lags[Math.floor(lags.length * 0.95)].toFixed(1)} · 99% ${lags[Math.floor(lags.length * 0.99)].toFixed(1)} · 최대 ${stat.lag.toFixed(1)}px`);
console.log(`따라가게: 속도 급변 ${stat.smJump} (${pct(stat.smJump)}) · 뒤로 물러남 ${stat.smBack} (${pct(stat.smBack)}) · 꺾임 ${stat.smTurn} (${pct(stat.smTurn)})`);
