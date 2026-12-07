import type { WeaponParams, WeaponSpec } from './chaos';
import { GUN_K } from './fix-gun-k';

/**
 * 개선 gun (12-06 유저: "투사체 갯수 · 무기 공격 간격 확 줄이라고 했는데 총은 잘 안 되어 있네? 총들도 속도 확 줄여.
 * 나가는 투사체 속도도 총이니까 다른 것보다는 빨라야 하지만 여전히 너무 빠르다").
 * 총 갈래 (cat 'gun') 는 레벨 · 합성과 상관없이 발사 간격을 늘리고 · 한 번에 나가는 수 · 연발을 줄이고 · 줄어든 만큼 한 발을 세게 (딜 그대로).
 * 나는 빠르기 (보통 탄 · 저격, fx-shots.ts 로 줄인 값에) 를 한 번 더 줄인다 (로켓 · 화염 · 유도는 그대로). 고치기 전 꼬리표 'gun'.
 * thin (낮은 레벨 덜 나가게) 과 겹친다: Lv1 권총 0.55초 → 0.55 × 1.15 × cd.
 */
export const GUN = {
  /** 쿨다운 배 (1.5 = 발사 속도 0.67배) */
  cd: 1.5,
  /** 한 번에 나가는 수 · 연발 배 (반올림, 1 아래로는 안 감) */
  count: 0.7,
  /** 나는 빠르기 배 (보통 탄 · 저격) */
  speed: 0.75,
};

/**
 * 개선 gunrate (12-07 유저: "총 쪽에서 발사 간격 확 줄여봐, 아직도 제대로 안 되어 있다").
 * 위 gun 은 모든 총을 같은 배로만 늦춰서, 원래 빠른 총 (개틀링 Lv5 초당 25발 · 미니건 15 · 화염 13 · 경기관총 9 …) 은 그대로 쏟아냈다.
 * 그래서 총마다 한 번 쏘는 간격과 초당 나가는 탄 수에 바닥 · 상한을 두고, 늦춘 만큼 한 발을 세게 (딜 그대로). 고치기 전 꼬리표 'gunrate'.
 * 쿨다운 줄이는 강화 (연사 · 총기 장인 · 가속) 는 이 뒤에 곱한다.
 */
export const GUN_RATE = {
  /** 모든 총 쿨다운 배 (gun 의 1.5 에 더해) */
  cd: 1.35,
  /** 한 번 쏘는 간격 바닥 (초) */
  minCd: 0.5,
  /** 초당 나가는 탄 상한 (한 번 수 × 연발 ÷ 간격) */
  maxRate: 3,
  /**
   * 한 발씩 쏘던 연사총이 상한에 걸리면 이만큼 몰아 쏘고 쉰다 (12-07 점검: 0.5초마다 한 덩이씩 = 메트로놈, 화염방사기 · 고압 수포는 줄기가 안 됨).
   * 초당 탄 수는 그대로 (maxRate), 간격만 spurt / maxRate 초
   */
  spurt: 3,
};

/** 잰 배율 (Lv1 · 3 · 5, 혼자 든 판 딜을 전과 맞춤, fix-gun-k.ts = tools/meeting/gun-gen.py) 을 레벨 L 로 (사이는 기하 보간) */
function measured(id: string, L: number): number {
  const k = GUN_K[id];
  if (!k) return 1;
  const l = Math.min(5, Math.max(1, L));
  const [a, b] = l <= 3 ? [k[0], k[1]] : [k[1], k[2]];
  const t = l <= 3 ? (l - 1) / 2 : (l - 3) / 2;
  return a ** (1 - t) * b ** t;
}

/** L 레벨 총 수치에 gun 을 씌운다 (e 를 고친다) */
export function gunEff(spec: WeaponSpec, e: { p: WeaponParams; dmg: number; cd: number }, L: number, rate = false, spurt = false): void {
  if (spec.cat !== 'gun') return;
  const p = e.p;
  let k = 1;
  if (p.count && p.count > 1) {
    const n = Math.max(1, Math.round(p.count * GUN.count));
    k *= p.count / n;
    p.count = n;
  }
  if (p.burst && p.burst > 1) {
    const n = Math.max(1, Math.round(p.burst * GUN.count));
    k *= p.burst / n;
    p.burst = n;
  }
  if (spec.cd > 0) {
    e.cd *= GUN.cd;
    k *= GUN.cd;
    if (rate) {
      // gunrate: 더 늦추고, 간격 바닥 · 초당 탄 상한. 한 발씩 쏘던 연사총은 몰아 쏘기 (spurt 발) 로
      const T0 = spec.cd * e.cd;
      const n = (p.count ?? 1) * (p.burst ?? 1);
      let T = T0 * GUN_RATE.cd;
      let n2 = n;
      if (T < Math.max(GUN_RATE.minCd, n / GUN_RATE.maxRate)) {
        if (n === 1 && spurt) {
          n2 = GUN_RATE.spurt;
          p.burst = n2;
        }
        T = Math.max(T, GUN_RATE.minCd, n2 / GUN_RATE.maxRate);
      }
      e.cd *= T / T0;
      // 초당 피해 그대로: 한 발 × (전 초당 탄 ÷ 지금 초당 탄)
      k *= n / T0 / (n2 / T);
    }
  }
  e.dmg *= k * measured(spec.id, L);
}
