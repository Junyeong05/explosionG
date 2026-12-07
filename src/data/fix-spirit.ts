/**
 * 개선 spirit (12-05 유저: "정령들이 너무 센 느낌, 엄청 많이 쏴 버리고. 정령들도 공격이 거의 비슷해 보여서 그냥 색깔만 다르다"):
 * 봇 96판 (tools/meeting/cat-share.ts): 정령은 피해 몫이 평균 무기의 0.31배로 오히려 약한데, 탄은 무기 하나가 초당 20발 (총 6발).
 *   정령 셋 (레벨 업 '+1 마리' 둘) × 짧은 쿨 × 혼 열 개마다 사방 열여섯 발 → 화면을 탄으로 덮어 세 보이고, 모두 같은 구슬이라 색만 다름.
 * 고침 (피해는 비슷하게 두고 탄 수 · 모양만):
 *   1. 정령은 둘까지 (넘는 '+1 마리' 는 그만큼 세기로)
 *   2. 정령마다 제 공격 하나 (by): 쿨을 길게 · 한 번을 세게 (아래 표)
 *   3. 혼 폭발 = 사방 열여섯 발 대신 제 공격을 크게 한 번 (burstMul). 합친 정령은 사방 여덟 발 (fusedRing)
 * 실린 정령 (다른 몸 안 재료) · 합성 시연이 바꾼 폭발은 그대로. 고치기 전 모습은 꼬리표 'spirit' (RunConfig.olds, 미리보기 olds: ['spirit'], 봇 OLDS=spirit).
 */
export type SpiritVerb = 'fan' | 'orb' | 'lob' | 'frost' | 'bolt' | 'pillar' | 'burst' | 'tractor' | 'snipe' | 'swarm' | 'prison' | 'vortex' | 'rapid' | 'arrow';

export interface SpiritAttack {
  verb: SpiritVerb;
  /** 쿨 배율 · 한 번 피해 배율 (무기 피해 기준). 혼자 Lv3 · 5 피해가 전과 비슷하게 맞춤 (tools/meeting/weapon-audit.ts ONLY=spirit, 전 OLDS=spirit) */
  cd: number;
  dmg: number;
  /** 갈래마다 쓰는 값 (발 수 · 퍼짐 · 반경 · 지속 · 빠르기 · 크기 · 멈춤 · 들어 올림) */
  n?: number;
  spread?: number;
  r?: number;
  ttl?: number;
  speed?: number;
  size?: number;
  hold?: number;
  lift?: number;
  /** 카드 · 미리보기 한 줄 */
  line: string;
}

export const SPIRIT = {
  /** 1. 한 무기 정령 최대 */
  maxDrones: 2,
  /** 3. 혼 폭발: 제 공격 피해 × burstMul, 크기 × burstSize */
  burstMul: 3,
  burstSize: 1.6,
  /** 범위로 치는 공격 (얼음 창 · 빛 기둥 · 수정 · 소용돌이 · 불덩이) 은 가까운 적 이만큼까지 합성 반응 (전: 구슬마다 반응) */
  touchN: 3,
  /** 합친 정령: 쿨 배율을 1 + (cd − 1) × fusedCd 로 (한 번 피해는 그만큼 낮게). 재료 반응이 맞힘마다 붙어 공격이 드물면 합성이 약해졌다 (정령 몸 짝 가운데 ×0.87) */
  fusedCd: 0.35,
  /** 합친 정령의 혼 폭발: 합성 규칙 (v2 혼탄 자리마다 …) 이 혼탄에 붙어 있어 사방 고리를 남기되 열여섯 → 이만큼 (한 발 피해 × 16/n) */
  fusedRing: 8,
  by: {
    arm_sl_fairy: { verb: 'fan', cd: 2.4, dmg: 1.1, n: 3, spread: 0.3, line: '빛 화살 세 발을 부채꼴로' },
    arm_sl_ghost: { verb: 'orb', cd: 2.4, dmg: 2.1, speed: 190, size: 8, line: '느린 큰 혼 하나가 줄을 끝까지 꿰뚫는다' },
    arm_sl_pumpkin: { verb: 'lob', cd: 2.6, dmg: 1.1, r: 34, ttl: 2.2, line: '불덩이를 던져 떨어진 자리에 불바다' },
    arm_sl_frost: { verb: 'frost', cd: 2.4, dmg: 1.45, r: 42, hold: 1.1, line: '하늘에서 얼음 창, 떨어진 둘레를 얼린다' },
    arm_sl_spark: { verb: 'bolt', cd: 2, dmg: 1.3, n: 3, line: '번개가 바로 꽂혀 셋에게 옮겨 간다' },
    arm_sl_angel: { verb: 'pillar', cd: 2.4, dmg: 0.95, r: 14, line: '적이 선 세로줄에 빛 기둥' },
    arm_sl_imp: { verb: 'burst', cd: 2.8, dmg: 1, n: 3, spread: 0.08, line: '지옥불 세 발을 빠르게, 그리고 쉰다' },
    arm_sl_alien: { verb: 'tractor', cd: 2.2, dmg: 1.85, lift: 220, line: '견인 광선으로 적을 뒤로 끌어 올린다' },
    arm_sl_eye: { verb: 'snipe', cd: 1.8, dmg: 2.25, speed: 2400, line: '노려보다 화면 끝까지 꿰뚫는 한 줄' },
    arm_sl_queen: { verb: 'swarm', cd: 2.8, dmg: 0.66, n: 4, spread: 1.4, line: '빛 넷을 흩뿌리면 저마다 적을 쫓는다' },
    arm_sl_crystal: { verb: 'prison', cd: 2.4, dmg: 1.75, r: 40, hold: 1, line: '수정에 가둬 둘레를 잠깐 멈춘다' },
    arm_sl_genie: { verb: 'vortex', cd: 3, dmg: 1.6, r: 58, ttl: 0.9, line: '소용돌이로 빨아들였다가 터진다' },
    arm_drone: { verb: 'rapid', cd: 1, dmg: 1, line: '드론 둘이 레이저를 자주 (그대로)' },
  } as Record<string, SpiritAttack>,
} as const;

/**
 * 개선 angel (12-07 유저: "천사는 뭔 기술인지 모르겠다, 투사체가 날아가는 형태도 아니고").
 * 전: 카드는 "빛 화살" 인데 표적 세로줄에 화면 맨 위부터 빛 띠 (pillar) 가 떠서 천사와 이어지지 않았다.
 * 지금: 천사가 큰 빛 화살 한 발을 쏴 n 마리를 꿰뚫는다 (보이게 느리게). 고치기 전 꼬리표 'angel'.
 */
export const ANGEL_ARROW: SpiritAttack = { verb: 'arrow', cd: 2.4, dmg: 1.45, n: 3, speed: 520, line: '큰 빛 화살 한 발이 셋을 꿰뚫는다' };
