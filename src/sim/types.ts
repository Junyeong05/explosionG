import type { TapMode } from '../data/tap';
import type { FuseRule } from '../data/fuseRules';
import type { EnemyDef } from '../data/enemies';
import type { MetaModifiers } from './stats';
import type { SigMark } from './sig';

/**
 * 피해 출처. 장갑은 "직접(탭)"이 아닌 피해를 절반만 받는다.
 * 새 증강이 새 피해 종류를 만들면 여기에 추가한다.
 */
export type DamageSource =
  | 'tap'
  | 'chain'
  /** 쌓이는 바닥: 무너지는 블록의 폭발. 블록에게는 즉사 */
  | 'pile'
  /** 실험 규칙에서 생긴 피해 (불·씨앗·불덩이·메아리 등). 연쇄 폭발과 같은 간접 피해 */
  | 'exp'
  | 'fission'
  | 'ember'
  | 'shard'
  | 'lightning'
  | 'mine';

export function isDirect(source: DamageSource): boolean {
  return source === 'tap';
}

export interface Enemy {
  id: number;
  def: EnemyDef;
  x: number;
  y: number;
  hp: number;
  maxHp: number;
  shield: number;
  radius: number;
  speed: number;
  dead: boolean;
  /** 보스 패턴 진행도 (증식체: 지나간 소환 임계 개수) */
  phase: number;
  /** 마지막으로 맞은 sim 시각 (렌더러 피격 깜빡임용) */
  lastHitAt: number;
  isFinalBoss: boolean;
  /** 묶여 움직이는 무리. null 이면 혼자 움직임 (돌격형·분열체·보스·직접 배치) */
  pack: Pack | null;
  /** 불씨 칠하기: 불씨가 붙었나 (죽을 때 폭발형처럼 터짐) */
  spark: boolean;
  /** 쌓이는 바닥: 쌓인 블록이면 칸 번호 (-1 = 아님), 떨어져 내려갈 목표 y */
  pileCol: number;
  pileY: number;
  /** 짝 폭발형: 짝 (없으면 null) 과 짝 색 번호 (-1 = 짝 없음) */
  partner: Enemy | null;
  pairColor: number;
  /** 무리 중심에서의 위치 */
  packOx: number;
  packOy: number;
  /** 이동 방향 (단위 벡터). 기본은 아래 (0, 1), 가운데 지키기에서는 중심 쪽 */
  dx: number;
  dy: number;
  /** 밀어내기·끌어당김으로 받은 속도 (px/s, 점점 줄어듦) */
  kx: number;
  ky: number;
  /** 실험 규칙 상태 (exp.ts). 얼음·불 남은 시간, 색, 부푼 횟수, 화면에 들어온 시각, 황금 */
  frozen: number;
  /** 블랙홀·토네이도·UFO·거품에 붙잡혀 멈춘 시간 (얼림과 달리 받는 피해는 그대로) */
  held: number;
  /** 도파민 모드 떼가 붙어 약해진 남은 시간: 느려지고 받는 피해가 커진다 (BALANCE.chaos.infest*) */
  infest: number;
  /** 주문 변이: 남은 시간 동안 아주 느리고 받는 피해가 크다 (BALANCE.chaos.poly*) */
  poly: number;
  /** 주문 매혹: 남은 시간 동안 우리 편. 위로 거슬러 올라가며 부딪친 적을 친다. 끝나면 사라진다 */
  charm: number;
  /** 제어 저항 (합성 v4): 묶임·얼림·매혹·밀려남이 이어진 시간, 다 차면 ccImmune 동안 안 묶인다 */
  cc: number;
  ccImmune: number;
  /** 합성 판에서 위로 밀려 올라간 거리 (BALANCE.chaos.liftCap 까지, 초당 liftDecay 씩 빠짐) */
  lift: number;
  burn: number;
  color: number;
  inflate: number;
  bornAt: number;
  golden: boolean;
  /** 벽 (RunConfig.wall): 벽에 붙어 치는 중 · 다음 한 방까지 */
  atWall: boolean;
  wallT: number;
  /** 개선 sig: 무기 맛이 남긴 상태 (sim/sig.ts, 없으면 아직 아무 맛도 안 받음) */
  sig?: SigMark;
}

/** 무리: 구성원이 가장 느린 구성원 속도에 맞춰 대열을 유지하며 내려온다 (World.moveEnemies) */
export interface Pack {
  id: number;
  x: number;
  y: number;
  speed: number;
  /** 살아 있는 구성원 수 (0 이 되면 정리) */
  members: number;
  /** 이동 방향 (단위 벡터, 기본 아래) */
  dx: number;
  dy: number;
}

