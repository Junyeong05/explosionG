/**
 * 개선 ulook (12-06, 유저: "소환수 플립되면서 가늘어지고 반대로 뒤집히는 게 보기 싫다 · 크기가 다 너무 작은 경우가 있다,
 * 떼는 작아도 되는데 메카로봇 같은 건 커야 맛이 산다"). 그림만 (판정 · 맞는 범위는 그대로). 고치기 전 꼬리표 'ulook'.
 */
export const ULOOK = {
  /** 좌우로 이만큼 (진행 방향 sin) 확실히 갈 때만 돌아본다 */
  turnAt: 0.55,
  /** 한 번 돌아보면 이 시간 (초) 은 그대로 (왔다 갔다 뒤집힘 막기) */
  hold: 0.6,
} as const;

/** 소환수 · 돌격 유닛 그림 크기 배율 (무기 id). 없는 무기는 1. 혼자 나가는 큰 것은 크게, 떼는 작게 */
export const UNIT_SIZE: Record<string, number> = {
  // 소환수: 혼자 · 무거운 것
  arm_robot: 1.65, arm_mecha: 1.35, arm_su_kangaroo: 1.5, arm_su_gorilla: 1.3, arm_bear: 1.3, arm_su_turtle: 1.35,
  arm_granny: 1.15, arm_soldier: 1.15, arm_sheep: 1.15, arm_dog: 1.15, arm_su_fox: 1.1,
  // 소환수: 무리
  arm_su_wolf: 1.1, arm_su_zombie: 1.1, arm_su_crab: 1.15, arm_su_pigs: 1.05, arm_chicken: 0.95,
  // 소환수: 떼
  arm_rats: 0.9, arm_bees: 0.85,
  // 돌격: 혼자 · 큰 차와 짐승
  arm_c_firetruck: 1.4, arm_c_ambulance: 1.35, arm_c_tractor: 1.2, arm_c_bus: 1.1, arm_c_mammoth: 1.2, arm_rhino: 1.3,
  arm_su_tiger: 1.2, arm_su_unicorn: 1.2, arm_dino: 1.4, arm_elephant: 1.2,
  // 돌격: 무리
  arm_knight: 1.2, arm_cows: 1.15, arm_c_bumper: 1.3, arm_c_tram: 1.2, arm_su_shark: 1.2, arm_c_bikers: 1.1, arm_c_boars: 1.1,
  arm_c_skate: 1.1, arm_c_sled: 1.1, arm_c_rocketcart: 1.1,
};
