/**
 * 배선 테스트 (A1, 12-09 유저: "유저가 트리거를 잘 짜서 단순한 공격들이 막 넓어지는 재미. 합성 규칙이 안 보이고 직접 정한다는 느낌이 약하다").
 * 합성 카드 대신 잇기 카드: 무기 A → B 선을 직접 긋는다. B 는 따로 쏘지 않고 A 가 내보내는 순간 그 자리에서 작게 열린다.
 * 엔진은 11월 실어 나르기 (data/links.ts CARRY · PAYLOAD, sim/chaos.ts attach · carry · payload) 를 그대로 쓴다.
 * 켜는 곳 RunConfig.wire (타이틀 "배선 테스트"). 정리 docs/design/wire.md
 */
import type { ArmCategory, WeaponSpec } from './chaos';

export const WIRE = {
  /** 뿌리 = 0, 이은 것 = 1, 그 다음 = 2, 3 까지 연다 (A → B → C → D) */
  maxDepth: 3,
  /** 잇기 카드를 고른 뒤 레벨 업 몇 번 동안 잇기 카드를 쉬나 */
  rest: 1,
  /** 잇기 카드가 뜰 확률 (이을 짝이 있고 쉬는 중이 아닐 때) */
  chance: 0.75,
  /** 열린 B 의 피해 = B 피해 × dmg × k (k = A 한 방 세기, 0.5~2). 합성은 0.6 (LINK.dmg). 봇 16판 1.0 → 16.0 · 1.5 → 17.3 웨이브 (보통 16.9) */
  dmg: 1.5,
  /** 한 단 깊어질 때마다 × */
  depthMul: 0.8,
  /** 이음 하나가 몰아서 열 수 있는 횟수 · 초당 다시 차는 수 */
  cap: 4,
  rate: 3,
} as const;

/**
 * 배선 mark 규칙 (RunConfig.wireRule = 'mark', 12-09): 표시 → 거둠 → 터짐.
 * 합성 v4 상태 반응 (A 가 남기고 B 가 노림) + 연쇄 폭발 (거둔 적이 터짐) 을 이음에 씀. 따로 열리는 공격이 없다
 */
export const WIRE_MARK = {
  /** A 가 맞힌 적에 남는 표시 (초) */
  ttl: 3,
  /** 표시된 적을 B 가 맞히면 그 한 방 × */
  react: 2,
  /** 거둔 적이 터지는 폭발: 그 한 방(×react 뒤) × boom, 반지름 radius + perDepth × 깊이 */
  boom: 0.7,
  radius: 38,
  perDepth: 8,
} as const;

/**
 * 배선 트리거 셋 (12-10 유저: "메인 무기 트리거 셋 · 트리거 하나에 여러 무기 · 여러 무기를 고루"):
 * 이음마다 언제를 고른다. hit = 지금 배선 (갈래가 정한 순간 그 자리에서), fire = A 가 쏠 때 앞쪽 적 자리에서,
 * mark = A 가 맞힌 적에 표시 → 다른 무기가 그 적을 맞히면 그 적에서. 한 무기 · 한 트리거에 셋까지
 */
export type WireTrig = 'fire' | 'hit' | 'mark';
export const WIRE_TRIGS: readonly { k: WireTrig; ic: string; name: string; say: string; color: string }[] = [
  { k: 'fire', ic: '🔫', name: '쏠 때', say: '쏠 때마다 · 앞쪽 적 자리', color: '#ff8a3d' },
  { k: 'hit', ic: '🎯', name: '맞을 때', say: '', color: '#4fc3ff' },
  { k: 'mark', ic: '◈', name: '표시 적', say: '맞힌 적을 다른 무기가 맞히면 · 그 적', color: '#c08bff' },
];
export const WIRE_PORT = {
  /** 한 무기 · 한 트리거에 이을 수 있는 수 */
  perTrig: 3,
  /** 표시 (mark) 가 남는 초 */
  markTtl: 3,
} as const;

type Cat = Exclude<ArmCategory, 'passive'>;

