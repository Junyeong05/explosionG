/**
 * 탭 시안 (12-27): 모든 판에 탭 하나를 기본으로 주고, 탭한 자리에서 이어 둔 무기가 열린다 (배선의 첫 방아쇠 = 내 손).
 * 셋은 손이 하는 고민이 다르다: pop = 어디를 · gather = 언제 · rally = 누구부터.
 * 켜는 곳 RunConfig.tap (게임 기본은 꺼짐), 규칙 sim/tapRoot.ts, 미리보기 tools/showcase/pages/tap.ts, 정리 docs/design/tap.md
 */
export type TapMode = 'pop' | 'gather' | 'rally';

export const TAP = {
  /** 탭에 이을 수 있는 무기 수 */
  slots: 3,
  /** 탭에서 여럿 열릴 때 사이 (초): 따다닥 */
  gap: 0.09,
  /** 톡톡: 누를 때마다 작은 터짐, 이은 무기는 차례로 하나씩 (tokens 까지 몰아서, 초당 rate 번 다시 참) */
  pop: { minGap: 0.1, r: 30, dmg: 0.4, tokens: 2, rate: 1.1, k: 0.5 },
  /** 모아서 한 방: 칸 셋 = 이은 무기 셋. 칸마다 차는 초가 갈수록 짧다 (일찍 누르면 느린 첫 칸부터 다시). 누르면 찬 칸이 다 열리고 비움. 세기는 [하나 · 둘 · 가득] (덜 찬 것은 급할 때만, 기다리면 훨씬 셈) */
  gather: { sec: [3, 0.7, 0.4], perKill: 0.004, r: [30, 48, 80], dmg: [0.2, 0.8, 4.5], k: [0.2, 0.5, 1.6] },
  /** 집중: 누른 곳 r 안 적에 표시 ttl 초. 내 무기가 표시된 적부터 노리고, 표시된 적이 맞으면 이은 무기가 열림 (every 초마다, 한 번에 max 번까지) */
  rally: { cd: 2.4, r: 62, ttl: 3, dmg: 0.4, every: 0.3, max: 6, k: 0.5 },
} as const;
