/**
 * 개선 punch (12-02 유저: "해 보면서 느낀 건 타격감이 좀 덜하다", "아이디어는 막 도파민 이런 거였는데 루즈하다").
 * 그림 · 소리 · 진동 · 화면 시간만 바꾼다 (판 규칙 · 피해 · 난수 그대로). 고치기 전 모습은 RunConfig.olds 'punch'.
 * 어디서: 순간 고르기 src/feedback/Punch.ts · 그림 Renderer 끝 "개선 punch" 블록 · 소리 Sfx 끝 · 진동 Haptics 끝 · 멈칫 App.frame / 미리보기 runtime
 *
 *  1. 맞은 적: 짧게 찌그러지고 맞은 쪽 반대로 몇 px 밀려 보인다 (그림만, 적 자리는 그대로)
 *  2. 죽는 적: 적 색 조각이 튀고 (크기 · 넘친 피해만큼 많이 · 멀리) 몸이 한 번 부풀며 사라진다 (예전 가는 불똥 여섯 대신)
 *  3. 화면 멈칫 (히트스톱): 한꺼번에 여럿 · 연쇄가 길어질 때 · 큰 적 · 보스 맞을 때 · 보스 처치. 간격 상한
 *  4. 화면 흔들림: 위 순간에 세기 비례, 상한 (어지럽지 않게)
 *  5. 연쇄 되살리기: 한 공격(연쇄)이 셋 이상 잡으면 그 자리에 "연쇄 ×N" 이 커지며 뜨고 (N 이 클수록 크고 연쇄 색), 처치 고리가 단계마다 커진다
 *  6. 소리: 처치 쿵 · 연쇄마다 한 칸씩 오르는 음 · 큰 순간 낮은 붐 · 맞음 톡 (겹치면 건너뜀 + 눌러 주기). 진동은 큰 순간만
 */
export const PUNCH = {
  /** 1. 맞은 적: 길이(초) · 같은 적 다시 반응까지(초) · 밀림 px (기본 + 그 프레임에 깎인 체력 몫 × k, 최대) · 찌그러짐 (보스는 boss 배) */
  hit: { sec: 0.1, gap: 0.09, knock: 1.6, knockK: 9, knockMax: 6, squash: 0.2, boss: 0.45 },
  /** 2. 죽는 적 조각: 개수 (기본 + 반지름 × perR, 넘친 피해 배 over 만큼 × (1 + overMul · min(overCap, over))), 빠르기 px/초, 수명, 크기, 중력 · 끌림, 상한 */
  bits: { base: 3, perR: 0.4, overMul: 0.45, overCap: 2, boss: 26, speed: [70, 190], life: [0.3, 0.55], size: [2.8, 4.6], gravity: 380, drag: 3.2, max: 420, perFrame: 90 },
  /** 2. 몸이 부풀며 사라짐: 길이 · 커짐 · 처음 밝게 (적 색과 흰색 섞기, 네온 아님: 단단한 색 + 어두운 테두리) */
  pop: { sec: 0.13, grow: 0.55, light: 0.35, max: 20 },
  /**
   * 3. 멈칫 (초): 한꺼번에 여럿 = window 초 안 처치 multi 마리 이상 (min + perKill × 넘은 수, 최대 max) · 연쇄 이정표 · 큰 적 (반지름 bigR+) ·
   * 크게 넘친 처치 (넘친 피해가 체력의 over 배+) · 보스 맞음 (그 0.5초 피해가 체력의 bossFrac+) · 보스 처치.
   * 잦으면 거슬려서: 멈칫 끝나고 gap 초는 다시 안 멈추고, 멈춘 시간은 길게 봐 share 몫까지 (burst 초까지 몰아 쓸 수 있음). 보스 처치는 늘
   */
  stop: { window: 0.12, multi: 3, min: 0.03, perKill: 0.006, max: 0.06, chain: 0.045, chainMax: 0.06, big: 0.03, bigR: 13, over: 1.5, overSec: 0.025, boss: 0.035, bossFrac: 0.035, bossGap: 0.8, bossKill: 0.13, gap: 0.35, share: 0.04, burst: 0.09 },
  /** 연쇄 이정표 (한 연쇄의 처치 수가 이걸 넘을 때 멈칫 · 흔들림 · 큰 고리) */
  milestones: [6, 10, 15, 20, 30, 40, 50, 65, 80, 100],
  /** 4. 흔들림 (트라우마 0~1, 화면 px = 트라우마² × 7): 한꺼번에 여럿 · 연쇄 이정표 · 큰 적 · 보스 맞음 · 큰 터짐 (반경 bigBlast+, 반경 100 당 blastK). 이 몫까지만 쌓고 (cap), 더하는 양은 길게 봐 1초에 perSec (몰아서 두 배) 까지 */
  shake: { multi: 0.4, perKill: 0.02, chain: 0.44, perStep: 0.012, big: 0.3, boss: 0.38, bigBlast: 90, blastK: 0.32, cap: 0.5, perSec: 0.5 },
  /** 5. 연쇄 표시: 처치 min 부터. 글 크기 = base + perKill × (N − min), 최대 maxPx. 수명 (마지막으로 커진 뒤) · 커졌다 돌아오는 시간 · 동시에 최대 · 같은 연쇄로 이어 보는 시간 · 떠오름 px · 처치 자리 위로 px (피해 숫자 위) · 이보다 위로는 안 감 (위 HUD · 무기 칩과 안 겹치게) */
  chain: { min: 3, base: 12, perKill: 0.75, maxPx: 25, life: 0.8, popSec: 0.14, popScale: 0.55, max: 5, link: 0.4, rise: 12, above: 34, top: 104 },
  /** 5. 처치 고리: 반지름 = r0 + perKill × min(N, cap), 굵기 w0 + perKillW × N (최대 wMax), 수명. 한 스텝 최대 perStep 개 */
  ring: { r0: 10, perKill: 2.2, cap: 24, w0: 1.8, perKillW: 0.1, wMax: 4, life: 0.3, perStep: 6 },
  /** 6. 소리 간격 (초): 처치 쿵 · 연쇄 음 · 붐 · 맞음 톡 */
  sfx: { thumpGap: 0.045, pluckGap: 0.05, boomGap: 0.12, tickGap: 0.1 },
  /** 6. 진동: 멈칫 순간만. 작은 순간 (heavy 1) small ms · smallGap 초에 한 번, 큰 순간 (2: 여섯+ 한꺼번에 · 연쇄 15+) big ms · gap 초 (보스 처치는 예전 그대로) */
  haptic: { small: 8, smallGap: 0.6, big: 20, gap: 0.35 },
} as const;

/** 이 판에 타격감 개선을 켜나 (다듬기 전 미리보기 · 고치기 전 모습이면 끔) */
export function punchOnFor(w: { config: { fxOld?: boolean }; isOld(tag: string): boolean } | null | undefined): boolean {
  return !!w && !w.config.fxOld && !w.isOld('punch');
}