export interface Explosion {
  id: number;
  x: number;
  y: number;
  radius: number;
  damage: number;
  chainId: number;
  source: DamageSource;
  /** 남은 지연 (초). 0 이하가 되는 스텝에 터진다 */
  delay: number;
  crit: boolean;
  /** 가장자리 피해 배율 (1 = 균일) */
  edgeMul: number;
  /** 연쇄 단계 (0 = 탭·지뢰·번개) */
  depth: number;
  /** 실험 규칙 꼬리표: 모양(가로 띠)·색·밀어내기·얼리기 등 (exp.ts 가 읽음) */
  tag?: ExplosionTag;
}

export interface ExplosionTag {
  /** 가로 베기: 화면 전체 가로 띠 (radius = 띠 반높이) */
  row?: boolean;
  /** 색 맞추기: 이 폭발의 색 */
  color?: number;
  /** 밀어내기: 밀어내는 세기 (px/s) */
  knock?: number;
  /** 얼리고 깨기: 피해 없이 얼린다 */
  freeze?: boolean;
  /** 번지는 불: 맞은 적에 불이 붙는다 */
  ignite?: boolean;
  /** 메아리: 이미 메아리인 폭발 (다시 메아리 안 만듦) */
  echo?: boolean;
}

/**
 * 연쇄 하나 = 탭 한 번(또는 지뢰·번개 한 번)에서 시작된 폭발의 묶음.
 * refs: 아직 안 터진 폭발 + 살아 있는 잔불 지대 수. 0 이 되면 연쇄 종료.
 */
export interface Chain {
  id: number;
  kills: number;
  refs: number;
  /** 이 묶음에서 터진 연쇄 폭발 수. 0 이면 탭(또는 지뢰·번개)이 직접 잡은 것뿐 */
  links: number;
  /** 이 묶음에서 연쇄가 몇 단계까지 갈 수 있나 (0 = 연쇄 없음) */
  maxDepth: number;
  /** 실험 규칙: 탭에서 연쇄 전체로 따라가는 꼬리표 (색·밀어내기) */
  tag?: ExplosionTag;
}

/** 잔불 같은 지속 피해 지대 */
export interface Zone {
  id: number;
  x: number;
  y: number;
  radius: number;
  dps: number;
  ttl: number;
  maxTtl: number;
  tick: number;
  chainId: number;
  source: DamageSource;
  depth: number;
}

/** 유폭 지뢰 */
export interface Mine {
  id: number;
  x: number;
  y: number;
  radius: number;
  damage: number;
  armIn: number;
  ttl: number;
  /** 지뢰 심기 규칙: 터질 때 연쇄 단계 (없으면 기본) */
  depth?: number;
}

/**
 * sim 에 들어가는 입력은 전부 Command 로 통일한다.
 * (스텝 번호, Command) 를 기록하면 그대로 리플레이가 된다.
 */
export type Command =
  | { t: 'press'; x: number; y: number }
  | { t: 'move'; x: number; y: number }
  | { t: 'release'; x: number; y: number }
  | { t: 'choose'; index: number }
  /** 배선 테스트: 잇기 카드로 A → B 를 잇는다 */
  | { t: 'wire'; a: string; b: string; trig?: 'fire' | 'hit' | 'mark' }
  | { t: 'reroll' };

export type RunMode = 'chapter' | 'endless';
export type RunResult = 'victory' | 'defeat' | 'quit';
export type OfferKind = 'level' | 'boss' | 'start' | 'starter';
export type Phase = 'playing' | 'choosing' | 'ended';

/**
 * 실험 규칙 (플레이테스트용, 타이틀에서 켜고 끔). 기본은 전부 꺼짐.
 *   overcharge: 과충전 — 이제 기본 규칙이라 이 값은 무시됨 (옛 세이브 호환용)
 *   combo:      연쇄 잇기 — 처치가 끊기지 않으면 콤보 배율이 쌓인다
 *   brink:      벼랑 끝 — 방어선 가까이서 잡을수록 게이지를 돌려받는다 (봇 시험 탈락, 타이틀엔 안 보임)
 *   paint:      불씨 칠하기 — 과충전 중 누른 채 끌면 닿은 적에 불씨, 불씨 붙은 적은 죽을 때 폭발형처럼 터짐 (과충전 포함)
 *   pairs:      짝 폭발형 — 서로 다른 무리의 폭발형 둘이 짝, 하나가 터지면 짝도 그 자리에서 터짐
 *   pile:       쌓이는 바닥 — 넘어온 적이 바닥에 블록으로 쌓이고(LIFE 없음), 꼭대기까지 차면 끝.
 *               100% 이상으로 쏜 폭발에 블록이 죽으면 붙은 블록이 줄줄이 무너진다
 */
