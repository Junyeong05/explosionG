import { ART_PACE } from './fx-artpace';
/**
 * 총알 빠르기 낮추기 (12-03 유저: "총알 속도가 좀 과하게 빠른 느낌들도 좀 있거든. 나중에 배속을 열어준다 했을때 너무 좀 과해지는
 * 느낌이 날것 같기도 해서. 전에 이속 조정할때 싹 했던거처럼 총알 들 쪽이나 이런것도 속도 조절을 좀 해보고").
 *
 * fx-pace.ts 가 지나가는 물체(돌격 · 쓸기 · 이벤트 …)의 시간을 늦췄다면, 여기서는 총알 · 화살 · 구슬 · 표창의 '나는 빠르기'만 늦춘다.
 * 시간을 늦추면 점사 간격 · 쏘는 박자까지 늘어나서, 빠르기(px/초)만 줄이고 수명은 사거리 / 빠르기 그대로 (같은 데까지 날아간다).
 * 쏘는 박자 · 한 발 피해 · 사거리는 그대로. RunConfig.shotOld 면 전 빠르기 (미리보기 전/지금).
 *
 *   보통 탄 (예광탄 · 화살 · 구슬 · 표창): floor 보다 빠르면 floor × (빠르기 / floor)^curve. 빠를수록 많이 줄고 순서는 그대로
 *     700 → 547 (×0.78) · 800 → 574 (×0.72) · 900 → 598 (×0.66) · 1000 → 619 (×0.62)
 *   저격 (target 'strong' 또는 snipeAt 이상): × snipe. 보통 탄보다 한눈에 빠르게 남는다
 *     지정사수 1400 → 840 · 저격총 1600 → 960 · 대물 2200 → 1320
 *   그대로: 유도 로켓 · 미사일 (이미 느리게 나가 꺾는다), 화염, 블랙홀 구슬, floor 이하 (유탄 420 · 플라즈마 480 …),
 *     포물선으로 던지는 것 (thrown · tossed) · 떨어지는 것 (faller) · 소환수 · 손 저격 (바로 맞음)
 */
export const SHOTS = {
  /** 이보다 느린 탄은 그대로 (px/초) */
  floor: 480,
  /** 보통 탄 눌러 줄이기 (0 = 모두 floor, 1 = 그대로) */
  curve: 0.35,
  /** 저격 갈래 배 */
  snipe: 0.6,
  /** 이 빠르기 이상이면 저격으로 친다 */
  snipeAt: 1300,
  /**
   * 초당 피해를 전과 같게 맞추는 피해 배 (무기 id → 배). 12-03 봇 (tools/chaos/shot-check.ts): 총알 쏘는 무기 57 혼자 Lv3,
   * 움직이는 적, 씨앗 여섯 → 3% 넘게 벌어진 것은 씨앗 열여섯 · 마흔여덟로 다시. 보통 탄 가운데 ×0.996 (그대로).
   * 씨앗을 늘려도 3% 넘게 남은 것만: 개틀링 ×0.961 · 드론 편대 ×0.973 (넓게 흩뿌리거나 움직이며 쏘는 것) 은 올리고,
   * 대물저격총 ×1.18 (느려진 사이 적이 줄에 걸어 들어와 더 꿰뚫음) 은 내린다 (→ ×1.12, 남은 몫은 한 방 처치 문턱이라 더 깎지 않음).
   * 저격총 ×1.05 · 지정사수 ×1.03 은 문턱 언저리라 그대로 (×0.93 만 해도 ×0.90 로 떨어진다)
   */
  dmg: { arm_gatling: 1.04, arm_drone: 1.03, arm_amr: 0.87 } as Record<string, number>,
} as const;

export type ShotClass = 'keep' | 'bullet' | 'snipe';

/** 탄 하나의 갈래: 빠르기를 줄일지 · 얼마나 */
export function shotClass(p: { speed?: number; homing?: number; tracer?: string; pullOrb?: boolean; target?: string }): ShotClass {
  const sp = p.speed ?? 800;
  if (p.homing || p.pullOrb || p.tracer === 'flame' || p.tracer === 'rocket') return 'keep';
  if (p.target === 'strong' || sp >= SHOTS.snipeAt) return 'snipe';
  return sp > SHOTS.floor ? 'bullet' : 'keep';
}

/** 레벨 · 강화 전 기본 빠르기 → 지금 빠르기. art = 12-05 한 번 더 낮추기 (fx-artpace.ts, 꼬리표 artpace) */
export function shotSpeed(p: { speed?: number; homing?: number; tracer?: string; pullOrb?: boolean; target?: string }, old: boolean, art = false): number {
  const sp = p.speed ?? 800;
  if (old) return sp;
  switch (shotClass(p)) {
    case 'snipe':
      return sp * SHOTS.snipe * (art ? ART_PACE.snipe : 1);
    case 'bullet':
      return SHOTS.floor * (sp / SHOTS.floor) ** SHOTS.curve * (art ? ART_PACE.bullet : 1);
    default:
      return sp;
  }
}
