import { GROW, NORM } from '../data/fix-norm';
import { PATCH_FX, PATCH_RING, PATCH_TTL } from '../data/fx-artfx';
import { GUN, gunEff } from '../data/fix-gun';
import { lvK, sawK } from '../data/fix-saw-k';
import { tossK } from '../data/fix-toss-k';
import { TOSS_FIRE, TOSS_FX, TOSS_ONE } from '../data/fx-toss';
import { THIN_LIVE, thinCount, thinEff, thinTtl, ZONE_TTL } from '../data/fix-thin';
import { ART_PACE } from '../data/fx-artpace';
import { BALANCE } from '../data/balance';
import { AUGMENTS, FALLBACK_AUGMENTS } from '../data/augments';
import {
  ARMS, ARSENAL, DEFAULT_RANGE, FUSE_LEVEL, FUSIONS, MAX_LEVEL, PASSIVE_SLOTS, WEAPON_SLOTS, effective, fusionsOf, hasRange,
  ATTACK_CATEGORIES, CATEGORY_COLOR, type ArmCategory, type ChaosEventId, type WeaponParams, type WeaponSpec,
  TOSS_BOUNCE,
} from '../data/chaos';
import { WALL, WALL_ONLY, WALL_UP } from '../data/wall';
import { PACE } from '../data/fx-pace';
import { SHOTS, shotClass, shotSpeed } from '../data/fx-shots';
import { CARRY, LINK } from '../data/links';
import { V2 } from '../data/combineV2';
import { Fusion, TAG_BURSTB, TAG_HOP, TAG_HOPTOSS, TAG_ORBIT, TAG_RAMP, TAG_RICO } from './fusion';
import { TapRoot } from './tapRoot';
import { V3, keepOf } from '../data/combineV3';
import { CAT4, OFFER5, V5, fuseId, fuseName, kind4, parseFuse, reactName } from '../data/combineV4';
import { FUSEJ } from '../data/fix-fusej';
import { RAMP } from '../data/fix-early';
import { GATE, GRADE_MUL, gated, type FuseRule } from '../data/fuseRules';
import { WIRE, WIRE_CARD, WIRE_MARK, WIRE_PORT, fallbackEvery, wireFallback, type WireTrig } from '../data/wire';
import { HERO } from '../data/fix-hero';
import { ANGEL_ARROW, SPIRIT, type SpiritAttack } from '../data/fix-spirit';
import { MHAND } from '../data/fix-mhand';
import { DRONE, STAMP, STAMP_TRAIN, SWEEP, TRAIN, TRAIN_K, UFX0, UNIT_END, WALKER, angDiff, sweepWave, type UnitFx } from '../data/fx-units';
import { clamp, dist2 } from '../core/math';
import { BEAM, SAW, SAW_BACK, SAW_FX, SAW_SIZE, sawModeOf, SPELL, SWARM, ZAP, type BeamCharge, type BeamSweep, type Flock, type FlockMember, type SawSeek, type SpellFx } from '../data/fx-lines';
import { QUAKE, RING, TAPFX, TRAP, WAVE, ZONE, quakeFront, waveFront } from '../data/fx-area';
import { COLUMN, SKY_K, STORM, STRIKE } from '../data/fx-sky';
import { SKY, dropFire, meteorFire, rainFire, skyMove } from './sky';
import type { Shot } from './exp';
import { FeelG } from './feelG';
import { Sig } from './sig';
import type { Enemy, OfferKind } from './types';
import type { World } from './World';
import { FIXED_DT } from '../data/balance';
import { LVFIX, LVFIX_OLD_UP } from '../data/fix-lvfix';
import { AUDIT } from '../data/fix-audit';
import { FLOOR } from '../data/fix-floor';
import { TCAP } from '../data/fix-tcap';
import type { Mine } from './types';

/**
 * 도파민 모드: 카테고리 무기고 (data/chaos.ts).
 * 시작 무기 하나로 시작해서 레벨 업마다 무기를 늘리거나 올린다 (칸 제한 없음).
 * 자동 무기는 사거리 안의 적만 노린다 (자리 있는 무기는 자리에서 반경, 마법·돌진은 방어선에서 위로).
 * 피해는 연쇄 단계 1짜리 폭발·직접 피해 → 폭발형·폭약 붙은 적은 터지고, 더 깊은 연쇄는 폭탄 탭 몫.
 */

export type ActorKind =
  | 'meteor' | 'dino' | 'cow' | 'ufo' | 'plane' | 'bomb' | 'cannon' | 'shell' | 'sheep' | 'banana' | 'bananaBit'
  | 'donkey' | 'train' | 'dragon' | 'tornado' | 'slot' | 'cookie' | 'soldier' | 'fireball' | 'laser' | 'frost'
  | 'bullet' | 'beam' | 'thrown' | 'walker' | 'stamp' | 'saw' | 'vortex' | 'bubble' | 'drone' | 'storm'
  | 'faller' | 'sweep' | 'ring' | 'chill' | 'trap' | 'ray' | 'tossed' | 'swarm' | 'soul' | 'cast'
  /** 합성: 실린 것이 열리는 고리 / 실린 총·음파가 잠깐 서는 자리 / 실린 장판이 나르는 구역 (안 그림) */
  | 'open' | 'post' | 'czone'
  /** 합성 v2: 두 점을 잇는 줄 / 표식 / 장판 위 적을 보는 표시 (안 그림) */
  | 'tether' | 'mark' | 'fzone'
  /** 무기별 연출 (data/fx-artfx.ts): 얼리는 장판이 남기는 바닥 자국 (타르 · 빙판 · 눈밭, 그리기만) */
  | 'patch';

/** 12-06 물체 상한에서 세지 않는 것 (정령 몸 · 혼 · 합성 표시 · 안 그리는 구역) */
const CAP_FREE: ReadonlySet<ActorKind> = new Set<ActorKind>(['drone', 'soul', 'open', 'post', 'czone', 'fzone', 'tether', 'mark', 'patch']);
/** 12-06 물체 상한: 한 물체에 실을 수 있는 몫 (넘치면 버림) */
const CAP_MAXK = 8;

export interface Actor {
  id: number;
  kind: ActorKind;
  x: number;
  y: number;
  vx: number;
  vy: number;
  /** 나온 뒤 지난 시간 (음수면 아직 대기), 수명 */
  t: number;
  ttl: number;
  /** 목표 지점 (빔은 끝점) */
  tx: number;
  ty: number;
  /** 남은 발사 수, 튕긴 횟수 등 */
  n: number;
  /** 보는 방향 (-1 왼쪽, 1 오른쪽) */
  dir: number;
  /** 피해 배율 (무기 레벨) */
  m: number;
  /** 곱하기 게이트를 이미 지났나 */
  gated: boolean;
  /** 이미 맞힌 적 */
  hits: Set<number> | null;
  /** 개선 tcap: 지나가며 한 마리에 한 번씩 치는 물체 (hits 가 있음) 는 사는 동안이 공격 한 번 (World.atkScope, 음수 = 여러 스텝) */
  atk?: number;
  /** UFO·토네이도·거품이 붙잡은 적 */
  grabbed: Enemy[] | null;
  /** 잭팟 결과 그림 */
  reels: string[] | null;
  /** 무기 수치 (탄·소환수·낙하물) */
  p: WeaponParams | null;
  /** 그릴 이모지 (없으면 kind 기본) */
  emoji: string | null;
  /** 한 번 맞힐 때 피해 (D 배율까지 곱한 값) */
  dmg: number;
  /** 12-06 물체 상한 (RunConfig.actorCap): 못 나온 것의 몫을 실은 배율 (그림도 그만큼 크게) */
  capK?: number;
  /** 남은 관통·튕김·때릴 횟수 */
  left: number;
  /** 사거리·반경 */
  r: number;
  /** 개인 타이머 (근접 공격 간격·드론 사격) */
  cd: number;
  /** 낸 무기 id */
  src: string;
  /** 유도탄이 쫓는 적 */
  target: Enemy | null;
  /** 합성 깊이: 뿌리 무기가 낸 것 0, 실려서 열린 것 1, 그것이 또 연 것 2 */
  depth: number;
  /** 표시 (TAG_*) */
  tag: number;
  /** 돌격이 달린 거리 / 광선이 ×4 로 붙어 있던 시간 */
  trail: number;
  /** 미사일: 유도 없이 뻗어 나가는 시간 (0/없음 = 보통 유도탄) */
  boost?: number;
}

/** 실려서 열린 작은 판 (정령·광선·마법진이 자리에 머문다) */
export const TAG_MINI = 1;
/** 소환수가 지금 맡은 적에 이미 닿았다 (맡은 적 하나에 한 번 연다) */
const TAG_REACHED = 4;
/** 나르는 돌격: 달린 거리를 잰다 */
const TAG_TRAIL = 8;
/** 개선 mhand: 누른 자리로 날아가 그 자리에서 터지는 미사일 (data/fix-mhand.ts) */
const TAG_POINT = 1024;
/** 돌격 갈래에서 달리는 것 */
const MOVERS: ReadonlySet<ActorKind> = new Set(['stamp', 'sweep', 'dino', 'cow', 'train', 'dragon', 'tornado', 'donkey']);

/** 갈래마다 한 방 세기 가운데값 (합성 세기 k 의 기준) */
const CAT_MID: Partial<Record<ArmCategory, number>> = (() => {
  const by = new Map<ArmCategory, number[]>();
  for (const a of Object.values(ARMS)) {
    const v = a.p.dmg ?? a.p.dps ?? 1;
    const l = by.get(a.cat) ?? [];
    l.push(v);
    by.set(a.cat, l);
  }
  const out: Partial<Record<ArmCategory, number>> = {};
  for (const [c, l] of by) {
    l.sort((x, y) => x - y);
    out[c] = l[Math.floor(l.length / 2)] || 1;
  }
  return out;
})();

type Buff = 'frenzy' | 'clickFrenzy' | 'lucky' | 'meteor';
interface Mount {
  x: number;
  y: number;
  /** 1 이면 총 모양으로 그림, 0 이면 이모지 */
  wall: number;
}

const TRAMPLE_R = 18;
const PROJECTILE_KINDS: ReadonlySet<ActorKind> = new Set(['shell', 'fireball', 'soldier', 'sheep', 'bananaBit', 'bullet', 'thrown', 'walker']);
const SLOT_EMOJI = ['🦖', '🐄', '☄️', '🛸', '🐑', '🍌', '7️⃣'];
const BURST_GAP = 0.07;
/**
 * 미사일 (11-28 유저: "다연발 미사일이 일자로 쭉 → 탁 쏠 때 -30~30도 랜덤 · 발사 시간 차 · 뻗어 나가다 사거리 안 가장 가까운 적을 찾아 날아가 터지게").
 * 유도(homing) 있는 총 · 미사일 손: 부채꼴로 흩어 쏘고 느리게 나가 가속, boost 동안은 유도 없이 뻗고, 그 뒤 가장 가까운 적을 잡아 점점 세게 꺾는다.
 */
export const MISSILE = { fan: 0.52, fanSingle: 0.17, jitter: 0.05, gapMin: 0.6, gapMax: 1.4, boostMin: 0.16, boostMax: 0.3, start: 0.45, top: 1.15, turnMin: 5, turnGrow: 2.5, ttlMul: 1.9 } as const;
/** 포격 · 투척 여러 발: 한 발씩 늦게 (초) */
const VOLLEY_GAP = 0.09;
/** 총 연사: 한 줄로 겹치지 않게 각도 · 빠르기를 조금씩 흔든다 */
const BURST_JIT = { ang: 0.045, speed: 0.06 } as const;
/** 화면에 동시에 깔리는 함정 수 (넘으면 오래된 것부터 걷는다) */
const MAX_TRAPS = 36;
/** 함정이 자리에서 던져져 바닥에 꽂히기까지 (그리기도 씀) */
export const TRAP_FLY_SEC = 0.45;
/** 마법은 마법진을 이만큼 먼저 띄우고 발동한다 (포탑과 확 다르게, 예고가 보이게) */
export const CAST_SEC = 0.7;
/** 정령이 혼을 이만큼 모으면 터진다 */
export const SOUL_BURST = 10;
const MAX_SOULS = 40;
/** 한 줄 10칸을 채우는 순서: 가운데부터 좌우로 */
const CENTER_OUT = [5, 4, 6, 3, 7, 2, 8, 1, 9, 0];

/** 자리 실험: 합친 몸 하나에 무기 몇까지 (자리를 계속 비울 수 있게 지금 규칙의 둘보다 크게) */
const SLOT_BODY = 4;
/** 판의 주인공 실험 (heroSpread): 최근 피해 몫이 big 넘는 몸은 카드 무게 ×bigWt, small 아래 몸은 ×smallWt */
const HERO_SPREAD = { big: 0.4, bigWt: 0.35, small: 0.15, smallWt: 2 } as const;

export class Chaos {
  readonly actors: Actor[] = [];
  /** 지금 화면에 있는 곱하기 게이트 (없으면 null) */
  gate: { x: number; y: number; w: number; mult: number } | null = null;
  fever = 0;
  private feverCooldown = 0;
  heat = 0;
  frenzy = 0;
  clickFrenzy = 0;
  /** 다음 황금 쿠키까지 */
  cookieTimer: number;
  /** 마법이 터진 횟수 */
  events = 0;
  /** 무기별 남은 쿨다운 */
  readonly cooldowns = new Map<string, number>();
  /** 총: 겨누는 각도와 마지막으로 쏜 시각 (그리기용) */
  readonly aim = new Map<string, number>();
  /** 12-06 물체 상한: 몸마다 못 나온 물체 수 (다음에 나오는 물체 하나에 실린다) */
  private readonly capBank = new Map<string, number>();
  readonly firedAt = new Map<string, number>();
  mounts = new Map<string, Mount>();
  /** 주문 분신: 이 시각까지 그 무기가 두 배로 자주 쓴다 */
  readonly cloned = new Map<string, number>();
  /** 주문 가속: 이 시각까지 모든 무기 쿨다운이 짧아진다 */
  hasteUntil = 0;
  /** 매혹된 적이 부딪친 적을 치는 간격 */
  private charmTick = 0;
  /** 눌러서 고른 무기 (사거리·정보 표시, until 까지) */
  selected: { id: string; until: number } | null = null;
  private nextId = 1;
  /** 지금 만드는 물체의 피해 배율·사거리 (마법 효과가 쓰는 것) */
  curMul = 1;
  curRange = DEFAULT_RANGE;
  /** 지금 쏘거나 움직이는 무기 id 와 합성 깊이 (새 물체가 물려받는다) */
  curSrc = '';
  curDepth = 0;
  /** 실린 것이 자리에서 쏠 때: 그 자리 (없으면 무기 자리) */
  private link: { at: Mount } | null = null;
  /** 합친 무기가 이번에 쏘는 자리 (자기 자리와 안에 든 무기 자리를 돌아가며) */
  private slotOverride: Mount | null = null;
  private slotTurn = new Map<string, number>();

  // 합성 (data/links.ts): 나르는 무기 → 실은 무기들 (나를 때마다 돌아가며 연다)
  private readonly carried = new Map<string, string[]>();
  readonly parent = new Map<string, string>();
  private readonly carryCount = new Map<string, number>();
  private readonly carryTokens = new Map<string, number>();
  private readonly carryTurn = new Map<string, number>();
  /** 연 횟수 ("나르는 id>실린 id" 별, 검증·미리보기용) */
  readonly opened = new Map<string, number>();
  /** 합성 v2 (fusion.ts) */
  readonly fusion: Fusion;
  /** 지금 움직이는 물체 (처치를 낸 것) */
  curActor: Actor | null = null;
  /** 마지막 주문에 걸린 적 */
  lastSpell: Enemy[] = [];
  /** 낙하물·포탄이 닿아 터지는 중 (합성 v2 '닿음' 을 두 번 세지 않게) */
  landing = false;

  constructor(readonly w: World) {
    this.cookieTimer = BALANCE.chaos.cookieEverySec;
    this.fusion = new Fusion(this);
    this.tapRoot = w.config.tap ? new TapRoot(this, w.config.tap) : null;
  }

  /** 탭 시안 (data/tap.ts, RunConfig.tap): 탭 = 배선의 첫 방아쇠. 꺼져 있으면 null */
  readonly tapRoot: TapRoot | null;

  get D(): number {
    return this.w.stats.tapDamage;
  }

  get LINE(): number {
    return this.w.field.defenseLineY;
  }

  lv(id: string): number {
    return this.w.augments.stacks(id);
  }

  get hasBomb(): boolean {
    return this.lv('arm_bomb') > 0;
  }

  /** 지금 레벨의 실제 수치 (기본값 + 무기별 레벨 업 효과, data/chaosUp.ts) */
  eff(spec: WeaponSpec): { p: WeaponParams; dmg: number; cd: number } {
    const e = this.flEff(spec, effective(this.auSpec(this.lvfixUp(spec)), Math.max(1, this.lv(spec.id))));
    // 개선 thin: 수 · 연발 · 발사 속도 · 남는 시간을 줄이고 한 발을 세게 (data/fix-thin.ts)
    const tl = this.thinLv(spec.id);
    if (tl < 5) thinEff(spec, e, tl);
    // 개선 gun: 총은 레벨과 상관없이 덜 자주 · 덜 많이 · 세게 (data/fix-gun.ts)
    if (spec.cat === 'gun' && !this.w.isOld('gun')) gunEff(spec, e, Math.max(1, this.lv(spec.id)), !this.w.isOld('gunrate'), !this.w.isOld('gunspurt'));
    // 개선 sawmode: 회전체 움직임을 바꾼 만큼 피해를 맞춤 (data/fix-saw-k.ts)
    if (spec.kind === 'saw' && !this.w.isOld('sawmode')) e.dmg *= sawK(spec.id, Math.max(1, this.lv(spec.id)));
    // 개선 tossblast: 한 번 터지는 투척은 튕김 대신 큰 폭발, 그만큼 피해를 맞춤 (data/fix-toss-k.ts)
    if (spec.kind === 'toss' && !this.w.isOld('tossblast')) e.dmg *= tossK(spec.id, Math.max(1, this.lv(spec.id)));
    if (spec.kind === 'rain' && !this.w.isOld('skyfall')) e.dmg *= lvK(SKY_K, spec.id, Math.max(1, this.lv(spec.id)));
    if (spec.kind === 'stamp' && !this.w.isOld('train')) e.dmg *= lvK(TRAIN_K, spec.id, Math.max(1, this.lv(spec.id)));
    return e;
  }

  /** 무기 피해 배율: 레벨 업 효과 + 소환술 */
  dmgMul(spec: WeaponSpec): number {
    let m = this.eff(spec).dmg;
    // 개선 norm: 기본 무기 딜을 가운데 언저리로 모은다 (data/fix-norm.ts, 합성 레시피 무기는 그대로)
    if (!this.w.isOld('norm')) {
      m *= NORM[spec.id] ?? 1;
      const g = GROW[spec.id];
      if (g) m *= g ** ((Math.min(5, Math.max(1, this.lv(spec.id))) - 3) / 2);
    }
    // 개선 early: 새 무기는 약하게 시작 (Lv1 · 2), 키워야 제 몫 (data/fix-early.ts)
    if (!this.w.isOld('early')) m *= RAMP[Math.min(5, Math.max(1, this.lv(spec.id)))] ?? 1;
    if (spec.cat === 'summon') m *= 1 + 0.2 * this.lv('arm_summoner');
    // 합성 v2: 합친 무기는 둘의 힘을 다 받는다
    if (this.fusion?.has(spec.id) && this.fusion.mode !== 4) m *= V2.bonusDmg * (spec.cat === 'passive' ? 1 : V2.bonusA[spec.cat] ?? 1);
    return m;
  }

  /** 개선 thin: 무기 수치 밖에 박힌 수 (정령 부채꼴 · 떼 · 혼탄) 도 줄인다. 피해 보정은 무기마다 잰 배율 (fix-thin-k.ts) 이 맡는다 */
  thinN(n: number, id: string | null | undefined): number {
    const tl = id ? this.thinLv(id) : 5;
    return tl >= 5 || n <= 1 ? n : Math.max(1, Math.round(n * thinCount(tl)));
  }

  /**
   * 개선 thin: 이 무기를 몇 레벨로 줄이나 (낮을수록 많이 줄임, 5 = 그대로).
   * 합친 몸과 그 안 재료는 그대로 (합성하면 뿜어낸다), 꼬리표 thin 이면 5
   */
  thinLv(id: string): number {
    if (this.w.isOld('thin') || this.parent.has(id) || this.fusion?.kids.has(id) || this.fusion?.has(id)) return 5;
    return Math.min(5, Math.max(1, this.lv(id)));
  }

  /** 다중 강화: 수 + (1·3·5레벨) */
  get extra(): number {
    if (this.link) return 0;
    return Math.floor((this.lv('arm_multi') + 1) / 2);
  }

  cooldownOf(id: string): number {
    const spec = ARMS[id];
    let cd = spec.cd * this.eff(spec).cd * Math.max(0.5, 1 - 0.08 * this.lv('arm_haste'));
    if (spec.kind === 'gun' || spec.kind === 'beam') cd *= Math.max(0.5, 1 - 0.08 * this.lv('arm_gunsmith'));
    if (spec.cat === 'magic') cd *= Math.max(0.5, 1 - 0.08 * this.lv('arm_archmage'));
    const t = this.w.time;
    if ((this.cloned.get(id) ?? -1) > t) cd *= 0.5;
    if (this.hasteUntil > t && spec.cat !== 'magic') cd *= 0.6;
    if (this.fusion?.has(id) && this.fusion.mode !== 4) cd *= V2.bonusCd;
    // 합성 v5 공명: 합친 무기가 잠깐 빨라진다
    if (this.fusion?.resonating(id)) cd *= this.w.isOld('fusej') ? V5.resCd : FUSEJ.resCd;
    return cd;
  }

  /** 개선 tcap: 이 무기의 한 방에 다 맞는 적 수 (data/fix-tcap.ts). 기본 쿨다운이 긴 큰 한 방은 넉넉히 */
  tcapFull(src: string | undefined): number {
    const spec = src ? ARMS[src] : undefined;
    if (!spec) return TCAP.full;
    const byId = TCAP.byId[spec.id];
    if (byId !== undefined) return byId;
    if (spec.cd > TCAP.bigCd) return TCAP.bigFull;
    return TCAP.byCat[spec.cat] ?? TCAP.full;
  }

  /** 사거리: 총·포탑만 (소환수·마법은 화면 전체, 플레이 피드백) */
  rangeOf(spec: WeaponSpec): number {
    if (!hasRange(spec.cat)) return this.LINE - 50;
    return (this.eff(spec).p.range ?? DEFAULT_RANGE) * BALANCE.chaos.rangeMul * (1 + 0.12 * this.lv('arm_range')) * this.fusion.rangeMul(spec.id);
  }

  /** 가진 무기 (카테고리별) */
  owned(cat?: ArmCategory): string[] {
    const out: string[] = [];
    for (const o of this.w.augments.active()) {
      const info = ARMS[o.def.id];
      if (info && (!cat || info.cat === cat)) out.push(o.def.id);
    }
    return out;
  }

  // ─── 합성 (data/links.ts) ──────────────────────────────

  /**
   * payload 를 carrier 안에 싣는다. 실린 무기는 따로 쏘지 않고, carrier 가 나를 때(CARRY) 그 자리에서 작게 열린다(PAYLOAD).
   * 합친 무기는 carrier 갈래로 친다: 실린 무기가 또 무엇을 실었으면 열린 것도 그것을 나른다 (깊이 LINK.maxDepth 까지).
   * 같은 갈래끼리, 이미 실린 무기, 고리(자기를 실은 무기를 다시 싣기)는 안 된다.
   */
  attach(carrier: string, payload: string): boolean {
    if (!this.canAttach(carrier, payload)) return false;
    const kids = this.carried.get(carrier) ?? [];
    kids.push(payload);
    this.carried.set(carrier, kids);
    this.parent.set(payload, carrier);
    this.cooldowns.delete(payload);
    // 따로 떠 있던 것(광선·정령)은 거둔다
    for (let i = this.actors.length - 1; i >= 0; i--) {
      const a = this.actors[i];
      if (a.src === payload && a.depth === 0 && (a.kind === 'ray' || a.kind === 'drone')) this.actors.splice(i, 1);
    }
    return true;
  }

  /**
   * 이을 수 있나: 둘 다 공격 무기, B 가 아직 안 실림, 고리 없음.
   * 배선 테스트 (data/wire.ts) 는 같은 갈래도 되고, 깊이 = A 깊이 + 1 + B 아래 높이 ≤ WIRE.maxDepth
   */
  canAttach(carrier: string, payload: string): boolean {
    const A = ARMS[carrier];
    const B = ARMS[payload];
    if (!A || !B || carrier === payload || A.cat === 'passive' || B.cat === 'passive') return false;
    if (this.wireOn && (this.lv(carrier) <= 0 || this.lv(payload) <= 0)) return false;
    if (!this.wireOn && A.cat === B.cat) return false;
    const up = this.wireOn ? this.wireParent : this.parent;
    if (up.has(payload)) return false;
    for (let c: string | undefined = carrier; c; c = up.get(c)) if (c === payload) return false;
    if (this.wireOn && this.depthOf(carrier) + 1 + this.heightOf(payload) > WIRE.maxDepth) return false;
    return true;
  }

  /**
   * 배선 테스트: B 를 이은 A (B 하나에 A 하나). 합성 parent 와 따로 둔다 —
   * 이은 B 는 몸 안에 들지 않고 원래대로 쏘면서, A 가 내보내는 순간 그 자리에서도 더 열린다 (잇기는 늘 이득)
   */
  private readonly wireParent = new Map<string, string>();

  /** 배선 테스트 (RunConfig.wire): 합성 카드 대신 잇기 카드 */
  get wireOn(): boolean {
    return !!this.w.config.wire;
  }
  /** 배선 mark 규칙: 표시 → 거둠 → 터짐 (RunConfig.wireRule) */
  get wireMark(): boolean {
    return !!this.w.config.wire && this.w.config.wireRule === 'mark';
  }
  /** 배선 트리거: B 마다 언제 (없으면 hit) */
  private readonly wireTrig = new Map<string, WireTrig>();
  /** 트리거 ◈ 표시: 적마다 누가 표시했나 · 언제까지 */
  private readonly pmarks = new Map<Enemy, { by: string; until: number }>();
  trigOf(b: string): WireTrig {
    return this.wireTrig.get(b) ?? 'hit';
  }
  /** A 의 그 트리거에 이은 무기 */
  kidsBy(a: string, trig: WireTrig): string[] {
    return (this.carried.get(a) ?? []).filter((b) => this.trigOf(b) === trig);
  }
  /** A 의 그 트리거에 하나 더 이을 수 있나 (WIRE_PORT.perTrig) */
  wireTrigFree(a: string, trig: WireTrig): boolean {
    return this.kidsBy(a, trig).length < WIRE_PORT.perTrig;
  }
  /** 트리거로 여럿 연다 (이음마다 cap · rate 몫) */
  private openBy(src: string, trig: WireTrig, x: number, y: number): void {
    const kids = this.kidsBy(src, trig);
    if (!kids.length) return;
    if (this.actors.length >= BALANCE.chaos.maxActors * 0.7) return;
    for (const kid of kids) {
      const key = `${src}>${kid}`;
      const t = this.carryTokens.get(key) ?? WIRE.cap;
      if (t < 1) continue;
      this.carryTokens.set(key, t - 1);
      this.open(src, kid, x, y, this.depthOf(kid));
    }
  }
  /** 🔫 쏠 때: A 가 쏜 순간, A 자리에서 가장 앞쪽 적 자리에서 (손공격은 탭한 자리) */
  wireFire(src: string, x?: number, y?: number): void {
    if (!this.wireOn || !this.kidsBy(src, 'fire').length) return;
    if (x === undefined || y === undefined) {
      const m = this.mounts.get(src);
      const t = this.pickTarget('front', m, this.rangeOf(ARMS[src]));
      if (!t) return;
      x = t.x;
      y = t.y;
    }
    this.openBy(src, 'fire', x, y);
  }
  /** ◈ 표시 적 (World.hitEnemy): 남이 표시한 적을 맞히면 그 표시 무기의 ◈ 이음이 그 적에서 열림, 내 ◈ 이음이 있으면 내 표시 */
  wirePortHit(e: Enemy, src: string | undefined): void {
    if (!src || e.dead) return;
    const t = this.w.time;
    const m = this.pmarks.get(e);
    if (m && m.by !== src && m.until > t) {
      this.pmarks.delete(e);
      const save = this.curDepth;
      this.openBy(m.by, 'mark', e.x, e.y);
      this.curDepth = save;
    }
    if (this.kidsBy(src, 'mark').length) this.pmarks.set(e, { by: src, until: t + WIRE_PORT.markTtl });
    if (this.pmarks.size > 240) for (const [k, v] of this.pmarks) if (k.dead || v.until <= t) this.pmarks.delete(k);
  }

  /** mark 규칙: 적마다 누가 표시했나 · 언제까지 */
  private readonly marks = new Map<Enemy, { by: string; until: number }>();
  /** mark 규칙: 거둔 수 (미리보기 숫자) */
  reapN = 0;
  /** 그리기용: 살아 있는 표시 [적, 표시한 무기, 남은 몫 0~1] */
  wireMarks(): [Enemy, string, number][] {
    const t = this.w.time;
    const out: [Enemy, string, number][] = [];
    for (const [e, m] of this.marks) if (!e.dead && m.until > t) out.push([e, m.by, (m.until - t) / WIRE_MARK.ttl]);
    for (const [e, m] of this.pmarks) if (!e.dead && m.until > t) out.push([e, m.by, (m.until - t) / WIRE_PORT.markTtl]);
    return out;
  }
  /** mark 규칙: 피해가 들어가기 직전 (World.hitEnemy). 부모의 표시면 거둬 ×react + 터짐, 내 아래 이음이 있으면 내 표시 */
  wireHitPre(e: Enemy, src: string | undefined, dmg: number): number {
    if (!src || !this.wireMark) return dmg;
    const t = this.w.time;
    const up = this.wireParent.get(src);
    const m = this.marks.get(e);
    if (up && m && m.by === up && m.until > t) {
      this.marks.delete(e);
      this.reapN++;
      const depth = this.depthOf(src);
      dmg *= WIRE_MARK.react;
      const r = WIRE_MARK.radius + WIRE_MARK.perDepth * depth;
      this.w.spawnExplosion({ x: e.x, y: e.y, radius: r, damage: dmg * WIRE_MARK.boom, chainId: this.w.newChainBy(src), source: 'exp', delay: 0.06 });
      this.w.emit({ type: 'wireReap', a: up, b: src, x: e.x, y: e.y, r, depth });
    }
    if (this.carried.get(src)?.length) this.marks.set(e, { by: src, until: t + WIRE_MARK.ttl });
    if (this.marks.size > 240) for (const [k, v] of this.marks) if (k.dead || v.until <= t) this.marks.delete(k);
    return dmg;
  }

  /** 뿌리에서 몇 번째 (뿌리 0) */
  depthOf(id: string): number {
    const up = this.wireOn ? this.wireParent : this.parent;
    let d = 0;
    for (let p = up.get(id); p; p = up.get(p)) d++;
    return d;
  }

  /** 이 무기 아래로 이어진 가장 긴 길 (안 이었으면 0) */
  heightOf(id: string): number {
    const kids = this.carried.get(id) ?? [];
    return kids.length ? 1 + Math.max(...kids.map((k) => this.heightOf(k))) : 0;
  }

  /** 지금 이을 수 있는 짝 전부 [A, B] */
  wirePairs(): [string, string][] {
    const ws = this.attackOwned().filter((id) => ARMS[id].cat !== 'hand' || ARMS[id].kind !== 'bomb');
    const out: [string, string][] = [];
    for (const a of ws) for (const b of ws) if (this.canAttach(a, b)) out.push([a, b]);
    return out;
  }

  /** 모든 이음 [A, B] (그리기 · 잇기 화면) */
  wires(): [string, string][] {
    const out: [string, string][] = [];
    for (const [a, kids] of this.carried) for (const b of kids) out.push([a, b]);
    return out;
  }

  /**
   * 봇 · 화면 없이 잇기 카드를 골랐을 때: 피해를 가장 많이 낸 뿌리에, 가장 적게 낸 무기를 잇는다.
   * 같은 값이면 먼저 얻은 무기
   */
  autoWire(): [string, string] | null {
    const pairs = this.wirePairs();
    if (!pairs.length) return null;
    const d = (id: string) => this.dmgBy.get(id) ?? 0;
    let best = pairs[0];
    let bv = -Infinity;
    for (const p of pairs) {
      const v = d(p[0]) - 0.5 * d(p[1]) - 50 * this.depthOf(p[0]);
      if (v > bv) {
        bv = v;
        best = p;
      }
    }
    return best;
  }

  /** 배선: 무기마다 마지막으로 열린 자리 (사슬 그림의 앞 마디) */
  private readonly wireAt = new Map<string, { x: number; y: number }>();
  /** 배선: 갈래 판정이 안 닿는 무기의 맞힌 수 */
  private readonly wireHits = new Map<string, number>();

  /** 배선: 다음 내보냄까지 [센 수, 필요 수] (시안 wire-look 충전 눈금) */
  wireCharge(src: string): [number, number] {
    const s = ARMS[src];
    if (wireFallback(s)) return [this.wireHits.get(src) ?? 0, fallbackEvery(s)];
    return [this.carryCount.get(src) ?? 0, s.cat === 'passive' ? 1 : CARRY[s.cat].every];
  }

  /** 잇기 카드를 쉬는 남은 레벨 업 수 */
  private wireRest = 0;

  /** 잇기: A 가 내보내는 순간 B 가 그 자리에서 열린다 */
  applyWire(a: string, b: string, trig: WireTrig = 'hit'): boolean {
    if (!this.wireOn || !this.canAttach(a, b) || !this.wireTrigFree(a, trig)) return false;
    const kids = this.carried.get(a) ?? [];
    kids.push(b);
    this.carried.set(a, kids);
    this.wireParent.set(b, a);
    this.wireTrig.set(b, trig);
    this.wireRest = WIRE.rest;
    this.w.emit({ type: 'wire', a, b });
    return true;
  }

  /** 합성 v3 융합: b 를 a 안에 합친다 (A 가 작용하는 순간 A 대신 B 가 된다) */
  fuse3(a: string, b: string): boolean {
    return this.fusion.fuse3(a, b);
  }
  /** 합성 v4 (상태 반응): b 를 a 안에 (src/data/combineV4.ts) */
  fuse4(a: string, b: string): boolean {
    return this.fusion.fuse4(a, b);
  }

  /** 합성 v2: b 를 a 안에 합친다 (fusion.ts) */
  fuse(a: string, b: string): boolean {
    return this.fusion.fuse(a, b);
  }

  /** 함정 하나를 (fx, fy) 에서 던져 (tx, ty) 에 꽂는다 */
  spawnTrap(p: WeaponParams, dmg: number, r: number, left: number, fx: number, fy: number, tx: number, ty: number, ttl: number, emoji?: string): Actor | null {
    const a = this.add('trap', fx, fy, { ttl: ttl + TRAP_FLY_SEC, p, emoji: emoji ?? p.emoji ?? '🪤', dmg, r: r * this.areaMul, left, tx, ty });
    if (a) {
      a.vx = fx;
      a.vy = fy;
      if (this.fusion.active) this.fusion.trapPlace(a.src, a);
    }
    return a;
  }

  /** 손을 뗌 (합성 v2 의 꾹 누르기) */
  onRelease(x: number, y: number): void {
    this.fusion.release(x, y);
  }

  /** 누른 채 움직임 */
  onMove(x: number, y: number): void {
    const h = this.fusion.holding;
    if (h) {
      h.x = x;
      h.y = y;
    }
  }

  /** 이 무기가 실은 무기들 */
  carriedBy(id: string): readonly string[] {
    return this.carried.get(id) ?? [];
  }

  /** 다른 무기 안에 실려 따로 쏘지 않는 무기인가 */
  isInside(id: string): boolean {
    return this.parent.has(id);
  }

  /** 맨 바깥 나르는 무기 */
  rootOf(id: string): string {
    let c = id;
    for (let p = this.parent.get(c); p; p = this.parent.get(c)) c = p;
    return c;
  }

  /** 합성 세기 k: 나르는 무기의 한 방(레벨 포함)이 같은 갈래 가운데값의 몇 배인가 (0.5 ~ 2) */
  carryPower(spec: WeaponSpec): number {
    const e = this.eff(spec);
    const hit = (e.p.dmg ?? e.p.dps ?? 1) * e.dmg;
    return clamp(hit / (CAT_MID[spec.cat] ?? 1), LINK.kMin, LINK.kMax);
  }

  /**
   * 나를 때: src 의 CARRY 사건이 하나 일어났다 (x, y 자리). every 번마다 한 번, 실은 것을 돌아가며 연다.
   * 깊이·횟수(cap/rate)·화면 물체 수가 넘치면 덜 연다 (멈추지 않는다)
   */
  private carry(src: string, x: number, y: number, fallback = false): void {
    const kids = this.carried.get(src);
    if (!kids || kids.length === 0 || this.curDepth >= (this.wireOn ? WIRE.maxDepth : LINK.maxDepth)) return;
    // 배선 mark 규칙: 따로 열지 않는다 (표시 → 거둠, wireHitPre)
    if (this.wireMark) return;
    const spec = ARMS[src];
    // 배선: 갈래 판정이 안 닿는 무기는 맞힌 수로만 센다 (noteHit)
    if (this.wireOn && wireFallback(spec) !== fallback) return;
    const every = spec.cat === 'passive' || fallback ? 1 : CARRY[spec.cat].every;
    const c = (this.carryCount.get(src) ?? 0) + 1;
    if (c < every) {
      this.carryCount.set(src, c);
      return;
    }
    this.carryCount.set(src, 0);
    if (this.wireOn) {
      // 배선: 🎯 맞을 때 이은 것 모두 연다 (갈라지기). 횟수는 이음마다 따로
      if (this.actors.length >= BALANCE.chaos.maxActors * (this.curDepth > 0 ? 0.55 : 0.8)) return;
      for (const kid of kids) {
        if (this.trigOf(kid) !== 'hit') continue;
        const key = `${src}>${kid}`;
        const t = this.carryTokens.get(key) ?? WIRE.cap;
        if (t < 1) continue;
        this.carryTokens.set(key, t - 1);
        this.open(src, kid, x, y, this.curDepth + 1);
      }
      return;
    }
    const tok = this.carryTokens.get(src) ?? LINK.cap;
    if (tok < 1) return;
    if (this.actors.length >= BALANCE.chaos.maxActors * (this.curDepth > 0 ? 0.55 : 0.8)) return;
    this.carryTokens.set(src, tok - 1);
    const turn = this.carryTurn.get(src) ?? 0;
    this.carryTurn.set(src, turn + 1);
    this.open(src, kids[turn % kids.length], x, y, this.curDepth + 1);
  }

  /** 실린 것 하나를 (x, y) 에서 연다 */
  private open(carrier: string, id: string, x: number, y: number, depth: number): void {
    const k = this.carryPower(ARMS[carrier]) * Math.pow(this.wireOn ? WIRE.depthMul : LINK.depthMul, depth - 1);
    this.openAs(carrier, id, x, y, depth, k);
  }

  /** 탭 시안: 탭한 자리에서 이은 무기를 연다 (나르는 무기 자리에 제 이름 = 탭이 열었다는 표시) */
  openTap(id: string, x: number, y: number, k: number): boolean {
    if (this.lv(id) <= 0 || this.actors.length >= BALANCE.chaos.maxActors * 0.8) return false;
    this.w.atkScope = this.w.newAttack();
    this.openAs(id, id, x, y, 1, k);
    this.w.atkScope = 0;
    return true;
  }

  /** 탭 시안: 탭 자체의 터짐 (이은 무기가 열리기 전 바로 보이는 손맛) */
  tapBlast(x: number, y: number, r: number, dmg: number): void {
    const w = this.w;
    w.spawnExplosion({ x, y, radius: r * this.areaMul, damage: dmg * this.D, chainId: w.newChain(1), source: 'tap' });
    this.tapImpact({ dmg: dmg * 2 }, x, y, r * this.areaMul, false);
  }

  private openAs(carrier: string, id: string, x: number, y: number, depth: number, k: number): void {
    const A = ARMS[carrier];
    const B = ARMS[id];
    if (!B || B.cat === 'passive' || this.lv(id) <= 0) return;
    const save = { src: this.curSrc, depth: this.curDepth, mul: this.curMul, range: this.curRange, link: this.link };
    this.curSrc = id;
    this.curDepth = depth;
    this.curMul = this.dmgMul(B) * (this.wireOn ? WIRE.dmg : LINK.dmg) * k;
    this.link = null;
    const key = `${carrier}>${id}`;
    this.opened.set(key, (this.opened.get(key) ?? 0) + 1);
    if (this.wireOn) {
      // 그림 쪽 (시안 wire-look): 어디서 온 신호로 어디서 열렸나
      const from = depth <= 1 ? this.mounts.get(carrier) : this.wireAt.get(carrier);
      this.wireAt.set(id, { x, y });
      this.w.emit({ type: 'wireOpen', a: carrier, b: id, x, y, fx: from?.x ?? x, fy: from?.y ?? y, depth });
    }
    const o = this.add('open', x, y, { ttl: 0.55, r: depth > 1 ? 18 : 26, emoji: CATEGORY_COLOR[B.cat] });
    if (o) o.p = { color: CATEGORY_COLOR[A.cat] };
    try {
      this.payload(B, x, y, k);
    } finally {
      this.curSrc = save.src;
      this.curDepth = save.depth;
      this.curMul = save.mul;
      this.curRange = save.range;
      this.link = save.link;
    }
  }

  /** 지금 떠 있는 실린 것 수 (같은 무기·같은 모양) */
  private countMini(id: string, kind: ActorKind): number {
    let n = 0;
    for (const a of this.actors) if (a.kind === kind && a.src === id && a.depth > 0) n++;
    return n;
  }

  /** (x, y) 에서 가장 가까운 적 (반경 r 안) */
  nearestTo(x: number, y: number, r: number): Enemy | null {
    let best: Enemy | null = null;
    let bd = r * r;
    for (const e of this.w.enemiesNear(x, y, r)) {
      if (!this.visible(e)) continue;
      const d = dist2(x, y, e.x, e.y);
      if (d <= bd) {
        bd = d;
        best = e;
      }
    }
    return best;
  }

  /** 실린 무기가 at 자리에서 한 번 쏜다 (사거리 range, 다중 강화 없음) */
  fireAt(spec: WeaponSpec, at: Mount, range: number): boolean {
    const save = { link: this.link, range: this.curRange };
    this.link = { at };
    this.curRange = range;
    try {
      return this.fire(spec);
    } finally {
      this.link = save.link;
      this.curRange = save.range;
    }
  }

  /** PAYLOAD: B 갈래가 실려서 (x, y) 에서 열리는 모습. 피해는 this.curMul (= B 레벨 × LINK.dmg × k), 초는 × k */
  private payload(B: WeaponSpec, x: number, y: number, k: number): void {
    const w = this.w;
    const p = this.eff(B).p;
    const D = this.D * this.curMul;
    const at: Mount = { x, y, wall: 0 };
    switch (B.cat) {
      case 'hand':
        if (B.kind === 'bomb') this.boom(x, y, 36, 2 * D);
        else this.tapEffect(B, p, D, x, y);
        break;
      case 'gun': {
        if (this.countMini(B.id, 'post') >= 3) return;
        this.add('post', x, y - 6, { ttl: 2 * k, r: 170, p, emoji: B.emoji });
        break;
      }
      case 'turret':
        this.fireAt(B, at, 240);
        break;
      case 'sound':
        this.fireAt(B, at, 70);
        break;
      case 'summon': {
        if (this.countMini(B.id, 'walker') >= 6) return;
        this.add('walker', x, y, { ttl: 6 * k, p, emoji: p.emoji ?? B.emoji, dmg: (p.dmg ?? 2) * D, r: this.LINE - 20, left: p.melee ?? 0 });
        this.add('ring', x, y, { ttl: 0.35, r: 14, emoji: '#7dff9a' });
        break;
      }
      case 'magic': {
        const a = this.add('cast', x, y, { ttl: 0.35, r: 70, n: (p.ttl ?? p.freeze ?? 2) * LINK.spellDur * k });
        if (a) a.tag |= TAG_MINI;
        break;
      }
      case 'trap': {
        const traps = this.actors.filter((t) => t.kind === 'trap');
        // 물체를 도는 중이라 빼지 않고 가장 오래된 것의 수명을 끝낸다
        if (traps.length >= MAX_TRAPS) traps[0].ttl = 0;
        const tx = clamp(x + w.rng.range(-14, 14), 12, w.field.width - 12);
        const ty = clamp(y + w.rng.range(10, 28), 40, this.LINE - 16);
        const a = this.add('trap', x, y, { ttl: 12 * k + TRAP_FLY_SEC, p, emoji: p.emoji ?? B.emoji, dmg: (p.dmg ?? 3) * D, r: (p.boom ?? 40) * 0.8 * this.areaMul, left: p.melee ?? 1, tx, ty });
        if (a) {
          a.vx = x;
          a.vy = y;
        }
        break;
      }
      case 'air':
        this.add('faller', x + 24, y - 240, { tx: x, ty: y, ttl: 3, p, emoji: p.emoji ?? B.emoji, dmg: (p.dmg ?? 3) * D, r: Math.max(24, ((p.radius ?? 40) + (p.boom ?? 0)) * 0.7) });
        break;
      case 'charge': {
        let l = 0;
        let r = 0;
        for (const e of w.enemiesNear(x, y, 220)) if (e.x < x) l++;
        else r++;
        const dir = r >= l ? 1 : -1;
        const speed = (p.speed ?? 230) * 1.2;
        this.add('stamp', x, y, { vx: speed * dir, dir, ttl: 1.6 * k, p, emoji: p.emoji ?? B.emoji, dmg: (p.dmg ?? 3) * D, hits: true });
        break;
      }
      case 'spinner': {
        const t = this.nearestTo(x, y, 220);
        const ang = t ? Math.atan2(t.y - y, t.x - x) : w.rng.range(0, Math.PI * 2);
        const speed = p.speed ?? 260;
        this.add('saw', x, y, { vx: Math.cos(ang) * speed, vy: Math.sin(ang) * speed, ttl: (p.ttl ?? 5) * 0.5 * k, p, dmg: (p.dmg ?? 1.5) * D, hits: true, r: this.LINE - 30 });
        break;
      }
      case 'field':
        this.fieldAt(B, p, D, x, y, k);
        break;
      case 'ray': {
        if (this.countMini(B.id, 'ray') >= 3) return;
        const t = this.nearestTo(x, y, 160);
        if (!t) return;
        const a = this.add('ray', x, y, { ttl: 1.5 * k, r: B.p.width ?? 3, dmg: LINK.dmg * k, dir: B.kind === 'zap' ? -1 : 1 });
        if (a) {
          a.tag |= TAG_MINI;
          a.target = t;
          a.emoji = B.p.color ?? (B.kind === 'zap' ? '#9fe8ff' : '#ff3cc8');
        }
        break;
      }
      case 'throw': {
        const t = this.nearestTo(x, y, 160);
        if (!t) return;
        const a = this.lob('tossed', x, y - 4, t.x, t.y, 420);
        if (a) {
          a.p = p;
          a.emoji = p.emoji ?? B.emoji;
          a.dmg = (p.dmg ?? 2) * D;
          a.left = 1;
          a.hits = new Set();
          a.dir = 0;
        }
        break;
      }
      case 'swarm': {
        if (this.countMini(B.id, 'swarm') >= 4) return;
        const n = p.count ?? 3;
        const a = this.add('swarm', x, y, { ttl: 1.5 * k, p, emoji: p.emoji ?? '🦟', dmg: (p.dmg ?? 0.6) * D, r: (14 + 2 * n) * this.areaMul, n: 4 + 2 * n });
        if (a) a.target = this.nearestTo(x, y, 120);
        break;
      }
      case 'spirit': {
        if (this.countMini(B.id, 'drone') >= 2) return;
        const a = this.add('drone', x, y - 30, { ttl: 6 * k, p, r: 200, tx: x, ty: y - 30 });
        if (a) {
          a.tag |= TAG_MINI;
          a.dmg = (p.dmg ?? 0.6) * D;
        }
        break;
      }
    }
  }

  /** 실린 장판: 그 자리에 작게 (장판 모양에 따라) */
  private fieldAt(B: WeaponSpec, p: WeaponParams, D: number, x: number, y: number, k: number): void {
    const w = this.w;
    const r = (p.radius ?? 45) * 0.7 * this.areaMul;
    switch (B.kind) {
      case 'frostArea': {
        const sec = (p.freeze ?? 2) * 0.5 * k;
        const chainId = w.newChain(1);
        for (const e of w.enemiesNear(x, y, r)) {
          if (!e.def.boss) {
            e.frozen = Math.max(e.frozen, sec);
            e.pack = null;
          }
          this.hit(e, (p.dmg ?? 0.5) * D, p, chainId);
        }
        this.add('ring', x, y, { ttl: 0.5, r, emoji: '#9fe8ff' });
        this.fieldMark(B.id, x, y, r, sec);
        break;
      }
      case 'pullAt': {
        const rr = (p.radius ?? 100) * 0.5 * this.areaMul;
        this.add('vortex', x, y, { ttl: 1 * k, r: rr, p: { ...p, boom: (p.boom ?? 60) * 0.6 }, dmg: (p.dmg ?? 2) * D });
        this.fieldMark(B.id, x, y, rr, 1 * k);
        break;
      }
      case 'bubble': {
        const a = this.add('bubble', x, y, { ttl: 1.5 * k, r, p, dmg: (p.dmg ?? 3) * D, grabbed: true });
        if (a) for (const e of w.enemiesNear(x, y, r)) if (!e.def.boss) a.grabbed!.push(e);
        this.fieldMark(B.id, x, y, r, 1.5 * k);
        break;
      }
      default:
        w.addZone({ x, y, radius: r, dps: (p.dps ?? 1) * D, ttl: 2 * k, chainId: w.newChain(1), source: 'exp' });
        this.add('ring', x, y, { ttl: 0.4, r, emoji: p.color ?? '#ff8a3c' });
        this.fieldMark(B.id, x, y, r, 2 * k);
    }
  }

  /** 나르는 장판: 깔린 동안 1초마다 위에 선 적 자리에서 연다 (실은 것이 있을 때만) */
  private fieldMark(id: string, x: number, y: number, r: number, ttl: number): void {
    if (!this.carried.has(id)) return;
    const a = this.add('czone', x, y, { ttl, r });
    if (a) {
      a.src = id;
      a.cd = 0.5;
    }
  }

  /** 실린 주문: (x, y) 반경 r 에 dur 초 */
  spellAt(B: WeaponSpec, x: number, y: number, r: number, dur: number): void {
    const w = this.w;
    const p = this.eff(B).p;
    const pool = w.enemiesNear(x, y, r).filter((e) => !e.dead && !e.def.boss && e.charm <= 0);
    const spell = B.kind === 'spell' ? p.spell : B.kind === 'freezeAll' ? 'freeze' : B.kind === 'pullAt' ? 'pull' : 'stop';
    const near = [...pool].sort((a, b) => dist2(a.x, a.y, x, y) - dist2(b.x, b.y, x, y));
    switch (spell) {
      case 'stop':
        for (const e of pool) {
          e.held = Math.max(e.held, dur);
          e.pack = null;
        }
        break;
      case 'freeze':
        for (const e of pool) {
          e.frozen = Math.max(e.frozen, dur);
          e.pack = null;
        }
        break;
      case 'poly':
        for (const e of near.slice(0, 2)) {
          e.poly = Math.max(e.poly, dur);
          e.pack = null;
          this.add('ring', e.x, e.y, { ttl: 0.4, r: 16, emoji: '#b4a0ff' });
        }
        break;
      case 'charm':
        for (const e of near.slice(0, 1)) {
          e.charm = dur;
          e.pack = null;
          this.add('ring', e.x, e.y, { ttl: 0.4, r: 16, emoji: '#ff6fb5' });
        }
        break;
      case 'recall':
        for (const e of near.slice(0, 2)) {
          this.add('ring', e.x, e.y, { ttl: 0.4, r: 18, emoji: '#9fd8ff' });
          e.pack = null;
          e.kx = e.ky = 0;
          e.y = w.rng.range(40, 120);
          this.add('ring', e.x, e.y, { ttl: 0.4, r: 18, emoji: '#9fd8ff' });
        }
        break;
      case 'clone': {
        // 분신: 맨 바깥 나르는 무기가 dur 초 동안 두 배로 자주 쓴다
        const root = this.rootOf(B.id);
        this.cloned.set(root, Math.max(this.cloned.get(root) ?? 0, w.time + dur));
        break;
      }
      case 'haste':
        this.hasteUntil = Math.max(this.hasteUntil, w.time + dur);
        break;
      case 'pull':
        this.add('vortex', x, y, { ttl: Math.min(1.2, dur), r: r * 0.8, p: { ...p, boom: (p.boom ?? 60) * 0.5 }, dmg: (p.dmg ?? 2) * this.D * 0.3 });
        break;
    }
  }

  /** 돌격이 달린 거리 (TAG_TRAIL): 화면 안에서 110 마다 연다 */
  private trailStep(a: Actor, px: number, py: number): void {
    const W = this.w.field.width;
    if (a.x < 0 || a.x > W || a.y < 0 || a.y > this.LINE) return;
    a.trail += Math.hypot(a.x - px, a.y - py);
    if (a.trail < 110) return;
    a.trail = 0;
    const x = a.kind === 'sweep' && a.r >= 50 ? this.w.rng.range(30, W - 30) : a.x;
    this.carry(a.src, x, a.y);
  }

  // ─── 선택지 ────────────────────────────────────────────

  /**
   * 레벨 업 선택지 3장: 가진 무기 레벨 업 / 새 무기 / 강화 / 폭탄 탭이 있으면 기존 탭 증강 약간.
   * 시작 선택지는 손공격·총·포탑·소환수·마법 중 세 갈래를 골라 한 장씩 (플레이 피드백: 선택지는 3개 정도로).
   */
  roll(kind: OfferKind): string[] {
    const rng = this.w.rng;
    if (kind === 'starter') {
      // 시작 무기가 있는 갈래 중 셋 (순서는 갈래 순서대로). 11-08 확장으로 갈래가 15개
      const cats: ArmCategory[] = ATTACK_CATEGORIES.filter((cat) => Object.values(ARMS).some((a) => a.cat === cat && a.starter));
      while (cats.length > 3) cats.splice(rng.int(cats.length), 1);
      return cats.map((cat) => rng.pick(Object.keys(ARMS).filter((id) => ARMS[id].cat === cat && ARMS[id].starter)));
    }
    const weapons = this.owned().filter((id) => ARMS[id].cat !== 'passive');
    const passives = this.owned('passive');
    // 자리 실험: 몸 수가 자리만큼이면 새 무기 대신 합성 카드 확정
    const slotsFull = this.slotsFull();
    // 무기 종류가 100개가 넘어서 한 장씩 같은 무게로 섞으면 가진 무기 레벨 업이 거의 안 나왔다.
    // 그래서 갈래별 전체 무게를 정해 두고 나눠 준다: 레벨 업 1장당 1, 새 무기 전체 max(2, 0.25 × 가진 무기 수),
    // 새 강화 전체 0.8 (보스 보상은 새 마법을 더 자주).
    const ups: string[] = [];
    const newWeapons: string[] = [];
    const newPassives: string[] = [];
    for (const d of ARSENAL) {
      const L = this.lv(d.id);
      if (L >= MAX_LEVEL) continue;
      if (L > 0) {
        // 표와 그릇: 몸 안에 든 무기는 그 몸 용량이 남을 때만 레벨 업 카드
        if (!this.upBlocked(d.id)) ups.push(d.id);
      } else if (ARMS[d.id].fusion) continue;
      // 방벽 · 벽 강화는 벽이 켜졌을 때만 (data/wall.ts)
      else if (WALL_ONLY.has(d.id) && !this.w.wallOn) continue;
      else if (ARMS[d.id].cat === 'passive') {
        if (passives.length < PASSIVE_SLOTS) newPassives.push(d.id);
      } else if (weapons.length < WEAPON_SLOTS && !slotsFull) newWeapons.push(d.id);
    }
    const cand: { id: string; wt: number }[] = [];
    // 판의 주인공 실험 (heroSpread): 최근 몫이 작은 몸에 카드를 더, 큰 몸은 덜
    const shares = this.w.config.heroSpread ? this.feelG.rootShares() : null;
    const heroWt = (r: string): number => {
      if (!shares) return 1;
      const sh = shares.get(r) ?? 0;
      return sh >= HERO_SPREAD.big ? HERO_SPREAD.bigWt : sh < HERO_SPREAD.small ? HERO_SPREAD.smallWt : 1;
    };
    // 융합 짝: 가진 무기의 짝은 새 무기로 훨씬 자주, 짝을 이미 가진 무기의 레벨 업도 더 자주
    const partnerOwned = (id: string) => fusionsOf(id).some((f) => this.lv(f.id) === 0 && f.fusion!.some((x) => x !== id && this.lv(x) > 0));
    const upWt = (id: string) => (partnerOwned(id) && this.lv(id) < FUSE_LEVEL ? 2 : 1);
    if (this.w.isOld('bodycard')) for (const id of ups) cand.push({ id, wt: upWt(id) });
    else {
      // 개선 bodycard (12-03 유저 "합성에 쓴 무기 둘이 따로 뜨는 건 어색"): 합친 무기는 카드 한 장.
      // 고르면 안에서 레벨이 가장 낮은 무기가 오른다 (같으면 몸 쪽). 무게는 안 무기 무게를 더해 몸이 크는 빠르기는 그대로
      const done = new Set<string>();
      for (const id of ups) {
        if (!this.inBody(id)) {
          cand.push({ id, wt: upWt(id) * heroWt(id) });
          continue;
        }
        const r = this.rootOf(id);
        if (done.has(r)) continue;
        done.add(r);
        const ms = this.bodyMembers(r).filter((m) => ups.includes(m));
        const low = ms.reduce((a, b) => (this.lv(b) < this.lv(a) ? b : a));
        cand.push({ id: low, wt: ms.reduce((t, m) => t + upWt(m), 0) * heroWt(r) });
      }
    }
    const newTotal = Math.max(2, 0.25 * weapons.length);
    const each = newTotal / Math.max(1, newWeapons.length);
    for (const id of newWeapons) {
      const boss = kind === 'boss' && ARMS[id].cat === 'magic' ? 4 : 1;
      cand.push({ id, wt: Math.max(each * boss, partnerOwned(id) ? 0.6 : 0) });
    }
    for (const id of newPassives) cand.push({ id, wt: Math.max(0.8 / newPassives.length, partnerOwned(id) ? 0.6 : 0) });
    if (this.hasBomb) {
      for (const d of AUGMENTS) if (d.rarity !== 'prism' && !d.evolution && this.w.augments.isAvailable(d)) cand.push({ id: d.id, wt: 0.05 });
    }
    const out: string[] = [];
    // 갈래 합성 (v5 카드, combineV4.ts OFFER5): 2레벨 넘은 다른 갈래 둘이 있으면 35% 로 한 장 (합성 시험판은 늘 둘).
    // 새 짝(둘 다 아직 안 합친 무기)이 몸에 더하는 것보다 세 배 자주, 맞물리는 짝이 더 자주. 합성을 고른 뒤 레벨 업 두 번은 쉰다
    const lab = !!this.w.config.fusionLab;
    // 합성 문 샘플 (fuseRules.ts): 칸·표·호흡이 열려 있으면 합성 카드 한 장 확정 (추첨·쉼 없음)
    const wire = this.wireOn;
    const gatedCard = !wire && gated(this.fuseRule) ? this.gatedFuseCard() : null;
    if (gatedCard) out.push(gatedCard);
    const resting = !slotsFull && (gated(this.fuseRule) || (kind !== 'start' && this.fuseRest > 0));
    if (resting && !gated(this.fuseRule)) this.fuseRest--;
    const pairs = resting || wire ? [] : this.fuseCandidates();
    // 배선 테스트: 이을 짝이 있으면 잇기 카드 (쉬는 중이 아니면 WIRE.chance)
    if (wire) {
      if (this.wireRest > 0) this.wireRest--;
      else if (this.wirePairs().length > 0 && rng.chance(WIRE.chance)) out.push(WIRE_CARD);
    }
    if (pairs.length > 0 && (lab || slotsFull || rng.chance(this.hero ? HERO.chance : OFFER5.chance))) {
      const wt = (p: [string, string]) =>
        ({ 반응: 3, 무리: 2, 모양: 2, 보통: 1 })[kind4(ARMS[p[0]].cat as never, ARMS[p[1]].cat as never)] * (this.fusion.kids.has(p[0]) ? OFFER5.growWt : OFFER5.freshWt) * heroWt(p[0]);
      for (let i = 0; i < (lab ? 2 : 1) && pairs.length; i++) {
        const p = rng.weighted(pairs, wt);
        if (!p) break;
        out.push(fuseId(p[0], p[1]));
        // 같은 B 를 두 번 내지 않는다
        for (let j = pairs.length - 1; j >= 0; j--) if (pairs[j][1] === p[1] || pairs[j][0] === p[0]) pairs.splice(j, 1);
      }
    }
    // 융합: 재료 둘이 다 FUSE_LEVEL 이상이면 융합 카드를 꼭 한 장 (첫 칸)
    const fusable = wire ? [] : this.fusable();
    if (fusable.length > 0 && out.length < 2) out.push(rng.pick(fusable));
    while (out.length < 3 && cand.length > 0) {
      const c = rng.weighted(cand, (x) => x.wt);
      if (!c) break;
      out.push(c.id);
      cand.splice(cand.indexOf(c), 1);
    }
    // 체감 (G): +3% 도 못 올리는 카드는 다른 후보로 (feelG.ts)
    this.feelG.filter(out, cand);
    for (const fb of FALLBACK_AUGMENTS) {
      if (out.length >= 3) break;
      out.push(fb.id);
    }
    return out;
  }

  /** 무기마다 준 피해 (안에 든 무기는 제 이름으로 따로) */
  readonly dmgBy = new Map<string, number>();
  noteDamage(src: string, d: number): void {
    if (d > 0) this.dmgBy.set(src, (this.dmgBy.get(src) ?? 0) + d);
  }
  /** 판 끝 무기별 피해: 합친 무기는 한 몸(뿌리)으로 묶어 이름은 합친 이름, 많은 순 여덟 (피해 0 인 무기도) */
  damageTable(): { name: string; icons: string; dmg: number }[] {
    const by = new Map<string, number>();
    // 가진 무기(합친 무기는 몸 하나)는 피해가 없어도 0 으로 (놀고 있는 무기도 보이게)
    for (const id of this.owned()) if (ARMS[id].cat !== 'passive' && !this.parent.has(id)) by.set(id, 0);
    for (const [id, d] of this.dmgBy) {
      if (!ARMS[id]) continue;
      const r = this.rootOf(id);
      by.set(r, (by.get(r) ?? 0) + d);
    }
    const members = (r: string): string[] => [r, ...(this.fusion.kids.get(r) ?? []).flatMap(members)];
    return [...by]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([r, d]) => {
        const ms = members(r);
        const kid = this.fusion.kids.get(r)?.[0];
        return { name: kid ? fuseName(r, kid) + (ms.length > 2 ? ` +${ms.length - 2}` : '') : ARMS[r].name, icons: ms.map((m) => ARMS[m].emoji).join(''), dmg: Math.round(d) };
      });
  }

  /** 합성 카드를 고른 뒤 합성 카드를 쉬는 남은 레벨 업 수 (OFFER5.rest) */
  fuseRest = 0;

  // ─── 합성 문 샘플 (src/data/fuseRules.ts) ─────────────────────────

  /** 이 판의 합성 문. 합성 시험판은 늘 지금 규칙 (합성 카드 둘) */
  get fuseRule(): FuseRule {
    return this.w.config.fusionLab || this.w.config.weaponSlots ? 'now' : (this.w.config.fuseRule ?? 'now');
  }
  /** 공격 무기 (합친 무기 안에 든 것도) */
  attackOwned(): string[] {
    return this.owned().filter((id) => ARMS[id].cat !== 'passive');
  }
  /** 반응 도감에서 본 반응 (판 시작 때 세이브 + 이번 판에 합친 것) */
  seenReacts(): Set<string> {
    const s = new Set<string>(this.w.config.reactsSeen ?? []);
    for (const b of this.parent.keys()) s.add(reactName(b));
    return s;
  }
  /** 지금 한 몸에 무기 몇까지: 폭·무기 수·호흡은 둘 (반응 도감 12 를 보면 셋), 표와 그릇은 셋 */
  bodyMaxNow(): number {
    if (this.w.config.heroBody) return this.w.config.heroBody;
    if (this.w.config.weaponSlots) return SLOT_BODY;
    const r = this.fuseRule;
    if (r === 'now') return this.hero ? HERO.body : OFFER5.bodyMax;
    if (r === 'bowl') return GATE.bowlBody;
    return (this.w.config.reactsSeen?.length ?? 0) >= GATE.bodyCodex ? 3 : GATE.body;
  }
  /** 개선 hero (data/fix-hero.ts): 도파민 모드 보통 판 (합성 시험판 · 자리 실험 · 꼬리표 hero 는 빼고) */
  get hero(): boolean {
    const c = this.w.config;
    return !c.fusionLab && !c.weaponSlots && !this.w.isOld('hero');
  }
  /** 자리 실험: 지금 자리 수 (없으면 무한) */
  slotCap(): number {
    const c = this.w.config;
    if (c.armCap) return c.armCap + Math.floor(Math.max(0, this.w.wave - 1) / 5) * (c.armCapPerBoss ?? 0);
    if (!c.weaponSlots) return Number.POSITIVE_INFINITY;
    return c.weaponSlots + Math.floor(Math.max(0, this.w.wave - 1) / 5) * (c.slotsPerBoss ?? 0);
  }
  /** 자리 실험: 공격 무기 몸 수 (합친 무기는 하나) */
  bodyCount(): number {
    return this.owned().filter((id) => ARMS[id].cat !== 'passive' && !this.parent.has(id)).length;
  }
  slotsFull(): boolean {
    return this.bodyCount() >= this.slotCap();
  }
  /** 몸 안 무기 (자기 포함) */
  bodyMembers(root: string): string[] {
    return [root, ...(this.fusion.kids.get(root) ?? []).flatMap((k) => this.bodyMembers(k))];
  }
  /** 표와 그릇: 몸 용량 = A 레벨 + 2, 몸 안 B 레벨 합 */
  bodyCap(root: string): number {
    return this.lv(root) + GATE.capBase;
  }
  bodyLoad(root: string): number {
    return this.bodyMembers(root).slice(1).reduce((t, k) => t + this.lv(k), 0);
  }
  /** 표와 그릇: 몸 안 무기의 레벨 업은 용량이 남을 때만 */
  private upBlocked(id: string): boolean {
    if (this.fuseRule !== 'bowl' || !this.parent.has(id)) return false;
    const r = this.rootOf(id);
    return this.bodyLoad(r) + 1 > this.bodyCap(r);
  }
  /** 합친 무기의 몸이거나 그 안에 든 무기 */
  inBody(id: string): boolean {
    return this.parent.has(id) || this.fusion.kids.has(id);
  }
  /**
   * 개선 bodycard: 레벨 업 카드가 합친 무기 것이면 카드에 보일 것 (이름 = 합친 이름, 무기 = 안 무기 그림, 한 줄 = 이번에 오르는 무기).
   * 합친 무기가 아니거나 꼬리표 bodycard 면 null
   */
  bodyCard(id: string): { name: string; icons: string; line: string } | null {
    if (this.w.isOld('bodycard') || !ARMS[id] || !this.inBody(id)) return null;
    const r = this.rootOf(id);
    const kid = this.fusion.kids.get(r)?.[0];
    if (!kid) return null;
    const ms = this.bodyMembers(r);
    const L = this.lv(id);
    return {
      name: fuseName(r, kid) + (ms.length > 2 ? ` +${ms.length - 2}` : ''),
      icons: ms.map((m) => ARMS[m].emoji).join(''),
      line: `안의 ${ARMS[id].emoji} ${ARMS[id].name} Lv ${L} → ${L + 1}${ms.length > 1 ? ' · 낮은 쪽부터' : ''}`,
    };
  }
  /** 등급 (폭·무기 수): 몸 안 재료 레벨 중 가장 낮은 것 */
  gradeOf(id: string): number {
    const r = this.rootOf(id);
    return Math.min(...this.bodyMembers(r).map((m) => this.lv(m)));
  }
  /** 합친 무기의 B 반응 세기 배율 (샘플 넷 모두, 지금 규칙은 1) */
  gradeMul(id: string): number {
    if (!gated(this.fuseRule)) return 1;
    const r = this.rootOf(id);
    if (!this.fusion.kids.has(r)) return 1;
    return GRADE_MUL[Math.max(1, Math.min(5, this.gradeOf(r)))] ?? 1;
  }
  /** 칸·표: 무엇을 세나 · 지금 수 · 열린 칸 · 남은 칸 · 다음 문턱 (호흡·지금 규칙은 null) */
  gateInfo(): { unit: string; have: number; opened: number; free: number; next: number | null } | null {
    const rule = this.fuseRule;
    const ws = this.attackOwned();
    let unit = '';
    let have = 0;
    let opened = 0;
    let next: number | null = null;
    if (rule === 'width' || rule === 'count') {
      const th = rule === 'width' ? GATE.widthTh : GATE.countTh;
      unit = rule === 'width' ? '갈래' : '무기';
      have = rule === 'width' ? new Set(ws.map((id) => ARMS[id].cat)).size : ws.length;
      opened = th.filter((t) => have >= t).length;
      next = th.find((t) => have < t) ?? null;
    } else if (rule === 'bowl') {
      unit = '무기';
      have = ws.length;
      opened = have >= GATE.bowlFirst ? Math.floor((have - GATE.bowlFirst) / GATE.bowlStep) + 1 : 0;
      next = GATE.bowlFirst + opened * GATE.bowlStep;
    } else return null;
    return { unit, have, opened, free: Math.max(0, opened - this.parent.size), next };
  }
  /** 칸·표·호흡이 열린 합성 카드 하나 (없으면 null) */
  private gatedFuseCard(): string | null {
    const rule = this.fuseRule;
    const rng = this.w.rng;
    const seen = this.seenReacts();
    if (rule === 'breath') {
      const full = this.breathFull();
      if (!full) return null;
      this.breathOffered = full;
      return fuseId(full[0], full[1]);
    }
    const g = this.gateInfo();
    if (!g || g.free <= 0) return null;
    const pairs = this.fuseCandidates();
    if (!pairs.length) return null;
    const wt = (p: [string, string]) =>
      ({ 반응: 3, 무리: 2, 모양: 2, 보통: 1 })[kind4(ARMS[p[0]].cat as never, ARMS[p[1]].cat as never)] *
      (this.fusion.kids.has(p[0]) ? OFFER5.growWt : OFFER5.freshWt) *
      (seen.has(reactName(p[1])) ? 1 : 2);
    const p = rng.weighted(pairs, wt);
    return p ? fuseId(p[0], p[1]) : null;
  }

  // 호흡: 짝(앞 무기 > 다음 무기)마다 같은 적을 이어 친 만큼
  readonly breath = new Map<string, number>();
  private breathAt = new Map<string, number>();
  private lastHit = new Map<number, { src: string; t: number }>();
  private breathOffered: [string, string] | null = null;
  /** 지금 문턱 (판의 몇 번째 합성인가, 몸에 더함은 ×1.5) */
  breathTh(a: string): number {
    const th = GATE.breathTh[Math.min(this.parent.size, GATE.breathTh.length - 1)];
    return th * (this.fusion.kids.has(a) ? 1.5 : 1);
  }
  /** 호흡이 다 찬 짝 가운데 가장 많이 찬 것 (합칠 수 있는 짝만) */
  private breathFull(): [string, string] | null {
    let best: [string, string] | null = null;
    let bv = 1;
    const bodyMax = this.bodyMaxNow();
    for (const [k, v] of this.breath) {
      const [a, b] = k.split('>');
      if (this.lv(a) <= 0 || this.lv(b) <= 0 || this.parent.has(a) || this.parent.has(b) || this.fusion.kids.has(b)) continue;
      if (this.bodySize(a) >= bodyMax) continue;
      if (this.bodyMembers(a).some((m) => ARMS[m].cat === ARMS[b].cat)) continue;
      const r = v / this.breathTh(a);
      if (r >= bv) {
        bv = r;
        best = [a, b];
      }
    }
    return best;
  }
  /** 호흡이 가장 많이 찬 짝 둘 (화면 표시) */
  breathTop(n = 2): { a: string; b: string; fill: number }[] {
    const out: { a: string; b: string; fill: number }[] = [];
    for (const [k, v] of this.breath) {
      const [a, b] = k.split('>');
      if (this.lv(a) <= 0 || this.lv(b) <= 0 || this.parent.has(b) || this.fusion.kids.has(b)) continue;
      out.push({ a, b, fill: Math.min(1, v / this.breathTh(a)) });
    }
    return out.sort((x, y) => y.fill - x.fill).slice(0, n);
  }
  /** 피해가 났다 (World.hitEnemy): 호흡 쌓기 */
  noteHit(e: Enemy, src: string): void {
    // 배선: 갈래 판정이 안 닿는 무기는 몇 번 맞힐 때마다 맞은 적 자리에서 (data/wire.ts fallbackEvery)
    if (this.wireOn && !this.wireMark && this.carried.has(src) && ARMS[src] && wireFallback(ARMS[src])) {
      const every = fallbackEvery(ARMS[src]);
      const n = (this.wireHits.get(src) ?? 0) + 1;
      this.wireHits.set(src, n % every);
      if (n >= every) this.carry(src, e.x, e.y, true);
    }
    if (this.fuseRule !== 'breath' || !ARMS[src] || ARMS[src].cat === 'passive') return;
    const t = this.w.time;
    const prev = this.lastHit.get(e.id);
    this.lastHit.set(e.id, { src, t });
    // 오래된 기록은 버린다 (죽은 적 · 지난 맞힘)
    if (this.lastHit.size > 400) for (const [id, h] of this.lastHit) if (t - h.t > GATE.breathWin) this.lastHit.delete(id);
    if (!prev || t - prev.t > GATE.breathWin) return;
    // 앞 무기는 몸 전체(뿌리)로, 다음 무기는 아직 아무것도 안 합친 무기만
    const a = this.rootOf(prev.src);
    const b = src;
    if (a === b || this.parent.has(b) || this.fusion.kids.has(b) || !ARMS[a] || ARMS[a].cat === ARMS[b].cat) return;
    const key = `${a}>${b}`;
    if ((this.breathAt.get(key) ?? -9) + GATE.breathGap > t) return;
    this.breathAt.set(key, t);
    const ca = CAT4[ARMS[a].cat as keyof typeof CAT4];
    const cb = CAT4[ARMS[b].cat as keyof typeof CAT4];
    let gain = ca && cb && ca.leaves && ca.leaves === cb.seeks ? GATE.breathReact : 1;
    if (!this.seenReacts().has(reactName(b))) gain *= GATE.breathFresh;
    this.breath.set(key, (this.breath.get(key) ?? 0) + gain);
  }
  /** 레벨 업 카드를 골랐다: 호흡 합성 카드를 넘겼으면 그 짝 호흡 절반 */
  offerResolved(choices: readonly string[], chosen: string): void {
    if (this.fuseRule !== 'breath' || !this.breathOffered) return;
    const id = fuseId(this.breathOffered[0], this.breathOffered[1]);
    if (choices.includes(id) && chosen !== id) {
      const k = `${this.breathOffered[0]}>${this.breathOffered[1]}`;
      this.breath.set(k, (this.breath.get(k) ?? 0) / 2);
    }
    this.breathOffered = null;
  }
  /** 후반 체력 (합성한 판만): 지금 규칙은 첫 합성으로 다 켜지는 스위치, 샘플들은 합친 몸 하나마다 */
  lateHpTerm(wave: number): number {
    const C = BALANCE.chaos;
    const late = Math.max(0, wave - C.enemyHpLateFrom);
    if (gated(this.fuseRule)) {
      let bodies = 0;
      for (const r of this.fusion.kids.keys()) if (!this.parent.has(r)) bodies++;
      return GATE.taxPerBody * bodies * late;
    }
    // 개선 fusej: 합성이 덜 뛰는 만큼 합성 뒤 웨이브당 체력 상승도 낮춘다 (data/fix-fusej.ts)
    return (this.w.isOld('fusej') ? C.enemyHpLatePerWave : FUSEJ.latePerWave) * late + C.enemyHpPerFusion * this.parent.size;
  }
  /** 레벨 업 카드 아래 한 줄 (합성 문 샘플) */
  cardNote5(id: string): string | null {
    const rule = this.fuseRule;
    if (!gated(rule)) return null;
    const p = parseFuse(id);
    if (p) {
      const grade = Math.min(this.lv(p[0]), this.lv(p[1]), ...this.bodyMembers(p[0]).map((m) => this.lv(m)));
      if (rule === 'bowl') return `몸 용량 ${this.bodyLoad(p[0]) + this.lv(p[1])}/${this.bodyCap(p[0])} · 등급 ${grade}`;
      if (rule === 'breath') return `같이 싸운 짝 · 호흡이 다 참 · 등급 ${grade}`;
      const g = this.gateInfo();
      return `칸 ${g?.free ?? 0} 중 1 · 등급 ${grade}`;
    }
    const info = ARMS[id];
    if (!info || info.cat === 'passive') return null;
    const owned = this.lv(id) > 0;
    const g = this.gateInfo();
    if (!owned) {
      if (rule === 'width') {
        const cats = new Set(this.attackOwned().map((x) => ARMS[x].cat));
        if (cats.has(info.cat)) return null;
        return g?.next !== null && g?.next !== undefined ? `새 갈래 · 칸까지 ${g.next - g.have}` : '새 갈래';
      }
      if ((rule === 'count' || rule === 'bowl') && g && g.next !== null) return `${rule === 'bowl' ? '표' : '칸'}까지 ${g.next - g.have}종`;
      return null;
    }
    const notes: string[] = [];
    const r = this.rootOf(id);
    if (this.fusion.kids.has(r)) {
      const ls = this.bodyMembers(r).map((m) => this.lv(m));
      const gNow = Math.min(...ls);
      if (this.lv(id) === gNow && ls.filter((l) => l === gNow).length === 1) notes.push(`등급 ${gNow} → ${gNow + 1}`);
    }
    if (rule === 'bowl' && this.fusion.kids.has(id) && !this.parent.has(id)) notes.push(`몸 용량 ${this.bodyCap(id)} → ${this.bodyCap(id) + 1}`);
    return notes.length ? notes.join(' · ') : null;
  }

  /** 합친 무기(몸)에 든 무기 수 (자기 포함) */
  bodySize(id: string): number {
    let n = 1;
    for (const k of this.fusion.kids.get(id) ?? []) n += this.bodySize(k);
    return n;
  }

  /**
   * 갈래 합성 후보 [A, B] (v5 카드, OFFER5): 가진 무기 둘 (다른 갈래, 2레벨 이상).
   * B 는 아직 아무것도 안 합친 무기 하나. A 는 아직 안 합친 무기(새 짝)이거나, 무기 bodyMax 개가 안 된 합친 무기(몸에 더함).
   * 다른 무기 안에 든 무기(사슬)·합친 무기를 통째로 넣기(몸째)는 카드로 안 나온다 (엔진은 그대로 된다: 미리보기·테스트)
   * 몸에 이미 있는 갈래는 또 안 넣는다
   */
  fuseCandidates(limit = 60): [string, string][] {
    // 보통 판은 2레벨부터 (11-13: 3레벨이면 2분 반 동안 합성 카드가 한 번도 안 나왔다)
    const rule = this.fuseRule;
    const need = this.w.config.fusionLab || rule === 'bowl' ? 1 : GATE.need;
    const bodyMax = this.bodyMaxNow();
    const ws = this.owned().filter((id) => ARMS[id].cat !== 'passive' && this.lv(id) >= need && !this.parent.has(id));
    const catsIn = (id: string): Set<string> => {
      const s = new Set<string>([ARMS[id].cat]);
      for (const k of this.fusion.kids.get(id) ?? []) for (const c of catsIn(k)) s.add(c);
      return s;
    };
    // 무기가 많으면 짝이 수만이라 (무기 342개면 11만 짝), 섞어서 앞에서 limit 짝까지만 본다 (고를 땐 한두 장이면 된다)
    const rng = this.w.rng;
    for (let i = ws.length - 1; i > 0; i--) {
      const j = rng.int(i + 1);
      [ws[i], ws[j]] = [ws[j], ws[i]];
    }
    const out: [string, string][] = [];
    for (const a of ws) {
      if (this.bodySize(a) >= bodyMax) continue;
      const inA = catsIn(a);
      for (const b of ws) {
        if (a === b || this.fusion.kids.has(b) || inA.has(ARMS[b].cat)) continue;
        // 개선 rulefix: 버프 주문은 몸이 안 된다 (짝의 무기가 몸인 카드로만 나온다)
        if (this.fusion.order5(a, b)[0] !== a) continue;
        // 표와 그릇: 담을 레벨 합이 몸 용량(A 레벨 + 2)을 넘으면 안 됨
        if (rule === 'bowl' && this.bodyLoad(a) + this.lv(b) > this.bodyCap(a)) continue;
        out.push([a, b]);
        if (out.length >= limit) return out;
      }
    }
    return out;
  }

  /** 합성 시험판: 다른 갈래 무기 여섯을 3레벨로 들고 시작 (갈래는 무작위) */
  startLab(): void {
    const rng = this.w.rng;
    const cats = [...ATTACK_CATEGORIES] as ArmCategory[];
    let n = 0;
    while (n < 6 && cats.length > 0) {
      const cat = cats.splice(rng.int(cats.length), 1)[0];
      const all = Object.keys(ARMS).filter((id) => ARMS[id].cat === cat && !ARMS[id].fusion);
      const starters = all.filter((id) => ARMS[id].starter);
      const pool = starters.length ? starters : all;
      if (!pool.length) continue;
      const id = rng.pick(pool);
      for (let i = 0; i < 3; i++) this.w.augments.acquire(id, this.w);
      n++;
    }
  }

  /** 합성 카드를 골랐다: B 를 A 안에 (v4 극적 반응). 이름이 바로 뜬다 */
  applyFuse(id: string): boolean {
    const p = parseFuse(id);
    // 개선 rulefix: 버프 주문은 늘 재료 쪽 (이름 · 시연도 그 순서로)
    if (p) [p[0], p[1]] = this.fusion.order5(p[0], p[1]);
    // 개선 hero 5: 둘 다 아직 안 합친 무기면 새 몸 (따라잡기 대상)
    const fresh = !!p && !this.fusion.kids.has(p[0]) && !this.fusion.kids.has(p[1]) && !this.parent.has(p[0]) && !this.parent.has(p[1]);
    if (!p || !this.fuse4(p[0], p[1])) return false;
    if (fresh && this.hero) this.catchUp(p[0]);
    this.fusion.drama = true;
    this.fusion.v5 = true;
    this.fusion.announce(p[0], p[1]);
    // 체감 F: 합성 시연 (몸 쿨 0 · 가까운 적에 상태 · 늦으면 한 번 작용) + 조용한 창
    this.fusion.demo5(p[0], p[1]);
    if (!this.w.config.fusionLab && !gated(this.fuseRule)) this.fuseRest = this.hero ? HERO.rest : OFFER5.rest;
    // 호흡: 그 짝은 비우고, 다른 짝은 절반, 안에 든 무기의 호흡은 사라짐
    if (this.fuseRule === 'breath') {
      for (const [k, v] of this.breath) {
        const [x, y] = k.split('>');
        if (x === p[1] || y === p[1] || k === `${p[0]}>${p[1]}`) this.breath.delete(k);
        else this.breath.set(k, v / 2);
      }
    }
    return true;
  }

  /** 개선 hero 5: 새 합친 몸의 안 무기를 다른 합친 몸의 가장 높은 레벨까지 (HERO.catchOff 만큼 낮게) */
  private catchUp(a: string): void {
    const r = this.rootOf(a);
    let top = 0;
    for (const o of this.attackOwned()) {
      const ro = this.rootOf(o);
      if (ro !== r && this.bodyMembers(ro).length > 1) top = Math.max(top, this.lv(o));
    }
    const to = Math.min(MAX_LEVEL, top - HERO.catchOff);
    // 개선 fusej: 무기마다 최대 FUSEJ.catchMax 레벨
    const most = this.w.isOld('fusej') ? MAX_LEVEL : FUSEJ.catchMax;
    for (const m of this.bodyMembers(r)) for (let k = this.lv(m), n = 0; k < to && n < most; k++, n++) this.w.augments.acquire(m, this.w);
  }

  /** 지금 고를 수 있는 융합 (재료 둘이 다 FUSE_LEVEL 이상, 아직 안 가짐) */
  fusable(): string[] {
    return FUSIONS.filter((f) => this.lv(f.id) === 0 && f.fusion!.every((id) => this.lv(id) >= FUSE_LEVEL)).map((f) => f.id);
  }

  // ─── 탭 ────────────────────────────────────────────────

  /** 황금 쿠키를 눌렀으면 그 탭은 쿠키 몫 */
  tryPickup(x: number, y: number): boolean {
    const C = BALANCE.chaos;
    for (let i = 0; i < this.actors.length; i++) {
      const a = this.actors[i];
      if (a.kind !== 'cookie') continue;
      if (dist2(a.x, a.y, x, y) > C.cookieRadius * C.cookieRadius) continue;
      this.actors.splice(i, 1);
      const buffs: Buff[] = ['frenzy', 'clickFrenzy', 'lucky', 'meteor'];
      const buff = buffs[this.w.rng.int(buffs.length)];
      if (buff === 'frenzy') this.frenzy = C.frenzySec;
      else if (buff === 'clickFrenzy') this.clickFrenzy = C.clickFrenzySec;
      else if (buff === 'lucky') this.w.goldenReward();
      else this.startEvent('meteor', 3, true);
      this.w.emit({ type: 'cookie', x: a.x, y: a.y, buff });
      return true;
    }
    return false;
  }

  /** 손공격: 탭한 자리에서 쿨다운이 끝난 손 무기를 전부 쓴다. 하나라도 나갔으면 true */
  onTap(x: number, y: number): boolean {
    const w = this.w;
    let any = !!this.tapRoot?.press(x, y);
    this.fusion.press(x, y);
    for (const id of this.owned('hand')) {
      const spec = ARMS[id];
      if (spec.kind === 'bomb' || this.parent.has(id) || (this.cooldowns.get(id) ?? 0) > 0) continue;
      this.cooldowns.set(id, this.cooldownOf(id));
      any = true;
      const p = this.eff(spec).p;
      const D = this.D * this.dmgMul(spec) * (this.frenzy > 0 ? BALANCE.chaos.frenzyDamage : 1) * (this.fever > 0 ? BALANCE.chaos.feverDamage : 1);
      this.curMul = D / this.D;
      this.curSrc = id;
      this.curDepth = 0;
      // 개선 tcap: 손 무기 하나의 탭 = 공격 한 번
      w.atkScope = w.newAttack();
      if (!(this.fusion.mode === 3 && this.fusion.has(id))) this.tapEffect(spec, p, D, x, y);
      this.carry(id, x, y);
      if (this.wireOn) this.wireFire(id, x, y);
      w.atkScope = 0;
      this.curSrc = '';
      this.curMul = 1;
    }
    if (any) w.taps++;
    return any;
  }

  /** 손 기술 하나가 (x, y) 에서 터진다 (탭, 또는 실려서 열릴 때) */
  tapEffect(spec: WeaponSpec, p: WeaponParams, D: number, x: number, y: number): void {
    const w = this.w;
    const id = spec.id;
    switch (spec.kind) {
      case 'tapZap': {
        const near = w.enemiesNear(x, y, p.radius ?? 110).sort((a, b) => dist2(a.x, a.y, x, y) - dist2(b.x, b.y, x, y));
        const chainId = w.newChain(1);
        for (const e of near.slice(0, (p.count ?? 3) + this.extra)) {
          w.emit({ type: 'bolt', kind: 'lightning', x1: x, y1: y, x2: e.x, y2: e.y });
          w.spawnExplosion({ x: e.x, y: e.y, radius: 18, damage: (p.dmg ?? 2) * D, chainId, source: 'lightning' });
        }
        break;
      }
      case 'tapMine': {
        const max = p.count ?? 4;
        const own = w.mines.filter((m) => m.depth !== undefined);
        if (own.length >= max) w.mines.splice(w.mines.indexOf(own[0]), 1);
        w.addMine({ x, y, radius: (p.radius ?? 48) * this.areaMul, damage: (p.dmg ?? 3) * D, ttl: 15, depth: 1 });
        this.auMineTag();
        break;
      }
      case 'tapSlash':
        w.spawnExplosion({ x, y, radius: p.width ?? 12, damage: (p.dmg ?? 2.5) * D, chainId: w.newChain(1), source: 'tap', tag: { row: true } });
        // 칼선이 화면을 가로질러 쓸고 간다 · 베인 적은 멈칫 (히트스톱)
        if (!w.config.fxOld) this.tapImpact(p, x, y, p.width ?? 12, true);
        break;
      case 'tapZone':
        w.addZone({ x, y, radius: (p.radius ?? 36) * this.areaMul, dps: (p.dps ?? 1) * D, ttl: (p.ttl ?? 2) * this.durMul, chainId: w.newChain(1), source: 'exp' });
        this.add('ring', x, y, { ttl: 0.4, r: (p.radius ?? 36) * this.areaMul, emoji: p.color ?? '#ff8a3c' });
        break;
      case 'tapSnipe': {
        let best: Enemy | null = null;
        for (const e of w.enemiesNear(x, y, p.radius ?? 90)) if (!best || e.hp > best.hp) best = e;
        if (best) {
          w.emit({ type: 'bolt', kind: 'shard', x1: x, y1: w.field.height, x2: best.x, y2: best.y });
          this.hit(best, (p.dmg ?? 8) * D, p, w.newChain(1));
        }
        break;
      }
      case 'tapBoom': {
        const r = (p.radius ?? 50) * this.areaMul;
        if (p.freeze || p.knock) {
          for (const e of w.enemiesNear(x, y, r)) {
            if (p.freeze && !e.def.boss) {
              e.frozen = Math.max(e.frozen, p.freeze);
              e.pack = null;
            }
            if (p.knock) this.push(e, x, y, p.knock);
          }
        }
        this.boom(x, y, r, (p.dmg ?? 1) * D, p, true);
        // 충격 고리 두 겹 · 맞은 적은 멈칫했다가 (히트스톱) 날아간다 · 세게 칠수록 흔들림
        if (!w.config.fxOld) this.tapImpact(p, x, y, r, false);
        else this.add('ring', x, y, { ttl: 0.35, r, emoji: p.freeze ? '#9fe8ff' : '#ffffff' });
        break;
      }
      case 'tapThrow': {
        const a = this.lob('thrown', w.field.width / 2, this.LINE + 20, x, y, 520);
        if (a) {
          a.p = p;
          a.emoji = p.emoji ?? null;
          a.dmg = (p.dmg ?? 3) * D;
        }
        break;
      }
      case 'tapStrike': {
        const width = p.width ?? 22;
        const chainId = w.newChain(1);
        for (const e of [...w.enemies]) if (!e.dead && Math.abs(e.x - x) <= width + e.radius && e.y > 0) this.hit(e, (p.dmg ?? 4) * D, p, chainId);
        this.add('laser', x, 0, { ttl: 0.35, r: width, emoji: '#fff7a8', n: -1 });
        w.emit({ type: 'bolt', kind: 'lightning', x1: x, y1: 0, x2: x, y2: y });
        break;
      }
      case 'tapMissiles': {
        const n = (p.count ?? 3) + this.extra;
        for (let i = 0; i < n; i++) {
          const old = !!w.config.fxOld;
          // 미사일 손: 방어선 아래에서 위로 부채꼴, 조금씩 늦게 → 뻗다가 누른 자리 가까운 적에게
          const ang = old ? -Math.PI / 2 + (i - 1) * 0.5 : -Math.PI / 2 + w.rng.range(-MISSILE.fan, MISSILE.fan);
          const delay = old ? 0 : i * 0.05 * w.rng.range(MISSILE.gapMin, MISSILE.gapMax) + w.rng.range(0, MISSILE.jitter);
          const a = this.bullet(id, w.field.width / 2 + (i - (n - 1) / 2) * 22, this.LINE + 10, ang, p, (p.dmg ?? 2) * D, 600, delay);
          if (a && !old && !w.isOld('mhand')) {
            // 개선 mhand: 누른 자리 (첫 발은 한가운데, 나머지는 둘레에 흩어) 로 날아가 그 자리에서 터진다
            const r = i === 0 ? 0 : MHAND.spread * Math.sqrt(w.rng.range(0.3, 1));
            const q = w.rng.range(0, Math.PI * 2);
            a.tx = x + Math.cos(q) * r;
            a.ty = y + Math.sin(q) * r;
            a.tag |= TAG_POINT;
            a.ttl = MHAND.maxFly;
          } else if (a) {
            a.tx = x;
            a.ty = y;
            if (!old) this.launchMissile(a, 600);
          }
        }
        break;
      }
      case 'tapPull':
        this.add('vortex', x, y, { ttl: p.ttl ?? 1.2, r: p.radius ?? 90, p, dmg: (p.dmg ?? 3) * D });
        break;
      case 'tapRain':
        for (let i = 0; i < (p.count ?? 8) + 2 * this.extra; i++) {
          const tx = x + w.rng.range(-50, 50);
          const ty = y + w.rng.range(-50, 50);
          this.add('faller', tx + w.rng.range(-20, 20), -30 - i * 25, { tx, ty, ttl: 4, p, emoji: p.emoji ?? '🪙', dmg: (p.dmg ?? 1.5) * D });
        }
        break;
    }
  }

  /** 피버·프렌지는 폭탄 탭을 키우고, 클릭 프렌지는 쏘자마자 게이지를 채운다 */
  onFire(s: Shot): void {
    const C = BALANCE.chaos;
    if (this.fever > 0) {
      s.damage *= C.feverDamage;
      s.radius *= C.feverRadius;
      if (s.depth > 0) s.depth++;
    }
    if (this.frenzy > 0) s.damage *= C.frenzyDamage;
    if (this.clickFrenzy > 0) s.gaugeAfter = 1;
  }

  gaugeRateMul(): number {
    return this.fever > 0 ? BALANCE.chaos.feverGauge : 1;
  }

  xpMul(): number {
    return BALANCE.chaos.xpMul * (1 + 0.2 * this.lv('arm_xp'));
  }

  onKill(e: Enemy): void {
    this.heat++;
    if (this.fusion.active) this.fusion.kill(e);
    // 정령이 있으면 처치한 적의 혼이 아무 정령에게나 빨려 간다 (정령은 혼을 모아 터진다)
    let drones = 0;
    let souls = 0;
    let near: Actor | null = null;
    for (const a of this.actors) {
      if (a.kind === 'drone') {
        // 실린 정령은 가까이(160)에서 죽은 적의 혼을 먼저 받는다
        if (a.tag & TAG_MINI) {
          if (!near && dist2(a.x, a.y, e.x, e.y) < 160 * 160) near = a;
        } else drones++;
      } else if (a.kind === 'soul') souls++;
    }
    if (souls >= MAX_SOULS) return;
    if (near) {
      const s = this.add('soul', e.x, e.y, { ttl: 3, n: near.id });
      if (s) s.emoji = this.eff(ARMS[near.src]).p.color ?? '#b4a0ff';
      return;
    }
    if (drones === 0) return;
    let pick = this.w.rng.int(drones);
    for (const a of this.actors) {
      if (a.kind !== 'drone' || a.tag & TAG_MINI) continue;
      if (pick-- === 0) {
        const s = this.add('soul', e.x, e.y, { ttl: 3, n: a.id });
        if (s) s.emoji = this.eff(ARMS[a.src]).p.color ?? '#b4a0ff';
        break;
      }
    }
  }

  get areaMul(): number {
    return 1 + 0.1 * this.lv('arm_area');
  }

  get durMul(): number {
    return 1 + 0.15 * this.lv('arm_duration');
  }

  // ─── 매 스텝 ───────────────────────────────────────────

  update(dt: number): void {
    const C = BALANCE.chaos;
    const w = this.w;
    // 개선 sig: 출혈 · 독 · 시한폭탄 · 메아리 · 대전
    this.sig.update(dt);
    // 벽 보강 · 벽 수리 (벽 강화): 최대 체력 맞추기 · 초당 회복
    if (w.wallOn) w.refreshWallMax();
    if (w.wallOn && w.life > 0) {
      const m = this.lv('arm_wl_mend');
      if (m > 0) w.life = Math.min(w.stats.maxLife, w.life + WALL_UP.mendPer * m * dt);
    }
    this.heat *= Math.pow(0.5, dt / C.heatHalfSec);
    this.frenzy = Math.max(0, this.frenzy - dt);
    this.clickFrenzy = Math.max(0, this.clickFrenzy - dt);
    const luck = this.lv('arm_luck');
    if (this.fever > 0) {
      this.fever -= dt;
      if (this.fever <= 0) {
        this.fever = 0;
        w.emit({ type: 'fever', on: false });
      }
    } else {
      this.feverCooldown = Math.max(0, this.feverCooldown - dt);
      if (this.heat >= C.feverThreshold * (1 - 0.1 * luck) && this.feverCooldown <= 0) {
        this.fever = C.feverSec;
        this.feverCooldown = C.feverCooldownSec + C.feverSec;
        w.emit({ type: 'fever', on: true });
      }
    }
    if (!w.config.sandbox && w.wave >= C.cookieFromWave) {
      this.cookieTimer -= dt * (1 + 0.4 * luck);
      if (this.cookieTimer <= 0) {
        this.cookieTimer = C.cookieEverySec;
        this.add('cookie', w.rng.range(50, w.field.width - 50), w.rng.range(140, this.LINE - 140), { ttl: C.cookieSec });
      }
    }
    this.tapRoot?.update(dt);
    for (const [id, t] of this.cooldowns) this.cooldowns.set(id, t - dt);
    const [cap, rate] = this.wireOn ? [WIRE.cap, WIRE.rate] : [LINK.cap, LINK.rate];
    for (const [id, t] of this.carryTokens) if (t < cap) this.carryTokens.set(id, Math.min(cap, t + dt * rate));
    this.layoutMounts();
    this.updateCharmed(dt);
    this.updateWeapons();
    this.updateGate();
    for (let i = this.actors.length - 1; i >= 0; i--) {
      const a = this.actors[i];
      // 무기 빠르기 (data/fx-pace.ts): 지나가는 물체는 제 시간만 느리게
      const adt = w.config.paceOld ? dt : dt * (PACE.kinds[a.kind] ?? 1);
      a.t += adt;
      if (a.t < 0) continue;
      // 움직이는 동안 새로 생기는 물체는 이 무기·깊이를 물려받는다 (합성이 나를 때 쓴다)
      this.curSrc = a.src;
      this.curDepth = a.depth;
      this.curActor = a;
      // 개선 tcap: 물체 하나가 이 스텝에 친 것 = 공격 한 번. 지나가며 한 번씩 치는 것 (돌격 · 쓸기 · 기관차 · 꿰뚫는 탄 · 퍼지는 고리) 은 사는 동안 한 번
      if (a.hits) w.atkScope = a.atk ??= -w.newAttack();
      else w.atkScope = w.newAttack();
      const px = a.x;
      const py = a.y;
      const alive = this.step(a, adt);
      if (alive && a.tag & TAG_TRAIL) this.trailStep(a, px, py);
      const fused = this.fusion.active && this.fusion.has(a.src);
      if (alive && fused && MOVERS.has(a.kind)) this.fusion.moved(a, px, py);
      // 갈래 약속: 달리는 것은 무엇이든 끝에 닿으면 '끝' (핀볼 등이 다시 달리게 할 수 있다)
      if ((!alive || a.t >= a.ttl) && fused && MOVERS.has(a.kind) && this.fusion.edge(a.src, a)) continue;
      if (!alive || a.t >= a.ttl) {
        if (fused) this.fusion.removed(a);
        if (a.atk) w.endAttack(a.atk);
        const j = this.actors.indexOf(a);
        if (j >= 0) this.actors.splice(j, 1);
      }
    }
    this.curSrc = '';
    this.curDepth = 0;
    this.curActor = null;
    w.atkScope = 0;
    this.fusion.update(dt);
    w.atkScope = 0;
  }

  // ─── 자리 ──────────────────────────────────────────────

  /**
   * 무기 자리: 얻은 순서대로 방어선 바로 뒤 한 줄에 가운데부터 좌우로 가지런히 (한 줄 10칸), 넘치면 방어선 위로 한 줄씩.
   * 플레이 피드백: 총은 벽, 포탑은 아래, 마법은 자리 없음… 으로 제각각이라 이상했다. 손공격·강화만 자리가 없다.
   */
  private layoutMounts(): void {
    const W = this.w.field.width;
    const perRow = 10;
    const gap = (W - 24) / (perRow - 1);
    const m = new Map<string, Mount>();
    let i = 0;
    for (const id of this.owned()) {
      const spec = ARMS[id];
      if (spec.cat === 'hand' || spec.cat === 'passive') continue;
      // 합친 무기 안에 든 무기(v2)는 자리를 남겨 둔다: 합친 무기가 그 자리에서도 쏜다
      if (this.parent.has(id) && !this.fusion.isKid(id)) continue;
      const row = Math.floor(i / perRow);
      const y = row === 0 ? this.LINE + 16 : this.LINE - 14 - (row - 1) * 30;
      const gun = (spec.kind === 'gun' || spec.kind === 'beam') && !!spec.p.look;
      // 가운데부터 좌우로 번갈아 채운다 (첫 무기가 구석에 있으면 반대편이 사거리 밖이었다)
      const col = CENTER_OUT[i % perRow];
      m.set(id, { x: 12 + col * gap, y, wall: gun ? 1 : 0 });
      i++;
    }
    this.mounts = m;
  }

  /** 무기를 눌렀으면 그 무기 정보·사거리를 잠깐 보여 주고 탭은 거기서 끝 (같은 걸 또 누르면 닫힘) */
  trySelect(x: number, y: number): boolean {
    let best: string | null = null;
    let bd = 17 * 17;
    for (const [id, m] of this.mounts) {
      // 합친 무기 안에 든 무기의 자리는 안 보이므로 못 누른다 (합친 무기 자리를 누르면 한 몸 전체)
      if (this.fusion.mode === 4 && this.parent.has(id)) continue;
      const d = dist2(x, y, m.x, m.y);
      if (d < bd) {
        bd = d;
        best = id;
      }
    }
    // 개선 explain: 무기 아닌 곳을 누르면 설명 카드를 닫는다 (탭은 그대로 공격, 판은 안 멈춤)
    if (!best && !this.w.isOld('explain')) this.selected = null;
    if (!best) return false;
    if (this.selected && this.selected.id === best && this.selected.until > this.w.time) this.selected = null;
    else this.selected = { id: best, until: this.w.time + 3 };
    return true;
  }

  mountOf(id: string): Mount | undefined {
    return this.mounts.get(id);
  }

  /** 그리기용: 자리 있는 무기 전부 */
  allMounts(): { id: string; m: Mount }[] {
    return [...this.mounts].map(([id, m]) => ({ id, m }));
  }

  // ─── 자동 무기 ─────────────────────────────────────────

  private updateWeapons(): void {
    for (const id of this.owned()) {
      const spec = ARMS[id];
      if (spec.cat === 'hand' || spec.cat === 'passive') continue;
      // 개선 tcap: 무기 하나가 이번에 쏜 것 = 공격 한 번
      this.w.atkScope = this.w.newAttack();
      // 합친 무기 안에 든 무기(v2): 적이 방어선 가까이 오면 제 자리에서 느리게 직접 지킨다 (막는 쪽이 비지 않게)
      const guard = this.parent.has(id) && this.fusion.isKid(id) && this.fusion.mode === 2;
      // v3: 안에 든 무기의 자리는 합친 새 무기의 전초가 된다. 적이 방어선 가까이 오면 새 무기가 그 자리에서도 쏜다
      if (this.parent.has(id) && this.fusion.mode === 3 && this.fusion.isKid(id)) {
        const m = this.mounts.get(id);
        const root = this.rootOf(id);
        const R = ARMS[root];
        if (m && R && (this.cooldowns.get(`g3:${id}`) ?? 0) <= 0 && this.inZone(undefined, V2.guardRange).length) {
          this.curSrc = root;
          this.curDepth = 0;
          this.curMul = this.dmgMul(R);
          this.curRange = this.rangeOf(R);
          this.slotOverride = m;
          const ok = R.cat === 'hand' || R.kind === 'drone' || R.kind === 'beam' || R.kind === 'zap' ? false : this.fire(R);
          this.slotOverride = null;
          this.curMul = 1;
          this.curRange = DEFAULT_RANGE;
          this.cooldowns.set(`g3:${id}`, ok ? this.cooldownOf(root) * V2.guardCd : 0.3);
        }
        continue;
      }
      if (this.parent.has(id) && !guard) continue;
      // 정령은 합쳐도 하나가 남아 자리를 돈다 (혼을 모으는 몸)
      if (guard && spec.kind === 'drone') {
        this.keepDrones(spec, 1);
        continue;
      }
      if (guard && (spec.kind === 'beam' || spec.kind === 'zap' || !this.inZone(undefined, V2.guardRange).length)) {
        if ((this.cooldowns.get(id) ?? 0) <= 0) this.cooldowns.set(id, 0.2);
        continue;
      }
      if (this.fusion.active && this.fusion.blocks(id)) continue;
      this.curSrc = id;
      this.curDepth = 0;
      if (spec.kind === 'drone') {
        this.keepDrones(spec);
        continue;
      }
      if (spec.kind === 'beam' || spec.kind === 'zap') {
        this.keepRays(spec);
        continue;
      }
      const left = this.cooldowns.get(id);
      if (left === undefined) {
        // 얻자마자 처음 한 번은 금방
        this.cooldowns.set(id, Math.min(0.8, this.cooldownOf(id)));
        continue;
      }
      if (left > 0) continue;
      this.curMul = this.dmgMul(spec);
      this.curRange = this.rangeOf(spec);
      if (spec.cat === 'magic') {
        // 주문: 마법진을 먼저 띄우고 CAST_SEC 뒤 발동 (step 'cast'). 대상이 없으면 조금 뒤 다시 본다
        const spot = this.pickTarget('dense', undefined, this.curRange);
        if (spot) {
          const a = this.add('cast', spot.x, spot.y, { ttl: CAST_SEC });
          if (a) a.src = id;
        }
        this.cooldowns.set(id, spot ? this.cooldownOf(id) : 0.2);
        this.curMul = 1;
        this.curRange = DEFAULT_RANGE;
        continue;
      }
      // 합친 무기: 자기 자리와 안에 든 무기들이 지키던 자리를 돌아가며 쏜다
      if (this.fusion.active && this.fusion.has(id) && this.fusion.mode !== 4) {
        const slots = this.fusion.slotsOf(id).map((s) => this.mounts.get(s)).filter((m): m is Mount => !!m);
        const turn = (this.slotTurn.get(id) ?? 0) + 1;
        this.slotTurn.set(id, turn);
        this.slotOverride = slots.length ? slots[turn % slots.length] : null;
      }
      const fired = this.fire(spec);
      this.slotOverride = null;
      // 사거리 안에 적이 없어서 못 쐈으면 조금 뒤 다시 본다
      this.cooldowns.set(id, fired ? this.cooldownOf(id) * (guard ? V2.guardCd : 1) : 0.2);
      if (fired) this.lvfixCarry(spec, left, guard);
      if (fired && this.wireOn) this.wireFire(id);
      this.curMul = 1;
      this.curRange = DEFAULT_RANGE;
    }
    this.curSrc = '';
    this.w.atkScope = 0;
  }

  /** 무기 한 번 쓰기. 쏠 대상이 없으면 false */
  fire(spec: WeaponSpec): boolean {
    const w = this.w;
    const p = this.eff(spec).p;
    const D = this.D * this.curMul;
    const range = this.curRange;
    const mount = this.link?.at ?? this.slotOverride ?? this.mounts.get(spec.id);
    const from = mount ?? { x: w.field.width / 2, y: this.LINE - 12, wall: 0 };
    // v3 융합: 이 무기의 원래 피해는 B 가 된 그것이 대신한다
    const m3 = this.fusion.mode === 3 && this.fusion.has(spec.id);
    switch (spec.kind) {
      case 'wall':
        return this.fireWall(spec, p, D);
      case 'gun': {
        const t = this.pickTarget(p.target ?? 'front', mount, range);
        if (!t) return false;
        const ang = Math.atan2(t.y - from.y, t.x - from.x);
        this.aim.set(spec.id, ang);
        this.firedAt.set(spec.id, w.time);
        const muzzle = mount && mount.wall !== 0 ? (p.look?.len ?? 12) + (p.look?.body ?? 10) / 2 : 6;
        const mx = from.x + Math.cos(ang) * muzzle;
        const my = from.y + Math.sin(ang) * muzzle;
        const shots = p.burst ?? 1;
        const count = (p.count ?? 1) + ((p.count ?? 1) > 1 ? this.extra : 0);
        const nShots = shots + (shots > 1 ? this.extra : 0);
        const missile = !!p.homing && !w.config.fxOld;
        for (let b = 0; b < nShots; b++) {
          for (let i = 0; i < count; i++) {
            let a = ang + (p.spread ?? 0) * (count > 1 ? i / (count - 1) - 0.5 : w.rng.range(-0.5, 0.5));
            let delay = b * BURST_GAP;
            if (missile) {
              // 미사일: 부채꼴 안 아무 방향 · 발사 시간도 조금씩 다르게
              const fan = nShots * count > 1 ? MISSILE.fan : MISSILE.fanSingle;
              a = ang + w.rng.range(-fan, fan);
              delay = b * BURST_GAP * w.rng.range(MISSILE.gapMin, MISSILE.gapMax) + w.rng.range(0, MISSILE.jitter);
            } else if (nShots > 1 && !w.config.fxOld) a += w.rng.range(-BURST_JIT.ang, BURST_JIT.ang);
            const bl = this.bullet(spec.id, mx, my, a, p, (p.dmg ?? 1) * D, range, delay);
            if (bl && missile) this.launchMissile(bl, range);
            else if (bl && p.homing) bl.target = t;
            if (bl && !missile && nShots > 1 && !w.config.fxOld) {
              const k = 1 + w.rng.range(-BURST_JIT.speed, BURST_JIT.speed);
              bl.vx *= k;
              bl.vy *= k;
            }
            if (bl && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, bl);
            if (bl && m3) this.fusion.shape3(spec.id, bl);
          }
        }
        w.emit({ type: 'gunFire', x: mx, y: my, angle: ang, big: (p.dmg ?? 1) >= 3 || !!p.boom });
        return true;
      }
      case 'lob': {
        // 포격: 자리에서 artyMinRange 안쪽(방어선 가까이 온 적)은 못 친다. 먼 뒷줄 무리를 친다
        // 실린 포격(link)은 가까워도 친다
        const min = spec.cat === 'turret' && !this.link ? BALANCE.chaos.artyMinRange : 0;
        const t = this.pickTarget(p.target ?? 'dense', mount, range, min);
        if (!t) return false;
        const n = (p.count ?? 1) + this.extra;
        for (let i = 0; i < n; i++) {
          const tt = i === 0 ? t : this.pickTarget('random', mount, range, min) ?? t;
          // 여러 발: 한꺼번에 말고 조금씩 늦게 · 빠르기(포물선 높이)도 조금씩 다르게
          const old = !!w.config.fxOld;
          const a = this.lob('thrown', from.x, from.y - 8, tt.x, tt.y, (p.speed ?? 480) * (old || n < 2 ? 1 : w.rng.range(0.88, 1.12)));
          if (a && !old && i > 0) a.t = -i * VOLLEY_GAP * w.rng.range(0.7, 1.3);
          if (a) {
            a.p = p;
            a.emoji = p.emoji ?? null;
            a.dmg = (p.dmg ?? 2) * D;
            a.src = spec.id;
            if (this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, a);
          }
        }
        return true;
      }
      case 'column': {
        // 개선 floor: 기둥은 세로줄에 적이 가장 많은 곳
        const t = this.flColumn(p, range) ?? this.pickTarget('dense', undefined, range);
        if (!t) return false;
        const old = !!w.config.fxOld;
        // 조준선을 COLUMN.aim 초 띄운 뒤 내리꽂는다 (cd = 조준 시간, 0 이면 예전)
        const col = this.add('laser', t.x, 0, { ttl: old ? 0.5 : COLUMN.aim + COLUMN.hold, r: p.width ?? 20, dmg: (p.dmg ?? 4) * D, ty: this.LINE - range });
        if (col && !old) col.cd = COLUMN.aim;
        return true;
      }
      case 'strikes': {
        if (!w.config.fxOld) {
          // 한 줄기씩 시차를 두고, 떨어지기 전 맡은 적 발밑에 예고점 (storm n=1 이 따라가다 STRIKE.warn 뒤 내리친다)
          const pool = this.inZone(mount, range);
          if (!pool.length) return false;
          const n = (p.count ?? 2) + this.extra;
          const left = [...pool];
          let delay = 0;
          for (let i = 0; i < n; i++) {
            const e = left.length ? left.splice(w.rng.int(left.length), 1)[0] : pool[w.rng.int(pool.length)];
            if (i > 0) delay += STRIKE.gap * w.rng.range(STRIKE.jitMin, STRIKE.jitMax);
            const s = this.add('storm', e.x, e.y, { ttl: STRIKE.warn, n: 1, p, dmg: (p.dmg ?? 2) * D, r: (p.width ?? 14) + 2 });
            if (s) {
              s.target = e;
              s.t = -delay;
            }
          }
          return true;
        }
        let any = false;
        const chainId = w.newChain(1);
        for (let i = 0; i < (p.count ?? 2) + this.extra; i++) {
          const e = this.pickTarget('random', mount, range);
          if (!e) break;
          any = true;
          w.emit({ type: 'bolt', kind: 'lightning', x1: e.x + w.rng.range(-15, 15), y1: 0, x2: e.x, y2: e.y });
          this.boom(e.x, e.y, (p.width ?? 14) + 2, (p.dmg ?? 2) * D, p, false, chainId);
        }
        return any;
      }
      case 'frostArea': {
        const t = this.pickTarget('dense', mount, range);
        if (!t) return false;
        const r = (p.radius ?? 55) * this.areaMul;
        const chainId = w.newChain(1);
        for (const e of m3 ? [] : w.enemiesNear(t.x, t.y, r)) {
          if (!e.def.boss) {
            e.frozen = Math.max(e.frozen, p.freeze ?? 2);
            e.pack = null;
          }
          this.hit(e, (p.dmg ?? 0.5) * D, p, chainId);
        }
        // 무기별 연출 (artfx): 타르 · 빙판 · 눈밭은 제 색 고리 + 얼린 시간 동안 바닥 자국
        const pfx = w.isOld('artfx') ? undefined : PATCH_FX[spec.id];
        this.add('ring', t.x, t.y, { ttl: 0.5, r, emoji: pfx ? PATCH_RING[pfx] : '#9fe8ff' });
        if (pfx) this.add('patch', t.x, t.y, { ttl: clamp(p.freeze ?? 2, PATCH_TTL.min, PATCH_TTL.max), r });
        this.fieldMark(spec.id, t.x, t.y, r, p.freeze ?? 2);
        if (this.fusion.active) this.fusion.zone(spec.id, t.x, t.y, r, Math.max(3, p.freeze ?? 2));
        return true;
      }
      case 'zoneAt': {
        const t = this.pickTarget('dense', mount, range);
        if (!t) return false;
        const r = (p.radius ?? 40) * this.areaMul;
        // 탑에서 포물선 탄이 날아가 떨어진 자리에서 퍼진다 (step 'ring' · stepShell)
        if (!w.config.fxOld && this.zoneShell(spec.id, p, from, t, r, (p.dps ?? 1) * D * (m3 ? keepOf(spec.cat) : 1), (p.ttl ?? 3) * this.durMul)) return true;
        w.addZone({ x: t.x, y: t.y, radius: r, dps: (p.dps ?? 1) * D * (m3 ? keepOf(spec.cat) : 1), ttl: (p.ttl ?? 3) * this.durMul, chainId: w.newChain(1), source: 'exp' });
        this.add('ring', t.x, t.y, { ttl: 0.4, r, emoji: p.color ?? '#ff8a3c' });
        this.fieldMark(spec.id, t.x, t.y, r, (p.ttl ?? 3) * this.durMul);
        if (this.fusion.active) this.fusion.zone(spec.id, t.x, t.y, r, (p.ttl ?? 3) * this.durMul);
        return true;
      }
      case 'saw': {
        const t = this.pickTarget('random', mount, range);
        if (!t) return false;
        const old = !!w.config.fxOld;
        for (let i = 0; i < (p.count ?? 1) + this.extra; i++) {
          // 다듬기 2차: 0.1초 간격 · ±20° 로 흩어 던지고, 날며 안 벤 가까운 적을 쫓다 끝에 돌아온다 (sawSteer)
          const ang = Math.atan2(t.y - from.y, t.x - from.x) + (old ? i * 0.6 : w.rng.range(-SAW.spread, SAW.spread));
          const speed = p.speed ?? 260;
          const sw = this.add('saw', from.x, from.y - 10, { vx: Math.cos(ang) * speed, vy: Math.sin(ang) * speed, ttl: (p.ttl ?? 5) * this.durMul, p, dmg: (p.dmg ?? 1.5) * D, hits: true, r: range });
          if (sw && !old) {
            sw.t = -i * SAW.gap;
            this.sawLaunch(sw, t);
          }
          if (sw && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, sw);
        }
        return true;
      }
      case 'pullAt': {
        const t = this.pickTarget('dense', mount, range);
        if (!t) return false;
        this.add('vortex', t.x, t.y, { ttl: p.ttl ?? 1.2, r: (p.radius ?? 100) * this.areaMul, p, dmg: m3 ? 0 : (p.dmg ?? 2) * D });
        if (spec.cat === 'field') this.fieldMark(spec.id, t.x, t.y, (p.radius ?? 100) * this.areaMul, p.ttl ?? 1.2);
        if (spec.cat === 'field' && this.fusion.active) this.fusion.zone(spec.id, t.x, t.y, (p.radius ?? 100) * this.areaMul, Math.max(3, p.ttl ?? 1.2));
        if (spec.cat === 'magic') w.emit({ type: 'magic', id: spec.id, x: t.x, y: t.y });
        return true;
      }
      case 'bubble': {
        const t = this.pickTarget('dense', mount, range);
        if (!t) return false;
        const a = this.add('bubble', t.x, t.y, { ttl: (p.ttl ?? 2) * this.durMul, r: (p.radius ?? 50) * this.areaMul, p, dmg: m3 ? 0 : (p.dmg ?? 3) * D, grabbed: true });
        if (a) for (const e of w.enemiesNear(t.x, t.y, a.r)) if (!e.def.boss) a.grabbed!.push(e);
        if (a) this.fieldMark(spec.id, t.x, t.y, a.r, a.ttl);
        if (a && this.fusion.active) this.fusion.zone(spec.id, t.x, t.y, a.r, Math.max(3, a.ttl));
        return true;
      }
      case 'pulse': {
        const r = range;
        const near = w.enemiesNear(from.x, from.y, r);
        // 합친 음파는 맞을 적이 없어도 울린다 (실린 것이 고리를 탄다)
        if (near.length === 0 && !this.fusion.has(spec.id)) return false;
        if (m3) {
          const chainId3 = w.newChain(1);
          // 먼저 그것이 B 가 되고 (적이 있던 자리에), 그다음 음파답게 얼리고 민다
          for (const e of near.slice(0, 6)) this.fusion.act3(spec.id, e.x, e.y, e, null);
          for (const e of near) {
            if (e.dead) continue;
            if (p.freeze && !e.def.boss) e.frozen = Math.max(e.frozen, p.freeze);
            this.hit(e, (p.dmg ?? 0.8) * D * keepOf('sound'), p, chainId3);
            if (p.knock && !e.dead) this.push(e, from.x, from.y, p.knock * 0.6);
          }
          if (w.config.fxOld) this.add('ring', from.x, from.y, { ttl: 0.5, r, emoji: p.color ?? '#ffd36b' });
          else this.add('ring', from.x, from.y, { ttl: WAVE.grow + 2 * WAVE.echo + WAVE.tail, r, emoji: p.color ?? '#ffd36b', n: RING.wave, p });
          return true;
        }
        // 퍼지는 고리가 닿는 순간 맞는다 (step 'ring' · stepWave). 물체가 꽉 차서 못 만들면 예전처럼 한꺼번에
        const wave = w.config.fxOld ? null : this.add('ring', from.x, from.y, { ttl: WAVE.grow + 2 * WAVE.echo + WAVE.tail, r, emoji: p.color ?? '#ffd36b', n: RING.wave, p, dmg: (p.dmg ?? 0.8) * D, hits: true });
        if (!wave) {
          const chainId = w.newChain(1);
          for (const e of near) {
            if (p.freeze && !e.def.boss) e.frozen = Math.max(e.frozen, p.freeze);
            this.hit(e, (p.dmg ?? 0.8) * D, p, chainId);
            if (p.knock && !e.dead) this.push(e, from.x, from.y, p.knock);
          }
          this.add('ring', from.x, from.y, { ttl: 0.5, r, emoji: p.color ?? '#ffd36b' });
        }
        if (this.carried.has(spec.id)) {
          const first = [...near].sort((a, b) => dist2(a.x, a.y, from.x, from.y) - dist2(b.x, b.y, from.x, from.y)).slice(0, 2);
          for (const e of first) this.carry(spec.id, e.x, e.y);
        }
        if (this.fusion.active) this.fusion.pulse(spec.id, from.x, from.y, r, [...near]);
        return true;
      }
      case 'spell': {
        // 주문: 피해 말고 규칙을 바꾼다
        const C = BALANCE.chaos;
        const n = (p.count ?? 1) + this.extra;
        const dur = (p.ttl ?? 3) * this.durMul;
        const pool = this.inZone(undefined, range).filter((e) => !e.def.boss);
        this.lastSpell = [];
        switch (p.spell) {
          case 'stop':
            // 시간 정지: 사거리 안 적 전부 멈춤 (얼림과 달리 피해 배율 없음)
            if (pool.length === 0) return false;
            for (const e of pool) {
              e.held = Math.max(e.held, dur);
              e.pack = null;
            }
            this.lastSpell = pool;
            w.emit({ type: 'shake', power: 0.2 });
            if (!w.config.fxOld) this.noteSpell('stop', pool, [], dur, range);
            break;
          case 'poly':
          case 'charm': {
            // 변이: 아주 느리고 받는 피해 ×2 / 매혹: 잠깐 우리 편 (거슬러 올라가며 부딪친 적을 친다)
            if (pool.length === 0) return false;
            const picks = [...pool].sort((a, b) => b.y - a.y).slice(0, n);
            this.lastSpell = picks;
            for (const e of picks) {
              e.pack = null;
              if (p.spell === 'poly') e.poly = Math.max(e.poly, dur);
              else e.charm = dur;
              this.add('ring', e.x, e.y, { ttl: 0.4, r: 16, emoji: p.spell === 'poly' ? '#b4a0ff' : '#ff6fb5' });
            }
            if (!w.config.fxOld) this.noteSpell(p.spell, picks, [], dur, range);
            break;
          }
          case 'recall': {
            // 되돌리기: 앞줄 적을 화면 위쪽으로 순간이동 (시간을 번다)
            if (pool.length === 0) return false;
            const picks = [...pool].sort((a, b) => b.y - a.y).slice(0, n);
            this.lastSpell = picks;
            for (const e of picks) {
              this.add('ring', e.x, e.y, { ttl: 0.4, r: 18, emoji: '#9fd8ff' });
              e.pack = null;
              e.kx = e.ky = 0;
              e.y = w.rng.range(40, 120);
              this.add('ring', e.x, e.y, { ttl: 0.4, r: 18, emoji: '#9fd8ff' });
            }
            if (!w.config.fxOld) this.noteSpell('recall', picks, [], dur, range);
            break;
          }
          case 'clone': {
            // 분신: 가진 무기 n 개가 dur 초 동안 두 배로 자주 쓴다
            const mine = this.owned().filter((id) => {
              const c = ARMS[id].cat;
              return c !== 'passive' && c !== 'magic' && c !== 'hand' && !this.parent.has(id) && (this.cloned.get(id) ?? -1) < w.time;
            });
            if (mine.length === 0) return false;
            const got: string[] = [];
            for (let i = 0; i < n && mine.length > 0; i++) {
              const id = mine.splice(w.rng.int(mine.length), 1)[0];
              this.cloned.set(id, w.time + dur);
              this.cooldowns.set(id, 0);
              got.push(id);
            }
            if (!w.config.fxOld) this.noteSpell('clone', [], got, dur, range);
            break;
          }
          case 'haste':
            // 가속: dur 초 동안 모든 무기 쿨다운 ×0.6
            this.hasteUntil = w.time + dur;
            if (!w.config.fxOld) this.noteSpell('haste', [], [...this.mounts.keys()].filter((id) => ARMS[id]?.cat !== 'magic'), dur, range);
            break;
          default:
            return false;
        }
        void C;
        return true;
      }
      case 'toss': {
        // 투척: 던진 물건이 적에 맞고 통통 튕겨 다음 적으로 옮겨 간다 (포탑처럼 한 점에서 터지지 않는다)
        const t = this.pickTarget(p.target ?? 'front', mount, range);
        if (!t) return false;
        const nToss = (p.count ?? 1) + this.extra;
        for (let i = 0; i < nToss; i++) {
          const tt = i === 0 ? t : this.pickTarget('random', mount, range) ?? t;
          const old = !!w.config.fxOld;
          const a = this.lob('tossed', from.x, from.y - 8, tt.x, tt.y, (p.speed ?? 440) * (old || nToss < 2 ? 1 : w.rng.range(0.88, 1.12)));
          if (a && !old && i > 0) a.t = -i * VOLLEY_GAP * w.rng.range(0.7, 1.3);
          if (a) {
            a.p = p;
            a.emoji = p.emoji ?? null;
            a.dmg = (p.dmg ?? 2) * D;
            a.src = spec.id;
            a.left = p.bounce ?? TOSS_BOUNCE;
            a.hits = new Set();
            a.dir = 1;
            if (this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, a);
          }
        }
        return true;
      }
      case 'swarm': {
        // 떼: 작은 것 수십 마리가 한 구름으로 몰려가 덮은 적 전부를 갉는다 (소환수는 하나하나, 떼는 한 덩어리)
        const t = this.pickTarget('dense', mount, range);
        if (!t) return false;
        const k = (p.count ?? 3) + this.extra;
        const a = this.add('swarm', from.x, from.y - 10, { ttl: (p.ttl ?? 4) * this.durMul, p, emoji: p.emoji ?? '🦟', dmg: (p.dmg ?? 0.6) * D, r: (20 + 3 * k) * this.areaMul, n: 6 + 3 * k });
        if (a) {
          a.target = t;
          a.src = spec.id;
          this.lvfixSwarm(a, spec, k);
          // 다듬기 2차: k 마리가 시차 · 부채꼴로 흩어져 각자 쫓고, 적 위에서 구름이 된다 (stepFlock)
          // 개선 flock (12-06 유저 "떼는 처음부터 떼 모양으로 나가게, 나가서 갈라지지 말고"): 한 구름으로 나간다
          if (!w.config.fxOld && w.isOld('flock')) this.flockLaunch(a, k, p, t);
          if (this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, a);
        }
        return true;
      }
      case 'trap': {
        // 함정: 자리에서 던져 적이 걸어올 길(조금 아래) 바닥에 꽂아 두고, 밟히면 터진다. 화면에 너무 많으면 오래된 것부터 걷는다
        // 적이 없어도 깐다 (미리 깔아 두는 준비형: 웨이브 사이에도 쌓인다)
        for (let i = 0; i < (p.count ?? 1) + this.extra; i++) {
          const t = this.pickTarget(i === 0 ? (p.target ?? 'front') : 'random', mount, range) ?? this.randomPoint(Math.min(range, 300));
          const traps = this.actors.filter((a) => a.kind === 'trap');
          if (traps.length >= MAX_TRAPS) this.actors.splice(this.actors.indexOf(traps[0]), 1);
          // 적이 걸어올 길 위 (적보다 조금 아래). 깔린 게 보이게 바로 밑이 아니라 한 걸음 앞
          // 다듬은 뒤: 다른 함정과 TRAP.space 넘게 떨어진 자리
          const old = !!w.config.fxOld;
          const spot = old ? null : this.trapSpot(t.x, t.y);
          const x = spot ? spot[0] : clamp(t.x + w.rng.range(-12, 12), 12, w.field.width - 12);
          const y = spot ? spot[1] : clamp(t.y + w.rng.range(45, 90), 40, this.LINE - 16);
          const a = this.add('trap', from.x, from.y - 6, { ttl: (p.ttl ?? BALANCE.chaos.trapSec) * this.durMul + TRAP_FLY_SEC, p, emoji: p.emoji ?? '🪤', dmg: (p.dmg ?? 3) * D, r: (p.boom ?? 40) * this.areaMul, left: p.melee ?? 1, tx: x, ty: y });
          if (a) {
            a.src = spec.id;
            // 던진 자리 (날아가는 동안 쓴다)
            a.vx = from.x;
            a.vy = from.y - 6;
            // 다듬은 뒤: 하나씩 늦게 · 휘어 날아가고 · 높이도 제각각
            if (!old) this.trapThrow(a, i);
            if (this.fusion.active) this.fusion.trapPlace(spec.id, a);
          }
        }
        return true;
      }
      case 'walker': {
        if (!this.pickTarget('front', undefined, range)) return false;
        // 소환수: 방어선 여기저기에서 하나씩 나와 (한 자리에서 우르르 나오지 않게) 각자 다른 적을 맡는다 (stepWalker)
        const n = (p.count ?? 1) + this.extra;
        const old = !!w.config.fxOld;
        for (let i = 0; i < n; i++) {
          const x = w.rng.range(20, w.field.width - 20);
          const y = this.LINE - 4;
          const wk = this.add('walker', x, y, { ttl: 12 * this.durMul, p, emoji: p.emoji ?? '💂', dmg: (p.dmg ?? 2) * D, r: range, left: p.melee ?? 0 });
          const ring = this.add('ring', x, y, { ttl: 0.35, r: 14, emoji: '#7dff9a' });
          // 다듬기 2차: 하나씩 늦게 ±30° 로 튀어나간다 (빠르기도 저마다, stepWalker)
          if (wk && !old) {
            const g = -Math.PI / 2 + w.rng.range(-WALKER.pop, WALKER.pop);
            this.unitFx.set(wk.id, { ...UFX0, mul: 1 + w.rng.range(-WALKER.speedJit, WALKER.speedJit), ph: w.rng.range(0, Math.PI * 2), base: g, head: g, gap: WALKER.popSec });
            if (i > 0) wk.t = -i * WALKER.gap * w.rng.range(0.6, 1.4);
            if (ring) ring.t = wk.t;
          }
          if (wk && this.fusion.active && this.fusion.has(spec.id)) this.fusion.unitSpawn(spec.id, wk);
        }
        return true;
      }
      case 'stamp': {
        const t = this.pickTarget('dense', undefined, range);
        if (!t) return false;
        const n = (p.count ?? 2) + this.extra;
        const W = w.field.width;
        const speed = p.speed ?? 230;
        if (!w.config.fxOld) {
          this.launchStamps(spec, p, t, n, speed, D, range);
          return true;
        }
        if (p.dir === 'side') {
          const dir = w.rng.chance(0.5) ? 1 : -1;
          for (let i = 0; i < n; i++) {
            const y = clamp(t.y + w.rng.range(-40, 40), this.LINE - range, this.LINE - 20);
            const st = this.add('stamp', dir > 0 ? -30 - i * 45 : W + 30 + i * 45, y, { vx: speed * dir, dir, ttl: 5, p, emoji: p.emoji ?? '🦖', dmg: (p.dmg ?? 3) * D, hits: true });
            if (st && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, st);
          }
        } else {
          for (let i = 0; i < n; i++) {
            const x = clamp(t.x + (i - (n - 1) / 2) * 34, 20, W - 20);
            const st = this.add('stamp', x, this.LINE + 10 + i * 14, { vy: -speed, ttl: (range + 40) / speed + i * 0.06, p, emoji: p.emoji ?? '🐄', dmg: (p.dmg ?? 2.5) * D, hits: true });
            if (st && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, st);
          }
        }
        return true;
      }
      case 'event': {
        if (!this.pickTarget('front', undefined, range)) return false;
        // 규모 = 레벨 업으로 오른 count (기본 1)
        this.startEvent(p.event ?? 'meteor', p.count ?? 1, spec.cat !== 'magic', p);
        if (spec.cat === 'magic' && p.emoji) w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: 200 });
        return true;
      }
      case 'drop': {
        // 개선 floor: 단단한 적 낙하는 끝낼 수 있는 적 먼저
        const t = this.flDrop(p, range, D) ?? this.pickTarget(p.target ?? 'dense', undefined, range);
        if (!t) return false;
        // 다듬은 낙하: 천천히 나와 가속 · 시차 · x 흩음, 작은 것은 옆에서 급강하 (sky.ts)
        if (!w.config.fxOld) dropFire(this, spec.id, p, t, (p.count ?? 1) + this.extra, range, (p.dmg ?? 6) * D);
        else for (let i = 0; i < (p.count ?? 1) + this.extra; i++) {
          const tt = i === 0 ? t : this.pickTarget('random', undefined, range) ?? t;
          const fa = this.add('faller', tt.x + 40, -60 - i * 80, { tx: tt.x, ty: tt.y, ttl: 5, p, emoji: p.emoji ?? '🔨', dmg: (p.dmg ?? 6) * D, r: (p.radius ?? 80) + (p.boom ?? 0) });
          if (fa && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, fa);
        }
        if (spec.cat === 'magic') w.emit({ type: 'magic', id: spec.id, x: t.x, y: t.y });
        return true;
      }
      case 'rain': {
        if (!this.pickTarget('front', undefined, range)) return false;
        const n = (p.count ?? 10) + 2 * this.extra;
        const blast = (p.radius ?? 30) + (p.boom ?? 0);
        // 다듬은 비: 흩어 출발 · 같은 바람에 기울어 · 가속 · 적 하나에 둘 · 28px 띄움 · 그림자 예고 (sky.ts)
        if (!w.config.fxOld) rainFire(this, spec.id, p, n, blast, range, (p.dmg ?? 2) * D);
        else for (let i = 0; i < n; i++) {
          const t = this.pickTarget('random', undefined, range) ?? this.randomPoint(range);
          if (p.fromBottom) {
            const a = this.lob('thrown', clamp(t.x + w.rng.range(-30, 30), 10, w.field.width - 10), this.LINE + 20, t.x, t.y, 420);
            if (a) {
              a.p = { ...p, boom: blast };
              a.emoji = p.emoji ?? null;
              a.dmg = (p.dmg ?? 2) * D;
              a.t = -i * 0.08;
            }
          } else {
            const fa = this.add('faller', t.x + w.rng.range(-30, 30), -30 - i * 22, { tx: t.x, ty: t.y, ttl: 5, p, emoji: p.emoji ?? '☄️', dmg: (p.dmg ?? 2) * D, r: blast });
            if (fa && this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, fa);
          }
        }
        w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: this.LINE - range / 2 });
        return true;
      }
      case 'sweep': {
        if (!this.pickTarget('front', undefined, range)) return false;
        const lane = p.width ?? 50;
        if (!w.config.fxOld) {
          this.launchSweep(p, lane, D, range);
          this.lvfixBalls(p, lane, D, range);
          w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: this.LINE - 40 });
          return true;
        }
        if (lane >= 50) {
          this.add('sweep', w.field.width / 2, this.LINE + 20, { vy: -220, ttl: (range + 40) / 220, p, emoji: p.emoji ?? '🌊', dmg: (p.dmg ?? 4) * D, r: lane, hits: true });
        } else {
          const t = this.pickTarget('dense', undefined, range)!;
          this.add('sweep', t.x, this.LINE + 20, { vy: -300, ttl: (range + 40) / 300, p, emoji: p.emoji ?? '🎳', dmg: (p.dmg ?? 4) * D, r: lane, hits: true });
        }
        w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: this.LINE - 40 });
        return true;
      }
      case 'columns': {
        if (!this.pickTarget('front', undefined, range)) return false;
        if (!w.config.fxOld) {
          // 조준선 COLUMN.aim 초 → 내리꽂힘. 줄끼리 x 를 COLUMN.gap 띄우고, 한 줄씩 흔들린 시차로
          const xs: number[] = [];
          const n = (p.count ?? 5) + this.extra;
          const W = w.field.width;
          const wd = p.width ?? 20;
          const pool = this.inZone(undefined, range);
          const clash = (x: number): boolean => xs.some((o) => Math.abs(o - x) < COLUMN.gap);
          // 그 x 에 기둥을 세우면 맞는 적 수 (몰린 줄을 고른다)
          const line = (x: number): number => pool.reduce((s, e) => s + (Math.abs(e.x - x) <= wd + e.radius ? 1 : 0), 0);
          let delay = 0;
          const first = this.pickTarget('dense', undefined, range)!.x;
          for (let i = 0; i < n; i++) {
            let x = first;
            if (i > 0) {
              // 안 겹치는 x 가운데 많이 꿰는 줄 (가장 많이 꿰는 줄의 COLUMN.pick 이상인 것 중 아무거나)
              const cand: { x: number; s: number }[] = [];
              for (let cx = 12; cx <= W - 12; cx += 6) if (!clash(cx)) cand.push({ x: cx, s: line(cx) });
              const top = cand.reduce((m, o) => Math.max(m, o.s), 0);
              const ok = cand.filter((o) => o.s >= top * COLUMN.pick);
              if (ok.length) x = ok[w.rng.int(ok.length)].x;
            }
            if (clash(x)) {
              // 그래도 겹치면 가장 가까운 빈 x 로 민다
              let best = x;
              let bd = Infinity;
              for (let cx = 12; cx <= W - 12; cx += 4) {
                if (xs.some((o) => Math.abs(o - cx) < COLUMN.gap)) continue;
                if (Math.abs(cx - x) < bd) ((bd = Math.abs(cx - x)), (best = cx));
              }
              x = best;
            }
            xs.push(x);
            if (i > 0) delay += COLUMN.stagger * w.rng.range(COLUMN.jitMin, COLUMN.jitMax);
            const col = this.add('laser', x, 0, { ttl: COLUMN.aim + COLUMN.hold, r: p.width ?? 20, dmg: (p.dmg ?? 4) * D, ty: this.LINE - range });
            if (col) {
              col.cd = COLUMN.aim;
              col.t = -delay;
            }
          }
          w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: 120 });
          return true;
        }
        for (let i = 0; i < (p.count ?? 5) + this.extra; i++) {
          const t = i === 0 ? this.pickTarget('dense', undefined, range)! : this.pickTarget('random', undefined, range) ?? this.randomPoint(range);
          this.add('laser', t.x, 0, { ttl: 0.5, r: p.width ?? 20, dmg: (p.dmg ?? 4) * D, ty: this.LINE - range });
          this.actors[this.actors.length - 1].t = -i * 0.12;
        }
        w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: 120 });
        return true;
      }
      case 'storm': {
        if (!this.pickTarget('front', undefined, range)) return false;
        this.add('storm', w.field.width / 2, 40, { ttl: (p.ttl ?? 4) * this.durMul, p, dmg: (p.dmg ?? 2) * D, r: range });
        w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: 60 });
        return true;
      }
      case 'freezeAll':
      case 'quake':
      case 'nuke': {
        const targets = this.inZone(undefined, range);
        if (targets.length === 0) return false;
        const chainId = w.newChain(1);
        const quake = spec.kind === 'quake' && !w.config.fxOld ? this.add('ring', w.field.width / 2, this.LINE, { ttl: QUAKE.grow + QUAKE.tail, r: range, emoji: p.color ?? '#ffb347', n: RING.quake, dmg: (p.dmg ?? 1) * D, hits: true, grabbed: true }) : null;
        for (const e of targets) {
          if (spec.kind === 'nuke') {
            w.spawnExplosion({ x: e.x, y: e.y, radius: 24, damage: (e.def.boss ? 2 : 1) * (p.dmg ?? 8) * D, chainId, source: 'exp', delay: w.rng.range(0, 0.4) });
            continue;
          }
          // 지진 (다듬은 뒤): 지금 사거리 안 적을 잡아 두고, 갈라짐이 닿을 때 맞는다
          if (quake) {
            quake.grabbed!.push(e);
            continue;
          }
          if (p.freeze && !e.def.boss) {
            e.frozen = Math.max(e.frozen, p.freeze);
            e.pack = null;
          }
          this.hit(e, (p.dmg ?? 1) * D, p, chainId);
        }
        // 지진 (다듬은 뒤): 방어선에서 땅이 갈라지며 올라가고 갈라짐이 지나는 적이 그때 맞는다 (step 'ring' · stepQuake)
        if (quake) quake.p = p;
        if (this.fusion.active && this.fusion.has(spec.id)) {
          if (spec.kind === 'nuke') for (const e of targets.slice(0, 3)) this.fusion.impact(spec.id, e.x, e.y, 40, (p.dmg ?? 8) * D);
          else if (spec.kind === 'quake') this.fusion.pulse(spec.id, w.field.width / 2, this.LINE, range, targets);
          else if (spec.cat === 'magic') this.lastSpell = targets;
        }
        if (spec.kind === 'nuke') w.emit({ type: 'nuke' });
        else w.emit({ type: 'shake', power: spec.kind === 'quake' ? 0.8 : 0.3 });
        w.emit({ type: 'magic', id: spec.id, x: w.field.width / 2, y: this.LINE - range / 2 });
        if (!quake) this.add('ring', w.field.width / 2, this.LINE, { ttl: 0.6, r: range, emoji: spec.kind === 'freezeAll' ? '#9fe8ff' : '#ffb347' });
        return true;
      }
    }
    return false;
  }

  /** 매혹된 적: 부딪친 적을 치고, 시간이 다 되거나 화면 위로 빠지면 사라진다 */
  private updateCharmed(dt: number): void {
    const C = BALANCE.chaos;
    const w = this.w;
    this.charmTick -= dt;
    const tick = this.charmTick <= 0;
    if (tick) this.charmTick = C.charmHitSec;
    for (const e of w.enemies) {
      if (e.dead || e.charm <= 0) continue;
      e.charm -= dt;
      if (e.charm <= 0 || e.y < -20) {
        e.charm = 0;
        e.dead = true;
        this.add('ring', e.x, e.y, { ttl: 0.4, r: 16, emoji: '#ff6fb5' });
        continue;
      }
      if (!tick) continue;
      for (const o of [...w.enemiesNear(e.x, e.y, e.radius + 6)]) {
        if (o === e || o.dead || o.charm > 0) continue;
        this.hit(o, C.charmHit * this.D, {}, w.newChainBy(this.auCharmSrc(e), 1));
      }
    }
  }

  /**
   * 광선: 무기마다 늘 이어진 줄기. 빛(beam)은 가장 단단한 적 하나에, 번개(zap)는 count 마리에 매달려
   * 0.1초마다 지진다. 한 적에 오래 붙어 있을수록 세진다 (rayRampPerSec, 최대 ×rayRampMax)
   */
  // ─── 벽 (RunConfig.wall, data/wall.ts) ───────────────────

  /** 벽이 받는 피해 배 (두꺼운 벽) */
  wallTaken(): number {
    return Math.pow(1 - WALL_UP.bracePer, this.lv('arm_wl_brace'));
  }

  /** 벽 앞 적: 벽에 붙은 적 먼저, 그다음 벽에 가까운 순 */
  wallFront(reach: number, n: number): Enemy[] {
    const L = this.LINE;
    const es = this.w.enemies.filter((e) => !e.dead && e.charm <= 0 && e.y >= L - reach && this.visible(e));
    es.sort((a, b) => Number(b.atWall) - Number(a.atWall) || b.y - a.y);
    return es.slice(0, n);
  }

  /** 방벽이 몸이면 안에 든 무기가 벽 줄을 따라 (놓는 재료는 벽 앞에 줄지어) */
  private wallLine(): { kind: 'line'; x1: number; y1: number; x2: number; y2: number } {
    return { kind: 'line', x1: 16, y1: this.LINE - 30, x2: this.w.field.width - 16, y2: this.LINE - 30 };
  }

  /** 방벽 무기가 친 적: 합친 몸이면 안에 든 무기가 그 자리에서 (합성 v4 공통 규칙) */
  private wallStruck(id: string, e: Enemy): void {
    if (!e.dead && this.fusion.mode === 4 && this.fusion.has(id)) this.fusion.act4(id, e.x, e.y, e, null, this.wallLine());
  }

  /** 붙은 적이 벽을 쳤다: 가시 박기 (벽 강화) · 가시벽 (방벽, 몸 안에 든 것은 빼고) 이 되찌른다 */
  onWallHit(e: Enemy): void {
    const w = this.w;
    const t = this.lv('arm_wl_thorn');
    if (t > 0 && !e.dead) {
      this.hit(e, WALL_UP.thornPer * t * this.D, {}, w.newChain(1));
      this.add('ring', e.x, e.y, { ttl: 0.25, r: 11, emoji: '#9bd36b' });
    }
    for (const id of this.owned()) {
      const s = ARMS[id];
      if (s?.p.wall !== 'thorn' || e.dead || this.parent.has(id)) continue;
      const p = this.eff(s).p;
      const save = this.curSrc;
      this.curSrc = id;
      this.hit(e, (p.dmg ?? 2) * this.D * this.dmgMul(s) * 1.5, p, w.newChain(1));
      if (!e.def.boss) e.held = Math.max(e.held, 0.35);
      this.add('ring', e.x, e.y, { ttl: 0.3, r: 14, emoji: p.color ?? '#9bd36b' });
      this.wallStruck(id, e);
      this.curSrc = save;
    }
  }

  /** 방벽: 쿨다운마다 벽 앞 적을 친다 (p.wall 이 하는 일) */
  private fireWall(spec: WeaponSpec, p: WeaponParams, D: number): boolean {
    const w = this.w;
    const reach = p.range ?? WALL.reach;
    const n = (p.count ?? 1) + this.extra;
    const kind = p.wall ?? 'thorn';
    // 가시벽은 붙은 적만 · 냉각 · 방패는 벽 앞 전부 (10까지) · 나머지는 n
    const es = kind === 'thorn' ? this.wallFront(reach, 10).filter((e) => e.atWall) : this.wallFront(reach, kind === 'frost' || kind === 'shield' ? 10 : n);
    if (!es.length) return false;
    this.firedAt.set(spec.id, w.time);
    for (const e of es) {
      this.wallFx(spec, e.x, this.LINE - 4, e, (p.dmg ?? 1.5) * D);
      this.wallStruck(spec.id, e);
    }
    // 방벽은 벽 따라 한 줄 번쩍 (어느 방벽이 쳤는지)
    this.add('ring', w.field.width / 2, this.LINE - 2, { ttl: 0.3, r: 6, emoji: p.color ?? '#b9a27a' });
    return true;
  }

  /**
   * 방벽 효과 하나: (fx, fy) 쪽에서 적 q 에게. 방벽 무기가 벽에서 칠 때 · 방벽이 재료면 몸이 맞힌 자리에서 (fusion fire4 · drama4).
   * dmg 는 이미 D · 레벨 · 세기를 곱한 값
   */
  wallFx(B: WeaponSpec, fx: number, fy: number, q: Enemy, dmg: number): void {
    const w = this.w;
    const p = this.eff(B).p;
    const col = p.color ?? '#b9a27a';
    const chain = w.newChain(1);
    switch (p.wall ?? 'thorn') {
      case 'thorn':
        this.hit(q, dmg, p, chain);
        if (!q.def.boss) q.held = Math.max(q.held, 0.3);
        this.add('ring', q.x, q.y, { ttl: 0.3, r: 13, emoji: col });
        break;
      case 'wire':
        w.emit({ type: 'bolt', kind: 'lightning', x1: fx, y1: fy, x2: q.x, y2: q.y });
        this.hit(q, dmg, p, chain);
        if (p.chain && !q.dead) this.chainZap(q, p.chain, dmg * 0.6);
        break;
      case 'mines':
        this.boom(q.x, q.y, (p.boom ?? 36) * this.areaMul, dmg, p, false, chain);
        break;
      case 'frost':
        for (const e of w.enemiesNear(q.x, q.y, 34)) {
          if (e.dead) continue;
          this.hit(e, dmg, p, chain);
          if (!e.def.boss) {
            e.frozen = Math.max(e.frozen, p.freeze ?? 1);
            e.pack = null;
          }
        }
        this.add('ring', q.x, q.y, { ttl: 0.4, r: 26, emoji: col });
        break;
      case 'shield':
        this.hit(q, dmg, p, chain);
        if (!q.dead && !q.def.boss) this.push(q, q.x, q.y + 40, p.knock ?? 170);
        this.add('ring', q.x, q.y + 6, { ttl: 0.3, r: 18, emoji: col });
        break;
      case 'moat':
        w.addZone({ x: q.x, y: Math.min(q.y, this.LINE - 18), radius: 30 * this.areaMul, dps: (p.dps ?? 1.5) * (dmg / Math.max(0.01, p.dmg ?? 1.5)), ttl: (p.ttl ?? 3) * this.durMul, chainId: chain, source: 'exp' });
        break;
    }
  }

  /** 번개 박자 (data/fx-pace.ts): 다음 방전까지 남은 시간. 같은 무기 줄기는 같은 박자, 무기마다 박자를 조금씩 비킨다 */
  private zapBeat(src: string): number {
    const tick = PACE.zapTick;
    let h = 0;
    for (let i = 0; i < src.length; i++) h = (h * 31 + src.charCodeAt(i)) >>> 0;
    const off = ((h % 8) / 8) * tick;
    const left = tick - ((this.w.time + off) % tick);
    return left < 1e-6 ? tick : left;
  }

  private keepRays(spec: WeaponSpec): void {
    const want = spec.kind === 'zap' ? (this.eff(spec).p.count ?? 3) + this.extra : 1;
    let have = 0;
    for (const a of this.actors) if (a.kind === 'ray' && a.src === spec.id) have++;
    // 체감 (V) D1: 줄기 굵기 = 지금 레벨 수치 (레벨이 오르면 있던 줄기도)
    const width = this.feelRays(spec);
    for (let i = have; i < want; i++) {
      const a = this.add('ray', this.w.field.width / 2, this.LINE, { ttl: Number.POSITIVE_INFINITY, r: width });
      if (a) {
        a.src = spec.id;
        a.dir = spec.kind === 'zap' ? -1 : 1;
        a.emoji = spec.p.color ?? (spec.kind === 'zap' ? '#9fe8ff' : '#ff3cc8');
      }
    }
  }

  /** 드론: 레벨 + 다중 만큼 떠서 돌며 쏜다 */
  private keepDrones(spec: WeaponSpec, max = 99): void {
    const want = Math.min(max, (this.eff(spec).p.count ?? 1) + this.extra, this.w.isOld('spirit') ? 99 : SPIRIT.maxDrones);
    let have = 0;
    for (const a of this.actors) if (a.kind === 'drone' && a.src === spec.id) have++;
    // 정령 갈래가 생겨 떠다니는 무기가 여럿: 무기마다 도는 자리를 엇갈리게
    const slot = this.owned().filter((id) => ARMS[id].kind === 'drone').indexOf(spec.id);
    for (let i = have; i < want; i++) {
      const a = this.add('drone', this.w.field.width / 2, this.LINE - 60, { ttl: Number.POSITIVE_INFINITY, p: this.eff(spec).p, r: this.rangeOf(spec) });
      if (a) {
        a.n = i + Math.max(0, slot) * 2.3;
        a.src = spec.id;
        a.dmg = (spec.p.dmg ?? 0.6) * this.D * this.dmgMul(spec) * this.spiritOver(spec);
      }
    }
  }

  /** 개선 spirit 1: 정령 수 상한을 넘는 '+1 마리' 는 그만큼 세기로 (꼬리표 spirit 이면 1) */
  spiritOver(spec: WeaponSpec): number {
    if (this.w.isOld('spirit')) return 1;
    const raw = (this.eff(spec).p.count ?? 1) + this.extra;
    return raw > SPIRIT.maxDrones ? raw / SPIRIT.maxDrones : 1;
  }

  /** 개선 spirit 2: 정령 제 공격 (data/fix-spirit.ts). big = 혼 폭발 (크게 한 번) */
  private spiritAttack(a: Actor, t: Enemy, p: WeaponParams, dmg: number, S: SpiritAttack, big: boolean): void {
    const w = this.w;
    const src = a.src;
    const g = Math.atan2(t.y - a.y, t.x - a.x);
    const sz = big ? SPIRIT.burstSize : 1;
    const col = p.color ?? '#b4a0ff';
    const touch = (e: Enemy) => {
      if (this.fusion.mode === 4 && this.fusion.has(src)) this.fusion.act4(src, e.x, e.y, e, a);
      if (this.fusion.active && this.fusion.has(src)) this.fusion.hit(src, e, e.x, e.y, a);
    };
    // 범위로 치는 공격은 가까운 적 SPIRIT.touchN 까지 합성 반응 (전: 구슬마다 반응)
    const touchNear = (x: number, y: number, r: number) => {
      if (!this.fusion.active || !this.fusion.has(src)) return;
      const es = w.enemiesNear(x, y, r).filter((e) => !e.dead).sort((p1, p2) => dist2(x, y, p1.x, p1.y) - dist2(x, y, p2.x, p2.y));
      for (const e of es.slice(0, SPIRIT.touchN)) touch(e);
    };
    switch (S.verb) {
      case 'rapid':
        this.bullet(src, a.x, a.y, g, p, dmg, a.r, 0);
        break;
      case 'fan':
      case 'burst': {
        const n = this.thinN((S.n ?? 3) + (big ? 2 : 0), src);
        const sp = S.spread ?? 0.3;
        for (let i = 0; i < n; i++) {
          const off = S.verb === 'fan' ? (i - (n - 1) / 2) * sp : w.rng.range(-sp, sp);
          this.bullet(src, a.x, a.y, g + off, S.verb === 'fan' ? { ...p, tracer: 'arrow' } : p, dmg, a.r, S.verb === 'burst' ? i * 0.09 : 0);
        }
        break;
      }
      case 'orb':
        this.bullet(src, a.x, a.y, g, { ...p, pierce: 99, speed: S.speed ?? 190, size: (S.size ?? 8) * sz }, dmg, a.r * 1.3, 0);
        break;
      case 'lob': {
        const r = (S.r ?? 34) * sz * this.areaMul;
        const ttl = (S.ttl ?? 2) * this.durMul;
        touchNear(t.x, t.y, r);
        if (!this.zoneShell(src, { ...p, color: col }, a, t, r, dmg, ttl)) w.addZone({ x: t.x, y: t.y, radius: r, dps: dmg, ttl, chainId: w.newChain(1), source: 'exp' });
        break;
      }
      case 'frost': {
        touchNear(t.x, t.y, (S.r ?? 42) * sz);
        if (!w.isOld('spirit2')) {
          // 개선 spirit2 (12-07 점검 docs/design/motion-audit.md 1): 금색 번개 대신 얼음 창이 표적 위에서 떨어져 꽂히며 둘레를 얼린다
          const h = Math.min(220, Math.max(60, t.y - 10));
          const b = this.bullet(src, t.x, t.y - h, Math.PI / 2, { ...p, tracer: 'arrow', color: '#bff3ff', size: big ? 10 : 8, speed: 760, pierce: 0, boom: (S.r ?? 42) * sz, freeze: S.hold ?? 1 }, dmg, h + 4, 0);
          if (b) break;
        }
        if (w.isOld('spirit2')) w.emit({ type: 'bolt', kind: 'shard', x1: t.x, y1: Math.max(0, t.y - 220), x2: t.x, y2: t.y });
        this.boom(t.x, t.y, (S.r ?? 42) * sz * this.areaMul, dmg, { ...p, freeze: S.hold ?? 1 });
        break;
      }
      case 'bolt':
        w.emit({ type: 'bolt', kind: 'lightning', x1: a.x, y1: a.y, x2: t.x, y2: t.y });
        touch(t);
        this.hit(t, dmg, p, w.newChain(1));
        this.chainZap(t, (S.n ?? 3) + (big ? 3 : 0), dmg * 0.7);
        break;
      case 'pillar': {
        const wd = (S.r ?? 14) * sz;
        const id = w.newChain(1);
        const col0 = w.enemies.filter((e) => !e.dead && Math.abs(e.x - t.x) <= wd + e.radius && e.y > 0 && e.y < this.LINE + 10);
        if (this.fusion.active && this.fusion.has(src)) for (const e of [t, ...col0.filter((e) => e !== t)].slice(0, SPIRIT.touchN)) touch(e);
        for (const e of col0) this.hit(e, dmg, p, id);
        this.add('laser', t.x, 0, { ttl: 0.35, r: wd, emoji: col, n: -1 });
        break;
      }
      case 'tractor': {
        // 개선 spirit2: 정령 → 적 초록 견인 줄 (전: 금색 번개 0.12초)
        if (w.isOld('spirit2')) w.emit({ type: 'bolt', kind: 'shard', x1: a.x, y1: a.y, x2: t.x, y2: t.y });
        else this.spiritLine(a, t, '#7dff9a', 0.45, 5);
        touch(t);
        const id = w.newChain(1);
        for (const e of big ? w.enemiesNear(t.x, t.y, 60) : [t]) {
          if (e.dead) continue;
          this.hit(e, dmg, p, id);
          if (!e.dead) this.push(e, e.x, e.y + 10, S.lift ?? 220);
        }
        this.add('ring', t.x, t.y, { ttl: 0.3, r: 22 * sz, emoji: col });
        break;
      }
      case 'arrow':
        // 개선 angel: 큰 빛 화살 (보이게 느리게, n 마리 꿰뚫음)
        this.add('ring', a.x, a.y, { ttl: 0.25, r: 14, emoji: col });
        this.bullet(src, a.x, a.y, g, { ...p, pierce: (S.n ?? 3) + (big ? 2 : 0), speed: S.speed ?? 520, tracer: 'arrow', size: big ? 10 : 8 }, dmg, a.r * 1.8, 0);
        break;
      case 'snipe':
        this.add('ring', a.x, a.y, { ttl: 0.25, r: 16, emoji: col });
        this.bullet(src, a.x, a.y, g, { ...p, pierce: 99, speed: S.speed ?? 2400, tracer: 'line', size: big ? 5 : p.size }, dmg, a.r * 1.8, 0);
        break;
      case 'swarm': {
        const n = this.thinN((S.n ?? 4) + (big ? 3 : 0), src);
        const sp = (S.spread ?? 1.4) / Math.max(1, n - 1);
        for (let i = 0; i < n; i++) {
          const b = this.bullet(src, a.x, a.y, g + (i - (n - 1) / 2) * sp, { ...p, homing: 5, speed: 260 }, dmg, a.r * 1.4, i * 0.05);
          if (b && i === 0) b.target = t;
        }
        break;
      }
      case 'prison': {
        const r = (S.r ?? 40) * sz * this.areaMul;
        // 개선 spirit2: 정령 → 표적 수정 빛줄, 붙잡힌 적마다 수정 고리 (전: 금색 번개 0.12초 · 빈 고리)
        if (w.isOld('spirit2')) w.emit({ type: 'bolt', kind: 'shard', x1: a.x, y1: a.y, x2: t.x, y2: t.y });
        else this.spiritLine(a, t, '#d6a6ff', 0.3, 3);
        touchNear(t.x, t.y, r);
        const id = w.newChain(1);
        for (const e of w.enemiesNear(t.x, t.y, r)) {
          if (e.dead) continue;
          this.hit(e, e === t ? dmg : dmg * 0.5, p, id);
          if (!e.dead && !e.def.boss && e.ccImmune <= 0) {
            e.held = Math.max(e.held, S.hold ?? 1);
            if (!w.isOld('spirit2')) {
              const m = this.add('mark', e.x, e.y, { ttl: S.hold ?? 1, r: e.radius + 5, emoji: '#d6a6ff' });
              if (m) m.src = a.src;
            }
          }
        }
        this.add('ring', t.x, t.y, { ttl: 0.5, r, emoji: col });
        break;
      }
      case 'vortex': {
        const r = (S.r ?? 58) * sz;
        touchNear(t.x, t.y, r);
        // 개선 spirit2: 마인이 소용돌이를 그 자리로 불어 보낸다 (전: 그냥 생김)
        if (!w.isOld('spirit2')) this.spiritLine(a, null, '#3ce0ff', 0.3, 4, t.x, t.y);
        if (!this.add('vortex', t.x, t.y, { ttl: S.ttl ?? 0.9, r, p: { ...p, boom: r * 0.9 }, dmg })) this.boom(t.x, t.y, r * 0.9 * this.areaMul, dmg, p);
        break;
      }
    }
  }

  /** 개선 spirit2: 정령 → 적 (또는 자리) 을 잇는 빛줄 (그림만, 피해 없음). 끝이 적을 따라간다 */
  private spiritLine(a: Actor, e: Enemy | null, color: string, ttl: number, wd: number, x = e?.x ?? a.x, y = e?.y ?? a.y): void {
    const l = this.add('tether', a.x, a.y, { tx: x, ty: y, ttl, emoji: color, dmg: 0, r: wd });
    if (l) {
      l.src = a.src;
      l.grabbed = e ? [e] : null;
    }
  }

  // ─── 큰 효과 (마법·소환이 쓰는 예전 난입) ──────────────

  /** L = 무기 레벨 (수가 늘어남). quiet 면 배너 없이. p.emoji 가 있으면 그림을 바꿈 (산타) */
  startEvent(id: ChaosEventId, L = 1, quiet = false, p?: WeaponParams): void {
    const w = this.w;
    const rng = w.rng;
    const W = w.field.width;
    const LINE = this.LINE;
    const spot = this.pickTarget('dense', undefined, this.curRange) ?? { x: W / 2, y: LINE - this.curRange / 2 };
    const more = L - 1 + this.extra;
    this.events++;
    if (!quiet && !p?.emoji) w.emit({ type: 'chaos', id, x: spot.x, y: spot.y });
    switch (id) {
      case 'meteor':
        // 다듬은 운석: 비 규칙 (흩어 출발 · 기울기 · 가속 · 적 하나에 둘 · 28px · 그림자 예고, sky.ts)
        if (!w.config.fxOld) {
          meteorFire(this, 5 + 2 * more, this.curRange);
          break;
        }
        for (let i = 0; i < 5 + 2 * more; i++) {
          const t = this.pickTarget('random', undefined, this.curRange) ?? this.randomPoint(this.curRange);
          this.add('meteor', t.x + 90, -40 - i * 60, { tx: t.x, ty: t.y, ttl: 5 });
        }
        break;
      case 'sheep':
        for (let i = 0; i < 4 + more; i++) this.add('sheep', 40 + (i * (W - 80)) / Math.max(1, 3 + more), LINE - 6, { ttl: 8, r: this.curRange });
        break;
      case 'banana':
        this.add('banana', W / 2, LINE, { tx: spot.x, ty: spot.y, ttl: 0.6, n: 5 + more });
        break;
      case 'airstrike': {
        const dir = rng.chance(0.5) ? 1 : -1;
        const a = this.add('plane', dir > 0 ? -40 : W + 40, 40, { vx: 260 * dir, dir, ty: spot.y, ttl: 2.2, n: Math.max(14, 26 - 3 * more) });
        if (a && p?.emoji) a.emoji = p.emoji;
        break;
      }
      case 'cookie':
        this.add('cookie', rng.range(50, W - 50), rng.range(140, LINE - 140), { ttl: BALANCE.chaos.cookieSec });
        break;
      case 'dino': {
        const dir = rng.chance(0.5) ? 1 : -1;
        for (let i = 0; i < 2 + more; i++) {
          this.add('dino', dir > 0 ? -30 - i * 45 : W + 30 + i * 45, clamp(spot.y + rng.range(-50, 50), LINE - this.curRange, LINE - 30), { vx: 230 * dir, dir, ttl: 4, hits: true });
        }
        break;
      }
      case 'cows':
        for (let i = 0; i < 3 + more; i++) this.add('cow', 30 + (i * (W - 60)) / Math.max(1, 2 + more), LINE + 10 + i * 18, { vy: -240, ttl: (this.curRange + 40) / 240, hits: true });
        break;
      case 'cannons':
        this.add('cannon', 14, 430, { n: 4, dir: 1, ttl: 2.2 });
        this.add('cannon', W - 14, 430, { n: 4, dir: -1, ttl: 2.2 });
        break;
      case 'donkey':
        this.add('donkey', spot.x, -30, { vy: 0, ttl: 6, n: -(4 + more) });
        break;
      case 'ufo':
        this.add('ufo', -40, LINE - this.curRange - 30, { tx: spot.x, ttl: 4, grabbed: true, n: 30 + 4 * more });
        break;
      case 'jackpot':
        this.add('slot', W / 2, 120, { ttl: 2.4, n: L });
        break;
      case 'tornado': {
        const dir = rng.chance(0.5) ? 1 : -1;
        this.add('tornado', dir > 0 ? 30 : W - 30, clamp(spot.y, LINE - this.curRange + 60, LINE - 80), { vx: 55 * dir, dir, ttl: 4, grabbed: true, n: 110 + 10 * more, p });
        break;
      }
      case 'train': {
        const dir = rng.chance(0.5) ? 1 : -1;
        this.add('train', dir > 0 ? -120 : W + 120, clamp(spot.y, LINE - this.curRange, LINE - 40), { vx: 650 * dir, dir, ttl: 1.6, hits: true });
        break;
      }
      case 'dragon': {
        const dir = rng.chance(0.5) ? 1 : -1;
        // 적이 몰린 곳 조금 위를 날며 아래로 불을 뿜는다
        this.add('dragon', dir > 0 ? -40 : W + 40, clamp(spot.y - 110, 60, LINE - 200), { vx: 130 * dir, dir, ttl: 3.6, n: more });
        break;
      }
    }
  }

  add(
    kind: ActorKind, x: number, y: number,
    o: {
      vx?: number; vy?: number; ttl: number; tx?: number; ty?: number; n?: number; dir?: number; hits?: boolean; grabbed?: boolean;
      p?: WeaponParams; emoji?: string; dmg?: number; r?: number; left?: number;
    },
  ): Actor | null {
    if (kind === 'ring' && o.emoji === AUDIT.charmRing) this.auCharmAt(x, y);
    if (this.actors.length >= BALANCE.chaos.maxActors && kind !== 'drone') return null;
    // 12-06 물체 상한: 이 몸이 이미 cap 개 띄웠으면 안 만들고 몫만 쌓는다
    const cap = this.w.config.actorCap;
    const capRoot = cap && this.curSrc && !CAP_FREE.has(kind) ? this.rootOf(this.curSrc) : null;
    if (capRoot) {
      let live = 0;
      for (const b of this.actors) if (b.src && !CAP_FREE.has(b.kind) && this.rootOf(b.src) === capRoot) live++;
      if (live >= cap!) {
        this.capBank.set(capRoot, (this.capBank.get(capRoot) ?? 0) + 1);
        return null;
      }
    }
    const a: Actor = {
      id: this.nextId++, kind, x, y, vx: o.vx ?? 0, vy: o.vy ?? 0, t: 0, ttl: o.ttl,
      tx: o.tx ?? x, ty: o.ty ?? y, n: o.n ?? 0, dir: o.dir ?? 1, m: this.curMul, gated: false,
      hits: o.hits ? new Set() : null, grabbed: o.grabbed ? [] : null, reels: null,
      p: o.p ?? null, emoji: o.emoji ?? null, dmg: o.dmg ?? 0, left: o.left ?? 0, r: o.r ?? 0, cd: 0, src: this.curSrc, target: null,
      depth: this.curDepth, tag: 0, trail: 0,
    };
    // 개선 thin: 오래 남는 물체 (덫 · 소환수 · 떼 · 회전체 …) 는 수명을 줄인다 (구역을 까는 갈래는 p.ttl 에서 이미)
    if (THIN_LIVE.has(kind) && this.curSrc && !ZONE_TTL.has(ARMS[this.curSrc]?.cat)) {
      const tl = this.thinLv(this.curSrc);
      if (tl < 5) a.ttl *= thinTtl(tl);
    }
    // 무기 빠르기 (data/fx-pace.ts): 느려진 만큼 덜 맞는 몫을 피해로 되돌린다
    if (!this.w.config.paceOld && PACE.dmg[kind]) a.dmg *= PACE.dmg[kind];
    if (capRoot) {
      const bank = this.capBank.get(capRoot) ?? 0;
      if (bank > 0) {
        const k = Math.min(CAP_MAXK, 1 + bank);
        this.capBank.delete(capRoot);
        if (a.dmg > 0) a.dmg *= k;
        else a.m *= k;
        a.capK = k;
      }
    }
    // 끌어모으는 소용돌이는 범위를 줄인다 (BALANCE.chaos.pullRadiusMul, 그림도 같이)
    if (kind === 'vortex') a.r *= BALANCE.chaos.pullRadiusMul;
    // 나르는 돌격이면 달린 거리를 잰다
    if (this.curSrc && MOVERS.has(kind) && this.carried.has(this.curSrc) && ARMS[this.curSrc]?.cat === 'charge') a.tag |= TAG_TRAIL;
    this.actors.push(a);
    return a;
  }

  /** 포물선 비행: 출발 → 목표까지 */
  lob(kind: ActorKind, x: number, y: number, tx: number, ty: number, speed: number): Actor | null {
    const dur = Math.max(0.2, Math.hypot(tx - x, ty - y) / speed);
    const a = this.add(kind, x, y, { tx, ty, ttl: dur + 0.02 });
    if (a) {
      a.vx = (tx - x) / dur;
      a.vy = (ty - y) / dur;
    }
    return a;
  }

  /** 미사일로: 느리게 나가 boost 동안 유도 없이 뻗고, 수명은 돌아 들어갈 만큼 길게 */
  private launchMissile(a: Actor, range: number): void {
    const rng = this.w.rng;
    a.boost = rng.range(MISSILE.boostMin, MISSILE.boostMax);
    a.target = null;
    a.vx *= MISSILE.start;
    a.vy *= MISSILE.start;
    const speed = shotSpeed(a.p ?? {}, !!this.w.config.shotOld, !this.w.isOld('artpace')) * (1 + 0.15 * this.lv('arm_velocity'));
    a.ttl = Math.min(6, (range / speed) * MISSILE.ttlMul + a.boost + 0.4);
  }

  /** 총알 하나 */
  bullet(src: string, x: number, y: number, ang: number, p: WeaponParams, dmg: number, range: number, delay: number): Actor | null {
    // 총알 빠르기 (data/fx-shots.ts): 나는 빠르기만 줄인다 (수명은 사거리 / 빠르기라 같은 데까지 간다)
    const old = !!this.w.config.shotOld;
    let speed = shotSpeed(p, old, !this.w.isOld('artpace')) * (1 + 0.15 * this.lv('arm_velocity'));
    // 개선 gun: 총 갈래 보통 탄 · 저격은 한 번 더 느리게 (data/fix-gun.ts)
    if (!old && ARMS[src]?.cat === 'gun' && shotClass(p) !== 'keep' && !this.w.isOld('gun')) speed *= GUN.speed;
    if (!old && SHOTS.dmg[src]) dmg *= SHOTS.dmg[src];
    if (!old && ART_PACE.dmg[src] && !this.w.isOld('artpace')) dmg *= ART_PACE.dmg[src];
    const a = this.add('bullet', x, y, {
      vx: Math.cos(ang) * speed, vy: Math.sin(ang) * speed, ttl: p.pullOrb ? range / speed : Math.min(4, range / speed + 0.05),
      p, dmg, hits: true, left: (p.pierce ?? 0) + this.lv('arm_pierce') + (p.bounce ? 0 : 0),
    });
    if (a) {
      a.t = -delay;
      a.src = src;
      a.n = p.bounce ?? 0;
      a.r = range;
      a.emoji = p.tracer === 'emoji' ? p.emoji ?? null : null;
      if (p.bounce) this.lvfixBounceTtl(a, p, range, speed);
      this.sig.shot(a);
    }
    return a;
  }

  // ─── 물체 하나 움직이기 (false = 사라짐) ─────────────────

  private step(a: Actor, dt: number): boolean {
    const w = this.w;
    const D = this.D * a.m;
    const W = w.field.width;
    const LINE = this.LINE;
    switch (a.kind) {
      case 'bullet':
        return this.stepBullet(a, dt);
      case 'ring':
        // 다듬은 뒤의 음파 · 지진 · 장판 탄 (a.n = RING.*). 그냥 고리는 그리기만
        return a.n === RING.plain || this.stepRing(a, dt);
      case 'beam':
      case 'frost':
      case 'open':
        return true;
      case 'post': {
        // 실린 총·음파가 잠깐 서는 자리: 그 무기를 쿨다운 절반마다 여기서 쏜다
        a.cd -= dt;
        if (a.cd > 0) return true;
        const spec = ARMS[a.src];
        if (!spec) return false;
        const sm = this.curMul;
        this.curMul = a.m;
        const ok = this.fireAt(spec, { x: a.x, y: a.y, wall: 0 }, a.r);
        this.curMul = sm;
        a.cd = ok ? Math.max(0.08, this.cooldownOf(a.src) * 0.5) : 0.15;
        return true;
      }
      case 'mark':
        return true;
      case 'fzone': {
        // 합성 v2: 장판 위 적을 1초마다 본다
        a.cd -= dt;
        if (a.cd > 0) return true;
        a.cd = 1;
        if (!this.fusion.has(a.src)) return true;
        this.fusion.zoneTick(a, w.enemiesNear(a.x, a.y, a.r).filter((e) => !e.dead));
        return true;
      }
      case 'tether': {
        // 합성 v2: 두 점을 잇는 줄. 끝이 적을 따라가고, dmg 가 있으면 줄에 걸친 적을 지진다
        if (a.target) {
          if (a.target.dead) return false;
          a.x = a.target.x;
          a.y = a.target.y;
        }
        const e2 = a.grabbed?.[0];
        if (e2) {
          if (e2.dead) return false;
          a.tx = e2.x;
          a.ty = e2.y;
        }
        if (a.dmg <= 0) return true;
        a.cd -= dt;
        if (a.cd > 0) return true;
        a.cd = 0.25;
        const chainId = w.newChain(1);
        const on = this.fusion.onSegment(a.x, a.y, a.tx, a.ty, Math.max(4, a.r * 2));
        const tramp = a.tag & TAG_RAMP ? 1 + 0.6 * a.t : 1;
        if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
          for (const e of on.slice(0, 2)) this.fusion.act3(a.src, e.x, e.y, e, a, tramp);
          return true;
        }
        if (this.fusion.mode === 4 && this.fusion.has(a.src) && on[0]) this.fusion.act4(a.src, on[0].x, on[0].y, on[0], a, { kind: 'line', x1: a.x, y1: a.y, x2: a.tx, y2: a.ty });
        for (const e of on) this.hit(e, a.dmg * 0.25 * tramp, {}, chainId);
        // 광선이 낸 줄은 줄기다: 광선에 합쳐 둔 것이 따라간다 (겹친 합성)
        if (on.length && this.fusion.has(a.src) && ARMS[a.src]?.cat === 'ray' && !on[0].dead) this.fusion.ray(a.src, a, on[0], 1 + 0.6 * a.t);
        return true;
      }
      case 'czone': {
        // 나르는 장판: 깔린 동안 1초마다 위에 선 적 하나 자리에서 연다
        a.cd -= dt;
        if (a.cd > 0) return true;
        a.cd = 1;
        const on = w.enemiesNear(a.x, a.y, a.r).filter((e) => !e.dead);
        if (on.length) {
          const e = on[w.rng.int(on.length)];
          this.carry(a.src, e.x, e.y);
        }
        return true;
      }
      case 'chill':
        if (a.t + dt >= a.ttl) for (const e of w.enemiesNear(a.x, a.y, a.r)) if (!e.def.boss) e.frozen = Math.max(e.frozen, a.n);
        return true;
      case 'thrown': {
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        if (a.t + dt >= a.ttl - 0.02) {
          if (this.fusion.active && (this.fusion.has(a.src) || a.tag & (TAG_HOP | TAG_HOPTOSS)) && this.fusion.land(a.src, a.tx, a.ty, a)) return false;
          const p = a.p ?? {};
          this.landing = true;
          this.boom(a.tx, a.ty, (p.boom ?? 40) * this.areaMul, a.dmg || 2 * D, p);
          this.landing = false;
          if (p.chain) {
            const first = w.enemiesNear(a.tx, a.ty, 60)[0];
            if (first) this.chainZap(first, p.chain, (a.dmg || 2 * D) * 0.6);
          }
          return false;
        }
        return true;
      }
      case 'faller': {
        // 위에서 떨어져 목표 높이에 닿으면 쾅 (운석·별·피자·고래·망치·독수리·동전)
        // 다듬은 비 · 낙하: 가속 · 맡은 적 따라가기 · 급강하 (sky.ts). 닿으면 아래 예전 착지로 터진다
        if (SKY.has(a) && skyMove(this, a, dt)) return true;
        if (a.y < -20) {
          a.y += 400 * dt;
          return true;
        }
        const k = (a.p?.size ?? 0) > 50 ? 420 * dt : 560 * dt;
        const dx = a.tx - a.x;
        const dy = a.ty - a.y;
        const d = Math.hypot(dx, dy);
        if (d <= k) {
          if (this.fusion.active && (this.fusion.has(a.src) || a.tag & (TAG_HOP | TAG_HOPTOSS)) && this.fusion.land(a.src, a.tx, a.ty, a)) return false;
          const r = (a.r || a.p?.radius || 30) * this.areaMul;
          this.landing = true;
          this.boom(a.tx, a.ty, r, a.dmg, a.p ?? undefined);
          this.landing = false;
          if (r >= 80) w.emit({ type: 'shake', power: 0.6 });
          return false;
        }
        a.x += (dx / d) * k;
        a.y += (dy / d) * k;
        return true;
      }
      case 'trap': {
        // 날아가는 중: 자리에서 꽂힐 곳까지 (그리기가 포물선으로 띄운다). 꽂히면 "착"
        const fx = !w.config.fxOld;
        if (a.t < TRAP_FLY_SEC) {
          const k = Math.min(1, (a.t + dt) / TRAP_FLY_SEC);
          if (fx) {
            // 다듬은 뒤: 옆으로 a.dir 만큼 부푼 곡선으로 휘어 날아간다 (높이 a.n 은 그리기가 띄운다)
            const d = Math.hypot(a.tx - a.vx, a.ty - a.vy) || 1;
            const cx = (a.vx + a.tx) / 2 - ((a.ty - a.vy) / d) * a.dir;
            const cy = (a.vy + a.ty) / 2 + ((a.tx - a.vx) / d) * a.dir;
            const u = 1 - k;
            a.x = u * u * a.vx + 2 * u * k * cx + k * k * a.tx;
            a.y = u * u * a.vy + 2 * u * k * cy + k * k * a.ty;
          } else {
            a.x = a.vx + (a.tx - a.vx) * k;
            a.y = a.vy + (a.ty - a.vy) * k;
          }
          if (k >= 1) this.add('ring', a.tx, a.ty, { ttl: 0.3, r: Math.min(a.r, 30), emoji: a.p?.color ?? '#ff8a3c' });
          return true;
        }
        // 밟히면 터진다 (left 번까지, 터진 뒤 잠깐 쉼)
        if (a.cd > 0) {
          a.cd -= dt;
          return true;
        }
        if (fx && (a.boost ?? 0) > 0) {
          // 밟힌 뒤 깜박이는 중 (TRAP.fuse 초): 다 깜박이면 아래에서 터진다
          a.boost = (a.boost ?? 0) - dt;
          if (a.boost > 0) return true;
          a.boost = 0;
        } else {
          const on = w.enemiesNear(a.x, a.y, 16);
          if (on.length === 0) return true;
          if (fx) {
            // 다듬은 뒤: 밟히면 바로 말고 깜박인 뒤 터진다. 밟은 적은 그동안 묶인다 (날리는 함정은 터질 때까지만)
            a.boost = TRAP.fuse;
            for (const e of on) {
              if (e.def.boss) continue;
              e.held = Math.max(e.held, a.p?.knock ? TRAP.fuse + 0.05 : BALANCE.chaos.trapRootSec);
              e.pack = null;
            }
            return true;
          }
        }
        if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
          // v3: 밟히는 순간 터지는 대신 그것이 B 가 된다
          this.fusion.act3(a.src, a.x, a.y, w.enemiesNear(a.x, a.y, 16)[0] ?? null, a);
          a.left--;
          a.cd = 0.4;
          return a.left > 0;
        }
        const p = a.p ?? {};
        if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, a.x, a.y, w.enemiesNear(a.x, a.y, 16)[0] ?? null, a);
        // 밟은 자리 근처 적은 묶인다 (멈춤). 스프링은 묶는 대신 날린다
        for (const e of [...w.enemiesNear(a.x, a.y, Math.max(20, a.r * 0.6))]) {
          if (e.def.boss) continue;
          if (p.knock) this.push(e, a.x, a.y, p.knock);
          else {
            e.held = Math.max(e.held, BALANCE.chaos.trapRootSec);
            e.pack = null;
          }
        }
        this.boom(a.x, a.y, a.r, a.dmg, p);
        this.add('ring', a.x, a.y, { ttl: 0.3, r: a.r, emoji: p.color ?? '#ffb347' });
        this.carry(a.src, a.x, a.y);
        if (this.fusion.active) this.fusion.trigger(a.src, a);
        a.left--;
        a.cd = 0.4;
        return a.left > 0;
      }
      case 'walker':
        return this.stepWalker(a, dt);
      case 'cast': {
        // 마법진이 다 차면 발동
        if (a.t + dt < a.ttl) return true;
        const spec = ARMS[a.src];
        if (spec && a.tag & TAG_MINI) {
          // 실린 주문: 이 자리 반경 a.r 에 a.n 초
          this.spellAt(spec, a.x, a.y, a.r, a.n);
          return false;
        }
        if (spec && this.lv(a.src) > 0) {
          this.curMul = a.m;
          this.curRange = this.rangeOf(spec);
          this.lastSpell = [];
          const m3c = this.fusion.mode === 3 && this.fusion.has(a.src);
          const ok = m3c ? true : this.fire(spec);
          // v3: 주문 대신 마법진 둘레 세 곳에서 그것이 B 가 된다 (드물어서 두 배)
          if (m3c) for (let i = 0; i < 3; i++) this.fusion.act3(a.src, a.x + w.rng.range(-36, 36), a.y + w.rng.range(-26, 26), null, a, V3.rare);
          if (ok && this.fusion.mode === 4 && this.fusion.has(a.src)) for (const q of w.enemiesNear(a.x, a.y, 70).slice(0, 4)) this.fusion.act4(a.src, q.x, q.y, q, a);
          this.curMul = 1;
          this.curRange = DEFAULT_RANGE;
          // 나르는 주문: 마법진 둘레 세 곳에서 연다
          if (ok && this.carried.has(a.src)) for (let i = 0; i < 3; i++) this.carry(a.src, a.x + w.rng.range(-34, 34), a.y + w.rng.range(-24, 24));
          // 갈래 약속: 주문이 아닌 주문(얼음 폭풍·블랙홀·공중 부양…)도 '걸린 적' 을 낸다 (마법진 둘레)
          if (ok && this.fusion.active && this.fusion.has(a.src)) {
            const got = this.lastSpell.filter((e) => !e.dead);
            this.fusion.cast(a.src, a.x, a.y, got.length ? got : this.fusion.near(a.x, a.y, 140));
          }
        }
        return false;
      }
      case 'ray': {
        // 늘 이어진 줄기 (keepRays). 무기 자리에서 나가 표적에 붙고, 오래 붙을수록 세진다. a.n = 같은 적에 붙은 시간
        const spec = ARMS[a.src];
        if (!spec || this.lv(a.src) <= 0) return false;
        const C = BALANCE.chaos;
        const m = this.mounts.get(a.src);
        if (m) {
          a.x = m.x;
          a.y = m.y - (a.dir === -1 ? 10 : 0);
        }
        const mini = (a.tag & TAG_MINI) !== 0;
        const old = !!w.config.fxOld;
        // 다듬기 2차: 쿨 2초+ 광선은 충전 → 화면 끝까지 꿰뚫는 한 방
        if (!old && !mini && a.dir !== -1 && spec.kind === 'beam' && spec.cd >= BEAM.chargeCd) return this.stepChargeBeam(a, spec, m);
        // 실린 줄기는 열린 자리에 머물러 그 둘레(160)만 본다
        const from = m ?? { x: a.x, y: a.y, wall: 0 };
        const range = mini ? 160 : this.rangeOf(spec);
        let t = a.target && !a.target.dead && this.visible(a.target) && dist2(a.x, a.y, a.target.x, a.target.y) <= range * range ? a.target : null;
        if (!t) {
          // 개선 floor: 달군 몫을 다음 적으로 일부 넘긴다 (전: 죽이면 처음부터 다시 달궈 레벨 업으로 빨리 죽일수록 덜 셌다)
          this.flHeatKeep(a);
          a.n = 0;
          a.left = 0;
          a.trail = 0;
          if (a.dir === -1) {
            // 번개: 같은 무기의 다른 줄기가 안 잡은 적
            const taken = new Set<number>();
            for (const o of this.actors) if (o !== a && o.kind === 'ray' && o.src === a.src && o.target) taken.add(o.target.id);
            const pool = this.inZone(from, range).filter((e) => !taken.has(e.id));
            t = pool.length ? pool[this.w.rng.int(pool.length)] : null;
          } else t = this.pickTarget('strong', from, range);
          a.target = t;
          if (t && this.fusion.active && this.fusion.has(a.src)) this.fusion.rayRetarget(a.src, a);
          // 다듬기 2차: 빛은 끝점이 새 표적으로 쓸고 가고, 번개는 방전 박자를 줄기마다 조금씩 어긋나게
          if (t && !old && a.dir !== -1) this.beamSweepStart(a);
          if (t && !old && a.dir === -1 && a.cd <= 0) a.cd = w.config.paceOld ? w.rng.range(0, ZAP.phase) : this.zapBeat(a.src);
        }
        if (!t) return true;
        a.tx = t.x;
        a.ty = t.y;
        if (!old && a.dir !== -1) this.beamSweepStep(a, t);
        a.n += dt;
        if (a.dir !== -1) {
          this.aim.set(a.src, Math.atan2(t.y - a.y, t.x - a.x));
          this.firedAt.set(a.src, w.time);
        }
        a.cd -= dt;
        if (a.cd <= 0) {
          // 다듬기 2차: 번개는 늘 붙은 촉수 대신 ZAP.tick 마다 한 번 방전 (그동안 피해를 모아서)
          const tick = !old && a.dir === -1 ? (w.config.paceOld ? ZAP.tick : PACE.zapTick) : 0.1;
          // 12-01: 한 무기의 번개 줄기는 같은 박자에 한꺼번에 (줄기마다 어긋나면 초당 5번 번쩍였다)
          a.cd = !old && a.dir === -1 && !w.config.paceOld ? this.zapBeat(a.src) : this.auBeamTick(a, tick);
          const p = this.eff(spec).p;
          const ramp = Math.min(C.rayRampMax, 1 + C.rayRampPerSec * (a.n + this.flHeat(a)));
          a.m = ramp;
          const dmg = ((p.dmg ?? 2) * this.D * this.dmgMul(spec) / Math.max(0.3, this.cooldownOf(a.src))) * tick * 0.5 * ramp * (mini ? a.dmg : 1);
          if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
            this.hit(t, dmg * V3.keepA, p, w.newChain(1));
            if (!t.dead) this.fusion.act3(a.src, t.x, t.y, t, null, ramp);
          } else {
            this.hit(t, dmg, p, w.newChain(1));
            if (this.fusion.mode === 4 && this.fusion.has(a.src) && !t.dead) this.fusion.act4(a.src, t.x, t.y, t, a, { kind: 'line', x1: a.x, y1: a.y, x2: t.x, y2: t.y });
          }
          if (!mini) this.lvfixPierce(a, spec, p, t, dmg);
          if (p.chain && a.n < tick) this.chainZap(t, p.chain, dmg);
          if (this.fusion.active && this.fusion.has(a.src) && !t.dead) this.fusion.ray(a.src, a, t, ramp);
          // 나르는 줄기 (특수): 같은 적에 붙어 배율이 0.5 오를 때마다 (×1.5·×2·…·×4), ×4 뒤로는 1.2초마다 붙은 적 자리에서 연다
          if (this.carried.has(a.src)) {
            const lvl = Math.floor(ramp * 2);
            if (lvl >= 3 && lvl > a.left) {
              a.left = lvl;
              this.carry(a.src, t.x, t.y);
            } else if (ramp >= C.rayRampMax) {
              a.trail += tick;
              if (a.trail >= 1.2) {
                a.trail = 0;
                this.carry(a.src, t.x, t.y);
              }
            }
          }
        }
        return true;
      }
      case 'tossed': {
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        if (a.t + dt < a.ttl - 0.02) return true;
        const p = a.p ?? {};
        // 개선 tossblast: 한 번 터지는 것은 안 튕기고 떨어진 자리에서 크게 한 번 (적이 없어도 터짐)
        const one = !w.isOld('tossblast') && TOSS_ONE.has(a.src ?? '');
        const oneR = one ? ((p.boom ?? 30) + TOSS_FX.perBounce * Math.max(0, (p.bounce ?? TOSS_BOUNCE) - TOSS_BOUNCE)) * this.areaMul : 0;
        let hitE: Enemy | null = null;
        for (const e of w.enemiesNear(a.tx, a.ty, 24)) if (!e.dead && !a.hits!.has(e.id)) { hitE = e; break; }
        if (one && !hitE && p.boom) {
          this.boom(a.tx, a.ty, oneR, a.dmg * TOSS_FX.boomK, p);
          if (TOSS_FIRE.has(a.src ?? '')) w.addZone({ x: a.tx, y: a.ty, radius: oneR * TOSS_FX.fireR, dps: a.dmg * TOSS_FX.fireDps, ttl: TOSS_FX.fireTtl, chainId: w.newChain(1), source: 'exp' });
        }
        if (hitE) {
          a.hits!.add(hitE.id);
          const m3t = this.fusion.mode === 3 && this.fusion.has(a.src) && this.fusion.act3(a.src, a.tx, a.ty, hitE, a) !== 0;
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, a.tx, a.ty, hitE, a);
          if (!m3t) this.hit(hitE, a.dmg, p, w.newChain(1));
          if (p.boom && !m3t) this.boom(a.tx, a.ty, one ? oneR : Math.min(24, p.boom * 0.4) * this.areaMul, a.dmg * (one ? TOSS_FX.boomK : 0.35), p);
          if (one && TOSS_FIRE.has(a.src ?? '')) w.addZone({ x: a.tx, y: a.ty, radius: oneR * TOSS_FX.fireR, dps: a.dmg * TOSS_FX.fireDps, ttl: TOSS_FX.fireTtl, chainId: w.newChain(1), source: 'exp' });
          if (p.chain) this.chainZap(hitE, p.chain, a.dmg * 0.5);
          this.add('ring', a.tx, a.ty, { ttl: 0.2, r: 12, emoji: '#ffd36b' });
          this.carry(a.src, a.tx, a.ty);
          if (this.fusion.active && this.fusion.has(a.src)) this.fusion.hit(a.src, hitE, a.tx, a.ty, a);
        }
        let hopped = false;
        if (a.left > 0 && !one) {
          // 아직 안 맞힌 가장 가까운 적에게 통 튕겨 간다
          let next: Enemy | null = null;
          let bd = 140 * 140;
          for (const e of w.enemies) {
            if (e.dead || a.hits!.has(e.id) || !this.visible(e)) continue;
            const d = dist2(a.tx, a.ty, e.x, e.y);
            if (d < bd) {
              bd = d;
              next = e;
            }
          }
          if (next) {
            const b = this.lob('tossed', a.tx, a.ty, next.x, next.y, 380);
            if (b) {
              b.p = p;
              b.emoji = a.emoji;
              b.dmg = a.dmg * 0.85;
              b.src = a.src;
              b.left = a.left - 1;
              b.hits = a.hits;
              b.m = a.m;
              b.dir = 0;
              hopped = true;
            }
          }
        }
        if (!hopped && this.fusion.active && this.fusion.has(a.src)) this.fusion.tossEnd(a.src, a);
        return false;
      }
      case 'swarm': {
        // 다듬기 2차: 무기 자리에서 막 나온 떼는 한 마리씩 날아가는 중 (다 닿으면 구름)
        const fl = this.fxLines.flock.get(a.id);
        if (fl && fl.formed < 0) {
          this.stepFlock(a, fl, dt);
          return true;
        }
        // 구름: 몰린 곳으로 흘러가 덮은 적을 0.25초마다 갉는다
        const p = a.p ?? {};
        let t = a.target && !a.target.dead && this.visible(a.target) ? a.target : null;
        if (!t) {
          t = this.pickTarget('dense', { x: a.x, y: a.y, wall: 0 }, 220) ?? this.pickTarget('dense', undefined, this.LINE - 50);
          a.target = t;
        }
        if (t) {
          const dx = t.x - a.x;
          const dy = t.y - a.y;
          const d = Math.hypot(dx, dy) || 1;
          // 개선 flock: 구름 째 나가는 동안 (적에 닿기 전) 은 빠르게 날아간다
          const fly = !w.config.fxOld && !w.isOld('flock') && d > a.r * 0.6 && !a.left;
          if (!fly && !w.isOld('flock')) a.left = 1;
          const sp = Math.min(d / dt, (p.speed ?? 220) * (fly ? SWARM.speed : 0.6));
          a.x += (dx / d) * sp * dt;
          a.y += (dy / d) * sp * dt;
        }
        a.cd -= dt;
        if (a.cd <= 0) {
          a.cd = 0.25;
          const chainId = w.newChain(1);
          const under = [...w.enemiesNear(a.x, a.y, a.r)];
          if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
            const ch3 = w.newChain(1);
            for (const e of under) if (!e.dead) this.hit(e, a.dmg * 0.5 * V3.keepA, p, ch3);
            for (const e of under.filter((q) => !q.dead).slice(0, 4)) this.fusion.act3(a.src, e.x, e.y, e, null);
            return true;
          }
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) for (const e of under.filter((q) => !q.dead).slice(0, 3)) this.fusion.act4(a.src, e.x, e.y, e, a);
          for (const e of under) {
            if (e.dead) continue;
            // 붙은 적: 느려지고 모든 피해를 더 받는다 (다른 무기를 돕는 약화). 직접 피해는 작게
            e.infest = Math.max(e.infest, BALANCE.chaos.infestSec);
            e.pack = null;
            this.hit(e, a.dmg * 0.5, p, chainId);
          }
          if (p.chain && under.length > 0 && w.rng.chance(0.3)) this.chainZap(under[0], p.chain, a.dmg);
          if (this.carried.has(a.src) && under.length > 0) {
            const e = under[w.rng.int(under.length)];
            this.carry(a.src, e.x, e.y);
          }
          if (this.fusion.active && this.fusion.has(a.src)) this.fusion.cloud(a.src, a, under.filter((e) => !e.dead));
        }
        return true;
      }
      case 'soul': {
        // 처치한 적의 혼이 정령에게 빨려 간다
        let d: Actor | null = null;
        for (const x of this.actors) if (x.kind === 'drone' && x.id === a.n) d = x;
        if (!d) return false;
        const dx = d.x - a.x;
        const dy = d.y - a.y;
        const dist = Math.hypot(dx, dy) || 1;
        const sp = (140 + 560 * Math.min(1, a.t / 0.7)) * (this.w.isOld('artpace') ? 1 : ART_PACE.soul);
        if (dist <= sp * dt + 6) {
          d.left++;
          // 나르는 정령: 혼 둘마다, 그 혼이 빠져나온 (적이 죽은) 자리에서
          if (this.carried.has(d.src)) {
            this.curDepth = d.depth;
            this.carry(d.src, a.tx, a.ty);
          }
          if (this.fusion.active && this.fusion.has(d.src)) {
            this.curDepth = d.depth;
            this.fusion.soul(d.src, d, a.tx, a.ty);
          }
          return false;
        }
        a.x += (dx / dist) * sp * dt;
        a.y += (dy / dist) * sp * dt;
        return true;
      }
      case 'stamp': {
        const sf = w.config.fxOld ? undefined : this.unitFx.get(a.id);
        if (sf) return this.stepStamp(a, sf, dt);
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        const reach = a.p?.size ?? TRAMPLE_R;
        for (const e of w.enemiesNear(a.x, a.y, reach)) {
          if (a.hits!.has(e.id) || e.pileCol >= 0) continue;
          a.hits!.add(e.id);
          if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
            this.fusion.act3(a.src, e.x, e.y, e, a);
            continue;
          }
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, e.x, e.y, e, a);
          // 밟힌 적만 맞는다 (밟을 때마다 범위 폭발을 냈더니 몰린 적에게 몇 배로 들어가 펭귄·코끼리가 압도적이었다)
          this.hit(e, a.dmg, a.p ?? {}, w.newChain(1));
          this.add('ring', e.x, e.y, { ttl: 0.25, r: 14, emoji: '#ffd36b' });
        }
        const inside = a.vy < 0 ? a.y > -40 : a.dir > 0 ? a.x < W + 140 : a.x > -140;
        // 합성 v2: 화면 끝에 닿았을 때 (핀볼 등). 들어오는 중인 것은 빼고
        if (this.fusion.active && this.fusion.has(a.src) && a.t > 0.3 && ((a.vx > 0 && a.x > W) || (a.vx < 0 && a.x < 0) || (a.vy < 0 && a.y < 0)) && this.fusion.edge(a.src, a)) return true;
        return inside;
      }
      case 'saw': {
        // 다듬기 2차: 던진 회전체는 쫓고 돌아온다 (합성이 궤도에 묶은 것 · v2 짝 규칙이 모는 것은 빼고)
        const sv = a.tag & TAG_ORBIT || (this.fusion.mode === 2 && this.fusion.has(a.src)) ? undefined : this.fxLines.saw.get(a.id);
        if (sv) this.sawSteer(a, sv, dt);
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        let bounced = false;
        const wallOk = !sv?.back && sv?.mode !== 'orbit';
        if (wallOk && ((a.x < 10 && a.vx < 0) || (a.x > W - 10 && a.vx > 0))) {
          a.vx = -a.vx;
          bounced = true;
        }
        const top = LINE - a.r;
        if (wallOk && ((a.y < top && a.vy < 0) || (a.y > LINE - 10 && a.vy > 0))) {
          a.vy = -a.vy;
          bounced = true;
        }
        if (bounced && !(a.tag & TAG_ORBIT) && this.fusion.active && this.fusion.has(a.src)) this.fusion.bounce(a.src, a);
        a.cd -= dt;
        if (a.cd <= 0) {
          a.cd = 0.3;
          a.hits!.clear();
        }
        // 개선 sawmode: 큰 회전체 (대형 표창 · 궤도 고리 · 법륜) 는 맞는 범위도 크다
        const sawR = sv?.mode ? (14 * (SAW_SIZE[a.src ?? ''] ?? 24)) / 24 : 14;
        for (const e of w.enemiesNear(a.x, a.y, sawR)) {
          if (a.hits!.has(e.id)) continue;
          // 쫓는 회전체는 벤 적을 SAW.recut 초 동안 다시 안 벤다 (한 적 둘레를 맴돌며 갈지 않게)
          if (sv && w.time - (sv.cut.get(e.id) ?? -99) < (sv.mode === 'orbit' ? SAW_FX.orbitRecut : SAW.recut)) continue;
          a.hits!.add(e.id);
          sv?.cut.set(e.id, w.time);
          // 개선 sawmode: 공은 맞은 적에서 튕겨 나가며 조금 느려진다
          if (sv?.mode === 'ricochet') {
            const nx = a.x - e.x;
            const ny = a.y - e.y;
            const nd = Math.hypot(nx, ny) || 1;
            const vn = (a.vx * nx + a.vy * ny) / nd;
            if (vn < 0) ((a.vx -= (2 * vn * nx) / nd), (a.vy -= (2 * vn * ny) / nd));
            // 튄 쪽 앞에 다음 적이 있으면 그쪽으로 (당구처럼 이어 맞힘)
            let nb: Enemy | null = null;
            let bd = Infinity;
            for (const o of w.enemiesNear(a.x, a.y, SAW.seekR)) {
              if (o === e || o.dead || !this.visible(o) || w.time - (sv.cut.get(o.id) ?? -99) < SAW.recut) continue;
              const d = dist2(a.x, a.y, o.x, o.y);
              if ((o.x - a.x) * a.vx + (o.y - a.y) * a.vy > -0.3 * Math.sqrt(d) * Math.hypot(a.vx, a.vy) && d < bd) ((bd = d), (nb = o));
            }
            if (nb) {
              const g = Math.atan2(nb.y - a.y, nb.x - a.x);
              const s0 = Math.hypot(a.vx, a.vy);
              ((a.vx = Math.cos(g) * s0), (a.vy = Math.sin(g) * s0));
            }
            const cur = Math.hypot(a.vx, a.vy) || 1;
            const sp = Math.max(sv.sp * SAW_FX.minK, cur * SAW_FX.bounceK);
            ((a.vx *= sp / cur), (a.vy *= sp / cur));
          }
          if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
            this.fusion.act3(a.src, e.x, e.y, e, a);
            continue;
          }
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, e.x, e.y, e, a);
          this.hit(e, a.dmg, a.p ?? {}, w.newChain(1));
          this.carry(a.src, e.x, e.y);
          if (this.fusion.active && this.fusion.has(a.src)) this.fusion.hit(a.src, e, e.x, e.y, a);
        }
        // 돌아와 자리에 닿으면 끝
        if (sv?.back && dist2(a.x, a.y, sv.hx, sv.hy) < 14 * 14) return false;
        return true;
      }
      case 'vortex': {
        for (const e of w.enemiesNear(a.x, a.y, a.r)) {
          if (e.def.boss || e.pileCol >= 0 || e.ccImmune > 0) continue;
          e.pack = null;
          const dx = a.x - e.x;
          const dy = a.y - e.y;
          const d = Math.hypot(dx, dy) || 1;
          const pm = BALANCE.chaos.pullMul;
          // 한가운데 한 몸 거리 안으로는 더 안 끈다 (한 점으로 모여 겹치지 않게)
          const pull = Math.min(Math.max(0, d - e.radius), 160 * pm * dt);
          e.x += (dx / d) * pull - (dy / d) * 60 * pm * dt;
          e.y += w.liftMove(e, (dy / d) * pull + (dx / d) * 60 * pm * dt);
          e.held = Math.max(e.held, 0.1);
        }
        if (a.t + dt >= a.ttl) {
          this.boom(a.x, a.y, (a.p?.boom ?? 60) * this.areaMul, a.dmg, a.p ?? undefined);
          if ((a.p?.boom ?? 0) >= 100) w.emit({ type: 'shake', power: 0.7 });
        }
        return true;
      }
      case 'bubble': {
        for (const e of a.grabbed!) {
          // 저항 중인 적은 거품에 안 잡혀 있다 (합성 판 잠금 막기)
          if (e.dead || e.ccImmune > 0) continue;
          e.held = Math.max(e.held, 0.1);
          e.pack = null;
          e.y += w.liftMove(e, -30 * dt);
        }
        if (a.t + dt >= a.ttl) {
          const chainId = w.newChain(1);
          for (const e of a.grabbed!) if (!e.dead) this.hit(e, a.dmg, a.p ?? {}, chainId);
        }
        return true;
      }
      case 'drone': {
        // 화면 가운데 아래쪽을 돌며 사거리 안 가장 앞의 적을 쏜다
        if (this.lv(a.src) <= 0) return false;
        const mini = (a.tag & TAG_MINI) !== 0;
        const df = mini || w.config.fxOld ? undefined : this.droneFx(a);
        // 개선 spirit 2 · 3: 정령마다 제 공격 (실린 정령 · 예전 연출 · 꼬리표 spirit 은 그대로)
        const S = df && !w.isOld('spirit') ? (a.src === 'arm_sl_angel' && !w.isOld('angel') ? ANGEL_ARROW : SPIRIT.by[a.src]) : undefined;
        // 합친 정령은 재료 반응이 맞힘마다 붙어서, 쿨을 덜 늘리고 (SPIRIT.fusedCd) 한 번 피해는 그만큼 낮춘다
        const sCd = S ? (this.fusion.active && this.fusion.has(a.src) ? 1 + (S.cd - 1) * SPIRIT.fusedCd : S.cd) : 1;
        if (mini) {
          // 실린 정령: 열린 자리에 떠서 머문다
          a.x = a.tx + Math.cos(a.t * 2.2) * 14;
          a.y = a.ty + Math.sin(a.t * 3.1) * 8;
        } else if (df) this.moveDrone(a, df, dt);
        else {
          const k = a.n * 1.7 + w.time * 1.2;
          a.x = W / 2 + Math.cos(k) * 120;
          a.y = LINE - 110 + Math.sin(k * 1.3) * 40;
        }
        a.cd -= dt;
        if (a.cd <= 0) {
          // 레벨이 오르면 바로 반영되게 쏠 때마다 다시 계산 (실린 정령은 열릴 때 정한 세기)
          const spec = ARMS[a.src];
          const p = this.eff(spec).p;
          if (!mini) a.dmg = (p.dmg ?? 0.6) * this.D * this.dmgMul(spec) * this.spiritOver(spec);
          // 개선 spirit2: 무기 표의 겨눌 대상 (감시의 눈 = 단단한 적)
          const t = this.pickTarget((!w.isOld('spirit2') && p.target) || 'front', { x: a.x, y: a.y, wall: 0 }, a.r);
          a.cd = this.cooldownOf(a.src) * (this.fusion.active ? this.fusion.droneRate(a) : 1) * sCd;
          // 다듬기 2차: 정령마다 리듬이 조금씩 다르다
          if (df) a.cd *= 1 + w.rng.range(-DRONE.cdJit, DRONE.cdJit);
          if (t) {
            const g = Math.atan2(t.y - a.y, t.x - a.x);
            if (S) this.spiritAttack(a, t, p, (a.dmg * S.dmg * sCd) / S.cd, S, false);
            else this.bullet(a.src, a.x, a.y, g, p, a.dmg, a.r, 0);
            // 쏠 때 뒤로 밀림 (반동)
            if (df) ((df.aim = g), (df.shot = w.time), (a.vx -= Math.cos(g) * DRONE.recoil), (a.vy -= Math.sin(g) * DRONE.recoil));
          }
        }
        // 혼을 SOUL_BURST 개 모으면 터진다: 사방으로 혼탄 열여섯 발 (실린 정령은 다섯 개에 여덟 발, 터지면 끝)
        if (a.left >= (mini ? SOUL_BURST / 2 : this.fusion.has(a.src) ? V2.spiritBurst : SOUL_BURST)) {
          a.left = 0;
          const p = this.eff(ARMS[a.src]).p;
          const bp = { ...p, pierce: (p.pierce ?? 0) + 1 };
          // 개선 spirit 3: 합친 정령은 혼탄에 합성 규칙이 붙어 있어 고리를 남기되 SPIRIT.fusedRing 발 (피해는 그만큼 세게)
          const fusedS = !!S && this.fusion.active && this.fusion.has(a.src);
          const n = this.thinN(mini ? 8 : fusedS ? SPIRIT.fusedRing : 16, a.src);
          const replaced = this.fusion.active && this.fusion.has(a.src) && this.fusion.burst(a.src, a);
          const bt = !replaced && S && !fusedS ? this.pickTarget((!w.isOld('spirit2') && p.target) || 'front', { x: a.x, y: a.y, wall: 0 }, a.r * 1.2) : null;
          if (bt && S) this.spiritAttack(a, bt, p, a.dmg * S.dmg * SPIRIT.burstMul, S, true);
          else if (!replaced && (!S || fusedS)) {
            for (let i = 0; i < n; i++) {
              const b = this.bullet(a.src, a.x, a.y, (i / n) * Math.PI * 2, bp, a.dmg * 2.5 * (fusedS ? 16 / n : 1), mini ? 220 : 360, 0);
              if (b) b.tag |= TAG_BURSTB;
            }
          }
          this.add('ring', a.x, a.y, { ttl: 0.5, r: mini ? 36 : 60, emoji: p.color ?? '#b4a0ff' });
          if (!mini) w.emit({ type: 'shake', power: 0.25 });
          if (mini) return false;
        }
        return true;
      }
      case 'storm': {
        if (a.n === 1) {
          // 벼락 한 줄기 (strikes): 예고점이 맡은 적을 따라가다 ttl 에 내리친다
          const e = a.target;
          if (e && !e.dead) {
            a.x = e.x;
            a.y = e.y;
          }
          if (a.t < a.ttl) return true;
          w.emit({ type: 'bolt', kind: 'lightning', x1: a.x + w.rng.range(-15, 15), y1: 0, x2: a.x, y2: a.y });
          this.boom(a.x, a.y, a.r, a.dmg, a.p ?? undefined, false, w.newChain(1));
          return false;
        }
        a.cd -= dt;
        if (a.cd <= 0) {
          // 간격을 흔든다: 가끔 연달아, 보통은 0.1~0.27초 (평균은 예전 0.15 그대로)
          a.cd = w.config.fxOld ? 0.15 : w.rng.chance(STORM.burst) ? w.rng.range(STORM.burstMin, STORM.burstMax) : w.rng.range(STORM.min, STORM.max);
          const e = this.pickTarget('random', undefined, a.r);
          if (e) {
            w.emit({ type: 'bolt', kind: 'lightning', x1: e.x + w.rng.range(-20, 20), y1: 30, x2: e.x, y2: e.y });
            this.boom(e.x, e.y, 22, a.dmg, a.p ?? undefined);
          }
        }
        return true;
      }
      case 'sweep': {
        const sf = w.config.fxOld ? undefined : this.unitFx.get(a.id);
        if (sf) return this.stepSweep(a, sf, dt);
        a.y += a.vy * dt;
        const half = a.r;
        const wide = half >= 50;
        for (const e of w.enemies) {
          if (e.dead || a.hits!.has(e.id) || Math.abs(e.y - a.y) > 16 + e.radius) continue;
          if (!wide && Math.abs(e.x - a.x) > half + e.radius) continue;
          a.hits!.add(e.id);
          if (a.p?.knock) {
            e.ky -= a.p.knock * this.w.knockScale(e, a.p.knock);
            e.pack = null;
          }
          this.hit(e, a.dmg, a.p ?? {}, w.newChain(1));
        }
        return true;
      }
      case 'meteor': {
        // 다듬은 운석 (비 규칙, sky.ts). 닿으면 아래 예전 착지로 터진다
        if (SKY.has(a) && skyMove(this, a, dt)) return true;
        if (a.y < -20) {
          a.y += 400 * dt;
          return true;
        }
        const k = 520 * dt;
        const dx = a.tx - a.x;
        const dy = a.ty - a.y;
        const d = Math.hypot(dx, dy);
        if (d <= k) {
          this.boom(a.tx, a.ty, 48 * this.areaMul, 2.5 * D);
          return false;
        }
        a.x += (dx / d) * k;
        a.y += (dy / d) * k;
        return true;
      }
      case 'sheep':
      case 'soldier': {
        const speed = a.kind === 'sheep' ? 150 : 90;
        const t = this.nearestInZone(a.x, a.y, a.r || this.curRange);
        if (t) {
          const dx = t.x - a.x;
          const dy = t.y - a.y;
          const d = Math.hypot(dx, dy) || 1;
          a.vx = (dx / d) * speed;
          a.vy = (dy / d) * speed;
          a.dir = dx >= 0 ? 1 : -1;
          if (d < t.radius + 10) {
            this.boom(a.x, a.y, a.kind === 'sheep' ? 58 : 46, (a.kind === 'sheep' ? 3 : 2.5) * D);
            return false;
          }
        } else {
          a.vx = 0;
          a.vy = -speed * 0.3;
        }
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        return a.y > -30;
      }
      case 'banana':
      case 'shell':
      case 'fireball': {
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        if (a.t + dt >= a.ttl - 0.02) {
          if (a.kind === 'banana') {
            this.boom(a.tx, a.ty, 56, 3 * D);
            const bits = Math.max(5, a.n);
            this.curMul = a.m;
            // 개선 floor: 조각이 둘레 적을 노린다 (남는 조각만 아래 고리로)
            for (let i = this.flBits(a, bits); i < bits; i++) {
              const ang = (i / bits) * Math.PI * 2 + w.rng.range(-0.3, 0.3);
              this.lob('bananaBit', a.tx, a.ty, a.tx + Math.cos(ang) * 80, a.ty + Math.sin(ang) * 80, 230);
            }
            this.curMul = 1;
          } else if (a.kind === 'shell') this.boom(a.tx, a.ty, 46, 2.5 * D);
          else this.boom(a.tx, a.ty, 34, 1.5 * D, { ignite: true });
          return false;
        }
        return true;
      }
      case 'bananaBit': {
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        if (a.t + dt >= a.ttl - 0.02) {
          this.boom(a.x, a.y, 34, 2 * D);
          return false;
        }
        return true;
      }
      case 'plane': {
        a.x += a.vx * dt;
        const gap = a.n || 26;
        const before = Math.floor((a.x - a.vx * dt) / gap);
        // 개선 skyfall: left -1 = 폭격기 무기가 띄운 그림 (폭탄은 무기가 따로 떨굼)
        if (a.left !== -1 && Math.floor(a.x / gap) !== before && a.x > 10 && a.x < W - 10) {
          this.curMul = a.m;
          const b = this.add('bomb', a.x, a.y + 8, { tx: a.x, ty: a.ty + w.rng.range(-20, 20), vy: 520, ttl: 2 });
          if (b && a.emoji) b.emoji = '🎁';
          this.curMul = 1;
        }
        return true;
      }
      case 'bomb': {
        a.y += a.vy * dt;
        if (a.y >= a.ty) {
          this.boom(a.x, a.ty, 40, 2 * D);
          return false;
        }
        return true;
      }
      case 'dino':
      case 'cow':
      case 'train': {
        a.x += a.vx * dt;
        a.y += a.vy * dt;
        const half = a.kind === 'train' ? 60 : 0;
        const reach = a.kind === 'train' ? 24 : TRAMPLE_R;
        for (const e of w.enemiesNear(a.x, a.y, reach + half)) {
          if (a.hits!.has(e.id) || e.pileCol >= 0) continue;
          if (a.kind === 'train' && Math.abs(e.y - a.y) > 24 + e.radius) continue;
          a.hits!.add(e.id);
          if (a.kind === 'train') w.hitFromExp(e, e.def.boss ? 6 * D : Math.max(e.hp + 1, 6 * D), w.newChain(1), 0);
          else {
            this.hit(e, (a.kind === 'dino' ? 3 : 2.5) * D, {}, w.newChain(1));
            this.add('ring', e.x, e.y, { ttl: 0.25, r: 14, emoji: '#ffd36b' });
          }
        }
        if (a.kind === 'cow') return a.y > -40;
        return a.dir > 0 ? a.x < W + 140 : a.x > -140;
      }
      case 'cannon': {
        const shots = Math.floor((a.t - 0.3) / 0.35) + 1;
        const fired = 4 - a.n;
        if (a.t >= 0.3 && shots > fired && a.n > 0) {
          a.n--;
          const t = this.pickTarget('dense', undefined, this.curRange) ?? this.randomPoint(this.curRange);
          this.curMul = a.m;
          this.lob('shell', a.x, a.y, t.x, t.y, 520);
          this.curMul = 1;
        }
        return true;
      }
      case 'donkey': {
        a.vy += 900 * dt;
        a.y += a.vy * dt;
        if (a.vy > 0 && w.enemiesNear(a.x, a.y, 14)[0]) {
          this.boom(a.x, a.y, 55, 3.5 * D);
          a.vy = -330;
          a.n++;
        }
        if (a.n >= 0 || a.y >= LINE - 10) {
          this.boom(a.x, Math.min(a.y, LINE - 10), 80, 4 * D);
          return false;
        }
        return true;
      }
      case 'ufo': {
        if (a.t < 1) {
          a.x += (a.tx - a.x) * Math.min(1, dt * 4);
          return true;
        }
        const beam = a.n || 30;
        if (a.t < 2.6) {
          for (const e of w.enemies) {
            if (e.dead || e.def.boss || e.pileCol >= 0 || Math.abs(e.x - a.x) > beam || e.y < a.y) continue;
            if (!a.grabbed!.includes(e)) {
              a.grabbed!.push(e);
              e.pack = null;
            }
          }
          for (const e of a.grabbed!) {
            if (e.dead || e.ccImmune > 0) continue;
            e.y += w.liftMove(e, -80 * dt);
            e.x += (a.x - e.x) * Math.min(1, dt * 3);
            e.held = Math.max(e.held, 0.2);
          }
          return true;
        }
        if (a.grabbed!.length > 0) {
          for (const e of a.grabbed!) if (!e.dead) this.boom(e.x, e.y, 40, 4 * D);
          a.grabbed!.length = 0;
        }
        a.y -= 200 * dt;
        return a.y > -60;
      }
      case 'tornado': {
        a.x += a.vx * dt;
        const pull = a.n || 110;
        for (const e of w.enemiesNear(a.x, a.y, pull)) {
          if (e.def.boss || e.pileCol >= 0) continue;
          if (!a.grabbed!.includes(e)) a.grabbed!.push(e);
          e.pack = null;
          if (a.p?.ignite) e.burn = Math.max(e.burn, 3);
          if (a.p?.ignite) this.auBurnSet(e, a.src);
          const dx = a.x - e.x;
          const dy = a.y - e.y;
          const d = Math.hypot(dx, dy) || 1;
          const pm = BALANCE.chaos.pullMul;
          const inw = d > e.radius ? 90 : 0;
          e.x += ((dx / d) * inw - (dy / d) * 120) * pm * dt;
          e.y += w.liftMove(e, ((dy / d) * inw + (dx / d) * 120) * pm * dt);
          e.held = Math.max(e.held, 0.1);
        }
        if (a.t + dt >= a.ttl) {
          this.boom(a.x, a.y, 85, 4 * D);
        }
        return true;
      }
      case 'dragon': {
        a.x += a.vx * dt;
        if (Math.floor(a.t / 0.12) !== Math.floor((a.t - dt) / 0.12)) {
          for (const e of w.enemies) {
            if (e.dead || e.y < a.y || e.y > a.y + 220 + 20 * a.n) continue;
            const spread = 18 + 4 * a.n + (e.y - a.y) * 0.25;
            if (Math.abs(e.x - (a.x + a.dir * 10)) > spread) continue;
            e.burn = Math.max(e.burn, 3);
            this.auBurnSet(e, a.src);
            w.hitFromExp(e, 0.4 * D, w.newChain(1), 0);
          }
        }
        return a.dir > 0 ? a.x < W + 60 : a.x > -60;
      }
      case 'slot': {
        if (a.t + dt >= 1.6 && !a.reels) this.spinResult(a);
        return true;
      }
      case 'cookie': {
        a.y += Math.sin(a.t * 3) * 10 * dt;
        return true;
      }
      case 'laser': {
        // 기둥: n = -1 이면 그림만 (낙뢰 손은 이미 맞힘). cd = 조준선 시간 (다듬은 기둥: 조준이 끝나는 순간 맞힌다)
        const at = a.cd > 0 ? a.cd : 0.15;
        if (a.n >= 0 && a.t < at && a.t + dt >= at) {
          const chainId = w.newChain(1);
          const top = a.ty < a.y ? 0 : a.ty;
          const dmg = a.dmg || 4 * D;
          let lowest: Enemy | null = null;
          for (const e of [...w.enemies]) {
            if (e.dead || Math.abs(e.x - a.x) > (a.r || 20) + e.radius || e.y < Math.max(0, top)) continue;
            if (!lowest || e.y > lowest.y) lowest = e;
            this.hit(e, dmg, {}, chainId);
          }
          if (this.fusion.active && this.fusion.has(a.src)) this.fusion.impact(a.src, a.x, lowest ? lowest.y : this.LINE - 120, a.r || 20, dmg);
        }
        return true;
      }
    }
    return true;
  }

  private stepBullet(a: Actor, dt: number): boolean {
    const w = this.w;
    const p = a.p ?? {};
    const W = w.field.width;
    if (a.tag & TAG_POINT) return this.stepPointMissile(a, dt);
    // 개선 sig: 나는 길 (물결 · 휘어짐 · 가속 · 갈라짐 · 되돌아옴 · 파고드는 중)
    if (this.sig.step(a, dt)) return true;
    // 미사일: 뻗어 나가며 가속 → boost 뒤 가장 가까운 적을 잡아 점점 세게 꺾는다 (잡은 적이 죽으면 다시 찾는다)
    if (p.homing && a.boost) {
      const full = shotSpeed(p, !!w.config.shotOld, !w.isOld('artpace')) * (1 + 0.15 * this.lv('arm_velocity'));
      const sp0 = Math.hypot(a.vx, a.vy) || 1;
      const want = full * clamp(MISSILE.start + a.t / (a.boost + 0.35), MISSILE.start, MISSILE.top);
      a.vx *= want / sp0;
      a.vy *= want / sp0;
      if (a.t >= a.boost) {
        let t = a.target && !a.target.dead ? a.target : null;
        if (!t) {
          // 누른 자리가 있으면(미사일 손) 그 둘레 먼저, 아니면 미사일에서 가장 가까운 적 (사거리 안)
          const near = (x: number, y: number, r: number): Enemy | null => {
            let best: Enemy | null = null;
            let bd = r * r;
            for (const e of w.enemiesNear(x, y, r)) {
              if (e.dead) continue;
              const d = (e.x - x) ** 2 + (e.y - y) ** 2;
              if (d < bd) ((bd = d), (best = e));
            }
            return best;
          };
          t = (a.tx !== a.x || a.ty !== a.y) && a.r >= 600 ? near(a.tx, a.ty, 80) : null;
          t ??= near(a.x, a.y, Math.max(160, a.r));
          a.target = t;
        }
        if (t) {
          const wantA = Math.atan2(t.y - a.y, t.x - a.x);
          const cur = Math.atan2(a.vy, a.vx);
          let dA = wantA - cur;
          while (dA > Math.PI) dA -= Math.PI * 2;
          while (dA < -Math.PI) dA += Math.PI * 2;
          const rate = Math.max(p.homing, MISSILE.turnMin) * (1 + MISSILE.turnGrow * (a.t - a.boost));
          const turn = clamp(dA, -rate * dt, rate * dt);
          a.vx = Math.cos(cur + turn) * want;
          a.vy = Math.sin(cur + turn) * want;
        }
      }
    } else if (p.homing) {
      // 유도: 목표(없으면 사거리 안 가장 앞)를 향해 돈다
      let t = a.target && !a.target.dead ? a.target : null;
      if (!t && a.tx !== a.x) {
        const near = w.enemiesNear(a.tx, a.ty, 60)[0];
        if (near) t = near;
      }
      if (!t) t = this.pickTarget('front', { x: a.x, y: a.y, wall: 0 }, 300);
      if (t) {
        a.target = t;
        const want = Math.atan2(t.y - a.y, t.x - a.x);
        const cur = Math.atan2(a.vy, a.vx);
        let dA = want - cur;
        while (dA > Math.PI) dA -= Math.PI * 2;
        while (dA < -Math.PI) dA += Math.PI * 2;
        const turn = clamp(dA, -p.homing * dt, p.homing * dt);
        const sp = Math.hypot(a.vx, a.vy);
        a.vx = Math.cos(cur + turn) * sp;
        a.vy = Math.sin(cur + turn) * sp;
      }
    }
    a.x += a.vx * dt;
    a.y += a.vy * dt;
    if (a.n > 0) {
      if ((a.x < 4 && a.vx < 0) || (a.x > W - 4 && a.vx > 0)) {
        a.vx = -a.vx;
        a.n--;
      }
      if (a.y < 4 && a.vy < 0) {
        a.vy = -a.vy;
        a.n--;
      }
    }
    if (a.x < -20 || a.x > W + 20 || a.y < -20 || a.y > w.field.height) return false;
    // 블랙홀 구슬: 날아가며 주변을 빨아들이다 끝에서 터짐
    if (p.pullOrb) {
      // 블랙홀 건 구슬이 빨아들이는 반경 (플레이 피드백: 블랙홀이 너무 커서 사기 → 70 에서 40)
      let touch = false;
      for (const e of w.enemiesNear(a.x, a.y, 40)) {
        const dx = a.x - e.x;
        const dy = a.y - e.y;
        const d = Math.hypot(dx, dy) || 1;
        // 구슬에 닿으면 그 자리에서 터진다 (11-14 끌림을 약하게 한 뒤로 끝까지 끌고 가지 못해 사거리 끝에서 헛터졌다)
        if (d < e.radius + 6) touch = true;
        if (e.def.boss) continue;
        e.pack = null;
        const pm = BALANCE.chaos.pullMul;
        const pull = Math.min(Math.max(0, d - e.radius), 100 * pm * dt);
        e.x += (dx / d) * pull;
        e.y += w.liftMove(e, (dy / d) * pull);
      }
      // 개선 floor: 닿으면 멈춰 잠깐 빨아들인 뒤 터진다 (1 = 아직 빨아들이는 중, 2 = 이제 터짐)
      const fo = this.flOrb(a, touch, dt);
      if (fo === 1) return true;
      if (fo === 2) touch = true;
      if (touch || a.t + dt >= a.ttl) {
        this.flOrbFuse(a);
        this.boom(a.x, a.y, (p.boom ?? 60) * this.areaMul, a.dmg, p);
        return false;
      }
      return true;
    }
    const size = p.tracer === 'flame' ? 10 : (p.size ?? 3) + 3;
    for (const e of w.enemiesNear(a.x, a.y, size)) {
      if (a.hits!.has(e.id)) continue;
      a.hits!.add(e.id);
      if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
        // v3: 맞는 순간 탄의 피해 대신 그것이 B 가 된다 (관통이면 계속 나간다)
        const r3 = this.fusion.act3(a.src, e.x, e.y, e, a, a.tag & TAG_BURSTB ? V3.rare : 1);
        if (r3 === 1) return false;
        if (r3 === 2) continue;
      }
      if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, e.x, e.y, e, a);
      // 나르는 총: 맞은 탄을 센다
      if (this.carried.has(a.src) && ARMS[a.src]?.cat === 'gun') this.carry(a.src, e.x, e.y);
      if (this.fusion.active) {
        if (a.tag & TAG_RICO && a.trail > 0) this.fusion.ricochet(a.x, a.y, e, a.dmg * 0.85, p, a.trail, a.src);
        if (this.fusion.has(a.src)) this.fusion.hit(a.src, e, a.x, a.y, a);
      }
      if (p.boom) {
        this.boom(a.x, a.y, p.boom * this.areaMul, a.dmg, p);
        return false;
      }
      if (p.knock) this.push(e, a.x - a.vx, a.y - a.vy, p.knock);
      this.hit(e, a.dmg, p, w.newChain(1));
      if (p.chain) this.chainZap(e, p.chain, a.dmg * 0.6);
      if (this.sig.drillHit(a, e)) return true;
      if (p.popcorn) {
        for (let i = 0; i < 4; i++) {
          const ang = (i / 4) * Math.PI * 2 + w.rng.range(0, 1);
          const c = this.add('bullet', e.x, e.y, { vx: Math.cos(ang) * 300, vy: Math.sin(ang) * 300, ttl: 0.25, p: { tracer: 'emoji', emoji: '🍿', size: 7 }, dmg: a.dmg * 0.4, hits: true });
          if (c) {
            c.hits!.add(e.id);
            c.emoji = '🍿';
          }
        }
      }
      a.left--;
      if (a.left < 0 && !this.lvfixRico(a, e)) return false;
    }
    // 사거리 끝에서 터지는 탄 (유탄·로켓은 빗나가도 터진다)
    if (p.boom && a.t + dt >= a.ttl) this.boom(a.x, a.y, p.boom * this.areaMul, a.dmg, p);
    return true;
  }

  /** 개선 mhand: 부채꼴로 잠깐 뻗었다가 누른 자리(tx, ty)로 점점 세게 꺾여 들어가 그 자리에서 터진다. 가는 길의 적은 지나친다 */
  private stepPointMissile(a: Actor, dt: number): boolean {
    const w = this.w;
    const p = a.p ?? {};
    const dx = a.tx - a.x;
    const dy = a.ty - a.y;
    const d = Math.hypot(dx, dy);
    const sp = Math.hypot(a.vx, a.vy) || 1;
    if (d <= Math.max(MHAND.arrive, sp * dt) || a.t + dt >= a.ttl) {
      const x = d <= sp * dt + MHAND.arrive ? a.tx : a.x;
      const y = d <= sp * dt + MHAND.arrive ? a.ty : a.y;
      // 합친 몸이면 터진 자리에서 가장 가까운 적에게 반응
      let near: Enemy | null = null;
      let bd = Number.POSITIVE_INFINITY;
      for (const e of w.enemiesNear(x, y, (p.boom ?? 34) * this.areaMul)) {
        const q = dist2(x, y, e.x, e.y);
        if (!e.dead && q < bd) ((bd = q), (near = e));
      }
      if (near) {
        if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, near.x, near.y, near, a);
        if (this.fusion.active && this.fusion.has(a.src)) this.fusion.hit(a.src, near, x, y, a);
      }
      this.boom(x, y, (p.boom ?? 34) * MHAND.boomMul * this.areaMul, a.dmg, p);
      return false;
    }
    if (a.t > MHAND.boost) {
      const wantA = Math.atan2(dy, dx);
      const cur = Math.atan2(a.vy, a.vx);
      let dA = wantA - cur;
      while (dA > Math.PI) dA -= Math.PI * 2;
      while (dA < -Math.PI) dA += Math.PI * 2;
      const rate = MHAND.turn * (1 + MHAND.grow * (a.t - MHAND.boost));
      const turn = clamp(dA, -rate * dt, rate * dt);
      // 가까워질수록 빨라진다 (마지막은 곧장 꽂힌다)
      const v = sp * (1 + 0.8 * dt);
      a.vx = Math.cos(cur + turn) * v;
      a.vy = Math.sin(cur + turn) * v;
    }
    a.x += a.vx * dt;
    a.y += a.vy * dt;
    return true;
  }

  /** 소환수: 사거리 안 가장 가까운 적에게 가서 자폭하거나, 여러 번 때린다 */
  private stepWalker(a: Actor, dt: number): boolean {
    const w = this.w;
    if (!w.config.fxOld) return this.stepWalker2(a, dt);
    const p = a.p ?? {};
    const speed = p.speed ?? 100;
    let t = a.target && !a.target.dead && this.visible(a.target) ? a.target : null;
    if (!t) {
      t = this.walkerTarget(a);
      a.target = t;
      // 새로 맡은 적: 닿으면 다시 연다
      a.tag &= ~TAG_REACHED;
    }
    a.cd -= dt;
    if (t) {
      const dx = t.x - a.x;
      const dy = t.y - a.y;
      const d = Math.hypot(dx, dy) || 1;
      a.dir = dx >= 0 ? 1 : -1;
      const reach = t.radius + (p.size ?? 20) * 0.4;
      if (d < reach) {
        if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
          // v3: 때리는 대신 때릴 때마다 그것이 B 가 된다
          if (a.cd <= 0) {
            a.cd = 0.5;
            this.fusion.act3(a.src, t.x, t.y, t, a);
          }
          return true;
        }
        // 나르는 소환수: 맡은 적에 처음 닿을 때 한 번
        if (!(a.tag & TAG_REACHED)) {
          a.tag |= TAG_REACHED;
          this.carry(a.src, a.x, a.y);
          if (this.fusion.active && this.fusion.has(a.src)) this.fusion.unitReach(a.src, a, t);
        }
        if (!p.melee) {
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, t.x, t.y, t, a);
          this.boom(a.x, a.y, (p.boom ?? 40) * this.areaMul, a.dmg, p);
          return false;
        }
        if (a.cd <= 0) {
          a.cd = 0.35;
          if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, t.x, t.y, t, a);
          this.hit(t, a.dmg, p, w.newChain(1));
          a.left--;
          if (a.left <= 0) {
            if (p.boom) this.boom(a.x, a.y, p.boom * this.areaMul, a.dmg * 1.5, p);
            return false;
          }
        }
        return true;
      }
      a.x += (dx / d) * speed * dt;
      a.y += (dy / d) * speed * dt;
    } else {
      // 사거리 안에 적이 없으면 사거리 가운데쯤에서 기다린다
      const guardY = this.LINE - a.r * 0.4;
      if (a.y > guardY) a.y -= speed * 0.5 * dt;
    }
    return true;
  }

  /** 잭팟: 777 이면 사거리 안 전부 폭파, 같은 그림 셋이면 그 효과 두 번, 아니면 하나 */
  private spinResult(a: Actor): void {
    const C = BALANCE.chaos;
    const rng = this.w.rng;
    const r = rng.next();
    const pick = () => SLOT_EMOJI[rng.int(SLOT_EMOJI.length - 1)];
    const byEmoji: Record<string, ChaosEventId> = { '🦖': 'dino', '🐄': 'cows', '☄️': 'meteor', '🛸': 'ufo', '🐑': 'sheep', '🍌': 'banana' };
    const L = Math.max(1, a.n);
    this.curMul = a.m;
    if (r < C.jackpot777 + 0.03 * (L - 1)) {
      a.reels = ['7️⃣', '7️⃣', '7️⃣'];
      this.nuke();
    } else if (r < C.jackpot777 + C.jackpotTriple) {
      const e = pick();
      a.reels = [e, e, e];
      this.startEvent(byEmoji[e], L, true);
      this.startEvent(byEmoji[e], L, true);
    } else {
      const e = pick();
      let f = pick();
      if (f === e) f = SLOT_EMOJI[(SLOT_EMOJI.indexOf(e) + 1) % (SLOT_EMOJI.length - 1)];
      a.reels = [e, f, e];
      this.startEvent(byEmoji[e], L, true);
    }
    this.curMul = 1;
    this.w.emit({ type: 'slot', reels: a.reels });
  }

  private nuke(): void {
    const w = this.w;
    const chainId = w.newChain(1);
    for (const e of this.inZone(undefined, 360)) {
      w.spawnExplosion({ x: e.x, y: e.y, radius: 24, damage: (e.def.boss ? 15 : 8) * this.D, chainId, source: 'exp', delay: w.rng.range(0, 0.4) });
    }
    w.emit({ type: 'nuke' });
  }

  /** 곱하기 게이트: 좌우로 오가며, 지나간 발사체를 mult 배로 늘린다 */
  private updateGate(): void {
    const n = this.lv('arm_gate');
    if (n <= 0) {
      this.gate = null;
      return;
    }
    const W = this.w.field.width;
    const gw = 110;
    const x = gw / 2 + 10 + (W - gw - 20) * (0.5 + 0.5 * Math.sin(this.w.time * 0.6));
    this.gate = { x, y: this.LINE - 150, w: gw, mult: n + 1 };
    const g = this.gate;
    const born: Actor[] = [];
    for (const a of this.actors) {
      if (a.gated || a.t < 0 || !PROJECTILE_KINDS.has(a.kind)) continue;
      if (Math.abs(a.x - g.x) > g.w / 2) continue;
      const prevY = a.y - a.vy * (1 / 60);
      if ((prevY - g.y) * (a.y - g.y) > 0) continue;
      a.gated = true;
      for (let k = 1; k < g.mult; k++) {
        const c: Actor = { ...a, id: this.nextId++, gated: true, hits: a.hits ? new Set(a.hits) : null, grabbed: null, reels: null };
        const off = (k % 2 === 1 ? 1 : -1) * Math.ceil(k / 2) * 18;
        if (a.kind === 'bullet') {
          const ang = Math.atan2(a.vy, a.vx) + off * 0.01;
          const sp = Math.hypot(a.vx, a.vy);
          c.vx = Math.cos(ang) * sp;
          c.vy = Math.sin(ang) * sp;
        } else {
          c.x += off;
          c.tx += off;
        }
        born.push(c);
      }
      this.w.emit({ type: 'gate', x: a.x, y: g.y, mult: g.mult });
    }
    for (const c of born) if (this.actors.length < BALANCE.chaos.maxActors) this.actors.push(c);
  }

  // ─── 피해 ──────────────────────────────────────────────

  /** 직접 피해 + 무기 효과(얼림·불·폭약) + 강화(치명타·폭약) */
  hit(e: Enemy, dmg: number, p: WeaponParams, chainId: number): void {
    const rng = this.w.rng;
    if (p.sigq) this.sig.quietChain(chainId);
    if (this.lv('arm_crit') > 0 && rng.chance(0.06 * this.lv('arm_crit'))) dmg *= 2.5;
    // 약점 공략: 불타거나 언 적에게 더
    const weak = this.lv('arm_explosive');
    if (weak > 0 && (e.burn > 0 || e.frozen > 0)) dmg *= 1 + 0.12 * weak;
    // 피해를 먼저 주고 얼린다 (먼저 얼리면 그 한 방부터 언 적 피해 2.5배가 붙어서 얼리는 무기가 다 셌다)
    this.w.hitFromExp(e, dmg, chainId, 0);
    if (this.fusion.active) this.fusion.damaged(e, dmg);
    if (e.dead) return;
    if (p.freeze && !e.def.boss) {
      e.frozen = Math.max(e.frozen, p.freeze);
      e.pack = null;
    }
    if (p.ignite) e.burn = Math.max(e.burn, 3);
    if (p.ignite) this.auBurnSet(e, this.w.srcOfChain(chainId));
  }

  /** 폭발 (연쇄 1단계). 다시 터짐 강화면 가끔 한 번 더 */
  boom(x: number, y: number, radius: number, damage: number, p?: WeaponParams, _direct = false, chainId?: number): void {
    const w = this.w;
    if (this.fusion.active) {
      this.fusion.noteBoom(x, y, radius);
      // 갈래 약속: 공중의 모든 공격은 '닿음', 투척의 모든 터짐은 '맞음' (낙하물·투척물이 아닌 무기도)
      if (this.curSrc && !this.landing && this.fusion.has(this.curSrc) && this.curActor?.kind !== 'tossed') {
        const cat = ARMS[this.curSrc]?.cat;
        if (cat === 'air') this.fusion.impact(this.curSrc, x, y, radius, damage, p);
        else if (cat === 'throw') this.fusion.throwImpact(this.curSrc, x, y);
      }
    }
    // 나르는 공중·포격: 떨어져 터진 자리
    if (this.curSrc && this.carried.has(this.curSrc)) {
      const c = ARMS[this.curSrc]?.cat;
      if (c === 'air' || c === 'turret') this.carry(this.curSrc, x, y);
    }
    const tag = p?.ignite ? { ignite: true } : undefined;
    w.spawnExplosion({ x, y, radius, damage, chainId: chainId ?? w.newChain(1), source: 'exp', tag });
    // 얼림은 폭발이 터진 뒤에 (먼저 얼리면 그 폭발이 2.5배로 들어감)
    if (p?.freeze) this.add('chill', x, y, { ttl: 0.05, r: radius, n: p.freeze });
    const re = this.lv('arm_retrigger');
    if (re > 0 && w.rng.chance(0.06 * re)) w.spawnExplosion({ x, y, radius, damage, chainId: w.newChain(1), source: 'exp', delay: 0.2, tag });
  }

  push(e: Enemy, fromX: number, fromY: number, force: number): void {
    if (e.def.boss || e.pileCol >= 0 || e.ccImmune > 0) return;
    // 합성 판: 저항 게이지가 찰수록 덜 밀린다 (World.knockScale)
    force *= this.w.knockScale(e, force);
    let dx = e.x - fromX;
    let dy = e.y - fromY;
    const d = Math.hypot(dx, dy);
    if (d < 1e-3) {
      dx = 0;
      dy = -1;
    } else {
      dx /= d;
      dy /= d;
    }
    e.kx += dx * force;
    e.ky += dy * force;
    e.pack = null;
  }

  chainZap(from: Enemy, n: number, dmg: number): void {
    const w = this.w;
    let cur = from;
    const done = new Set<number>([from.id]);
    for (let i = 0; i < n; i++) {
      let next: Enemy | null = null;
      let bd = 90 * 90;
      for (const e of w.enemiesNear(cur.x, cur.y, 90)) {
        if (done.has(e.id)) continue;
        const d = dist2(cur.x, cur.y, e.x, e.y);
        if (d < bd) {
          bd = d;
          next = e;
        }
      }
      if (!next) break;
      done.add(next.id);
      w.emit({ type: 'bolt', kind: 'lightning', x1: cur.x, y1: cur.y, x2: next.x, y2: next.y });
      this.hit(next, dmg, {}, w.newChain(1));
      cur = next;
    }
  }

  // ─── 대상 고르기 (사거리 안만) ─────────────────────────

  visible(e: Enemy): boolean {
    return !e.dead && e.charm <= 0 && e.y > 10 && e.y < this.LINE + 10 && e.x > 0 && e.x < this.w.field.width;
  }

  /** 사거리 안의 적. from 이 있으면 그 자리에서 반경, 없으면 방어선에서 위로 range 까지 */
  inZone(from: { x: number; y: number } | undefined, range: number): Enemy[] {
    const out: Enemy[] = [];
    const r2 = range * range;
    const top = this.LINE - range;
    for (const e of this.w.enemies) {
      if (!this.visible(e)) continue;
      if (from ? dist2(from.x, from.y, e.x, e.y) <= r2 : e.y >= top) out.push(e);
    }
    return out;
  }

  pickTarget(mode: 'front' | 'near' | 'strong' | 'random' | 'dense', from: Mount | { x: number; y: number; wall: number } | undefined, range: number, minRange = 0): Enemy | null {
    let pool = this.inZone(from, range);
    if (minRange > 0 && from) pool = pool.filter((e) => dist2(from.x, from.y, e.x, e.y) >= minRange * minRange);
    if (pool.length === 0) return null;
    if (this.tapRoot) pool = this.tapRoot.filter(pool);
    // 배선 mark 규칙: 이은 B 는 A 가 표시한 적을 노린다
    if (this.wireMark && this.curSrc) {
      const up = this.wireParent.get(this.curSrc);
      if (up) {
        const t = this.w.time;
        const mk = pool.filter((e) => {
          const m = this.marks.get(e);
          return !!m && m.by === up && m.until > t;
        });
        if (mk.length) pool = mk;
      }
    }
    switch (mode) {
      case 'random':
        return pool[this.w.rng.int(pool.length)];
      case 'strong': {
        let b = pool[0];
        for (const e of pool) if (e.hp > b.hp) b = e;
        return b;
      }
      case 'near': {
        if (!from) return pool[0];
        let b = pool[0];
        let bd = Infinity;
        for (const e of pool) {
          const d = dist2(from.x, from.y, e.x, e.y);
          if (d < bd) {
            bd = d;
            b = e;
          }
        }
        return b;
      }
      case 'dense': {
        const step = Math.max(1, Math.floor(pool.length / 30));
        let b = pool[0];
        let bn = -1;
        for (let i = 0; i < pool.length; i += step) {
          const c = pool[i];
          const n = this.w.enemiesNear(c.x, c.y, 55).length + c.y / 1000;
          if (n > bn) {
            bn = n;
            b = c;
          }
        }
        return b;
      }
      default: {
        // 가장 앞 (방어선에 가장 가까운)
        let b = pool[0];
        for (const e of pool) if (e.y > b.y) b = e;
        return b;
      }
    }
  }

  /** 소환수가 맡을 적: 다른 소환수가 아직 안 맡은 적 중 가장 가까운 것 (다 맡았으면 가장 가까운 것) */
  private walkerTarget(a: Actor): Enemy | null {
    const pool = this.inZone(undefined, a.r);
    if (pool.length === 0) return null;
    const claimed = new Map<number, number>();
    for (const o of this.actors) if (o !== a && o.kind === 'walker' && o.target && !o.target.dead) claimed.set(o.target.id, (claimed.get(o.target.id) ?? 0) + 1);
    let best: Enemy | null = null;
    let bs = Infinity;
    for (const e of pool) {
      const s = (claimed.get(e.id) ?? 0) * 1e7 + dist2(a.x, a.y, e.x, e.y);
      if (s < bs) {
        bs = s;
        best = e;
      }
    }
    return best;
  }

  private nearestInZone(x: number, y: number, range: number): Enemy | null {
    let best: Enemy | null = null;
    let bd = Infinity;
    const top = this.LINE - range;
    for (const e of this.w.enemies) {
      if (!this.visible(e) || e.y < top) continue;
      const d = dist2(x, y, e.x, e.y);
      if (d < bd) {
        bd = d;
        best = e;
      }
    }
    return best;
  }

  private randomPoint(range: number): { x: number; y: number } {
    return { x: this.w.rng.range(40, this.w.field.width - 40), y: this.w.rng.range(this.LINE - range, this.LINE - 30) };
  }

  // ─── 무기 다듬기 2차 (줄 · 날붙이 · 떼 · 주문, data/fx-lines.ts) ──────────────
  // 물체 id 별 상태 (그리기도 읽는다). fxOld 면 비어 있다

  readonly fxLines = {
    charge: new Map<number, BeamCharge>(),
    sweep: new Map<number, BeamSweep>(),
    saw: new Map<number, SawSeek>(),
    flock: new Map<number, Flock>(),
    spells: [] as SpellFx[],
  };

  /** 사라진 물체의 상태를 걷는다 (새로 넣을 때 가끔) */
  private fxLinesGc(map: Map<number, unknown>): void {
    if (map.size < 48) return;
    const live = new Set<number>();
    for (const a of this.actors) live.add(a.id);
    for (const id of [...map.keys()]) if (!live.has(id)) map.delete(id);
  }

  /** 쿨 2초+ 광선: 쉼 → 충전 (빛이 모이고 조준선이 깜박) → 화면 끝까지 한 방 → 쉼 */
  private stepChargeBeam(a: Actor, spec: WeaponSpec, m: Mount | undefined): boolean {
    const w = this.w;
    let s = this.fxLines.charge.get(a.id);
    if (!s) {
      this.fxLinesGc(this.fxLines.charge);
      s = { ph: 0, t0: w.time, next: w.time, ang: -Math.PI / 2, ex: a.x, ey: a.y };
      this.fxLines.charge.set(a.id, s);
    }
    a.m = 1;
    const from = m ?? { x: a.x, y: a.y, wall: 0 };
    const range = this.rangeOf(spec);
    const ok = (e: Enemy | null): e is Enemy => !!e && !e.dead && this.visible(e) && dist2(a.x, a.y, e.x, e.y) <= range * range;
    if (s.ph === 0) {
      // 쉬는 동안도 표적을 겨누고 있다 (무기가 따라 돈다)
      const t = ok(a.target) ? a.target : this.pickTarget('strong', from, range);
      a.target = t;
      if (t) this.aim.set(a.src, Math.atan2(t.y - a.y, t.x - a.x));
      if (w.time < s.next) return true;
      if (!t) {
        s.next = w.time + 0.1;
        return true;
      }
      // 개선 floor: 충전을 시작할 때 적이 가장 많이 선 줄로
      a.target = this.flBeamAim(a, spec, from, range) ?? t;
      s.ph = 1;
      s.t0 = w.time;
      if (this.fusion.active && this.fusion.has(a.src)) this.fusion.rayRetarget(a.src, a);
    }
    if (s.ph === 1) {
      const t = ok(a.target) ? a.target : this.pickTarget('strong', from, range);
      a.target = t;
      if (!t) {
        s.ph = 0;
        s.next = w.time + 0.1;
        return true;
      }
      a.tx = t.x;
      a.ty = t.y;
      s.ang = Math.atan2(t.y - a.y, t.x - a.x);
      this.aim.set(a.src, s.ang);
      this.firedAt.set(a.src, w.time);
      if (w.time - s.t0 >= BEAM.charge) {
        this.fireChargeBeam(a, spec, s);
        s.ph = 2;
        s.t0 = w.time;
      }
      return true;
    }
    // 발사 중: 그리기만 (피해는 쏜 순간)
    this.aim.set(a.src, s.ang);
    this.firedAt.set(a.src, w.time);
    if (w.time - s.t0 >= BEAM.fire) s.ph = 0;
    return true;
  }

  /** 화면 끝까지 꿰뚫는 한 방: 줄 위 적마다 한 번 (가까운 순서로, 꿰뚫을수록 약하게), 밀어낸다 */
  private fireChargeBeam(a: Actor, spec: WeaponSpec, s: BeamCharge): void {
    const w = this.w;
    const p = this.eff(spec).p;
    const ca = Math.cos(s.ang);
    const sa = Math.sin(s.ang);
    // 화면(0..W, 0..방어선) 끝까지의 길이
    const W = w.field.width;
    let len = 900;
    if (ca > 1e-6) len = Math.min(len, (W - a.x) / ca);
    else if (ca < -1e-6) len = Math.min(len, -a.x / ca);
    if (sa < -1e-6) len = Math.min(len, -a.y / sa);
    else if (sa > 1e-6) len = Math.min(len, (this.LINE - a.y) / sa);
    const half = (p.width ?? 3) * BEAM.hitW;
    const on: { e: Enemy; d: number }[] = [];
    for (const e of w.enemies) {
      if (!this.visible(e)) continue;
      const dx = e.x - a.x;
      const dy = e.y - a.y;
      const along = dx * ca + dy * sa;
      if (along < 0 || along > len + e.radius) continue;
      if (Math.abs(dy * ca - dx * sa) > half + e.radius) continue;
      on.push({ e, d: along });
    }
    on.sort((x, y) => x.d - y.d);
    // 화면 끝까지 전부 (관통 수는 줄기 때도 안 썼다)
    const hits = on.map((h) => h.e);
    const dmg0 = (p.dmg ?? 2) * this.D * this.dmgMul(spec) * BEAM.dmgMul;
    const m3 = this.fusion.mode === 3 && this.fusion.has(a.src);
    const m4 = this.fusion.mode === 4 && this.fusion.has(a.src);
    let fall = 1;
    for (const e of hits) {
      // 꿰뚫을수록 조금씩 약해진다
      const dmg = dmg0 * fall;
      fall *= BEAM.falloff;
      if (m3) {
        this.hit(e, dmg * V3.keepA, p, w.newChain(1));
        if (!e.dead) this.fusion.act3(a.src, e.x, e.y, e, null, BEAM.fuseRamp);
      } else {
        this.hit(e, dmg, p, w.newChain(1));
        if (m4 && !e.dead) this.fusion.act4(a.src, e.x, e.y, e, a, { kind: 'line', x1: a.x, y1: a.y, x2: a.x + ca * len, y2: a.y + sa * len });
      }
      if (!e.dead) this.push(e, e.x - ca * 20, e.y - sa * 20, BEAM.knock);
      this.add('ring', e.x, e.y, { ttl: 0.22, r: 12 + (p.width ?? 3), emoji: p.color ?? '#ff3cc8' });
    }
    const first = hits.find((e) => !e.dead) ?? null;
    if (first && p.chain) this.chainZap(first, p.chain, dmg0 * 0.3);
    if (first && this.fusion.active && this.fusion.has(a.src)) this.fusion.ray(a.src, a, first, BEAM.fuseRamp);
    if (hits.length && this.carried.has(a.src)) this.carry(a.src, hits[0].x, hits[0].y);
    s.ex = a.x + ca * len;
    s.ey = a.y + sa * len;
    a.tx = s.ex;
    a.ty = s.ey;
    s.next = w.time + Math.max(BEAM.rest, this.cooldownOf(a.src) - BEAM.charge);
  }

  /** 줄기가 새 표적을 잡았다: 끝점이 전 끝점(오래 쉬었으면 무기 자리)에서 쓸고 간다 */
  private beamSweepStart(a: Actor): void {
    const w = this.w;
    const s = this.fxLines.sweep.get(a.id);
    const recent = !!s && w.time - s.on <= BEAM.idle;
    if (!s) this.fxLinesGc(this.fxLines.sweep);
    this.fxLines.sweep.set(a.id, { fx: recent ? s.ex : a.x, fy: recent ? s.ey : a.y, t0: w.time, on: w.time, ex: a.x, ey: a.y });
  }

  private beamSweepStep(a: Actor, t: Enemy): void {
    const s = this.fxLines.sweep.get(a.id);
    if (!s) return;
    const k = (this.w.time - s.t0) / BEAM.sweep;
    if (k < 1) {
      const e = 1 - (1 - k) * (1 - k);
      a.tx = s.fx + (t.x - s.fx) * e;
      a.ty = s.fy + (t.y - s.fy) * e;
    }
    s.on = this.w.time;
    s.ex = a.tx;
    s.ey = a.ty;
  }

  /** 회전체: 나간 자리를 기억한다 (돌아올 곳) */
  private sawLaunch(a: Actor, t?: Enemy): void {
    this.fxLinesGc(this.fxLines.saw);
    const mode = this.w.isOld('sawmode') ? undefined : sawModeOf(a.src);
    const s: SawSeek = { hx: a.x, hy: a.y, sp: Math.hypot(a.vx, a.vy), cut: new Map(), tgt: null, back: false, mode };
    if (mode === 'orbit' && t) ((s.tgt = t), (s.cx = t.x), (s.cy = t.y));
    this.fxLines.saw.set(a.id, s);
  }

  /** 개선 sawmode orbit: 표적 무리 가운데로 가서 반지름 orbitR 로 돈다 (가운데는 표적을 천천히 따라감) */
  private sawOrbit(a: Actor, s: SawSeek, dt: number): void {
    if (s.cx === undefined || s.cy === undefined) ((s.cx = a.x), (s.cy = a.y - 120));
    let t = s.tgt && !s.tgt.dead ? s.tgt : null;
    if (!t) {
      let bd = Infinity;
      for (const e of this.w.enemiesNear(s.cx, s.cy!, SAW.seekR)) {
        const d = dist2(s.cx, s.cy!, e.x, e.y);
        if (!e.dead && this.visible(e) && d < bd) ((bd = d), (t = e));
      }
      s.tgt = t;
    }
    if (t) {
      const dx = t.x - s.cx;
      const dy = t.y - s.cy!;
      const d = Math.hypot(dx, dy);
      const m = Math.min(d, SAW_FX.orbitFollow * dt);
      if (d > 0) ((s.cx += (dx / d) * m), (s.cy! += (dy / d) * m));
    }
    s.cy = Math.min(s.cy!, this.LINE - SAW_FX.orbitR - 10);
    // 반지름이 숨 쉬듯 줄었다 늘어 무리 안쪽까지 훑는다
    const R = SAW_FX.orbitR * (s.orb ? 0.6 + 0.4 * Math.cos((s.oa ?? 0) * 0.5) : 1);
    if (!s.orb) {
      const dx = s.cx - a.x;
      const dy = s.cy - a.y;
      const d = Math.hypot(dx, dy) || 1;
      if (d <= R + 8 && a.t > 0) ((s.orb = true), (s.oa = Math.atan2(a.y - s.cy, a.x - s.cx)));
      else if (a.t > 0) ((a.vx = (dx / d) * s.sp), (a.vy = (dy / d) * s.sp));
    }
    if (s.orb && dt > 0) {
      s.oa = (s.oa ?? 0) + SAW_FX.orbitW * dt;
      a.vx = (s.cx + Math.cos(s.oa) * R - a.x) / dt;
      a.vy = (s.cy + Math.sin(s.oa) * R - a.y) / dt;
    }
  }

  /** 회전체 조향: seekAfter 뒤 안 벤 가장 가까운 적으로 꺾고, 끝 back 초는 자리로 */
  private sawSteer(a: Actor, s: SawSeek, dt: number): void {
    const turnTo = (gx: number, gy: number, rate: number, sp: number) => {
      const want = Math.atan2(gy - a.y, gx - a.x);
      const cur = Math.atan2(a.vy, a.vx);
      let d = want - cur;
      while (d > Math.PI) d -= Math.PI * 2;
      while (d < -Math.PI) d += Math.PI * 2;
      const g = cur + clamp(d, -rate * dt, rate * dt);
      a.vx = Math.cos(g) * sp;
      a.vy = Math.sin(g) * sp;
    };
    const old = this.w.isOld('sawback');
    // 개선 sawmode: 공은 안 쫓고, 궤도는 돌고, 톱 · 표창은 안 돌아와 끝에 가던 쪽으로 옅어진다
    if (s.mode === 'ricochet') return;
    if (s.mode === 'orbit') return this.sawOrbit(a, s, dt);
    if (s.mode === 'roam' && a.ttl - a.t < SAW_FX.fade) return;
    const backT = old ? SAW.back : s.mode === 'return' ? Math.min(SAW_BACK.back, a.ttl * SAW_FX.backFrac) : SAW_BACK.back;
    if (s.mode !== 'roam' && !s.back && a.t >= a.ttl - backT) ((s.back = true), (s.bt = a.t));
    if (s.back) {
      const d = Math.hypot(s.hx - a.x, s.hy - a.y);
      if (old) {
        turnTo(s.hx, s.hy, SAW.backTurn, Math.max(s.sp, d / Math.max(0.05, a.ttl - a.t)));
        return;
      }
      // 개선 sawback: 빠르기 그대로 큰 호로 돌아온다 (가까울수록 더 꺾음), 닿을 때까지 수명을 늘림
      turnTo(s.hx, s.hy, SAW_BACK.turn + (SAW_BACK.near * s.sp) / Math.max(8, d), s.sp);
      if (a.t - (s.bt ?? a.t) < SAW_BACK.maxBack) a.ttl = Math.max(a.ttl, a.t + 0.1);
      return;
    }
    if (a.t < SAW.seekAfter) return;
    let t = s.tgt && !s.tgt.dead && !s.cut.has(s.tgt.id) && this.visible(s.tgt) ? s.tgt : null;
    if (!t) {
      // 같은 무기의 다른 날이 쫓는 적은 뒤로 (각자 다른 적에게)
      const taken = new Set<number>();
      for (const o of this.actors) {
        const st = o !== a && o.kind === 'saw' && o.src === a.src ? this.fxLines.saw.get(o.id)?.tgt : null;
        if (st) taken.add(st.id);
      }
      const top = this.LINE - a.r;
      let bd = Infinity;
      for (const e of this.w.enemiesNear(a.x, a.y, SAW.seekR)) {
        if (s.cut.has(e.id) || !this.visible(e) || e.y < top) continue;
        const d = dist2(a.x, a.y, e.x, e.y) + (taken.has(e.id) ? 1e6 : 0);
        if (d < bd) ((bd = d), (t = e));
      }
      s.tgt = t;
    }
    if (t) turnTo(t.x, t.y, SAW.turn, s.sp);
  }

  /** 떼: k 마리가 시차 · 부채꼴로 흩어져 나간다 */
  private flockLaunch(a: Actor, k: number, p: WeaponParams, t: Enemy): void {
    const rng = this.w.rng;
    const base = Math.atan2(t.y - a.y, t.x - a.x);
    const spread = p.spread ?? SWARM.spread;
    const m: FlockMember[] = [];
    for (let i = 0; i < k; i++) {
      const g = base + rng.range(-spread / 2, spread / 2);
      const sp = (p.speed ?? 220) * SWARM.speed * rng.range(0.85, 1.15);
      const rr = a.r * SWARM.spot * Math.sqrt(rng.next());
      const og = rng.range(0, Math.PI * 2);
      m.push({ x: a.x, y: a.y, vx: Math.cos(g) * sp, vy: Math.sin(g) * sp, d: i * SWARM.gap * rng.range(0.6, 1.4), sp, ox: Math.cos(og) * rr, oy: Math.sin(og) * rr * 0.8, on: false });
    }
    this.fxLinesGc(this.fxLines.flock);
    this.fxLines.flock.set(a.id, { m, t0: this.w.time, formed: -1, homing: p.homing ?? SWARM.homing });
  }

  /** 떼가 날아가는 중: 한 마리씩 쫓고, 다 닿으면(또는 maxFly) 구름. 구름 가운데 = 나간 것들 가운데 */
  private stepFlock(a: Actor, f: Flock, dt: number): void {
    const w = this.w;
    let t = a.target && !a.target.dead && this.visible(a.target) ? a.target : null;
    if (!t) {
      t = this.pickTarget('dense', { x: a.x, y: a.y, wall: 0 }, 220) ?? this.pickTarget('dense', undefined, this.LINE - 50);
      a.target = t;
    }
    const age = w.time - f.t0;
    let cx = 0;
    let cy = 0;
    let out = 0;
    let on = 0;
    let lead: FlockMember | null = null;
    for (const m of f.m) {
      if (age < m.d) continue;
      lead ??= m;
      if (m.on && t) {
        m.x = t.x + m.ox;
        m.y = t.y + m.oy;
      } else if (t) {
        const gx = t.x + m.ox;
        const gy = t.y + m.oy;
        const want = Math.atan2(gy - m.y, gx - m.x);
        const cur = Math.atan2(m.vy, m.vx);
        let d = want - cur;
        while (d > Math.PI) d -= Math.PI * 2;
        while (d < -Math.PI) d += Math.PI * 2;
        // 처음 boost 초는 부채꼴 그대로 뻗고, 그 뒤 점점 세게 꺾는다
        const fly = age - m.d;
        const rate = fly < SWARM.boost ? 0 : f.homing * SWARM.turn * (1 + 2.5 * (fly - SWARM.boost));
        const g = cur + clamp(d, -rate * dt, rate * dt);
        m.vx = Math.cos(g) * m.sp;
        m.vy = Math.sin(g) * m.sp;
        m.x += m.vx * dt;
        m.y += m.vy * dt;
        if (Math.hypot(gx - m.x, gy - m.y) <= Math.max(8, m.sp * dt * 1.5)) m.on = true;
      } else {
        m.x += m.vx * dt;
        m.y += m.vy * dt;
      }
      if (m.on) on++;
      cx += m.x;
      cy += m.y;
      out++;
    }
    // 나는 동안 떼의 자리 = 맨 앞 한 마리 (구름이 되면 가운데)
    if (lead) {
      a.x = lead.x;
      a.y = lead.y;
    }
    // 날아가는 동안에도 한 마리 한 마리가 닿은 적을 갉는다 (구름이 흩어져 있을 뿐)
    a.cd -= dt;
    if (a.cd <= 0 && out) {
      a.cd = 0.25;
      const p = a.p ?? {};
      const chainId = w.newChain(1);
      const seen = new Set<number>();
      for (const m of f.m) {
        if (age < m.d) continue;
        for (const e of w.enemiesNear(m.x, m.y, SWARM.bite)) {
          if (e.dead || seen.has(e.id)) continue;
          seen.add(e.id);
          e.infest = Math.max(e.infest, BALANCE.chaos.infestSec);
          e.pack = null;
          this.hit(e, a.dmg * 0.5, p, chainId);
        }
      }
    }
    if (on === f.m.length || age >= SWARM.maxFly) {
      f.formed = w.time;
      if (out) {
        a.x = cx / out;
        a.y = cy / out;
      }
    }
  }

  /** 주문이 걸린 순간 (그리기: 마법진 → 걸린 적 빛줄기, 시간 정지 구역) */
  private noteSpell(spell: string, targets: Enemy[], mounts: string[], dur: number, range: number): void {
    const w = this.w;
    const at = this.curActor?.kind === 'cast' ? this.curActor : null;
    const x = at?.x ?? w.field.width / 2;
    const y = at?.y ?? this.LINE - range / 2;
    const now = w.time;
    this.fxLines.spells = this.fxLines.spells.filter((s) => s.t + SPELL.thread > now || s.until > now);
    this.fxLines.spells.push({ spell, x, y, t: now, targets: targets.slice(0, SPELL.maxThreads), mounts: mounts.slice(0, SPELL.maxThreads), until: spell === 'stop' ? now + dur : 0, top: this.LINE - range });
  }

  // ─── 무기 다듬기 2차 · 범위 공격 (data/fx-area.ts, fxOld 면 안 씀) ─────────

  /** 'ring' 물체 중 다듬은 것: 음파 고리 · 지진 갈라짐 · 장판 탄 (false = 사라짐) */
  private stepRing(a: Actor, _dt: number): boolean {
    switch (a.n) {
      case RING.wave:
        return this.stepWave(a);
      case RING.quake:
        return this.stepQuake(a);
      case RING.shell:
        return this.stepShell(a);
    }
    return true;
  }

  /** 음파: 퍼지는 고리가 닿은 적이 그때 맞는다 (얼림 → 피해 → 고리 밖으로 밀기, 전과 같은 순서) */
  private stepWave(a: Actor): boolean {
    const hits = a.hits;
    if (!hits || a.t > WAVE.grow + 0.05) return true;
    const w = this.w;
    const p = a.p ?? {};
    const R = a.r * waveFront(a.t);
    let chainId = -1;
    for (const e of w.enemiesNear(a.x, a.y, R)) {
      if (hits.has(e.id)) continue;
      hits.add(e.id);
      if (chainId < 0) chainId = w.newChain(1);
      if (p.freeze && !e.def.boss) e.frozen = Math.max(e.frozen, p.freeze);
      this.hit(e, a.dmg, p, chainId);
      if (p.knock && !e.dead) this.push(e, a.x, a.y, p.knock);
    }
    return true;
  }

  /** 지진: 울린 순간 사거리 안에 있던 적(a.grabbed)이 방어선에서 올라가는 갈라짐이 닿을 때 맞고 멈칫한다 */
  private stepQuake(a: Actor): boolean {
    const hits = a.hits;
    if (!hits || !a.grabbed) return true;
    const w = this.w;
    const p = a.p ?? {};
    const front = a.t > QUAKE.grow ? -1e9 : this.LINE - a.r * quakeFront(a.t);
    let chainId = -1;
    for (const e of a.grabbed) {
      if (e.dead || hits.has(e.id) || e.y + e.radius < front) continue;
      hits.add(e.id);
      if (chainId < 0) chainId = w.newChain(1);
      if (p.freeze && !e.def.boss) {
        e.frozen = Math.max(e.frozen, p.freeze);
        e.pack = null;
      }
      this.hit(e, a.dmg, p, chainId);
    }
    return true;
  }

  /** 장판 탄: 던진 자리(vx, vy) → 떨어질 곳(tx, ty) 을 a.ttl 초에 (높이는 그리기가 띄운다). 떨어지면 장판 */
  private stepShell(a: Actor): boolean {
    const k = Math.min(1, a.t / a.ttl);
    a.x = a.vx + (a.tx - a.vx) * k;
    a.y = a.vy + (a.ty - a.vy) * k;
    if (k < 1) return true;
    const w = this.w;
    const r = a.r;
    const ttl = a.cd;
    w.addZone({ x: a.tx, y: a.ty, radius: r, dps: a.dmg, ttl, chainId: w.newChain(1), source: 'exp' });
    this.add('ring', a.tx, a.ty, { ttl: 0.4, r, emoji: a.emoji ?? '#ff8a3c' });
    this.fieldMark(a.src, a.tx, a.ty, r, ttl);
    if (this.fusion.active) this.fusion.zone(a.src, a.tx, a.ty, r, ttl);
    return false;
  }

  /** 장판 무기: 탑에서 표적이 걸어 내려올 자리로 탄을 쏜다. 물체가 꽉 차서 못 만들면 false (그 자리에 바로) */
  private zoneShell(id: string, p: WeaponParams, from: { x: number; y: number }, t: Enemy, r: number, dps: number, ttl: number): boolean {
    const sx = from.x;
    const sy = from.y - 8;
    const fly = clamp(Math.hypot(t.x - sx, t.y - sy) / ZONE.speed, ZONE.minFly, ZONE.maxFly);
    // 걸어 내려오는 빠르기 (무리면 무리 빠르기, 멈춘 적은 0)
    const still = t.frozen > 0 || t.held > 0;
    const vy = still ? 0 : t.pack ? t.pack.dy * t.pack.speed : t.dy * t.speed;
    const vx = still ? 0 : t.pack ? t.pack.dx * t.pack.speed : t.dx * t.speed;
    const tx = clamp(t.x + vx * fly * ZONE.lead, 12, this.w.field.width - 12);
    const ty = clamp(t.y + vy * fly * ZONE.lead, 20, this.LINE - 8);
    const a = this.add('ring', sx, sy, { ttl: fly, r, dmg: dps, p, n: RING.shell, tx, ty, emoji: p.color ?? CATEGORY_COLOR[ARMS[id]?.cat ?? 'field'] });
    if (!a) return false;
    a.src = id;
    a.vx = sx;
    a.vy = sy;
    a.cd = ttl;
    return true;
  }

  /** 손 한 방의 손맛: 맞은 적 멈칫 (히트스톱) · 세기만큼 흔들림 · 충격 고리 두 겹 또는 칼선 (row = 베기: 탭한 높이 한 줄) */
  private tapImpact(p: WeaponParams, x: number, y: number, r: number, row: boolean): void {
    const w = this.w;
    const hit = row ? w.enemies.filter((e) => !e.dead && Math.abs(e.y - y) <= r + e.radius) : w.enemiesNear(x, y, r);
    for (const e of hit) if (!e.def.boss) e.held = Math.max(e.held, TAPFX.stop);
    w.emit({ type: 'shake', power: clamp(TAPFX.shakeK * (p.dmg ?? 1) + (p.knock ? 0.08 : 0), TAPFX.shakeMin, TAPFX.shakeMax) });
    const col = p.color ?? (p.freeze ? '#9fe8ff' : '#ffffff');
    const a = this.add('ring', x, y, { ttl: row ? TAPFX.slash : TAPFX.ring, r, emoji: col, n: row ? RING.slash : RING.shock, p });
    // 칼선 방향: 탭한 자리에서 먼 쪽 끝에서 들어와 가로지른다
    if (a && row) a.dir = x < w.field.width / 2 ? 1 : -1;
  }

  /** 함정 깔 자리: 표적이 걸어올 길 위, 다른 함정과 TRAP.space 넘게 (자리가 차 있으면 길을 따라 더 앞으로. 안 되면 가장 떨어진 곳) */
  private trapSpot(cx: number, cy: number): [number, number] {
    const w = this.w;
    let best: [number, number] = [cx, cy];
    let bestD = -1;
    for (let k = 0; k < TRAP.tries; k++) {
      const jx = 12 + k * 3;
      const x = clamp(cx + w.rng.range(-jx, jx), 12, w.field.width - 12);
      const y = clamp(cy + w.rng.range(45, 90) + k * 14 * (k % 2 ? 1 : -0.6), 40, this.LINE - 16);
      let dmin = Infinity;
      for (const o of this.actors) if (o.kind === 'trap') dmin = Math.min(dmin, dist2(o.tx, o.ty, x, y));
      if (dmin >= TRAP.space * TRAP.space) return [x, y];
      if (dmin > bestD) {
        bestD = dmin;
        best = [x, y];
      }
    }
    return best;
  }

  /** 함정 던지기 (i 번째): TRAP.gap 초씩 늦게 · ±25° 로 휘어 (a.dir) · 높이 a.n */
  private trapThrow(a: Actor, i: number): void {
    const rng = this.w.rng;
    if (i > 0) a.t = -i * TRAP.gap * rng.range(0.75, 1.25);
    a.n = rng.range(TRAP.hMin, TRAP.hMax);
    a.dir = Math.tan(rng.range(-TRAP.spread, TRAP.spread)) * Math.hypot(a.tx - a.vx, a.ty - a.vy) * 0.5;
  }

  // ─── 다듬기 2차: 돌격 · 소환수 · 쓸기 · 정령 (data/fx-units.ts, fxOld 면 안 씀) ──────

  /** 움직임 상태 (actor id 별). 그리기도 읽는다 */
  readonly unitFx = new Map<number, UnitFx>();

  private ufxPrune(): void {
    if (this.unitFx.size < 96) return;
    const live = new Set<number>();
    for (const a of this.actors) live.add(a.id);
    for (const id of this.unitFx.keys()) if (!live.has(id)) this.unitFx.delete(id);
  }

  /** 돌격: 한 마리씩 늦게 나와 발 구르고 (STAMP.windup) 느리게 출발해 가속. 위로 달리기는 줄 간격을 흔들고, 가로지르기는 화면 끝에서 */
  private launchStamps(spec: WeaponSpec, p: WeaponParams, t: Enemy, n: number, speed: number, D: number, range: number): void {
    const rng = this.w.rng;
    const W = this.w.field.width;
    const side = p.dir === 'side';
    const dir = side ? (rng.chance(0.5) ? 1 : -1) : 1;
    this.ufxPrune();
    let delay = 0;
    // 개선 train: 전동차는 한 줄 (같은 높이 · 같은 빠르기 · 칸 간격, 뒤 칸은 화면 밖 뒤에서 같이 출발)
    const train = side && STAMP_TRAIN.has(spec.id) && !this.w.isOld('train');
    const trainY = clamp(t.y + rng.range(-40, 40), this.LINE - range, this.LINE - 20);
    for (let i = 0; i < n; i++) {
      if (i > 0 && !train) delay += STAMP.gap * rng.range(0.6, 1.4);
      const sp = train ? speed : speed * (1 + rng.range(-STAMP.speedJit, STAMP.speedJit));
      const g = side ? (dir > 0 ? 0 : Math.PI) : -Math.PI / 2;
      const x = train ? (dir > 0 ? 14 - i * TRAIN.gap : W - 14 + i * TRAIN.gap) : side ? (dir > 0 ? 14 : W - 14) : clamp(t.x + (i - (n - 1) / 2) * STAMP.laneGap + rng.range(-STAMP.laneJit, STAMP.laneJit), 20, W - 20);
      const y = train ? trainY : side ? clamp(t.y + rng.range(-40, 40), this.LINE - range, this.LINE - 20) : this.LINE + 12;
      // 위로 달리기: 전처럼 사거리 끝(방어선 위 range + 30)까지 가는 시간 (가속 구간을 넣어서)
      const dist = range + 42;
      const rampD = (sp * STAMP.ramp * (STAMP.start + STAMP.top)) / 2;
      const ttl = side ? 5 : STAMP.windup + STAMP.ramp + Math.max(0, dist - rampD) / (sp * STAMP.top);
      // 처음엔 데이터 빠르기로 둔다 (합성이 이 순간 베끼는 분신은 전처럼 달린다). 출발 · 가속은 stepStamp 가
      const st = this.add('stamp', x, y, { vx: Math.cos(g) * sp, vy: Math.sin(g) * sp, dir, ttl, p, emoji: p.emoji ?? (side ? '🦖' : '🐄'), dmg: (p.dmg ?? (side ? 3 : 2.5)) * D, hits: true });
      if (!st) continue;
      st.t = -delay;
      this.unitFx.set(st.id, { ...UFX0, base: g, head: g, sp, speed: sp });
      if (this.fusion.active && this.fusion.has(spec.id)) this.fusion.shot(spec.id, st);
    }
  }

  /** 돌격 한 마리: 발 구르기 → 가속하며 앞쪽 가까운 안 밟은 적으로 꺾고, 밟으면 옆으로 밀치며 잠깐 멈칫 (히트스톱) */
  private stepStamp(a: Actor, s: UnitFx, dt: number): boolean {
    const w = this.w;
    const W = w.field.width;
    // 합성(핀볼 · 핸들 · 혼 먹기)이 방향 · 빠르기를 바꿨으면 그것을 새 기준으로
    const cur = Math.atan2(a.vy, a.vx);
    const spNow = Math.hypot(a.vx, a.vy);
    if (spNow > 1e-6 && Math.abs(angDiff(cur, s.head)) > 1e-3) {
      s.base = s.head = cur;
      a.tx = a.x;
      a.ty = a.y;
    }
    if (s.sp > 1e-6 && Math.abs(spNow - s.sp) > 1e-3 * s.sp) s.speed *= spNow / s.sp;
    s.gap -= dt;
    if (a.cd > 0) {
      // 히트스톱: 멈춘 만큼 수명을 늘린다 (가는 거리는 그대로)
      a.cd -= dt;
      a.ttl += dt;
      return true;
    }
    if (a.t < STAMP.windup) return true;
    const side = Math.abs(Math.cos(s.base)) > 0.7;
    const train = side && STAMP_TRAIN.has(a.src) && !w.isOld('train');
    const cone = train ? 0 : side ? STAMP.coneSide : STAMP.coneUp;
    let best: Enemy | null = null;
    let bd = STAMP.look * STAMP.look;
    const hx = Math.cos(s.head);
    const hy = Math.sin(s.head);
    for (const e of w.enemiesNear(a.x, a.y, STAMP.look)) {
      if (e.dead || e.pileCol >= 0 || a.hits!.has(e.id)) continue;
      const dx = e.x - a.x;
      const dy = e.y - a.y;
      if (dx * hx + dy * hy < 8 || Math.abs(angDiff(Math.atan2(dy, dx), s.base)) > cone) continue;
      const d = dx * dx + dy * dy;
      if (d < bd) ((bd = d), (best = e));
    }
    const rate = (side ? STAMP.steerSide : STAMP.steerUp) * dt;
    let head = s.head + (best ? clamp(angDiff(Math.atan2(best.y - a.y, best.x - a.x), s.head), -rate, rate) : clamp(angDiff(s.base, s.head), -rate * 0.5, rate * 0.5));
    head = s.base + clamp(angDiff(head, s.base), -cone, cone);
    const k = clamp((a.t - STAMP.windup) / STAMP.ramp, 0, 1);
    const want = s.speed * (STAMP.start + (STAMP.top - STAMP.start) * k);
    a.vx = Math.cos(head) * want;
    a.vy = Math.sin(head) * want;
    s.head = head;
    s.sp = want;
    if (side) a.dir = a.vx >= 0 ? 1 : -1;
    a.x += a.vx * dt;
    a.y += a.vy * dt;
    // 제 줄(나온 자리 tx · ty 에서 처음 방향)에서 옆으로 lane 까지만 (옆 줄과 겹쳐 같은 적을 두 번 밟지 않게)
    const bx = Math.cos(s.base);
    const by = Math.sin(s.base);
    const lat = bx * (a.y - a.ty) - by * (a.x - a.tx);
    const L = side ? STAMP.laneSide : STAMP.laneUp;
    if (Math.abs(lat) > L) {
      const over = lat - Math.sign(lat) * L;
      a.x += by * over;
      a.y -= bx * over;
      s.head = head = s.base + clamp(angDiff(head, s.base), -cone * 0.3, cone * 0.3);
      a.vx = Math.cos(head) * want;
      a.vy = Math.sin(head) * want;
    }
    if (side) a.y = clamp(a.y, 16, this.LINE - 12);
    const reach = a.p?.size ?? TRAMPLE_R;
    const ux = Math.cos(head);
    const uy = Math.sin(head);
    for (const e of w.enemiesNear(a.x, a.y, reach)) {
      if (a.hits!.has(e.id) || e.pileCol >= 0) continue;
      a.hits!.add(e.id);
      if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
        this.fusion.act3(a.src, e.x, e.y, e, a);
        continue;
      }
      if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, e.x, e.y, e, a);
      this.hit(e, a.dmg, a.p ?? {}, w.newChain(1));
      this.add('ring', e.x, e.y, { ttl: 0.25, r: 14, emoji: '#ffd36b' });
      // 옆으로 밀친다 (달리는 줄의 어느 쪽에 있었나로, 앞으로 조금 섞어서) + 적은 잠깐 굳었다 날아간다
      if (!e.dead && !e.def.boss && e.ccImmune <= 0) {
        const cross = ux * (e.y - a.y) - uy * (e.x - a.x);
        const sg = cross > 0 ? 1 : cross < 0 ? -1 : e.id & 1 ? 1 : -1;
        let nx = -uy * sg + ux * STAMP.knockFwd;
        let ny = ux * sg + uy * STAMP.knockFwd;
        const nl = Math.hypot(nx, ny) || 1;
        nx /= nl;
        ny /= nl;
        // 방어선 쪽(아래)으로는 반만
        if (ny > 0) ny *= 0.5;
        const f0 = a.p?.knock ?? STAMP.knock;
        const f = f0 * w.knockScale(e, f0);
        e.kx += nx * f;
        e.ky += ny * f;
        e.pack = null;
        e.held = Math.max(e.held, STAMP.held);
      }
      if (s.gap <= 0 && !train) {
        a.cd = STAMP.stop;
        s.gap = STAMP.stopGap;
      }
    }
    // 개선 train: 뒤 칸은 화면 밖 뒤에서 출발하니 그만큼 더 둔다
    const out = train ? 40 + TRAIN.gap * 4 : 40;
    const inside = side ? a.x > -out && a.x < W + out : a.y > -40 && a.y < w.field.height;
    if (this.fusion.active && this.fusion.has(a.src) && a.t > 0.3 + STAMP.windup && ((a.vx > 0 && a.x > W) || (a.vx < 0 && a.x < 0) || (a.vy < 0 && a.y < 0)) && this.fusion.edge(a.src, a)) return true;
    return inside;
  }

  /** 쓸기: 띠 하나(넓은 것) · 공 하나(좁은 것)가 방어선 아래에서 차오르다 가속. 가는 거리는 전과 같다 */
  private launchSweep(p: WeaponParams, lane: number, D: number, range: number): void {
    const wide = lane >= 50;
    const x = wide ? this.w.field.width / 2 : this.pickTarget('dense', undefined, range)!.x;
    const v = wide ? 220 : 300;
    const dist = range + 40;
    const riseD = SWEEP.riseSpeed * SWEEP.rise;
    const rampD = (SWEEP.ramp * (SWEEP.riseSpeed + v * SWEEP.top)) / 2;
    const ttl = SWEEP.rise + SWEEP.ramp + Math.max(0, dist - riseD - rampD) / (v * SWEEP.top);
    this.ufxPrune();
    const a = this.add('sweep', x, this.LINE + 20, { vy: -SWEEP.riseSpeed, ttl, p, emoji: p.emoji ?? (wide ? '🌊' : '🎳'), dmg: (p.dmg ?? 4) * D, r: lane, hits: true });
    if (a) this.unitFx.set(a.id, { ...UFX0, speed: v });
  }

  /** 쓸기 한 번: 물결치는 앞머리에 닿은 적은 밀려 올라갔다 옆으로 튕긴다 (좁은 공은 핀처럼 양옆으로) */
  private stepSweep(a: Actor, s: UnitFx, dt: number): boolean {
    const w = this.w;
    const top = s.speed * SWEEP.top;
    const v = a.t < SWEEP.rise ? SWEEP.riseSpeed : SWEEP.riseSpeed + (top - SWEEP.riseSpeed) * clamp((a.t - SWEEP.rise) / SWEEP.ramp, 0, 1);
    a.vy = -v;
    a.y += a.vy * dt;
    const half = a.r;
    const wide = half >= 50;
    const p = a.p ?? {};
    for (const e of w.enemies) {
      if (e.dead || a.hits!.has(e.id)) continue;
      const front = wide ? a.y + sweepWave(e.x, a.t) : a.y;
      if (Math.abs(e.y - front) > 16 + e.radius) continue;
      if (!wide && Math.abs(e.x - a.x) > half + e.radius) continue;
      a.hits!.add(e.id);
      if (!e.def.boss && e.pileCol < 0 && e.ccImmune <= 0) {
        const up = p.knock ?? SWEEP.lift;
        const k = w.knockScale(e, up);
        const sg = wide ? (w.rng.chance(0.5) ? 1 : -1) : e.x >= a.x ? 1 : -1;
        e.ky -= up * k;
        e.kx += sg * (wide ? SWEEP.bounce * w.rng.range(0.4, 1) : SWEEP.pinBounce) * k;
        e.pack = null;
      }
      this.hit(e, a.dmg, p, w.newChain(1));
    }
    return true;
  }

  /** 정령 상태 (처음 볼 때 만든다): 도는 빠르기가 저마다 */
  private droneFx(a: Actor): UnitFx {
    let s = this.unitFx.get(a.id);
    if (!s) {
      this.ufxPrune();
      s = { ...UFX0, mul: 1 + this.w.rng.range(-DRONE.spinJit, DRONE.spinJit), ph: a.n * 1.7 };
      a.tx = a.x;
      a.ty = a.y;
      a.vx = a.vy = 0;
      this.unitFx.set(a.id, s);
    }
    return s;
  }

  /** 정령: 도는 자리(tx, ty)가 가장 가까운 적 아래쪽으로 옮겨 가고, 그 둘레를 저마다의 빠르기로 돈다. vx · vy 는 쏠 때 반동 (px) */
  private moveDrone(a: Actor, s: UnitFx, dt: number): void {
    const W = this.w.field.width;
    const LINE = this.LINE;
    const off = Math.cos(a.n * 2.4) * 34;
    const e = this.pickTarget('near', { x: a.tx, y: a.ty, wall: 0 }, a.r + 60);
    const gx = clamp((e ? e.x : W / 2 + Math.cos(a.n * 1.7) * 90) + off, 34, W - 34);
    const gy = clamp(e ? e.y + DRONE.below : LINE - 110, LINE - DRONE.farY, LINE - DRONE.nearY);
    const f = 1 - Math.exp(-DRONE.follow * dt);
    a.tx += (gx - a.tx) * f;
    a.ty += (gy - a.ty) * f;
    const g = s.ph + a.t * DRONE.spin * s.mul;
    const r = Math.exp(-DRONE.recoilDecay * dt);
    a.vx *= r;
    a.vy *= r;
    a.x = a.tx + Math.cos(g) * DRONE.rx + a.vx;
    a.y = a.ty + Math.sin(g * (s.mul > 1 ? 2 : 1)) * DRONE.ry + a.vy;
  }

  /** 다듬기 2차 소환수: 튀어나가 꺾어 가고 흔들리며, 가까우면 돌진. 근접은 들이받고 물러나고, 자폭은 부풀었다 터진다 (a.n = 부푼 시간) */
  private stepWalker2(a: Actor, dt: number): boolean {
    const w = this.w;
    const p = a.p ?? {};
    let s = this.unitFx.get(a.id);
    if (!s) {
      // 합성 · 실어 나르기로 생긴 소환수: 튀어나가지 않고 바로 맡은 적에게
      this.ufxPrune();
      s = { ...UFX0, ph: (a.id * 2.399) % (Math.PI * 2) };
      this.unitFx.set(a.id, s);
    }
    a.cd -= dt;
    const endNew = !w.isOld('unitend');
    if (a.n < 0) {
      // 개선 unitend: 다 때린 근접 소환수는 돌아서 아래로 물러난다 (그림은 옅어짐)
      a.vx = 0;
      a.vy = UNIT_END.back;
      a.y += UNIT_END.back * dt;
      s.head = Math.PI / 2;
      return true;
    }
    if (endNew && a.n === 0 && !p.melee && p.boom && a.t + dt >= a.ttl) {
      // 개선 unitend: 자폭형이 못 닿고 시간이 다 되면 그 자리에서 터진다
      this.boom(a.x, a.y, p.boom * this.areaMul, a.dmg, p);
      return false;
    }
    if (a.n > 0) {
      // 자폭: 맡은 적에 붙어 부풀었다 터진다
      const e = a.target && !a.target.dead ? a.target : null;
      if (e) {
        a.x += (e.x - a.x) * Math.min(1, dt * 12);
        a.y += (e.y - a.y) * Math.min(1, dt * 12);
      }
      a.n += dt;
      if (a.n < WALKER.swell && a.t + dt < a.ttl) return true;
      if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, e?.x ?? a.x, e?.y ?? a.y, e, a);
      this.boom(a.x, a.y, (p.boom ?? 40) * this.areaMul, a.dmg, p);
      return false;
    }
    const speed = (p.speed ?? 100) * s.mul;
    let t = a.target && !a.target.dead && this.visible(a.target) ? a.target : null;
    if (!t) {
      t = this.walkerTarget(a);
      a.target = t;
      a.tag &= ~TAG_REACHED;
    }
    if (!t) {
      // 사거리 안에 적이 없으면 사거리 가운데쯤에서 기다린다
      const guardY = this.LINE - a.r * 0.4;
      if (a.y > guardY) a.y -= speed * 0.5 * dt;
      a.vx = a.vy = 0;
      s.gap = 0;
      return true;
    }
    const dx = t.x - a.x;
    const dy = t.y - a.y;
    const d = Math.hypot(dx, dy) || 1;
    a.dir = dx >= 0 ? 1 : -1;
    const reach = t.radius + (p.size ?? 20) * 0.4;
    if (d < reach) {
      a.vx = a.vy = 0;
      s.head = Math.atan2(dy, dx);
      if (this.fusion.mode === 3 && this.fusion.has(a.src)) {
        if (a.cd <= 0) {
          a.cd = 0.5;
          this.fusion.act3(a.src, t.x, t.y, t, a);
        }
        return true;
      }
      if (!(a.tag & TAG_REACHED)) {
        a.tag |= TAG_REACHED;
        this.carry(a.src, a.x, a.y);
        if (this.fusion.active && this.fusion.has(a.src)) this.fusion.unitReach(a.src, a, t);
      }
      if (!p.melee) {
        a.n = 1e-4;
        return true;
      }
      if (a.cd <= 0) {
        a.cd = 0.35;
        if (this.fusion.mode === 4 && this.fusion.has(a.src)) this.fusion.act4(a.src, t.x, t.y, t, a);
        this.hit(t, a.dmg, p, w.newChain(1));
        a.left--;
        if (a.left <= 0) {
          if (p.boom) this.boom(a.x, a.y, p.boom * this.areaMul, a.dmg * 1.5, p);
          if (!endNew) return false;
          a.n = -1;
          a.ttl = a.t + UNIT_END.exit;
          return true;
        }
        // 들이받고 물러난다 (다시 달려들어 다음 한 대)
        a.x -= (dx / d) * WALKER.recoil;
        a.y -= (dy / d) * WALKER.recoil;
      }
      return true;
    }
    // 튀어나가는 동안은 그 방향 그대로, 그 뒤 맡은 적으로 꺾는다 (가까우면 곧장)
    const want = Math.atan2(dy, dx);
    let head = s.head;
    if (s.gap > 0) s.gap -= dt;
    else if (d < WALKER.direct) head = want;
    else head += clamp(angDiff(want, head), -WALKER.turn * dt, WALKER.turn * dt);
    s.head = head;
    const sp = speed * (s.gap > 0 ? WALKER.popSpeed : d < WALKER.dashR ? WALKER.dash : 1);
    a.vx = Math.cos(head) * sp;
    a.vy = Math.sin(head) * sp;
    // 흔들림: 가는 방향 옆으로 (평균 0, 돌진할 땐 작게)
    const wob = Math.sin(a.t * WALKER.wobbleHz * Math.PI * 2 + s.ph) * WALKER.wobble * (d < WALKER.dashR ? 0.3 : 1);
    const dw = wob - s.wob;
    s.wob = wob;
    a.x += a.vx * dt - Math.sin(head) * dw;
    a.y += a.vy * dt + Math.cos(head) * dw;
    return true;
  }

  // ─── 체감 (V): 세진 게 눈에 보이게 (docs/design/feel-meeting.md) ─────────────

  /** 광선 · 번개 줄기 굵기: 지금 레벨 수치 (전 모습은 Lv1 그대로). 이 무기의 줄기(실린 작은 줄기 빼고)도 맞춘다. 그림만 (피해는 eff 로 따로) */
  private feelRays(spec: WeaponSpec): number {
    const width = (this.w.config.fxOld ? spec.p.width : this.eff(spec).p.width) ?? 3;
    for (const a of this.actors) if (a.kind === 'ray' && a.src === spec.id && !(a.tag & TAG_MINI)) a.r = width;
    return width;
  }

  /**
   * 레벨 업 카드를 고른 순간 (World.choose): 그 무기(합친 몸 안이면 몸)의 쿨을 0 으로 → 바로 쏜다.
   * 다음 카드가 기다리면(queued) 안 한다 (곧 덮이니까). 새 무기 · 패시브 · 합성 카드 · 전 모습은 그대로
   */
  feelPicked(id: string, queued: boolean): void {
    if (queued || this.w.config.fxOld) return;
    const spec = ARMS[id];
    if (!spec || spec.cat === 'passive' || this.lv(id) < 2) return;
    const root = this.rootOf(id);
    if (this.cooldowns.has(root)) this.cooldowns.set(root, 0);
  }

  // ─── 체감 (G · 성장): 몫 상한 + 넘침 나눔 · 새 무기 따라잡기 · 카드 값 (sim/feelG.ts, data/feel-g.ts) ───
  readonly feelG = new FeelG(this);
  /** 개선 sig: 무기마다 맛 하나 (data/fix-sig.ts) */
  readonly sig = new Sig(this);

  // ─── 개선 lvfix ───
  // 레벨 업 카드가 적힌 대로 먹게 (data/fix-lvfix.ts, docs/design/balance-sweep.md 레벨 업 카드 점검). 꼬리표 'lvfix' 면 전 모습

  /** 줄기 광선이 꿰뚫은 데까지 (그림용: 물체 id → 무기 자리에서 마지막으로 꿰뚫은 적까지 거리 · 시각 · 꿰뚫은 적 자리) */
  readonly lvRays = new Map<number, { len: number; t: number; pts: number[] }>();
  private lvOldSpecs = new Map<string, WeaponSpec>();
  private lvOldFlag: boolean | null = null;

  /** 고치기 전 (꼬리표 lvfix) 인가 */
  get lvOld(): boolean {
    this.lvOldFlag ??= this.w.isOld('lvfix');
    return this.lvOldFlag;
  }

  /** 고치기 전이면 고치기 전 레벨 업 표 (data/fix-lvfix.ts LVFIX_OLD_UP). 카드 값 어림 (feelG) 도 이걸로 */
  lvfixUp(spec: WeaponSpec): WeaponSpec {
    if (!this.lvOld) return spec;
    const up = LVFIX_OLD_UP[spec.id];
    if (!up) return spec;
    let s = this.lvOldSpecs.get(spec.id);
    if (!s) this.lvOldSpecs.set(spec.id, (s = { ...spec, up }));
    return s;
  }

  /**
   * 빠른 총 연사: 쿨다운이 끝나고 넘친 몫(left, 한 프레임까지)을 다음 쿨다운에서 뺀다 (전: 버려서 1/60초 올림 → 기관단총 · 미니건 · 화염방사기 10~32% 느림).
   * 쿨이 한 프레임보다 짧으면 이번 프레임에 LVFIX.maxShots 발까지 더 쏜다
   */
  private lvfixCarry(spec: WeaponSpec, left: number, guard: boolean): void {
    if (this.lvOld) return;
    const id = spec.id;
    let next = (this.cooldowns.get(id) ?? 0) + Math.max(left, -FIXED_DT);
    for (let n = 1; next <= 0 && n < LVFIX.maxShots; n++) {
      if (!this.fire(spec)) {
        next = Math.max(next, 0.2);
        break;
      }
      next += this.cooldownOf(id) * (guard ? V2.guardCd : 1);
    }
    this.cooldowns.set(id, next);
  }

  /** 도탄총: 튕김 하나마다 화면 폭을 건너는 시간만큼 수명 + (전: 사거리 / 빠르기 라 튕김 셋째부터 못 씀) */
  private lvfixBounceTtl(a: Actor, p: WeaponParams, range: number, speed: number): void {
    if (this.lvOld || p.pullOrb || !p.bounce) return;
    const cross = this.w.field.width / Math.max(1, speed);
    a.ttl = Math.min(LVFIX.bounceTtlMax, range / speed + 0.05 + p.bounce * cross * LVFIX.bounceCross);
  }

  /**
   * 줄기 광선 (쿨 < 2초) 관통 · 굵기: 무기 자리 → 표적 → 사거리 끝 줄 위 적 (줄에서 굵기 × hitW + 적 반지름 안, 표적 앞 · 뒤)을
   * 가까운 순서로 관통 수만큼 피해 × pierceDmg. 전: 표적 하나만 맞고 관통 · 굵기는 그림에만 쓰였다
   */
  private lvfixPierce(a: Actor, spec: WeaponSpec, p: WeaponParams, t: Enemy, dmg: number): void {
    if (this.lvOld || a.dir === -1 || spec.kind !== 'beam') return;
    const n = (p.pierce ?? 0) + this.lv('arm_pierce');
    if (n <= 0) return;
    const dx = t.x - a.x;
    const dy = t.y - a.y;
    const d = Math.hypot(dx, dy) || 1;
    const ca = dx / d;
    const sa = dy / d;
    const range = this.rangeOf(spec);
    const half = (p.width ?? 3) * LVFIX.hitW;
    const on: { e: Enemy; d: number }[] = [];
    for (const e of this.w.enemies) {
      if (e === t || e.dead || !this.visible(e)) continue;
      const ex = e.x - a.x;
      const ey = e.y - a.y;
      const along = ex * ca + ey * sa;
      if (along <= 0 || along > range + e.radius) continue;
      if (Math.abs(ey * ca - ex * sa) > half + e.radius) continue;
      on.push({ e, d: along });
    }
    if (!on.length) return;
    on.sort((x, y) => x.d - y.d);
    const hits = on.slice(0, n);
    const pts: number[] = [];
    for (const h of hits) {
      pts.push(h.e.x, h.e.y);
      this.hit(h.e, dmg * LVFIX.pierceDmg, p, this.w.newChain(1));
    }
    if (this.lvRays.size > 48) for (const [k, v] of this.lvRays) if (this.w.time - v.t > 1) this.lvRays.delete(k);
    this.lvRays.set(a.id, { len: hits[hits.length - 1].d, t: this.w.time, pts });
  }

  /**
   * 도탄 (탄에 튕김이 남았으면): 적에 맞고 죽는 대신 둘레 LVFIX.ricoR 안 안 맞힌 가장 가까운 적에게 튕겨 간다 (튕김 하나, 튕긴 뒤 피해는 처음의 ricoDmg).
   * 전: 맞으면 끝이라 벽 튕김은 빗나간 탄만 썼다 (혼자 판에서 튕김 0번 → "튕김 +1 · +2" 헛카드). 튕겼으면 true.
   * 관통 탄 (반사 권총) 은 뚫고 지나가 벽에 튕기는 그대로
   */
  private lvfixRico(a: Actor, from: Enemy): boolean {
    if (this.lvOld || a.n <= 0 || !a.p?.bounce || a.p.boom || a.p.pierce) return false;
    let best: Enemy | null = null;
    let bd = LVFIX.ricoR * LVFIX.ricoR;
    for (const e of this.w.enemiesNear(from.x, from.y, LVFIX.ricoR)) {
      if (e.dead || a.hits!.has(e.id) || !this.visible(e)) continue;
      const d = dist2(from.x, from.y, e.x, e.y);
      if (d < bd) ((bd = d), (best = e));
    }
    if (!best) return false;
    const sp = Math.hypot(a.vx, a.vy) || 600;
    const g = Math.atan2(best.y - a.y, best.x - a.x);
    a.vx = Math.cos(g) * sp;
    a.vy = Math.sin(g) * sp;
    a.n--;
    a.left = 0;
    // 튕긴 피해는 처음 한 번만 줄인다 (튕김마다 같은 몫: 튕김 +1 이 늘 같은 만큼)
    if (!this.lvRico.has(a.id)) {
      if (this.lvRico.size > 256) this.lvRico.clear();
      this.lvRico.add(a.id);
      a.dmg *= LVFIX.ricoDmg;
    }
    a.ttl = Math.max(a.ttl, a.t + Math.sqrt(bd) / sp + 0.3);
    return true;
  }
  private readonly lvRico = new Set<number>();

  /** 떼 크기: 기본 떼보다 한 마리 늘 때마다 무는 힘 + LVFIX.swarmBite (전: 구름 반지름 +3 만) */
  private lvfixSwarm(a: Actor, spec: WeaponSpec, k: number): void {
    if (this.lvOld) return;
    const more = k - (spec.p.count ?? 3);
    if (more > 0) a.dmg *= 1 + LVFIX.swarmBite * more;
  }

  /** 좁은 쓸기 (철구) "공 +1": 공마다 조금 늦게 · 다른 줄로 더 굴린다 (전: 쓸기는 수를 안 써서 공이 늘 하나) */
  private lvfixBalls(p: WeaponParams, lane: number, D: number, range: number): void {
    if (this.lvOld || lane >= 50) return;
    const n = (p.count ?? 1) + this.extra;
    if (n <= 1) return;
    const W = this.w.field.width;
    const used: number[] = [];
    for (const a of this.actors) if (a.kind === 'sweep' && a.t <= 0.001 && a.src === this.curSrc) used.push(a.x);
    for (let i = 1; i < n; i++) {
      // 다른 공과 공 폭 넘게 떨어진 줄 가운데 적이 있는 줄
      let x = -1;
      for (let k = 0; k < 6 && x < 0; k++) {
        const t = this.pickTarget('random', undefined, range);
        const cx = t ? t.x : this.w.rng.range(30, W - 30);
        if (used.every((u) => Math.abs(u - cx) > lane * 1.2)) x = cx;
      }
      if (x < 0) x = this.w.rng.range(30, W - 30);
      used.push(x);
      const v = 300;
      const dist = range + 40;
      const riseD = SWEEP.riseSpeed * SWEEP.rise;
      const rampD = (SWEEP.ramp * (SWEEP.riseSpeed + v * SWEEP.top)) / 2;
      const ttl = SWEEP.rise + SWEEP.ramp + Math.max(0, dist - riseD - rampD) / (v * SWEEP.top);
      this.ufxPrune();
      const b = this.add('sweep', x, this.LINE + 20, { vy: -SWEEP.riseSpeed, ttl, p, emoji: p.emoji ?? '🎳', dmg: (p.dmg ?? 4) * D, r: lane, hits: true });
      if (b) {
        b.t = -i * LVFIX.ballGap;
        this.unitFx.set(b.id, { ...UFX0, speed: v });
      }
    }
  }

  // ─── 개선 audit ───
  // 기본 무기 전수 점검 + 1라운드에서 남은 것 (data/fix-audit.ts, docs/design/weapon-audit-r2.md). 꼬리표 'audit' 면 전 모습

  private auOldFlag: boolean | null = null;
  /** 고치기 전 (꼬리표 audit) 인가 */
  get auOld(): boolean {
    this.auOldFlag ??= this.w.isOld('audit');
    return this.auOldFlag;
  }

  /** 지뢰 손이 놓은 지뢰 → 놓은 무기 (World.updateMines 가 터뜨릴 때 그 이름으로) */
  private readonly auMines = new WeakMap<Mine, string>();
  /** 불 붙은 적 → 불 붙인 무기 (번진 불도 옆 적의 것) */
  private readonly auBurn = new WeakMap<Enemy, string>();
  /** 매혹된 적 → 매혹을 건 무기 (우리 편 된 적이 친 피해에 그 이름) */
  private readonly auCharm = new WeakMap<Enemy, string>();

  /** 방금 놓은 지뢰 (World.mines 끝) 에 지금 무기 이름 */
  private auMineTag(): void {
    if (this.auOld || !this.curSrc) return;
    const m = this.w.mines[this.w.mines.length - 1];
    if (m && !this.auMines.has(m)) this.auMines.set(m, this.curSrc);
  }
  auMineSrc(m: Mine): string | undefined {
    return this.auOld ? undefined : this.auMines.get(m);
  }

  /** 불 붙임: 이 무기 이름 (모르면 지금 쏘는 무기) */
  auBurnSet(e: Enemy, src: string | undefined): void {
    if (this.auOld) return;
    const s = src || this.curSrc;
    if (s) this.auBurn.set(e, s);
  }
  /** 번지는 불 (exp.updateBurn): 새로 붙는 적마다 둘레 gap 안 불 붙은 적의 무기 */
  auBurnSpread(lit: Enemy[], gap: number): void {
    if (this.auOld) return;
    for (const o of lit) {
      if (this.auBurn.has(o) && o.burn > 0) continue;
      for (const e of this.w.enemiesNear(o.x, o.y, o.radius + gap + 24)) {
        const s = e !== o && e.burn > 0 ? this.auBurn.get(e) : undefined;
        if (s) {
          this.auBurn.set(o, s);
          break;
        }
      }
    }
  }
  /** 불 피해 박자 (exp.updateBurn): 불 붙인 무기 이름의 연쇄 (이번 박자 by 에 무기마다 하나). 모르면 null (전처럼 이름 없는 연쇄) */
  auBurnChain(e: Enemy, by: Map<string, number>): number | null {
    if (this.auOld) return null;
    const s = this.auBurn.get(e);
    if (!s) return null;
    let id = by.get(s);
    if (id === undefined) by.set(s, (id = this.w.newChainBy(s, 1)));
    return id;
  }

  /** 매혹 고리 (AUDIT.charmRing) 가 (x, y) 에 생겼다: 그 자리 매혹된 적에 지금 무기 이름 (chaos · fusion 의 매혹이 모두 이 고리를 띄운다) */
  private auCharmAt(x: number, y: number): void {
    if (this.auOld || !this.curSrc) return;
    for (const e of this.w.enemies) if (e.x === x && e.y === y && e.charm > 0 && !e.dead && !this.auCharm.has(e)) this.auCharm.set(e, this.curSrc);
  }
  private auCharmSrc(e: Enemy): string | undefined {
    return this.auOld ? undefined : this.auCharm.get(e);
  }

  private readonly auSpecs = new Map<string, WeaponSpec>();
  /** 점검에서 고친 무기 수치 (AUDIT.p) 를 얹은 무기 (고치기 전이면 그대로) */
  auSpec(spec: WeaponSpec): WeaponSpec {
    const o = AUDIT.p[spec.id];
    if (!o || this.auOld) return spec;
    let s = this.auSpecs.get(spec.id);
    if (!s || s.up !== spec.up) this.auSpecs.set(spec.id, (s = { ...spec, p: { ...spec.p, ...o } }));
    return s;
  }

  /**
   * 줄기 광선 피해 박자: 넘친 몫을 다음 박자로 (전: 박자 0.1초가 프레임 1/60 의 7번째에 와서 0.117초마다 → 피해 −14%).
   * 넘기는 몫은 한 프레임까지 (표적을 잃고 쉬던 시간은 안 넘긴다)
   */
  private auBeamTick(a: Actor, tick: number): number {
    if (this.auOld || this.w.config.fxOld || a.dir === -1) return tick;
    return tick + Math.max(a.cd, -FIXED_DT);
  }

  // ─── 개선 floor ───
  // 기본 무기 · 합성의 바닥 올리기 (data/fix-floor.ts, docs/design/weapon-audit-r2.md 4라운드). 꼬리표 'floor' 면 전 모습

  private flOldFlag: boolean | null = null;
  /** 고치기 전 (꼬리표 floor) 인가 */
  get flOld(): boolean {
    this.flOldFlag ??= this.w.isOld('floor');
    return this.flOldFlag;
  }

  /** 시작 무기 쿨다운 상한 (FLOOR.startCd): 쿨 긴 시작 무기가 웨이브 2 몰아침에 무너지지 않게 (한 번의 세기는 그대로) · 수치 바닥 (FLOOR.dmg) */
  private flEff(spec: WeaponSpec, e: { p: WeaponParams; dmg: number; cd: number }): { p: WeaponParams; dmg: number; cd: number } {
    if (this.flOld) return e;
    if (spec.starter && spec.cd > FLOOR.startCd) e.cd *= FLOOR.startCd / spec.cd;
    const k = FLOOR.dmg[spec.id];
    if (k) e.dmg *= k;
    return e;
  }

  /**
   * 충전 광선 (화면 끝까지 꿰뚫는 한 방) 조준: 무기 자리에서 사거리 안 적을 지나는 줄 가운데 줄 위 적이 가장 많은 줄 (같으면 단단한 적 쪽).
   * 전: 가장 단단한 적 쪽 (줄에 적 2.3마리). 전 모습이면 null (그대로)
   */
  private flBeamAim(a: Actor, spec: WeaponSpec, from: Mount | { x: number; y: number; wall: number }, range: number): Enemy | null {
    if (this.flOld) return null;
    const pool = this.inZone(from, range);
    if (pool.length < 2) return null;
    pool.sort((p, q) => q.hp - p.hp);
    const width = (this.eff(spec).p.width ?? 3) * BEAM.hitW;
    const all = this.w.enemies.filter((e) => this.visible(e));
    let best: Enemy | null = null;
    let bs = -1;
    for (const t of pool.slice(0, FLOOR.beamCand)) {
      const dx = t.x - a.x;
      const dy = t.y - a.y;
      const d = Math.hypot(dx, dy) || 1;
      const ca = dx / d;
      const sa = dy / d;
      let n = 0;
      for (const e of all) {
        const ex = e.x - a.x;
        const ey = e.y - a.y;
        if (ex * ca + ey * sa < 0) continue;
        if (Math.abs(ey * ca - ex * sa) <= width + e.radius) n++;
      }
      // 같은 수면 단단한 적 쪽 (체력 순으로 보므로 먼저 본 것)
      if (n > bs) ((bs = n), (best = t));
    }
    return best;
  }

  /**
   * 기둥 (위성 레이저 · 태양 기둥 · 달빛 기둥: 위에서 세로줄 하나를 통째로) 조준: 사거리 안 적 자리 가운데 세로줄 (굵기 + 적 반지름) 에 적이 가장 많은 곳
   * (같으면 선에 가까운 쪽). 전: '몰린 곳' (둘레 55px 원에 적이 많은 곳) 이라 세로로 선 적이 아니라 둥글게 모인 곳을 쳤다
   */
  private flColumn(p: WeaponParams, range: number): Enemy | null {
    if (this.flOld) return null;
    const pool = this.inZone(undefined, range);
    if (pool.length < 2) return null;
    const top = this.LINE - range;
    const r = p.width ?? 20;
    const all = this.w.enemies.filter((e) => this.visible(e) && e.y >= top);
    let best: Enemy | null = null;
    let bs = -1;
    const step = Math.max(1, Math.floor(pool.length / FLOOR.beamCand));
    for (let i = 0; i < pool.length; i += step) {
      const t = pool[i];
      let n = 0;
      for (const e of all) if (Math.abs(e.x - t.x) <= r + e.radius) n++;
      if (n > bs || (n === bs && best && t.y > best.y)) ((bs = n), (best = t));
    }
    return best;
  }

  /**
   * 분열 폭탄 조각: 터진 자리 둘레 FLOOR.bitR 안 적을 가까운 순으로 하나씩 노리고 (가운데 폭발 반경 안 적은 뺀다),
   * 남는 조각은 조각 수만큼 넓어진 고리에. 던진 조각 수를 돌려준다 (전 모습이면 0: 아래 예전 고리 80px 그대로)
   */
  private flBits(a: Actor, bits: number): number {
    if (this.flOld) return 0;
    const cx = a.tx;
    const cy = a.ty;
    const near = this.w
      .enemiesNear(cx, cy, FLOOR.bitR)
      .filter((e) => !e.dead && this.visible(e) && dist2(cx, cy, e.x, e.y) > 40 * 40)
      .sort((p, q) => dist2(cx, cy, p.x, p.y) - dist2(cx, cy, q.x, q.y));
    let i = 0;
    for (; i < bits && i < near.length; i++) this.lob('bananaBit', cx, cy, near[i].x, near[i].y, 230);
    const R = Math.min(FLOOR.bitR, FLOOR.ringBase + FLOOR.ringPer * Math.max(0, bits - 5));
    const left = bits - i;
    const a0 = this.w.rng.range(0, Math.PI * 2);
    for (let k = 0; k < left; k++) {
      const ang = a0 + (k / left) * Math.PI * 2 + this.w.rng.range(-0.3, 0.3);
      this.lob('bananaBit', cx, cy, cx + Math.cos(ang) * R, cy + Math.sin(ang) * R, 230);
    }
    return bits;
  }

  /** 블랙홀 구슬이 멈춰 빨아들이는 중 (물체 id → 터질 시각) */
  private readonly flHold = new Map<number, number>();
  /**
   * 블랙홀 구슬: 처음 닿으면 멈춰 FLOOR.orbHold 초 동안 반경 orbHoldR 안을 더 세게 빨아들인 뒤 터진다.
   * 0 = 그대로 (전 모습 · 아직 안 닿음), 1 = 빨아들이는 중 (살려 둠), 2 = 이제 터짐
   */
  private flOrb(a: Actor, touch: boolean, dt: number): 0 | 1 | 2 {
    if (this.flOld) return 0;
    const until = this.flHold.get(a.id);
    if (until === undefined) {
      if (!touch) return 0;
      if (this.flHold.size > 64) for (const [k, v] of this.flHold) if (v < this.w.time - 1) this.flHold.delete(k);
      this.flHold.set(a.id, this.w.time + FLOOR.orbHold);
      a.vx = 0;
      a.vy = 0;
      return 1;
    }
    if (this.w.time >= until || a.t + dt >= a.ttl) {
      this.flHold.delete(a.id);
      return 2;
    }
    a.vx = 0;
    a.vy = 0;
    // 40 안은 위에서 이미 끈다: 그 밖 orbHoldR 까지를 더
    const pm = BALANCE.chaos.pullMul * FLOOR.orbHoldPull;
    for (const e of this.w.enemiesNear(a.x, a.y, FLOOR.orbHoldR)) {
      if (e.def.boss || e.dead) continue;
      const dx = a.x - e.x;
      const dy = a.y - e.y;
      const d = Math.hypot(dx, dy) || 1;
      if (d <= 40) continue;
      e.pack = null;
      const pull = Math.min(Math.max(0, d - e.radius), 100 * pm * dt);
      e.x += (dx / d) * pull;
      e.y += this.w.liftMove(e, (dy / d) * pull);
    }
    return 1;
  }

  /** 블랙홀 구슬이 터진다: 합친 몸이면 터진 둘레 적에게 합성 반응 (전: 구슬은 맞힘을 세지 않아 반응이 없었다) */
  private flOrbFuse(a: Actor): void {
    if (this.flOld || this.fusion.mode !== 4 || !this.fusion.has(a.src)) return;
    const r = (a.p?.boom ?? 60) * this.areaMul;
    const es = this.w
      .enemiesNear(a.x, a.y, r)
      .filter((e) => !e.dead)
      .sort((p, q) => dist2(a.x, a.y, p.x, p.y) - dist2(a.x, a.y, q.x, q.y))
      .slice(0, 3);
    for (const e of es) this.fusion.act4(a.src, e.x, e.y, e, a);
  }

  /**
   * 단단한 적 낙하 (target 'strong': 독수리 · 야간 맹금): 이번 한 방 (가운데 피해 × killK) 으로 죽일 수 있는 적 중 가장 단단한 적,
   * 없으면 최대 체력이 가장 큰 적 중 가장 다친 적 (한 놈을 끝까지). 전: 지금 체력이 가장 많은 적 → 다친 적을 버리고 새 적을 쳐서 Lv1 처치 0
   */
  private flDrop(p: WeaponParams, range: number, D: number): Enemy | null {
    // 합친 몸이면 그대로 (반응은 살아 있는 단단한 적에 남겨야 이어진다: 끝내기로 바꾸면 야간 맹금 몸 짝 ×0.7~0.8)
    if (this.flOld || p.target !== 'strong' || (this.fusion.active && this.fusion.has(this.curSrc))) return null;
    const pool = this.inZone(undefined, range);
    if (!pool.length) return null;
    const hit = (p.dmg ?? 6) * D * FLOOR.killK;
    let kill: Enemy | null = null;
    for (const e of pool) if (e.hp <= hit && (!kill || e.hp > kill.hp)) kill = e;
    if (kill) return kill;
    let b = pool[0];
    for (const e of pool) if (e.maxHp > b.maxHp * 1.01 || (e.maxHp >= b.maxHp * 0.99 && e.hp < b.hp)) b = e;
    return b;
  }

  /** 합친 무기 안 재료 b 를 제 무기 그대로 한 번, 뿌리 root 의 자리에서 (fusion.flIdle4). 못 쐈으면 false */
  flFireAs(b: string, root: string): boolean {
    const B = ARMS[b];
    if (!B || B.cat === 'hand' || B.cat === 'passive' || B.kind === 'drone' || B.kind === 'beam' || B.kind === 'zap') return false;
    const save = { src: this.curSrc, depth: this.curDepth, mul: this.curMul, range: this.curRange, slot: this.slotOverride };
    this.curSrc = b;
    this.curDepth = 1;
    this.curMul = this.dmgMul(B);
    this.curRange = this.rangeOf(B);
    this.slotOverride = this.mounts.get(root) ?? null;
    try {
      if (B.cat !== 'magic') return this.fire(B);
      // 주문: 마법진을 띄우고 CAST_SEC 뒤 (updateWeapons 와 같게)
      const spot = this.pickTarget('dense', undefined, this.curRange);
      if (!spot) return false;
      const a = this.add('cast', spot.x, spot.y, { ttl: CAST_SEC });
      if (a) a.src = b;
      return true;
    } finally {
      this.curSrc = save.src;
      this.curDepth = save.depth;
      this.curMul = save.mul;
      this.curRange = save.range;
      this.slotOverride = save.slot;
    }
  }

  /**
   * 화면 쓸기 재료 (sweep, 폭 50+: 불도저 · 해일 돌격 · 눈사태 · 홍수 · 해일) 의 반응: 닿은 적 (y) 아래에서 화면 폭 물결이 위로 (제 밀어내기 · 얼림 그대로, 피해 × mul).
   * 전: 짧은 돌진 하나라 제 큰 공격 (화면을 쓸어 올림) 을 잃었다 (재료 점수 1.3 ~ 2.9, 돌격 가운데 5.3). 쓸기가 아니면 false
   */
  flSweepFrom(B: WeaponSpec, y: number, mul: number): boolean {
    const p = this.eff(B).p;
    if (B.kind !== 'sweep' || (p.width ?? 50) < 50) return false;
    const y0 = Math.min(this.LINE + 20, y + 50);
    const v = 220;
    const dist = y0 + 40;
    const riseD = SWEEP.riseSpeed * SWEEP.rise;
    const rampD = (SWEEP.ramp * (SWEEP.riseSpeed + v * SWEEP.top)) / 2;
    const ttl = SWEEP.rise + SWEEP.ramp + Math.max(0, dist - riseD - rampD) / (v * SWEEP.top);
    this.ufxPrune();
    const a = this.add('sweep', this.w.field.width / 2, y0, { vy: -SWEEP.riseSpeed, ttl, p, emoji: p.emoji ?? '🌊', dmg: (p.dmg ?? 4) * this.D * this.dmgMul(B) * mul, r: p.width ?? 50, hits: true });
    if (a) this.unitFx.set(a.id, { ...UFX0, speed: v });
    return !!a;
  }

  /** 줄기 광선이 다음 적으로 넘긴 달군 시간 (물체 id → 초) */
  private readonly flHeatMap = new Map<number, number>();
  /**
   * 줄기 광선 (쿨 2초 아래) 이 표적을 잃었다: 지금까지 달군 시간 × FLOOR.rampKeep 을 다음 적에 넘긴다 (표적이 없는 동안 프레임마다 줄어든다).
   * 전: 0 으로 → 레벨 업으로 빨리 죽일수록 낮게 달군 채 쳐서 줄기 광선 Lv1 → 5 ×1.3 ~ 1.9 (다른 갈래 ×2.5 안팎)
   */
  private flHeatKeep(a: Actor): void {
    if (this.flOld || a.dir === -1) return;
    const h = (a.n + (this.flHeatMap.get(a.id) ?? 0)) * FLOOR.rampKeep;
    if (h < 0.05) this.flHeatMap.delete(a.id);
    else {
      if (this.flHeatMap.size > 128) for (const [k] of this.flHeatMap) if (!this.actors.some((x) => x.id === k)) this.flHeatMap.delete(k);
      this.flHeatMap.set(a.id, h);
    }
  }
  private flHeat(a: Actor): number {
    return this.flOld ? 0 : this.flHeatMap.get(a.id) ?? 0;
  }

  /**
   * 첫 웨이브 들어오기 (World.tempoEntry): 가진 사거리 무기 (자리에서 반경) 어느 것의 사거리에도 적이 없으면, 무리 가운데가
   * 가장 짧은 사거리 끝 + FLOOR.entryIn 까지 들어온다 (사거리 안에 적이 이미 있으면 y 그대로).
   * 전: 늘 y 110 → 사거리 짧은 시작 무기 (앰프 · 산탄총 …) 는 첫 처치가 7~11초. 사거리 무기가 없거나 둘째 웨이브부터는 y 그대로
   */
  flEntry(y: number): number {
    if (this.flOld || this.w.wave !== 1) return y;
    let short = -1;
    let long = 1e9;
    for (const id of this.owned()) {
      const spec = ARMS[id];
      if (!hasRange(spec.cat)) continue;
      const m = this.mounts.get(id);
      if (!m) continue;
      const top = m.y - this.rangeOf(spec);
      short = Math.max(short, top);
      long = Math.min(long, top);
    }
    if (short < 0) return y;
    for (const e of this.w.enemies) if (!e.dead && e.y > 0 && e.y >= long) return y;
    return clamp(short + FLOOR.entryIn, y, FLOOR.entryMax);
  }
}
