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
export function gunEff(spec: WeaponSpec, e: { p: WeaponParams; dmg: number; cd: number }, L: number): void {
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
  }
  e.dmg *= k * measured(spec.id, L);
}
