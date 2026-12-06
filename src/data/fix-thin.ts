import type { ArmCategory, WeaponParams, WeaponSpec } from './chaos';
import { THIN_K } from './fix-thin-k';

/**
 * 개선 thin (12-06, 유저: "투사체 갯수 · 유닛 수 · 소환 갯수 · 소환 시간 · 발사 속도 · 갯수를 전반적으로 확 줄여 보자.
 * 다른 류들은 이 정도로 많아지는 건 합성 엄청 하고 난 뒤". 이어서: "상한이 아니라 초반에 소환되는 양이 확 적게.
 * 원래 적게 나오던 게 합성하고 업글해서 미친 듯이 뿜어내는 건 그것대로 도파민").
 * 레벨이 낮을수록 한 번에 나가는 수 (count) · 연발 (burst) · 발사 속도 · 남아 있는 시간 (ttl) 을 크게 줄이고, Lv5 와 합친 몸은 예전 그대로.
 * 줄어든 만큼 한 발 피해를 올려 딜은 레벨마다 그대로 ("적게 · 세게"): 무기마다 혼자 든 판 딜을 전과 맞춘 배율 fix-thin-k.ts (Lv1 · 3 · 5)
 * (만들기: weapon-audit 를 OLDS=thin · THIN_COMP=0 로 두 번 → py -3 -I tools/meeting/thin-gen.py, REFINE=1 로 다듬기).
 * 판 위 물체 수 확인 tools/meeting/clutter-count.ts. 고치기 전 꼬리표 'thin'.
 */
export const THIN = {
  /** 레벨 (1~5) 마다 한 번에 나가는 수 · 연발 배율 (반올림, 1 아래로는 안 감) */
  count: [0.55, 0.65, 0.75, 0.9, 1],
  /** 레벨마다 쿨다운 배율 (1.15 = 발사 속도 0.87배). 초반 적은 한 방에 죽어 세게 쏴도 잡는 속도는 쏜 횟수만큼이라 조금만 (1.6 이면 봇 웨이브 18.4 → 12.9) */
  cd: [1.15, 1.1, 1.05, 1, 1],
  /** 레벨마다 남아 있는 시간 배율 (소환수 · 떼 · 함정 · 회전체 · 장판) */
  ttl: [0.5, 0.6, 0.7, 0.85, 1],
  /** 레벨마다 피해를 더 얹는 몫: 혼자 든 판 딜은 맞춰도, 실제 판 (적 여럿 · 무기 여럿) 에선 적은 탄이 덜 맞아 초반이 약해진다 (봇 arm-count 로 맞춤) */
  boost: [1.3, 1.25, 1.15, 1.05, 1],
  /** 줄어든 만큼 한 발 피해를 올리나 (측정용으로 끌 수 있다) */
  comp: true,
};

/** 레벨 → 표 칸 (1~5) */
const at = (t: number[], L: number) => t[Math.min(5, Math.max(1, Math.round(L))) - 1];
export const thinCount = (L: number) => at(THIN.count, L);
export const thinTtl = (L: number) => at(THIN.ttl, L);

/** 쿨다운을 늘리지 않는 갈래: 손 (탭) · 강화 · 방벽 */
const NO_CD: ReadonlySet<ArmCategory> = new Set(['hand', 'passive', 'wall']);

/** p.ttl 을 바로 줄이는 갈래 (구역을 까는 것) */
export const ZONE_TTL: ReadonlySet<ArmCategory> = new Set(['field', 'hand']);
/** 생길 때 수명을 줄이는 물체 (날아가는 탄 · 던진 것은 비행 시간이라 빼고, 정령 몸 · 혼은 그대로) */
export const THIN_LIVE: ReadonlySet<string> = new Set(['trap', 'walker', 'soldier', 'dino', 'cow', 'sheep', 'donkey', 'swarm', 'saw', 'vortex', 'storm', 'tornado', 'bubble']);

/** 잰 배율 (Lv1 · 3 · 5) 을 레벨 L 로 (사이는 기하 보간) */
function measured(id: string, L: number): number | undefined {
  const k = THIN_K[id];
  if (!k) return undefined;
  const l = Math.min(5, Math.max(1, L));
  const [a, b] = l <= 3 ? [k[0], k[1]] : [k[1], k[2]];
  const t = l <= 3 ? (l - 1) / 2 : (l - 3) / 2;
  return a ** (1 - t) * b ** t;
}

/** L 레벨 수치에 thin 을 씌운다 (e 를 고친다). comp = 줄인 만큼 피해 보정 (합친 몸 안 재료는 false) */
export function thinEff(spec: WeaponSpec, e: { p: WeaponParams; dmg: number; cd: number }, L: number, comp = true): void {
  if (spec.cat === 'passive') return;
  const p = e.p;
  const cn = thinCount(L);
  let k = 1;
  if (p.count && p.count > 1) {
    const n = Math.max(1, Math.round(p.count * cn));
    k *= p.count / n;
    p.count = n;
  }
  if (p.burst && p.burst > 1) {
    const n = Math.max(1, Math.round(p.burst * cn));
    k *= p.burst / n;
    p.burst = n;
  }
  const cd = at(THIN.cd, L);
  if (spec.cd > 0 && !NO_CD.has(spec.cat) && cd !== 1) {
    e.cd *= cd;
    k *= cd;
  }
  // 남는 시간: 장판 · 손 (구역) 은 여기서, 나머지 (덫 · 소환수 · 떼 · 회전체 …) 는 물체가 생길 때 (Chaos.add, THIN_LIVE)
  const tl = thinTtl(L);
  if (p.ttl && p.ttl > 0 && ZONE_TTL.has(spec.cat) && tl !== 1) {
    p.ttl *= tl;
    k /= tl;
  }
  // 보정: 무기마다 잰 값 (혼자 든 판 딜이 전과 같게, fix-thin-k.ts), 없으면 이론 값
  if (THIN.comp && comp) e.dmg *= (measured(spec.id, L) ?? k) * at(THIN.boost, L);
}
