// 기본 무기 화려함 재기 (12-04): 무기 하나만 들고 적 14마리 (체력 ×3) 판을 실제 그림 (c9 셀 · 고유 색) 으로 그려 화소를 센다.
import { BALANCE, FIXED_DT } from '../../../src/data/balance';
import { WEAPONS } from '../../../src/data/chaos';
import { Renderer } from '../../../src/render/Renderer';
import { c9Theme } from '../../../src/render/art/c9Theme';
import { NO_META } from '../../../src/sim/stats';
import { World } from '../../../src/sim/World';

const FW = BALANCE.field.width;
const CW = 300, CH = 533;
const cv = document.createElement('canvas');
cv.style.width = CW + 'px';
cv.style.height = CH + 'px';
document.body.appendChild(cv);

function skip(w: World): void {
  const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  a.offerQueue.length = 0;
  if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
}

function mk(): Renderer {
  const r = new Renderer(cv, () => ({ w: CW, h: CH }));
  r.srcColors = true;
  r.flat = true;
  r.toon = true;
  r.hpBars = true;
  r.theme = c9Theme('full');
  return r;
}

function px(): Uint8ClampedArray {
  const ctx = cv.getContext('2d')!;
  return ctx.getImageData(0, 0, cv.width, cv.height).data;
}

let ref: Uint8ClampedArray | null = null;

interface M { cover: number; bright: number; flick: number; peak: number; kills: number; n: number }

function run(id: string | null, level: number, withEnemies = true, fuse: [string, string][] = [], extra: string[] = []): M {
  const r = mk();
  const w = new World({ seed: 11, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true });
  skip(w);
  if (id) for (let i = 0; i < level; i++) w.augments.acquire(id, w);
  for (const x of extra) for (let i = 0; i < level; i++) w.augments.acquire(x, w);
  for (const [a, b] of fuse) if (!w.chaos!.fuse4(a, b)) throw new Error('못 합침 ' + a + '>' + b);
  if (fuse.length) ((w.chaos!.fusion.drama = true), (w.chaos!.fusion.v5 = true));
  skip(w);
  r.reset();
  let spawnT = 0, spawned = 0;
  let prevL: Float32Array | null = null;
  const out: M = { cover: 0, bright: 0, flick: 0, peak: 0, kills: 0, n: 0 };
  const WARM = 240, MEAS = 480;
  for (let s = 0; s < WARM + MEAS; s++) {
    spawnT -= FIXED_DT;
    if (withEnemies && spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < 14) {
        spawnT = 1 / 8;
        const roll = w.rng.next();
        const kind = roll < 0.7 ? 'normal' : roll < 0.85 ? 'armored' : 'rusher';
        w.spawnEnemy(kind, w.rng.range(30, FW - 30), w.rng.range(90, BALANCE.field.height * 0.52), 3);
        if (s >= WARM) spawned++;
      }
    }
    skip(w);
    w.step(FIXED_DT, []);
    skip(w);
    (w as unknown as { life: number }).life = w.stats.maxLife;
    const evs = w.drainEvents();
    if (evs.length) r.consume(evs);
    if (s % 2 === 1) r.draw(w, FIXED_DT * 2);
    if (s >= WARM && s % 6 === 5 && ref) {
      const d = px();
      const L = new Float32Array(d.length / 4);
      let cov = 0, br = 0, fl = 0;
      for (let i = 0, j = 0; i < d.length; i += 4, j++) {
        const l = (0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]) / 255;
        L[j] = l;
        const diff = Math.abs(d[i] - ref[i]) + Math.abs(d[i + 1] - ref[i + 1]) + Math.abs(d[i + 2] - ref[i + 2]);
        if (diff > 60) cov++;
        if (l > 0.72 && diff > 60) br++;
        if (prevL) fl += Math.abs(l - prevL[j]);
      }
      const n = L.length;
      out.cover += cov / n;
      out.bright += br / n;
      if (prevL) out.flick += fl / n;
      out.peak = Math.max(out.peak, cov / n);
      out.n++;
      prevL = L;
    }
  }
  out.kills = spawned;
  out.cover /= out.n;
  out.bright /= out.n;
  out.flick /= Math.max(1, out.n - 1);
  return out;
}

function makeRef(): void {
  // 빈 무대 (적 · 무기 없음) 한 장
  const r = mk();
  const w = new World({ seed: 11, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: { chaos: true }, recordEvents: true });
  skip(w);
  r.reset();
  for (let s = 0; s < 30; s++) {
    skip(w);
    w.step(FIXED_DT, []);
    w.drainEvents();
    r.draw(w, FIXED_DT);
  }
  ref = new Uint8ClampedArray(px());
}

const list = WEAPONS.filter((x) => x.cat !== 'passive' && x.cat !== 'wall').map((x) => ({ id: x.id, name: x.name, emoji: x.emoji, cat: x.cat, kind: x.kind, starter: !!(x as { starter?: boolean }).starter }));

(window as unknown as Record<string, unknown>).H = {
  list: () => list,
  init: () => (makeRef(), cv.width + 'x' + cv.height),
  base: () => run(null, 1),
  measure: (id: string, level: number) => run(id, level),
  fused: (ids: string[], fuse: [string, string][], level: number) => run(ids[0], level, true, fuse, ids.slice(1)),
  shot: () => cv.toDataURL('image/png'),
};
