import { FIXED_DT } from '../../../src/data/balance';
import type { TapMode } from '../../../src/data/tap';
import { NO_META } from '../../../src/sim/stats';
import type { Command } from '../../../src/sim/types';
import { World } from '../../../src/sim/World';

/** 탭 미리보기 판 (pages/tap.ts · tools/meeting/tap-bot.ts 가 같이 쓴다): 실제 엔드리스 판을 중간 웨이브부터, 레벨 업 카드 없이 */
export const MODES: { mode: TapMode | undefined; name: string; ask: string; how: string }[] = [
  { mode: undefined, name: '지금', ask: '손이 할 일 없음', how: '보기만 하세요. 눌러도 아무 일이 없습니다.' },
  { mode: 'pop', name: '톡톡', ask: '어디를 칠까', how: '아무 때나 누르세요. 누른 자리가 터지고, 이은 무기가 차례로 하나씩 그 자리에 나옵니다.' },
  { mode: 'gather', name: '모아서 한 방', ask: '언제 터뜨릴까', how: '아래 칸이 차면 누르세요. 찬 칸만큼 한꺼번에 나옵니다. 세 칸 다 채우면 훨씬 셉니다.' },
  { mode: 'rally', name: '집중', ask: '누구부터 잡을까', how: '잡고 싶은 무리를 누르세요. 3초 동안 모든 무기가 그 무리를 노리고, 맞을 때마다 이은 무기가 나옵니다.' },
];

/** 줄 셋: 탭 → 첫 무기 → 둘째 무기 */
export const LANES: readonly (readonly [string, string])[] = [
  ['arm_hammer', 'arm_sp_disc'],
  ['arm_su_tiger', 'arm_tesla'],
  ['arm_f_lava', 'arm_cannon'],
];

const START_WAVE = 12;
const LEVEL = 3;

/** 레벨 업 창은 건너뛴다 (손에만 집중) */
function skipOffers(w: World): void {
  const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  a.offerQueue.length = 0;
  if (a.phase === 'choosing') ((a.offer = null), (a.phase = 'playing'));
}

export function makeTapWorld(mode: TapMode | undefined, lanes: readonly (readonly [string, string])[], seed: number): World {
  const w = new World({ seed, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: true, wire: true, tap: mode });
  skipOffers(w);
  w.wave = START_WAVE;
  for (const id of lanes.flat()) for (let i = 0; i < LEVEL; i++) w.augments.acquire(id, w);
  for (const [a, b] of lanes) if (!w.chaos!.applyWire(a, b)) throw new Error(`못 이음: ${a} > ${b}`);
  w.chaos!.tapRoot?.link(lanes.map((l) => l[0]));
  skipOffers(w);
  return w;
}

export function stepTapWorld(w: World, cmds: Command[]): void {
  // 피버 (화면 색이 바뀜) 는 빼고 탭만 본다
  if (w.chaos) w.chaos.heat = 0;
  w.step(FIXED_DT, cmds);
  if (w.phase !== 'ended') skipOffers(w);
}
