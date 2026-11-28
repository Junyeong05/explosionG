/**
 * 무기 다듬기 2차 · 범위 공격 (11-28 유저: "개별 무기들 퀄리티를 좀 신경 써 줬으면. 이런 식으로 기본 무기들 기본 퀄리티 향상을 해 놓자").
 * 음파 · 지진 · 함정 · 장판 · 끌어모으기 · 손(충격 · 베기) · 작은 피해 숫자. 무기 하나가 아니라 모양(kind) 전체 규칙.
 * RunConfig.fxOld 면 전 모습 (미리보기 polish2-area 왼쪽).
 */

/** 'ring' 물체의 모양 (a.n). 0 = 예전 그대로 그냥 고리 */
export const RING = { plain: 0, wave: 1, quake: 2, shell: 3, shock: 4, slash: 5 } as const;

/**
 * 음파 (pulse): 고리가 0 → 사거리까지 grow 초에 퍼지고, 고리가 닿는 순간 맞는다 (전: 고리가 닿기 전에 다 맞음).
 * 맞히는 고리 뒤로 메아리 고리 둘이 echo 초씩 늦게 따라온다 (3겹). 다 퍼진 뒤 tail 초에 사라진다
 */
export const WAVE = { grow: 0.25, echo: 0.075, tail: 0.24 } as const;
/** 음파 고리가 t 초에 사거리의 몇 배까지 퍼졌나 (0~1, 처음 빠르고 점점 느리게). 맞는 시각 · 그림이 같이 쓴다 */
export function waveFront(t: number): number {
  const u = Math.min(1, Math.max(0, t / WAVE.grow));
  return 1 - (1 - u) * (1 - u);
}

/**
 * 지진 (quake): 방어선에서 위로 땅이 갈라지며 grow 초에 사거리 끝까지 올라가고, 울린 순간 사거리 안에 있던 적이 갈라짐이 닿을 때 맞는다 (전: 화면 전부 한꺼번에 · 얇은 호).
 * 갈래 cracks 줄 · 지나간 적 발밑이 들썩인다 (heave 초). 다 올라간 뒤 tail 초에 식는다
 */
export const QUAKE = { grow: 0.42, tail: 0.55, cracks: 7, heave: 0.28 } as const;
/** 지진 갈라짐이 t 초에 사거리의 몇 배까지 올라갔나 (0~1) */
export function quakeFront(t: number): number {
  const u = Math.min(1, Math.max(0, t / QUAKE.grow));
  return 1 - (1 - u) * (1 - u) * (1 - u);
}

/**
 * 함정 (trap): 한꺼번에 한 덩어리로 말고 gap 초씩 늦게, 던지는 방향 ±spread(라디안, 25°)로 휘어 날아가고 높이도 hMin~hMax.
 * 착지하면 bounce 초 통 튄다. 깔리는 자리는 다른 함정과 space px 넘게 (tries 번 찾아봄).
 * 밟히면 바로 말고 fuse 초 깜박인 뒤 터진다 (밟은 적은 그동안 묶인다)
 */
export const TRAP = { gap: 0.08, spread: 0.44, hMin: 28, hMax: 66, bounce: 0.24, space: 30, tries: 7, fuse: 0.18 } as const;

/**
 * 장판 (zoneAt): 그 자리에 바로 생기지 않고 탑에서 포물선 탄이 날아가 (speed px/s, minFly~maxFly 초) 떨어진 자리에서 spread 초에 퍼진다.
 * 탄이 도는 동안 적이 걸어 내려올 만큼 lead 배 앞을 노린다. 장판 색은 무기 데이터 색 (없으면 갈래 색)
 */
export const ZONE = { speed: 520, minFly: 0.2, maxFly: 0.42, spread: 0.3, lead: 0.8, arc: 0.22 } as const;

/**
 * 손 (tapBoom · tapSlash): 맞은 적이 stop 초 멈칫 (히트스톱) → 날리는 손은 멈칫한 뒤 날아간다. 흔들림 = shakeK × 피해 (상한 shakeMax).
 * 충격 고리 둘이 gap 초 차로 퍼지고 ring 초에 사라진다. 베기는 칼선이 sweep 초에 화면을 가로질러 쓸고 slash 초에 사라진다
 */
export const TAPFX = { stop: 0.08, shakeK: 0.05, shakeMin: 0.08, shakeMax: 0.4, ring: 0.42, gap: 0.08, slash: 0.32, sweep: 0.09 } as const;

/** 끌어모으기 (pullAt) 그리기: 끌려가는 적 꼬리 길이 (px) · 안쪽으로 빨려 드는 알갱이 수 */
export const PULL = { tail: 16, motes: 10 } as const;

/**
 * 작은 피해 숫자 (11-28 점검: "장판 · 줄기 · 떼가 1 · 2 · 4 를 계속"): 한 방이 탭 한 번 피해의 small 배보다 작으면
 * 같은 무기 · 거의 같은 자리(dist px)에서 window 초 동안 난 것을 모아 숫자 하나로 띄운다
 */
export const NUMS = { small: 1, window: 0.7, dist: 36 } as const;
