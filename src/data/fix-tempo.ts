/**
 * 개선 tempo (12-02 3라운드): 판이 루즈하지 않게.
 * 12-02 유저: "게임이 좀 루즈해지는 느낌. 아이디어는 도파민이었는데 무대 전장 자체가 좀 루즈해서" · "타격감이 덜하다" · "무기가 많다는 게 과해서 뭐가 뭔지 모르겠다".
 *
 * 봇으로 잰 원인 (tools/meeting/pacing.ts, 엔드리스 씨앗 여섯):
 *   1. 등장 자리: 무리가 화면 위 바깥 (y −20 − 퍼짐, −68 ~ −186) 에서 걸어 들어온다. 후반 "화면 적 150" 의 60~70% 가 화면 밖에 줄 서 있다.
 *   2. 빠르기: 일반 18 px/s (30 × 0.6) → 위에서 선까지 31초. 무기 사거리가 화면 위쪽까지 닿아 적은 y 60~160 에서 죽고, 화면 아래 3/4 는 비어 있다.
 *   3. 무리 박자: 첫 무리 7마리 / 2.9초 = 초당 2.4 마리가 처치 상한 (첫 1분 처치 1.7~2.6/초). 무리가 덩어리로 와서 한 번에 쓸리고 다음 무리까지 빈다 (처치 0 인 초 43~64%).
 *   4. 웨이브 박자: 웨이브는 체력 · 무리 수치만 조금씩 올린다. 몰아침 · 쉼이 없다.
 *   5. 후반: 무리 간격 0.59초 × 18마리 = 초당 30마리를 내지만 상한 240 에 막혀 화면 밖에 쌓인다.
 *
 * 고친 것 (도파민 모드 판만. 미리보기 sandbox 판 · 다른 실험 규칙은 그대로, 벽 판은 같이):
 *   - 등장: 화면 위 끝 바로 위에서 나와 entry.speed 로 쑥 들어온 뒤 (무리 가운데가 entry.y 까지) 걷는다
 *   - 걷기: 보스가 아닌 적 × tempoWalk (웨이브 1 ×0.9 → ×1.3). 처음부터 ×1.3 (+ 첫 8초는 사거리 안까지 들어오기) 이면 약한 시작 무기가 20초 만에 무너졌다 (64판 중 웨이브 1~2 에서 끝 2판)
 *   - 흐름: 무리 간격 대신 초당 마리 수 rate(w) 로 쌓아 두었다가 무리 크기만큼 모이면 낸다 (작은 무리가 자주 → 처치가 끊기지 않음)
 *   - 박자: 웨이브 (18초) 마다 큰 파도 (가로 줄 무리) → 몰아침 (×surgeMul, 그 무리는 ×surgeWalk) → 숨 돌림 (×restMul).
 *     몰아침에 적이 pushY 까지 밀려 오면 바로 숨 돌림, 들어오자마자 다 죽는 센 판은 몰아침 ×pushBoost, 화면이 거의 비면 ×fillMul
 *   - 체력: 웨이브 1 ×hpAll·hpEarly (한 마리가 금방 죽음) → 웨이브 hpEarlyUntil 부터 ×hpAll. 적이 많아진 만큼 xpFrom 웨이브부터 경험치 ×xpMul
 *   - 화면 적 상한 tempoCap: 넘으면 새 무리를 미룬다 (약한 시작에 쏟아지지 않게 · 후반 화면이 덜 빽빽)
 *   - 목숨이 깎이면 leakRest 초 새 무리를 멈춤
 * 봇 전 → 지금 (pacing.ts 씨앗 12 · meta-power.ts 64판): 첫 1분 처치/초 2.2 → 6.5, 첫 3분 처치 0 인 초 32 → 13% (가운데 25 → 9%),
 *   첫 처치 10.3 → 3.1초, 웨이브 25~30 화면 안 적 124 → 81 (살아 있는 적 217 → 86), 처치 y 93 → 136,
 *   웨이브 평균 24.6 → 24.2 · 판 7.3 → 7.1분 · 웨이브 10 전에 끝 5 → 3판, 6분 레벨 29.1 → 29.2, 선 근처 적이 있는 초 18 → 15% (그대로).
 * 해 본 것: 몰아침 무리 체력 ×1.6 (선 근처 20% 로 오르지만 판 22.0 웨이브 · 일찍 끝 6판), 목숨이 깎일 때 선 충격파 (판 길이 그대로, 갑자기 끝나는 건 안 바뀜),
 *   돌격형을 웨이브 3 부터 (폭탄 탭으로 시작한 판이 웨이브 4~5 에서 끝), 경험치 ×0.6 처음부터 (웨이브 10 전에 끝 10판) → 뺌.
 * 고치기 전 모습은 꼬리표 'tempo' (RunConfig.olds, 미리보기 olds: ['tempo'], 봇 OLDS=tempo).
 */
