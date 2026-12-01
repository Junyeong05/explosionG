/**
 * 개선 lvfix (12-01): 레벨 업 카드가 적힌 대로 먹게 (docs/design/balance-sweep.md "레벨 업 카드 점검").
 * 공격 무기를 Lv1~5 한 단계씩 쟀더니 판 결과가 한 자리도 안 바뀐 단계가 107개였다.
 *
 * 고치기 전 모습은 꼬리표 'lvfix' (RunConfig.olds, 미리보기 olds: ['lvfix'], 봇 OLDS=lvfix).
 * 바뀐 레벨 업 표는 data/chaosUp.ts 에 있고, 고치기 전 표는 아래 LVFIX_OLD_UP (꼬리표가 켜지면 sim 이 이걸 쓴다).
 */
import type { UpStep } from './chaosUp';

export const LVFIX = {
  /**
   * 빠른 총 연사: 쿨다운이 끝나고 남은 시간(넘친 몫)을 다음 쿨다운으로 넘긴다 (전: 버려서 1/60초 단위로 올림).
   * 넘기는 몫은 한 프레임까지, 쿨이 한 프레임보다 짧으면 한 프레임에 이만큼까지 쏜다
   */
  maxShots: 4,
  /** 도탄총: 튕김 하나마다 탄 수명 + (화면 폭을 한 번 건너는 시간 × 이만큼). 전: 사거리 / 빠르기 (튕김 셋째부터 못 씀) */
  bounceCross: 1.1,
  /** 탄 수명 상한 (전 4초) */
  bounceTtlMax: 7,
  /**
   * 도탄: 튕김이 남은 탄은 적에 맞아도 안 죽고 둘레 ricoR 안 다음 적에게 튕겨 간다 (튕김 하나, 튕긴 뒤 피해 × ricoDmg).
   * 전: 맞으면 끝이라 벽 튕김은 빗나간 탄만 썼다 (혼자 판에서 튕김 0번). 도탄총 Lv1 이 총 가운데값의 0.6 배였다 → ×0.25 면 가운데값쯤
   */
  ricoR: 150,
  ricoDmg: 0.25,
  /**
   * 줄기 광선 (쿨 < BEAM.chargeCd) 관통: 무기 자리에서 표적을 지나 사거리 끝까지 줄 위 적 (표적 앞 · 뒤)을 가까운 순서로 관통 수만큼 이 몫으로.
   * 뒤만 보면 줄 위에 적이 드물어 관통 +1 이 여전히 헛카드였다 (씨앗 둘: 레이저 소총 · 펄스 · 이온 · 프리즘 · 거울 관통 단계 그대로)
   */
  pierceDmg: 0.6,
  /** 줄기 광선 맞는 폭: 굵기 × 이만큼 + 적 반지름 (충전 광선 BEAM.hitW 와 같게) */
  hitW: 1.6,
  /** 관통 그림: 마지막으로 꿰뚫은 뒤 이 초까지 줄기를 그 적까지 그린다 */
  pierceShow: 0.2,
  /** 떼 크기: 기본 떼보다 한 마리(떼 크기 +1 · 다중) 늘 때마다 무는 힘 + 이만큼 (전: 구름 반지름 +3 만, 씨앗 여섯 +5~10%) */
  swarmBite: 0.2,
  /**
   * 카드 값 어림 (sim/feelG.ts levelStep, 죽은 카드 거르기 · "화력 +N%"): 관통 · 튕김 한 단계 = 지금 수 대비 늘어난 몫 × 이만큼.
   * 씨앗 둘 측정: 줄기 광선 관통 단계 평균 +9% (관통 2~3 에 +1 → ×0.3), 도탄 튕김 +1 · +2 = +16% · +27% (튕김 3 · 4 에 → ×0.6).
   * 전: 값 0 이라 floor (3%) 아래 → 레벨 업 카드로 안 나왔다
   */
  stepW: { pierce: 0.3, bounce: 0.6 },
  /** 철구 "공 +1": 공마다 이만큼 늦게, 다른 줄로 (전: 쓸기는 수를 안 써서 공이 늘 하나) */
  ballGap: 0.25,
} as const;