export const RULE_IDS = [
  'overcharge', 'combo', 'brink', 'paint', 'pairs', 'pile',
  // 11-07 실험 묶음 (설명은 data/experiments.ts)
  'freeze', 'burn', 'scorch', 'knockback', 'magnet', 'beat', 'colors', 'core', 'launcher', 'mines',
  'seeds', 'row', 'bouncer', 'ripen', 'sweet', 'stopTime', 'inflate', 'fog', 'echo', 'wind', 'golden',
  // 도파민 모드: 다 쏟아붓기 (data/chaos.ts)
  'chaos',
] as const;
export type RuleId = (typeof RULE_IDS)[number];
export type RunRules = Partial<Record<RuleId, boolean>>;

export interface RunConfig {
  seed: number;
  mode: RunMode;
  chapterId: string;
  /** 영구 강화에서 오는 보정. 일일 도전은 NO_META */
  meta: MetaModifiers;
  daily?: boolean;
  /** false 면 이벤트를 쌓지 않는다 (헤드리스 자동 플레이용, 성능) */
  recordEvents?: boolean;
  /** true 면 웨이브·스폰·보스를 끈다 (테스트·연출 샌드박스용) */
  sandbox?: boolean;
  /** 실험 규칙 */
  rules?: RunRules;
  /** 합성 시험판 (도파민 모드): 다른 갈래 무기 여섯을 3레벨로 들고 시작, 레벨 업마다 합성 카드 둘 */
  fusionLab?: boolean;
  /** 합성 문 샘플 (도파민 모드, src/data/fuseRules.ts). 없으면 지금 규칙 */
  fuseRule?: FuseRule;
  /** 배선 테스트 (A1, data/wire.ts): 합성 카드 대신 잇기 카드. A 가 내보내는 순간 B 가 그 자리에서 열린다 */
  wire?: boolean;
  /**
   * 배선 규칙 (12-09 유저: "맞히면 저거 나가는 구조가 맘에 안 든다" → 있는 규칙 쓰기).
   * relay (기본) = A 가 내보내는 순간 B 가 그 자리에서 열림. mark = A 가 맞힌 적에 표시, B 는 따로 쏘며 그 표시를 노리고,
   * 표시된 적을 B 가 맞히면 ×2 + 그 적이 터짐 (터진 폭발은 B 몫이라 옆 표시 적도 터지고, B 가 남긴 표시는 C 가 거둠). data/wire.ts WIRE_MARK
   */
  wireRule?: 'relay' | 'mark';
  /** 탭 시안 (data/tap.ts): 모든 판에 탭 하나. pop 톡톡 · gather 모아서 한 방 · rally 집중. 없으면 지금 (손공격 무기가 있어야 탭이 됨) */
  tap?: TapMode;
  /**
   * 실험 (11-26 유저: "무기 수 제한이 없으니 언제 합칠지 판단할 거리가 없다"): 받침 자리 = 공격 무기 몸 수 상한.
   * 꽉 차면 새 무기 카드가 안 나오고 합성 카드가 확정, 합치면 자리 하나가 빈다. 합친 몸은 무기 넷까지. 규칙은 '지금 규칙' 위에
   */
  weaponSlots?: number;
  /** 무기 다듬기 전 모습 (미리보기 전/후 비교용): 미사일 일자 · 연사 같은 각도 · 포격 동시 · 합성 상태 다리 없음 */
  fxOld?: boolean;
  /** 무기 빠르기 낮추기 전 (data/fx-pace.ts, 미리보기 전/지금 비교용) */
  paceOld?: boolean;
  /**
   * 12-01 개선 라운드: 이 꼬리표의 고치기 전 모습으로 (미리보기 전/지금 · 봇 비교용). World.isOld(꼬리표).
   * 꼬리표는 개선마다 하나 (docs/design/devlog.md 에 적는다). RunConfig 필드를 더하지 않고 여기에 꼬리표만 늘린다
   */
  olds?: readonly string[];
  /** 총알 빠르기 낮추기 전 (data/fx-shots.ts, 미리보기 전/지금 비교용) */
  shotOld?: boolean;
  /** 12-01 벽: 목숨 대신 벽 체력, 닿은 적은 벽에 붙어 친다 · 방벽 갈래와 벽 강화가 뜬다 (data/wall.ts) */
  wall?: boolean;
  /** 자리 실험: 보스(5웨이브)마다 늘어나는 자리 수 */
  slotsPerBoss?: number;
  /**
   * 12-05 실험 (유저: "합성 없이 무기만 여러 개 골라도 초반부터 밸류가 높다, 무기 갯수 제한?"): 지금 규칙 그대로 공격 무기 몸 수 상한.
   * 꽉 차면 새 무기 카드 대신 레벨 업 · 합성 카드 (합치면 하나 빔). weaponSlots 와 달리 합성 규칙 · 한 몸 크기는 그대로. 보스마다 armCapPerBoss 씩 늘어남
   */
  armCap?: number;
  armCapPerBoss?: number;
  /**
   * 12-06 실험 (유저: "무기 하나가 만드는 투사체가 판에 너무 많아 맵을 뒤엎는다", tools/meeting/clutter-count.ts): 무기 (합친 몸은 몸 하나) 마다
   * 판에 동시에 떠 있는 물체 상한. 넘치는 것은 안 만들고 그 몫을 다음에 나오는 물체 하나에 실어 세게 · 크게 (Chaos.add, Actor.capK)
   */
  actorCap?: number;
  /**
   * 판의 주인공 실험 (12-04 유저: "합성 하나가 다 잡아먹고 나머지는 묵살되지 않을까", tools/meeting/protagonist.ts).
   * 자리 실험(weaponSlots) 위에서만: heroBody = 합친 몸 하나에 무기 몇까지 (SLOT_BODY 대신),
   * heroSpread = 레벨 업 · 몸에 더하는 합성 카드를 최근 피해 몫이 작은 몸에 더 (큰 몸은 덜)
   */
  heroBody?: number;
  heroSpread?: boolean;
  /** 반응 도감에서 이미 본 반응 이름 (처음 보는 반응 가중 · 셋째 자리 여는 수) */
  reactsSeen?: readonly string[];
}

