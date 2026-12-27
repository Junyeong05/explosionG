/**
 * 탭 시안 (data/tap.ts) 이 판을 바꾸나: 미리보기와 같은 판 (tools/showcase/pages/tap-scene.ts) 에서 버틴 초.
 *   npx tsx tools/meeting/tap-bot.ts [판 수=16] [첫 씨앗=1]
 * 손: none 안 누름 · rand 아무 데나 (0.6초마다) · dense 가장 몰린 곳 · low 선에 가장 가까운 무리. 모아서는 -full = 가득 찰 때만 · -wait = 가득 찰 때까지 기다리되 선 앞이 급하면 바로
 */
import { FIXED_DT } from '../../src/data/balance';
import type { TapMode } from '../../src/data/tap';
import type { Command, Enemy } from '../../src/sim/types';
import type { World } from '../../src/sim/World';
import { LANES, MODES, makeTapWorld, stepTapWorld } from '../showcase/pages/tap-scene';

type Hand = 'none' | 'rand' | 'dense' | 'low' | 'dense-full' | 'low-full' | 'low-wait';
const runs = Number(process.argv[2] ?? 16);
const first = Number(process.argv[3] ?? 1);
const only = process.argv[4];

function aim(w: World, hand: Hand): { x: number; y: number } | null {
  const E = w.enemies.filter((e) => !e.dead && e.y > 40);
  if (!E.length) return null;
  const near = (a: Enemy) => E.filter((o) => (o.x - a.x) ** 2 + (o.y - a.y) ** 2 < 55 * 55).length;
  if (hand.startsWith('low')) {
    const front = Math.max(...E.map((e) => e.y));
    return E.filter((e) => e.y > front - 60).reduce((a, b) => (near(b) > near(a) ? b : a));
  }
  return E.reduce((a, b) => (near(b) > near(a) ? b : a));
}

function run(mode: TapMode | undefined, hand: Hand, seed: number): number {
  const w = makeTapWorld(mode, LANES, seed);
  let cd = 0.5;
  let r = seed * 9301 + 49297;
  const rnd = () => (r = (r * 9301 + 49297) % 233280) / 233280;
  while (w.phase !== 'ended' && w.time < 180) {
    const cmds: Command[] = [];
    cd -= FIXED_DT;
    const T = w.chaos!.tapRoot;
    if (hand !== 'none' && T && cd <= 0) {
      const ready = mode === 'pop' || (mode === 'gather' ? T.loaded() >= (hand.endsWith('-full') || (hand === 'low-wait' && !w.enemies.some((e) => !e.dead && e.y > 470)) ? 3 : 1) : T.cd <= 0);
      if (ready) {
        cd = mode === 'pop' ? 0.3 : 0.6;
        const p = hand === 'rand' ? { x: 20 + rnd() * 320, y: 60 + rnd() * 480 } : aim(w, hand);
        if (p) cmds.push({ t: 'press', x: p.x, y: p.y }, { t: 'release', x: p.x, y: p.y });
      }
    }
    stepTapWorld(w, cmds);
    w.drainEvents();
  }
  return w.time;
}

const med = (a: number[]) => [...a].sort((x, y) => x - y)[a.length >> 1];
const mean = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length;
for (const m of MODES) {
  if (only && (m.mode ?? 'off') !== only) continue;
  for (const hand of (m.mode ? ['rand', 'low', ...(m.mode === 'gather' ? ['low-full', 'low-wait'] : [])] : ['none']) as Hand[]) {
    const t = Array.from({ length: runs }, (_, i) => run(m.mode, hand, first + i));
    console.log(`${(m.mode ?? 'off').padEnd(7)} ${hand.padEnd(11)} 버틴 초 평균 ${mean(t).toFixed(0)} · 중앙 ${med(t).toFixed(0)} · ${Math.min(...t).toFixed(0)}~${Math.max(...t).toFixed(0)}`);
  }
}
