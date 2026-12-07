/**
 * 개선 ranks (12-07): 적 계급 — 웨이브가 오를수록 윗급 적이 나온다.
 * 12-07 유저: "초반부터 유닛들이 다 섞여서 몰려온다. wave 가 progress 됨에 따라 더 상위 유닛들 좀 나오게, 무작정 섞어서 나오게 하지 말고."
 *
 * 전: 웨이브마다 종류가 하나씩 풀리긴 하지만 (엔드리스 명단), 무리 안 한 마리 한 마리를 따로 뽑아서 무리마다 다 섞여 있었다.
 * 지금:
 *   1. 무리는 한 종류 (대장 종류 하나를 뽑아 무리 전체가 그 종류). 폭발형만 연쇄 재료라 무리에 가끔 한두 마리 낀다 (`bombMix`).
 *   2. 계급: 일반 → 돌격 → 장갑 → 보호막 → 분열. 나오는 웨이브 (`ranks[].from`) 부터 무리로 뽑히고,
 *      나온 뒤로 몫이 늘고 (`grow`), 일반은 웨이브가 오를수록 줄어 (`normalFade`) 뒤로 갈수록 윗급 무리가 많아진다.
 *   3. 윗급 무리는 마릿수를 한 마리 값 (`cost`) 으로 나눠 적게 (돌격 2.2 · 장갑 1.6 · 보호막 1.4 · 분열 1.6), 큰 파도 줄도 그만큼 듬성듬성.
 *   4. 처음 나오는 웨이브는 그 적이 주인공: 웨이브 바뀔 때 큰 파도가 그 적으로 오고, 그 웨이브 무리 몫도 크다 (`debut`).
 *   5. 판 어려움 맞춤 `hp` (아래).
 * 봇 엔드리스 64판 같은 씨앗 (tools/meeting/arm-count.ts, OLDS=ranks 와 비교): 끝 웨이브 17.9 → 18.9 (차 +1.0 ± 1.2, 판 5.2 → 5.5분).
 *   hp 없이는 −3 ~ −4 웨이브 (돌격 무리가 웨이브 6 에 새고, 장갑 · 보호막만 모인 무리는 연쇄가 덜 번짐), hp 0.8 은 −1.2 ± 1.8 (32판).
 *   웨이브별 종류는 tools/meeting/wave-kinds.ts.
 * 고치기 전 모습은 꼬리표 'ranks' (RunConfig.olds, 미리보기 olds: ['ranks'], 봇 OLDS=ranks).
 */
import type { EnemyKind } from './enemies';

export interface RankDef {
  kind: EnemyKind;
  /** 이 웨이브부터 */
  from: number;
  /** 나온 웨이브 바로 다음의 무리 몫 (일반 = 10 기준) */
  w: number;
  /** 한 마리 값 (일반 = 1): 무리 마릿수 ÷ 이 값. 윗급 무리는 그만큼 적게 와서 판 어려움은 거의 그대로 */
  cost: number;
}

export const RANKS = {
  ranks: [
    { kind: 'rusher', from: 6, w: 4, cost: 2.2 },
    { kind: 'armored', from: 9, w: 4, cost: 1.6 },
    { kind: 'shielded', from: 12, w: 4, cost: 1.4 },
    { kind: 'splitter', from: 15, w: 4, cost: 1.6 },
  ] as RankDef[],
  /** 일반 몫: 10 × max(normalMin, 1 − normalFade × (웨이브 − 1)) */
  normalFade: 0.05,
  normalMin: 0.35,
  /** 나온 뒤 한 웨이브마다 몫 × (1 + grow × 지난 웨이브), growMax 까지 */
  grow: 0.08,
  growMax: 1.5,
  /** 처음 나온 웨이브의 몫 배율 */
  debut: 1.8,
  /** 폭발형: 이 웨이브부터, 무리 한 마리마다 이 확률로 폭발형 */
  bombFrom: 3,
  bombMix: 0.18,
  /** 판 어려움 맞춤: 한 종류 무리는 연쇄가 덜 번져 (장갑 · 보호막 무리) 봇 판이 일찍 끝나서, 보스 아닌 적 체력 × hp */
  hp: 0.72,
};

/** 이 웨이브에서 무리 대장 종류별 몫 */
export function rankWeights(wave: number): { kind: EnemyKind; w: number }[] {
  const R = RANKS;
  const out: { kind: EnemyKind; w: number }[] = [{ kind: 'normal', w: 10 * Math.max(R.normalMin, 1 - R.normalFade * (wave - 1)) }];
  for (const r of R.ranks) {
    const k = wave - r.from;
    if (k < 0) continue;
    out.push({ kind: r.kind, w: r.w * (k === 0 ? R.debut : Math.min(R.growMax, 1 + R.grow * k)) });
  }
  return out;
}

/** 이 웨이브에 처음 나오는 계급 (없으면 null) */
export function rankDebut(wave: number): EnemyKind | null {
  return RANKS.ranks.find((r) => r.from === wave)?.kind ?? null;
}

/** 무리 대장 종류의 한 마리 값 (일반 · 없는 종류 = 1) */
export function rankCost(kind: string): number {
  return RANKS.ranks.find((r) => r.kind === kind)?.cost ?? 1;
}
