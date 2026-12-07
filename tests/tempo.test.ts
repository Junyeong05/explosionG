import { describe, expect, it } from 'vitest';
import { BALANCE, FIXED_DT } from '../src/data/balance';
import { NORM_HP } from '../src/data/fix-norm';
import { RANKS } from '../src/data/fix-ranks';
import { UNIT } from '../src/data/fix-unit';
import { TEMPO, tempoCap, tempoHp, tempoRate, tempoSize } from '../src/data/fix-tempo';
import { NO_META } from '../src/sim/stats';
import { World } from '../src/sim/World';

/** 개선 tempo (data/fix-tempo.ts): 판이 루즈하지 않게. 도파민 모드 엔드리스 판, 선택창은 건너뜀 */
function run(olds: string[] = []): World {
  const w = new World({ seed: 5, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: true, olds });
  (w as unknown as { offerQueue: unknown[] }).offerQueue.length = 0;
  return w;
}
function stepFor(w: World, sec: number): void {
  for (let i = 0; i < Math.ceil(sec / FIXED_DT); i++) w.step(FIXED_DT, []);
}

describe('개선 tempo: 판 템포', () => {
  it('판이 열리면 바로 무리가 나와 1초 안에 화면 위쪽 (entry.y 근처) 까지 들어온다 · 예전은 화면 밖', () => {
    const w = run();
    stepFor(w, 1.2);
    const on = w.enemies.filter((e) => !e.dead && e.y > 0);
    expect(on.length).toBeGreaterThanOrEqual(tempoSize(1) - 1);
    expect(w.packs.some((p) => p.y >= TEMPO.entry.y - 1)).toBe(true);
    const o = run(['tempo']);
    stepFor(o, 1.2);
    for (const e of o.enemies) expect(e.y).toBeLessThan(0);
  });

  it('첫 1분은 무리가 작고 잦다: 예전보다 두 배 넘게 나오고, 한 마리 체력은 hpAll × hpEarly', () => {
    // 60초 동안 나온 적 수 (금방 죽는 셈: y 150 아래로 온 적은 지운다)
    const count = (w: World) => {
      const seen = new Set<number>();
      for (let i = 0; i < 60 / FIXED_DT; i++) {
        w.step(FIXED_DT, []);
        for (const e of w.enemies) {
          seen.add(e.id);
          if (e.y > 150) e.dead = true;
        }
      }
      return seen.size;
    };
    const a = run();
    const e1 = (() => { stepFor(a, 0.5); return a.enemies[0]; })();
    // 개선 unit · norm: 도파민 모드 적 체력 × UNIT.mul × NORM_HP
    expect(e1.maxHp).toBeCloseTo(BALANCE.wave.hpBase * tempoHp(1) * UNIT.mul * NORM_HP * RANKS.hp, 5);
    expect(tempoHp(1)).toBeCloseTo(TEMPO.hpAll * TEMPO.hpEarly, 5);
    expect(count(run())).toBeGreaterThan(count(run(['tempo'])) * 2);
    expect(tempoRate(1)).toBeGreaterThan(4);
  });

  it('화면 적 상한: 아무도 안 죽여도 상한 × 몰아침 배율 + 큰 파도 이상 쌓이지 않는다', () => {
    const w = run();
    let peak = 0;
    for (let i = 0; i < 50 / FIXED_DT && w.phase === 'playing'; i++) {
      w.step(FIXED_DT, []);
      // 선에 닿지 않게 붙잡아 둔다
      for (const e of w.enemies) if (e.y > 400) e.y = 400;
      peak = Math.max(peak, w.enemies.length);
    }
    const big = Math.min(TEMPO.bigCountMax, Math.round(tempoRate(w.wave) * TEMPO.bigCountSec));
    expect(peak).toBeLessThanOrEqual(Math.ceil(tempoCap(w.wave) * TEMPO.surgeCap) + big + 1);
    expect(peak).toBeGreaterThan(tempoCap(1));
  });

  it('웨이브가 바뀌면 큰 파도: 화면 가로를 채운 줄 무리 하나', () => {
    const w = run();
    stepFor(w, BALANCE.wave.durationSec - 0.5);
    const before = new Set(w.packs.map((p) => p.id));
    stepFor(w, 1);
    expect(w.wave).toBe(2);
    const fresh = w.packs.filter((p) => !before.has(p.id));
    const big = fresh.find((p) => w.enemies.filter((e) => e.pack === p).length >= 8);
    expect(big).toBeDefined();
    const xs = w.enemies.filter((e) => e.pack === big).map((e) => e.x);
    expect(Math.max(...xs) - Math.min(...xs)).toBeGreaterThan(BALANCE.field.width * 0.7);
  });

  it('미리보기 판 (sandbox) 은 그대로: 걷기 빠르기 · 체력이 예전과 같다', () => {
    const w = new World({ seed: 1, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: false, sandbox: true });
    const e = w.spawnEnemy('normal', 100, 100)!;
    expect(e.speed).toBeCloseTo(30 * BALANCE.enemy.speedMul, 5);
    expect(e.maxHp).toBeCloseTo(BALANCE.wave.hpBase * UNIT.mul * NORM_HP, 5);
  });
});
