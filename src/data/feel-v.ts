/**
 * 체감 (V): 세진 게 눈에 보이게 — 수치 (docs/design/feel-meeting.md "종합 (결정)" V).
 * 모두 그림 · 흐름만 (판정 크기 · 피해는 그대로). 전 모습(RunConfig.fxOld)이면 쓰지 않는다.
 */
export const FEEL_V = {
  /** 레벨 = 크기: 점 같은 물체 · 소환수 · 던진 것 · 회전체 그림, 예광탄 굵기, 고리 굵기 ×(1 + lvSize·(L−1)). 합친 몸은 등급 */
  lvSize: 0.1,
  /** 맞은 적 번쩍: 적 색과 무기 색(light 만큼 옅게)을 반반 (무기를 모르면 흰빛과 반반), 한 번 len 초, 같은 적은 gap 초에 한 번까지 */
  flash: { len: 0.06, gap: 0.15, mix: 0.5, light: 0.4 },
  /** 받침 레벨 고리: 반지름 · 굵기 · 칸 사이 틈(라디안) · Lv5 바깥 고리 간격 (합친 몸은 공명 게이지 바깥으로 bodyOuter 더) */
  ring: { r: 14.5, w: 2.5, gap: 0.42, outer: 4, bodyOuter: 4.5 },
  /** 피해 숫자 크기 = base + perDouble·log2(한 방 ÷ 무기 기본 한 방), min~max px. 큰 숫자(min 보다 큰 것)는 동시에 big 개까지 */
  num: { base: 11, perDouble: 3, min: 11, max: 22, big: 6 },
  /** 레벨 업 글: 받침 없는 손공격은 탭 안내(y 600) 위, 받침 줄 가운데(방어선 + 16)에 받침이 있는 것처럼 (글은 그 위 방어선 위로) */
  handMountY: 560 + 16,
} as const;