export const TEMPO = {
  /** 등장: 무리 가운데가 이 y 에 닿을 때까지 이 빠르기 (px/s) 로 들어온다 (걷기보다 느리면 걷기) */
  entry: { y: 110, speed: 160 },
  /**
   * 보스가 아닌 적 걷는 빠르기 배율 (BALANCE.enemy.speedMul 위에 곱) = min(walkMul, walkStart + walkPerWave × (w − 1)).
   * 첫 무기 하나로 버티는 처음 몇 웨이브는 예전 빠르기 근처 (약한 시작 무기가 20초 만에 무너지지 않게)
   */
  walkMul: 1.3,
  walkStart: 0.9,
  walkPerWave: 0.1,
  /** 흐름 (마리/초) = min(rateMax, rateBase + ratePerWave × (w − 1)) */
  rateBase: 4.6,
  ratePerWave: 0.5,
  rateMax: 13,
  /** 무리 크기 = min(sizeMax, sizeBase + sizePerWave × (w − 1)), 실제는 ±1 */
  sizeBase: 3,
  sizePerWave: 0.6,
  sizeMax: 18,
  /**
   * 웨이브 안 박자: 웨이브가 바뀌면 몰아침 (흐름 × surgeMul) 이 surgeSec 초, 그 뒤 숨 돌림 (× restMul).
   * 몰아침 중 적이 pushY 까지 내려오면 (선에서 140) 바로 숨 돌림: 버거운 판은 선 근처까지 밀렸다가 숨 돌리고, 센 판은 끝까지 몰아친다
   */
  surgeSec: 12,
  surgeMul: 1.25,
  restMul: 0.5,
  pushY: 420,
  /** 몰아침 중 가장 아래 적이 pushLow 보다 위면 (센 판: 들어오자마자 다 죽음) 흐름 × pushBoost 를 더 (화면 적 상한은 그대로) */
  pushLow: 260,
  pushBoost: 2,
  /** 몰아침 중 나온 무리는 걷기 × surgeWalk, 화면 적 상한 × surgeCap (파도가 선 가까이까지 밀려 내려오게) */
  surgeWalk: 1.35,
  surgeCap: 1.3,
  /** 화면 적이 이보다 적으면 (= min(fillMax, fillBase + fillPerWave × (w − 1))) 흐름 × fillMul (숨 돌림 중에도 화면이 비지 않게) */
  fillBase: 6,
  fillPerWave: 0.6,
  fillMax: 24,
  fillMul: 2.5,
  /** 큰 파도: 웨이브가 바뀔 때 가로 줄 무리 (count 마리 = 흐름 × countSec, 최대 countMax). 이 웨이브부터 */
  bigFrom: 2,
  bigCountSec: 2.2,
  bigCountMax: 22,
  /** 체력 배율 = hpAll × (웨이브 1 은 hpEarly, hpEarlyUntil 까지 1 로 오름) */
  hpAll: 0.62,
  hpEarly: 0.5,
  hpEarlyUntil: 9,
  /** 처치 경험치 배율 (xpFrom 웨이브부터): 적이 많아진 만큼 레벨 업 빠르기를 예전 근처로 */
  xpMul: 0.75,
  xpFrom: 5,
  /** 화면 적 (살아 있는) 상한 = min(capMax, capBase + capPerWave × (w − 1)). 넘으면 새 무리를 미룬다 (약한 시작에 쏟아지지 않게 · 후반 덜 빽빽) */
  capBase: 22,
  capPerWave: 5,
  capMax: 120,
  /** 목숨이 깎이면 이 초 동안 새 무리 없음 */
  leakRest: 2.5,
};

/** 웨이브 w 의 흐름 (마리/초, 박자 전) */
export function tempoRate(w: number): number {
  const T = TEMPO;
  return Math.min(T.rateMax, T.rateBase + T.ratePerWave * (w - 1));
}

/** 웨이브 w 의 무리 크기 기준 */
export function tempoSize(w: number): number {
  const T = TEMPO;
  return Math.min(T.sizeMax, Math.round(T.sizeBase + T.sizePerWave * (w - 1)));
}

/** 웨이브 w 의 걷기 빠르기 배율 */
export function tempoWalk(w: number): number {
  const T = TEMPO;
  return Math.min(T.walkMul, T.walkStart + T.walkPerWave * (w - 1));
}

/** 웨이브 w 의 적 체력 배율 */
export function tempoHp(w: number): number {
  const T = TEMPO;
  if (w >= T.hpEarlyUntil) return T.hpAll;
  return T.hpAll * (T.hpEarly + ((1 - T.hpEarly) * (w - 1)) / (T.hpEarlyUntil - 1));
}

/** 박자 배율: 몰아침 (센 판은 더) · 숨 돌림, 화면이 비었으면 메우기. front = 가장 아래 적 y */
export function tempoBeat(surge: boolean, alive: number, w: number, front: number): number {
  const T = TEMPO;
  const beat = surge ? T.surgeMul * (front < T.pushLow ? T.pushBoost : 1) : T.restMul;
  if (alive < Math.min(T.fillMax, T.fillBase + T.fillPerWave * (w - 1))) return Math.max(T.fillMul, beat);
  return beat;
}

/** 웨이브 w 의 화면 적 상한 */
export function tempoCap(w: number): number {
  const T = TEMPO;
  return Math.min(T.capMax, T.capBase + T.capPerWave * (w - 1));
}