/** 내보내는 순간 (A 자리일 때): 언제 · 어디서. 판정은 data/links.ts CARRY 와 같다 */
export const WIRE_OUT: Record<Cat, string> = {
  hand: '탭할 때마다 · 탭한 자리',
  gun: '5발 맞힐 때마다 · 맞은 적',
  turret: '포탄이 터질 때마다 · 터진 자리',
  summon: '소환수가 적에 닿을 때 · 그 자리',
  magic: '주문이 걸릴 때 · 마법진 둘레 셋',
  trap: '함정이 밟힐 때 · 밟힌 자리',
  air: '두 번 떨어져 닿을 때마다 · 닿은 자리',
  charge: '110 달릴 때마다 · 달린 길',
  sound: '고리가 퍼질 때 · 가까운 적 둘',
  spinner: '세 번 벨 때마다 · 벤 자리',
  field: '장판 위 1초마다 · 적 하나',
  ray: '붙어서 세질 때마다 · 붙은 적',
  throw: '맞힐 때마다 · 맞은 자리',
  swarm: '1초 덮을 때마다 · 덮인 적',
  spirit: '혼 두 개마다 · 적이 죽은 자리',
  wall: '벽 앞 적을 칠 때 · 그 적',
};

/** 열리는 모습 (B 자리일 때): 그 자리에서 무엇이. data/links.ts PAYLOAD 의 짧은 말 */
export const WIRE_IN: Record<Cat, string> = {
  hand: '그 손 기술 한 번',
  gun: '작은 총구가 2초 난사',
  turret: '포탄 한 발이 근처 무리로',
  summon: '한 마리가 나와 적을 맡음',
  magic: '작은 마법진이 주문을 짧게',
  trap: '함정 하나가 깔림',
  air: '위에서 하나 더 떨어짐',
  charge: '작은 돌격이 가로지름',
  sound: '작은 고리 한 번',
  spinner: '날 하나가 튕겨 다님',
  field: '작은 장판 2초',
  ray: '가까운 적에 줄기 1.5초',
  throw: '튕겨 둘을 맞힘',
  swarm: '작은 구름 1.5초',
  spirit: '작은 정령이 떠서 쏨',
  wall: '방벽이 한 번 침',
};

/**
 * 갈래 판정이 안 닿는 무기 (터지는 · 꿰뚫는 · 튀는 총탄, 기둥 · 낙하 · 핵 · 이벤트 · 지진, 탐사 드론):
 * 맞힌 수로 센다 — 세 번 맞힐 때마다 맞은 적 자리에서. 무기마다 잰 것 tools/meeting/wire-carry.ts
 */
const FALLBACK_KINDS: ReadonlySet<string> = new Set(['column', 'columns', 'drop', 'nuke', 'event', 'quake']);
const FALLBACK_IDS: ReadonlySet<string> = new Set(['arm_sl_alien']);
/** 몇 번 맞힐 때마다 (느린 무기 = 쿨다운 1.5초 넘으면 맞힐 때마다) */
export function fallbackEvery(s: WeaponSpec): number {
  return s.cd >= 1.5 ? 1 : 3;
}
export function wireFallback(s: WeaponSpec): boolean {
  if (FALLBACK_KINDS.has(s.kind) || FALLBACK_IDS.has(s.id)) return true;
  return s.cat === 'gun' && s.kind === 'gun' && !!(s.p.boom || s.p.pierce || s.p.chain);
}

/** 이 무기가 A 일 때 내보내는 순간 (화면 글) */
export function wireOut(s: WeaponSpec): string {
  if (wireFallback(s)) return fallbackEvery(s) === 1 ? '맞힐 때마다 · 맞은 적' : '세 번 맞힐 때마다 · 맞은 적';
  return WIRE_OUT[s.cat as Cat] ?? '';
}

/** 이 무기가 B 일 때 열리는 모습 (화면 글) */
export function wireIn(s: WeaponSpec): string {
  return WIRE_IN[s.cat as Cat] ?? '';
}

/** 잇기 카드 id (무기 아님) */
export const WIRE_CARD = 'wire:';