const S = (label: string, d: UpStep['d']): UpStep => ({ label, d });
const KIND_PULL: UpStep[] = [S('범위 +15', { radius: 15 }), S('폭발 범위 +12', { boom: 12 }), S('피해 +40%', { dmg: 0.4 }), S('쿨다운 -20%', { cd: 0.8 })];
const KIND_SWEEP: UpStep[] = [S('피해 +30%', { dmg: 0.3 }), S('폭 +10', { width: 10 }), S('쿨다운 -15%', { cd: 0.85 }), S('피해 +40%', { dmg: 0.4 })];
const KIND_BEAM: UpStep[] = [S('피해 +30%', { dmg: 0.3 }), S('굵기 +2', { width: 2 }), S('관통 +1', { pierce: 1 }), S('피해 +40%', { dmg: 0.4 })];
const KIND_DROP: UpStep[] = [S('피해 +30%', { dmg: 0.3 }), S('범위 +15', { radius: 15 }), S('한 번에 +1', { count: 1 }), S('피해 +40%', { dmg: 0.4 })];

/** 고치기 전 레벨 업 표 (무기 id → Lv2~5). 여기 없는 무기는 표가 안 바뀌었다 */
export const LVFIX_OLD_UP: Record<string, UpStep[]> = {
  // 끌어모으기: 다 모아서 터뜨려 "폭발 범위 +" 가 헛카드
  arm_f_gravity: KIND_PULL,
  arm_f_whirlpool: KIND_PULL,
  arm_f_quicksand: KIND_PULL,
  arm_t_blacktower: KIND_PULL,
  arm_m_wormhole: KIND_PULL,
  arm_h_gravity: [S('범위 +6', { radius: 6 }), S('피해 +25%', { dmg: 0.25 }), S('빨아들이는 시간 +0.4초', { ttl: 0.4 }), S('폭발 범위 +8', { boom: 8 })],
  arm_blackhole: [S('범위 +8', { radius: 8 }), S('폭발 범위 +6', { boom: 6 }), S('피해 +25%', { dmg: 0.25 }), S('쿨다운 -10%', { cd: 0.9 })],
  // 화면 전체 쓸기: 이미 화면 전체라 "폭 +" 가 헛카드
  arm_c_dozer: KIND_SWEEP,
  arm_c_surf: KIND_SWEEP,
  arm_m_avalanche: KIND_SWEEP,
  arm_m_flood: KIND_SWEEP,
  arm_bowling: [S('공 +1', { count: 1 }), S('피해 +30%', { dmg: 0.3 }), S('공 +1', { count: 1 }), S('공 크기 +15', { width: 15 })],
  arm_tsunami: [S('물결 두께 +15', { width: 15 }), S('피해 +30%', { dmg: 0.3 }), S('쿨다운 -15%', { cd: 0.85 }), S('밀어내기 +150', { knock: 150 })],
  // 충전 광선: 화면 끝까지 줄 위 적 전부라 "관통 +1" 이 헛카드
  arm_r_death: KIND_BEAM,
  arm_r_hyper: KIND_BEAM,
  arm_r_rainbow: KIND_BEAM,
  // 쿨 긴 무기: 쏠 때마다 이미 범위가 전멸이라 피해 업이 안 보임 → 쿨다운 위주
  arm_nuke: [S('쿨다운 -15%', { cd: 0.85 }), S('피해 +40%', { dmg: 0.4 }), S('쿨다운 -15%', { cd: 0.85 }), S('피해 +60%', { dmg: 0.6 })],
  arm_m_supernova: [S('피해 +30%', { dmg: 0.3 }), S('쿨다운 -10%', { cd: 0.9 }), S('사거리 +30', { range: 30 }), S('피해 +40%', { dmg: 0.4 })],
  arm_train: [S('피해 +30%', { dmg: 0.3 }), S('쿨다운 -15%', { cd: 0.85 }), S('피해 +40%', { dmg: 0.4 }), S('쿨다운 -15%', { cd: 0.85 })],
  arm_tornado: [S('빨아들이는 범위 +1', { count: 1 }), S('피해 +40%', { dmg: 0.4 }), S('쿨다운 -15%', { cd: 0.85 }), S('빨아들이는 범위 +1', { count: 1 })],
  arm_ufo: [S('빔 폭 +1', { count: 1 }), S('피해 +40%', { dmg: 0.4 }), S('쿨다운 -15%', { cd: 0.85 }), S('빔 폭 +1', { count: 1 })],
  arm_a_moon: KIND_DROP,
};
