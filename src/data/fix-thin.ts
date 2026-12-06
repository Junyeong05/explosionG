import type { ArmCategory, WeaponParams, WeaponSpec } from './chaos';
import { THIN_K } from './fix-thin-k';

/**
 * 개선 thin (12-06, 유저: "투사체 갯수 · 유닛 수 · 소환 갯수 · 소환 시간 · 발사 속도 · 갯수를 전반적으로 확 줄여 보자.
 * 다른 류들은 이 정도로 많아지는 건 합성 엄청 하고 난 뒤").
 * 모든 무기의 한 번에 나가는 수 (count) · 연발 (burst) · 쿨다운 · 남아 있는 시간 (ttl) 을 줄이고,
 * 줄어든 만큼 한 발 피해를 올려 딜은 그대로 ("적게 · 세게"): 무기마다 혼자 든 판 딜을 전과 맞춘 배율 fix-thin-k.ts
 * (만들기: weapon-audit 를 OLDS=thin · THIN_COMP=0 로 두 번 → py -3 -I tools/meeting/thin-gen.py). 판 위 물체 수 확인 tools/meeting/clutter-count.ts.
 * 고치기 전 꼬리표 'thin'.
 */
export const THIN = {
  /** 한 번에 나가는 수 · 연발 배율 (반올림, 1 아래로는 안 감) */
  count: 0.5,
  burst: 0.5,
  /** 쿨다운 배율 (1.4 = 발사 속도 0.71배) */
  cd: 1.4,
  /** 남아 있는 시간 배율 (소환수 · 떼 · 정령 · 함정 · 장판 …) */
  ttl: 0.6,
  /** 줄어든 만큼 한 발 피해를 올리나 (측정용으로 끌 수 있다) */
  comp: true,
};

/** 쿨다운을 늘리지 않는 갈래: 손 (탭) · 강화 · 방벽 */
const NO_CD: ReadonlySet<ArmCategory> = new Set(['hand', 'passive', 'wall']);

/** p.ttl 을 바로 줄이는 갈래 (구역을 까는 것) */
export const ZONE_TTL: ReadonlySet<ArmCategory> = new Set(['field', 'hand']);
/** 생길 때 수명을 줄이는 물체 (날아가는 탄 · 던진 것은 비행 시간이라 빼고, 정령 몸 · 혼은 그대로) */
export const THIN_LIVE: ReadonlySet<string> = new Set(['trap', 'walker', 'soldier', 'dino', 'cow', 'sheep', 'donkey', 'swarm', 'saw', 'vortex', 'storm', 'tornado', 'bubble']);

/** 지금 레벨 수치에 thin 을 씌운다 (e 를 고친다). comp = 줄인 만큼 피해 보정 (합친 몸 안 재료는 false) */
export function thinEff(spec: WeaponSpec, e: { p: WeaponParams; dmg: number; cd: number }, comp = true): void {
  if (spec.cat === 'passive') return;
  const p = e.p;
  let k = 1;
  if (p.count && p.count > 1) {
    const n = Math.max(1, Math.round(p.count * THIN.count));
    k *= p.count / n;
    p.count = n;
  }
  if (p.burst && p.burst > 1) {
    const n = Math.max(1, Math.round(p.burst * THIN.burst));
    k *= p.burst / n;
    p.burst = n;
  }
  if (spec.cd > 0 && !NO_CD.has(spec.cat)) {
    e.cd *= THIN.cd;
    k *= THIN.cd;
  }
  // 남는 시간: 장판 · 손 (구역) 은 여기서, 나머지 (덫 · 소환수 · 떼 · 회전체 …) 는 물체가 생길 때 (Chaos.add, THIN_LIVE)
  if (p.ttl && p.ttl > 0 && ZONE_TTL.has(spec.cat)) {
    p.ttl *= THIN.ttl;
    k /= THIN.ttl;
  }
  // 보정: 무기마다 잰 값 (혼자 든 판 딜이 전과 같게, fix-thin-k.ts), 없으면 이론 값
  if (THIN.comp && comp) e.dmg *= THIN_K[spec.id] ?? k;
}