export interface Offer {
  kind: OfferKind;
  choices: string[];
}

export interface RunSummary {
  seed: number;
  mode: RunMode;
  daily: boolean;
  chapterId: string;
  result: RunResult;
  wave: number;
  kills: number;
  maxChain: number;
  /** 폭발을 만든 탭 수 (헛탭 제외). 옛 기록에는 없음 */
  taps?: number;
  /** 연쇄 환급 횟수. 옛 기록에는 없음 */
  refunds?: number;
  /** 판 끝 피해 배율. 옛 기록에는 없음 */
  damageMult?: number;
  /** 켠 실험 규칙. 옛 기록에는 없음 */
  rules?: RuleId[];
  /** 과충전 폭주 횟수 */
  overloads?: number;
  /** 판 최고 콤보 (연쇄 잇기) */
  maxCombo?: number;
  /** 벼랑 끝 처치 수 */
  brinkKills?: number;
  /** 불씨 붙은 적이 터진 횟수 */
  sparkBlasts?: number;
  /** 짝 폭발이 일어난 횟수 */
  pairBlasts?: number;
  /** 쌓이는 바닥: 쌓인 블록 수와 무너뜨린 블록 수, 판 최고 더미 높이(칸) */
  pileLanded?: number;
  pileCleared?: number;
  pileMaxRows?: number;
  level: number;
  durationSec: number;
  /** 고른 증강 id (순서대로) */
  picks: string[];
  /** 도파민 모드 갈래 합성: 'A 무기>B 무기' (B 를 A 안에), 합성 시험판이었나 */
  fusions?: string[];
  fusionLab?: boolean;
  /** 합성 문 샘플 (도파민 모드) */
  fuseRule?: FuseRule;
  /** 이번 판 합성으로 본 반응 이름 (반응 도감) */
  reacts?: string[];
  /** 도파민 모드 무기별 피해 (합친 무기는 한 몸으로, 많은 순): 이름 · 아이콘들 · 피해 */
  weaponDamage?: { name: string; icons: string; dmg: number }[];
  partsEarned: number;
  /** 연쇄 길이 분포: 1, 2-4, 5-9, 10-19, 20-49, 50+ */
  chainHistogram: number[];
}

export const CHAIN_BUCKETS = [1, 2, 5, 10, 20, 50] as const;
export const CHAIN_BUCKET_LABELS = ['1', '2-4', '5-9', '10-19', '20-49', '50+'] as const;

export function chainBucket(kills: number): number {
  let idx = 0;
  for (let i = 0; i < CHAIN_BUCKETS.length; i++) if (kills >= CHAIN_BUCKETS[i]) idx = i;
  return idx;
}
