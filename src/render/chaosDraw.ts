import { PACE } from '../data/fx-pace';
import { ULOOK, UNIT_SIZE } from '../data/unit-look';
import { NAPALM_ID, NapalmFx } from './fx/napalmFx';
import { FEEL_G } from '../data/feel-g';
import { BALANCE } from '../data/balance';
import { ARMS, CATEGORY_COLOR, chaosEvent, hasRange, type ChaosEventId, type GunLook } from '../data/chaos';
import { TAU, clamp, easeOutCubic } from '../core/math';
import { TAP } from '../data/tap';
import { WIRE_TRIGS, wireIn, wireOut } from '../data/wire';
import { CAST_SEC, SOUL_BURST, TAG_MINI, TRAP_FLY_SEC, type Actor, type Chaos } from '../sim/chaos';
import { BEAM, SAW_FX, SAW_SIZE, SPELL, SWARM, SWARM_CRAWL, ZAP, sawModeOf } from '../data/fx-lines';
import { TAG_ALLY } from '../sim/fusion';
import { glyphFor, paintGlyph } from './glyphs';
import { fuseName, reactName } from '../data/combineV4';
import type { SimEvent } from '../sim/events';
import type { World } from '../sim/World';
import type { GlowCache } from './fx/effects';
import { INK, celDisc, chevron, decal, flashStar, installToonHooks, plain, stepA, tones } from './fx/toon';
import { COLORS, LOOK, rgba, shade, toonColor } from './palette';
import { WeaponColors } from './weaponColors';
import { ELEM_COL, ELEM_TINT, elemOf } from './elemColor';
import { drawThemeSprite, type ThemeSet, type ThemeSprite } from './themeSprites';
import { fusedSprite } from './art/fuseArt';
import { ART, skinOf, type ArtSkin } from './fx/artSkin';
import { MOTIF, motifDrag, motifMark, motifOf, motifVortex } from './fx/artMotif';
import { drawSkinnedUnit, drawUnitShape, type UnitLook } from './unitLook';
import { PULL, QUAKE, RING, TAPFX, TRAP, WAVE, ZONE, quakeFront, waveFront } from '../data/fx-area';
import { SKY, type SkyFall } from '../sim/sky';
import { RAIN, SKY_FX, SKY_LOOK } from '../data/fx-sky';
import { STAMP, SWEEP_COLOR, UNIT_END, WALKER, angDiff, sweepWave, type UnitFx } from '../data/fx-units';
// 체감 (V)
import { effective, type WeaponSpec } from '../data/chaos';
import { FEEL_V } from '../data/feel-v';
import { FEEL_F } from '../data/feel-f';
// 개선 explain
import { EXPLAIN, howLine, kidLine, kidPairs, type KidLine } from '../data/fix-explain';
import { LVFIX } from '../data/fix-lvfix';
// 개선 ident
import { IDENT } from '../data/fix-ident';
// 개선 ident2
import { IDENT2 } from '../data/fix-ident2';

import { identMark } from './weaponColors';
import { drawWheelPin, drawWheelPlain, wheelAngle } from './fx/weaponFx';
import { WHEEL } from '../data/fx-artfx';
import { SWEEP_WALL, WALL } from '../data/atk-look';
import { atkSprite, drawSweepWall } from './fx/atkLook';
import { fxBeam, fxImg, fxPut } from './fx/fxArt';

/** 게임 기본 무기 테두리 두께 (px, 12-06 유저 1px). 미리보기 readab.outline 으로 바꿀 수 있다 (0 = 예전) */
export const OUTLINE_PX = 0;

const FW = BALANCE.field.width;
const FH = BALANCE.field.height;
const LINE_Y = BALANCE.field.defenseLineY;
/** 그림체 돌 받침 반지름 · 받침 위 무기 그림 긴 변 (받침 안에 들어가게) */
const PLINTH_R = 16.5;
export type CdLook = 'top' | 'dim' | 'rim' | 'pie' | 'bar' | 'none';
/**
 * 배선 테스트 이음 보이는 법 (시안 wire-look, 12-09 유저: "어떤 식으로 이어지는지 잘 안 보인다").
 * arc = 받침 사이 활 선만 (지금) · pop = 열린 자리에 A 색 고리 + B 그림 · beam = B 받침에서 열린 자리로 빛줄 ·
 * chain = 신호가 온 곳 → 열린 자리 사슬 번개 · tag = 열린 자리에 "A ▸ B" 꼬리표 · circuit = 받침 아래 회로 + 신호 점 · mix = circuit + pop + 2단부터 chain
 * 2차 (리서치에서 따옴): jolt = 받침 들썩 + A → B 빛 배달 (더 바자) · charge = 보내는 받침 아래 충전 눈금 (더 바자) ·
 * count = 받침 차례로 통통 + 열린 자리 "연쇄 ×N" (발라트로 + 이 게임 연쇄) · peek = 누를 때만 그 무기 선 · 글 (백팩 배틀 · PoE) · best = jolt + charge + 흐린 선 + 2단부터 연쇄 숫자
 */
export type WireLook = 'arc' | 'pop' | 'beam' | 'chain' | 'tag' | 'circuit' | 'mix' | 'jolt' | 'charge' | 'count' | 'peek' | 'best';
interface WireHit { a: string; b: string; x: number; y: number; fx: number; fy: number; depth: number; t: number; seed: number }
const PLINTH_FIT = 28;
const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans KR", sans-serif';
const EMOJI_FONT = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif';
const SLOT_SPIN = ['🦖', '🐄', '☄️', '🛸', '🐑', '🍌', '7️⃣', '🍒', '💎'];
const BUFF_TEXT: Record<string, string> = {
  frenzy: 'FRENZY! 피해 ×3',
  clickFrenzy: 'CLICK FRENZY! 게이지 무한',
  lucky: 'LUCKY! 레벨 업',
  meteor: '운석 소환!',
};

/**
 * 무기·물체 그림: 데이터의 이모지를 열쇠로 네온 벡터 그림(render/glyphs.ts)을 72px 캔버스에 한 번만 그려 두고 늘려 쓴다.
 * (11-09 "유아틱하다" 피드백으로 화면에 이모지를 그리지 않는다)
 */
class EmojiCache {
  private readonly map = new Map<string, HTMLCanvasElement>();
  /** 꼬리표 artfit 의 전 (갈래 모양이 EXTRA 를 이김) */
  old = false;

  /** tint: 무기 고유 색으로 칠할 때 (없으면 데이터 색) */
  get(e: string, tint?: string | null): HTMLCanvasElement {
    const key = `${LOOK.toon ? 't' : LOOK.flat ? 'f' : ''}${this.old ? 'o' : ''}${e}${tint ?? ''}`;
    let c = this.map.get(key);
    if (!c) {
      c = document.createElement('canvas');
      c.width = c.height = 72;
      const gl = glyphFor(e, !this.old);
      // 셀: 그림 색도 셀 색 (쨍한 색을 가라앉힌다, 색조는 그대로)
      const col = tint ?? gl.color;
      paintGlyph(c.getContext('2d')!, LOOK.toon ? { ...gl, color: toonColor(col) } : tint ? { ...gl, color: tint } : gl);
      this.map.set(key, c);
    }
    return c;
  }
}

interface Banner {
  text: string;
  sub: string;
  color: string;
  t: number;
}

interface Pop {
  x: number;
  y: number;
  text: string;
  /** 극적 반응: 크게, 테두리, 살짝 튀어오름 */
  big?: boolean;
  /** 합성 v5 공명: 더 크게, 오래 */
  huge?: boolean;
  color: string;
  t: number;
}

/**
 * 도파민 모드 그리기: 난입 물체(이모지), 설치물, 곱하기 게이트, 피버 테두리, 황금 쿠키, 잭팟, 큰 글씨.
 * sim 상태(w.chaos)를 읽기만 한다.
 */
/** v5 테두리 빛을 안 그리는 것 (안 보이는 표시용) */
/** 두 색을 t 만큼 섞는다 (#rrggbb) */
const mixCache = new Map<string, string>();
function mixHex(a: string, b: string, t: number): string {
  if (a[0] !== '#' || a.length !== 7) return b;
  const key = `${a}${b}${t}`;
  let v = mixCache.get(key);
  if (!v) {
    const x = parseInt(a.slice(1), 16);
    const y = parseInt(b.slice(1), 16);
    const ch = (sh: number) => Math.round(((x >> sh) & 255) * (1 - t) + ((y >> sh) & 255) * t);
    v = `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
    if (mixCache.size > 2000) mixCache.clear();
    mixCache.set(key, v);
  }
  return v;
}
/** 합친 몸이 낸 것 중 안에 든 무기를 태워 보일 것 (움직이는 탄 · 소환수 · 낙하물) */
/** 박힌 낙하물 (theme.art.stick): 남는 초 · 가라앉는 초 · 닿을 때 눌림 초 · 묻히는 깊이 (그림 크기 몫) */
const STICK = { hold: 1.6, sink: 0.45, squash: 0.16, bury: 0.24 };

/**
 * 무거운 쪽이 아래로 (12-05 2차 유저: "망치 같은 건 보통 떨어지면 머리 쪽이 떨어져야 셀 것 같은데").
 * 그림의 긴 축 (불투명 픽셀 주성분) 을 찾고, 무게 가운데가 쏠린 끝 (망치 머리 · 닻 갈고리) 이 아래를 보게 돌릴 각.
 * 거의 대칭이거나 길쭉하지 않으면 0 (그대로). 그림마다 한 번만 잰다
 */
const heavyCache = new WeakMap<object, number>();
function heavyDown(t: ThemeSprite): number {
  const img = t.img as HTMLImageElement;
  const hit = heavyCache.get(img);
  if (hit !== undefined) return hit;
  if (typeof document === 'undefined' || ('complete' in img && (!img.complete || !img.naturalWidth))) return 0;
  const k = 56 / Math.max(t.w, t.h);
  const W = Math.max(4, Math.round(t.w * k));
  const H = Math.max(4, Math.round(t.h * k));
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d', { willReadFrequently: true });
  let rot = 0;
  if (g) {
    g.drawImage(t.img, 0, 0, W, H);
    const d = g.getImageData(0, 0, W, H).data;
    let n = 0, mx = 0, my = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const a = d[(y * W + x) * 4 + 3] / 255;
      if (a < 0.3) continue;
      n += a; mx += x * a; my += y * a;
    }
    if (n > 20) {
      mx /= n; my /= n;
      let sxx = 0, syy = 0, sxy = 0;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const a = d[(y * W + x) * 4 + 3] / 255;
        if (a < 0.3) continue;
        const dx = x - mx, dy = y - my;
        sxx += dx * dx * a; syy += dy * dy * a; sxy += dx * dy * a;
      }
      // 주성분 (긴 축) 방향과 길쭉함
      const th = 0.5 * Math.atan2(2 * sxy, sxx - syy);
      const tr = sxx + syy;
      const det = Math.sqrt(Math.max(0, ((sxx - syy) / 2) ** 2 + sxy * sxy));
      const l1 = tr / 2 + det, l2 = tr / 2 - det;
      const ux = Math.cos(th), uy = Math.sin(th);
      // 축 위 끝 (min · max) 과 무게 가운데: 가운데가 쏠린 쪽이 무거운 끝
      let lo = Infinity, hi = -Infinity;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        if (d[(y * W + x) * 4 + 3] < 77) continue;
        const p = (x - mx) * ux + (y - my) * uy;
        if (p < lo) lo = p;
        if (p > hi) hi = p;
      }
      const skew = (0 - (lo + hi) / 2) / Math.max(1, hi - lo);
      if (l1 > l2 * 1.5 && Math.abs(skew) > 0.03) {
        const hx = skew > 0 ? ux : -ux;
        const hy = skew > 0 ? uy : -uy;
        rot = Math.PI / 2 - Math.atan2(hy, hx);
      }
    }
  }
  heavyCache.set(img, rot);
  return rot;
}
const RIDE_KINDS: ReadonlySet<string> = new Set(['bullet', 'thrown', 'tossed', 'walker', 'stamp', 'saw', 'drone', 'faller', 'swarm', 'soul', 'shell', 'banana', 'fireball', 'rocket', 'arrow', 'ball', 'sweep', 'cow', 'dino', 'sheep', 'soldier', 'plane', 'bomb']);
/** 미사일 연기 한 줌이 사라지는 시간 (초) */
const PUFF_LIFE = 0.5;
const HALO_SKIP: ReadonlySet<string> = new Set(['open', 'post', 'czone', 'tether', 'mark', 'fzone', 'ring']);

export class ChaosDraw {
  private readonly emoji = new EmojiCache();
  private banners: Banner[] = [];
  private pops: Pop[] = [];
  /** 레벨 업을 고른 순간: 그 무기 자리에 "Lv 3 → 4 · 효과" (성장이 보이게, 11-20) */
  private upPops: { id: string; t: number }[] = [];
  /** 레벨 업을 고른 무기를 잠깐 밝게 (집중 보기를 옅게) */
  private upFocus: { id: string; until: number } | null = null;
  private flash = 0;
  private time = 0;
  /** 총구 불꽃·탄피 */
  private flashes: { x: number; y: number; a: number; t: number; big: boolean }[] = [];
  private casings: { x: number; y: number; vx: number; vy: number; r: number; t: number }[] = [];
  /** 미사일 연기 (11-28: 흩어져 뻗었다 꺾어 들어가는 길이 보이게) */
  private puffs: { x: number; y: number; t: number; col: string }[] = [];

  /** 무기마다 고유 색 (켜면 그 무기 · 그 몸이 낸 것 모두 그 색 톤, weaponColors.ts). 끄면 예전처럼 갈래 색 */
  readonly colors = new WeaponColors();
  srcColors = false;
  /** 미리보기 읽힘 (12-06 유저: "뭐가 뭔지 안 들어온다"): 무기 그림 크기 배율 (1 = 그대로). 유닛 · 줄 (빔 · 레이저) 은 빼고 */
  fxScale = 1;
  /** 미리보기 읽힘: 합친 몸만 또렷 (나머지 무기 그림은 FOCUS_DIM 만큼 작게, 막은 없이) */
  focusFused = false;
  /** 읽힘 2 (리서치 12-06): 합친 몸 밖 무기 그림을 채도 · 밝기 낮게 (막 없이, 메인 · 보조 단계) */
  tierDim = false;
  /** 읽힘 3 (12-06 유저: "무기 간 구분이 안 돼서 그런가, 나가 있는 무기들에 테두리를 두껍지 않게"): 판 위 무기 물체에 그 무기 색 테두리 (px, 0 = 없음). 12-06 유저 "1px 정도로 넣어 봐" → 게임 기본 OUTLINE_PX */
  outline = OUTLINE_PX;
  private fusedTeam: Set<string> | null = null;
  /**
   * 쿨타임 보이는 법 (12-06 유저: "우측 상단 쿨타임 좋긴 한데 조금 가리는 느낌", 시안 cd-chip).
   * top = 오른쪽 위 칩 (지금) · dim = 칩 작게 · 흐리게 (적이 오면 더) · rim = 받침 테두리 띠 · pie = 받침 위 그늘이 걷힘 · bar = 받침 아래 막대 · none = 표시 없이 쏠 때 받침이 번쩍
   * 받침 쪽 (rim · pie · bar · none) 은 받침 있는 무기를 위 칩에서 뺀다 (손공격 · 받침 없는 것만 위에)
   */
  cdLook: CdLook = 'top';
  /** 배선 이음 보이는 법 (시안 wire-look) */
  wireLook: WireLook = 'arc';
  /** 배선: 지금 보이는 열림 (wireOpen 이벤트) */
  private wireHits: WireHit[] = [];
  /** 배선: 받침 들썩 시작 시각 (무기마다) */
  private readonly wireJolt = new Map<string, number>();
  /** 배선: 마지막으로 내보낸 시각 (충전 눈금 번쩍) */
  private readonly wireSent = new Map<string, number>();
  /** 배선: 날아가는 빛 (A 받침 → B 받침) */
  private wireCour: { a: string; b: string; t: number }[] = [];
  /** 손공격 안내 글 y (판 화면 시안 screen 이 바꾼다) */
  hintY = 600;
  /** 받침 줄 아래 남색 띠 (판 화면 시안 screen 은 바닥에 받침 자리를 그려서 끈다) */
  mountBand = true;
  /** 그림체 무늬 표시 (12-06 시안 motif, fx/artMotif.ts): 표시 원 · 갈매기 · 소용돌이를 그림체 모양으로 */
  motif = false;
  /** 이 판 범위 배율 (그림체 무늬 공격 자리가 실제 터질 범위로) */
  private areaNow = 1;

  constructor(
    /** 읽힘 3: 테두리 · 보조 흐리게는 무기마다 따로 모아 그리느라 잠깐 바꾼다 (flushBatch) */
    private ctx: CanvasRenderingContext2D,
    private readonly glow: GlowCache,
  ) {}

  /** 이 무기가 낸 것의 색: 고유 색을 켰으면 그 몸의 색, 아니면 fallback (갈래 색) */
  srcCol(id: string | undefined | null, fallback: string): string {
    return (this.srcColors && this.colors.of(id)) || fallback;
  }
  /** 탄 · 빛줄기처럼 제 색이 있는 것: 고유 색을 켜면 제 색을 무기 색 쪽으로 끌어온다 (네온을 뺀 판은 거의 무기 색 그대로) */
  tone(id: string | undefined | null, own: string): string {
    const c = this.srcColors ? this.colors.of(id) : null;
    // 그림 맞추기 (12-06, 꼬리표 artfit): 불 · 얼음 · 독 · 번개 · 물 무기는 원소 색을 바탕으로, 고유 색은 조금만 (render/elemColor.ts)
    if (!this.artOld) {
      const el = elemOf(id);
      if (el) return c ? mixHex(ELEM_COL[el], c, ELEM_TINT) : ELEM_COL[el];
    }
    return c ? mixHex(own, c, LOOK.flat ? 0.9 : 0.7) : own;
  }

  /** 네온 빼기 줄: 어두운 테두리 + 단단한 색 + 옅은 속 (흰 심 · 번지는 빛 없이) */
  private flatLine(x1: number, y1: number, x2: number, y2: number, w: number, col: string, alpha: number): void {
    const ctx = this.ctx;
    if (LOOK.toon) {
      // 셀 줄기: 남색 테 · 그 색 띠 · 밝은 심 (알파 계단)
      const a = stepA(alpha);
      const t = tones(col);
      plain(() => {
        ctx.lineCap = 'butt';
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.strokeStyle = rgba(INK, 0.95 * a);
        ctx.lineWidth = w + 3.4;
        ctx.stroke();
        ctx.strokeStyle = rgba(col, a);
        ctx.lineWidth = w;
        ctx.stroke();
        ctx.strokeStyle = rgba(t.hi, a);
        ctx.lineWidth = Math.max(1, w * 0.32);
        ctx.stroke();
      });
      return;
    }
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = rgba(shade(col, 0.38), 0.9 * alpha);
    ctx.lineWidth = w + 2.5;
    ctx.stroke();
    ctx.strokeStyle = rgba(col, 0.95 * alpha);
    ctx.lineWidth = w;
    ctx.stroke();
    ctx.strokeStyle = rgba(mixHex(col, '#ffffff', 0.35), 0.9 * alpha);
    ctx.lineWidth = Math.max(0.8, w * 0.3);
    ctx.stroke();
    ctx.lineCap = 'butt';
  }

  reset(): void {
    this.colors.reset();
    this.puffs = [];
    this.banners = [];
    this.pops = [];
    this.flash = 0;
    this.flashes = [];
    this.casings = [];
    this.fzReset();
  }

  consume(e: SimEvent): void {
    this.ident2Note(e);
    switch (e.type) {
      case 'wireReap':
        if (this.wireReaps.length < 60) this.wireReaps.push({ ...e, t: this.time });
        break;
      case 'wireOpen': {
        // 탭 시안 (data/tap.ts): 보낸 무기 = 열린 무기면 탭이 열었다 → 받침이 바로 들썩, 받침에서 탭 자리로 줄
        if (e.a === e.b) {
          this.wireJolt.set(e.b, this.time);
          if (this.tapHits.length < 40) this.tapHits.push({ id: e.b, x: e.x, y: e.y, t: this.time });
          break;
        }
        const look = this.wireLook;
        if (look !== 'arc' && look !== 'charge' && this.wireHits.length < 80) this.wireHits.push({ ...e, t: this.time, seed: (e.x * 13.7 + e.y * 7.3 + this.time * 100) % 1000 });
        this.wireSent.set(e.a, this.time);
        if (look === 'jolt' || look === 'best' || look === 'count') {
          const lag = look === 'count' ? 0.12 * e.depth : 0;
          if (this.time - (this.wireJolt.get(e.a) ?? -9) > 0.3) this.wireJolt.set(e.a, this.time + lag - (look === 'count' ? 0.12 : 0));
          this.wireJolt.set(e.b, this.time + (look === 'count' ? lag : 0.22));
          if (look !== 'count' && this.wireCour.length < 40) this.wireCour.push({ a: e.a, b: e.b, t: this.time });
        }
        break;
      }
      case 'chaos': {
        const def = chaosEvent(e.id as ChaosEventId);
        this.banner(`${def.name}!`, '', COLORS.gold);
        break;
      }
      case 'fever':
        if (e.on) this.banner('FEVER TIME', '탭이 두 배로 세지고 게이지가 세 배로 찬다', '#ff3cc8');
        break;
      case 'cookie':
        this.pop(e.x, e.y - 24, BUFF_TEXT[e.buff] ?? e.buff, COLORS.gold);
        this.banner('황금 보급!', BUFF_TEXT[e.buff] ?? '', COLORS.gold);
        break;
      case 'slot':
        if (e.reels[0] === e.reels[1] && e.reels[1] === e.reels[2]) {
          this.banner(e.reels[0] === '7️⃣' ? '7️⃣7️⃣7️⃣ JACKPOT!!!' : `${e.reels.join('')} 트리플!`, e.reels[0] === '7️⃣' ? '화면 전체 폭파' : '두 번 난입', COLORS.gold);
        }
        break;
      case 'nuke':
        this.flash = 1;
        break;
      case 'gate':
        this.pop(e.x, e.y - 14, `×${e.mult}`, '#4dd2ff');
        break;
      case 'magic': {
        const spec = ARMS[e.id];
        if (spec) this.banner(`${spec.name}!`, '', '#c77dff');
        break;
      }
      case 'fusion':
        // 체감 F: 고른 순간 변신 장면 + 위 칸 (전 모습이면 아래 그대로)
        if (this.fzFusion(e)) break;
        // 합성 v2: 처음 해낸 짝은 이름만 (규칙은 직접 보고 알아낸다)
        this.banner(`새 합성 · ${e.name}`, `${ARMS[e.a]?.name ?? ''} + ${ARMS[e.b]?.name ?? ''}`, '#7dff9a');
        // 처음 해낸 그 자리에 이름이 떠오른다 (두 갈래 색)
        this.pop(e.x, e.y - 18, e.name, this.srcCol(e.a, CATEGORY_COLOR[ARMS[e.b]?.cat ?? 'gun']));
        break;
      case 'resist':
        this.pop(e.x, e.y - 16, '저항', '#cfd8dc');
        break;
      case 'react':
        // 체감 F: 셋까지 · 같은 이름 ×N · 몸마다 0.35초 · 합성 뒤 3초는 그 몸만 (전 모습이면 아래 그대로)
        if (this.fzReact(e)) break;
        this.pops.push({ x: e.x, y: e.y - 22, text: e.text, color: this.srcCol(e.src, e.color), t: 0, big: true, huge: e.text.endsWith('공명!') });
        if (this.pops.length > 16) this.pops.shift();
        break;
      case 'augment': {
        const spec = ARMS[e.id];
        if (spec && !spec.fusion && spec.cat !== 'passive') {
          this.upPops = this.upPops.filter((u) => u.id !== e.id);
          this.upPops.push({ id: e.id, t: 0 });
          this.upFocus = { id: e.id, until: this.time + 1.2 };
        }
        if (spec?.fusion) {
          const [a, b] = spec.fusion.map((id) => ARMS[id]);
          this.banner(`융합! ${spec.name}`, `${a.name} + ${b.name}`, '#ff3cc8');
          this.flash = 0.5;
        }
        break;
      }
      case 'gunFire':
        if (this.flashes.length < 40) this.flashes.push({ x: e.x, y: e.y, a: e.angle, t: 0, big: e.big });
        if (this.casings.length < 60) {
          const side = Math.cos(e.angle) >= 0 ? -1 : 1;
          this.casings.push({ x: e.x - Math.cos(e.angle) * 10, y: e.y - Math.sin(e.angle) * 10, vx: side * (40 + Math.random() * 40), vy: -60 - Math.random() * 40, r: Math.random() * 6, t: 0 });
        }
        break;
      default:
        break;
    }
  }

  private banner(text: string, sub: string, color: string): void {
    // 체감 F: 위 칸 하나 (난입 · 마법 · 피버 · 보급은 1, 옛 융합은 합성 급)
    if (this.fzSlotOn()) return this.fzSlot(text.startsWith('융합!') ? 4 : 1, text, sub, color);
    this.banners.push({ text, sub, color, t: 0 });
    if (this.banners.length > 3) this.banners.shift();
  }

  private pop(x: number, y: number, text: string, color: string): void {
    this.pops.push({ x, y, text, color, t: 0 });
    if (this.pops.length > 16) this.pops.shift();
  }

  update(dt: number): void {
    this.time += dt;
    this.flash = Math.max(0, this.flash - dt * 1.5);
    for (const b of this.banners) b.t += dt;
    this.banners = this.banners.filter((b) => b.t < 1.6);
    for (const u of this.upPops) u.t += dt;
    this.upPops = this.upPops.filter((u) => u.t < 1.8);
    for (const p of this.pops) p.t += dt;
    this.pops = this.pops.filter((p) => p.t < (p.huge ? 1.6 : 0.8));
    for (const f of this.flashes) f.t += dt;
    this.flashes = this.flashes.filter((f) => f.t < 0.06);
    for (const c of this.casings) {
      c.t += dt;
      c.vy += 400 * dt;
      c.x += c.vx * dt;
      c.y += c.vy * dt;
      c.r += dt * 12;
    }
    this.casings = this.casings.filter((c) => c.t < 0.5);
    for (const p of this.puffs) p.t += dt;
    this.puffs = this.puffs.filter((p) => p.t < PUFF_LIFE);
  }

  private icon(e: string, x: number, y: number, size: number, flip = false, rot = 0, alpha = 1): void {
    const ctx = this.ctx;
    const th = this.themed(e);
    if (th) {
      ctx.save();
      ctx.translate(x, y);
      if (rot && !th.upright) ctx.rotate(rot);
      ctx.globalAlpha = alpha;
      // flip 은 "왼쪽을 보는 그림을 오른쪽으로" (이모지 기준). 그림이 원래 보는 쪽에 맞춘다
      drawThemeSprite(ctx, th, size * this.lvK * (this.themeMount ? this.theme!.mount : this.theme!.unit), th.upright && flip !== (th.face === 1));
      ctx.restore();
      return;
    }
    ctx.save();
    ctx.translate(x, y);
    if (rot) ctx.rotate(rot);
    if (flip) ctx.scale(-1, 1);
    ctx.globalAlpha = alpha;
    size *= this.lvK;
    ctx.drawImage(this.emoji.get(e, this.tint), -size / 2, -size / 2, size, size);
    ctx.restore();
  }
  /** 지금 그리는 무기의 고유 색 (네온 뺀 판에서 그림을 그 색으로 칠한다). actor() · 받침이 잠깐 정한다 */
  private tint: string | null = null;

  /** 무기 테마 그림 (12-01 시안 미리보기). null 이면 지금 그림 그대로 */
  theme: ThemeSet | null = null;
  /** 걷고 달리는 유닛을 도형 + 쥔 무기로 · 안 튀게 (12-01 다듬기 미리보기, unitLook.ts). null 이면 지금 그대로 */
  units: UnitLook | null = null;
  /** 걷는 것 다듬기: units.smooth (12-01) 또는 그림체 판 다듬기 (theme.art.smooth, 12-05) */
  private get smoothOn(): boolean {
    return !!(this.units?.smooth || this.theme?.art?.smooth);
  }
  /** 옆모습 그림의 좌우 (-1 … 1, 돌아볼 때 납작해졌다 펴짐) · 마지막으로 본 쪽 (art.smooth) */
  private faces = new Map<number, { s: number; turn: boolean; t: number }>();
  /** sprite() 가 지금 그리는 유닛 (좌우 여유용, 0 = 없음) */
  private faceId = 0;
  /**
   * 그림체 무늬 공격 자리 (시안 motif): 크기는 실제 범위 그대로, 무늬가 차오르며 조각이 다가온다 (fx/artMotif.ts motifMark).
   * 무늬 표시가 아니면 false (부르는 쪽이 예전대로 그린다)
   */
  private motifSpot(ctx: CanvasRenderingContext2D, x: number, y: number, R: number, prog: number, alpha = 1, spin = 0): boolean {
    if (!MOTIF.on || !LOOK.toon || !ART.skin) return false;
    const mk = motifOf(ART.skin);
    if (!mk) return false;
    motifMark(ctx, ART.skin, mk, x, y, R, prog, alpha, undefined, spin);
    return true;
  }
  /** 이 무기 연출의 그림체 결 (theme.art.styles). 고유 색도 그 결로 적어 둔다 (불똥 · 고리가 색으로 찾는다) */
  private artOf(id: string | null | undefined): ArtSkin | null {
    const sk = skinOf(this.theme?.art?.styles, id);
    if (sk && this.srcColors) {
      const c = this.colors.of(id);
      if (c && ART.byColor.get(c) !== sk) ART.byColor.set(c, sk);
    }
    return sk;
  }

  /**
   * 다듬기 (units.smooth): 그림이 시뮬 위치를 부드럽게 따라간다. 빠르기를 16/s 로 따라가며 그만큼 가고, 남은 차이는 10/s 로 좁힌다.
   * 근접으로 붙어 치는 동안(쿨다운 중)은 제자리 (한 대마다 물러났다 달려드는 게 안 보이게, 10px 넘게 벌어지면 따라감). 방향은 초당 8rad 까지.
   * 소환수 판에서 속도 급변 3.0% → 0.4% · 뒤로 튐 · 휙 꺾임 0, 움직이는 동안 처짐 가운데 1px · 95% 6px (tools/themes/twitch.ts)
   */
  private vis = new Map<number, { x: number; y: number; vx: number; vy: number; h: number; sx: number; sy: number; t: number }>();
  private follow(a: Actor, x: number, y: number, h: number, sx: number, sy: number, hold: boolean): { x: number; y: number; h: number; sx: number; sy: number } {
    const now = this.simT;
    let v = this.vis.get(a.id);
    if (!v || now < v.t || now - v.t > 0.5) {
      v = { x, y, vx: a.vx, vy: a.vy, h, sx, sy, t: now };
      this.vis.set(a.id, v);
      if (this.vis.size > 400) for (const [k, o] of this.vis) if (now - o.t > 1) this.vis.delete(k);
      return v;
    }
    const dt = now - v.t;
    if (dt <= 0) return v;
    v.t = now;
    const kv = 1 - Math.exp(-16 * dt);
    const kc = 1 - Math.exp(-10 * dt);
    const ks = 1 - Math.exp(-14 * dt);
    v.vx += ((hold ? 0 : a.vx) - v.vx) * kv;
    v.vy += ((hold ? 0 : a.vy) - v.vy) * kv;
    v.x += v.vx * dt;
    v.y += v.vy * dt;
    if (!hold || Math.hypot(x - v.x, y - v.y) > 10) {
      v.x += (x - v.x) * kc;
      v.y += (y - v.y) * kc;
    }
    v.h += clamp(angDiff(h, v.h), -8 * dt, 8 * dt);
    v.sx += (sx - v.sx) * ks;
    v.sy += (sy - v.sy) * ks;
    return v;
  }

  /** 도형 유닛: 가는 쪽이 +x */
  private unitShape(a: Actor, x: number, y: number, size: number, head: number, walk: boolean, sx = 1, sy = 1): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(head);
    ctx.scale(sx * this.lvK, sy * this.lvK);
    const skin = this.units?.skin ?? this.units?.skins?.[a.src] ?? 'flat';
    if (skin === 'flat') drawUnitShape(ctx, a.emoji ?? (walk ? '💂' : '🦖'), walk, size, this.armCol(a.src, a.p?.color), this.time, a.id * 1.7);
    else drawSkinnedUnit(ctx, a.emoji ?? (walk ? '💂' : '🦖'), walk, size, this.armCol(a.src, a.p?.color), skin);
    ctx.restore();
  }
  /** 그림 맞추기 (12-06) 의 전 (꼬리표 artfit): drawUnder · drawActors 가 판마다 정한다 */
  private artOld = false;
  private setArtOld(w: World): void {
    this.artOld = w.isOld('artfit');
    this.emoji.old = this.artOld;
    this.fuseOld = w.isOld('fuseart');
  }
  /** 합성 그림 ④ 섞음 (12-06, art/fuseArt.ts) 의 전 (꼬리표 fuseart) */
  private fuseOld = false;
  /** 받침을 그리는 합친 몸의 안에 든 무기 (있으면 받침 그림을 ④ 섞음으로) */
  private curKids: readonly string[] | null = null;
  /** 이벤트 몸 (비행기 · 용): 낸 무기에 판 그림이 있으면 그 무기 이모지 (→ themed 가 그 그림), 없으면 fallback */
  private srcE(fallback: string): string {
    if (this.artOld || !this.curSrc || !this.theme?.sprites.get(this.curSrc)) return fallback;
    return ARMS[this.curSrc]?.emoji ?? fallback;
  }
  /** 지금 그리는 것을 낸 무기 (테마 그림 찾기). actor() · 받침이 잠깐 정한다 */
  private curSrc: string | null = null;
  /** 받침 그림을 그리는 중 (테마 그림 크기 배율을 받침 쪽으로) */
  private themeMount = false;

  /** 그 무기 제 그림(데이터 이모지)일 때만 테마 그림으로 바꾼다 (탄 · 불꽃처럼 다른 그림은 그대로) */
  private themed(e: string): ThemeSprite | null {
    const id = this.curSrc;
    if (!this.theme || !id || (this.theme.actors === false && !this.themeMount)) return null;
    const t = this.theme.sprites.get(id);
    if (!t || ARMS[id]?.emoji !== e) return null;
    if (this.themeMount && this.curKids?.length) return fusedSprite(this.theme.sprites, id, this.curKids) ?? t;
    // 판 위를 움직이는 몸은 무기 그림 대신 공격 모양 (표에 있는 무기만, data/atk-look.ts)
    if (!this.themeMount && !this.atkOld) return atkSprite(id, t) ?? t;
    return t;
  }

  /** 벽 총 테마 그림: 총구가 오른쪽인 옆모습을 겨누는 쪽으로 돌린다 (왼쪽을 겨누면 위아래 거울) + 반동 */
  private themedGun(t: ThemeSprite, x: number, y: number, ang: number, since: number): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(x, y);
    if (this.theme?.art?.plinth) {
      // 그림체 받침 (12-05 유저: "칸을 넘어가 어색 · 각도가 뒤집혀 정신 사납다"): 받침 안에 들어가는 크기로 세운 채,
      // 겨눈 쪽으로 살짝만 기울고 (뒤집지 않음) 쏠 때 아래로 한 번 눌린다
      const kick = since < 0.08 ? 1 - since / 0.08 : 0;
      ctx.rotate(clamp(Math.cos(ang), -1, 1) * 0.22);
      ctx.translate(0, kick * 2.5);
      ctx.scale(1 + kick * 0.06, 1 - kick * 0.08);
      drawThemeSprite(ctx, t, PLINTH_FIT * this.lvK);
      ctx.restore();
      return;
    }
    ctx.rotate(ang);
    if (Math.cos(ang) < 0) ctx.scale(1, -1);
    ctx.translate(since < 0.06 ? -2.5 * (1 - since / 0.06) : 0, 0);
    drawThemeSprite(ctx, { ...t, upright: false }, 30 * this.theme!.mount);
    ctx.restore();
  }

  /** 배선 테스트: 이음마다 지난번 연 수 · 마지막으로 연 시각 (선 번쩍) */
  private readonly wireSeen = new Map<string, { n: number; t: number }>();

  /** 배선 들썩: 받침이 한 번 내려갔다 튀어 오름 (더 바자). 시작 시각이 앞이면 아직 */
  private jolted<T extends { y: number }>(id: string, m: T): T {
    const t0 = this.wireJolt.get(id);
    if (t0 === undefined) return m;
    const t = this.time - t0;
    if (t < 0 || t > 0.28) return m;
    const p = t / 0.28;
    const dy = p < 0.3 ? 3 * (p / 0.3) : 3 - 10 * Math.sin(((p - 0.3) / 0.7) * Math.PI);
    return { ...m, y: m.y + dy };
  }

  /** 배선 누르기 (시안 peek): 지금 누른 무기 (미리보기는 돌아가며) */
  private wireFocus(c: NonNullable<World['chaos']>): string | null {
    const ids: string[] = [];
    for (const [a, b] of c.wires()) for (const id of [a, b]) if (!ids.includes(id)) ids.push(id);
    return ids.length ? ids[Math.floor(this.time / 2.6) % ids.length] : null;
  }

  /** 배선: 이음 [A, B] 의 받침 사이 활 (circuit · mix 는 받침 아래 회로) + 시안마다 받침 쪽 표시 */
  drawWires(w: World): void {
    const c = w.chaos;
    if (!c?.wireOn) return;
    const look = this.wireLook;
    const circuit = look === 'circuit' || look === 'mix';
    const focus = look === 'peek' ? this.wireFocus(c) : null;
    c.wires().forEach(([a, b], lane) => {
      const ma = c.mountOf(a);
      const mb = c.mountOf(b);
      if (!ma || !mb) return;
      const key = `${a}>${b}`;
      const n = c.opened.get(key) ?? 0;
      const seen = this.wireSeen.get(key) ?? { n: 0, t: -9 };
      if (n > seen.n) {
        seen.n = n;
        seen.t = this.time;
      }
      this.wireSeen.set(key, seen);
      if (look === 'jolt' || look === 'count') return;
      if (look === 'peek' && a !== focus && b !== focus) return;
      const hot = clamp(1 - (this.time - seen.t) / 0.3, 0, 1);
      const col = this.srcCol(a, CATEGORY_COLOR[ARMS[a].cat]);
      if (circuit) this.wireCircuit(ma, mb, lane, col, hot, this.time - seen.t);
      else this.wireArc(ma, mb, col, hot, key, look === 'best' ? 0.4 : 1, WIRE_TRIGS.find((t) => t.k === c.trigOf(b)));
    });
    if (look === 'charge' || look === 'best') this.wireCharges(c);
    if (look === 'jolt' || look === 'best') this.wireCouriers(c);
    if (focus) this.wirePeek(c, focus);
  }

  /** 충전 눈금 (더 바자): 보내는 무기 받침 아래 칸 N 개, 다음 내보냄까지 찬 만큼 A 색. 다 차서 보내면 번쩍 */
  private wireCharges(c: NonNullable<World['chaos']>): void {
    const ctx = this.ctx;
    const srcs = [...new Set(c.wires().map(([a]) => a))];
    plain(() => {
      for (const a of srcs) {
        const m = c.mountOf(a);
        if (!m) continue;
        const col = this.srcCol(a, CATEGORY_COLOR[ARMS[a].cat]);
        const [got, need] = c.wireCharge(a);
        const sent = this.time - (this.wireSent.get(a) ?? -9);
        const flash = clamp(1 - sent / 0.25, 0, 1);
        // 받침 위 (레벨 점 위) 칸 줄, 어두운 받침 위에
        const y = m.y - 30;
        const wq = need <= 1 ? 10 : Math.min(7, 34 / need);
        const full = need * (wq + 2) - 2;
        const x0 = m.x - full / 2;
        ctx.fillStyle = 'rgba(8, 10, 18, 0.8)';
        ctx.beginPath();
        ctx.roundRect(x0 - 3, y - 3, full + 6, 11, 4);
        ctx.fill();
        if (flash > 0) {
          ctx.strokeStyle = rgba('#ffffff', flash);
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
        for (let i = 0; i < need; i++) {
          const on = flash > 0 || i < got;
          ctx.fillStyle = flash > 0 ? rgba('#ffffff', 0.5 + 0.5 * flash) : on ? rgba(col, 1) : 'rgba(255, 255, 255, 0.2)';
          ctx.fillRect(x0 + i * (wq + 2), y, wq, 5);
        }
      }
    });
  }

  /** 빛 배달 (더 바자 가속 · 감속): 보낼 때 A 받침 → B 받침으로 빛 한 알 (0.22초), 닿으면 B 들썩 */
  private wireCouriers(c: NonNullable<World['chaos']>): void {
    const ctx = this.ctx;
    const T = 0.22;
    this.wireCour = this.wireCour.filter((q) => this.time - q.t < T);
    plain(() => {
      for (const q of this.wireCour) {
        const ma = c.mountOf(q.a);
        const mb = c.mountOf(q.b);
        if (!ma || !mb) continue;
        const col = this.srcCol(q.a, CATEGORY_COLOR[ARMS[q.a].cat]);
        const d = Math.hypot(mb.x - ma.x, mb.y - ma.y);
        const cx = (ma.x + mb.x) / 2;
        const cy = Math.min(ma.y, mb.y) - 16 - 0.18 * d;
        const at = (t: number) => ({
          x: (1 - t) * (1 - t) * ma.x + 2 * (1 - t) * t * cx + t * t * mb.x,
          y: (1 - t) * (1 - t) * ma.y + 2 * (1 - t) * t * cy + t * t * mb.y,
        });
        const p = clamp((this.time - q.t) / T, 0, 1);
        for (let k = 0; k < 5; k++) {
          const pt = at(Math.max(0, p - k * 0.06));
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, (5.5 - k * 0.8) * (k === 0 ? 1.1 : 1), 0, TAU);
          ctx.fillStyle = k === 0 ? '#ffffff' : rgba(col, 0.85 - k * 0.15);
          ctx.fill();
        }
        const h = at(p);
        ctx.beginPath();
        ctx.arc(h.x, h.y, 9, 0, TAU);
        ctx.strokeStyle = rgba(col, 0.95);
        ctx.lineWidth = 2.2;
        ctx.stroke();
      }
    });
  }

  /** 누르고 있을 때만 (백팩 배틀 · 패스 오브 엑자일 소켓): 그 무기 이음만 선 + 위에 보냄 · 받음 글 */
  private wirePeek(c: NonNullable<World['chaos']>, id: string): void {
    const m = c.mountOf(id);
    if (!m) return;
    const ctx = this.ctx;
    const col = this.srcCol(id, CATEGORY_COLOR[ARMS[id].cat]);
    const kids = c.wires().filter(([a]) => a === id).map(([, b]) => b);
    const from = c.wires().find(([, b]) => b === id)?.[0];
    const lines = [`${ARMS[id].name}`];
    if (kids.length) lines.push(`보냄 ▸ ${wireOut(ARMS[id])}`);
    if (from) lines.push(`받음 ◂ ${wireIn(ARMS[id])}`);
    plain(() => {
      // 누른 손가락 자리
      const pulse = 0.5 + 0.5 * Math.sin(this.time * 8);
      ctx.beginPath();
      ctx.arc(m.x, m.y, 16 + 2 * pulse, 0, TAU);
      ctx.strokeStyle = rgba('#ffffff', 0.7 + 0.3 * pulse);
      ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.font = `700 10px ${FONT}`;
      const wBox = Math.max(...lines.map((s) => ctx.measureText(s).width)) + 14;
      const hBox = lines.length * 13 + 8;
      const x = clamp(m.x - wBox / 2, 4, FW - wBox - 4);
      const y = m.y - 62 - hBox;
      ctx.fillStyle = 'rgba(10, 12, 22, 0.88)';
      ctx.beginPath();
      ctx.roundRect(x, y, wBox, hBox, 6);
      ctx.fill();
      ctx.strokeStyle = col;
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.textAlign = 'left';
      ctx.textBaseline = 'top';
      lines.forEach((s, i) => {
        ctx.fillStyle = i === 0 ? col : '#e8ecf6';
        ctx.font = `${i === 0 ? 800 : 600} 10px ${FONT}`;
        ctx.fillText(s, x + 7, y + 5 + i * 13);
      });
    });
  }

  /** 받침 사이 활 모양 점선 (A 색) + 흐르는 점 + B 쪽 화살촉 */
  private wireArc(ma: { x: number; y: number }, mb: { x: number; y: number }, col: string, hot: number, key: string, dim = 1, trig?: { ic: string; color: string }): void {
    const ctx = this.ctx;
    const d = Math.hypot(mb.x - ma.x, mb.y - ma.y);
    const cx = (ma.x + mb.x) / 2;
    const cy = Math.min(ma.y, mb.y) - 30 - 0.3 * d;
    const at = (t: number) => ({
      x: (1 - t) * (1 - t) * ma.x + 2 * (1 - t) * t * cx + t * t * mb.x,
      y: (1 - t) * (1 - t) * ma.y + 2 * (1 - t) * t * cy + t * t * mb.y,
    });
    plain(() => {
      ctx.save();
      ctx.setLineDash([4, 3]);
      ctx.lineDashOffset = -this.time * 14;
      ctx.beginPath();
      ctx.moveTo(ma.x, ma.y);
      ctx.quadraticCurveTo(cx, cy, mb.x, mb.y);
      ctx.globalAlpha = dim + (1 - dim) * hot;
      ctx.strokeStyle = rgba(col, 0.75 + 0.25 * hot);
      ctx.lineWidth = 2 + 1.5 * hot;
      ctx.stroke();
      ctx.setLineDash([]);
      const p1 = at(0.78);
      const p2 = at(0.86);
      ctx.translate(p2.x, p2.y);
      ctx.rotate(Math.atan2(p2.y - p1.y, p2.x - p1.x));
      ctx.beginPath();
      ctx.moveTo(3, 0);
      ctx.lineTo(-5, -4);
      ctx.lineTo(-5, 4);
      ctx.closePath();
      ctx.fillStyle = rgba(col, 0.75 + 0.25 * hot);
      ctx.fill();
      ctx.restore();
      if (trig) {
        // 트리거 그림 (🔫 쏠 때 · 🎯 맞을 때 · ◈ 표시 적): 활 가운데 작은 딱지
        const m = at(0.5);
        ctx.beginPath();
        ctx.roundRect(m.x - 9, m.y - 8, 18, 16, 5);
        ctx.fillStyle = 'rgba(10, 12, 20, 0.92)';
        ctx.fill();
        ctx.strokeStyle = rgba(trig.color, 0.9);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.font = `10px ${FONT}`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = trig.color;
        ctx.fillText(trig.ic, m.x, m.y + 0.5);
      }
      if (dim < 1) return;
      const f = at((this.time * 0.7 + (key.length % 7) / 7) % 1);
      ctx.beginPath();
      ctx.arc(f.x, f.y, 2 + hot, 0, TAU);
      ctx.fillStyle = rgba(col, 0.9);
      ctx.fill();
    });
  }

  /** 받침 아래 회로: A 에서 내려가 가로로 B 까지 (이음마다 한 줄), 열릴 때 신호 점이 A → B 로 달리고 B 받침이 A 색으로 번쩍 */
  private wireCircuit(ma: { x: number; y: number }, mb: { x: number; y: number }, lane: number, col: string, hot: number, since: number): void {
    const ctx = this.ctx;
    const y = LINE_Y + 33 + (lane % 5) * 4;
    const pts = [
      { x: ma.x, y: ma.y + 12 },
      { x: ma.x, y },
      { x: mb.x, y },
      { x: mb.x, y: mb.y + 12 },
    ];
    plain(() => {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (const p of pts.slice(1)) ctx.lineTo(p.x, p.y);
      ctx.strokeStyle = rgba(col, 0.55 + 0.45 * hot);
      ctx.lineWidth = 1.6 + hot;
      ctx.lineJoin = 'round';
      ctx.stroke();
      // 끝 (B 쪽) 작은 세모
      ctx.beginPath();
      ctx.moveTo(mb.x, mb.y + 10);
      ctx.lineTo(mb.x - 3.5, mb.y + 16);
      ctx.lineTo(mb.x + 3.5, mb.y + 16);
      ctx.closePath();
      ctx.fillStyle = rgba(col, 0.9);
      ctx.fill();
      // 신호 점: 열린 뒤 0.35초 동안 A → B
      if (since < 0.35) {
        const L = [0, 1, 2].map((i) => Math.hypot(pts[i + 1].x - pts[i].x, pts[i + 1].y - pts[i].y));
        let s = (since / 0.35) * (L[0] + L[1] + L[2]);
        let i = 0;
        while (i < 2 && s > L[i]) s -= L[i++];
        const k = L[i] > 0 ? s / L[i] : 0;
        const px = pts[i].x + (pts[i + 1].x - pts[i].x) * k;
        const py = pts[i].y + (pts[i + 1].y - pts[i].y) * k;
        ctx.beginPath();
        ctx.arc(px, py, 3.2, 0, TAU);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.beginPath();
        ctx.arc(px, py, 5.5, 0, TAU);
        ctx.strokeStyle = rgba(col, 0.9);
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }
      // B 받침 번쩍 (신호가 닿을 때)
      const land = clamp(1 - Math.abs(since - 0.35) / 0.15, 0, 1);
      if (land > 0) {
        ctx.beginPath();
        ctx.arc(mb.x, mb.y, 17, 0, TAU);
        ctx.strokeStyle = rgba(col, land);
        ctx.lineWidth = 3;
        ctx.stroke();
      }
      ctx.restore();
    });
  }

  /** 배선: 열린 자리 표시 (판 위, 물체 위에). wireLook 마다 */
  /** 배선 mark 규칙: 거둔 자리 (터짐 고리 · 반응 · 연쇄 ×N) */
  private wireReaps: { a: string; b: string; x: number; y: number; r: number; depth: number; t: number }[] = [];
  /** 배선 mark 규칙 그림: 표시 (A 색 고리가 남은 시간만큼 · 머리 위 마름모) + 거둔 자리 */
  private drawMarks(c: NonNullable<World['chaos']>): void {
    const ctx = this.ctx;
    const LIFE = 0.65;
    this.wireReaps = this.wireReaps.filter((q) => this.time - q.t < LIFE && this.time >= q.t);
    plain(() => {
      for (const [e, by, left] of c.wireMarks()) {
        const col = this.srcCol(by, CATEGORY_COLOR[ARMS[by]?.cat ?? 'gun']);
        const r = (e.radius ?? 10) + 5;
        ctx.beginPath();
        ctx.arc(e.x, e.y, r, -Math.PI / 2, -Math.PI / 2 + TAU * left);
        ctx.strokeStyle = rgba(col, 0.95);
        ctx.lineWidth = 2.5;
        ctx.stroke();
        const y = e.y - r - 7;
        ctx.beginPath();
        ctx.moveTo(e.x, y - 5);
        ctx.lineTo(e.x + 4, y);
        ctx.lineTo(e.x, y + 5);
        ctx.lineTo(e.x - 4, y);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        ctx.strokeStyle = 'rgba(10, 8, 16, 0.85)';
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      for (const q of this.wireReaps) {
        const age = (this.time - q.t) / LIFE;
        const colB = this.srcCol(q.b, CATEGORY_COLOR[ARMS[q.b]?.cat ?? 'gun']);
        const colA = this.srcCol(q.a, CATEGORY_COLOR[ARMS[q.a]?.cat ?? 'gun']);
        if (age < 0.14) {
          ctx.beginPath();
          ctx.arc(q.x, q.y, q.r * 0.55 * (0.5 + age / 0.28), 0, TAU);
          ctx.fillStyle = rgba('#ffffff', 0.75 * (1 - age / 0.14));
          ctx.fill();
        }
        ctx.beginPath();
        ctx.arc(q.x, q.y, q.r * easeOutCubic(Math.min(1, age / 0.5)), 0, TAU);
        ctx.strokeStyle = rgba(colB, 0.95 * (1 - age));
        ctx.lineWidth = 4 * (1 - age) + 1;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(q.x, q.y, q.r * 0.6 * easeOutCubic(Math.min(1, age / 0.35)), 0, TAU);
        ctx.strokeStyle = rgba(colA, 0.8 * (1 - age));
        ctx.lineWidth = 2;
        ctx.stroke();
        const N = q.depth + 1;
        const text = N >= 3 ? `연쇄 ×${N}` : '반응!';
        const s = age < 0.15 ? 0.6 + (0.6 * age) / 0.15 : 1.2 - 0.2 * Math.min(1, (age - 0.15) / 0.2);
        const size = (N >= 3 ? 11 + 3 * N : 12) * s;
        ctx.save();
        ctx.globalAlpha = age > 0.6 ? (1 - age) / 0.4 : 1;
        ctx.font = `900 ${size.toFixed(1)}px ${FONT}`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.lineWidth = 3;
        ctx.strokeStyle = 'rgba(10, 8, 16, 0.9)';
        const y = q.y - q.r * 0.5 - 10 - 14 * age;
        ctx.strokeText(text, q.x, y);
        ctx.fillStyle = N >= 4 ? '#ff4a3a' : N === 3 ? '#ff9a2a' : colB;
        ctx.fillText(text, q.x, y);
        ctx.restore();
      }
    });
  }

  /** 탭 시안: 탭이 연 자리 */
  private tapHits: { id: string; x: number; y: number; t: number }[] = [];
  /** 무기 그림 하나 (받침 그림 그대로) */
  private weaponPic(id: string, x: number, y: number, size: number, alpha = 1): void {
    const themed = !!this.theme?.art?.plinth;
    this.curSrc = themed ? id : null;
    this.themeMount = themed;
    this.icon(ARMS[id].emoji, x, y, themed ? size / this.theme!.mount : size, false, 0, alpha);
    this.themeMount = false;
    this.curSrc = null;
  }

  /** 탭 시안 (data/tap.ts): 받침 → 탭 자리 줄 + 톡 튀어나오는 무기 그림 · 집중 표시 */
  private drawTap(w: World): void {
    const c = w.chaos;
    const T = c?.tapRoot;
    if (!c || !T) return;
    const ctx = this.ctx;
    const LIFE = 0.5;
    this.tapHits = this.tapHits.filter((q) => this.time - q.t < LIFE && this.time >= q.t);
    plain(() => {
      if (T.spot) {
        // 집중: 누른 자리 테 (남은 시간만큼) + 표시된 적 꺾쇠
        const left = clamp((T.spot.until - w.time) / TAP.rally.ttl, 0, 1);
        ctx.beginPath();
        ctx.arc(T.spot.x, T.spot.y, TAP.rally.r, -Math.PI / 2, -Math.PI / 2 + TAU * left);
        ctx.strokeStyle = rgba('#ffe07a', 0.7);
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.strokeStyle = '#ffe07a';
        ctx.lineWidth = 2;
        for (const e of w.enemies) {
          if (e.dead || !T.marked(e)) continue;
          const r = e.radius + 4;
          ctx.beginPath();
          for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
            ctx.moveTo(e.x + sx * r, e.y + sy * (r - 5));
            ctx.lineTo(e.x + sx * r, e.y + sy * r);
            ctx.lineTo(e.x + sx * (r - 5), e.y + sy * r);
          }
          ctx.stroke();
        }
      }
      for (const q of this.tapHits) {
        const age = (this.time - q.t) / LIFE;
        const col = this.srcCol(q.id, CATEGORY_COLOR[ARMS[q.id].cat]);
        const m = c.mountOf(q.id);
        if (m && age < 0.5) {
          const head = clamp(age / 0.18, 0, 1);
          const tail = clamp((age - 0.14) / 0.36, 0, 1);
          ctx.beginPath();
          ctx.moveTo(m.x + (q.x - m.x) * tail, m.y + (q.y - m.y) * tail);
          ctx.lineTo(m.x + (q.x - m.x) * head, m.y + (q.y - m.y) * head);
          ctx.strokeStyle = rgba(col, 0.75);
          ctx.lineWidth = 2;
          ctx.lineCap = 'round';
          ctx.stroke();
        }
        const s = age < 0.2 ? 0.5 + (0.7 * age) / 0.2 : 1.2 - 0.2 * Math.min(1, (age - 0.2) / 0.2);
        this.weaponPic(q.id, q.x, q.y - 26 - 12 * age, 26 * s, age > 0.6 ? (1 - age) / 0.4 : 1);
      }
    });
  }

  /** 탭 시안: 아래 칸 셋 = 탭에 이은 무기. 톡톡 다음 차례 · 모아서 장전된 만큼 · 집중 다시 누를 수 있기까지 */
  private drawTapBar(w: World): void {
    const T = w.chaos?.tapRoot;
    if (!T) return;
    const ctx = this.ctx;
    const y = this.hintY + 14;
    const n = T.kids.length;
    const gap = 38;
    plain(() => {
      T.kids.forEach((id, i) => {
        const x = FW / 2 + (i - (n - 1) / 2) * gap;
        const fill = T.mode === 'gather' ? clamp(T.gauge * TAP.slots - i, 0, 1) : T.mode === 'rally' ? 1 - T.cd / TAP.rally.cd : 1;
        const on = T.mode === 'pop' ? i === T.next % n : fill >= 1;
        ctx.beginPath();
        ctx.arc(x, y, 15, 0, TAU);
        ctx.fillStyle = on ? '#3a3222' : 'rgba(10, 12, 20, 0.9)';
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x, y, 15, 0, TAU);
        ctx.strokeStyle = 'rgba(217, 206, 180, 0.25)';
        ctx.lineWidth = 2.5;
        ctx.stroke();
        if (T.mode !== 'pop' || on) {
          ctx.beginPath();
          ctx.arc(x, y, 15, -Math.PI / 2, -Math.PI / 2 + TAU * fill);
          ctx.strokeStyle = on ? '#ffe07a' : '#9a927c';
          ctx.stroke();
        }
        this.weaponPic(id, x, y, 21, on ? 1 : 0.65);
      });
      ctx.font = `800 11px ${FONT}`;
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = COLORS.dim;
      ctx.fillText('탭', FW / 2 - ((n - 1) / 2) * gap - 21, y);
    });
  }

  drawWireTop(w: World): void {
    const c = w.chaos;
    this.drawTap(w);
    if (c?.wireOn) this.drawMarks(c);
    if (!c?.wireOn || !this.wireHits.length) return;
    const look = this.wireLook;
    const ctx = this.ctx;
    const LIFE = look === 'tag' || look === 'count' || look === 'best' ? 0.8 : look === 'chain' || look === 'mix' ? 0.55 : 0.5;
    const focus = look === 'peek' ? this.wireFocus(c) : null;
    this.wireHits = this.wireHits.filter((q) => this.time - q.t < LIFE && this.time >= q.t);
    plain(() => {
      for (const q of this.wireHits) {
        const age = (this.time - q.t) / LIFE;
        const colA = this.srcCol(q.a, CATEGORY_COLOR[ARMS[q.a].cat]);
        const colB = this.srcCol(q.b, CATEGORY_COLOR[ARMS[q.b].cat]);
        const fade = 1 - age;
        if (look === 'jolt' || look === 'best') {
          // 열린 자리: A 색 고리 하나 (빛이 받침에 닿은 뒤)
          const a2 = clamp((age * LIFE - 0.18) / 0.4, 0, 1);
          if (a2 > 0 && a2 < 1) {
            ctx.beginPath();
            ctx.arc(q.x, q.y, 6 + 20 * easeOutCubic(a2), 0, TAU);
            ctx.strokeStyle = rgba(colA, 0.95 * (1 - a2));
            ctx.lineWidth = 3;
            ctx.stroke();
          }
        }
        if ((look === 'count' || (look === 'best' && q.depth >= 2)) && age < 1) {
          // 열린 자리 위 "연쇄 ×N" (N = 사슬에서 몇째): 깊을수록 크고 뜨겁게
          const N = q.depth + 1;
          const s = age < 0.15 ? 0.6 + (0.6 * age) / 0.15 : 1.2 - 0.2 * Math.min(1, (age - 0.15) / 0.2);
          const size = (10 + 3 * N) * s;
          const hue = N >= 4 ? '#ff4a3a' : N === 3 ? '#ff9a2a' : '#ffe07a';
          ctx.save();
          ctx.globalAlpha = age > 0.6 ? (1 - age) / 0.4 : 1;
          ctx.font = `900 ${size.toFixed(1)}px ${FONT}`;
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.lineWidth = 3;
          ctx.strokeStyle = 'rgba(10, 8, 16, 0.9)';
          const y = q.y - 22 - 14 * age;
          ctx.strokeText(`연쇄 ×${N}`, q.x, y);
          ctx.fillStyle = hue;
          ctx.fillText(`연쇄 ×${N}`, q.x, y);
          ctx.restore();
          if (look === 'count') {
            ctx.beginPath();
            ctx.arc(q.x, q.y, 5 + 14 * easeOutCubic(age), 0, TAU);
            ctx.strokeStyle = rgba(hue, 0.9 * (1 - age));
            ctx.lineWidth = 2 + N * 0.5;
            ctx.stroke();
          }
        }
        if (look === 'pop' || look === 'mix' || (look === 'peek' && (q.a === focus || q.b === focus))) {
          // A 색 고리가 퍼지고 그 가운데 B 그림이 톡 튀어나왔다 사라짐
          ctx.beginPath();
          ctx.arc(q.x, q.y, 8 + 22 * easeOutCubic(age), 0, TAU);
          ctx.strokeStyle = rgba(colA, 0.95 * fade);
          ctx.lineWidth = 3;
          ctx.stroke();
          const s = age < 0.25 ? age / 0.25 : 1;
          this.icon(ARMS[q.b].emoji, q.x, q.y - 2 - 10 * age, 20 * (0.6 + 0.6 * s), false, 0, fade);
        }
        if (look === 'beam') {
          // B 받침에서 열린 자리로 빛줄 (머리가 먼저 닿고 꼬리가 따라 사라짐)
          const mb = c.mountOf(q.b);
          if (mb) {
            const head = clamp(age / 0.3, 0, 1);
            const tail = clamp((age - 0.3) / 0.7, 0, 1);
            const hx = mb.x + (q.x - mb.x) * head;
            const hy = mb.y + (q.y - mb.y) * head;
            const tx = mb.x + (q.x - mb.x) * tail;
            const ty = mb.y + (q.y - mb.y) * tail;
            const g = ctx.createLinearGradient(tx, ty, hx, hy);
            g.addColorStop(0, rgba(colB, 0));
            g.addColorStop(1, rgba(colB, 0.95));
            ctx.beginPath();
            ctx.moveTo(tx, ty);
            ctx.lineTo(hx, hy);
            ctx.strokeStyle = g;
            ctx.lineWidth = 3;
            ctx.lineCap = 'round';
            ctx.stroke();
            if (head >= 1) {
              ctx.beginPath();
              ctx.arc(q.x, q.y, 5 + 10 * (age - 0.3), 0, TAU);
              ctx.strokeStyle = rgba(colB, fade);
              ctx.lineWidth = 2;
              ctx.stroke();
            }
          }
        }
        if (look === 'chain' || (look === 'mix' && q.depth >= 2)) {
          // 신호가 온 곳 → 열린 자리: 꺾인 번개 (A 색), 열린 자리에 B 색 점. 깊을수록 굵게
          const n = 4;
          const dx = q.x - q.fx;
          const dy = q.y - q.fy;
          const len = Math.hypot(dx, dy) || 1;
          ctx.beginPath();
          ctx.moveTo(q.fx, q.fy);
          for (let i = 1; i < n; i++) {
            const j = Math.sin(q.seed * (i + 1) * 3.1) * Math.min(14, len * 0.12);
            ctx.lineTo(q.fx + (dx * i) / n - (dy / len) * j, q.fy + (dy * i) / n + (dx / len) * j);
          }
          ctx.lineTo(q.x, q.y);
          ctx.strokeStyle = rgba(colA, 0.85 * fade);
          ctx.lineWidth = 1.8 + 0.9 * q.depth;
          ctx.lineJoin = 'round';
          ctx.stroke();
          ctx.beginPath();
          ctx.arc(q.x, q.y, 3 + q.depth, 0, TAU);
          ctx.fillStyle = rgba(colB, fade);
          ctx.fill();
        }
        if (look === 'tag') {
          // 열린 자리 위 꼬리표 "A ▸ B" (그림 둘), 조금 떠오르며 사라짐
          const y = q.y - 20 - 10 * age;
          ctx.globalAlpha = fade;
          ctx.fillStyle = 'rgba(10, 12, 22, 0.82)';
          ctx.beginPath();
          ctx.roundRect(q.x - 28, y - 12, 56, 24, 12);
          ctx.fill();
          ctx.strokeStyle = colA;
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.globalAlpha = 1;
          this.icon(ARMS[q.a].emoji, q.x - 15, y, 16, false, 0, fade);
          ctx.fillStyle = rgba('#ffffff', fade);
          ctx.font = '700 10px sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('▸', q.x, y);
          this.icon(ARMS[q.b].emoji, q.x + 15, y, 16, false, 0, fade);
        }
      }
    });
  }

  /** 적 아래: 설치물·대포·게이트 */
  drawUnder(w: World): void {
    MOTIF.on = this.motif;
    MOTIF.t = this.time;
    this.areaNow = w.chaos?.areaMul ?? 1;
    this.setArtOld(w);
    const c = w.chaos;
    if (!c) return;
    if (this.srcColors) this.colors.update(c);
    this.identFrame(w);
    this.ident2Frame(w);
    const ctx = this.ctx;
    // 무기 받침: 방어선 바로 뒤 한 줄 (넘친 줄은 방어선 위)
    const mounts = c.allMounts();
    if (mounts.length > 0 && this.mountBand) {
      ctx.fillStyle = 'rgba(20, 24, 40, 0.75)';
      ctx.fillRect(0, LINE_Y + 4, FW, 26);
      ctx.strokeStyle = rgba(COLORS.gold, 0.15);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, LINE_Y + 30);
      ctx.lineTo(FW, LINE_Y + 30);
      ctx.stroke();
    }
    const sel = c.selected && c.selected.until > w.time ? c.selected.id : null;
    for (const { id, m: m0 } of mounts) {
      const m = this.jolted(id, m0);
      // 합친 무기 안에 든 무기의 자리: 합친 무기가 그 자리에서도 쏜다 (합친 무기 그림 + 제 갈래 색 점선)
      const root = c.fusion.isKid(id) ? c.rootOf(id) : id;
      const spec = ARMS[root];
      // v4: 합친 무기는 한 자리에서만 (안에 든 무기의 자리는 보이지 않는다)
      if (root !== id && c.fusion.mode === 4) continue;
      if (root !== id) {
        ctx.save();
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.arc(m.x, m.y, 14, 0, TAU);
        ctx.strokeStyle = rgba(CATEGORY_COLOR[ARMS[id].cat], 0.85);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.restore();
      }
      // 체감 F 변신 장면: 1 = 합치기 전 모습을 그렸다 (넘어감), 2 = 눌렸다 튀는 변환을 걸었다 (끝에서 되돌림)
      const fz = this.fzMount(w, id, m);
      if (fz === 1) continue;
      const L = w.augments.stacks(id);
      const glowCol = this.srcCol(root, spec.fusion ? '#ff3cc8' : CATEGORY_COLOR[spec.cat]);
      // 셀: 받침은 어두운 원판 위에 (빛나는 고리 대신 칠한 고리가 그 위에, lvRing)
      if (this.theme?.art?.plinth && !w.config.fxOld && root === id) this.plinthBase(m.x, m.y);
      else if (LOOK.toon && !w.config.fxOld && root === id) {
        const R = FEEL_V.ring;
        plain(() => {
          ctx.beginPath();
          ctx.arc(m.x, m.y, R.r + R.w * 0.5 + 1.5, 0, TAU);
          ctx.fillStyle = rgba(INK, 0.78);
          ctx.fill();
        });
      }
      ART.skin = this.artOf(root);
      const ik = this.identMount(w, root, id, m, glowCol);
      ART.skin = null;
      // 고유 색: 자리 밑에 그 무기 색 받침 고리 (이 색 = 이 무기, 판 위에 같은 색이 보이면 이 무기가 낸 것)
      if (this.srcColors && root === id && w.config.fxOld) {
        ctx.beginPath();
        ctx.arc(m.x, m.y, 14.5, 0, TAU);
        ctx.fillStyle = rgba(glowCol, 0.16);
        ctx.fill();
        ctx.strokeStyle = rgba(glowCol, 0.95);
        ctx.lineWidth = 2.5;
        ctx.stroke();
      }
      if (spec.fusion) {
        // 융합 무기: 무지개빛 고리
        ctx.beginPath();
        ctx.arc(m.x, m.y, 13, 0, TAU);
        ctx.strokeStyle = `hsla(${(this.time * 200 + m.x) % 360}, 100%, 65%, 0.9)`;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      if (id === sel) {
        ctx.beginPath();
        ctx.arc(m.x, m.y, 15, 0, TAU);
        ctx.strokeStyle = rgba(COLORS.charge, 0.9);
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      // 주문 분신: 두 배로 쏘는 동안 겹쳐 보이는 빛
      if ((c.cloned.get(id) ?? -1) > w.time) {
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.5 + 0.2 * Math.sin(this.time * 12);
        if (!this.feelFlatW(w)) ctx.drawImage(this.glow.get('#e0b8ff'), m.x - 20, m.y - 20, 40, 40);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        this.icon(spec.emoji, m.x + 5, m.y - 5, 17, false, 0, 0.35);
      }
      this.curSrc = root;
      this.themeMount = true;
      // 합친 몸 받침 = 몸 그림 + 재료 표식 (④ 섞음). 그림체 받침일 때만
      const fusedArt = root === id && !this.fuseOld && !!this.theme?.art?.plinth && this.theme.sprites.has(root) && !!c.fusion.kids.get(id)?.length;
      this.curKids = fusedArt ? c.fusion.kids.get(id)! : null;
      const thGun = spec.p.look ? this.themed(spec.emoji) : null;
      if (thGun) {
        this.themedGun(thGun, m.x, m.y, c.aim.get(root) ?? -Math.PI / 2, w.time - (c.firedAt.get(root) ?? -9));
      } else if (m.wall !== 0 && spec.p.look) {
        this.gun(spec.p.look, m.x, m.y, c.aim.get(root) ?? -Math.PI / 2, 0, w.time - (c.firedAt.get(root) ?? -9));
      } else {
        const bob = spec.cat === 'magic' ? Math.sin(this.time * 2 + m.x) * 2 : 0;
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.22;
        if (!this.feelFlatW(w)) ctx.drawImage(this.glow.get(glowCol), m.x - 14, m.y - 14 + bob, 28, 28);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        // 합친 무기: 안에 든 갈래 색 고리를 겹쳐 그린다 (무엇을 합쳤는지 한눈에). 체감 (V): 지금은 받침 레벨 고리 칸 수가 대신
        if (w.config.fxOld) (c.fusion.kids.get(id) ?? []).forEach((k, i) => {
          ctx.beginPath();
          ctx.arc(m.x, m.y + bob, (this.srcColors ? 17.5 : 12) + i * 3, 0, TAU);
          // 고유 색을 켜면 안에 든 무기는 몸 색 그대로 (메인 색만 유지), 겹친 고리 수 = 안에 든 무기 수
          ctx.strokeStyle = this.srcColors ? rgba(glowCol, 0.55) : rgba(CATEGORY_COLOR[ARMS[k].cat], 0.9);
          ctx.lineWidth = this.srcColors ? 1.5 : 2;
          ctx.stroke();
        });
        this.tint = LOOK.flat && this.srcColors ? this.colors.of(root) : null;
        this.icon(spec.emoji, m.x, m.y + bob, this.theme?.art?.plinth ? PLINTH_FIT / this.theme.mount : 19);
        this.tint = null;
      }
      this.themeMount = false;
      this.curSrc = null;
      this.curKids = null;
      // 합친 무기: 안에 든 무기를 자리 위에 작게 (무엇이 들었는지 · 합치면 자리 모습이 바뀐다). 총 모양 자리도.
      // ④ 섞음 그림이면 그림 안 문양이 대신
      if (c.fusion.v5 && !w.config.fxOld && root === id && !fusedArt)
        (c.fusion.kids.get(id) ?? []).slice(0, 3).forEach((k, i) => {
          const e = ARMS[k]?.emoji;
          if (e) this.icon(e, m.x + 11 - i * 9, m.y - 14, 11);
        });
      // 합성 v5 공명: 반응이 쌓이는 게이지 (안에 든 무기 색), 공명 중엔 번쩍이며 남은 시간
      if (c.fusion.v5 && c.fusion.has(id) && !c.fusion.isKid(id)) {
        const kid = c.fusion.kids.get(id)?.[0];
        const col = this.srcCol(id, kid ? CATEGORY_COLOR[ARMS[kid].cat] : '#ffffff');
        const on = c.fusion.resonating(id);
        const lv = c.fusion.resLevel(id);
        if (on) {
          ctx.globalCompositeOperation = 'lighter';
          ctx.globalAlpha = 0.55 + 0.25 * Math.sin(this.time * 16);
          if (!this.feelFlatW(w)) ctx.drawImage(this.glow.get(col), m.x - 30, m.y - 30, 60, 60);
          ctx.globalAlpha = 1;
          ctx.globalCompositeOperation = 'source-over';
        }
        ctx.beginPath();
        ctx.arc(m.x, m.y, 18, 0, TAU);
        ctx.strokeStyle = rgba(col, 0.18);
        ctx.lineWidth = 2.5;
        ctx.stroke();
        if (lv > 0) {
          ctx.beginPath();
          ctx.arc(m.x, m.y, 18, -Math.PI / 2, -Math.PI / 2 + TAU * lv);
          ctx.strokeStyle = on ? (this.feelFlatW(w) ? mixHex(col, '#ffffff', 0.35) : '#ffffff') : rgba(col, 0.95);
          ctx.lineWidth = on ? 3.5 : 2.5;
          ctx.stroke();
        }
      }
      if (!w.config.fxOld && root === id) this.lvRing(w, id, m.x, m.y, glowCol);
      else this.pips(m.x, m.y + 12, L);
      if (root === id && this.cdLook !== 'top' && this.cdLook !== 'dim') this.mountCd(w, id, m.x, m.y);
      if (ik) ctx.restore();
      if (fz === 2) ctx.restore();
    }
    const g = c.gate;
    if (g) {
      const x0 = g.x - g.w / 2;
      const grad = ctx.createLinearGradient(0, g.y - 10, 0, g.y + 10);
      grad.addColorStop(0, 'rgba(77, 210, 255, 0)');
      grad.addColorStop(0.5, 'rgba(77, 210, 255, 0.35)');
      grad.addColorStop(1, 'rgba(77, 210, 255, 0)');
      ctx.fillStyle = grad;
      ctx.fillRect(x0, g.y - 10, g.w, 20);
      ctx.strokeStyle = '#4dd2ff';
      ctx.lineWidth = 2;
      ctx.strokeRect(x0, g.y - 10, g.w, 20);
      ctx.font = `900 14px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#e8fbff';
      ctx.fillText(`×${g.mult}`, g.x, g.y + 1);
      ctx.textBaseline = 'alphabetic';
    }
    // 다듬은 범위 공격: 끌려가는 적 꼬리 · 땅 갈라짐 (적 아래)
    if (!w.config.fxOld) this.areaUnder(w);
    ART.skin = null;
    // 무기 다듬기 2차 (sky): 떨어질 자리 그림자 예고 (적 아래)
    if (!w.config.fxOld) this.skyUnder(w);
    ART.skin = null;
    if (this.stuck.length) this.drawStuck();
    this.identDrawLinks();
    ART.skin = null;
    this.ident2Mounts(w);
  }

  private pips(x: number, y: number, n: number): void {
    const ctx = this.ctx;
    ctx.fillStyle = COLORS.gold;
    for (let i = 0; i < n; i++) {
      ctx.beginPath();
      ctx.arc(x - (n - 1) * 2.5 + i * 5, y, 1.6, 0, TAU);
      ctx.fill();
    }
  }

  /** 벽에 붙은 총: 받침대 + 겨누는 총 (모양은 GunLook) + 총구 불꽃 */
  private gun(look: GunLook, x: number, y: number, ang: number, wall: number, since: number): void {
    const ctx = this.ctx;
    // 받침대 (아래 반원)
    ctx.beginPath();
    ctx.arc(x, y + 5 + wall * 0, 7, Math.PI, 0);
    ctx.closePath();
    ctx.fillStyle = '#20232f';
    ctx.fill();
    ctx.strokeStyle = '#4a4f63';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    // 위아래가 뒤집히지 않게 (왼쪽을 겨누면 거울)
    if (Math.cos(ang) < 0) ctx.scale(1, -1);
    // 반동: 쏜 직후 살짝 뒤로
    const kick = since < 0.06 ? -2.5 * (1 - since / 0.06) : 0;
    ctx.translate(kick, 0);
    const c = look.color;
    ctx.fillStyle = c;
    ctx.strokeStyle = 'rgba(0,0,0,0.6)';
    ctx.lineWidth = 0.8;
    // 개머리판
    if (look.stock) {
      ctx.beginPath();
      ctx.moveTo(-look.body / 2, -look.bh / 2);
      ctx.lineTo(-look.body / 2 - 7, -look.bh / 2 + 1);
      ctx.lineTo(-look.body / 2 - 7, look.bh / 2 + 2);
      ctx.lineTo(-look.body / 2, look.bh / 2);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
    // 몸통
    ctx.fillRect(-look.body / 2, -look.bh / 2, look.body, look.bh);
    ctx.strokeRect(-look.body / 2, -look.bh / 2, look.body, look.bh);
    // 손잡이
    ctx.fillRect(-look.body / 2 + 1, look.bh / 2 - 1, 3, 5);
    // 탄창
    if (look.mag) ctx.fillRect(1, look.bh / 2 - 1, 3, 6);
    // 연료통
    if (look.tank) {
      ctx.beginPath();
      ctx.arc(-1, look.bh / 2 + 3, 3.5, 0, TAU);
      ctx.fill();
      ctx.stroke();
    }
    // 총열
    const x0 = look.body / 2;
    const barrels = look.barrels ?? 1;
    for (let i = 0; i < barrels; i++) {
      const off = barrels > 1 ? (i - (barrels - 1) / 2) * (look.bw / barrels) * 1.2 + Math.sin(this.time * 40 + i) * 0.5 : 0;
      ctx.fillStyle = look.tube ? c : '#2a2e3a';
      ctx.fillRect(x0, off - (barrels > 1 ? 1 : look.bw / 2), look.len, barrels > 1 ? 2 : look.bw);
      ctx.strokeRect(x0, off - (barrels > 1 ? 1 : look.bw / 2), look.len, barrels > 1 ? 2 : look.bw);
    }
    // 조준경
    if (look.scope) {
      ctx.fillStyle = '#15171f';
      ctx.fillRect(-2, -look.bh / 2 - 4, 10, 3.5);
    }
    // 에너지 무기 빛
    if (look.glow) {
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.5 + 0.3 * Math.sin(this.time * 6);
      ctx.fillStyle = look.glow;
      ctx.fillRect(-look.body / 2 + 2, -1, look.body - 4, 2);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.restore();
  }

  private cannon(x: number, y: number, dir: number): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(dir, 1);
    ctx.rotate(-0.5);
    ctx.fillStyle = '#3a3f55';
    ctx.fillRect(-2, -5, 22, 10);
    ctx.strokeStyle = '#8a90a8';
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-2, -5, 22, 10);
    ctx.restore();
    ctx.beginPath();
    ctx.arc(x, y + 4, 7, 0, TAU);
    ctx.fillStyle = '#2a2e40';
    ctx.fill();
    ctx.stroke();
  }

  /** 적 위: 난입 물체 */
  drawActors(w: World): void {
    this.setArtOld(w);
    this.fxOld = !!w.config.fxOld;
    this.ulookOld = w.isOld('ulook');
    this.wheelOld = w.isOld('artfx');
    this.atkOld = w.isOld('atklook');
    this.arrowOld = w.isOld('arrowfx');
    this.sawOld = w.isOld('sawmode');
    this.crawlOld = w.isOld('crawl');
    this.unitEndOld = w.isOld('unitend');
    this.rollOld = w.isOld('roll');
    this.zapTick = w.config.paceOld ? ZAP.tick : PACE.zapTick;
    const c = w.chaos;
    if (!c) return;
    const ctx = this.ctx;
    this.lnChaos = c;
    this.lvKs.clear();
    this.fusedTeam = this.focusFused || this.tierDim ? this.fusedOf(w) : null;
    // 다듬기 2차 (돌격 · 소환수 · 쓸기 · 정령): 움직임 상태와 sim 시각, 발밑 먼지
    this.ufx = this.fxOld ? null : c.unitFx;
    this.simT = w.time;
    if (!this.fxOld) this.drawDust(ctx);
    // 합성 v5 한 몸: 합친 무기가 낸 것은 안에 든 무기의 갈래 색으로 빛난다 (공명 중엔 더 크게)
    if (this.srcColors && !this.feelFlat) {
      // 고유 색: 무기가 낸 것은 모두 그 몸의 색으로 은은히 (공명 중엔 더 크게)
      ctx.globalCompositeOperation = 'lighter';
      for (const a of c.actors) {
        if (a.t < 0 || HALO_SKIP.has(a.kind)) continue;
        const col = this.colors.of(a.src);
        if (!col) continue;
        const res = c.fusion.v5 && c.fusion.resonating(c.rootOf(a.src));
        const s = res ? 40 + 6 * Math.sin(this.time * 14 + a.id) : 30;
        ctx.globalAlpha = res ? 0.65 : 0.5;
        ctx.drawImage(this.glow.get(col), a.x - s / 2, a.y - s / 2, s, s);
      }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    } else if (c.fusion.v5 && c.fusion.kids.size > 0 && !this.feelFlat) {
      const halo = new Map<string, { col: string; res: boolean }>();
      for (const [r, ks] of c.fusion.kids) {
        if (c.fusion.isKid(r) || ks.length === 0) continue;
        halo.set(r, { col: CATEGORY_COLOR[ARMS[ks[0]].cat], res: c.fusion.resonating(r) });
      }
      ctx.globalCompositeOperation = 'lighter';
      for (const a of c.actors) {
        if (a.t < 0 || HALO_SKIP.has(a.kind)) continue;
        const h = halo.get(a.src);
        if (!h) continue;
        const s = h.res ? 40 + 6 * Math.sin(this.time * 14 + a.id) : 26;
        ctx.globalAlpha = h.res ? 0.6 : 0.35;
        ctx.drawImage(this.glow.get(h.col), a.x - s / 2, a.y - s / 2, s, s);
      }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    // 미사일 연기: 꼬리에 한 줌씩 → 흩어져 뻗었다 꺾어 들어가는 길이 남는다
    if (!w.config.fxOld) {
      for (const a of c.actors) {
        if (a.t < 0 || a.kind !== 'bullet' || a.p?.tracer !== 'rocket' || this.puffs.length >= 360) continue;
        const sp = Math.hypot(a.vx, a.vy) || 1;
        this.puffs.push({ x: a.x - (a.vx / sp) * 6, y: a.y - (a.vy / sp) * 6, t: 0, col: this.srcCol(a.src, '#c8d0e8') });
      }
      if (LOOK.toon) {
        // 셀 연기: 남색 테 낀 회색 덩이, 알파 세 칸 (점마다 다시 칠하면 무거워서 둘에 하나만)
        for (const p of this.puffs) {
          const f = p.t / PUFF_LIFE;
          if (f > 0.85 || (p.x * 7 + p.y * 3) % 2 < 1) continue;
          celDisc(ctx, p.x, p.y - f * 6, 1.4 + f * 3.6, mixHex('#8a92a6', p.col, 0.3), stepA(0.75 * (1 - f)), false);
        }
      } else
      for (const p of this.puffs) {
        const f = p.t / PUFF_LIFE;
        ctx.globalAlpha = 0.32 * (1 - f);
        ctx.fillStyle = rgba(mixHex('#9aa3b8', p.col, 0.35), 1);
        ctx.beginPath();
        ctx.arc(p.x, p.y - f * 6, 1.6 + f * 4.5, 0, TAU);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    // 무기를 눌러 고른 동안: 그 무기(합친 무기면 안에 든 무기까지)가 낸 것만 밝게, 나머지는 어둡게 (어느 무기가 무슨 공격인지)
    const sel = this.selectedTeam(w);
    const up = sel ? null : this.upFocusTeam(w);
    const team = sel ?? up ?? this.fusedTeam;
    if (team) {
      for (const a of c.actors) if (a.t >= 0 && !team.has(a.src)) this.actor(a, ctx);
      // 눌러 고른 무기는 진하게, 레벨 업을 고른 순간은 옅게 (흐름을 덜 끊게)
      // 미리보기 합친 몸만 또렷은 막 없이 (12-06 유저: "어둡게 덮는 건 별로"): 나머지를 작게만
      ctx.fillStyle = sel ? 'rgba(5, 6, 12, 0.72)' : up ? `rgba(5, 6, 12, ${0.4 * clamp((this.upFocus!.until - this.time) / 0.4, 0, 1)})` : 'rgba(0, 0, 0, 0)';
      ctx.fillRect(0, 0, FW, LINE_Y);
      ctx.globalCompositeOperation = 'lighter';
      if (!this.feelFlat) for (const a of c.actors) {
        if (a.t < 0 || !team.has(a.src) || HALO_SKIP.has(a.kind)) continue;
        ctx.globalAlpha = 0.45;
        ctx.drawImage(this.glow.get(this.srcCol(a.src, CATEGORY_COLOR[ARMS[a.src]?.cat ?? 'gun'])), a.x - 16, a.y - 16, 32, 32);
      }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      for (const a of c.actors) if (a.t >= 0 && team.has(a.src)) this.actor(a, ctx);
    } else for (const a of c.actors) if (a.t >= 0) this.actor(a, ctx);
    this.flushBatch();
    // 합친 몸이 낸 탄 · 소환수에 안에 든 무기를 태운다 (11-28 유저 "합성하면 확실하게 체감돼야 하는데 뭐가 달라졌는지 모르겠다")
    if (c.fusion.v5 && c.fusion.kids.size > 0 && !w.config.fxOld) {
      for (const a of c.actors) {
        if (a.t < 0 || !RIDE_KINDS.has(a.kind) || (a.kind === 'bullet' && a.id % 2)) continue;
        const kid = c.fusion.kids.get(a.src)?.[0];
        if (!kid) continue;
        const e = ARMS[kid]?.emoji;
        if (e) this.icon(e, a.x + 7, a.y - 7, a.kind === 'bullet' ? 9 : 11, false, 0, 0.95);
      }
    }
    // 다듬기 2차: 불똥 · 주문 빛줄기 · 시간 정지
    if (!this.fxOld) this.lnDraw(w);
    // 무기 다듬기 2차 (sky): 떨어진 자리 섬광 · 먼지 · 납작, 벼락 섬광
    if (!w.config.fxOld) this.skyAfter(w);
    // 주문: 변이된 적은 보라 덩어리, 매혹된 적은 분홍 테두리 + 위 화살
    for (const e of w.enemies) {
      if (e.dead) continue;
      if (e.poly > 0) {
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius * 0.9, 0, TAU);
        ctx.fillStyle = rgba('#3a2a5a', 0.85);
        ctx.fill();
        ctx.strokeStyle = rgba('#b4a0ff', 0.9);
        ctx.lineWidth = 1.5;
        ctx.setLineDash([2, 3]);
        ctx.lineDashOffset = -this.time * 20;
        ctx.stroke();
        ctx.setLineDash([]);
      }
      if (e.charm > 0) {
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius + 4, 0, TAU);
        ctx.strokeStyle = rgba('#ff6fb5', 0.9);
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(e.x - 4, e.y - e.radius - 4);
        ctx.lineTo(e.x, e.y - e.radius - 10);
        ctx.lineTo(e.x + 4, e.y - e.radius - 4);
        ctx.stroke();
      }
    }
    if (c.hasteUntil > w.time) {
      ctx.strokeStyle = rgba('#e0b8ff', 0.35 + 0.15 * Math.sin(this.time * 10));
      ctx.lineWidth = 3;
      ctx.strokeRect(2, 2, FW - 4, LINE_Y - 4);
    }
    // 떼가 붙어 약해진 적: 연두 점이 맴돌고 테두리가 옅게 빛난다
    for (const e of w.enemies) {
      if (e.dead || e.infest <= 0) continue;
      ctx.beginPath();
      ctx.arc(e.x, e.y, e.radius + 3, 0, TAU);
      ctx.strokeStyle = rgba(CATEGORY_COLOR.swarm, 0.45);
      ctx.lineWidth = 1;
      ctx.stroke();
      for (let i = 0; i < 4; i++) {
        const g = this.time * 6 + i * 1.57 + e.id;
        ctx.beginPath();
        ctx.arc(e.x + Math.cos(g) * (e.radius + 2), e.y + Math.sin(g) * (e.radius + 2), 1.4, 0, TAU);
        ctx.fillStyle = CATEGORY_COLOR.swarm;
        ctx.fill();
      }
    }
    // 총구 불꽃
    if (LOOK.toon) {
      // 셀: 쏘는 쪽으로 뾰족한 별 (남색 테 · 노랑 · 밝은 칸), 두 칸으로 작아진다
      for (const f of this.flashes) {
        const s = (f.big ? 10 : 6.5) * (f.t < 0.03 ? 1 : 0.7);
        flashStar(ctx, f.x + Math.cos(f.a) * s * 0.5, f.y + Math.sin(f.a) * s * 0.5, s, '#ffc94d', 1, f.a, f.big ? 5 : 4);
      }
    } else ctx.globalCompositeOperation = 'lighter';
    if (!LOOK.toon) for (const f of this.flashes) {
      const s = (f.big ? 22 : 14) * (1 - f.t / 0.06);
      ctx.drawImage(this.glow.get('#ffd36b'), f.x - s / 2, f.y - s / 2, s, s);
      ctx.strokeStyle = rgba('#fff7d0', 0.9);
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(f.x, f.y);
      ctx.lineTo(f.x + Math.cos(f.a) * s * 0.7, f.y + Math.sin(f.a) * s * 0.7);
      ctx.stroke();
    }
    ctx.globalCompositeOperation = 'source-over';
    // 탄피
    ctx.fillStyle = '#e8b04a';
    for (const cs of this.casings) {
      ctx.save();
      ctx.translate(cs.x, cs.y);
      ctx.rotate(cs.r);
      ctx.globalAlpha = 1 - cs.t / 0.5;
      ctx.fillRect(-1.5, -0.8, 3, 1.6);
      ctx.restore();
    }
    ctx.globalAlpha = 1;
    this.ident2Veil(w);
    this.drawSelected(w);
    this.drawUpPops(w);
    this.fzDraw(w);
    for (const p of this.pops) {
      const k = p.t / (p.huge ? 1.6 : 0.8);
      // 공명은 오래 또렷하게 (끝 30% 에서만 사라진다)
      ctx.globalAlpha = p.huge ? Math.min(1, (1 - k) / 0.3) : 1 - k;
      ctx.textAlign = 'center';
      if (p.big) {
        // 극적 반응 이름: 처음에 크게 튀었다가 올라가며 사라진다. 글자가 화면 밖으로 잘리지 않게 안으로 당긴다
        const sc = k < 0.15 ? 1 + (0.15 - k) * 4 : 1;
        ctx.font = `900 ${Math.round((p.huge ? 22 : 17) * sc)}px ${FONT}`;
        const half = ctx.measureText(p.text).width / 2 + 6;
        const x = half * 2 >= FW ? FW / 2 : clamp(p.x, half, FW - half);
        const y = p.y - k * (p.huge ? 14 : 22);
        ctx.lineWidth = p.huge ? 5 : 4;
        ctx.strokeStyle = 'rgba(0,0,0,0.75)';
        ctx.strokeText(p.text, x, y);
        ctx.fillStyle = p.color;
        ctx.fillText(p.text, x, y);
        continue;
      }
      ctx.font = `900 13px ${FONT}`;
      ctx.fillStyle = p.color;
      ctx.fillText(p.text, p.x, p.y - k * 18);
    }
    ctx.globalAlpha = 1;
  }

  /** 눌러서 고른 무기: 사거리 원(총·포탑) 또는 "화면 전체", 그리고 이름·레벨·다음 레벨 효과 */
  /** 레벨 업을 고른 무기의 몸 전체 (잠깐) */
  private upFocusTeam(w: World): Set<string> | null {
    const c = w.chaos!;
    const f = this.upFocus;
    if (!f || f.until <= this.time || c.lv(f.id) <= 0) return null;
    const out = new Set<string>();
    const add = (id: string) => {
      out.add(id);
      for (const k of c.fusion.kids.get(id) ?? []) add(k);
    };
    add(c.rootOf(f.id));
    return out;
  }

  /** 레벨 업을 고른 순간: 무기 자리에서 고리가 번지고, 위에 "카빈 Lv 3 → 4" 와 그 레벨 효과 (합친 무기 안이면 합친 이름 · 등급) */
  private drawUpPops(w: World): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    if (!this.fxOld) this.feelUpQueued(w);
    for (const u of this.upPops) {
      const spec = ARMS[u.id];
      const root = c.rootOf(u.id);
      const m = c.mountOf(root) ?? (this.fxOld ? undefined : this.feelHandAt(spec));
      if (!spec || !m) continue;
      const L = w.augments.stacks(u.id);
      const k = u.t / 1.8;
      const col = this.fxOld ? CATEGORY_COLOR[spec.cat] : this.srcCol(root, CATEGORY_COLOR[spec.cat]);
      // 고리 두 겹
      ctx.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 2; i++) {
        const q = clamp(u.t / 0.6 - i * 0.35, 0, 1);
        if (q <= 0 || q >= 1 || !c.mountOf(root)) continue;
        ctx.beginPath();
        ctx.arc(m.x, m.y, 12 + q * 34, 0, TAU);
        ctx.strokeStyle = rgba(col, 0.9 * (1 - q));
        ctx.lineWidth = 3;
        ctx.stroke();
      }
      ctx.globalAlpha = 0.6 * (1 - k);
      if (!this.feelFlat) ctx.drawImage(this.glow.get(col), m.x - 26, m.y - 26, 52, 52);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      // 글
      const kid = root !== u.id || c.fusion.kids.has(u.id);
      const first = c.fusion.kids.get(root)?.[0];
      const title = L <= 1 ? `NEW · ${spec.name}` : `${kid && first ? `${fuseName(root, first)} · ` : ''}${spec.name} Lv ${L - 1} → ${L}`;
      const grade = kid && c.fuseRule !== 'now' ? `등급 ${c.gradeOf(root)}` : '';
      const eff = L >= 2 ? (this.fxOld ? spec.up[L - 2]?.label ?? '' : this.feelUpText(w, u.id, L)) : '';
      const sub = [eff, grade].filter(Boolean).join(' · ');
      const y = m.y - 34 - easeOutCubic(Math.min(1, u.t / 0.3)) * 12 - k * 10;
      ctx.globalAlpha = k < 0.75 ? 1 : (1 - k) / 0.25;
      ctx.textAlign = 'center';
      ctx.font = `900 ${this.fxOld ? 12 : 13}px ${FONT}, ${EMOJI_FONT}`;
      const half = Math.max(ctx.measureText(`${spec.emoji} ${title}`).width, sub ? ctx.measureText(sub).width : 0) / 2 + 8;
      const x = clamp(m.x, half, FW - half);
      ctx.lineWidth = 4;
      ctx.strokeStyle = 'rgba(0,0,0,0.8)';
      ctx.strokeText(`${spec.emoji} ${title}`, x, y);
      ctx.fillStyle = '#ffffff';
      ctx.fillText(`${spec.emoji} ${title}`, x, y);
      if (sub) {
        ctx.font = `${this.fxOld ? 800 : 900} ${this.fxOld ? 10 : 12}px ${FONT}`;
        ctx.strokeText(sub, x, y + 14);
        ctx.fillStyle = rgba(col, 1);
        ctx.fillText(sub, x, y + 14);
      }
      ctx.globalAlpha = 1;
    }
  }

  /** 미리보기 읽힘: 합친 몸 모두와 그 안에 든 무기들 (합친 게 없으면 null) */
  private fusedOf(w: World): Set<string> | null {
    const c = w.chaos!;
    if (!c.fusion.kids.size) return null;
    const out = new Set<string>();
    for (const [root, ks] of c.fusion.kids) {
      out.add(root);
      for (const k of ks) out.add(k);
    }
    return out;
  }

  // ─── 읽힘 3: 무기마다 한 장에 모아 그린 뒤 무기 색 테두리 (실루엣을 여덟 방향으로 밀어 깐다) · 보조 흐리게 ───
  private readonly batch = new Map<string, Actor[]>();
  private batching = false;
  private layer: { a: HTMLCanvasElement; ax: CanvasRenderingContext2D; s: HTMLCanvasElement; sx: CanvasRenderingContext2D } | null = null;
  /** Renderer 가 준다: 모아 그리는 장에도 같은 선 두께 갈고리 */
  prepLayer: ((ctx: CanvasRenderingContext2D) => void) | null = null;

  private flushBatch(): void {
    if (!this.batch.size) return;
    const main = this.ctx;
    const cw = main.canvas.width;
    const chh = main.canvas.height;
    if (!this.layer || this.layer.a.width !== cw || this.layer.a.height !== chh) {
      const mk = () => {
        const c = document.createElement('canvas');
        c.width = cw;
        c.height = chh;
        return [c, c.getContext('2d')!] as const;
      };
      const [a, ax] = mk();
      const [s, sx] = mk();
      installToonHooks(ax);
      this.prepLayer?.(ax);
      this.layer = { a, ax, s, sx };
    }
    const { a: A, ax: L, s: S, sx: SX } = this.layer;
    const t = main.getTransform();
    const k = Math.hypot(t.a, t.b);
    const M = 70;
    for (const [root, list] of this.batch) {
      let x0 = Infinity;
      let y0 = Infinity;
      let x1 = -Infinity;
      let y1 = -Infinity;
      for (const a of list) {
        x0 = Math.min(x0, a.x, a.tx);
        y0 = Math.min(y0, a.y, a.ty);
        x1 = Math.max(x1, a.x, a.tx);
        y1 = Math.max(y1, a.y, a.ty);
      }
      const dx = Math.max(0, Math.floor(t.a * (x0 - M) + t.e));
      const dy = Math.max(0, Math.floor(t.d * (y0 - M) + t.f));
      const w = Math.min(cw, Math.ceil(t.a * (x1 + M) + t.e)) - dx;
      const h = Math.min(chh, Math.ceil(t.d * (y1 + M) + t.f)) - dy;
      if (w <= 0 || h <= 0) continue;
      L.setTransform(1, 0, 0, 1, 0, 0);
      L.clearRect(dx, dy, w, h);
      L.setTransform(t);
      L.globalAlpha = 1;
      L.globalCompositeOperation = 'source-over';
      this.ctx = L;
      this.batching = true;
      for (const a of list) this.actor(a, L);
      this.batching = false;
      this.ctx = main;
      const dim = !!this.fusedTeam && !this.fusedTeam.has(root);
      main.save();
      main.setTransform(1, 0, 0, 1, 0, 0);
      main.globalAlpha = 1;
      main.globalCompositeOperation = 'source-over';
      const col = this.outline > 0 ? (this.colors.of(root) ?? (ARMS[root] ? CATEGORY_COLOR[ARMS[root].cat] : null)) : null;
      if (col) {
        SX.setTransform(1, 0, 0, 1, 0, 0);
        SX.globalCompositeOperation = 'source-over';
        SX.clearRect(dx, dy, w, h);
        SX.drawImage(A, dx, dy, w, h, dx, dy, w, h);
        SX.globalCompositeOperation = 'source-in';
        SX.fillStyle = dim && this.tierDim ? mixHex(col, '#5a5f6a', 0.6) : col;
        SX.fillRect(dx, dy, w, h);
        // 옅은 빛 번짐 (떼 · 빛 원판) 이 여덟 겹으로 쌓여 덩어리가 되지 않게: 알파를 네제곱 (단단한 곳만 테두리)
        SX.globalCompositeOperation = 'destination-in';
        SX.drawImage(S, dx, dy, w, h, dx, dy, w, h);
        SX.drawImage(S, dx, dy, w, h, dx, dy, w, h);
        SX.globalCompositeOperation = 'source-over';
        const px = Math.max(1, Math.round(this.outline * k));
        for (const [ox, oy] of OUTLINE_DIRS) main.drawImage(S, dx, dy, w, h, dx + ox * px, dy + oy * px, w, h);
      }
      if (this.tierDim && dim) main.filter = TIER_FILTER;
      main.drawImage(A, dx, dy, w, h, dx, dy, w, h);
      main.restore();
    }
    this.batch.clear();
  }

  /** 미리보기 읽힘: 이 무기가 합친 몸 밖이라 흐리게 그리나 */
  dimmed(src: string | undefined): boolean {
    return !!this.fusedTeam && !!src && !this.fusedTeam.has(src);
  }

  /** 눌러 고른 무기와 그 안에 든 무기들 (고른 게 없으면 null) */
  private selectedTeam(w: World): Set<string> | null {
    const c = w.chaos!;
    const sel = c.selected;
    if (!sel || sel.until <= w.time) return null;
    const root = c.rootOf(sel.id);
    const out = new Set<string>();
    const add = (id: string) => {
      out.add(id);
      for (const k of c.fusion.kids.get(id) ?? []) add(k);
    };
    add(root);
    return out;
  }

  private drawSelected(w: World): void {
    const c = w.chaos!;
    const sel = c.selected;
    if (!sel || sel.until <= w.time) return;
    const m = c.mountOf(sel.id);
    const spec = ARMS[sel.id];
    if (!m || !spec) return;
    const ctx = this.ctx;
    const fade = clamp((sel.until - w.time) / 0.4, 0, 1);
    const ranged = hasRange(spec.cat);
    const range = c.rangeOf(spec);
    ctx.save();
    ctx.globalAlpha = fade;
    if (ranged && LOOK.toon) {
      // 셀 사거리 원: 바닥에 칠한 원 (옅은 칠 · 두 톤 테) + 천천히 도는 굵은 토막 + 안쪽을 가리키는 갈매기 여덟
      const col = COLORS.charge;
      const circle = (r: number) => () => {
        ctx.beginPath();
        ctx.arc(m.x, m.y, r, 0, TAU);
      };
      const al = stepA(fade, 2);
      decal(ctx, circle(range), col, { fill: 0.1, rim: 0.95, w: 2.4, alpha: al });
      decal(ctx, circle(range - 6), col, { rim: 0.5, w: 2, dash: [6, 8], dashOff: -this.time * 16, alpha: al });
      const pulse = Math.floor(this.time * 3) % 2 ? 3 : 0;
      for (let i = 0; i < 8; i++) {
        const g = (i / 8) * TAU + Math.PI / 8;
        const rr = range - 14 - pulse;
        chevron(ctx, m.x + Math.cos(g) * rr, m.y + Math.sin(g) * rr, g + Math.PI, 7, col, 0.85 * al);
      }
      ctx.globalAlpha = fade;
    } else if (ranged) {
      ctx.beginPath();
      ctx.arc(m.x, m.y, range, 0, TAU);
      ctx.fillStyle = rgba(COLORS.charge, 0.07);
      ctx.fill();
      ctx.strokeStyle = rgba(COLORS.charge, 0.8);
      ctx.lineWidth = 1.5;
      ctx.setLineDash([6, 5]);
      ctx.stroke();
      ctx.setLineDash([]);
    } else {
      ctx.strokeStyle = rgba('#c77dff', 0.6);
      ctx.lineWidth = 3;
      ctx.strokeRect(2, 2, FW - 4, LINE_Y - 2);
    }
    // 개선 explain: 숫자 정보창 대신 어떻게 싸우나 카드 (고치기 전 모습은 아래 정보창)
    if (!w.isOld('explain') && this.explainCard(w, sel.id, m)) {
      ctx.restore();
      return;
    }
    const L = w.augments.stacks(sel.id);
    const next = L < spec.up.length + 1 ? spec.up[L - 1]?.label : null;
    const lines = [
      `${spec.emoji} ${spec.name}  Lv ${L}`,
      ranged ? `사거리 ${Math.round(range)} · 쿨다운 ${c.cooldownOf(sel.id).toFixed(2)}초` : `사거리 없음 (화면 전체) · 쿨다운 ${c.cooldownOf(sel.id).toFixed(1)}초`,
      next ? `다음 레벨: ${next}` : '최대 레벨',
    ];
    // 합친 무기: 합친 이름 · 안에 든 무기 · 반응 (색이 밝은 것이 이 무기가 낸 공격)
    const kids = c.fusion.kids.get(sel.id) ?? [];
    if (kids.length > 0) {
      const all: string[] = [];
      const walk = (id: string) => {
        for (const k of c.fusion.kids.get(id) ?? []) {
          all.push(k);
          walk(k);
        }
      };
      walk(sel.id);
      lines.splice(0, 1, `${spec.emoji} ${fuseName(sel.id, kids[0])}  (합성)`, `${spec.name} Lv ${L}  +  ${all.map((k) => `${ARMS[k].emoji}${ARMS[k].name} Lv ${w.augments.stacks(k)}`).join('  +  ')}`);
      lines.push(`반응: ${all.map((k) => reactName(k)).join(' / ')}`);
    }
    ctx.font = `800 11px ${FONT}, ${EMOJI_FONT}`;
    const wBox = Math.max(...lines.map((t) => ctx.measureText(t).width)) + 16;
    const bx = clamp(m.x - wBox / 2, 4, FW - wBox - 4);
    const hBox = 6 + lines.length * 16;
    const by = m.y - 24 - hBox;
    ctx.fillStyle = 'rgba(10, 12, 20, 0.92)';
    ctx.fillRect(bx, by, wBox, hBox);
    ctx.strokeStyle = rgba(COLORS.charge, 0.6);
    ctx.lineWidth = 1;
    ctx.strokeRect(bx, by, wBox, hBox);
    ctx.textAlign = 'left';
    lines.forEach((t, i) => {
      ctx.fillStyle = i === 0 ? COLORS.text : t.startsWith('다음 레벨') ? COLORS.gold : t.startsWith('반응') ? '#7dffb0' : COLORS.dim;
      ctx.fillText(t, bx + 8, by + 16 + i * 16);
    });
    ctx.restore();
  }

  private actor(a: Actor, ctx: CanvasRenderingContext2D): void {
    // 읽힘 3: 테두리 · 보조 흐리게는 무기(몸)마다 모아 두었다가 한 장씩 (flushBatch)
    if (!this.batching && (this.outline > 0 || this.tierDim) && a.src && !NO_OUTLINE.has(a.kind)) {
      const root = this.lnChaos?.rootOf(a.src) ?? a.src;
      const list = this.batch.get(root);
      if (list) list.push(a);
      else this.batch.set(root, [a]);
      return;
    }
    // 네온 뺀 판 + 고유 색: 그 무기가 낸 그림은 그 무기 색으로 칠한다 (색감 또렷하게)
    this.tint = LOOK.flat && this.srcColors ? this.colors.of(a.src) : null;
    this.lvK = this.lvScale(a);
    this.curSrc = a.src ?? null;
    ART.skin = this.artOf(a.src);
    // 미리보기 읽힘: 그 자리를 가운데로 줄여 그린다
    // 12-06 물체 상한: 몫을 실은 물체는 크게 (√배, 1.7 까지)
    const capS = a.capK && !NO_FX_SCALE.has(a.kind) ? Math.min(1.7, Math.sqrt(a.capK)) : 1;
    const dim = !!this.fusedTeam && !this.fusedTeam.has(a.src);
    const sk = NO_FX_SCALE.has(a.kind) ? 1 : capS * this.fxScale * (this.focusFused && dim ? FOCUS_DIM : 1);
    if (sk !== 1) {
      ctx.save();
      ctx.translate(a.x, a.y);
      ctx.scale(sk, sk);
      ctx.translate(-a.x, -a.y);
    }
    if (!this.identBody(a, ctx)) this.actorBody(a, ctx);
    if (sk !== 1) ctx.restore();
    this.curSrc = null;
    this.ident2Ring(a, ctx);
    ART.skin = null;
    this.lvK = 1;
    this.tint = null;
  }

  private actorBody(a: Actor, ctx: CanvasRenderingContext2D): void {
    const k = clamp(a.t / a.ttl, 0, 1);
    switch (a.kind) {
      case 'meteor': {
        const sky = SKY.get(a);
        if (sky) {
          this.skyFaller(a, sky, ctx);
          break;
        }
        const ang = Math.atan2(a.ty - a.y, a.tx - a.x);
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.7;
        ctx.drawImage(this.glow.get('#ff7a3c'), a.x - 22, a.y - 22, 44, 44);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        this.icon('☄️', a.x, a.y, 30, false, ang - Math.PI * 0.75);
        // 떨어질 자리 표시
        if (a.y > -20) {
          ctx.beginPath();
          ctx.arc(a.tx, a.ty, 10 + 6 * Math.sin(this.time * 20), 0, TAU);
          ctx.strokeStyle = rgba('#ff7a3c', 0.6);
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
        break;
      }
      case 'dino':
        this.icon('🦖', a.x, a.y + Math.abs(Math.sin(a.t * 14)) * -4, 34, a.dir > 0);
        break;
      case 'cow':
        this.icon('🐄', a.x, a.y, 30, false, Math.sin(a.t * 16) * 0.12);
        break;
      case 'sheep':
        this.icon('🐑', a.x, a.y + Math.abs(Math.sin(a.t * 12)) * -5, 24, a.dir > 0);
        break;
      case 'soldier':
        this.icon('💂', a.x, a.y + Math.abs(Math.sin(a.t * 10)) * -3, 20);
        break;
      case 'plane':
        {
          // 그림 맞추기: 낸 무기 그림 (야간 폭격 = 폭격기) 이 있으면 그 그림이 가로지른다
          const pe = this.srcE('✈️');
          if (pe !== '✈️') this.icon(pe, a.x, a.y, 40, a.dir > 0);
          else this.icon('✈️', a.x, a.y, 34, false, a.dir > 0 ? Math.PI / 4 : -Math.PI * 0.75);
        }
        break;
      case 'bomb':
        this.icon('💣', a.x, a.y, 14);
        break;
      case 'cannon':
        this.cannon(a.x, a.y, a.dir);
        break;
      case 'shell':
      case 'banana':
      case 'fireball':
      case 'bananaBit': {
        // 포물선: 출발→목표 사이를 위로 볼록하게
        const h = a.kind === 'bananaBit' ? 18 : a.kind === 'fireball' ? 30 : 70;
        const y = a.y - Math.sin(Math.PI * k) * h;
        if (a.kind === 'shell') {
          ctx.beginPath();
          ctx.arc(a.x, y, 4.5 * this.lvK, 0, TAU);
          ctx.fillStyle = '#20232f';
          ctx.fill();
          ctx.strokeStyle = '#ffb347';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        } else if (a.kind === 'fireball') {
          ctx.globalCompositeOperation = 'lighter';
          ctx.drawImage(this.glow.get('#ff7a3c'), a.x - 12, y - 12, 24, 24);
          ctx.globalCompositeOperation = 'source-over';
          this.icon('🔥', a.x, y, 16);
        } else this.icon('🍌', a.x, y, a.kind === 'banana' ? 26 : 16, false, a.t * 14);
        break;
      }
      case 'donkey':
        this.icon('🐴', a.x, a.y, 34, false, a.t * 6);
        break;
      case 'ufo': {
        const beam = a.t >= 1 && a.t < 2.6;
        if (beam) {
          const grad = ctx.createLinearGradient(0, a.y, 0, LINE_Y);
          grad.addColorStop(0, 'rgba(120, 255, 200, 0.5)');
          grad.addColorStop(1, 'rgba(120, 255, 200, 0.05)');
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.moveTo(a.x - 10, a.y + 8);
          ctx.lineTo(a.x + 10, a.y + 8);
          ctx.lineTo(a.x + 34, LINE_Y);
          ctx.lineTo(a.x - 34, LINE_Y);
          ctx.closePath();
          ctx.fill();
        }
        this.icon('🛸', a.x, a.y + Math.sin(a.t * 5) * 3, 40);
        break;
      }
      case 'train':
        for (let i = 0; i < 3; i++) this.icon(i === 0 ? '🚂' : '🚃', a.x - a.dir * i * 34, a.y, 36, a.dir > 0);
        break;
      case 'dragon': {
        // 아래로 뿜는 불
        ctx.globalCompositeOperation = 'lighter';
        for (let i = 0; i < 6; i++) {
          const yy = a.y + 20 + i * 32;
          const s = 18 + i * 8;
          ctx.globalAlpha = 0.35 - i * 0.04;
          ctx.drawImage(this.glow.get(i % 2 ? '#ff7a3c' : '#ffb347'), a.x + a.dir * 10 - s / 2 + Math.sin(this.time * 30 + i) * 4, yy - s / 2, s, s);
        }
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        this.icon(this.srcE('🐉'), a.x, a.y, 46, a.dir > 0);
        break;
      }
      case 'tornado': {
        ctx.strokeStyle = rgba('#c8d0e8', 0.35);
        ctx.lineWidth = 1.5;
        for (let i = 0; i < 4; i++) {
          ctx.beginPath();
          ctx.ellipse(a.x, a.y - 30 + i * 18, 60 - i * 10, 14 - i * 2, 0, this.time * 6 + i, this.time * 6 + i + Math.PI * 1.4);
          ctx.stroke();
        }
        this.icon('🌪️', a.x, a.y, 64, false, Math.sin(this.time * 8) * 0.08);
        break;
      }
      case 'slot': {
        // 무기별 연출 (artfx): 슬롯 상자 대신 무기 그림 (수레바퀴) 이 돌다 멈추고, 나온 그림이 바퀴 아래
        if (!this.wheelOld) {
          this.wheel(a, ctx);
          break;
        }
        const x = a.x - 66;
        const y = a.y - 26;
        ctx.fillStyle = 'rgba(30, 14, 40, 0.92)';
        ctx.fillRect(x, y, 132, 52);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.strokeRect(x, y, 132, 52);
        for (let i = 0; i < 3; i++) {
          const spinning = !a.reels && a.t < 1.6;
          const e = a.reels ? a.reels[i] : SLOT_SPIN[Math.floor(this.time * 18 + i * 3) % SLOT_SPIN.length];
          this.icon(e, x + 22 + i * 44, a.y, spinning ? 26 : 32, false, 0, spinning ? 0.8 : 1);
        }
        break;
      }
      case 'cookie': {
        const pulse = 0.6 + 0.4 * Math.sin(this.time * 8);
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.5 * pulse;
        ctx.drawImage(this.glow.get(COLORS.gold), a.x - 34, a.y - 34, 68, 68);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        this.icon('🍪', a.x, a.y, 34, false, Math.sin(this.time * 3) * 0.3);
        ctx.font = `900 10px ${FONT}`;
        ctx.textAlign = 'center';
        ctx.fillStyle = rgba(COLORS.gold, pulse);
        ctx.fillText('TAP!', a.x, a.y + 28);
        break;
      }
      case 'frost': {
        const f = 1 - k;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.n * (0.6 + 0.4 * k), 0, TAU);
        ctx.fillStyle = rgba('#9fe8ff', 0.25 * f);
        ctx.fill();
        ctx.strokeStyle = rgba('#e8fbff', 0.8 * f);
        ctx.lineWidth = 2;
        ctx.stroke();
        break;
      }
      case 'laser': {
        // 기둥 (위성 레이저·궤도 폭격·낙뢰 손). ty 가 있으면 그 높이부터. cd = 조준선 시간 (다듬은 기둥)
        if (a.cd > 0 && a.t < a.cd) {
          this.columnAim(a, ctx, a.t / a.cd);
          break;
        }
        const f = 1 - (a.cd > 0 ? clamp((a.t - a.cd) / Math.max(0.01, a.ttl - a.cd), 0, 1) : k);
        const wdt = a.r || 20;
        const top = a.ty > a.y ? a.ty : 0;
        const col = this.tone(a.src, a.emoji ?? '#ff3cc8');
        if (LOOK.flat) {
          // 기둥: 단단한 색 띠 + 어두운 가장자리 + 옅은 속 (빛 번짐 없이)
          ctx.fillStyle = rgba(shade(col, 0.4), 0.85 * f);
          ctx.fillRect(a.x - wdt * 0.62, top, wdt * 1.24, LINE_Y - top);
          ctx.fillStyle = rgba(col, 0.9 * f);
          ctx.fillRect(a.x - wdt * 0.5, top, wdt, LINE_Y - top);
          ctx.fillStyle = rgba(mixHex(col, '#ffffff', 0.35), 0.9 * f);
          ctx.fillRect(a.x - wdt * 0.14, top, wdt * 0.28, LINE_Y - top);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.fillStyle = rgba(col, 0.45 * f);
        ctx.fillRect(a.x - wdt, top, wdt * 2, LINE_Y - top);
        ctx.fillStyle = rgba('#ffffff', 0.8 * f);
        ctx.fillRect(a.x - wdt / 5, top, (wdt * 2) / 5, LINE_Y - top);
        ctx.globalCompositeOperation = 'source-over';
        if (a.cd > 0) this.columnFlash(a, ctx, a.t - a.cd, col);
        break;
      }
      case 'bullet':
        this.bullet(a, ctx);
        break;
      case 'beam': {
        const f = 1 - k;
        // 그림체로 구운 광선 토막을 이어 붙임 (fx/fxArt.ts, 꼬리표 fxart)
        const bm = fxImg('beam', this.theme?.art?.styles?.get(a.src ?? ''));
        if (bm) {
          fxBeam(ctx, bm, a.x, a.y, a.tx, a.ty, Math.max(6, a.r * 2.6), Math.min(1, f * 1.6), this.time * 3);
          break;
        }
        const col = this.tone(a.src, a.emoji ?? '#ff3cc8');
        if (LOOK.flat) {
          this.flatLine(a.x, a.y, a.tx, a.ty, Math.max(2, a.r * 1.4), col, f);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.lineCap = 'round';
        ctx.strokeStyle = rgba(col, 0.5 * f);
        ctx.lineWidth = a.r * 2.5;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(a.tx, a.ty);
        ctx.stroke();
        ctx.strokeStyle = rgba('#ffffff', 0.9 * f);
        ctx.lineWidth = Math.max(1, a.r * 0.6);
        ctx.stroke();
        ctx.lineCap = 'butt';
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'thrown': {
        const arty = ARMS[a.src]?.cat === 'turret';
        if (arty) {
          // 포격: 떨어질 자리에 조준 표시가 조여 든다
          const rr = 18 * (1 - k) + 8;
          if (this.motifSpot(ctx, a.tx, a.ty, (a.p?.boom ?? 40) * this.areaNow, k)) {
            // 그림체 무늬: 터질 범위 그대로
          } else if (LOOK.toon) {
            // 셀: 떨어질 자리 바닥 표시 (칠 · 두 톤 테가 세 칸으로 짙어짐) + 조여 드는 갈매기 넷 (무기 색)
            const col = this.tone(a.src, CATEGORY_COLOR.turret);
            const st = stepA(k, 3);
            decal(ctx, () => {
              ctx.beginPath();
              ctx.arc(a.tx, a.ty, rr, 0, TAU);
            }, col, { fill: 0.06 + 0.1 * st, rim: 0.5 + 0.45 * st, w: 2 });
            for (let i = 0; i < 4; i++) {
              const g = (i / 4) * TAU;
              chevron(ctx, a.tx + Math.cos(g) * (rr + 6), a.ty + Math.sin(g) * (rr + 6), g + Math.PI, 6, col, 0.5 + 0.45 * st);
            }
          } else {
            ctx.strokeStyle = rgba(CATEGORY_COLOR.turret, 0.35 + 0.4 * k);
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            ctx.arc(a.tx, a.ty, rr, 0, TAU);
            ctx.moveTo(a.tx - rr - 4, a.ty);
            ctx.lineTo(a.tx - rr + 4, a.ty);
            ctx.moveTo(a.tx + rr - 4, a.ty);
            ctx.lineTo(a.tx + rr + 4, a.ty);
            ctx.stroke();
          }
        }
        const y = a.y - Math.sin(Math.PI * k) * (arty ? 130 : 60);
        if (a.emoji) this.icon(a.emoji, a.x, y, 18, false, a.t * 10);
        else {
          ctx.beginPath();
          ctx.arc(a.x, y, 5 * this.lvK, 0, TAU);
          ctx.fillStyle = '#20232f';
          ctx.fill();
          ctx.strokeStyle = '#ffb347';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
        break;
      }
      case 'faller': {
        const sky = SKY.get(a);
        if (sky) {
          this.skyFaller(a, sky, ctx);
          break;
        }
        const size = a.p?.size ?? 26;
        // 떨어질 자리에 그림자: 가까워질수록 짙고 커진다 (공중 갈래의 예고)
        {
          const near = clamp(1 - (a.ty - a.y) / 600, 0, 1);
          const rr = (a.r || 20) * (0.35 + 0.45 * near);
          ctx.beginPath();
          ctx.ellipse(a.tx, a.ty + 2, rr, rr * 0.42, 0, 0, TAU);
          ctx.fillStyle = rgba('#000000', 0.18 + 0.32 * near);
          ctx.fill();
          ctx.strokeStyle = rgba('#ff7a3c', 0.25 + 0.4 * near);
          ctx.lineWidth = 1;
          ctx.stroke();
        }
        this.icon(a.emoji ?? '☄️', a.x, a.y, size, false, size > 50 ? Math.sin(a.t * 6) * 0.2 : a.t * 4);
        break;
      }
      case 'walker':
        if (a.tag & TAG_ALLY) {
          // 합성으로 아군이 된 것: 초록 테
          ctx.beginPath();
          ctx.ellipse(a.x, a.y + 7, 11, 4, 0, 0, TAU);
          ctx.strokeStyle = rgba('#7dff9a', 0.85);
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
        if (this.ufx?.has(a.id)) this.drawWalker(a, this.ufx.get(a.id)!, ctx);
        else this.icon(a.emoji ?? '💂', a.x, a.y + Math.abs(Math.sin(a.t * 12)) * -4, this.uSize(a, a.p?.size ?? 20), a.dir > 0);
        break;
      case 'tether': {
        // 합성: 두 점을 잇는 줄 (줄기·사슬·철조망)
        const fade = Math.min(1, (a.ttl - a.t) / 0.15) * Math.min(1, a.t / 0.05 + 0.3);
        const col = this.tone(a.src, a.emoji ?? '#9fe8ff');
        if (LOOK.flat) {
          this.flatLine(a.x, a.y, a.tx, a.ty, Math.max(1.5, a.r * 1.1), col, fade * 0.9);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.lineCap = 'round';
        ctx.strokeStyle = rgba(col, 0.55 * fade);
        ctx.lineWidth = a.r * 2.2;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(a.tx, a.ty);
        ctx.stroke();
        ctx.strokeStyle = rgba('#ffffff', 0.8 * fade);
        ctx.lineWidth = Math.max(0.8, a.r * 0.5);
        ctx.stroke();
        ctx.lineCap = 'butt';
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'mark': {
        // 합성: 표식·조준 (점선 고리가 돈다)
        const fade = Math.min(1, (a.ttl - a.t) / 0.2);
        ctx.save();
        ctx.translate(a.x, a.y);
        ctx.rotate(this.time * 2);
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = rgba(a.emoji ?? '#ffffff', 0.8 * fade);
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(0, 0, a.r, 0, TAU);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
        break;
      }
      case 'stamp':
        if (this.ufx?.has(a.id)) this.drawStamp(a, this.ufx.get(a.id)!, ctx);
        else this.icon(a.emoji ?? '🦖', a.x, a.y + Math.abs(Math.sin(a.t * 14)) * -3, this.uSize(a, a.p?.size ? a.p.size + 8 : 30), a.dir > 0, a.vy < 0 ? 0 : 0);
        break;
      case 'saw':
        if (!this.fxOld) this.lnSawTrail(a);
        // 그림 맞추기: 제 탄 이모지가 없으면 무기 이모지 (회전톱 = 톱 그림이 돈다, 전엔 ⚙️ 마름모)
      {
        // 개선 sawmode: 큰 회전체는 크게, 안 돌아오는 것은 끝에 옅어진다
        const sz = this.sawOld ? 24 : SAW_SIZE[a.src ?? ''] ?? 24;
        const fade = this.sawOld || sawModeOf(a.src) === 'return' ? 1 : Math.min(1, Math.max(0, (a.ttl - a.t) / SAW_FX.fade));
        this.icon(a.p?.emoji ?? (this.artOld ? undefined : ARMS[a.src ?? '']?.emoji) ?? '⚙️', a.x, a.y, sz, false, a.t * 18, fade);
        break;
      }
      case 'trap': {
        if (!this.fxOld) {
          this.trapFx(a, ctx);
          break;
        }
        const col = a.p?.color ?? '#ff8a3c';
        if (a.t < TRAP_FLY_SEC) {
          // 자리에서 포물선으로 던져진다
          const f = a.t / TRAP_FLY_SEC;
          this.icon(a.emoji ?? '🪤', a.x, a.y - Math.sin(Math.PI * f) * 46, 16, false, a.t * 12);
          ctx.beginPath();
          ctx.ellipse(a.tx, a.ty + 3, 9 * f, 4 * f, 0, 0, TAU);
          ctx.fillStyle = rgba('#000000', 0.3 * f);
          ctx.fill();
          break;
        }
        // 깔린 함정: 바닥 자국 + 깜빡이는 "장전" 고리 + 밟히면 터지는 범위
        const pulse = 0.5 + 0.5 * Math.sin(this.time * 7 + a.id);
        ctx.beginPath();
        ctx.ellipse(a.x, a.y + 4, 13, 5, 0, 0, TAU);
        ctx.fillStyle = rgba('#000000', 0.35);
        ctx.fill();
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.arc(a.x, a.y, Math.min(a.r, 40), 0, TAU);
        ctx.strokeStyle = rgba(col, 0.18 + 0.12 * pulse);
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.arc(a.x, a.y, 11 + 2 * pulse, 0, TAU);
        ctx.strokeStyle = rgba(col, 0.55 + 0.35 * pulse);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        this.icon(a.emoji ?? '🪤', a.x, a.y, 19);
        break;
      }
      case 'open': {
        // 합성: 실린 것이 열리는 자리. 나르는 갈래 색 고리가 조여 들고, 실린 갈래 색 고리가 퍼진다
        const f = 1 - k;
        const outer = a.p?.color ?? '#ffffff';
        const inner = a.emoji ?? '#ffffff';
        ctx.lineWidth = 3;
        ctx.strokeStyle = rgba(outer, 0.9 * f);
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (1.8 - 1.2 * k), 0, TAU);
        ctx.stroke();
        ctx.strokeStyle = rgba(inner, f);
        ctx.lineWidth = 3.5;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (0.2 + 1.2 * Math.sqrt(k)), 0, TAU);
        ctx.stroke();
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.8 * f;
        if (!this.feelFlat) ctx.drawImage(this.glow.get(inner), a.x - a.r * 1.4, a.y - a.r * 1.4, a.r * 2.8, a.r * 2.8);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'post': {
        // 실린 총: 잠깐 떠서 쏘는 작은 총구
        const fade = Math.min(1, (a.ttl - a.t) / 0.3) * Math.min(1, a.t / 0.15);
        ctx.beginPath();
        ctx.ellipse(a.x, a.y + 9, 10, 3.5, 0, 0, TAU);
        ctx.fillStyle = rgba('#000000', 0.35 * fade);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(a.x, a.y, 11, 0, TAU);
        ctx.strokeStyle = rgba(CATEGORY_COLOR.gun, 0.7 * fade);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        this.icon(a.emoji ?? '🔫', a.x, a.y, 16, false, 0, fade);
        break;
      }
      case 'cast': {
        // 마법진: 돌면서 커지는 이중 고리 + 눈금 + 가운데 마법 그림, 다 차면 발동 (실려서 열린 것은 작고 빠르게)
        const f = clamp(a.t / a.ttl, 0, 1);
        const spec = ARMS[a.src];
        const R = (26 + 30 * Math.sqrt(f)) * (a.ttl < CAST_SEC ? 0.55 : 1);
        const rot = this.time * 2.2;
        ctx.save();
        ctx.translate(a.x, a.y);
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.35 + 0.5 * f;
        if (!this.feelFlat) ctx.drawImage(this.glow.get('#c77dff'), -R * 1.3, -R * 1.3, R * 2.6, R * 2.6);
        ctx.globalAlpha = 1;
        ctx.strokeStyle = rgba('#e0b8ff', 0.5 + 0.5 * f);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(0, 0, R, rot, rot + TAU * f);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(0, 0, R * 0.72, -rot, -rot + TAU);
        ctx.stroke();
        for (let i = 0; i < 12; i++) {
          const g = rot + (i / 12) * TAU;
          ctx.beginPath();
          ctx.moveTo(Math.cos(g) * R * 0.78, Math.sin(g) * R * 0.78);
          ctx.lineTo(Math.cos(g) * R * 0.94, Math.sin(g) * R * 0.94);
          ctx.stroke();
        }
        // 삼각형 두 개 (별 모양)
        for (const off of [0, Math.PI]) {
          ctx.beginPath();
          for (let i = 0; i <= 3; i++) {
            const g = -rot * 0.5 + off + (i / 3) * TAU;
            const px = Math.cos(g) * R * 0.66;
            const py = Math.sin(g) * R * 0.66;
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.stroke();
        }
        ctx.globalCompositeOperation = 'source-over';
        ctx.restore();
        if (spec) this.icon(spec.emoji, a.x, a.y, (18 + 10 * f) * (a.ttl < CAST_SEC ? 0.6 : 1));
        break;
      }
      case 'ray': {
        // 다듬기 2차: 충전 광선 · 번개 방전 · 줄기 끝 불똥
        if (!this.fxOld && this.lnRay(a)) break;
        if (!a.target) break;
        const col = this.tone(a.src, a.emoji ?? '#ff3cc8');
        const ramp = Math.max(1, a.m);
        const fade = Math.min(1, 0.55 + 0.15 * ramp);
        ctx.globalCompositeOperation = 'lighter';
        ctx.lineCap = 'round';
        if (a.dir === -1) {
          // 번개 줄기: 들쭉날쭉, 매 프레임 바뀐다
          ctx.strokeStyle = rgba(col, 0.85 * fade);
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          const segs = 7;
          for (let i = 1; i < segs; i++) {
            const k2 = i / segs;
            const j = (Math.sin(this.time * 90 + i * 7.3 + a.id) * 0.5) * 12;
            ctx.lineTo(a.x + (a.tx - a.x) * k2 + j, a.y + (a.ty - a.y) * k2 - j * 0.5);
          }
          ctx.lineTo(a.tx, a.ty);
          ctx.stroke();
        } else {
          // 빛줄기: 굵은 빛 + 하얀 심, 살짝 떨린다
          const wob = (1 + 0.15 * Math.sin(this.time * 50 + a.id)) * (0.7 + 0.35 * ramp);
          // 그림체로 구운 광선 (fx/fxArt.ts, 꼬리표 fxart)
          const bm = fxImg('beam', this.theme?.art?.styles?.get(a.src ?? ''));
          if (bm) {
            fxBeam(ctx, bm, a.x, a.y, a.tx, a.ty, Math.max(6, a.r * 2.6 * wob), fade, this.time * 3);
            ctx.lineCap = 'butt';
            ctx.globalCompositeOperation = 'source-over';
            break;
          }
          if (LOOK.flat) {
            this.flatLine(a.x, a.y, a.tx, a.ty, Math.max(2, a.r * 1.6 * wob), col, fade);
            ctx.lineCap = 'butt';
            ctx.globalCompositeOperation = 'source-over';
            break;
          }
          ctx.strokeStyle = rgba(col, 0.45 * fade);
          ctx.lineWidth = a.r * 3 * wob;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(a.tx, a.ty);
          ctx.stroke();
          ctx.strokeStyle = rgba('#ffffff', 0.9 * fade);
          ctx.lineWidth = Math.max(1, a.r * 0.7);
          ctx.stroke();
          ctx.globalAlpha = 0.7 * fade;
          ctx.drawImage(this.glow.get(col), a.tx - 12, a.ty - 12, 24, 24);
          ctx.globalAlpha = 1;
        }
        ctx.lineCap = 'butt';
        ctx.globalCompositeOperation = 'source-over';
        if (ramp >= 2) {
          ctx.font = `900 9px ${FONT}`;
          ctx.textAlign = 'center';
          ctx.fillStyle = rgba('#ffffff', 0.85);
          ctx.fillText(`×${ramp.toFixed(1)}`, a.tx, a.ty - 14);
        }
        break;
      }
      case 'tossed': {
        // 통통: 처음 던질 땐 높게, 튕길 땐 낮게
        const y = a.y - Math.sin(Math.PI * k) * (a.dir === 0 ? 26 : 58);
        this.icon(a.emoji ?? '🪨', a.x, y, a.dir === 0 ? 16 : 18, false, a.t * 14);
        break;
      }
      case 'swarm': {
        // 다듬기 2차: 막 나온 떼는 한 마리씩 날아가다 적 위에서 구름이 된다
        const form = this.fxOld ? 1 : this.lnFlock(a);
        if (form <= 0) break;
        // 구름: 옅은 그늘 + 작은 것들이 제멋대로 맴돈다
        const fade = Math.min(1, (a.ttl - a.t) / 0.4) * Math.min(1, a.t / 0.2) * form;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r, 0, TAU);
        ctx.fillStyle = rgba('#000000', 0.16 * fade);
        ctx.fill();
        const size = a.p?.size ?? 10;
        if (!this.crawlOld && SWARM_CRAWL.has(a.src ?? '')) {
          // 개선 crawl: 바닥에 흩어진 채 (자리 고정), 가는 쪽으로 머리, 적 위에선 제자리에서 떤다. 피라냐는 물결
          const sp = Math.hypot(a.vx, a.vy);
          const fish = a.src === 'arm_sw_piranha';
          for (let i = 0; i < a.n; i++) {
            const g = i * 2.399;
            const rad = a.r * (0.25 + 0.7 * ((i * 0.618) % 1));
            const jx = fish ? Math.sin(this.time * 5 + i) * 3 : Math.sin(this.time * 23 + i * 3.1) * 1.2;
            const jy = fish ? Math.cos(this.time * 4 + i * 1.3) * 2 : Math.cos(this.time * 19 + i * 2.3) * 1.2;
            const right = sp > 5 ? a.vx > 0 : (i * 0.37) % 1 > 0.5;
            const tilt = sp > 5 ? clamp(Math.atan2(a.vy, Math.abs(a.vx) + 1), -0.6, 0.6) : Math.sin(this.time * 3 + i) * 0.25;
            this.icon(a.emoji ?? '🐜', a.x + Math.cos(g) * rad + jx, a.y + Math.sin(g) * rad * 0.7 + jy, size, right, right ? tilt : -tilt, fade);
          }
          break;
        }
        for (let i = 0; i < a.n; i++) {
          const g = i * 2.399 + this.time * (1.6 + (i % 3) * 0.5) * (i % 2 ? 1 : -1);
          const rad = a.r * (0.3 + 0.7 * ((i * 0.618) % 1)) * (0.85 + 0.15 * Math.sin(this.time * 4 + i));
          this.icon(a.emoji ?? '🦟', a.x + Math.cos(g) * rad, a.y + Math.sin(g) * rad * 0.8, size, Math.cos(g) > 0, 0, fade);
        }
        break;
      }
      case 'soul': {
        // 혼: 정령 색 작은 불꽃이 꼬리를 끌며 날아간다
        const col = a.emoji ?? '#b4a0ff';
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.9;
        ctx.drawImage(this.glow.get(col), a.x - 9 * this.lvK, a.y - 9 * this.lvK, 18 * this.lvK, 18 * this.lvK);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        ctx.beginPath();
        ctx.arc(a.x, a.y, 2.2 * this.lvK, 0, TAU);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        break;
      }
      case 'vortex': {
        if (!this.fxOld) {
          this.vortexFx(a, ctx);
          break;
        }
        ctx.strokeStyle = rgba('#b54dff', 0.5);
        ctx.lineWidth = 2;
        for (let i = 0; i < 3; i++) {
          ctx.beginPath();
          ctx.arc(a.x, a.y, a.r * (0.3 + 0.25 * i) * (1 - k * 0.5), this.time * 8 + i, this.time * 8 + i + Math.PI * 1.3);
          ctx.stroke();
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.6;
        ctx.drawImage(this.glow.get('#5a3c8a'), a.x - 24, a.y - 24, 48, 48);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'bubble':
        for (const e of a.grabbed ?? []) {
          if (e.dead) continue;
          ctx.beginPath();
          ctx.arc(e.x, e.y, e.radius + 6, 0, TAU);
          ctx.fillStyle = 'rgba(160, 220, 255, 0.18)';
          ctx.fill();
          ctx.strokeStyle = 'rgba(200, 240, 255, 0.8)';
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }
        break;
      case 'drone': {
        const full = clamp(a.left / (a.tag & TAG_MINI ? SOUL_BURST / 2 : SOUL_BURST), 0, 1);
        if (full > 0 && !this.feelFlat) {
          ctx.globalCompositeOperation = 'lighter';
          ctx.globalAlpha = 0.25 + 0.5 * full + 0.15 * Math.sin(this.time * (6 + 10 * full));
          const gr = 16 + 22 * full;
          ctx.drawImage(this.glow.get(a.p?.color ?? '#b4a0ff'), a.x - gr, a.y - gr, gr * 2, gr * 2);
          ctx.globalAlpha = 1;
          ctx.globalCompositeOperation = 'source-over';
        }
        if (this.ufx?.has(a.id)) this.drawDrone(a, this.ufx.get(a.id)!, full, ctx);
        else this.icon(a.p?.emoji ?? '🚁', a.x, a.y, 20 * (1 + 0.7 * full), Math.cos(this.time * 2 + a.n) > 0);
        break;
      }
      case 'storm':
        if (a.n === 1) {
          this.strikeMark(a, ctx);
          break;
        }
        this.icon('⛈️', a.x + Math.sin(this.time * 2) * 80, 36, 54);
        break;
      case 'sweep': {
        const wide = a.r >= 50;
        if (this.ufx?.has(a.id)) this.drawSweep(a, wide, ctx);
        else if (wide) {
          for (let x = 16; x < FW; x += 34) this.icon(a.emoji ?? '🌊', x, a.y + Math.sin(this.time * 8 + x) * 4, 34);
        } else this.icon(a.emoji ?? '🎳', a.x, a.y, a.p?.size ?? 34, false, a.t * 10);
        break;
      }
      case 'ring': {
        // 다듬은 음파 · 지진 · 장판 탄 · 충격 · 칼선 (a.n = RING.*)
        if (a.n) {
          this.areaRing(a, ctx);
          break;
        }
        const f = 1 - k;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (0.7 + 0.3 * k), 0, TAU);
        ctx.strokeStyle = rgba(a.emoji ?? '#ffffff', 0.7 * f);
        ctx.lineWidth = 2 * this.lvK;
        ctx.stroke();
        break;
      }
    }
  }

  /** 무기별 연출 전 (꼬리표 artfx) */
  private wheelOld = false;
  /** 공격 모양을 무기 그림과 나누기 전 (꼬리표 atklook, data/atk-look.ts) */
  private atkOld = false;
  /** 개선 arrowfx 전: 그림체 공통 탄이 화살 · 로켓 · 구슬까지 덮음 */
  private arrowOld = false;
  /** 개선 sawmode 전 (회전체 모두 같은 크기 · 끝에 안 옅어짐) */
  private sawOld = false;
  /** 개선 crawl 전 (기는 떼도 빙빙) */
  private crawlOld = false;
  /** 개선 unitend 전 (소환수가 끝에 뿅 사라짐) */
  private unitEndOld = false;
  /** 개선 roll 전 (그림체 판 좁은 쓸기 공이 세운 채 미끄러짐) · 지금 그리는 그림은 세운 그림이어도 돌린다 */
  private rollOld = false;
  private spinSprite = false;
  /** 운명의 수레바퀴: 그림 바퀴가 WHEEL.spin 초 동안 돌다 멈춤 (그림 없으면 색 칸 바퀴), 멈추면 나온 그림 셋 */
  private wheel(a: Actor, ctx: CanvasRenderingContext2D): void {
    const s = WHEEL.size;
    const rot = wheelAngle(a.t, a.id * 0.7);
    const stop = a.t >= WHEEL.spin;
    const pop = stop ? Math.max(0, 1 - (a.t - WHEEL.spin) / 0.25) : 0;
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.35 + 0.35 * pop;
    ctx.drawImage(this.glow.get(COLORS.gold), a.x - s, a.y - s, s * 2, s * 2);
    ctx.restore();
    const sc = 1 + 0.12 * pop;
    if (this.themed('🎰')) {
      ctx.save();
      ctx.translate(a.x, a.y);
      ctx.rotate(rot);
      ctx.scale(sc, sc);
      this.icon('🎰', 0, 0, s);
      ctx.restore();
    } else drawWheelPlain(ctx, a.x, a.y, s * sc, rot);
    drawWheelPin(ctx, a.x, a.y, s * sc, stop ? 0 : Math.sin(a.t * 40) * 2);
    if (a.reels) {
      const big = a.reels[0] === a.reels[1] && a.reels[1] === a.reels[2];
      for (let i = 0; i < 3; i++) this.icon(a.reels[i], a.x + (i - 1) * 34, a.y + s / 2 + 22, big ? 32 : 26, false, 0, Math.min(1, (a.t - WHEEL.spin) / 0.15 + 0.2));
    }
  }

  private bullet(a: Actor, ctx: CanvasRenderingContext2D): void {
    const p = a.p ?? {};
    const col = this.tone(a.src, p.color ?? '#ffe08a');
    const sp = Math.hypot(a.vx, a.vy) || 1;
    const ux = a.vx / sp;
    const uy = a.vy / sp;
    // 그림 맞추기: 총이 제 그림 이모지를 탄으로 쏘면 (파쇄 기관총 🍿) 총 그림이 돌며 날아갔다 → 예광탄
    const selfShot = !this.artOld && p.tracer === 'emoji' && ARMS[a.src ?? '']?.cat === 'gun' && (a.emoji ?? p.emoji) === ARMS[a.src ?? '']?.emoji;
    // 그림체로 구운 탄 (fx/fxArt.ts, 꼬리표 fxart): 보통 탄 (line · 예광탄) 만 그 무기 그림체 탄 그림을 날아가는 쪽으로.
    // 화살 · 로켓 · 구슬 · 불꽃 · 이모지는 제 모양 그대로 (12-07 점검: 궁수 · 석궁 · 로켓 · 블랙홀 건이 다 같은 탄으로 보였다)
    if (this.arrowOld ? p.tracer !== 'flame' && (selfShot || p.tracer !== 'emoji') : selfShot || !p.tracer || p.tracer === 'line') {
      const shot = fxImg('shot', this.theme?.art?.styles?.get(a.src ?? ''));
      if (shot) {
        const big = (p.dmg ?? 1) >= 3 || (this.arrowOld && p.tracer === 'rocket');
        fxPut(ctx, shot, a.x - ux * 4, a.y - uy * 4, (big ? 20 : 16) * this.lvK, Math.atan2(uy, ux));
        return;
      }
    }
    switch (selfShot ? undefined : p.tracer) {
      case 'flame': {
        const f = clamp(a.t / a.ttl, 0, 1);
        const s = (8 + f * 18) * this.lvK;
        if (LOOK.toon) {
          // 셀 불꽃: 노랑 → 주황 → 연기 세 칸으로 바뀌는 테 낀 덩이
          celDisc(ctx, a.x, a.y, s * 0.28, f < 0.35 ? '#ffd36b' : f < 0.7 ? '#ff7a3c' : '#6a6f80', f < 0.7 ? 1 : 0.6, f < 0.35);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.6 * (1 - f);
        ctx.drawImage(this.glow.get(f < 0.4 ? '#ffd36b' : '#ff7a3c'), a.x - s / 2, a.y - s / 2, s, s);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'ball': {
        const r = (p.size ?? 3) * this.lvK;
        if (LOOK.toon) {
          // 셀 구슬: 그늘 · 제 색 · 밝은 점 + 남색 테, 뒤로 짧은 계단 꼬리 둘
          const t = tones(col);
          plain(() => {
            for (let j = 2; j >= 1; j--) {
              ctx.beginPath();
              ctx.arc(a.x - ux * r * 1.6 * j, a.y - uy * r * 1.6 * j, r * (1 - j * 0.3), 0, TAU);
              ctx.fillStyle = rgba(t.mid, j === 1 ? 0.6 : 0.3);
              ctx.fill();
            }
          });
          celDisc(ctx, a.x, a.y, r + 0.6, col);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.drawImage(this.glow.get(col), a.x - r * 3, a.y - r * 3, r * 6, r * 6);
        ctx.globalCompositeOperation = 'source-over';
        ctx.beginPath();
        ctx.arc(a.x, a.y, r, 0, TAU);
        ctx.fillStyle = col;
        ctx.fill();
        break;
      }
      case 'rocket': {
        ctx.save();
        ctx.translate(a.x, a.y);
        ctx.rotate(Math.atan2(a.vy, a.vx));
        ctx.scale(this.lvK, this.lvK);
        if (LOOK.flat) {
          // 네온 빼기: 몸은 그 무기 색, 어두운 테두리, 머리는 밝게
          ctx.fillStyle = shade(col, 0.35);
          ctx.fillRect(-6, -2.8, 12, 5.6);
          ctx.fillStyle = col;
          ctx.fillRect(-5, -1.8, 9, 3.6);
          ctx.fillStyle = '#f4f1e8';
          ctx.fillRect(3, -1.8, 2.5, 3.6);
        } else {
          ctx.fillStyle = '#c8d0e8';
          ctx.fillRect(-5, -1.8, 9, 3.6);
          ctx.fillStyle = '#ff3c6e';
          ctx.fillRect(3, -1.8, 2.5, 3.6);
        }
        ctx.restore();
        if (LOOK.toon) {
          // 셀: 꽁무니 불꽃 = 작은 별 (빛 번짐 없이)
          flashStar(ctx, a.x - ux * 8, a.y - uy * 8, 4.2 * this.lvK, '#ffb347', 1, Math.atan2(uy, ux), 3);
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.7;
        ctx.drawImage(this.glow.get(col), a.x - ux * 8 - 6, a.y - uy * 8 - 6, 12, 12);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case 'arrow': {
        // 크기 (p.size, 기본 4) 만큼 키움: 천사 큰 빛 화살 (개선 angel) 은 빛 번짐 + 긴 빛 꼬리
        const k = Math.max(1, (p.size ?? 4) / 4) * this.lvK;
        if (k > 1.6) {
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          ctx.lineCap = 'round';
          ctx.strokeStyle = rgba(col, 0.35);
          ctx.lineWidth = 5 * k;
          ctx.beginPath();
          ctx.moveTo(a.x - ux * 26 * k, a.y - uy * 26 * k);
          ctx.lineTo(a.x, a.y);
          ctx.stroke();
          ctx.restore();
        }
        ctx.strokeStyle = col;
        ctx.lineWidth = 1.5 * k;
        ctx.beginPath();
        ctx.moveTo(a.x - ux * 12 * k, a.y - uy * 12 * k);
        ctx.lineTo(a.x, a.y);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(a.x - ux * 4 * k - uy * 3 * k, a.y - uy * 4 * k + ux * 3 * k);
        ctx.lineTo(a.x - ux * 4 * k + uy * 3 * k, a.y - uy * 4 * k - ux * 3 * k);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        break;
      }
      case 'emoji':
        this.icon(a.emoji ?? p.emoji ?? '✴️', a.x, a.y, p.size ?? 12, false, a.t * 20);
        break;
      default: {
        // 예광탄: 진행 방향으로 짧은 빛줄기
        const len = Math.min(16, sp * 0.02);
        if (LOOK.toon) {
          // 셀 탄: 남색 테 · 제 색 몸 · 앞 끝 밝은 칸 (한 칸 하이라이트), 꼬리는 짧은 계단 획
          const wd = ((p.dmg ?? 1) >= 3 ? 3.4 : 2.6) * this.lvK;
          const t = tones(col);
          plain(() => {
            ctx.lineCap = 'round';
            ctx.beginPath();
            ctx.moveTo(a.x - ux * len * 1.6, a.y - uy * len * 1.6);
            ctx.lineTo(a.x - ux * len, a.y - uy * len);
            ctx.strokeStyle = rgba(t.mid, 0.45);
            ctx.lineWidth = wd * 0.6;
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(a.x - ux * len, a.y - uy * len);
            ctx.lineTo(a.x, a.y);
            ctx.strokeStyle = INK;
            ctx.lineWidth = wd + 2.6;
            ctx.stroke();
            ctx.strokeStyle = t.mid;
            ctx.lineWidth = wd;
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(a.x - ux * len * 0.35, a.y - uy * len * 0.35);
            ctx.lineTo(a.x, a.y);
            ctx.strokeStyle = t.hi;
            ctx.lineWidth = wd * 0.5;
            ctx.stroke();
            ctx.lineCap = 'butt';
          });
          break;
        }
        if (LOOK.flat) {
          // 네온 빼기: 그 무기 색 탄 + 어두운 테두리 (작은 무기도 보이게 조금 굵게)
          const wd = ((p.dmg ?? 1) >= 3 ? 3.2 : 2.4) * this.lvK;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(a.x - ux * len, a.y - uy * len);
          ctx.lineTo(a.x, a.y);
          ctx.strokeStyle = shade(col, 0.35);
          ctx.lineWidth = wd + 2;
          ctx.stroke();
          ctx.strokeStyle = col;
          ctx.lineWidth = wd;
          ctx.stroke();
          ctx.lineCap = 'butt';
          break;
        }
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = rgba(col, 0.9);
        ctx.lineWidth = ((p.dmg ?? 1) >= 3 ? 2.2 : 1.4) * this.lvK;
        ctx.beginPath();
        ctx.moveTo(a.x - ux * len, a.y - uy * len);
        ctx.lineTo(a.x, a.y);
        ctx.stroke();
        ctx.globalCompositeOperation = 'source-over';
      }
    }
  }

  /** HUD: 피버 테두리, 큰 글씨, 버프 시간, 핵 섬광 */
  /** 합성 문 샘플 (fuseRules.ts): 칸·표 진행 한 줄, 호흡은 가장 많이 찬 짝 둘을 무기 자리 사이 호로 */
  private drawGate(w: World): void {
    const c = w.chaos;
    if (!c) return;
    const ctx = this.ctx;
    const rule = c.fuseRule;
    if (rule === 'now') return;
    ctx.save();
    if (rule === 'breath') {
      const top = c.breathTop(2);
      top.forEach((t, i) => {
        const ma = c.mountOf(c.rootOf(t.a));
        const mb = c.mountOf(t.b);
        if (!ma || !mb) return;
        // 자리가 가까워도 보이게 높이 띄운다
        const lift = 44 + i * 18 + Math.abs(ma.x - mb.x) * 0.15;
        const cx = (ma.x + mb.x) / 2;
        const cy = Math.min(ma.y, mb.y) - lift;
        const pt = (u: number) => [(1 - u) * (1 - u) * ma.x + 2 * (1 - u) * u * cx + u * u * mb.x, (1 - u) * (1 - u) * ma.y + 2 * (1 - u) * u * cy + u * u * mb.y];
        const col = CATEGORY_COLOR[ARMS[t.b].cat];
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(ma.x, ma.y);
        ctx.quadraticCurveTo(cx, cy, mb.x, mb.y);
        ctx.strokeStyle = 'rgba(255,255,255,0.22)';
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.beginPath();
        for (let k = 0; k <= 24; k++) {
          const u = (k / 24) * t.fill;
          const [x, y] = pt(u);
          if (k === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = t.fill >= 1 ? '#ffffff' : rgba(col, 0.9);
        ctx.lineWidth = t.fill >= 1 ? 4 : 3;
        ctx.stroke();
        const [lx, ly] = pt(0.5);
        ctx.font = `800 10px ${FONT}, ${EMOJI_FONT}`;
        ctx.textAlign = 'center';
        ctx.lineWidth = 3;
        ctx.strokeStyle = 'rgba(0,0,0,0.7)';
        const label = `${ARMS[c.rootOf(t.a)].emoji}${ARMS[t.b].emoji} 호흡 ${Math.round(t.fill * 100)}%`;
        ctx.strokeText(label, lx, ly - 5);
        ctx.fillStyle = t.fill >= 1 ? '#ffffff' : COLORS.text;
        ctx.fillText(label, lx, ly - 5);
      });
      ctx.restore();
      return;
    }
    const g = c.gateInfo();
    if (!g) {
      ctx.restore();
      return;
    }
    const word = rule === 'bowl' ? '표' : '칸';
    const text = `${g.unit} ${g.have}${g.next !== null ? `/${g.next}` : ''} · ${word} ${g.free}`;
    ctx.font = `800 10px ${FONT}`;
    const wBox = ctx.measureText(text).width + 12;
    const x = FW - 6 - wBox;
    // 방어선 바로 위 오른쪽 (아래쪽 배속 버튼과 안 겹치게)
    const y = LINE_Y - 22;
    ctx.fillStyle = g.free > 0 ? 'rgba(125, 255, 176, 0.18)' : 'rgba(10, 12, 20, 0.7)';
    ctx.fillRect(x, y, wBox, 15);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = g.free > 0 ? '#7dffb0' : COLORS.dim;
    ctx.fillText(text, x + 6, y + 8);
    ctx.restore();
  }

  drawHud(w: World): void {
    this.drawGate(w);
    const c = w.chaos;
    if (!c) return;
    const ctx = this.ctx;
    if (c.fever > 0) {
      const hue = (this.time * 240) % 360;
      ctx.strokeStyle = `hsla(${hue}, 100%, 60%, 0.85)`;
      ctx.lineWidth = 6;
      ctx.strokeRect(3, 3, FW - 6, FH - 6);
      ctx.fillStyle = `hsla(${(hue + 180) % 360}, 100%, 60%, 0.06)`;
      ctx.fillRect(0, 0, FW, FH);
      ctx.font = `900 16px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.fillStyle = `hsl(${hue}, 100%, 70%)`;
      ctx.fillText(`FEVER ${c.fever.toFixed(1)}`, FW / 2, 100);
    }
    // 버프 남은 시간
    let by = 118;
    const bar = (label: string, left: number, max: number, color: string) => {
      ctx.font = `800 10px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.fillStyle = color;
      ctx.fillText(label, FW / 2, by);
      ctx.fillStyle = rgba(color, 0.2);
      ctx.fillRect(FW / 2 - 40, by + 3, 80, 3);
      ctx.fillStyle = color;
      ctx.fillRect(FW / 2 - 40, by + 3, 80 * clamp(left / max, 0, 1), 3);
      by += 18;
    };
    if (c.frenzy > 0) bar('FRENZY 피해 ×3', c.frenzy, BALANCE.chaos.frenzySec, COLORS.gold);
    if (c.clickFrenzy > 0) bar('CLICK FRENZY 게이지 무한', c.clickFrenzy, BALANCE.chaos.clickFrenzySec, COLORS.charge);
    // 가진 무기: 오른쪽 위부터 줄바꿈하며 아이콘 + 레벨 + 쿨다운 (강화는 그 아래 작게)
    const perRow = 9;
    let k = 0;
    const onMount = this.cdLook !== 'top' && this.cdLook !== 'dim';
    const mounted = onMount ? new Set(c.allMounts().map((x) => x.id)) : null;
    const weapons = c.owned().filter((id) => ARMS[id].cat !== 'passive' && !(c.fusion.mode === 4 && c.fusion.isKid(id)) && !mounted?.has(id));
    // dim: 칩을 작게 (지름 14 → 간격 15), 늘 반쯤 흐리게, 그 자리에 적이 있으면 더 흐리게
    const dim = this.cdLook === 'dim';
    const step = dim ? 15 : 20;
    if (dim) {
      const rows = Math.ceil(weapons.length / perRow);
      const x0 = FW - 16 - Math.min(weapons.length, perRow) * step;
      const crowd = w.enemies.some((e) => e.x > x0 && e.y < 64 + rows * 17 + 12);
      ctx.save();
      ctx.globalAlpha = crowd ? 0.28 : 0.6;
    }
    for (const id of weapons) {
      const info = ARMS[id];
      const ix = FW - 16 - (k % perRow) * step;
      const iy = 64 + Math.floor(k / perRow) * (dim ? 17 : 22);
      if (dim) {
        ctx.save();
        ctx.translate(ix, iy);
        ctx.scale(0.72, 0.72);
        ctx.translate(-ix, -iy);
      }
      const L = w.augments.stacks(id);
      const cd = c.cooldowns.get(id) ?? 0;
      const ready = 1 - clamp(cd / Math.max(0.01, c.cooldownOf(id)), 0, 1);
      const col = this.srcCol(id, CATEGORY_COLOR[info.cat]);
      if (LOOK.toon) {
        // 셀 무기 칩: 어두운 원판 · 남색 테 · 셀 색 쿨다운 띠 (빛 없이, 무기 색은 그대로 갈린다)
        // 그림체 판 다듬기 (plinth): 받침처럼 무기 색 없이 (돌빛 테 · 뼈빛 쿨다운 띠), 칩 그림도 무기 그림
        const neutral = !!this.theme?.art?.plinth;
        const tc = neutral ? '#d9ceb4' : toonColor(col);
        ctx.beginPath();
        ctx.arc(ix, iy, 9.5, 0, TAU);
        ctx.fillStyle = rgba(INK, 0.85);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(ix, iy, 8, 0, TAU);
        ctx.strokeStyle = neutral ? '#4a443d' : rgba(shade(tc, 0.45), 0.9);
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(ix, iy, 8, -Math.PI / 2, -Math.PI / 2 + TAU * ready);
        ctx.strokeStyle = tc;
        ctx.lineWidth = 2;
        ctx.stroke();
      } else {
      if (this.srcColors) {
        ctx.beginPath();
        ctx.arc(ix, iy, 8.5, 0, TAU);
        ctx.fillStyle = rgba(col, 0.22);
        ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(ix, iy, 8.5, -Math.PI / 2, -Math.PI / 2 + TAU * ready);
      ctx.strokeStyle = rgba(col, 0.75);
      ctx.lineWidth = 1.5;
      ctx.stroke();
      }
      if (this.theme?.art?.plinth) {
        this.curSrc = id;
        this.themeMount = true;
        this.icon(info.emoji, ix, iy, 15 / this.theme.mount);
        this.themeMount = false;
        this.curSrc = null;
      } else this.icon(info.emoji, ix, iy, 12);
      ctx.font = `900 7px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.fillStyle = COLORS.text;
      ctx.fillText(String(L), ix + 7, iy + 9);
      // v4 합성: 안에 든 무기의 갈래 색 점 (깊이까지 전부)
      if (c.fusion.mode === 4 && c.fusion.has(id)) {
        const inside: string[] = [];
        const walk = (x: string) => {
          for (const kid of c.fusion.slotsOf(x).slice(1)) inside.push(kid);
        };
        walk(id);
        inside.slice(0, 5).forEach((kid, j) => {
          ctx.beginPath();
          ctx.arc(ix - 8 + j * 4, iy + 11, 1.7, 0, TAU);
          ctx.fillStyle = this.srcColors ? col : CATEGORY_COLOR[ARMS[kid].cat];
          ctx.fill();
        });
      }
      if (dim) ctx.restore();
      k++;
    }
    if (dim) ctx.restore();
    const passives = c.owned('passive');
    const py = weapons.length === 0 && onMount ? 64 : 64 + Math.ceil(Math.max(1, weapons.length) / perRow) * (dim ? 17 : 22);
    passives.forEach((id, i) => {
      const px = FW - 14 - (i % 12) * 15;
      const yy = py + Math.floor(i / 12) * 14;
      this.icon(ARMS[id].emoji, px, yy, 10);
      ctx.font = `900 6px ${FONT}`;
      ctx.fillStyle = COLORS.dim;
      ctx.fillText(String(w.augments.stacks(id)), px + 6, yy + 6);
    });
    // 손공격이 없으면 탭이 아무 일도 안 한다는 안내 (게이지 자리)
    if (c.tapRoot) this.drawTapBar(w);
    else if (c.owned('hand').length === 0 && w.phase === 'playing') {
      ctx.font = `800 10px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.fillStyle = COLORS.dim;
      ctx.fillText('손공격 없음 · 레벨 업에서 얻으면 탭으로 싸운다', FW / 2, this.hintY);
    } else if (!c.hasBomb && w.phase === 'playing') {
      ctx.font = `800 10px ${FONT}`;
      ctx.textAlign = 'center';
      ctx.fillStyle = COLORS.charge;
      ctx.fillText(`탭: ${c.owned('hand').map((id) => ARMS[id].name).join(' · ')}`, FW / 2, this.hintY);
    }

    for (let i = 0; i < this.banners.length; i++) {
      const b = this.banners[i];
      const pop = b.t < 0.15 ? 1 + (0.15 - b.t) * 4 : 1;
      const alpha = b.t > 1.2 ? 1 - (b.t - 1.2) / 0.4 : 1;
      ctx.save();
      ctx.globalAlpha = clamp(alpha, 0, 1);
      ctx.translate(FW / 2, 200 + i * 46);
      ctx.scale(pop, pop);
      ctx.font = `900 24px ${FONT}, ${EMOJI_FONT}`;
      ctx.textAlign = 'center';
      ctx.lineWidth = 5;
      ctx.strokeStyle = 'rgba(0, 0, 0, 0.7)';
      ctx.strokeText(b.text, 0, 0);
      ctx.fillStyle = b.color;
      ctx.fillText(b.text, 0, 0);
      if (b.sub) {
        ctx.font = `800 11px ${FONT}`;
        ctx.lineWidth = 3;
        ctx.strokeText(b.sub, 0, 17);
        ctx.fillStyle = COLORS.text;
        ctx.fillText(b.sub, 0, 17);
      }
      ctx.restore();
    }
    this.fzSlotDraw();
    if (this.flash > 0) {
      ctx.fillStyle = rgba('#ffffff', 0.85 * this.flash);
      ctx.fillRect(0, 0, FW, FH);
    }
  }

  // ─── 무기 다듬기 2차 (줄 · 날붙이 · 떼 · 주문, data/fx-lines.ts) ───────────────

  /** 전 모습(RunConfig.fxOld)인가 · 지금 그리는 판 (drawActors 맨 위에서) */
  private fxOld = false;
  /** 개선 ulook 끔 (고치기 전): 돌아볼 때 납작해졌다 펴짐 · 유닛 크기 그대로 */
  private ulookOld = false;
  /** 개선 ulook: 소환수 · 돌격 유닛 그림 크기 (data/unit-look.ts, 판정은 그대로) */
  private uSize(a: Actor, base: number): number {
    return this.ulookOld ? base : base * (UNIT_SIZE[a.src] ?? 1);
  }
  /** 번개 방전 간격 (판과 같게: data/fx-pace.ts) */
  private zapTick: number = ZAP.tick;
  private lnChaos: Chaos | null = null;
  /** 줄기 끝 · 번개 · 충전 불똥 (그림만) */
  private lnSparks: { x: number; y: number; vx: number; vy: number; t: number; life: number; col: string }[] = [];
  private lnSparkT = 0;
  /** 번개 방전마다 새 모양 (물체 id → 지난 cd · 꺾인 점) */
  private lnZap = new Map<number, { cd: number; pts: number[]; fork: number }>();

  private lnSpark(x: number, y: number, ang: number, spread: number, sp: number, col: string, life = 0.28): void {
    if (this.lnSparks.length >= 160) return;
    const g = ang + (Math.random() - 0.5) * spread;
    const v = sp * (0.5 + Math.random() * 0.7);
    this.lnSparks.push({ x, y, vx: Math.cos(g) * v, vy: Math.sin(g) * v, t: 0, life: life * (0.6 + Math.random() * 0.6), col });
  }

  /** 광선 물체 그리기 (새 모습). 그렸으면 true (아니면 예전 줄기 그림이 이어서 그린다) */
  private lnRay(a: Actor): boolean {
    const c = this.lnChaos;
    if (!c) return false;
    const ctx = this.ctx;
    const now = c.w.time;
    const col = this.tone(a.src, a.emoji ?? '#ff3cc8');
    const s = c.fxLines.charge.get(a.id);
    if (s && a.dir !== -1) {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.lineCap = 'round';
      const ca = Math.cos(s.ang);
      const sa = Math.sin(s.ang);
      if (s.ph === 1) {
        // 충전: 무기 끝에 빛이 모이고 (작은 빛이 빨려 든다), 쏠 줄이 점점 빨리 깜박인다
        const f = clamp((now - s.t0) / BEAM.charge, 0, 1);
        const g = 14 + 40 * f;
        ctx.globalAlpha = 0.45 + 0.55 * f;
        if (!this.feelFlat) ctx.drawImage(this.glow.get(col), a.x - g / 2, a.y - g / 2, g, g);
        ctx.globalAlpha = 1;
        for (let i = 0; i < 7; i++) {
          const ph = (this.time * 2.6 + i / 7) % 1;
          const rr = 40 * (1 - ph) * (1 - 0.4 * f) + 3;
          const ang = i * 0.898 + this.time * 3;
          ctx.fillStyle = rgba(i % 2 ? this.feelWhite(col) : col, 0.9 * ph);
          ctx.beginPath();
          ctx.arc(a.x + Math.cos(ang) * rr, a.y + Math.sin(ang) * rr, 1.3 + ph, 0, TAU);
          ctx.fill();
        }
        // 쏠 줄: 옅게 깔리고, 점점 빨리 깜박이며 진해진다
        const len = this.lnEdge(a.x, a.y, ca, sa);
        const on = Math.sin(this.time * (14 + 46 * f)) > -0.1;
        ctx.strokeStyle = rgba(col, on ? 0.35 + 0.5 * f : 0.12);
        ctx.lineWidth = on ? 1.2 + 1.2 * f : 1;
        ctx.setLineDash([8, 5]);
        ctx.lineDashOffset = -this.time * 60;
        ctx.beginPath();
        ctx.moveTo(a.x + ca * 8, a.y + sa * 8);
        ctx.lineTo(a.x + ca * len, a.y + sa * len);
        ctx.stroke();
        ctx.setLineDash([]);
        // 표적 위 조준 고리가 좁혀 든다
        if (a.target) {
          const rr = 18 - 9 * f;
          ctx.strokeStyle = rgba(col, 0.5 + 0.4 * f);
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(a.tx, a.ty, rr, 0, TAU);
          ctx.stroke();
        }
      } else if (s.ph === 2) {
        // 한 방: 굵게 번쩍이고 금방 가늘어진다. 화면 끝까지
        const f = clamp((now - s.t0) / BEAM.fire, 0, 1);
        const wd = a.r * (3.6 - 2.2 * f);
        // 그림체로 구운 광선 (fx/fxArt.ts, 꼬리표 fxart)
        const bm = fxImg('beam', this.theme?.art?.styles?.get(a.src ?? ''));
        if (bm) fxBeam(ctx, bm, a.x, a.y, s.ex, s.ey, Math.max(7, wd * 1.5), 1 - 0.5 * f, this.time * 3);
        // 체감 (V) D4: 네온 뺀 판은 흰 심 없이 flatLine
        else if (this.feelFlat) this.flatLine(a.x, a.y, s.ex, s.ey, wd, col, 1 - 0.5 * f);
        else {
          ctx.strokeStyle = rgba(col, 0.75 * (1 - 0.6 * f));
          ctx.lineWidth = wd;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(s.ex, s.ey);
          ctx.stroke();
          ctx.strokeStyle = rgba('#ffffff', 0.95 * (1 - 0.5 * f));
          ctx.lineWidth = Math.max(1.2, wd * 0.32);
          ctx.stroke();
        }
        const g = 46 * (1 - 0.5 * f);
        ctx.globalAlpha = 0.9 * (1 - f);
        if (!this.feelFlat) ctx.drawImage(this.glow.get(col), a.x - g / 2, a.y - g / 2, g, g);
        ctx.globalAlpha = 1;
        if (now - s.t0 < 0.03) for (let i = 0; i < 10; i++) {
          const k = Math.random();
          this.lnSpark(a.x + (s.ex - a.x) * k, a.y + (s.ey - a.y) * k, s.ang + (Math.random() < 0.5 ? 1.57 : -1.57), 0.9, 160, col);
        }
      } else {
        // 쏜 뒤 잔광: 지나간 줄이 잠깐 남아 사라진다
        const g = now - s.t0 - BEAM.fire;
        if (g >= 0 && g < BEAM.after && (s.ex !== a.x || s.ey !== a.y)) {
          const f = g / BEAM.after;
          const bm = fxImg('beam', this.theme?.art?.styles?.get(a.src ?? ''));
          if (bm) fxBeam(ctx, bm, a.x, a.y, s.ex, s.ey, Math.max(5, a.r * 2 * (1.4 - f)), 0.6 * (1 - f), this.time * 3);
          else {
          ctx.strokeStyle = rgba(col, 0.45 * (1 - f));
          ctx.lineWidth = a.r * (1.4 - f);
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(s.ex, s.ey);
          ctx.stroke();
          }
        }
      }
      ctx.restore();
      return true;
    }
    if (a.dir === -1) {
      // 번개: 늘 붙은 촉수 대신 방전할 때만 번쩍 (방전마다 새 모양), 그 사이엔 코일 끝에 빛이 다시 찬다
      if (!a.target) return true;
      const z = this.lnZap.get(a.id);
      if (!z || a.cd > z.cd + 0.05) {
        const pts: number[] = [];
        for (let i = 0; i < 6; i++) pts.push((Math.random() - 0.5) * 2);
        if (this.lnZap.size > 64) this.lnZap.clear();
        this.lnZap.set(a.id, { cd: a.cd, pts, fork: Math.floor(Math.random() * 3) + 2 });
        if (z) for (let i = 0; i < 3; i++) this.lnSpark(a.tx, a.ty, Math.random() * TAU, TAU, 120, this.feelFlat ? col : '#e8fbff', 0.22);
      } else z.cd = a.cd;
      const since = this.zapTick - a.cd;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const charge = clamp(since / this.zapTick, 0, 1);
      ctx.globalAlpha = 0.25 + 0.5 * charge;
      if (!this.feelFlat) ctx.drawImage(this.glow.get(col), a.x - 10, a.y - 10, 20, 20);
      ctx.globalAlpha = 1;
      if (since >= 0 && since < ZAP.show) {
        const zz = this.lnZap.get(a.id)!;
        const f = since / ZAP.show;
        const dx = a.tx - a.x;
        const dy = a.ty - a.y;
        const d = Math.hypot(dx, dy) || 1;
        const nx = -dy / d;
        const ny = dx / d;
        const amp = Math.min(16, d * 0.12);
        const pt = (i: number) => {
          const k = i / 7;
          const o = i === 0 || i === 7 ? 0 : zz.pts[i - 1] * amp * Math.sin(Math.PI * k);
          return [a.x + dx * k + nx * o, a.y + dy * k + ny * o];
        };
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        for (const [wd, cc, al] of this.feelFlat ? this.feelLayers(col, 2.2) : ([[5, col, 0.35], [2.2, col, 0.9], [1, '#ffffff', 1]] as const)) {
          ctx.strokeStyle = rgba(cc, al * (1 - f));
          ctx.lineWidth = wd;
          ctx.beginPath();
          for (let i = 0; i <= 7; i++) {
            const [x, y] = pt(i);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          // 곁가지 하나
          const [fx, fy] = pt(zz.fork);
          ctx.moveTo(fx, fy);
          ctx.lineTo(fx + nx * amp * 1.4 * zz.pts[zz.fork] + dx * 0.08, fy + ny * amp * 1.4 * zz.pts[zz.fork] + dy * 0.08);
          ctx.stroke();
        }
        ctx.globalAlpha = 0.9 * (1 - f);
        if (!this.feelFlat) ctx.drawImage(this.glow.get(col), a.tx - 14, a.ty - 14, 28, 28);
        ctx.globalAlpha = 1;
        // 오래 붙어 세진 배율 (예전처럼)
        if (a.m >= 2) {
          ctx.globalCompositeOperation = 'source-over';
          ctx.font = `900 9px ${FONT}`;
          ctx.textAlign = 'center';
          ctx.fillStyle = rgba('#ffffff', 0.85 * (1 - f));
          ctx.fillText(`×${a.m.toFixed(1)}`, a.tx, a.ty - 14);
        }
      }
      ctx.restore();
      return true;
    }
    // 빛줄기: 예전 그림 + 끝점 불똥 (쓸고 가는 끝점은 sim 이 옮긴다)
    if (a.target && Math.random() < 0.6) this.lnSpark(a.tx, a.ty, Math.atan2(a.y - a.ty, a.x - a.tx), 2.2, 110, col, 0.22);
    this.lvfixRay(a, col);
    return false;
  }

  /** 화면(0..폭, 0..방어선) 끝까지의 길이 */
  private lnEdge(x: number, y: number, ca: number, sa: number): number {
    let len = 900;
    if (ca > 1e-6) len = Math.min(len, (FW - x) / ca);
    else if (ca < -1e-6) len = Math.min(len, -x / ca);
    if (sa < -1e-6) len = Math.min(len, -y / sa);
    else if (sa > 1e-6) len = Math.min(len, (LINE_Y - y) / sa);
    return len;
  }

  /** 회전체: 지나온 길에 옅은 호, 돌아올 땐 진하게 */
  private lnSawTrail(a: Actor): void {
    const sv = this.lnChaos?.fxLines.saw.get(a.id);
    if (!sv) return;
    const ctx = this.ctx;
    const col = this.srcCol(a.src, CATEGORY_COLOR.spinner);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.lineCap = 'round';
    for (let i = 1; i <= 4; i++) {
      ctx.strokeStyle = rgba(col, (sv.back ? 0.32 : 0.2) * (1 - i / 5));
      ctx.lineWidth = 9 - i * 1.5;
      ctx.beginPath();
      ctx.moveTo(a.x - a.vx * 0.02 * (i - 1), a.y - a.vy * 0.02 * (i - 1));
      ctx.lineTo(a.x - a.vx * 0.02 * i, a.y - a.vy * 0.02 * i);
      ctx.stroke();
    }
    ctx.restore();
  }

  /** 떼가 날아가는 동안 한 마리씩. 돌려주는 값 = 구름을 얼마나 그릴지 (0..1) */
  private lnFlock(a: Actor): number {
    const c = this.lnChaos;
    const f = c?.fxLines.flock.get(a.id);
    if (!c || !f) return 1;
    const now = c.w.time;
    const form = f.formed < 0 ? 0 : clamp((now - f.formed) / SWARM.formFade, 0, 1);
    if (form >= 1) return 1;
    const ctx = this.ctx;
    const size = a.p?.size ?? 10;
    const age = now - f.t0;
    const col = this.srcCol(a.src, CATEGORY_COLOR.swarm);
    const crawl = !this.crawlOld && SWARM_CRAWL.has(a.src ?? '');
    f.m.forEach((m, i) => {
      if (age < m.d) return;
      const al = 1 - form;
      if (crawl) {
        // 개선 crawl: 기어가는 것은 꼬리 · 날갯짓 없이 가는 쪽으로 머리, 다리처럼 잘게 떤다
        const right = m.vx > 0;
        const tilt = clamp(Math.atan2(m.vy, Math.abs(m.vx) + 1), -0.7, 0.7);
        const j = a.src === 'arm_sw_piranha' ? Math.sin(this.time * 6 + i) * 3 : Math.sin(this.time * 25 + i * 2.1) * 0.8;
        this.icon(a.emoji ?? '🐜', m.x + j, m.y - j * 0.5, size, right, right ? tilt : -tilt, al);
        return;
      }
      if (!m.on) {
        // 나는 중: 날갯짓처럼 흔들리고 짧은 꼬리
        const sp = Math.hypot(m.vx, m.vy) || 1;
        ctx.strokeStyle = rgba(col, 0.35 * al);
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(m.x, m.y);
        ctx.lineTo(m.x - (m.vx / sp) * 9, m.y - (m.vy / sp) * 9);
        ctx.stroke();
      }
      const wob = m.on ? 3 : 1.5;
      const x = m.x + Math.sin(this.time * 9 + i * 1.7) * wob;
      const y = m.y + Math.cos(this.time * 11 + i * 2.3) * wob;
      // 나는 한 마리는 조금 크게 (몇 마리가 나갔는지 보이게)
      this.icon(a.emoji ?? '🦟', x, y, m.on ? size : size * 1.35, m.vx > 0, 0, al);
    });
    return form;
  }

  /** 불똥 · 주문 빛줄기 · 시간 정지 (적 · 물체 위) */
  private lnDraw(w: World): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    const dt = clamp(this.time - this.lnSparkT, 0, 0.1);
    this.lnSparkT = this.time;
    const now = w.time;
    ctx.save();
    // 시간 정지: 멈춘 동안 그 구역이 옅게 푸르고, 마법진 자리에 시계 고리 · 멈춘 적마다 남은 시간 고리
    for (const s of c.fxLines.spells) {
      if (s.spell !== 'stop' || s.until <= now) continue;
      const dur = Math.max(0.1, s.until - s.t);
      const rem = (s.until - now) / dur;
      const fin = clamp((now - s.t) / 0.25, 0, 1) * clamp((s.until - now) / 0.3, 0, 1);
      const g = ctx.createLinearGradient(0, s.top, 0, LINE_Y);
      g.addColorStop(0, rgba('#6fb8ff', 0));
      g.addColorStop(0.3, rgba('#6fb8ff', 0.06 * fin));
      g.addColorStop(1, rgba('#6fb8ff', 0.09 * fin));
      ctx.fillStyle = g;
      ctx.fillRect(0, s.top, FW, LINE_Y - s.top);
      ctx.lineWidth = 1.5;
      for (const e of s.targets) {
        if (e.dead || e.held <= 0) continue;
        ctx.fillStyle = rgba('#9fd8ff', 0.22 * fin);
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius + 2, 0, TAU);
        ctx.fill();
        ctx.strokeStyle = rgba('#d8f0ff', 0.8 * fin);
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius + 4, -Math.PI / 2, -Math.PI / 2 + TAU * rem);
        ctx.stroke();
      }
      // 큰 시계: 눈금 12 + 거꾸로 도는 바늘 + 남은 시간 호
      const R = 24;
      ctx.strokeStyle = rgba('#d8f0ff', 0.75 * fin);
      ctx.lineWidth = 1.2;
      for (let i = 0; i < 12; i++) {
        const q = (i / 12) * TAU;
        ctx.beginPath();
        ctx.moveTo(s.x + Math.cos(q) * R * 0.8, s.y + Math.sin(q) * R * 0.8);
        ctx.lineTo(s.x + Math.cos(q) * R, s.y + Math.sin(q) * R);
        ctx.stroke();
      }
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(s.x, s.y, R + 5, -Math.PI / 2, -Math.PI / 2 + TAU * rem);
      ctx.stroke();
      const hand = -Math.PI / 2 + TAU * rem;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(s.x, s.y);
      ctx.lineTo(s.x + Math.cos(hand) * R * 0.75, s.y + Math.sin(hand) * R * 0.75);
      ctx.stroke();
    }
    // 주문 빛줄기: 마법진 → 걸린 적 (분신 · 가속은 무기 자리) 으로 휘어진 빛이 뻗어 닿고 사라진다
    ctx.globalCompositeOperation = 'lighter';
    ctx.lineCap = 'round';
    const SPELL_COL: Record<string, string> = { stop: '#9fd8ff', poly: '#b4a0ff', charm: '#ff6fb5', recall: '#9fe8ff', clone: '#ffd36b', haste: '#e0b8ff' };
    for (const s of c.fxLines.spells) {
      const age = now - s.t;
      if (age >= SPELL.thread) continue;
      const col = SPELL_COL[s.spell] ?? '#e0b8ff';
      const reach = clamp(age / SPELL.reach, 0, 1);
      const fade = 1 - clamp((age - 0.35) / (SPELL.thread - 0.35), 0, 1);
      const ends: { x: number; y: number }[] = [];
      for (const e of s.targets) if (!e.dead) ends.push({ x: e.x, y: e.y });
      for (const id of s.mounts) {
        const m = c.mountOf(id);
        if (m) ends.push({ x: m.x, y: m.y });
      }
      // 많이 걸리면 (시간 정지) 가늘고 옅게
      const thin = ends.length > 5 ? 0.6 : 1;
      ends.forEach((p, i) => {
        const dx = p.x - s.x;
        const dy = p.y - s.y;
        const bend = (i % 2 ? 1 : -1) * 0.22;
        const cx = s.x + dx / 2 - dy * bend;
        const cy = s.y + dy / 2 + dx * bend;
        const at = (k: number) => [(1 - k) * (1 - k) * s.x + 2 * (1 - k) * k * cx + k * k * p.x, (1 - k) * (1 - k) * s.y + 2 * (1 - k) * k * cy + k * k * p.y];
        for (const [wd, cc, al] of this.feelFlat ? this.feelLayers(col, 1.8) : ([[4, col, 0.3], [1.4, '#ffffff', 0.85]] as const)) {
          ctx.strokeStyle = rgba(cc, al * fade * thin);
          ctx.lineWidth = wd * thin;
          ctx.beginPath();
          for (let j = 0; j <= 14; j++) {
            const [x, y] = at((j / 14) * reach);
            if (j === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();
        }
        const [hx, hy] = at(reach);
        const g = reach < 1 ? 14 : 22 * fade;
        ctx.globalAlpha = 0.9 * fade;
        if (!this.feelFlat) ctx.drawImage(this.glow.get(col), hx - g / 2, hy - g / 2, g, g);
        ctx.globalAlpha = 1;
      });
    }
    // 불똥
    for (const p of this.lnSparks) {
      p.t += dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= 0.9;
      p.vy *= 0.9;
    }
    this.lnSparks = this.lnSparks.filter((p) => p.t < p.life);
    for (const p of this.lnSparks) {
      const k = 1 - p.t / p.life;
      ctx.strokeStyle = rgba(k > 0.6 ? this.feelWhite(p.col) : p.col, 0.95 * k);
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(p.x - p.vx * 0.04, p.y - p.vy * 0.04);
      ctx.stroke();
    }
    ctx.restore();
  }

  // ─── 무기 다듬기 2차 · 범위 공격 (data/fx-area.ts). fxOld 면 안 씀 ─────────

  // (전 모습 여부 fxOld 는 위 줄 · 날붙이 블록에 하나로)

  /** 무기 데이터 색 (없으면 갈래 색). 고유 색을 켜면 그 무기 색 쪽으로 */
  private armCol(src: string, own?: string | null): string {
    const spec = ARMS[src];
    return this.tone(src, own ?? spec?.p.color ?? (spec ? CATEGORY_COLOR[spec.cat] : '#ffffff'));
  }

  /** 함정이 날아가는 곡선 위 k (0~1) 자리 (sim step 'trap' 과 같은 식) */
  private trapAt(a: Actor, k: number): [number, number] {
    const d = Math.hypot(a.tx - a.vx, a.ty - a.vy) || 1;
    const cx = (a.vx + a.tx) / 2 - ((a.ty - a.vy) / d) * a.dir;
    const cy = (a.vy + a.ty) / 2 + ((a.tx - a.vx) / d) * a.dir;
    const u = 1 - k;
    return [u * u * a.vx + 2 * u * k * cx + k * k * a.tx, u * u * a.vy + 2 * u * k * cy + k * k * a.ty];
  }

  /** 함정: 휘어 날아가는 궤적 · 착지 통 튐 · 장전 깜빡임 · 밟히면 빠르게 깜박이며 부풂 */
  private trapFx(a: Actor, ctx: CanvasRenderingContext2D): void {
    const col = this.armCol(a.src, a.p?.color ?? '#ff8a3c');
    const em = a.emoji ?? '🪤';
    const H = a.n || 46;
    if (a.t < TRAP_FLY_SEC) {
      const f = a.t / TRAP_FLY_SEC;
      // 지나온 길: 옅은 점 셋
      ctx.globalCompositeOperation = 'lighter';
      for (let j = 1; j <= 3; j++) {
        const g = f - j * 0.07;
        if (g <= 0) break;
        const [gx, gy] = this.trapAt(a, g);
        ctx.globalAlpha = 0.4 - j * 0.1;
        ctx.drawImage(this.glow.get(col), gx - 5, gy - Math.sin(Math.PI * g) * H - 5, 10, 10);
      }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      this.icon(em, a.x, a.y - Math.sin(Math.PI * f) * H, 16, false, a.t * 12 * (a.dir < 0 ? -1 : 1));
      // 떨어질 자리: 그림자가 짙어진다
      ctx.beginPath();
      ctx.ellipse(a.tx, a.ty + 3, 9 * f, 4 * f, 0, 0, TAU);
      ctx.fillStyle = rgba('#000000', 0.3 * f);
      ctx.fill();
      return;
    }
    const since = a.t - TRAP_FLY_SEC;
    // 착지: 한 번 통 튀었다가 앉는다 (닿는 순간 납작)
    const u = since / TRAP.bounce;
    const hop = u < 1 ? Math.sin(Math.PI * u) * 8 * (1 - 0.4 * u) : 0;
    const squash = u < 1 ? 1 - 0.25 * Math.max(0, 1 - Math.abs(u - 1) * 6) - 0.25 * Math.max(0, 1 - u * 6) : 1;
    const fuse = a.boost ?? 0;
    const pulse = 0.5 + 0.5 * Math.sin(this.time * 7 + a.id);
    ctx.beginPath();
    ctx.ellipse(a.x, a.y + 4, 13 * (1 - hop / 20), 5 * (1 - hop / 20), 0, 0, TAU);
    ctx.fillStyle = rgba('#000000', 0.35);
    ctx.fill();
    if (fuse > 0) {
      // 밟혔다: 빠르게 깜박이며 부풀고 터질 범위가 차오른다
      const g = 1 - fuse / TRAP.fuse;
      const on = Math.floor(fuse / 0.045) % 2 === 0;
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = on ? 0.95 : 0.4;
      const s = 26 + 22 * g;
      if (!this.feelFlat) ctx.drawImage(this.glow.get(on ? '#ffffff' : col), a.x - s / 2, a.y - s / 2, s, s);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      ctx.beginPath();
      ctx.arc(a.x, a.y, Math.max(8, a.r * (0.35 + 0.65 * g)), 0, TAU);
      ctx.strokeStyle = this.fxOld ? rgba(on ? '#ffffff' : col, 0.85) : rgba(col, on ? 0.95 : 0.5);
      ctx.lineWidth = this.fxOld ? 2 : on ? 3 : 2;
      ctx.stroke();
      this.icon(em, a.x, a.y, 19 * (1 + 0.35 * g), false, (on ? 1 : -1) * 0.12 * g);
      return;
    }
    if (LOOK.toon) {
      // 셀: 깔린 함정 둘레 바닥 표시 (옅은 칠 · 두 톤 굵은 토막 테), 깜박임은 두 칸
      const on2 = Math.floor(this.time * 2.4 + a.id * 0.3) % 2;
      decal(ctx, () => {
        ctx.beginPath();
        ctx.arc(a.x, a.y, Math.min(a.r, 40), 0, TAU);
      }, col, { rim: 0.32 + 0.18 * on2, w: 1.6, dash: [5, 7], dashOff: a.id * 3 });
    } else {
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.arc(a.x, a.y, Math.min(a.r, 40), 0, TAU);
      ctx.strokeStyle = rgba(col, 0.18 + 0.12 * pulse);
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.beginPath();
    ctx.arc(a.x, a.y - hop, 11 + 2 * pulse, 0, TAU);
    ctx.strokeStyle = rgba(col, 0.55 + 0.35 * pulse);
    ctx.lineWidth = 1.5;
    ctx.stroke();
    if (squash !== 1) {
      ctx.save();
      ctx.translate(a.x, a.y - hop + 9);
      ctx.scale(1 + (1 - squash) * 0.8, squash);
      this.icon(em, 0, -9, 19);
      ctx.restore();
    } else this.icon(em, a.x, a.y - hop, 19);
  }

  /** 끌어모으기: 무기 색 나선 팔 셋이 안으로 감기고, 가운데가 점점 조여 들다 터지기 직전 번쩍 */
  private vortexFx(a: Actor, ctx: CanvasRenderingContext2D): void {
    const col = this.armCol(a.src);
    const k = clamp(a.t / a.ttl, 0, 1);
    const shrink = 1 - 0.35 * k;
    const rot = this.time * 5 + a.id;
    const mk = MOTIF.on && LOOK.toon && ART.skin ? motifOf(ART.skin) : null;
    if (mk && ART.skin) {
      // 그림체 무늬 (시안 motif): 바깥 범위는 무늬 테 (decal), 그 무늬 조각이 나선을 따라 빨려 든다
      decal(ctx, () => {
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * shrink, 0, TAU);
      }, col, { fill: 0.08, rim: 0.85 });
      motifVortex(ctx, ART.skin, mk, a.x, a.y, a.r * shrink, k, a.id);
      return;
    }
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.18 + 0.12 * k;
    if (!this.feelFlat) ctx.drawImage(this.glow.get(col), a.x - a.r, a.y - a.r, a.r * 2, a.r * 2);
    ctx.globalAlpha = 1;
    // 나선 팔: 바깥에서 안으로 감긴다
    for (let i = 0; i < 3; i++) {
      ctx.beginPath();
      for (let s = 0; s <= 16; s++) {
        const q = s / 16;
        const ang = rot + (i * TAU) / 3 + q * 2.6;
        const rr = a.r * shrink * (1 - q) * 0.95 + 4;
        const px = a.x + Math.cos(ang) * rr;
        const py = a.y + Math.sin(ang) * rr;
        if (s === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.strokeStyle = rgba(col, 0.5);
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    // 바깥 경계 (끌리는 범위)
    if (LOOK.toon) {
      // 셀: 바닥 표시 (옅은 칠 · 두 톤 굵은 토막 테가 돈다)
      ctx.globalCompositeOperation = 'source-over';
      decal(ctx, () => {
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * shrink, 0, TAU);
      }, col, { fill: 0.1, rim: 0.75, w: 2.2, dash: [5, 5], dashOff: -this.time * 30 });
    } else {
      ctx.setLineDash([4, 6]);
      ctx.lineDashOffset = -this.time * 30;
      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r * shrink, 0, TAU);
      ctx.strokeStyle = rgba(col, 0.3);
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.lineDashOffset = 0;
    }
    ctx.globalCompositeOperation = 'source-over';
    // 가운데: 어두운 구멍 + 무기 색 테 (터지기 직전 하얗게)
    const core = 7 + 6 * k;
    ctx.beginPath();
    ctx.arc(a.x, a.y, core, 0, TAU);
    ctx.fillStyle = 'rgba(4, 4, 10, 0.85)';
    ctx.fill();
    const hot = k > 0.82 ? (k - 0.82) / 0.18 : 0;
    ctx.strokeStyle = hot > 0 ? rgba('#ffffff', 0.6 + 0.4 * hot) : rgba(col, 0.9);
    ctx.lineWidth = 2 + 2 * hot;
    ctx.stroke();
    if (hot > 0 && !this.feelFlat) {
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.7 * hot;
      const s = 30 + 30 * hot;
      ctx.drawImage(this.glow.get('#ffffff'), a.x - s / 2, a.y - s / 2, s, s);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
  }

  /** 다듬은 'ring' 물체 (a.n = RING.*) */
  private areaRing(a: Actor, ctx: CanvasRenderingContext2D): void {
    const col = this.tone(a.src, a.emoji ?? '#ffffff');
    switch (a.n) {
      case RING.wave: {
        // 음파 3겹: 맞히는 고리(굵게 · 물결) 뒤로 메아리 둘. 처음엔 울림통에서 번쩍
        ctx.globalCompositeOperation = 'lighter';
        if (a.t < 0.09 && !this.feelFlat) {
          ctx.globalAlpha = 0.8 * (1 - a.t / 0.09);
          ctx.drawImage(this.glow.get(col), a.x - 22, a.y - 22, 44, 44);
        }
        for (let i = 0; i < 3; i++) {
          const ti = a.t - i * WAVE.echo;
          if (ti <= 0) continue;
          const R = a.r * waveFront(ti);
          const fade = ti > WAVE.grow ? Math.max(0, 1 - (ti - WAVE.grow) / WAVE.tail) : 1;
          if (fade <= 0 || R < 2) continue;
          const lead = i === 0;
          ctx.globalAlpha = (lead ? 0.95 : i === 1 ? 0.5 : 0.28) * fade;
          ctx.strokeStyle = col;
          ctx.lineWidth = (lead ? 3.2 : 1.8) * this.lvK;
          ctx.beginPath();
          if (lead) {
            const amp = 1.6 * (1 - waveFront(ti) * 0.5);
            for (let s = 0; s <= 48; s++) {
              const th = (s / 48) * TAU;
              const rr = R + amp * Math.sin(th * 14 + ti * 50);
              const px = a.x + Math.cos(th) * rr;
              const py = a.y + Math.sin(th) * rr;
              if (s === 0) ctx.moveTo(px, py);
              else ctx.lineTo(px, py);
            }
          } else ctx.arc(a.x, a.y, R, 0, TAU);
          ctx.stroke();
          if (lead) {
            ctx.globalAlpha = 0.14 * fade;
            ctx.lineWidth = 9;
            ctx.beginPath();
            ctx.arc(a.x, a.y, Math.max(1, R - 3), 0, TAU);
            ctx.stroke();
          }
        }
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case RING.quake: {
        // 갈라짐의 앞: 땅이 들려 올라가는 빛 띠 (갈라진 금은 areaUnder 가 적 아래에)
        // 앞이 끝까지 가면 금방 사라진다. 앞을 따라 흙 알갱이가 튄다
        const front = LINE_Y - a.r * quakeFront(a.t);
        const fade = a.t > QUAKE.grow ? Math.max(0, 1 - (a.t - QUAKE.grow) / 0.15) : 1;
        if (fade <= 0) break;
        const g = ctx.createLinearGradient(0, front - 8, 0, front + 14);
        g.addColorStop(0, rgba(col, 0));
        g.addColorStop(0.4, rgba(col, 0.24 * fade));
        g.addColorStop(1, rgba(col, 0));
        ctx.fillStyle = g;
        ctx.fillRect(0, front - 8, FW, 22);
        ctx.fillStyle = rgba('#c8bfa8', 0.75 * fade);
        for (let x = 6 + (a.id % 7) * 3; x < FW; x += 19) {
          const h = Math.abs(Math.sin(x * 0.37 + a.t * 22)) * 7;
          ctx.fillRect(x, front - h - 1.5, 2, 2);
        }
        break;
      }
      case RING.shell: {
        // 장판 탄: 탑에서 포물선으로 (꼬리 점 넷), 떨어질 자리에 점선 고리가 차오른다
        const k = clamp(a.t / a.ttl, 0, 1);
        const d = Math.hypot(a.tx - a.vx, a.ty - a.vy);
        const H = 18 + ZONE.arc * d;
        if (LOOK.toon) {
          // 그림체 무늬: 장판 크기 그대로 차오름
          const ms = MOTIF.on && !!ART.skin && !!motifOf(ART.skin);
          if (ms) this.motifSpot(ctx, a.tx, a.ty, Math.max(8, a.r * 0.65), k);
          // 셀: 떨어질 자리 바닥 표시 (세 칸으로 짙어짐) + 테 낀 탄 · 뒤로 작아지는 덩이 셋
          const st = stepA(k, 3);
          if (!ms)
            decal(ctx, () => {
              ctx.beginPath();
              ctx.arc(a.tx, a.ty, Math.max(4, a.r * (0.25 + 0.4 * k)), 0, TAU);
            }, col, { fill: 0.06 + 0.1 * st, rim: 0.5 + 0.45 * st, w: 2, dash: [6, 5] });
          for (let j = 3; j >= 1; j--) {
            const g = k - j * 0.07;
            if (g < 0) continue;
            const px = a.vx + (a.tx - a.vx) * g;
            const py = a.vy + (a.ty - a.vy) * g - Math.sin(Math.PI * g) * H;
            celDisc(ctx, px, py, 2.6 - j * 0.5, col, j === 1 ? 0.66 : 0.33, false);
          }
          celDisc(ctx, a.x, a.y - Math.sin(Math.PI * k) * H, 4.2 * this.lvK, col);
          break;
        }
        ctx.setLineDash([3, 4]);
        ctx.beginPath();
        ctx.arc(a.tx, a.ty, Math.max(4, a.r * (0.25 + 0.4 * k)), 0, TAU);
        ctx.strokeStyle = rgba(col, 0.25 + 0.35 * k);
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.globalCompositeOperation = 'lighter';
        for (let j = 4; j >= 0; j--) {
          const g = k - j * 0.06;
          if (g < 0) continue;
          const px = a.vx + (a.tx - a.vx) * g;
          const py = a.vy + (a.ty - a.vy) * g - Math.sin(Math.PI * g) * H;
          const s = j === 0 ? 20 : 12 - j * 1.6;
          ctx.globalAlpha = j === 0 ? 0.95 : 0.5 - j * 0.09;
          ctx.drawImage(this.glow.get(col), px - s / 2, py - s / 2, s, s);
        }
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        const hx = a.x;
        const hy = a.y - Math.sin(Math.PI * k) * H;
        ctx.beginPath();
        ctx.arc(hx, hy, 4 * this.lvK, 0, TAU);
        ctx.fillStyle = rgba(col, 1);
        ctx.fill();
        ctx.strokeStyle = this.feelFlat ? rgba(shade(col, 0.38), 0.9) : 'rgba(255,255,255,0.8)';
        ctx.lineWidth = 1;
        ctx.stroke();
        break;
      }
      case RING.shock: {
        // 충격: 맞은 순간 번쩍 + 가시 여덟, 고리 두 겹이 TAPFX.gap 차로 퍼진다
        ctx.globalCompositeOperation = 'lighter';
        if (a.t < 0.08) {
          const f = 1 - a.t / 0.08;
          ctx.globalAlpha = 0.75 * f;
          const s = a.r * 1.4;
          if (!this.feelFlat) ctx.drawImage(this.glow.get('#ffffff'), a.x - s / 2, a.y - s / 2, s, s);
          ctx.strokeStyle = rgba(col, 0.9 * f);
          ctx.lineWidth = 2;
          ctx.beginPath();
          for (let i = 0; i < 8; i++) {
            const th = (i / 8) * TAU + a.id;
            ctx.moveTo(a.x + Math.cos(th) * a.r * 0.3, a.y + Math.sin(th) * a.r * 0.3);
            ctx.lineTo(a.x + Math.cos(th) * a.r * (0.55 + 0.5 * (1 - f)), a.y + Math.sin(th) * a.r * (0.55 + 0.5 * (1 - f)));
          }
          ctx.stroke();
        }
        for (let j = 0; j < 2; j++) {
          const tj = a.t - j * TAPFX.gap;
          if (tj < 0) continue;
          const u = clamp(tj / (TAPFX.ring - TAPFX.gap), 0, 1);
          const R = a.r * (0.25 + 0.95 * easeOutCubic(u));
          ctx.globalAlpha = (j ? 0.6 : 0.95) * (1 - u);
          ctx.strokeStyle = col;
          ctx.lineWidth = ((j ? 2 : 4.5) * (1 - u) + 0.8) * this.lvK;
          ctx.beginPath();
          ctx.arc(a.x, a.y, R, 0, TAU);
          ctx.stroke();
        }
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
      case RING.slash: {
        // 칼선: 화면 끝에서 끝까지 TAPFX.sweep 초에 쓸고 간다 → 지나간 자리는 위아래로 벌어지며 사라진다
        const dir = a.dir >= 0 ? 1 : -1;
        const u = clamp(a.t / TAPFX.sweep, 0, 1);
        const e = easeOutCubic(u);
        const x0 = dir > 0 ? -12 : FW + 12;
        const tip = x0 + dir * (FW + 24) * e;
        const fade = a.t < TAPFX.sweep ? 1 : Math.max(0, 1 - (a.t - TAPFX.sweep) / (TAPFX.slash - TAPFX.sweep));
        const tilt = -dir * 7;
        const yAt = (x: number) => a.y + (x / FW - 0.5) * tilt * 2;
        const half = Math.max(3, a.r * 0.6);
        ctx.globalCompositeOperation = 'lighter';
        const g = ctx.createLinearGradient(x0, 0, tip, 0);
        g.addColorStop(0, rgba(col, 0));
        g.addColorStop(1, rgba(col, 0.32 * fade));
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(x0, yAt(x0) - half * 0.3);
        ctx.lineTo(tip, yAt(tip) - half);
        ctx.lineTo(tip + dir * 8, yAt(tip));
        ctx.lineTo(tip, yAt(tip) + half);
        ctx.lineTo(x0, yAt(x0) + half * 0.3);
        ctx.closePath();
        ctx.fill();
        const open = a.t > TAPFX.sweep ? (a.t - TAPFX.sweep) * 26 : 0;
        const core = ctx.createLinearGradient(x0, 0, tip, 0);
        const cw = this.feelFlat ? col : '#ffffff';
        core.addColorStop(0, rgba(cw, 0.15 * fade));
        core.addColorStop(1, rgba(cw, 0.95 * fade));
        ctx.strokeStyle = core;
        ctx.lineWidth = (open > 0 ? 1.4 : 2.2) * this.lvK;
        ctx.beginPath();
        for (const off of open > 0 ? [-open, open] : [0]) {
          ctx.moveTo(x0, yAt(x0) + off);
          ctx.lineTo(tip, yAt(tip) + off);
        }
        ctx.stroke();
        if (u < 1 && !this.feelFlat) {
          ctx.globalAlpha = 0.9;
          ctx.drawImage(this.glow.get(col), tip - 16, yAt(tip) - 16, 32, 32);
          ctx.globalAlpha = 1;
        }
        ctx.globalCompositeOperation = 'source-over';
        break;
      }
    }
  }

  /** 적 아래: 끌려가는 적의 무기 색 꼬리 · 빨려 드는 알갱이, 지진 갈라진 금 · 지나간 적 발밑 먼지 */
  private areaUnder(w: World): void {
    const c = w.chaos;
    if (!c) return;
    const ctx = this.ctx;
    const pm = BALANCE.chaos.pullMul;
    for (const a of c.actors) {
      ART.skin = this.artOf(a.src);
      if (a.t < 0) continue;
      if (a.kind === 'vortex') {
        const col = this.armCol(a.src);
        ctx.globalCompositeOperation = 'lighter';
        // 빨려 드는 알갱이 (가장자리 → 가운데). 그림체 무늬 (motif) 면 무늬 조각이 대신한다
        const motes = MOTIF.on && motifOf(ART.skin) ? 0 : PULL.motes;
        for (let i = 0; i < motes; i++) {
          const ph = (this.time * 0.9 + i / PULL.motes + a.id * 0.13) % 1;
          const ang = a.id * 1.7 + i * 2.39996 + ph * 2.4;
          const rr = a.r * (1 - ph) * 0.95;
          ctx.globalAlpha = 0.65 * Math.sin(Math.PI * ph);
          ctx.fillStyle = col;
          ctx.fillRect(a.x + Math.cos(ang) * rr - 1.2, a.y + Math.sin(ang) * rr - 1.2, 2.4, 2.4);
        }
        // 끌려가는 적: 움직이는 반대쪽으로 꼬리 (sim vortex 와 같은 끌림 + 맴돎 방향)
        ctx.lineCap = 'round';
        for (const e of w.enemiesNear(a.x, a.y, a.r)) {
          if (e.dead || e.def.boss || e.pileCol >= 0 || e.ccImmune > 0) continue;
          const dx = a.x - e.x;
          const dy = a.y - e.y;
          const d = Math.hypot(dx, dy) || 1;
          if (d < e.radius + 2) continue;
          const mx = (dx / d) * 160 * pm - (dy / d) * 60 * pm;
          const my = (dy / d) * 160 * pm + (dx / d) * 60 * pm;
          const ml = Math.hypot(mx, my) || 1;
          const len = PULL.tail * Math.min(1, d / (e.radius * 3)) + e.radius * 0.6;
          const mk = MOTIF.on && ART.skin ? motifOf(ART.skin) : null;
          if (mk && ART.skin) {
            // 그림체 무늬: 그 결로 끌린 자국 + 떨어져 나오는 무늬 조각
            ctx.globalCompositeOperation = 'source-over';
            ctx.globalAlpha = 1;
            motifDrag(ctx, ART.skin, mk, e.x, e.y, mx / ml, my / ml, len * 1.15, e.radius, e.id);
            continue;
          }
          for (let j = 0; j < 3; j++) {
            ctx.globalAlpha = 0.42 - j * 0.12;
            ctx.strokeStyle = col;
            ctx.lineWidth = Math.max(1, e.radius * (0.9 - j * 0.28));
            ctx.beginPath();
            ctx.moveTo(e.x - (mx / ml) * e.radius * 0.4, e.y - (my / ml) * e.radius * 0.4);
            ctx.lineTo(e.x - (mx / ml) * (len * (1 - j * 0.15)), e.y - (my / ml) * (len * (1 - j * 0.15)));
            ctx.stroke();
          }
        }
        ctx.lineCap = 'butt';
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
      } else if (a.kind === 'ring' && a.n === RING.quake) this.quakeUnder(w, a, ctx);
    }
  }

  /** 지진: 방어선에서 위로 갈라져 올라가는 금 (갈래 QUAKE.cracks · 가지) + 갈라짐이 지나간 적 발밑이 들썩 */
  private quakeUnder(w: World, a: Actor, ctx: CanvasRenderingContext2D): void {
    const col = this.tone(a.src, a.emoji ?? '#ffb347');
    const reach = a.r * quakeFront(a.t);
    const fade = a.t > QUAKE.grow ? Math.max(0, 1 - (a.t - QUAKE.grow) / QUAKE.tail) : 1;
    if (fade <= 0) return;
    // 금 모양은 물체마다 고정 (깜박이지 않게): 작은 씨앗 난수
    let seed = (a.id * 2654435761) >>> 0;
    const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    const n = QUAKE.cracks;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    for (let i = 0; i < n; i++) {
      // 금 하나 전체 모양을 먼저 정하고 (자라도 모양이 안 바뀌게) 갈라짐이 올라온 데까지만 그린다
      let x = ((i + 0.5) / n) * FW + (rnd() - 0.5) * (FW / n) * 0.7;
      const len = a.r * (0.4 + 0.6 * rnd());
      const steps = 10;
      // 가운데에서 먼 금일수록 바깥으로 기운다 (방어선 한가운데서 갈라져 퍼지는 느낌)
      const drift = ((x - FW / 2) / (FW / 2)) * (len / steps) * 0.55 + (rnd() - 0.5) * 3;
      const pts: [number, number][] = [[x, LINE_Y]];
      for (let s = 1; s <= steps; s++) {
        x += (s % 2 ? 1 : -1) * (3 + rnd() * 9) + drift;
        pts.push([x, LINE_Y - (len * s) / steps]);
      }
      const forks = [2 + Math.floor(rnd() * 3), 5 + Math.floor(rnd() * 3)].map((j) => ({ j, dx: (rnd() < 0.5 ? -1 : 1) * (10 + rnd() * 16), dy: 8 + rnd() * 14 }));
      // 마디마다: 아래는 굵고 위로 갈수록 가늘게 (검은 틈 + 빛나는 속)
      for (let s = 1; s < pts.length; s++) {
        const [x0, y0] = pts[s - 1];
        let [x1, y1] = pts[s];
        if (LINE_Y - y0 >= reach) break;
        if (LINE_Y - y1 > reach) {
          const f = (reach - (LINE_Y - y0)) / (y0 - y1);
          x1 = x0 + (x1 - x0) * f;
          y1 = y0 + (y1 - y0) * f;
        }
        const wdt = 3.4 * (1 - s / (steps + 2)) + 0.6;
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.strokeStyle = rgba('#000000', 0.6 * fade);
        ctx.lineWidth = wdt + 2.5;
        ctx.stroke();
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = rgba(col, 0.9 * fade);
        ctx.lineWidth = wdt * 0.55;
        ctx.stroke();
        ctx.globalCompositeOperation = 'source-over';
      }
      // 가지 둘
      for (const fk of forks) {
        const b = pts[fk.j];
        if (!b || LINE_Y - b[1] + fk.dy > reach) continue;
        ctx.beginPath();
        ctx.moveTo(b[0], b[1]);
        ctx.lineTo(b[0] + fk.dx, b[1] - fk.dy);
        ctx.strokeStyle = rgba('#000000', 0.5 * fade);
        ctx.lineWidth = 2.4;
        ctx.stroke();
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = rgba(col, 0.6 * fade);
        ctx.lineWidth = 0.9;
        ctx.stroke();
        ctx.globalCompositeOperation = 'source-over';
      }
    }
    ctx.lineCap = 'butt';
    // 들썩: 갈라짐이 지나간 지 QUAKE.heave 초 안 적 발밑에 먼지 고리 + 흙 튐
    const front = LINE_Y - reach;
    for (const e of w.enemies) {
      if (e.dead || e.y < LINE_Y - a.r || e.y > LINE_Y) continue;
      if (e.y + e.radius < front) continue;
      // 지나간 시각 (앞이 e.y 에 닿은 때): quakeFront 역함수
      const q = clamp((LINE_Y - e.y - e.radius) / a.r, 0, 1);
      const tp = QUAKE.grow * (1 - Math.cbrt(1 - q));
      const s = (a.t - tp) / QUAKE.heave;
      if (s < 0 || s > 1) continue;
      ctx.beginPath();
      ctx.ellipse(e.x, e.y + e.radius * 0.8, e.radius * (0.9 + 0.8 * s), e.radius * (0.35 + 0.25 * s), 0, 0, TAU);
      ctx.strokeStyle = rgba(col, 0.7 * (1 - s));
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = rgba('#a7a291', 0.6 * (1 - s));
      for (let j = 0; j < 3; j++) {
        const ox = (j - 1) * e.radius * 0.9;
        ctx.fillRect(e.x + ox - 1, e.y + e.radius * 0.6 - Math.sin(Math.PI * s) * (6 + j * 3), 2, 2);
      }
    }
  }
  // ─── 무기 다듬기 2차 · 하늘 (sky): 비 · 낙하 · 운석 · 기둥 · 벼락 ─────────────────
  /** 지난 그림에 있던 다듬은 낙하물 · 벼락 (사라지면 그 자리에 섬광 · 먼지 · 납작) */
  private skyWorld: World | null = null;
  private readonly skySeen = new Map<number, SkySeen>();
  private skyFx: SkyFx[] = [];
  /** 박힌 낙하물 (theme.art.stick): 착지 뒤 STICK.hold 초 남았다가 STICK.sink 초에 가라앉는다 */
  private stuck: { x: number; y: number; emoji: string; src: string | null; size: number; r: number; t0: number; crater: boolean; tilt: number; cracks: { a: number; l: number }[] }[] = [];

  /** 떨어질 자리 그림자 예고 (적 아래): 가까워질수록 커지고 짙어지며 터질 고리가 조여 든다 */
  private skyUnder(w: World): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    const area = c.areaMul;
    for (const a of c.actors) {
      ART.skin = this.artOf(a.src);
      if (a.t < 0) continue;
      if (a.kind === 'thrown' && a.p?.fromBottom) {
        // 바닥에서 솟는 비 (화산): 떨어질 자리가 달아오른다
        const rem = a.ttl - a.t;
        if (rem > RAIN.warn) continue;
        const f = clamp(1 - rem / RAIN.warn, 0, 1);
        const r = (a.p.boom ?? 40) * area * (0.3 + 0.5 * f);
        ctx.beginPath();
        ctx.ellipse(a.tx, a.ty + 2, r, r * 0.5, 0, 0, TAU);
        ctx.fillStyle = rgba(this.tone(a.src, '#ff5a1f'), 0.12 + 0.3 * f);
        ctx.fill();
        continue;
      }
      if (a.kind !== 'faller' && a.kind !== 'meteor') continue;
      const s = SKY.get(a);
      if (!s || s.eta > s.warn) continue;
      const f = clamp(1 - s.eta / s.warn, 0, 1);
      const R = (a.kind === 'meteor' ? 48 : a.r || a.p?.radius || 30) * area;
      const light = s.look === SKY_LOOK.drizzle ? 0.55 : 1;
      // 물체 그림자 (물체 크기만큼): 가까워질수록 커지고 짙게
      const rx = (a.kind === 'meteor' ? 30 : a.p?.size ?? 26) * (0.3 + 0.32 * f);
      ctx.beginPath();
      ctx.ellipse(a.tx, a.ty + 3, rx, rx * 0.45, 0, 0, TAU);
      ctx.fillStyle = rgba('#000000', (0.2 + 0.35 * f) * light);
      ctx.fill();
      // 터질 자리: 옅은 고리가 폭발 반경으로 조여 든다
      if (this.motifSpot(ctx, a.tx, a.ty, R, f, light)) continue;
      if (LOOK.toon) {
        // 셀: 바닥 표시 (칠은 세 칸으로 짙어짐 · 두 톤 테) + 바깥에서 조여 드는 갈매기 넷
        const col = this.tone(a.src, a.kind === 'meteor' ? '#ff7a3c' : CATEGORY_COLOR.air);
        const st = stepA(f, 3);
        const rr = R * (1.12 - 0.12 * f);
        decal(ctx, () => {
          ctx.beginPath();
          ctx.arc(a.tx, a.ty, rr, 0, TAU);
        }, col, { fill: (0.05 + 0.11 * st) * light, rim: (0.45 + 0.5 * st) * light, w: 2 });
        const cr = rr + 4 + 10 * (1 - st);
        for (let i = 0; i < 4; i++) {
          const g = (i / 4) * TAU + Math.PI / 4;
          chevron(ctx, a.tx + Math.cos(g) * cr, a.ty + Math.sin(g) * cr, g + Math.PI, 6, col, (0.4 + 0.5 * st) * light);
        }
        continue;
      }
      ctx.beginPath();
      ctx.arc(a.tx, a.ty, R * (1.12 - 0.12 * f), 0, TAU);
      ctx.strokeStyle = rgba(this.tone(a.src, a.kind === 'meteor' ? '#ff7a3c' : CATEGORY_COLOR.air), (0.08 + 0.34 * f) * light);
      ctx.lineWidth = 1;
      ctx.stroke();
    }
  }

  /** 다듬은 낙하물 하나: 빠를수록 긴 꼬리, 모양마다 도는 · 흔들리는 · 기우는 방식이 다르다 */
  private skyFaller(a: Actor, s: SkyFall, ctx: CanvasRenderingContext2D): void {
    const look = s.look;
    const meteor = look === SKY_LOOK.meteor;
    const sp = Math.hypot(a.vx, a.vy);
    const ux = sp > 1 ? a.vx / sp : 0;
    const uy = sp > 1 ? a.vy / sp : 1;
    const base = meteor ? 30 : a.p?.size ?? 26;
    const size = look === SKY_LOOK.drizzle ? base * 0.72 : look === SKY_LOOK.tumble ? base * 0.92 : base;
    // 보통: 좌우로 흔들리다 닿을 때쯤 곧게
    const sway = look === SKY_LOOK.tumble ? Math.sin(a.t * 7 + a.id) * 9 * clamp(s.eta / 0.5, 0, 1) : 0;
    let x = a.x - uy * sway;
    const y = a.y + ux * sway;
    // 개선 skyfall: 낙하산 · 풍선은 좌우로 흔들리며 (풍선은 바람에 흘러) 내려오다 닿을 때쯤 곧게
    const slow = look === SKY_LOOK.chute || look === SKY_LOOK.float;
    if (slow) {
      const fl = look === SKY_LOOK.float;
      const near = clamp(s.eta / 0.6, 0, 1);
      x += (Math.sin(a.t * TAU * (fl ? SKY_FX.floatHz : SKY_FX.chuteHz) + a.id) * (fl ? SKY_FX.floatSway : SKY_FX.chuteSway) + (fl ? Math.sin(a.id * 1.7) * SKY_FX.floatDrift * clamp(s.eta / 2, 0, 1) : 0)) * near;
      const rot = Math.cos(a.t * TAU * (fl ? SKY_FX.floatHz : SKY_FX.chuteHz) + a.id) * 0.18 * near;
      this.icon(a.emoji ?? '🪂', x, y, size, false, rot);
      return;
    }
    const col = this.tone(a.src, meteor ? '#ff7a3c' : '#d8e6ff');
    const len = Math.min(sp * (look === SKY_LOOK.drizzle ? 0.05 : meteor ? 0.07 : 0.035), meteor ? 70 : 52);
    if (len > 4 && look !== SKY_LOOK.swoop) {
      const g = ctx.createLinearGradient(x, y, x - ux * len, y - uy * len);
      g.addColorStop(0, rgba(col, meteor ? 0.75 : 0.5));
      g.addColorStop(1, rgba(col, 0));
      ctx.strokeStyle = g;
      ctx.lineCap = 'round';
      ctx.lineWidth = meteor ? 7 : look === SKY_LOOK.drizzle ? 2 : look === SKY_LOOK.tumble ? 2.5 : Math.max(3, size * 0.16);
      if (meteor) ctx.globalCompositeOperation = 'lighter';
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x - ux * len, y - uy * len);
      ctx.stroke();
      ctx.globalCompositeOperation = 'source-over';
      ctx.lineCap = 'butt';
    }
    // 개선 ulook: 네이팜은 고추 대신 굴러떨어지는 기름통
    if (a.src === NAPALM_ID && !this.ulookOld) {
      NapalmFx.canister(ctx, x, y, a.t * 6 * (a.id % 2 ? 1 : -1), Math.max(22, size));
      return;
    }
    if (meteor) {
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.7;
      ctx.drawImage(this.glow.get('#ff7a3c'), x - 22, y - 22, 44, 44);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      this.icon('☄️', x, y, size, false, Math.atan2(uy, ux) - Math.PI * 0.75);
      return;
    }
    const emoji = a.emoji ?? '☄️';
    if (look === SKY_LOOK.swoop) {
      // 급강하: 들어온 쪽을 보고, 꺾여 내리꽂힐수록 머리를 숙인다
      const right = a.vx > 0;
      const dive = clamp(Math.atan2(a.vy, Math.abs(a.vx) + 1), -0.3, 1) * 0.8;
      this.icon(emoji, x, y, size, right, right ? dive : -dive);
      return;
    }
    if (look === SKY_LOOK.slam && this.theme?.art?.stick) {
      // 그림체 판: 무거운 쪽 (망치 머리) 부터 곧게 내리꽂힌다
      const th = this.themed(emoji);
      if (th) {
        const r = heavyDown(th) + Math.sin(a.t * 6) * 0.05 * clamp(s.eta / 0.4, 0, 1);
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(r);
        drawThemeSprite(ctx, th, size * this.lvK * this.theme.unit);
        ctx.restore();
        return;
      }
    }
    const rot =
      look === SKY_LOOK.drizzle ? Math.atan2(uy, ux) - Math.PI / 2
      : look === SKY_LOOK.tumble ? a.t * 5 * (a.id % 2 ? 1 : -1)
      : look === SKY_LOOK.slam ? Math.sin(a.t * 6) * 0.12
      : Math.sin(a.t * 5 + a.id) * 0.25;
    this.icon(emoji, x, y, size, false, rot);
  }

  /**
   * 박힌 낙하물 (12-05 유저: "망치 · 닻 같은 게 떨어지면 떨어져서 박혀 있는 게 살짝 있어야 뭐가 떨어졌구나 느껴진다").
   * 땅 갈라짐 + 아래가 묻힌 그림 (닿는 순간 눌렸다 펴짐) + 앞쪽 흙 턱. STICK.hold 초 남았다가 STICK.sink 초에 가라앉으며 옅어진다.
   * 운석은 그림 없이 그을린 구덩이 + 식어 가는 불씨 테
   */
  private drawStuck(): void {
    const ctx = this.ctx;
    const { hold, sink } = STICK;
    for (const s of this.stuck) {
      const age = this.time - s.t0;
      const k = age < hold ? 0 : clamp((age - hold) / sink, 0, 1);
      const a = 1 - k;
      const sz = s.size * this.lvK * (this.theme?.unit ?? 1);
      plain(() => {
        // 갈라짐: 가운데서 바깥으로 꺾인 금 (위에서 본 바닥이라 세로는 납작하게)
        ctx.strokeStyle = rgba('#080706', 0.6 * a);
        ctx.lineWidth = 1.5;
        ctx.lineCap = 'round';
        ctx.beginPath();
        const R = Math.max(sz * 0.7, s.r * 0.45);
        for (const c of s.cracks) {
          const L = R * c.l;
          const ca = Math.cos(c.a);
          const sa = Math.sin(c.a);
          ctx.moveTo(s.x + ca * sz * 0.2, s.y + sa * sz * 0.08);
          ctx.lineTo(s.x + Math.cos(c.a + 0.25) * L * 0.55, s.y + Math.sin(c.a + 0.25) * L * 0.55 * 0.45);
          ctx.lineTo(s.x + ca * L, s.y + sa * L * 0.45);
        }
        ctx.stroke();
        ctx.beginPath();
        ctx.ellipse(s.x, s.y + 1, sz * (s.crater ? 0.7 : 0.42), sz * (s.crater ? 0.28 : 0.15), 0, 0, TAU);
        ctx.fillStyle = rgba('#0d0b09', 0.62 * a);
        ctx.fill();
        if (s.crater) {
          const hot = clamp(1 - age / hold, 0, 1);
          ctx.beginPath();
          ctx.ellipse(s.x, s.y + 1, sz * 0.7, sz * 0.28, 0, 0, TAU);
          ctx.strokeStyle = rgba('#ff8a3c', 0.65 * hot * a);
          ctx.lineWidth = 1.6;
          ctx.stroke();
        }
      });
      if (s.crater) continue;
      // 닿는 순간: 옆으로 눌렸다가 펴진다
      const q = clamp(age / STICK.squash, 0, 1);
      const sq = 1 - (1 - q) * (1 - q);
      this.curSrc = s.src;
      const th = this.themed(s.emoji);
      this.curSrc = null;
      const head = th ? heavyDown(th) : 0;
      // 머리부터 박힌 것은 덜 묻는다 (박힌 머리가 보이게)
      const bury = sz * (head ? STICK.bury * 0.55 : STICK.bury) + k * sz * 0.65;
      ctx.save();
      ctx.beginPath();
      ctx.rect(s.x - sz * 1.5, s.y - sz * 2, sz * 3, sz * 2 + 1.5);
      ctx.clip();
      ctx.globalAlpha = a;
      ctx.translate(s.x, s.y + bury);
      ctx.scale(1.3 - 0.3 * sq, 0.62 + 0.38 * sq);
      ctx.translate(0, -sz * 0.5);
      ctx.rotate(head ? head + s.tilt * 0.35 : s.tilt);
      if (th) drawThemeSprite(ctx, th, sz);
      else ctx.drawImage(this.emoji.get(s.emoji), -sz / 2, -sz / 2, sz, sz);
      ctx.restore();
      // 앞쪽 흙 턱 (묻힌 자리 앞가장자리)
      plain(() => {
        ctx.beginPath();
        ctx.ellipse(s.x, s.y + 1, sz * 0.34, sz * 0.1, 0, 0, Math.PI);
        ctx.fillStyle = rgba('#2e2822', 0.95 * a);
        ctx.fill();
      });
    }
    this.stuck = this.stuck.filter((s) => this.time - s.t0 < hold + sink);
  }

  /** 사라진 다듬은 낙하물 · 벼락 자리에 섬광 · 먼지 (낙하 무기는 납작, 급강하는 박고 날아오른다) */
  private skyAfter(w: World): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    if (this.skyWorld !== w) {
      this.skyWorld = w;
      this.skySeen.clear();
      this.skyFx = [];
      this.stuck = [];
    }
    const area = c.areaMul;
    const live = new Set<number>();
    for (const a of c.actors) {
      if (a.t < 0) continue;
      const s = a.kind === 'faller' || a.kind === 'meteor' ? SKY.get(a) : undefined;
      if (s) {
        live.add(a.id);
        this.skySeen.set(a.id, {
          x: a.tx, y: a.ty, r: (a.kind === 'meteor' ? 48 : a.r || a.p?.radius || 30) * area, look: s.look,
          emoji: a.emoji ?? '☄️', size: a.p?.size ?? 26, col: this.tone(a.src, s.look === SKY_LOOK.meteor ? '#ff8a3c' : '#fff1cf'), eta: s.eta, vx: a.vx,
          src: a.src,
        });
      } else if (a.kind === 'storm' && a.n === 1) {
        live.add(a.id);
        this.skySeen.set(a.id, { x: a.x, y: a.y, r: a.r, look: 0, emoji: '', size: 0, col: this.tone(a.src, '#9fe8ff'), eta: a.ttl - a.t, vx: 0 });
      }
    }
    for (const [id, v] of this.skySeen) {
      if (live.has(id)) continue;
      this.skySeen.delete(id);
      if (v.eta > 0.25 || this.skyFx.length > 90) continue;
      const nd = v.look === SKY_LOOK.drizzle ? 3 : v.look === 0 ? 5 : 7;
      this.skyFx.push({ ...v, t0: this.time, dust: Array.from({ length: nd }, (_, i) => ({ a: (i / nd) * TAU + Math.random() * 0.9, s: 0.6 + Math.random() * 0.8 })) });
      // 그림체 판 다듬기: 낙하 무기의 무거운 것 (망치 · 닻 · 고래 …) 은 땅에 박혀 잠깐 남는다, 운석은 그을린 구덩이.
      // 비 (낙하산 · 빗발 · 낙석) 는 많고 터지는 것이라 그대로 (박혀 서 있으면 판에 사람이 서 있는 것처럼 보인다)
      if (this.theme?.art?.stick && this.stuck.length < 24 && (v.look === SKY_LOOK.slam || v.look === SKY_LOOK.meteor))
        this.stuck.push({ x: v.x, y: v.y, emoji: v.emoji, src: v.src ?? null, size: v.size, r: v.r, t0: this.time, crater: v.look === SKY_LOOK.meteor, tilt: (Math.random() - 0.5) * 0.5, cracks: Array.from({ length: 5 }, () => ({ a: Math.random() * TAU, l: 0.5 + Math.random() * 0.6 })) });
    }
    for (const f of this.skyFx) {
      ART.skin = this.artOf(f.src);
      const age = this.time - f.t0;
      if (f.look === 0) {
        // 벼락이 떨어진 자리: 번쩍 + 짧은 불꽃 가지
        const k = age / 0.2;
        if (k >= 1) continue;
        ctx.globalCompositeOperation = 'lighter';
        const g = f.r * 3.2 * (1 - 0.3 * k);
        ctx.globalAlpha = 0.9 * (1 - k);
        ctx.drawImage(this.glow.get(f.col), f.x - g / 2, f.y - g / 2, g, g);
        ctx.strokeStyle = rgba('#effcff', 0.9 * (1 - k));
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        for (const d of f.dust) {
          const r0 = 4 + k * 6;
          const r1 = 8 + k * 16 * d.s;
          ctx.moveTo(f.x + Math.cos(d.a) * r0, f.y + Math.sin(d.a) * r0);
          ctx.lineTo(f.x + Math.cos(d.a) * r1, f.y + Math.sin(d.a) * r1);
        }
        ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        continue;
      }
      const drizzle = f.look === SKY_LOOK.drizzle;
      // 닿는 순간 섬광
      if (age < 0.14) {
        const k = age / 0.14;
        const g = f.r * (drizzle ? 1.5 : 2.3) * (0.7 + 0.3 * k);
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.85 * (1 - k);
        ctx.drawImage(this.glow.get(f.col), f.x - g / 2, f.y - g / 2, g, g);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
      }
      // 먼지: 바닥을 따라 옆으로 퍼지며 피어오른다 (빗발은 작은 물보라)
      const life = drizzle ? 0.3 : 0.5;
      if (age < life) {
        const k = age / life;
        ctx.fillStyle = f.look === SKY_LOOK.meteor ? '#ffb27a' : drizzle ? f.col : '#b9ad9e';
        for (const d of f.dust) {
          const dd = f.r * (0.25 + 0.85 * k * d.s);
          ctx.globalAlpha = (drizzle ? 0.5 : 0.3) * (1 - k);
          ctx.beginPath();
          ctx.arc(f.x + Math.cos(d.a) * dd, f.y + 3 + Math.sin(d.a) * dd * 0.42 - k * 6, (drizzle ? 1.2 : 2) + k * (drizzle ? 1.5 : 6) * d.s, 0, TAU);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
      if (f.look === SKY_LOOK.slam && age < 0.28 && !this.theme?.art?.stick) {
        // 착지에 납작: 옆으로 퍼졌다가 돌아오며 사라진다
        const k = age / 0.28;
        ctx.save();
        ctx.translate(f.x, f.y + f.size * 0.18);
        ctx.scale(1.4 - 0.3 * k, 0.45 + 0.3 * k);
        ctx.globalAlpha = 1 - k * k;
        this.curSrc = f.src ?? null;
        const th = this.theme?.art?.stick ? this.themed(f.emoji) : null;
        this.curSrc = null;
        if (th) drawThemeSprite(ctx, th, f.size * this.theme!.unit);
        else ctx.drawImage(this.emoji.get(f.emoji), -f.size / 2, -f.size / 2, f.size, f.size);
        ctx.restore();
      }
      if (f.look === SKY_LOOK.swoop && age < 0.42) {
        // 급강하: 박고 나서 가던 쪽으로 날아오른다
        const k = age / 0.42;
        const dir = f.vx >= 0 ? 1 : -1;
        this.icon(f.emoji, f.x + dir * k * 80, f.y - k * 120 + 30 * k * (1 - k), f.size, dir > 0, -dir * 0.5, 1 - k);
      }
    }
    this.skyFx = this.skyFx.filter((f) => this.time - f.t0 < 0.5);
  }

  /** 기둥 조준선: 옅은 띠가 차오르고 가운데 점선이 흘러내리며 바닥 표시가 기둥 굵기로 조여 든다 */
  private columnAim(a: Actor, ctx: CanvasRenderingContext2D, prog: number): void {
    const wdt = a.r || 20;
    const top = a.ty > a.y ? a.ty : 0;
    const col = this.tone(a.src, a.emoji ?? '#ff3cc8');
    if (LOOK.toon) {
      // 셀 기둥 조준: 칠한 띠 (세 칸으로 짙어짐) · 양옆 두 톤 가장자리 · 가운데로 흘러내리는 갈매기 · 바닥 표시가 기둥 굵기로 조여 든다
      const st = stepA(prog, 3);
      const t = tones(col);
      ctx.save();
      ctx.fillStyle = rgba(col, 0.05 + 0.11 * st);
      ctx.fillRect(a.x - wdt, top, wdt * 2, LINE_Y - top);
      for (const sx of [-wdt, wdt]) {
        ctx.beginPath();
        ctx.moveTo(a.x + sx, top);
        ctx.lineTo(a.x + sx, LINE_Y);
        ctx.strokeStyle = rgba(INK, 0.55 + 0.4 * st);
        ctx.lineWidth = 4;
        ctx.stroke();
        ctx.strokeStyle = rgba(t.mid, 0.55 + 0.4 * st);
        ctx.lineWidth = 1.8;
        ctx.stroke();
      }
      const gap = 34;
      const off = (this.time * 120) % gap;
      for (let y = top + off; y < LINE_Y - 10; y += gap) chevron(ctx, a.x, y, Math.PI / 2, Math.min(9, wdt * 0.6), col, 0.45 + 0.45 * st);
      const sx = wdt * (1.9 - 0.9 * prog);
      decal(ctx, () => {
        ctx.beginPath();
        ctx.ellipse(a.x, LINE_Y - 3, sx, Math.max(2, sx * 0.3), 0, 0, TAU);
      }, col, { fill: 0.08 + 0.1 * st, rim: 0.6 + 0.35 * st, w: 2 });
      ctx.restore();
      return;
    }
    ctx.fillStyle = rgba(col, 0.03 + 0.1 * prog);
    ctx.fillRect(a.x - wdt, top, wdt * 2, LINE_Y - top);
    ctx.save();
    ctx.strokeStyle = rgba(col, 0.4 + 0.5 * prog);
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    ctx.lineDashOffset = -this.time * 90;
    ctx.beginPath();
    ctx.moveTo(a.x, top);
    ctx.lineTo(a.x, LINE_Y);
    ctx.stroke();
    ctx.setLineDash([]);
    const sx = wdt * (1.9 - 0.9 * prog);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.ellipse(a.x, LINE_Y - 3, sx, Math.max(2, sx * 0.3), 0, 0, TAU);
    ctx.moveTo(a.x - sx, top + 8);
    ctx.lineTo(a.x - sx, top);
    ctx.lineTo(a.x + sx, top);
    ctx.lineTo(a.x + sx, top + 8);
    ctx.stroke();
    ctx.restore();
  }

  /** 기둥이 내리꽂히는 순간 하얗게 번쩍, 바닥에 납작한 섬광이 번진다 */
  private columnFlash(a: Actor, ctx: CanvasRenderingContext2D, age: number, col: string): void {
    const wdt = a.r || 20;
    const top = a.ty > a.y ? a.ty : 0;
    if (LOOK.toon) {
      // 셀: 기둥 자리가 한 칸 하얗게 → 그 색으로 → 바닥에 납작한 충격 띠가 퍼진다 (번지는 빛 없이)
      if (age < 0.1) {
        const t = tones(col);
        const w2 = wdt * (age < 0.05 ? 1.25 : 1);
        ctx.fillStyle = INK;
        ctx.fillRect(a.x - w2 - 1.5, top, w2 * 2 + 3, LINE_Y - top);
        ctx.fillStyle = age < 0.05 ? t.hi : t.mid;
        ctx.fillRect(a.x - w2, top, w2 * 2, LINE_Y - top);
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(a.x - w2 * 0.3, top, w2 * 0.6, LINE_Y - top);
      }
      if (age < 0.3) {
        const k = age / 0.3;
        ctx.save();
        ctx.translate(a.x, LINE_Y - 2);
        ctx.scale(1, 0.32);
        decal(ctx, () => {
          ctx.beginPath();
          ctx.arc(0, 0, wdt * (1.2 + 2.2 * easeOutCubic(k)), 0, TAU);
        }, col, { fill: 0.16, rim: 1, w: 5 * (1 - k) + 2, alpha: stepA(1 - k) });
        ctx.restore();
      }
      return;
    }
    ctx.globalCompositeOperation = 'lighter';
    if (age < 0.08) {
      const k = 1 - age / 0.08;
      ctx.fillStyle = rgba('#ffffff', 0.5 * k);
      ctx.fillRect(a.x - wdt * (1 + 0.4 * k), top, wdt * 2 * (1 + 0.4 * k), LINE_Y - top);
    }
    if (age < 0.3) {
      const k = age / 0.3;
      const s = wdt * (2.4 + 2.2 * k);
      ctx.save();
      ctx.translate(a.x, LINE_Y - 2);
      ctx.scale(1, 0.32);
      ctx.globalAlpha = 0.9 * (1 - k);
      ctx.drawImage(this.glow.get(col), -s, -s, s * 2, s * 2);
      ctx.restore();
    }
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
  }

  /** 벼락 예고점: 맡은 적 둘레 고리가 조여 들고, 떨어지기 직전 하늘에서 가는 선이 먼저 내려온다 */
  private strikeMark(a: Actor, ctx: CanvasRenderingContext2D): void {
    const prog = clamp(a.t / a.ttl, 0, 1);
    const col = this.tone(a.src, '#9fe8ff');
    const R = (a.r + 8) * (1.5 - 0.7 * prog);
    if (this.motifSpot(ctx, a.x, a.y, (a.r + 8) * 0.9, prog, 1, this.time * 0.8 + a.id)) return;
    if (LOOK.toon) {
      // 셀: 적 발밑 바닥 표시 (칠 · 두 톤 테가 세 칸으로 짙어짐) + 도는 갈매기 넷, 떨어지기 직전 하늘에서 지그재그
      const st = stepA(prog, 3);
      decal(ctx, () => {
        ctx.beginPath();
        ctx.arc(a.x, a.y, R, 0, TAU);
      }, col, { fill: 0.06 + 0.1 * st, rim: 0.5 + 0.45 * st, w: 2 + st });
      for (let i = 0; i < 4; i++) {
        const g = i * (TAU / 4) + this.time * 4 + a.id;
        chevron(ctx, a.x + Math.cos(g) * (R + 6), a.y + Math.sin(g) * (R + 6), g + Math.PI, 6, col, 0.5 + 0.45 * st);
      }
      if (prog > 0.55) {
        const k = (prog - 0.55) / 0.45;
        const yb = a.y * k;
        ctx.beginPath();
        ctx.moveTo(a.x + Math.sin(a.id) * 12, 0);
        ctx.lineTo(a.x + (Math.random() - 0.5) * 10, yb * 0.5);
        ctx.lineTo(a.x + (Math.random() - 0.5) * 6, yb);
        ctx.lineJoin = 'miter';
        ctx.strokeStyle = rgba(tones(col).hi, stepA(0.3 + 0.6 * k));
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.lineJoin = 'round';
      }
      return;
    }
    ctx.strokeStyle = rgba(col, 0.35 + 0.55 * prog);
    ctx.lineWidth = 1.2 + prog;
    ctx.beginPath();
    ctx.arc(a.x, a.y, R, 0, TAU);
    for (let i = 0; i < 4; i++) {
      const g = i * (TAU / 4) + this.time * 4 + a.id;
      ctx.moveTo(a.x + Math.cos(g) * (R + 2), a.y + Math.sin(g) * (R + 2));
      ctx.lineTo(a.x + Math.cos(g) * (R + 6), a.y + Math.sin(g) * (R + 6));
    }
    ctx.stroke();
    if (prog > 0.55) {
      const k = (prog - 0.55) / 0.45;
      const yb = a.y * k;
      ctx.strokeStyle = rgba(col, 0.15 + 0.35 * k);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(a.x + Math.sin(a.id) * 12, 0);
      ctx.lineTo(a.x + (Math.random() - 0.5) * 10, yb * 0.5);
      ctx.lineTo(a.x + (Math.random() - 0.5) * 6, yb);
      ctx.stroke();
    }
  }

  // ─── 다듬기 2차: 돌격 · 소환수 · 쓸기 · 정령 그림 (data/fx-units.ts, fxOld 면 전 그림) ──────

  /** sim 의 움직임 상태 (Chaos.unitFx), sim 시각 */
  private ufx: ReadonlyMap<number, UnitFx> | null = null;
  private simT = 0;
  /** 발밑 먼지 · 물보라 (그림만, Math.random) */
  private dust: { x: number; y: number; vx: number; vy: number; t0: number; life: number; r: number; col: string }[] = [];

  private puff(x: number, y: number, vx: number, vy: number, life: number, r: number, col: string): void {
    if (this.dust.length < 320) this.dust.push({ x, y, vx, vy, t0: this.time, life, r, col });
  }

  private drawDust(ctx: CanvasRenderingContext2D): void {
    const now = this.time;
    if (this.dust.length) this.dust = this.dust.filter((d) => now - d.t0 < d.life && now >= d.t0);
    if (LOOK.toon) {
      // 셀 먼지: 남색 테 낀 덩이, 알파 세 칸
      for (const d of this.dust) {
        const age = now - d.t0;
        const f = age / d.life;
        celDisc(ctx, d.x + d.vx * age, d.y + d.vy * age, d.r * (0.55 + 1.1 * f), d.col, stepA(0.7 * (1 - f)), false);
      }
      ctx.globalAlpha = 1;
      return;
    }
    for (const d of this.dust) {
      const age = now - d.t0;
      const f = age / d.life;
      ctx.globalAlpha = 0.45 * (1 - f);
      ctx.fillStyle = d.col;
      ctx.beginPath();
      ctx.arc(d.x + d.vx * age, d.y + d.vy * age, d.r * (0.6 + 1.3 * f), 0, TAU);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  /** 그림 하나를 돌리고 늘리거나 눌러서 (forward = 그림의 위쪽) */
  private sprite(e: string, x: number, y: number, size: number, rot: number, sx = 1, sy = 1, alpha = 1): void {
    const ctx = this.ctx;
    const th = this.themed(e);
    if (th) {
      ctx.save();
      ctx.translate(x, y);
      // 옆모습은 세운 채로: 가는 쪽(좌우)을 보게 뒤집는다 (위아래로 갈 땐 그대로). 늘림 · 눌림은 그대로
      if (th.upright && !this.spinSprite) {
        const d = Math.sin(rot);
        let turn = Math.abs(d) > 0.3 && Math.sign(d) !== (th.face ?? -1);
        let fs = turn ? -1 : 1;
        if (this.faceId && this.theme?.art?.smooth) {
          // 그림체 판 다듬기: 위아래로 갈 땐 보던 쪽 그대로, 좌우로 확실히 (0.45) 갈 때만 돌아보고, 돌아볼 땐 0.12초에 납작해졌다 펴짐
          let f = this.faces.get(this.faceId);
          if (!f || this.simT < f.t || this.simT - f.t > 0.5) {
            f = { s: this.ulookOld ? (turn ? -1 : 1) : -9, turn, t: this.simT };
            this.faces.set(this.faceId, f);
            if (this.faces.size > 400) for (const [k, o] of this.faces) if (this.simT - o.t > 1) this.faces.delete(k);
          }
          if (this.ulookOld) {
            if (Math.abs(d) > 0.45) f.turn = Math.sign(d) !== (th.face ?? -1);
            turn = f.turn;
            const dt = Math.max(0, this.simT - f.t);
            f.t = this.simT;
            const want = turn ? -1 : 1;
            f.s = want > f.s ? Math.min(want, f.s + dt / 0.06) : Math.max(want, f.s - dt / 0.06);
            fs = Math.abs(f.s) < 0.15 ? 0.15 * Math.sign(f.s || want) : f.s;
          } else {
            // 개선 ulook: 납작해지지 않고 한 번에 돌아본다. 좌우로 확실히 갈 때만, 돌아본 뒤 ULOOK.hold 초는 그대로 (f.s = 돌아본 때)
            const want = Math.sign(d) !== (th.face ?? -1);
            if (Math.abs(d) > ULOOK.turnAt && want !== f.turn && this.simT - f.s >= ULOOK.hold) {
              f.turn = want;
              f.s = this.simT;
            }
            f.t = this.simT;
            turn = f.turn;
            fs = turn ? -1 : 1;
          }
        }
        ctx.scale(Math.abs(sx) * fs, sy);
      } else {
        ctx.rotate(rot);
        ctx.scale(sx, sy);
      }
      ctx.globalAlpha = alpha;
      drawThemeSprite(ctx, th, size * this.lvK * this.theme!.unit);
      ctx.restore();
      return;
    }
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.scale(sx * this.lvK, sy * this.lvK);
    ctx.globalAlpha = alpha;
    ctx.drawImage(this.emoji.get(e, this.tint), -size / 2, -size / 2, size, size);
    ctx.restore();
  }

  private flare(col: string, x: number, y: number, s: number, alpha: number): void {
    const ctx = this.ctx;
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = clamp(alpha, 0, 1);
    ctx.drawImage(this.glow.get(col), x - s / 2, y - s / 2, s, s);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
  }

  /** 돌격: 발 구르며 먼지 → 달리는 쪽으로 머리를 두고 늘어남, 밟는 순간 납작 + 섬광, 뒤로 먼지 꼬리 */
  private drawStamp(a: Actor, s: UnitFx, _ctx: CanvasRenderingContext2D): void {
    const size = this.uSize(a, a.p?.size ? a.p.size + 8 : 30);
    const ux = Math.cos(s.head);
    const uy = Math.sin(s.head);
    const col = mixHex('#b9ad92', this.srcCol(a.src, '#b9ad92'), 0.3);
    const rnd = () => Math.random() - 0.5;
    let x = a.x;
    let y = a.y;
    let sx = 1;
    let sy = 1;
    if (a.t < STAMP.windup) {
      // 발 구르기: 뒤로 살짝 물러서며 세 번 구른다, 구를 때마다 먼지
      const f = a.t / STAMP.windup;
      const stomp = this.smoothOn ? 0 : Math.abs(Math.sin(f * Math.PI * 3));
      x -= ux * 4 * f;
      y -= uy * 4 * f + stomp * 2.5;
      sx = 1 + 0.08 * stomp;
      sy = 1 - 0.08 * stomp;
      if (Math.random() < 0.6) this.puff(a.x - ux * size * 0.3 + rnd() * size * 0.7, a.y - uy * size * 0.3 + rnd() * size * 0.7, -ux * 24 + rnd() * 40, -uy * 24 + rnd() * 40 - 8, 0.45, 2.2 + Math.random() * 2.2, col);
    } else {
      const sp = clamp(Math.hypot(a.vx, a.vy) / Math.max(1, s.speed) - STAMP.start, 0, 1);
      if (a.cd > 0) {
        // 히트스톱: 앞뒤로 납작
        sx = 1.18;
        sy = 0.84;
      } else {
        sx = 1 - 0.06 * sp;
        sy = 1 + 0.12 * sp;
        if (!this.smoothOn) y -= Math.abs(Math.sin(a.t * 15)) * 2;
      }
      if (Math.random() < 0.2 + 0.45 * sp) {
        const sd = Math.random() < 0.5 ? -1 : 1;
        this.puff(a.x - ux * size * 0.42 - uy * sd * size * 0.22, a.y - uy * size * 0.42 + ux * sd * size * 0.22, -ux * 30 * sp + rnd() * 24, -uy * 30 * sp + rnd() * 24 - 6, 0.42, 1.6 + Math.random() * 2.2, col);
      }
    }
    if (a.cd > 0) this.flare('#ffffff', a.x + ux * size * 0.4, a.y + uy * size * 0.4, size * 1.1, 0.75);
    let head = s.head;
    if (this.smoothOn) {
      const v = this.follow(a, a.x, a.y, s.head, sx, sy, false);
      x = v.x + (x - a.x);
      y = v.y + (y - a.y);
      head = v.h;
      sx = v.sx;
      sy = v.sy;
    }
    // 도형: 늘어남은 가는 쪽(+x) 이 길어지게 (sprite 는 위쪽이 앞이라 sy 가 길이)
    if (this.units?.shape) this.unitShape(a, x, y, size, head, false, sy, sx);
    else {
      this.faceId = a.id;
      this.sprite(a.emoji ?? '🦖', x, y, size, head + Math.PI / 2, sx, sy);
      this.faceId = 0;
    }
  }

  /** 소환수: 가는 쪽으로 머리, 통통 걷고, 튀어나가거나 돌진할 땐 늘어나며 먼지. 근접은 들이받는 모션, 자폭은 부풀며 깜빡 */
  private drawWalker(a: Actor, s: UnitFx, ctx: CanvasRenderingContext2D): void {
    const size = this.uSize(a, a.p?.size ?? 20);
    const ux = Math.cos(s.head);
    const uy = Math.sin(s.head);
    const v = Math.hypot(a.vx, a.vy);
    const base = a.p?.speed ?? 100;
    let x = a.x;
    let y = a.y;
    let sx = 1;
    let sy = 1;
    if (a.n > 0) {
      // 자폭: 부풀며 떨고 빨갛게 깜빡
      const f = clamp(a.n / WALKER.swell, 0, 1);
      sx = sy = 1 + 0.7 * f;
      x += (Math.random() - 0.5) * 2.4 * f;
      y += (Math.random() - 0.5) * 2.4 * f;
      this.flare(Math.sin(this.time * 40) > 0 ? '#ff5a3c' : '#ffffff', a.x, a.y, size * (1.4 + 1.2 * f), 0.35 + 0.5 * f);
    } else if (v > 0) {
      if (!this.smoothOn) y -= Math.abs(Math.sin(a.t * 13)) * 3;
      if (v > base * 1.3) {
        // 튀어나감 · 돌진: 앞으로 늘어나며 먼지
        sx = 0.9;
        sy = 1.14;
        if (Math.random() < 0.45) this.puff(a.x - ux * size * 0.45, a.y - uy * size * 0.45 + 3, -ux * 24 + (Math.random() - 0.5) * 16, -uy * 24 - 4, 0.35, 1.4 + Math.random() * 1.6, '#a7a291');
      }
    } else if (a.p?.melee && a.cd > 0) {
      // 들이받기: 맞힌 순간 앞으로 확 붙었다가 물러난다, 맞힌 자리에 충격 호
      const f = clamp(1 - a.cd / 0.35, 0, 1);
      const lunge = (1 - f) * (1 - f);
      const reach = this.smoothOn ? 4 : 7;
      x += ux * reach * lunge;
      y += uy * reach * lunge;
      sx = 1 + 0.16 * lunge;
      sy = 1 - 0.14 * lunge;
      if (f < 0.4) {
        const k = f / 0.4;
        ctx.beginPath();
        ctx.arc(a.x + ux * (size * 0.5 + 7), a.y + uy * (size * 0.5 + 7), 3 + 9 * k, s.head - 1.1, s.head + 1.1);
        ctx.strokeStyle = rgba('#ffffff', 0.85 * (1 - k));
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    } else if (!this.smoothOn) y -= Math.abs(Math.sin(a.t * 6)) * 1.5;
    let head = s.head;
    if (this.smoothOn) {
      // 좌우 흔들림(sim 이 위치에 더한 것)을 그림에서만 지우고, 부드럽게 따라간다 (찌르기 · 떨림은 그 위에)
      const v = this.follow(a, a.x + Math.sin(s.head) * s.wob, a.y - Math.cos(s.head) * s.wob, s.head, sx, sy, !!a.p?.melee && a.cd > 0);
      x = v.x + (x - a.x);
      y = v.y + (y - a.y);
      head = v.h;
      sx = v.sx;
      sy = v.sy;
    }
    // 개선 unitend: 끝 UNIT_END.exit 초에 옅어진다 (물러나는 근접 · 시간이 다 된 소환수)
    const fade = this.unitEndOld ? 1 : clamp((a.ttl - a.t) / UNIT_END.exit, 0, 1);
    // 도형은 가는 쪽이 +x 라 sprite 의 (가로, 세로=앞) 늘어남을 바꿔 준다
    if (this.units?.shape) {
      const ga = ctx.globalAlpha;
      ctx.globalAlpha = ga * fade;
      this.unitShape(a, x, y, size * 1.15, head, true, sy, sx);
      ctx.globalAlpha = ga;
    } else {
      this.faceId = a.id;
      this.sprite(a.emoji ?? '💂', x, y, size, head + Math.PI / 2, sx, sy, fade);
      this.faceId = 0;
    }
  }

  /** 정령: 겨눈 쪽으로 살짝 기울고, 쏜 순간 커졌다 돌아오며 총구 빛 */
  private drawDrone(a: Actor, s: UnitFx, full: number, _ctx: CanvasRenderingContext2D): void {
    const age = this.simT - s.shot;
    const kick = age >= 0 && age < 0.16 ? 1 - age / 0.16 : 0;
    const size = 20 * (1 + 0.7 * full) * (1 + 0.14 * kick);
    const col = this.tone(a.src, a.p?.color ?? '#b4a0ff');
    if (kick > 0) this.flare(col, a.x + Math.cos(s.aim) * size * 0.55, a.y + Math.sin(s.aim) * size * 0.55, 10 + 12 * kick, kick);
    const tilt = clamp(angDiff(s.aim, -Math.PI / 2), -0.7, 0.7) * 0.4;
    this.sprite(a.p?.emoji ?? '🚁', a.x, a.y, size, tilt, this.smoothOn ? 1 : Math.cos(this.time * 2 + a.n) > 0 ? -1 : 1, 1);
  }

  /** 쓸기: 넓은 것은 물결치는 띠 하나 (앞머리 거품 · 물보라, 무기 그림 하나가 탄다), 좁은 공은 구른 자국 */
  private drawSweep(a: Actor, wide: boolean, ctx: CanvasRenderingContext2D): void {
    const key = a.emoji ?? (wide ? '🌊' : '🎳');
    const col = this.tone(a.src, SWEEP_COLOR[key] ?? '#4dd2ff');
    if (!wide) {
      const size = a.p?.size ?? 34;
      const len = Math.min(80, a.t * 180);
      const g = ctx.createLinearGradient(0, a.y, 0, a.y + len);
      g.addColorStop(0, rgba(col, 0.32));
      g.addColorStop(1, rgba(col, 0));
      ctx.fillStyle = g;
      ctx.fillRect(a.x - size * 0.32, a.y, size * 0.64, len);
      if (Math.random() < 0.5) this.puff(a.x + (Math.random() < 0.5 ? -1 : 1) * size * 0.4, a.y + size * 0.3, (Math.random() - 0.5) * 30, 20, 0.4, 1.6 + Math.random() * 1.8, '#a7a291');
      // 구른 거리만큼 돈다 (개선 roll: 그림체 판에서 세운 그림이어도 굴린다)
      this.spinSprite = !this.rollOld;
      this.sprite(key, a.x, a.y, size, -(BALANCE.field.defenseLineY + 20 - a.y) / (size * 0.5));
      this.spinSprite = false;
      return;
    }
    const wall = this.atkOld ? undefined : SWEEP_WALL[this.curSrc ?? a.src ?? ''];
    if (wall) {
      // 화면 폭 전체를 덮는 물 · 눈 · 흙더미 (가운데 그림 하나 대신, data/atk-look.ts)
      drawSweepWall(ctx, wall, FW, (x) => a.y + sweepWave(x, a.t), a.t, col, this.curSrc ?? a.src);
      if (wall === 'dirt') for (let i = 0; i < WALL.dozers; i++) {
        const x = ((i + 0.5) / WALL.dozers) * FW;
        this.sprite(key, x, a.y + sweepWave(x, a.t) + 34 + Math.sin(this.time * 9 + i) * 1.5, 34, 0);
      }
      return;
    }
    const rise = clamp(a.t / 0.3, 0, 1);
    const depth = 14 + 30 * rise;
    const front: number[] = [];
    for (let x = -10; x <= FW + 10; x += 10) front.push(a.y + sweepWave(x, a.t));
    const path = () => {
      ctx.beginPath();
      front.forEach((y, i) => (i ? ctx.lineTo(-10 + i * 10, y) : ctx.moveTo(-10, y)));
    };
    path();
    ctx.lineTo(FW + 10, a.y + depth + 24);
    ctx.lineTo(-10, a.y + depth + 24);
    ctx.closePath();
    const g = ctx.createLinearGradient(0, a.y - 8, 0, a.y + depth + 24);
    g.addColorStop(0, rgba(col, 0.5));
    g.addColorStop(0.4, rgba(col, 0.22));
    g.addColorStop(1, rgba(col, 0));
    ctx.fillStyle = g;
    ctx.fill();
    ctx.globalCompositeOperation = 'lighter';
    path();
    ctx.strokeStyle = rgba(col, 0.55);
    ctx.lineWidth = 5;
    ctx.stroke();
    ctx.strokeStyle = rgba('#ffffff', 0.7);
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.globalCompositeOperation = 'source-over';
    const spray = mixHex(col, '#ffffff', 0.5);
    for (let i = 0; i < 2; i++) {
      if (Math.random() > 0.7) continue;
      const x = Math.random() * FW;
      this.puff(x, a.y + sweepWave(x, a.t) - 2, (Math.random() - 0.5) * 30, -30 - Math.random() * 50, 0.35, 1.1 + Math.random() * 1.3, spray);
    }
    this.sprite(key, FW / 2, a.y + sweepWave(FW / 2, a.t) - 3 + Math.sin(this.time * 6) * 2, 28, Math.sin(this.time * 3) * 0.12);
  }

  // ─── 체감 (V): 세진 게 눈에 보이게 (docs/design/feel-meeting.md · data/feel-v.ts). 전 모습(fxOld)이면 예전 그대로 ─────────

  /** 네온 뺀 판의 지금 모습: 둘레 빛 원판 · 흰 심 · 흰 번쩍을 안 그린다 (fxOld 는 drawActors 가 정함) */
  private get feelFlat(): boolean {
    return LOOK.flat && !this.fxOld;
  }
  /** drawUnder 처럼 drawActors 보다 먼저 그리는 곳 */
  private feelFlatW(w: World): boolean {
    return LOOK.flat && !w.config.fxOld;
  }
  /** 흰 심 · 흰 불똥 대신: 네온 뺀 판은 그 색을 옅게 (흰색 아님) */
  private feelWhite(col: string): string {
    return this.feelFlat ? mixHex(col, '#ffffff', 0.35) : '#ffffff';
  }
  /** 흰 심 줄 대신 flatLine 결 (어두운 테두리 + 그 색 + 옅은 속): [굵기, 색, 알파] */
  private feelLayers(col: string, w: number): [number, string, number][] {
    // 셀: 남색 테 · 그 색 띠 · 흰 심 (번개 · 주문 줄기)
    if (LOOK.toon) return [[w * 1.3 + 3.4, INK, 0.95], [w * 1.3, col, 1], [Math.max(1, w * 0.45), '#ffffff', 0.95]];
    return [[w + 2.4, shade(col, 0.38), 0.85], [w, col, 0.95], [Math.max(0.8, w * 0.35), mixHex(col, '#ffffff', 0.35), 0.9]];
  }

  /** 지금 그리는 물체의 레벨 크기 (actor() 가 잠깐 정하고 icon · sprite · 탄 굵기 · 고리 굵기가 곱한다, 밖에선 1) */
  private lvK = 1;
  /** 이번 그림에서 무기(몸)마다 레벨 크기 */
  private readonly lvKs = new Map<string, number>();

  /**
   * 레벨 = 크기 ×(1 + 0.1·(L−1)): 점 같은 탄 · 소환수 · 던진 것 · 회전체 · 낙하물 그림과 예광탄 · 고리 굵기 (판정 크기는 그대로).
   * 장판 · 소용돌이 · 기둥 · 줄기 · 넓은 물결은 뺀다. 합친 몸은 등급 (안에 든 무기 중 가장 낮은 레벨)
   */
  private lvScale(a: Actor): number {
    if (this.fxOld || !a.src || !LV_KINDS.has(a.kind) || (a.kind === 'sweep' && a.r >= 50)) return 1;
    let k = this.lvKs.get(a.src);
    if (k === undefined) {
      const c = this.lnChaos!;
      const root = c.rootOf(a.src);
      const L = c.fusion.kids.has(root) ? c.gradeOf(root) : c.lv(a.src);
      k = 1 + FEEL_V.lvSize * (Math.max(1, L) - 1);
      this.lvKs.set(a.src, k);
    }
    return k;
  }

  /**
   * 그림체 판 다듬기 받침 (12-05 유저: "아이콘 테두리 색 구분 너무 별로 · 촌스럽다"): 무기 색 테 대신 어두운 돌 받침.
   * 윗면 + 아래로 보이는 옆면 두께 + 바닥 그늘. 색은 무기와 상관없이 하나 (그림이 무기를 말한다)
   */
  private plinthBase(x: number, y: number): void {
    const ctx = this.ctx;
    const r = PLINTH_R;
    plain(() => {
      ctx.beginPath();
      ctx.ellipse(x, y + 5, r + 1.5, r * 0.55, 0, 0, TAU);
      ctx.fillStyle = 'rgba(0, 0, 0, 0.38)';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y + 3, r, 0, TAU);
      ctx.fillStyle = '#211e1b';
      ctx.fill();
      const g = ctx.createRadialGradient(x - r * 0.35, y - r * 0.45, 1, x, y, r);
      g.addColorStop(0, '#4b453e');
      g.addColorStop(1, '#2c2824');
      ctx.beginPath();
      ctx.arc(x, y, r, 0, TAU);
      ctx.fillStyle = g;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y, r - 0.6, Math.PI * 1.05, Math.PI * 1.75);
      ctx.strokeStyle = 'rgba(255, 238, 214, 0.22)';
      ctx.lineWidth = 1;
      ctx.stroke();
    });
  }

  /** 받침 레벨: 받침 위 가장자리에 작은 눈금 (레벨 수만큼, 5 면 금빛). 합친 몸은 안에 든 무기 수. 아래는 탭 안내 글이 덮어서 위에 */
  private plinthPips(x: number, y: number, n: number, top: boolean): void {
    const ctx = this.ctx;
    const k = Math.min(n, 7);
    const step = 0.3;
    plain(() => {
      for (let i = 0; i < k; i++) {
        const a = -Math.PI / 2 + (i - (k - 1) / 2) * step;
        const px = x + Math.cos(a) * 15.2;
        const py = y + Math.sin(a) * 15.2 - 0.5;
        ctx.beginPath();
        ctx.arc(px, py, 2, 0, TAU);
        ctx.fillStyle = '#14110f';
        ctx.fill();
        ctx.beginPath();
        ctx.arc(px, py, 1.25, 0, TAU);
        ctx.fillStyle = top ? '#f0c35a' : '#d9ceb4';
        ctx.fill();
      }
    });
  }

  /** 받침 쪽 쿨타임 (cdLook rim · pie · bar · none). 다 차면 표시가 빠지고, 쏜 순간 받침이 한 번 번쩍 */
  private mountCd(w: World, id: string, x: number, y: number): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    const cd = c.cooldowns.get(id) ?? 0;
    const full = Math.max(0.01, c.cooldownOf(id));
    const ready = 1 - clamp(cd / full, 0, 1);
    const since = w.time - (c.firedAt.get(id) ?? -9);
    const R = PLINTH_R;
    // 짧은 쿨 (0.6초 아래) 은 깜빡임만 되니 채움 표시 없이 번쩍만
    const quick = full < 0.6;
    plain(() => {
      if (since < 0.18) {
        const f = 1 - since / 0.18;
        ctx.beginPath();
        ctx.arc(x, y, R + 1.5, 0, TAU);
        ctx.strokeStyle = `rgba(255, 236, 196, ${0.75 * f})`;
        ctx.lineWidth = 2 + 2 * f;
        ctx.stroke();
      }
      if (this.cdLook === 'none' || quick || ready >= 1) return;
      if (this.cdLook === 'rim') {
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.arc(x, y, R + 2.2, 0, TAU);
        ctx.strokeStyle = 'rgba(10, 9, 8, 0.75)';
        ctx.lineWidth = 3.4;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(x, y, R + 2.2, -Math.PI / 2, -Math.PI / 2 + TAU * ready);
        ctx.strokeStyle = '#d9ceb4';
        ctx.lineWidth = 2;
        ctx.stroke();
      } else if (this.cdLook === 'pie') {
        // 남은 쿨만큼 받침 위에 어두운 부채꼴 (시계 방향으로 걷힌다)
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.arc(x, y, R, -Math.PI / 2 + TAU * ready, -Math.PI / 2 + TAU);
        ctx.closePath();
        ctx.fillStyle = 'rgba(8, 8, 12, 0.55)';
        ctx.fill();
      } else if (this.cdLook === 'bar') {
        const bw = 24;
        const by = y + R + 5;
        ctx.fillStyle = 'rgba(10, 9, 8, 0.8)';
        ctx.fillRect(x - bw / 2 - 1, by - 1, bw + 2, 4);
        ctx.fillStyle = '#d9ceb4';
        ctx.fillRect(x - bw / 2, by, bw * ready, 2);
      }
    });
  }

  /**
   * 받침 레벨 고리 (1.6px 점 대신): 무기 색 고리를 레벨 수만큼 칸으로 나눈다, Lv5 는 안쪽 고리 한 겹 더.
   * 합친 몸은 안에 든 무기 수만큼 칸 (등급 5 면 겹고리)
   */
  private lvRing(w: World, id: string, x: number, y: number, col: string): void {
    const c = w.chaos!;
    const ctx = this.ctx;
    const R = FEEL_V.ring;
    const body = c.fusion.kids.has(id);
    const L = body ? c.gradeOf(id) : w.augments.stacks(id);
    const n = Math.max(1, body ? c.bodyMembers(id).length : L);
    if (this.theme?.art?.plinth) {
      this.plinthPips(x, y, n, L >= 5);
      return;
    }
    if (LOOK.toon) {
      // 셀 받침 고리: 어두운 원판 (위에서 깔았다) 위 칠한 띠 (남색 테 · 셀 색, 갈고리가 색을 가라앉힌다), 칸 = 레벨
      const seg = TAU / n;
      const gap = n > 1 ? Math.min(R.gap, seg * 0.35) : 0;
      const bw = R.w * 0.85;
      plain(() => {
        ctx.lineCap = 'butt';
        for (const [lw, cc] of [[bw + 3, INK], [bw, col]] as const) {
          ctx.strokeStyle = cc;
          ctx.lineWidth = lw;
          for (let i = 0; i < n; i++) {
            const a0 = -Math.PI / 2 + i * seg + gap / 2;
            ctx.beginPath();
            ctx.arc(x, y, R.r, a0, a0 + seg - gap);
            ctx.stroke();
          }
          if (L >= 5) {
            ctx.lineWidth = lw - 1.2;
            ctx.beginPath();
            ctx.arc(x, y, R.r - R.inner, 0, TAU);
            ctx.stroke();
          }
        }
      });
      return;
    }
    ctx.beginPath();
    ctx.arc(x, y, R.r, 0, TAU);
    ctx.fillStyle = rgba(col, 0.16);
    ctx.fill();
    const seg = TAU / n;
    const gap = n > 1 ? Math.min(R.gap, seg * 0.35) : 0;
    ctx.lineCap = 'butt';
    for (const [lw, cc] of [[R.w + 2, shade(col, 0.38)], [R.w, col]] as const) {
      ctx.strokeStyle = cc;
      ctx.lineWidth = lw;
      for (let i = 0; i < n; i++) {
        const a0 = -Math.PI / 2 + i * seg + gap / 2;
        ctx.beginPath();
        ctx.arc(x, y, R.r, a0, a0 + seg - gap);
        ctx.stroke();
      }
      if (L >= 5) {
        // 겹고리는 안쪽에 (바깥은 옆 받침 · 공명 게이지와 겹친다)
        ctx.lineWidth = lw - 1;
        ctx.beginPath();
        ctx.arc(x, y, R.r - R.inner, 0, TAU);
        ctx.stroke();
      }
    }
  }

  /** 레벨 업 글: 다음 카드가 기다리면(고르자마자 또 카드) 띄우지 않는다 (곧 덮이니까) */
  private readonly feelSeen = new WeakSet<object>();
  private feelUpQueued(w: World): void {
    const queued = w.phase === 'choosing' || w.pendingOffers > 0;
    for (const u of this.upPops) {
      if (this.feelSeen.has(u)) continue;
      this.feelSeen.add(u);
      if (!queued) continue;
      u.t = 99;
      if (this.upFocus?.id === u.id) this.upFocus = null;
    }
    this.upPops = this.upPops.filter((u) => u.t < 1.8);
  }

  /** 받침이 없는 손공격: 탭 안내 위에 */
  private feelHandAt(spec: WeaponSpec | undefined): { x: number; y: number; wall: number } | undefined {
    return spec?.cat === 'hand' ? { x: FW / 2, y: FEEL_V.handMountY, wall: 0 } : undefined;
  }

  /** 레벨 업 효과를 전 → 후 수치로 ("한 방 22 → 28", "한 번에 탄 1 → 2", "쿨다운 0.80 → 0.70초") */
  private feelUpText(w: World, id: string, L: number): string {
    const spec = ARMS[id];
    const step = spec?.up[L - 2];
    if (!spec || !step) return '';
    const keys = Object.keys(step.d) as (keyof typeof step.d)[];
    if (keys.length === 0) return step.label;
    const c = w.chaos!;
    const now = effective(spec, L).p as Record<string, number | undefined>;
    const parts = step.label.split(' · ');
    const num = (v: number) => (Math.abs(v) >= 10 || Number.isInteger(v) ? String(Math.round(v)) : v.toFixed(1));
    const out = keys.map((k, i) => {
      const part = parts[Math.min(i, parts.length - 1)];
      const name = part.replace(/ [+-][^ ]*$/, '');
      const v = step.d[k]!;
      if (k === 'dmg') {
        const hit = (spec.p.dmg ?? spec.p.dps ?? 1) * w.stats.tapDamage * c.dmgMul(spec);
        return `${name === '피해' ? '한 방' : name} ${num(hit / (1 + v))} → ${num(hit)}`;
      }
      if (k === 'cd') {
        const cd = c.cooldownOf(id);
        return `쿨다운 ${(cd / v).toFixed(2)} → ${cd.toFixed(2)}초`;
      }
      if (k === 'spread' || k === 'speed' || name === part) return part;
      const after = now[k] ?? 0;
      if (after >= 99) return part;
      const unit = k === 'ttl' || k === 'freeze' ? '초' : '';
      return `${name} ${num(after - v)} → ${num(after)}${unit}`;
    });
    return out.join(' · ');
  }

  // ─── 체감 F: 합성 순간 · 글 한 줄 (src/data/feel-f.ts, 11-28 체감 회의) ───────────
  //
  // 변신 장면 (가운데 "새 합성" 배너 대신): 합성 카드를 고르면 B 받침이 호를 그리며 A 로 날아들고 (0.35초) A 가 눌렸다 튀며
  // 몸 색 고리가 번진 뒤 합친 받침이 된다. 자리는 합치기 전 프레임의 것. 그 짝의 첫 반응 이름은 위 칸에 크게 (몸 색, 합성 급).
  // 글 한 줄: 배너는 위 칸 (판 위 12%) 하나, 우선순위 합성 > 보스 > 웨이브 > 마법 · 난입. 반응 이름은 동시에 셋까지,
  // 같은 이름은 ×N 으로 묶고, 몸마다 0.35초 간격, 위 칸 · FEVER · 버프 줄 · 무기 줄 아래에. 합성 뒤 3초는 다른 몸 반응 이름을 숨긴다.
  // 합친 무기는 메인 색만 (B 색 테 없음). 전 모습(RunConfig.fxOld)이면 전과 같다.

  /** 지난 프레임 무기 자리 (변신 장면이 합치기 전 자리에서 시작한다) */
  private fzSnap = new Map<string, { x: number; y: number; wall: number }>();
  private fzScenes: FzScene[] = [];
  /** 위 칸 · 밀려 기다리는 것 (보스 · 웨이브만) */
  private fzCur: FzBanner | null = null;
  private fzNext: FzBanner | null = null;
  /** 합성 시연: 고른 짝의 첫 반응 이름을 기다린다 (위 칸에 크게) */
  private fzWant: { a: string; text: string; sub: string; name: string; pair: string; col: string; at: number } | null = null;
  /** 조용한 창: 이 몸 말고 다른 몸 반응 이름을 숨긴다 */
  private fzHide: { root: string; until: number } | null = null;
  /** 몸마다 마지막 반응 이름 시각 · 기다리는 반응 이름 · 이름마다 마지막으로 띄운 글 (×N 으로 묶는다) */
  private fzLast = new Map<string, number>();
  private fzQueue: FzPend[] = [];
  private fzRecent = new Map<string, { pop: Pop; n: number; at: number }>();
  /** 반응 이름이 내려올 수 있는 가장 위 (위 칸 · FEVER · 버프 줄 · 무기 줄 아래) */
  private fzTop: number = FEEL_F.pops.minY;

  /** 지난 프레임이 도파민 모드 · 지금 모습이었나 (판이 바뀌면 끔: 고전 모드 배너는 예전 자리) */
  private fzOn = false;

  private fzReset(): void {
    this.fzOn = false;
    this.fzSnap.clear();
    this.fzScenes = [];
    this.fzCur = this.fzNext = null;
    this.fzWant = null;
    this.fzHide = null;
    this.fzLast.clear();
    this.fzQueue = [];
    this.fzRecent.clear();
  }

  /** 도파민 모드 · 지금 모습이면 배너는 위 칸 하나로 (Renderer 의 WAVE · BOSS 도 여기로) */
  fzSlotOn(): boolean {
    return this.fzOn && !!this.lnChaos;
  }

  /** 위 칸에 올린다: 높은 급은 바꾸고, 같은 급은 먼저 것이 0.4초 넘게 떴으면 바꾸고, 낮은 보스 · 웨이브는 잠깐 기다린다 */
  fzSlot(prio: number, text: string, sub: string, color: string): void {
    const now = this.time;
    const b: FzBanner = { prio, text, sub, color, t0: now, life: FEEL_F.slot.life[prio] ?? 1.2 };
    const cur = this.fzCur && now - this.fzCur.t0 < this.fzCur.life ? this.fzCur : null;
    if (!cur) {
      this.fzCur = b;
      return;
    }
    if (cur.text === text && cur.sub === sub) {
      // 같은 글이 또: 사라지지 않게만
      cur.t0 = Math.max(cur.t0, now - 0.15);
      return;
    }
    if (prio > cur.prio || (prio === cur.prio && (prio === 4 || now - cur.t0 > 0.4))) {
      // 막 뜬 보스 · 웨이브가 밀려나면 뒤에 다시
      if (cur.prio >= 2 && prio > cur.prio && now - cur.t0 < 0.5 && (!this.fzNext || cur.prio >= this.fzNext.prio)) this.fzNext = { ...cur, t0: now };
      this.fzCur = b;
      return;
    }
    if (prio >= 2 && (!this.fzNext || prio >= this.fzNext.prio)) this.fzNext = b;
  }

  /** 합성 이벤트. 그렸으면 true (전 모습이면 false → 예전 배너 · 이름) */
  private fzFusion(e: Extract<SimEvent, { type: 'fusion' }>): boolean {
    if (!this.fzSlotOn()) return false;
    const c = this.lnChaos!;
    const A = ARMS[e.a];
    const B = ARMS[e.b];
    const col = this.srcCol(e.a, CATEGORY_COLOR[A?.cat ?? 'gun']);
    const pair = `${A?.name ?? ''} + ${B?.name ?? ''}`;
    if (!e.pick) {
      // 카드 없이 처음 해낸 짝 (미리 합친 미리보기 · 겹친 합성): 위 칸 + 그 자리 이름
      this.fzSlot(4, `새 합성 · ${e.name}`, pair, col);
      this.pop(e.x, e.y - 18, e.name, col);
      return true;
    }
    const am = this.fzSnap.get(e.a) ?? c.mountOf(e.a);
    // 받침이 없던 무기 (손공격) 는 날아들지 않고 A 만 튄다
    const bm = this.fzSnap.get(e.b);
    this.fzScenes = this.fzScenes.filter((s) => s.a !== e.a);
    if (am) {
      this.fzScenes.push({
        a: e.a,
        b: e.b,
        t0: this.time,
        ax: am.x,
        ay: am.y,
        bx: bm?.x,
        by: bm?.y,
        bCol: this.srcCol(e.b, CATEGORY_COLOR[B?.cat ?? 'gun']),
        col,
        fresh: (c.fusion.kids.get(e.a)?.length ?? 0) <= 1,
        bits: [],
      });
    }
    this.fzWant = { a: e.a, text: `${reactName(e.b)}!`, sub: `새 합성 · ${e.name}`, name: e.name, pair, col, at: this.time };
    this.fzHide = { root: c.rootOf(e.a), until: this.time + FEEL_F.hideOthers };
    return true;
  }

  /** 반응 이벤트. 다뤘으면 true (전 모습이면 false) */
  private fzReact(e: Extract<SimEvent, { type: 'react' }>): boolean {
    if (!this.fzSlotOn()) return false;
    const c = this.lnChaos!;
    const root = e.src ? c.rootOf(e.src) : '';
    const W = this.fzWant;
    if (W && e.src === W.a && e.text === W.text) {
      // 합성 시연: 고른 짝의 첫 반응은 위 칸에 크게 (몸 색)
      this.fzSlot(4, W.text, W.sub, W.col);
      this.fzWant = null;
      this.fzLast.set(root, this.time);
      return true;
    }
    if (this.fzHidden(root)) return true;
    if (this.fzQueue.length >= 12) this.fzQueue.shift();
    this.fzQueue.push({ root, text: e.text, col: this.srcCol(e.src, e.color), x: e.x, y: e.y - 22, huge: e.text.endsWith('공명!'), at: this.time });
    this.fzFlush();
    return true;
  }

  private fzHidden(root: string): boolean {
    const H = this.fzHide;
    return !!H && H.until > this.time && root !== H.root;
  }

  private fzAlive(q: Pop): boolean {
    return !!q.big && q.t < (q.huge ? 1.6 : 0.8);
  }

  /** 기다리는 반응 이름을 띄울 수 있는 만큼 */
  private fzFlush(): void {
    const P = FEEL_F.pops;
    const now = this.time;
    for (let i = 0; i < this.fzQueue.length; i++) {
      const p = this.fzQueue[i];
      let done = now - p.at > P.wait || this.fzHidden(p.root);
      if (!done) {
        // 같은 이름이 떠 있거나 방금 (P.merge 초 안) 떴으면 그 자리에 ×N 으로 다시 튄다 (새 자리를 안 쓴다)
        const rec = this.fzRecent.get(p.text);
        const on = !!rec && this.pops.includes(rec.pop) && this.fzAlive(rec.pop);
        if (rec && now - rec.at < P.merge && (on || this.pops.filter((q) => this.fzAlive(q)).length < P.max)) {
          rec.n++;
          rec.at = now;
          rec.pop.text = `${p.text} ×${rec.n}`;
          rec.pop.t = 0.05;
          if (!on) {
            const j = this.pops.indexOf(rec.pop);
            if (j >= 0) this.pops.splice(j, 1);
            this.pops.push(rec.pop);
          }
          done = true;
        } else if (now - (this.fzLast.get(p.root) ?? -9) >= P.gap) {
          const vis = this.pops.filter((q) => this.fzAlive(q));
          if (vis.length >= P.max && p.huge) {
            // 공명은 가장 오래된 보통 반응 이름을 밀어낸다
            const old = vis.find((q) => !q.huge);
            if (old) this.pops.splice(this.pops.indexOf(old), 1);
          }
          if (this.pops.filter((q) => this.fzAlive(q)).length < P.max) {
            this.fzShow(p);
            done = true;
          }
        }
      }
      if (done) {
        this.fzQueue.splice(i, 1);
        i--;
      }
    }
  }

  /** 반응 이름 하나를 띄운다: 위 칸 · FEVER 아래로, 떠 있는 이름과 겹치지 않게 아래위로 비킨다 */
  private fzShow(p: FzPend): void {
    const ctx = this.ctx;
    const size = p.huge ? 22 : 17;
    const rise = p.huge ? 14 : 22;
    const box = (text: string, x: number, sz: number) => {
      ctx.font = `900 ${sz}px ${FONT}`;
      const half = ctx.measureText(text).width / 2 + 6;
      return { half, x: half * 2 >= FW ? FW / 2 : clamp(x, half, FW - half) };
    };
    const me = box(`${p.text} ×9`, p.x, size);
    const lo = this.fzTop + size + rise;
    const hi = LINE_Y - 30;
    const others = this.pops
      .filter((q) => this.fzAlive(q))
      .map((q) => {
        const sz = q.huge ? 22 : 17;
        const b = box(q.text, q.x, sz);
        return { x: b.x, half: b.half, y0: q.y - (q.huge ? 14 : 22) - sz, y1: q.y + 4 };
      });
    const hits = (y: number) => others.some((o) => Math.abs(o.x - me.x) < o.half + me.half && y - rise - size < o.y1 && y + 4 > o.y0);
    const y0 = clamp(p.y, lo, Math.max(lo, hi));
    let y = y0;
    for (const dy of [0, 28, -28, 56, -56, 84]) {
      const yy = y0 + dy;
      if (yy < lo || yy > Math.max(lo, hi)) continue;
      if (!hits(yy)) {
        y = yy;
        break;
      }
    }
    const pop: Pop = { x: me.x, y, text: p.text, color: p.col, t: 0, big: true, huge: p.huge };
    this.pops.push(pop);
    if (this.pops.length > 16) this.pops.shift();
    if (this.fzRecent.size > 40) for (const [k, v] of this.fzRecent) if (this.time - v.at > FEEL_F.pops.merge) this.fzRecent.delete(k);
    this.fzRecent.set(p.text, { pop, n: 1, at: this.time });
    this.fzLast.set(p.root, this.time);
  }

  /** drawUnder 의 무기 자리마다: 자리를 기억하고, 변신 장면이면 A 를 눌렀다 튀게 (0 그대로 · 1 그렸음 · 2 변환 걸었음) */
  private fzMount(w: World, id: string, m: { x: number; y: number; wall: number }): number {
    const sn = this.fzSnap.get(id);
    if (sn) {
      sn.x = m.x;
      sn.y = m.y;
      sn.wall = m.wall;
    } else this.fzSnap.set(id, { x: m.x, y: m.y, wall: m.wall });
    if (w.config.fxOld || this.fzScenes.length === 0) return 0;
    const s = this.fzScenes.find((q) => q.a === id);
    if (!s) return 0;
    const S = FEEL_F.scene;
    const t = this.time - s.t0;
    if (t >= S.total) return 0;
    let sx: number;
    let sy: number;
    if (t < S.fly) {
      // B 가 다가오면 살짝 부푼다
      const u = t / S.fly;
      sx = sy = 1 + 0.08 * u * u;
    } else if (t < S.fly + S.squash) {
      // 눌림
      const p = (t - S.fly) / S.squash;
      sx = 1.08 + 0.3 * p;
      sy = 1.08 - 0.43 * p;
    } else if (t < S.fly + S.squash + S.pop) {
      // 튐
      const p = (t - S.fly - S.squash) / S.pop;
      sx = 1.38 - 0.58 * p;
      sy = 0.65 + 0.7 * p;
    } else {
      // 출렁이다 멈춤
      const d = t - S.fly - S.squash - S.pop;
      const k = Math.exp(-d * 7) * Math.cos(d * 20);
      sx = 1 - 0.2 * k;
      sy = 1 + 0.35 * k;
    }
    const ctx = this.ctx;
    const foot = m.y + 10;
    ctx.save();
    ctx.translate(m.x, foot);
    ctx.scale(sx, sy);
    ctx.translate(-m.x, -foot);
    if (t < S.fly && s.fresh) {
      // 처음 합치는 무기는 B 가 닿기 전까지 합치기 전 모습 (안에 든 무기 표시 없이)
      this.fzPlain(w, id, m);
      ctx.restore();
      return 1;
    }
    return 2;
  }

  /** 합치기 전 받침 (고유 색 고리 · 그림 · 레벨 점) */
  private fzPlain(w: World, id: string, m: { x: number; y: number; wall: number }): void {
    const c = w.chaos!;
    const spec = ARMS[id];
    const ctx = this.ctx;
    const col = this.srcCol(id, CATEGORY_COLOR[spec.cat]);
    if (this.srcColors) {
      ctx.beginPath();
      ctx.arc(m.x, m.y, 14.5, 0, TAU);
      ctx.fillStyle = rgba(col, 0.16);
      ctx.fill();
      ctx.strokeStyle = rgba(col, 0.95);
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }
    this.curSrc = id;
    this.themeMount = true;
    const thGun = spec.p.look ? this.themed(spec.emoji) : null;
    if (thGun) this.themedGun(thGun, m.x, m.y, c.aim.get(id) ?? -Math.PI / 2, w.time - (c.firedAt.get(id) ?? -9));
    else if (m.wall !== 0 && spec.p.look) this.gun(spec.p.look, m.x, m.y, c.aim.get(id) ?? -Math.PI / 2, 0, w.time - (c.firedAt.get(id) ?? -9));
    else {
      this.tint = LOOK.flat && this.srcColors ? this.colors.of(id) : null;
      this.icon(spec.emoji, m.x, m.y, 19);
      this.tint = null;
    }
    this.themeMount = false;
    this.curSrc = null;
    // 합치기 전 모습도 받침 레벨 고리 (체감 V) — 전 모습이면 예전 점
    if (!w.config.fxOld) this.lvRing(w, id, m.x, m.y, col);
    else this.pips(m.x, m.y + 12, w.augments.stacks(id));
  }

  /** drawActors 에서 (적 위): 날아드는 B · 몸 색 고리 · 파편, 기다리는 반응 이름 띄우기, 시연 반응이 늦으면 합친 이름 */
  private fzDraw(w: World): void {
    this.fzOn = !w.config.fxOld;
    if (!this.fzOn) return;
    const c = w.chaos!;
    const now = this.time;
    // 반응 이름이 내려올 수 있는 가장 위
    let top: number = FEEL_F.pops.minY;
    if (c.fever > 0) top = Math.max(top, 106);
    const bars = (c.frenzy > 0 ? 1 : 0) + (c.clickFrenzy > 0 ? 1 : 0);
    if (bars) top = Math.max(top, 112 + 18 * bars);
    const nW = c.owned().filter((id) => ARMS[id].cat !== 'passive' && !(c.fusion.mode === 4 && c.fusion.isKid(id))).length;
    top = Math.max(top, 58 + Math.ceil(nW / 9) * 22);
    this.fzTop = top;
    if (this.fzQueue.length) this.fzFlush();
    const W = this.fzWant;
    if (W && now - W.at > FEEL_F.slot.wantSec) {
      this.fzSlot(4, W.name, W.pair, W.col);
      this.fzWant = null;
    }
    if (this.fzScenes.length === 0) return;
    const S = FEEL_F.scene;
    const ctx = this.ctx;
    for (const s of this.fzScenes) {
      const t = now - s.t0;
      if (t < S.fly && s.bx !== undefined && s.by !== undefined) {
        // B 받침이 호를 그리며 A 로 (점점 빨라지며 빨려 든다, 몸 색으로 물든다)
        const bx = s.bx;
        const by = s.by;
        const H = 30 + Math.abs(s.ax - bx) * 0.25;
        const at = (k: number): [number, number] => [bx + (s.ax - bx) * k, by + (s.ay - by) * k - H * Math.sin(Math.PI * k)];
        const u = t / S.fly;
        for (let g = 3; g >= 1; g--) {
          const k = Math.max(0, u - g * 0.09);
          const [x, y] = at(k * k);
          ctx.globalAlpha = (0.22 * (4 - g)) / 3;
          ctx.beginPath();
          ctx.arc(x, y, 7 - g, 0, TAU);
          ctx.fillStyle = s.bCol;
          ctx.fill();
        }
        ctx.globalAlpha = 1;
        const e = u * u;
        const [x, y] = at(e);
        const size = 19 * (1 - 0.3 * e);
        const col = mixHex(s.bCol, s.col, Math.round(e * 4) / 4);
        ctx.beginPath();
        ctx.arc(x, y, size * 0.62, 0, TAU);
        ctx.fillStyle = '#161922';
        ctx.fill();
        ctx.strokeStyle = col;
        ctx.lineWidth = 2;
        ctx.stroke();
        this.tint = LOOK.flat ? col : null;
        this.icon(ARMS[s.b]?.emoji ?? '', x, y, size, false, (s.ax >= bx ? 1 : -1) * e * 2.4);
        this.tint = null;
      }
      if (t >= S.fly) {
        const d = t - S.fly;
        // 몸 색 고리 둘 (단단한 색 + 어두운 테두리)
        const ring = (q: number, r0: number, r1: number, wMax: number) => {
          if (q <= 0 || q >= 1) return;
          const r = r0 + (r1 - r0) * easeOutCubic(q);
          ctx.globalAlpha = 1 - q;
          ctx.beginPath();
          ctx.arc(s.ax, s.ay, r, 0, TAU);
          ctx.strokeStyle = shade(s.col, 0.35);
          ctx.lineWidth = wMax * (1 - q) + 3;
          ctx.stroke();
          ctx.strokeStyle = s.col;
          ctx.lineWidth = wMax * (1 - q) + 1;
          ctx.stroke();
        };
        ring(d / 0.55, 10, 52, 6);
        ring((d - 0.12) / 0.5, 8, 32, 3);
        // 파편: 위쪽으로 튀어 떨어진다
        if (s.bits.length === 0) for (let i = 0; i < 9; i++) s.bits.push({ a: -Math.PI * (0.08 + 0.84 * Math.random()), v: 90 + Math.random() * 90, r: Math.random() * 6 });
        const L = 0.6;
        if (d < L) {
          for (const b of s.bits) {
            const x = s.ax + Math.cos(b.a) * b.v * d;
            const y = s.ay + Math.sin(b.a) * b.v * d + 260 * d * d;
            const z = 3.6 * (1 - d / L) + 0.8;
            ctx.save();
            ctx.translate(x, y);
            ctx.rotate(b.r + d * 9);
            ctx.globalAlpha = 1;
            ctx.fillStyle = shade(s.col, 0.35);
            ctx.fillRect(-z / 2 - 1, -z / 2 - 1, z + 2, z + 2);
            ctx.fillStyle = s.col;
            ctx.fillRect(-z / 2, -z / 2, z, z);
            ctx.restore();
          }
        }
        ctx.globalAlpha = 1;
      }
    }
    this.fzScenes = this.fzScenes.filter((s) => now - s.t0 < S.total);
  }

  /** drawHud 에서: 위 칸 하나 (판 위 41~77px, 단단한 짙은 판 + 그 색 테두리) */
  private fzSlotDraw(): void {
    if (!this.fzSlotOn()) return;
    const now = this.time;
    const S = FEEL_F.slot;
    let b = this.fzCur;
    if (b && now - b.t0 >= b.life) b = this.fzCur = null;
    if (!b && this.fzNext) {
      if (now - this.fzNext.t0 <= S.wait) b = this.fzCur = { ...this.fzNext, t0: now };
      this.fzNext = null;
    }
    if (!b) return;
    const k = now - b.t0;
    const ctx = this.ctx;
    const size = b.prio === 4 ? 20 : b.prio === 3 ? 19 : 17;
    const mainF = (sz: number) => `900 ${sz}px ${FONT}, ${EMOJI_FONT}`;
    ctx.save();
    ctx.font = mainF(size);
    const mw = ctx.measureText(b.text).width;
    const fit = Math.min(1, (FW - 40) / Math.max(1, mw));
    const sz = Math.floor(size * fit);
    ctx.font = `800 10px ${FONT}`;
    const sw = b.sub ? Math.min(FW - 40, ctx.measureText(b.sub).width) : 0;
    const wd = Math.min(FW - 12, Math.max(mw * fit, sw) + 28);
    const h = b.sub ? S.bottom - S.top : 30;
    const cy = (S.top + S.bottom) / 2;
    const pop = k < 0.15 ? 1 + (0.15 - k) * 1.6 : 1;
    ctx.globalAlpha = clamp(Math.min(k / 0.1, (b.life - k) / 0.3), 0, 1);
    ctx.translate(FW / 2, cy);
    ctx.scale(pop, pop);
    const x0 = -wd / 2;
    const y0 = -h / 2;
    const r = 7;
    ctx.beginPath();
    ctx.moveTo(x0 + r, y0);
    ctx.arcTo(x0 + wd, y0, x0 + wd, y0 + h, r);
    ctx.arcTo(x0 + wd, y0 + h, x0, y0 + h, r);
    ctx.arcTo(x0, y0 + h, x0, y0, r);
    ctx.arcTo(x0, y0, x0 + wd, y0, r);
    ctx.closePath();
    ctx.fillStyle = 'rgba(13, 15, 21, 0.92)';
    ctx.fill();
    ctx.strokeStyle = rgba(b.color, 0.95);
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'alphabetic';
    ctx.font = mainF(sz);
    // 한글은 아래로 거의 안 내려간다: 큰 글 바닥 · 작은 글 바닥 (판 안)
    const ty = b.sub ? y0 + 21 : sz * 0.36;
    ctx.lineWidth = 4;
    ctx.lineJoin = 'round';
    ctx.strokeStyle = 'rgba(0, 0, 0, 0.8)';
    ctx.strokeText(b.text, 0, ty);
    ctx.fillStyle = b.color;
    ctx.fillText(b.text, 0, ty);
    if (b.sub) {
      ctx.font = `800 10px ${FONT}`;
      ctx.fillStyle = COLORS.text;
      ctx.fillText(b.sub, 0, -y0 - 4, FW - 40);
    }
    ctx.restore();
  }

  // ─── 체감 (G · 성장): 넘침 선 (sim/feelG.ts) ───
  /** 몫 상한에 걸린 몸의 자리 → 넘침을 받는 무기 자리: 그 몸 색 가는 점선 (몸에서 받는 쪽으로 흐른다), 걸린 동안만 */
  drawSpill(w: World): void {
    const c = w.chaos;
    if (!c || w.config.fxOld || !FEEL_G.showSpill) return;
    const s = c.feelG.spill();
    if (!s) return;
    const from = c.mountOf(s.from);
    const spec = ARMS[s.from];
    if (!from || !spec) return;
    const ctx = this.ctx;
    const col = this.srcCol(s.from, CATEGORY_COLOR[spec.cat]);
    const a = Math.min(0.9, 0.55 + s.k);
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.lineDashOffset = -this.time * 16;
    ctx.lineCap = 'round';
    for (const id of s.to) {
      const m = c.mountOf(id);
      if (!m || m === from) continue;
      // 방어선 위로 둥글게 (받침끼리 붙어 있어도 보이게)
      const lift = 26 + Math.min(30, Math.abs(m.x - from.x) * 0.15);
      const y0 = from.y - 15;
      const y1 = m.y - 15;
      ctx.beginPath();
      ctx.moveTo(from.x, y0);
      ctx.quadraticCurveTo((from.x + m.x) / 2, Math.min(y0, y1) - lift, m.x, y1);
      ctx.strokeStyle = rgba(shade(col, 0.38), 0.6 * a);
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.strokeStyle = rgba(col, a);
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.restore();
  }

  // ─── 개선 explain: 무기를 누르면 어떻게 싸우나 한 줄 (data/fix-explain.ts) ───

  /**
   * 고른 무기 자리 위 작은 카드: 이모지 · 이름 · Lv, 어떻게 싸우나 한 줄, 합친 무기면 안에 든 무기마다 "몸의 순간 → 하는 일".
   * 숫자 · 막대 없음, 단단한 어두운 바탕 + 무기 고유 색 테두리. 판 안 (받침 줄 위), 화면 밖으로 안 나가게. 그렸으면 true
   * (v2 · v3 합성은 문장이 다르므로 예전 정보창)
   */
  private explainCard(w: World, id: string, m: { x: number; y: number }): boolean {
    const c = w.chaos!;
    const spec = ARMS[id];
    const kids = c.fusion.kids.get(id) ?? [];
    if (!spec || (kids.length > 0 && c.fusion.mode !== 4)) return false;
    const ctx = this.ctx;
    const E = EXPLAIN;
    const col = this.srcCol(id, CATEGORY_COLOR[spec.cat]);
    const inner = FW - 2 * E.edge - 2 * E.pad;
    const font = (px: number, wt = 700) => `${wt} ${px}px ${FONT}, ${EMOJI_FONT}`;
    type Seg = { t: string; c: string; wt?: number; opt?: boolean };
    const width = (segs: Seg[], px: number) =>
      segs.reduce((s, g) => {
        ctx.font = font(px, g.wt);
        return s + ctx.measureText(g.t).width;
      }, 0);
    /** 한 줄에 맞춘다: 넘치면 덧붙인 조각(반응 이름)부터 빼고, 글씨를 줄이고, 그래도 넘치면 끝을 … 로 */
    const fit = (segs: Seg[], px: number): { segs: Seg[]; px: number } => {
      let s = segs;
      if (width(s, px) > inner) s = s.filter((g) => !g.opt);
      if (width(s, px) <= inner) return { segs: s, px };
      if (width(s, E.minFont) <= inner) return { segs: s, px: E.minFont };
      const out = s.map((g) => ({ ...g }));
      const last = out[out.length - 1];
      while (last.t.length > 1 && width(out, E.minFont) > inner) last.t = `${last.t.slice(0, -2)}…`;
      return { segs: out, px: E.minFont };
    };
    const lines: { segs: Seg[]; px: number }[] = [];
    // 이름 줄: 합친 무기면 합친 이름 (게임 안 반응 · 이름 글자와 같게)
    lines.push(fit([
      { t: `${spec.emoji} ${kids.length ? fuseName(id, kids[0]) : spec.name}`, c: COLORS.text, wt: 900 },
      { t: `  Lv ${w.augments.stacks(id)}`, c: col, wt: 800 },
    ], E.head));
    lines.push(fit([{ t: howLine(id), c: '#c3c8da' }], E.font));
    // 안에 든 무기: 깊이 먼저, 최대 kidsMax 줄
    const pairs = kidPairs(id, (k) => c.fusion.kids.get(k));
    const ks = pairs.slice(0, E.kidsMax).map(([a, b]) => kidLine(a, b)).filter((k): k is KidLine => !!k);
    for (const k of ks) {
      lines.push(fit([
        { t: `${k.from} ${k.moment}`, c: '#9aa3bf' },
        { t: ' → ', c: col, wt: 900 },
        { t: `${k.emoji} ${k.name} `, c: COLORS.text, wt: 800 },
        { t: k.verb, c: '#c3c8da' },
        ...(k.react ? [{ t: ` · ${k.react}`, c: k.reactColor, wt: 800, opt: true }] : []),
      ], E.font));
    }
    if (pairs.length > ks.length) lines.push({ segs: [{ t: `+${pairs.length - ks.length}`, c: '#9aa3bf', wt: 800 }], px: E.font });
    const wBox = Math.min(FW - 2 * E.edge, Math.max(...lines.map((l) => width(l.segs, l.px))) + 2 * E.pad);
    const hBox = E.pad * 2 + lines.length * E.lineH - 3;
    const bx = clamp(m.x - wBox / 2, E.edge, FW - wBox - E.edge);
    const by = Math.max(E.edge, m.y - E.gap - hBox);
    // 바탕 · 무기 색 테두리 · 무기 자리 쪽 꼭지
    const tipX = clamp(m.x, bx + 10, bx + wBox - 10);
    ctx.beginPath();
    ctx.moveTo(bx, by);
    ctx.lineTo(bx + wBox, by);
    ctx.lineTo(bx + wBox, by + hBox);
    ctx.lineTo(tipX + 6, by + hBox);
    ctx.lineTo(tipX, by + hBox + 6);
    ctx.lineTo(tipX - 6, by + hBox);
    ctx.lineTo(bx, by + hBox);
    ctx.closePath();
    ctx.fillStyle = '#0b0e18';
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.lineWidth = E.border;
    ctx.stroke();
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    lines.forEach((l, i) => {
      let x = bx + E.pad;
      const y = by + E.pad + 9 + i * E.lineH;
      for (const g of l.segs) {
        ctx.font = font(l.px, g.wt);
        ctx.fillStyle = g.c;
        ctx.fillText(g.t, x, y);
        x += ctx.measureText(g.t).width;
      }
    });
    return true;
  }

  // ─── 개선 lvfix ───
  /**
   * 줄기 광선 관통 (sim Chaos.lvRays): 표적 뒤로 꿰뚫은 적이 있으면 줄기를 그 적까지 이어 그리고, 꿰뚫은 적마다 작은 고리.
   * 고치기 전(lvfix) 판은 sim 이 lvRays 를 안 채워 그대로
   */
  private lvfixRay(a: Actor, col: string): void {
    const c = this.lnChaos;
    const r = c?.lvRays.get(a.id);
    if (!c || !r || !a.target) return;
    const age = c.w.time - r.t;
    if (age < 0 || age > LVFIX.pierceShow) return;
    const ctx = this.ctx;
    const f = 1 - (0.5 * age) / LVFIX.pierceShow;
    const dx = a.tx - a.x;
    const dy = a.ty - a.y;
    const d = Math.hypot(dx, dy) || 1;
    ctx.save();
    ctx.globalCompositeOperation = 'source-over';
    if (r.len > d + 2) {
      const ex = a.x + (dx / d) * r.len;
      const ey = a.y + (dy / d) * r.len;
      const wd = Math.max(1.5, a.r * 1.2);
      if (LOOK.flat) this.flatLine(a.tx, a.ty, ex, ey, wd, col, 0.8 * f);
      else {
        ctx.lineCap = 'round';
        ctx.strokeStyle = rgba(col, 0.6 * f);
        ctx.lineWidth = wd;
        ctx.beginPath();
        ctx.moveTo(a.tx, a.ty);
        ctx.lineTo(ex, ey);
        ctx.stroke();
      }
    }
    // 꿰뚫은 적: 어두운 테두리 + 무기 색 고리
    for (let i = 0; i < r.pts.length; i += 2) {
      ctx.beginPath();
      ctx.arc(r.pts[i], r.pts[i + 1], 6 + a.r * 0.5, 0, TAU);
      ctx.strokeStyle = rgba(shade(col, 0.38), 0.85 * f);
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.strokeStyle = rgba(col, f);
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.restore();
  }

  // ─── 개선 ident: 어느 무기 공격인지 판 위 그림으로 (data/fix-ident.ts) ───
  // 고치기 전 모습 (RunConfig.olds 'ident') · 다듬기 전 (fxOld) 이면 아무것도 안 한다. sim 은 읽기만

  private identOn = false;
  private identChaos: Chaos | null = null;
  private identLast = -1;
  private identNow = 0;
  /** 몸(뿌리) → 마지막으로 무언가 낸 sim 시각 (받침 반동) */
  private readonly identFired = new Map<string, number>();
  /** 몸 → 마지막 출처 선 sim 시각 */
  private readonly identLinkAt = new Map<string, number>();
  private identLinks: { x0: number; y0: number; x1: number; y1: number; t0: number; col: string; src?: string }[] = [];

  /** 터짐 불똥 수 (Renderer.onExplosion): 무기 색으로 칠하는 보통 터짐은 하나 덜 (출처 선 · 받침 고리를 더한 만큼 판을 덜 채운다) */
  identBitN(src: string | undefined, chainKills: number, n: number): number {
    return n === 5 && this.identOn && this.srcColors && src && chainKills < IDENT.bitsChainKeep ? n - IDENT.bitsFewer : n;
  }

  /** 터짐 불똥 색 (Renderer.onExplosion): 무기가 낸 짧은 연쇄는 그 무기 색, 긴 연쇄 · 고치기 전은 연쇄 색 그대로 */
  identBits(src: string | undefined, chainKills: number, color: string): string {
    if (!this.identOn || !this.srcColors || !src || chainKills >= IDENT.bitsChainKeep) return color;
    const wc = this.colors.of(src);
    // 무기 색은 연쇄 주황보다 밝은 것이 많아 조금 눌러 (판 밝기 그대로)
    return wc ? shade(wc, IDENT.bitsShade) : color;
  }

  /** drawUnder 맨 앞 (colors.update 바로 뒤): 색 다시 고르기 · 새로 나온 물체 = 그 몸이 쏜 순간 · 떨어진 자리면 출처 선 */
  private identFrame(w: World): void {
    const c = w.chaos!;
    if (this.identChaos !== c) {
      this.identChaos = c;
      this.identLast = -1;
      this.identFired.clear();
      this.identLinkAt.clear();
      this.identLinks = [];
    }
    this.identOn = !w.config.fxOld && !w.isOld('ident');
    this.identNow = w.time;
    let last = this.identLast;
    const groups = new Map<string, Actor[]>();
    for (const a of c.actors) {
      if (a.id <= this.identLast) continue;
      if (a.id > last) last = a.id;
      if (!this.identOn || !a.src || a.kind === 'czone' || a.kind === 'fzone') continue;
      const root = c.rootOf(a.src);
      const cat = ARMS[root]?.cat;
      if (!cat || cat === 'passive' || cat === 'hand') continue;
      let g = groups.get(root);
      if (!g) groups.set(root, (g = []));
      g.push(a);
    }
    this.identLast = last;
    if (!this.identOn) return;
    if (this.srcColors) this.colors.identFix(c);
    const L = IDENT.link;
    this.identLinks = this.identLinks.filter((k) => w.time - k.t0 < L.sec && w.time >= k.t0);
    for (const [root, as] of groups) {
      const m = c.mountOf(root);
      if (!m) continue;
      this.identFired.set(root, w.time);
      // 출처 선: 받침에서 날아가지 않고 먼 곳에 바로 나타나는 것 (하늘 낙하 · 기둥 · 벼락 · 마법진 · 소용돌이 · 얼림)만.
      // 총알 · 포탄 · 던진 것 · 소환수처럼 받침에서 나가는 것, 그것이 맞힌 자리의 고리 · 표식은 안 긋는다 (날아간 길이 보이니까)
      if (!this.srcColors || as.some((a) => Math.hypot(a.x - m.x, a.y - m.y) <= L.far)) continue;
      if (w.time - (this.identLinkAt.get(root) ?? -9) < L.every || this.identLinks.length >= L.max) continue;
      const a = as.find((x) => IDENT_LINK.has(x.kind) && !(x.kind === 'storm' && x.n !== 1));
      const col = this.colors.of(root);
      if (!a || !col) continue;
      const [x1, y1] = this.identSpot(a);
      if (Math.hypot(x1 - m.x, y1 - m.y) <= L.far) continue;
      this.identLinkAt.set(root, w.time);
      this.identLinks.push({ x0: m.x, y0: m.y, x1, y1, t0: w.time, col, src: root });
    }
  }

  /** 출처 선이 가리킬 자리: 떨어지는 것은 떨어질 자리, 기둥은 그 줄 가운데쯤, 나머지는 나타난 자리 */
  private identSpot(a: Actor): [number, number] {
    let x = a.x;
    let y = a.y;
    if (a.kind === 'faller' || a.kind === 'meteor') {
      x = a.tx;
      y = a.ty;
    } else if (a.kind === 'laser') y = a.ty > a.y ? a.ty : LINE_Y * 0.5;
    return [clamp(x, 4, FW - 4), clamp(y, 10, LINE_Y - 6)];
  }

  /** 받침 그리기 앞: 쏜 직후면 무기 색 고리가 번지고, 받침이 짧게 커졌다(아래로 살짝) 돌아온다. 돌려주는 true = 끝에서 ctx.restore() */
  private identMount(w: World, root: string, id: string, m: { x: number; y: number; wall: number }, col: string): boolean {
    if (!this.identOn || root !== id) return false;
    // 벽에 붙은 총 모양 자리는 제 반동 · 총구 불꽃이 있다
    if (m.wall !== 0 && ARMS[root]?.p.look) return false;
    const K = IDENT.kick;
    const age = w.time - (this.identFired.get(root) ?? -9);
    if (age < 0 || age >= K.sec) return false;
    const u = age / K.sec;
    const e = (1 - u) * (1 - u);
    const ctx = this.ctx;
    ctx.beginPath();
    ctx.arc(m.x, m.y, FEEL_V.ring.r + 2 + K.ring * easeOutCubic(u), 0, TAU);
    ctx.strokeStyle = rgba(col, K.alpha * (1 - u));
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.save();
    const s = 1 + K.scale * e;
    ctx.translate(m.x, m.y + K.drop * e);
    ctx.scale(s, s);
    ctx.translate(-m.x, -m.y);
    return true;
  }

  /** 출처 선 (drawUnder 끝, 적 아래): 받침 → 그 자리로 그어졌다가 받침 쪽 끝이 그 자리로 감겨 들어간다 */
  private identDrawLinks(): void {
    if (!this.identOn || !this.identLinks.length) return;
    const L = IDENT.link;
    const ctx = this.ctx;
    for (const k of this.identLinks) {
      ART.skin = this.artOf(k.src);
      const u = (this.identNow - k.t0) / L.sec;
      if (u < 0 || u >= 1) continue;
      const dx = k.x1 - k.x0;
      const dy = k.y1 - k.y0;
      const d = Math.hypot(dx, dy) || 1;
      const s0 = L.from / d;
      const q = s0 + (1 - s0) * (1 - (1 - u) * (1 - u));
      const a = L.alpha * (1 - 0.6 * u);
      // 어두운 테두리 + 그 색 (옅은 속 없이: 광선처럼 보이지 않게 가늘게)
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(k.x0 + dx * q, k.y0 + dy * q);
      ctx.lineTo(k.x1, k.y1);
      ctx.strokeStyle = rgba(shade(k.col, 0.38), 0.8 * a);
      ctx.lineWidth = L.width + 1.6;
      ctx.stroke();
      ctx.strokeStyle = rgba(k.col, a);
      ctx.lineWidth = L.width;
      ctx.stroke();
      ctx.lineCap = 'butt';
      ctx.beginPath();
      ctx.arc(k.x1, k.y1, L.dot, 0, TAU);
      ctx.fillStyle = rgba(k.col, a);
      ctx.fill();
      ctx.strokeStyle = rgba(shade(k.col, 0.38), a);
      ctx.lineWidth = 1;
      ctx.stroke();
    }
  }

  /** 고정 색(합성 반응 · 상태 색 · 갈래 색)으로 그리던 것을 그 몸 색으로 (actor() 에서 actorBody 대신). 맡지 않으면 false */
  private identBody(a: Actor, ctx: CanvasRenderingContext2D): boolean {
    if (!this.identOn || !this.srcColors || !LOOK.flat) return false;
    const wc = this.colors.of(a.src);
    if (!wc) return false;
    // 그 몸 색 쪽으로 (몸 색이 상태 색보다 밝은 것이 많아 조금 눌러: 판 밝기 그대로)
    const mix = (own: string) => mixHex(own, shade(wc, IDENT.toneShade), IDENT.tone);
    const k = clamp(a.t / a.ttl, 0, 1);
    switch (a.kind) {
      case 'ring': {
        // 다듬은 고리 (a.n) 는 이미 무기 색
        if (a.n) return false;
        const f = 1 - k;
        const col = mix(a.emoji ?? '#ffffff');
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (0.7 + 0.3 * k), 0, TAU);
        ctx.strokeStyle = rgba(col, 0.7 * f);
        ctx.lineWidth = 2 * this.lvK;
        ctx.stroke();
        return true;
      }
      case 'mark': {
        const fade = Math.min(1, (a.ttl - a.t) / 0.2);
        ctx.save();
        ctx.translate(a.x, a.y);
        ctx.rotate(this.time * 2);
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = rgba(mix(a.emoji ?? '#ffffff'), 0.8 * fade);
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(0, 0, a.r, 0, TAU);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
        return true;
      }
      case 'soul': {
        // 혼: 번지는 빛 대신 그 몸 색 구슬 + 어두운 테두리
        const r = 2.8 * this.lvK;
        ctx.beginPath();
        ctx.arc(a.x, a.y, r, 0, TAU);
        ctx.fillStyle = mix(a.emoji ?? '#b4a0ff');
        ctx.fill();
        ctx.strokeStyle = shade(wc, 0.38);
        ctx.lineWidth = 1.2;
        ctx.stroke();
        return true;
      }
      case 'frost': {
        const f = 1 - k;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.n * (0.6 + 0.4 * k), 0, TAU);
        ctx.fillStyle = rgba(mix('#9fe8ff'), 0.22 * f);
        ctx.fill();
        ctx.strokeStyle = rgba(mix('#e8fbff'), 0.8 * f);
        ctx.lineWidth = 2;
        ctx.stroke();
        return true;
      }
      case 'open': {
        // 실린 것이 열리는 자리: 조여 드는 고리 (어둡게) · 퍼지는 고리 (밝게), 둘 다 그 몸 색
        const f = 1 - k;
        const col = mix(a.emoji ?? '#ffffff');
        ctx.lineWidth = 3;
        ctx.strokeStyle = rgba(shade(col, 0.6), 0.9 * f);
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (1.8 - 1.2 * k), 0, TAU);
        ctx.stroke();
        ctx.strokeStyle = rgba(col, f);
        ctx.lineWidth = 3.5;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r * (0.2 + 1.2 * Math.sqrt(k)), 0, TAU);
        ctx.stroke();
        return true;
      }
      case 'post': {
        const fade = Math.min(1, (a.ttl - a.t) / 0.3) * Math.min(1, a.t / 0.15);
        ctx.beginPath();
        ctx.ellipse(a.x, a.y + 9, 10, 3.5, 0, 0, TAU);
        ctx.fillStyle = rgba('#000000', 0.35 * fade);
        ctx.fill();
        ctx.beginPath();
        ctx.arc(a.x, a.y, 11, 0, TAU);
        ctx.strokeStyle = rgba(mix(CATEGORY_COLOR.gun), 0.7 * fade);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        this.icon(a.emoji ?? '🔫', a.x, a.y, 16, false, 0, fade);
        return true;
      }
      case 'shell':
      case 'thrown': {
        // 포탄: 어두운 몸 + 그 몸 색 테두리, 포격 조준 고리도 그 몸 색 (전엔 모든 포격이 같은 주황 · 노랑)
        if (a.kind === 'thrown' && a.emoji && ARMS[a.src]?.cat !== 'turret') return false;
        const arty = a.kind === 'thrown' && ARMS[a.src]?.cat === 'turret';
        if (arty) {
          const rr = 18 * (1 - k) + 8;
          ctx.strokeStyle = rgba(mix(CATEGORY_COLOR.turret), 0.35 + 0.4 * k);
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.arc(a.tx, a.ty, rr, 0, TAU);
          ctx.moveTo(a.tx - rr - 4, a.ty);
          ctx.lineTo(a.tx - rr + 4, a.ty);
          ctx.moveTo(a.tx + rr - 4, a.ty);
          ctx.lineTo(a.tx + rr + 4, a.ty);
          ctx.stroke();
        }
        const y = a.y - Math.sin(Math.PI * k) * (a.kind === 'shell' ? 70 : arty ? 130 : 60);
        if (a.emoji) {
          this.icon(a.emoji, a.x, y, 18, false, a.t * 10);
          return true;
        }
        ctx.beginPath();
        ctx.arc(a.x, y, (a.kind === 'shell' ? 4.5 : 5) * this.lvK, 0, TAU);
        ctx.fillStyle = '#20232f';
        ctx.fill();
        ctx.strokeStyle = mix('#ffb347');
        ctx.lineWidth = 1.5;
        ctx.stroke();
        return true;
      }
      case 'cast': {
        // 마법진: 고리 · 눈금 · 별을 그 몸 색으로 (전엔 모든 주문이 같은 보라)
        const f = clamp(a.t / a.ttl, 0, 1);
        const spec = ARMS[a.src];
        const R = (26 + 30 * Math.sqrt(f)) * (a.ttl < CAST_SEC ? 0.55 : 1);
        const rot = this.time * 2.2;
        ctx.save();
        ctx.translate(a.x, a.y);
        ctx.strokeStyle = rgba(mix('#e0b8ff'), 0.5 + 0.5 * f);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(0, 0, R, rot, rot + TAU * f);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(0, 0, R * 0.72, -rot, -rot + TAU);
        ctx.stroke();
        for (let i = 0; i < 12; i++) {
          const g = rot + (i / 12) * TAU;
          ctx.beginPath();
          ctx.moveTo(Math.cos(g) * R * 0.78, Math.sin(g) * R * 0.78);
          ctx.lineTo(Math.cos(g) * R * 0.94, Math.sin(g) * R * 0.94);
          ctx.stroke();
        }
        for (const off of [0, Math.PI]) {
          ctx.beginPath();
          for (let i = 0; i <= 3; i++) {
            const g = -rot * 0.5 + off + (i / 3) * TAU;
            if (i === 0) ctx.moveTo(Math.cos(g) * R * 0.66, Math.sin(g) * R * 0.66);
            else ctx.lineTo(Math.cos(g) * R * 0.66, Math.sin(g) * R * 0.66);
          }
          ctx.stroke();
        }
        ctx.restore();
        if (spec) this.icon(spec.emoji, a.x, a.y, (18 + 10 * f) * (a.ttl < CAST_SEC ? 0.6 : 1));
        return true;
      }
      case 'faller': {
        // 낙하물 그림자 테두리: 전엔 모든 낙하물이 같은 주황 (다듬은 하늘 낙하물 SKY 는 이미 무기 색)
        if (SKY.get(a)) return false;
        const size = a.p?.size ?? 26;
        const near = clamp(1 - (a.ty - a.y) / 600, 0, 1);
        const rr = (a.r || 20) * (0.35 + 0.45 * near);
        ctx.beginPath();
        ctx.ellipse(a.tx, a.ty + 2, rr, rr * 0.42, 0, 0, TAU);
        ctx.fillStyle = rgba('#000000', 0.18 + 0.32 * near);
        ctx.fill();
        ctx.strokeStyle = rgba(mix('#ff7a3c'), 0.3 + 0.45 * near);
        ctx.lineWidth = 1.2;
        ctx.stroke();
        this.icon(a.emoji ?? '☄️', a.x, a.y, size, false, size > 50 ? Math.sin(a.t * 6) * 0.2 : a.t * 4);
        return true;
      }
      case 'bullet': {
        if (a.p?.tracer !== 'flame') return false;
        // 화염: 그 몸 색 불 (전엔 모든 화염이 같은 주황)
        const f = clamp(a.t / a.ttl, 0, 1);
        const s = (8 + f * 18) * this.lvK;
        ctx.globalAlpha = 0.6 * (1 - f);
        ctx.drawImage(this.glow.get(mix(f < 0.4 ? '#ffd36b' : '#ff7a3c')), a.x - s / 2, a.y - s / 2, s, s);
        ctx.globalAlpha = 1;
        return true;
      }
      default:
        return false;
    }
  }

  // ─── 개선 ident2: 고른 순간 그 무기만 또렷하게 · 같은 색 무기에 무늬 (data/fix-ident2.ts) ───
  // 고치기 전 모습 (RunConfig.olds 'ident2') · 다듬기 전 (fxOld) 이면 아무것도 안 한다 (전처럼 upFocus). sim 은 읽기만

  private ident2On = false;
  /**
   * 고른 무기: id · 고른 시각 (그림 시계) · 길이 · 시작 (그 무기가 처음 무언가 낸 그림 시각, 아직이면 -1) · 몸과 안에 든 무기 ·
   * 그 몸 색 · 고른 뒤 그 무기 피해 · 터짐을 봤나 · 다음 카드가 기다리는지 봤나
   */
  private ident2F: { id: string; at: number; sec: number; start: number; team: Set<string> | null; col: string | null; hit: boolean; seen: boolean } | null = null;
  private ident2Alpha = 0;
  private ident2Of: Chaos | null = null;
  /** 적을 막 위에 다시 그리기 (Renderer 가 넣는다: 다른 무기 공격만 옅게, 적은 그대로) */
  ident2Foes: ((w: World) => void) | null = null;

  /** consume 맨 앞: 카드를 고른 순간 (새 무기 · 레벨 업 = augment, 합성 카드 = fusion pick) · 그 무기가 낸 피해 · 터짐 */
  private ident2Note(e: SimEvent): void {
    if (e.type === 'augment') {
      const spec = ARMS[e.id];
      if (spec && !spec.fusion && spec.cat !== 'passive') this.ident2F = { id: e.id, at: this.time, sec: IDENT2.focus.sec, start: -1, team: null, col: null, hit: false, seen: false };
    } else if (e.type === 'fusion' && e.pick) {
      this.ident2F = { id: e.a, at: this.time, sec: IDENT2.focus.fuseSec, start: -1, team: null, col: null, hit: false, seen: false };
    } else if ((e.type === 'hit' || e.type === 'explosion') && e.src && this.ident2F?.team?.has(e.src)) this.ident2F.hit = true;
  }

  /** drawUnder 앞 (identFrame 바로 뒤): 같은 색 무늬 · 고른 무기 집중 (언제 시작 · 얼마나 짙게) */
  private ident2Frame(w: World): void {
    this.ident2On = !w.config.fxOld && !w.isOld('ident2');
    this.ident2Alpha = 0;
    if (!this.ident2On) {
      this.ident2F = null;
      return;
    }
    const c = w.chaos!;
    // 새 판이면 지난 판에서 고른 것은 버린다
    if (this.ident2Of !== c) {
      this.ident2Of = c;
      this.ident2F = null;
    }
    if (this.srcColors && this.identOn) this.colors.ident2Mark();
    // 전 모습의 레벨 업 집중 (판 물체만 옅게) 대신
    this.upFocus = null;
    const f = this.ident2F;
    if (!f) return;
    const F = IDENT2.focus;
    if (!f.seen) {
      f.seen = true;
      // 고르자마자 또 카드가 기다리면 (곧 덮이니까) 안 한다: 마지막에 고른 무기만
      if (w.phase === 'choosing' || w.pendingOffers > 0 || c.lv(f.id) <= 0) {
        this.ident2F = null;
        return;
      }
    }
    if (c.selected && c.selected.until > w.time) return;
    const root = c.rootOf(f.id);
    const team = new Set<string>();
    const add = (id: string) => {
      team.add(id);
      for (const k of c.fusion.kids.get(id) ?? []) add(k);
    };
    add(root);
    f.team = team;
    f.col = this.srcCol(root, CATEGORY_COLOR[ARMS[root]?.cat ?? 'gun']);
    const now = this.time;
    if (f.start < 0) {
      // 그 무기가 무언가 낸 때부터 (새 무기는 처음 한 번 0.8초 안, 레벨 업 · 합성은 바로 쏜다). 기다려도 안 쏘면 (손 · 사거리 밖) 그만
      if (f.hit || c.actors.some((a) => a.t >= 0 && team.has(a.src))) f.start = now;
      else if (now - f.at > F.wait) {
        this.ident2F = null;
        return;
      }
    }
    if (f.start < 0) return;
    const u = now - f.start;
    if (u >= f.sec) {
      this.ident2F = null;
      return;
    }
    this.ident2Alpha = F.veil * clamp(u / F.in, 0, 1) * clamp((f.sec - u) / F.fade, 0, 1);
  }

  /** Renderer 가 읽는다: 같은 색 무늬를 그리나 (터짐 고리 · 불똥) */
  get ident2Live(): boolean {
    return this.ident2On && this.srcColors && LOOK.flat;
  }

  /** Renderer 가 읽는다: 집중 중이면 그 몸 · 안에 든 무기 · 몸 색 · 막 짙기 (아니면 null) */
  ident2Focus(): { team: Set<string>; col: string; alpha: number } | null {
    const f = this.ident2F;
    if (!this.ident2On || !f || !f.team || !f.col || this.ident2Alpha <= 0) return null;
    return { team: f.team, col: f.col, alpha: this.ident2Alpha };
  }

  /**
   * drawActors 끝 (눌러 고른 정보창 · 레벨 업 글 · 합성 장면 · 반응 이름 앞): 판 위 · 받침 줄에 어두운 막 (그 무기 받침만 구멍) →
   * 그 무기 물체를 막 위에 다시 → 받침에 고리 · 위에 작은 화살표. 터짐 고리 · 불똥 · 숫자 · 장판은 Renderer 가 (ident2Pre)
   */
  private ident2Veil(w: World): void {
    const f = this.ident2Focus();
    if (!f) return;
    const c = w.chaos!;
    const ctx = this.ctx;
    const F = IDENT2.focus;
    const k = f.alpha / F.veil;
    const root = c.rootOf(this.ident2F!.id);
    const m = c.mountOf(root);
    ctx.fillStyle = rgba('#05060c', f.alpha);
    ctx.fillRect(0, 0, FW, LINE_Y);
    ctx.beginPath();
    ctx.rect(0, LINE_Y, FW, FH - LINE_Y);
    if (m) ctx.arc(m.x, m.y, F.hole, 0, TAU, true);
    ctx.fillStyle = rgba('#05060c', F.strip * k);
    ctx.fill('evenodd');
    this.ident2Foes?.(w);
    const mine: Actor[] = [];
    const bt = this.batching;
    this.batching = true; // 막 위에 다시 그리는 건 모으지 않고 바로
    for (const a of c.actors) {
      if (a.t < 0 || !f.team.has(a.src)) continue;
      this.actor(a, ctx);
      if (IDENT2_TAG.has(a.kind) && a.y < LINE_Y) mine.push(a);
    }
    this.batching = bt;
    // 작은 것 (탄 · 던진 것 · 소환수 …) 은 둘레에 몸 색 고리: 작은 탄 하나도 "이게 그거" 로 보이게 (새로 나온 것부터 tag.max 개)
    const T = F.tag;
    mine.sort((x, y) => y.id - x.id);
    for (const a of mine.slice(0, T.max)) {
      ctx.beginPath();
      ctx.arc(a.x, a.y, T.r + Math.min(10, a.r || 0), 0, TAU);
      ctx.strokeStyle = rgba(shade(f.col, 0.38), 0.8 * k);
      ctx.lineWidth = T.w + 1.6;
      ctx.stroke();
      ctx.strokeStyle = rgba(f.col, 0.9 * k);
      ctx.lineWidth = T.w;
      ctx.stroke();
    }
    if (!m) return;
    // 받침: 몸 색 고리가 숨 쉬듯 (단단한 색 + 어두운 테두리), 위에 작은 화살표 (판 쪽을 가리키지 않게 받침을 향해)
    const u = this.time - this.ident2F!.start;
    const P = F.pulse;
    const q = (u % P.gap) / P.gap;
    const r = P.r0 + (P.r1 - P.r0) * 0.25 * (1 - Math.cos(q * TAU));
    for (const [lw, cc] of [[P.w + 2, shade(f.col, 0.38)], [P.w, f.col]] as const) {
      ctx.beginPath();
      ctx.arc(m.x, m.y, r, 0, TAU);
      ctx.strokeStyle = rgba(cc, 0.95 * k);
      ctx.lineWidth = lw;
      ctx.stroke();
    }
    const A = F.arrow;
    const ay = m.y - A.y - 2 * Math.sin(u * 9);
    ctx.beginPath();
    ctx.moveTo(m.x - A.size, ay - A.size);
    ctx.lineTo(m.x + A.size, ay - A.size);
    ctx.lineTo(m.x, ay + A.size * 0.4);
    ctx.closePath();
    ctx.fillStyle = rgba(f.col, k);
    ctx.fill();
    ctx.strokeStyle = rgba(shade(f.col, 0.38), k);
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }

  /** actor() 끝: 같은 색을 나중에 받은 무기가 낸 고리 (손 무기 칼선 · 불 고리 …) 에도 터짐 고리와 같은 점선 */
  private ident2Ring(a: Actor, ctx: CanvasRenderingContext2D): void {
    if (a.kind !== 'ring' || (a.n && a.n !== RING.shock) || !this.ident2Live) return;
    const col = this.colors.of(a.src);
    const mk = col ? identMark(col) : 0;
    if (!mk || !col) return;
    let R: number;
    let al: number;
    let lw: number;
    if (a.n === RING.shock) {
      // 충격 (손 탭): 앞 고리에만 (areaRing 과 같은 크기)
      const u = clamp(a.t / (TAPFX.ring - TAPFX.gap), 0, 1);
      R = a.r * (0.25 + 0.95 * easeOutCubic(u));
      al = 0.95 * (1 - u);
      lw = (4.5 * (1 - u) + 0.8) * this.lvK;
    } else {
      const k = clamp(a.t / a.ttl, 0, 1);
      R = a.r * (0.7 + 0.3 * k);
      al = 0.8 * (1 - k);
      lw = 2 * this.lvK;
    }
    if (al <= 0.02) return;
    ctx.setLineDash(IDENT2.mark.dash[mk] as number[]);
    ctx.beginPath();
    ctx.arc(a.x, a.y, R, 0, TAU);
    ctx.strokeStyle = rgba(shade(col, IDENT2.mark.gapShade), al);
    ctx.lineWidth = lw + 0.6;
    ctx.stroke();
    ctx.setLineDash([]);
  }

  /** drawUnder 끝: 같은 색을 나중에 받은 무기의 받침 고리에 무늬 (터짐 고리 · 불똥과 같은 점선) */
  private ident2Mounts(w: World): void {
    if (!this.ident2On || !this.srcColors || !LOOK.flat) return;
    const c = w.chaos!;
    const ctx = this.ctx;
    const R = FEEL_V.ring;
    for (const { id, m } of c.allMounts()) {
      if (c.rootOf(id) !== id) continue;
      const col = this.colors.of(id);
      const mk = col ? identMark(col) : 0;
      if (!mk || !col) continue;
      ctx.setLineDash(IDENT2.mark.mountDash[mk] as number[]);
      ctx.beginPath();
      ctx.arc(m.x, m.y, R.r, 0, TAU);
      ctx.strokeStyle = shade(col, IDENT2.mark.gapShade);
      ctx.lineWidth = R.w + 0.6;
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }
}

/** 개선 ident2: 고른 무기 집중 중 둘레 고리를 두르는 작은 물체 */
const IDENT2_TAG: ReadonlySet<string> = new Set(['bullet', 'thrown', 'tossed', 'shell', 'banana', 'fireball', 'walker', 'stamp', 'drone', 'saw', 'swarm', 'soul', 'faller', 'meteor', 'trap', 'post']);

/** 개선 ident: 출처 선을 긋는 것 (받침에서 날아가지 않고 먼 곳에 바로 나타나는 공격: 하늘 낙하 · 기둥 · 벼락 · 마법진 · 소용돌이 · 얼림) */
const IDENT_LINK: ReadonlySet<string> = new Set(['faller', 'meteor', 'laser', 'cast', 'storm', 'vortex', 'frost']);

/** 체감 (V): 레벨 = 크기에 드는 물체 (data/feel-v.ts lvSize) */
/** 미리보기 읽힘: 줄여 그리지 않는 것 (유닛은 몸 크기 그대로, 빔 · 레이저 · 줄은 끝점이 있어서) */
const NO_FX_SCALE: ReadonlySet<string> = new Set(['walker', 'stamp', 'soldier', 'dino', 'cow', 'sheep', 'donkey', 'train', 'beam', 'laser', 'ray', 'tether', 'open', 'post', 'czone', 'fzone', 'mark']);
/** 미리보기 읽힘: 합친 몸 밖 무기 그림 크기 */
export const FOCUS_DIM = 0.6;
/** 읽힘 3: 테두리를 안 그리는 것 (줄 · 안 그리는 구역 · 표시 · 넓게 칠한 범위: 테두리가 덩어리로 번진다) */
const NO_OUTLINE: ReadonlySet<string> = new Set(['beam', 'laser', 'ray', 'tether', 'open', 'post', 'czone', 'fzone', 'mark', 'chill', 'frost', 'vortex', 'storm', 'ring', 'bubble']);
/** 읽힘 3: 테두리 실루엣을 미는 여덟 방향 (대각은 0.7) */
const OUTLINE_DIRS: readonly [number, number][] = [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]];
/** 읽힘 2: 보조 무기 그림 (채도 · 밝기 낮게, 조금 비침) */
const TIER_FILTER = 'saturate(0.3) brightness(0.72) opacity(0.75)';
const LV_KINDS: ReadonlySet<string> = new Set(['bullet', 'thrown', 'tossed', 'shell', 'banana', 'bananaBit', 'fireball', 'walker', 'stamp', 'drone', 'saw', 'swarm', 'soul', 'faller', 'meteor', 'sweep', 'trap', 'post', 'ring']);

/** 다듬은 낙하물 · 벼락을 지난 그림에서 본 모습 (look 0 = 벼락) */
interface SkySeen {
  x: number;
  y: number;
  r: number;
  look: number;
  emoji: string;
  size: number;
  col: string;
  eta: number;
  vx: number;
  src?: string;
}
interface SkyFx extends SkySeen {
  t0: number;
  dust: { a: number; s: number }[];
}

/** 체감 F: 변신 장면 하나 (A · B 자리는 합치기 전 프레임, bCol = 합치기 전 B 색, col = 몸 색) */
interface FzScene {
  a: string;
  b: string;
  t0: number;
  ax: number;
  ay: number;
  bx?: number;
  by?: number;
  bCol: string;
  col: string;
  /** 처음 합치는 무기 (B 가 닿기 전까지 합치기 전 모습) */
  fresh: boolean;
  bits: { a: number; v: number; r: number }[];
}
/** 체감 F: 위 칸 글 (prio 합성 4 > 보스 3 > 웨이브 2 > 마법 · 난입 1) */
interface FzBanner {
  prio: number;
  text: string;
  sub: string;
  color: string;
  t0: number;
  life: number;
}
/** 체감 F: 기다리는 반응 이름 */
interface FzPend {
  root: string;
  text: string;
  col: string;
  x: number;
  y: number;
  huge: boolean;
  at: number;
}
