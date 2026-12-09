import { WALL } from '../data/wall';
import { BALANCE } from '../data/balance';
import { ARMS, CATEGORY_COLOR } from '../data/chaos';
import { getEnemyDef } from '../data/lookup';
import type { EnemyShape } from '../data/enemies';
import { TAU, clamp, easeOutCubic } from '../core/math';
import type { SimEvent } from '../sim/events';
import type { Enemy } from '../sim/types';
import type { World } from '../sim/World';
import { Bolts, DamageNumbers, GlowCache, Particles, Puffs, Rings, Shake } from './fx/effects';
import { elemOf } from './elemColor';
import { PATCH_FX, ZONE_FX } from '../data/fx-artfx';
import { drawFireRing, drawPatch, drawZoneOverlay, type FxZone } from './fx/weaponFx';
import { ATK_ART } from './fx/atkArt';
import { FX_ART, FxArtLayer, fxImg } from './fx/fxArt';
import { MARK, MARK_K, TOON, decal, installToonHooks, stepA } from './fx/toon';
import { ExpDraw } from './expDraw';
import { HpBars } from './hpBars';
import { type CdLook, ChaosDraw, FOCUS_DIM, OUTLINE_PX, type WireLook } from './chaosDraw';
import { SigFx } from './fx/sigFx';
import { NapalmFx } from './fx/napalmFx';
import type { ThemeSet } from './themeSprites';
import type { UnitLook } from './unitLook';
import { nowUi, type ScreenLook } from './screen/screenLook';
import { CHAIN_COLORS, COLORS, PAIR_COLORS, chainColor, rgba, LOOK, mixHex, shade } from './palette';
import { NUMS, ZONE } from '../data/fx-area';
import type { Zone } from '../sim/types';
// 체감 (V)
import { FEEL_V } from '../data/feel-v';
// 개선 punch
import { PUNCH, punchOnFor } from '../data/fix-punch';
import { Punch } from '../feedback/Punch';
// 개선 tension
import { TENSION, tensionOnFor } from '../data/fix-tension';
import { Tension, type TensionCue } from '../feedback/Tension';
// 개선 ident2
import { IDENT2 } from '../data/fix-ident2';
import { IDENT } from '../data/fix-ident';
import { identMark } from './weaponColors';

const FW = BALANCE.field.width;
const FH = BALANCE.field.height;
const LINE_Y = BALANCE.field.defenseLineY;
const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans KR", sans-serif';
/** 한 프레임에 새로 만들 수 있는 파티클 상한 (기획서: 파티클 상한) */
const PARTICLE_BUDGET_PER_FRAME = 220;

export interface Viewport {
  left: number;
  top: number;
  width: number;
  height: number;
  scale: number;
}

/**
 * Canvas2D 렌더러. sim 상태를 읽어서 그리기만 한다 (sim 을 바꾸지 않음).
 * 일회성 연출(폭발 링, 파티클, 숫자, 흔들림)은 consume(events) 로 받은 이벤트에서 만든다.
 *
 * 성능 메모: 지금은 Canvas2D + 글로우 스프라이트 + 가산 합성. 실기기에서 후반 프레임이 부족하면
 * 이 클래스만 WebGL(PixiJS 등)로 교체하면 된다. sim·UI 는 렌더러를 모른다.
 */
export class Renderer {
  private readonly ctx: CanvasRenderingContext2D;
  private dpr = 1;
  private scale = 1;
  private ox = 0;
  private oy = 0;
  private bg: HTMLCanvasElement | null = null;

  private readonly glow = new GlowCache();
  private readonly rings = new Rings(280);
  private readonly particles = new Particles(1400);
  private readonly numbers = new DamageNumbers(48);
  private readonly bolts = new Bolts(64);
  /** 셀 폭발 송이 (LOOK.toon 일 때만 쓴다) */
  private readonly puffs = new Puffs(140);
  /** 그림체로 구운 폭발 · 고리 (fx/fxArt.ts, 꼬리표 fxart): 그림 c11 판에서 무기가 낸 폭발은 이것으로 */
  private readonly fxArt = new FxArtLayer();
  /** 지난 그리기에서 구운 연출이 켜져 있었나 (consume 은 world 없이 불려서) */
  private fxLive = false;
  private readonly shake = new Shake();
  private readonly expFx: ExpDraw;
  private readonly chaosFx: ChaosDraw;
  /** 개선 sig: 무기 맛 표시 (fx/sigFx.ts) */
  private readonly sigFx: SigFx;
  /** 개선 ulook: 네이팜 폭격기 · 불 웅덩이 (fx/napalmFx.ts) */
  private readonly napalmFx: NapalmFx;
  /** 무기마다 고유 색 (src/render/weaponColors.ts). 끄면 갈래 색 */
  get srcColors(): boolean {
    return this.chaosFx.srcColors;
  }
  set srcColors(on: boolean) {
    this.chaosFx.srcColors = on;
  }
  /** 쿨타임 보이는 법 (chaosDraw.ts CdLook, 시안 cd-chip) */
  /** 미리보기 읽힘 (12-06): 무기 그림 · 터짐 크기 배율, 합친 몸만 또렷 (ChaosDraw.fxScale · focusFused), 공격 · 범위 선 두께 배율. 게임은 1 · false · 1 */
  setReadab(fxScale: number, focusFused: boolean, lineK = 1, o: ReadabMore = {}): void {
    this.chaosFx.fxScale = fxScale;
    this.chaosFx.focusFused = focusFused;
    this.chaosFx.tierDim = !!o.tierDim;
    this.lineK = lineK;
    this.rings.lifeK = o.ringLife ?? 1;
    this.mainNums = !!o.mainNums;
    this.noAdd = !!o.noAdd;
    this.chaosFx.outline = o.outline ?? OUTLINE_PX;
    this.markK = o.markK ?? MARK_K;
  }
  /** 읽힘 2: 터짐 고리 · 불똥 · 번개를 더해 밝히지 않고 덮어 그린다 */
  private noAdd = false;
  /** 읽힘 2 (리서치 12-06): 합친 몸 밖 무기는 치명타 아닌 피해 숫자를 안 띄운다 */
  private mainNums = false;
  /** 읽힘: 이 캔버스의 선 두께에 lwK 를 곱한다 (판 · 무기마다 모아 그리는 장) */
  private lwHook(ctx: CanvasRenderingContext2D): void {
    const lw = Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype, 'lineWidth');
    if (!lw?.get || !lw.set) return;
    const self = this;
    Object.defineProperty(ctx, 'lineWidth', {
      configurable: true,
      get(this: CanvasRenderingContext2D) {
        return lw.get!.call(this) / (self.lwK * (MARK.on ? self.markK : 1));
      },
      set(this: CanvasRenderingContext2D, v: number) {
        lw.set!.call(this, v * self.lwK * (MARK.on ? self.markK : 1));
      },
    });
  }
  /** 공격 · 범위 · 고리 선 두께 배율 (setReadab) */
  private lineK = 1;
  /** 읽힘 4: 공격 자리 표시 원 (decal · chevron) 선 두께 배율 */
  private markK = MARK_K;
  /** 지금 곱하는 선 두께 (그 구간에서만 lineK) */
  private lwK = 1;

  /** 미리보기 읽힘: 터짐 반경을 줄인 이벤트 (그대로면 같은 것) */
  private readabEv(e: SimEvent): SimEvent {
    const r = (e as { radius?: number }).radius;
    if (typeof r !== 'number') return e;
    const k = this.chaosFx.fxScale * (this.chaosFx.focusFused && this.chaosFx.dimmed((e as { src?: string }).src) ? FOCUS_DIM : 1);
    return k === 1 ? e : ({ ...e, radius: r * k } as SimEvent);
  }

  /** 그림체 무늬 표시 (시안 motif) */
  get motif(): boolean {
    return this.chaosFx.motif;
  }
  set motif(v: boolean) {
    this.chaosFx.motif = v;
  }
  get cdLook(): CdLook {
    return this.chaosFx.cdLook;
  }
  set cdLook(v: CdLook) {
    this.chaosFx.cdLook = v;
  }
  /** 배선 이음 보이는 법 (시안 wire-look) */
  set wireLook(v: WireLook) {
    this.chaosFx.wireLook = v;
  }
  /** 무기 테마 그림 (12-01 시안 미리보기, themeSprites.ts). null 이면 지금 그림 */
  get theme(): ThemeSet | null {
    return this.chaosFx.theme;
  }
  set theme(t: ThemeSet | null) {
    this.chaosFx.theme = t;
  }
  /** 적 머리 위 체력 바 (hpBars.ts): 맞은 적만 · 깎인 조각이 남았다 줄어든다 */
  hpBars = false;
  private hpBar = new HpBars();
  /** 판 화면 시안 (12-07 screen, screen/screenLook.ts): 바닥 (판 밖 빈칸까지) · 적 그림 · 방어선 · 아래 칸 · 위 HUD 한 벌. null 이면 지금 그대로 */
  private scr: ScreenLook | null = null;
  get screen(): ScreenLook | null {
    return this.scr;
  }
  set screen(s: ScreenLook | null) {
    this.scr = s;
    this.bg = null;
    this.chaosFx.hintY = s?.hintY ?? 600;
    this.chaosFx.mountBand = !s;
    this.expFx.tagOff = !!s;
  }
  /** 시안에서만: DOM 단추 (일시정지 · 실험 · 배속) 를 판에 그려 자리 · 결을 보인다 */
  mockUi = false;
  /** 걷고 달리는 유닛을 도형 + 쥔 무기로 · 안 튀게 (unitLook.ts). null 이면 지금 그대로 */
  get units(): UnitLook | null {
    return this.chaosFx.units;
  }
  set units(u: UnitLook | null) {
    this.chaosFx.units = u;
  }
  private particleBudget = PARTICLE_BUDGET_PER_FRAME;
  /** 네온 빼기 (palette.ts LOOK.flat). 끄면 예전 네온 */
  flat = true;
  /** 셀 연출 (palette.ts LOOK.toon, 12-03 c9 셀 그림 시안). 켜면 flat 도 켠 것처럼. 게임 기본은 끔 */
  toon = false;
  private bgFlat: string | null = null;

  private edge = 0;
  private edgeColor: string = CHAIN_COLORS[CHAIN_COLORS.length - 1];
  private leakFlash = 0;
  /** 벽 (RunConfig.wall): 맞은 자리 번쩍 · 떨어지는 부스러기 */
  private wallHits: { x: number; t: number; big: boolean }[] = [];
  private wallChips: { x: number; y: number; vx: number; vy: number; t: number }[] = [];
  private whiteFlash = 0;
  private levelFlash = 0;
  /** 연쇄 환급 직후 게이지가 반짝이는 정도 (1 → 0) */
  private refundFlash = 0;
  /** 게이지 가득 찼을 때 깜빡임용 시계 */
  private hudTime = 0;
  /** 피해 배율이 오른 직후 커졌다 돌아오는 정도 (1 → 0) */
  private multPop = 0;
  private banner: { text: string; sub: string; color: string; t: number; life: number } | null = null;
  private chainShown = 0;
  private chainPop = 0;
  private chainResult = { kills: 0, links: 0, t: 0 };
  private ambientTimer = 0;

  /**
   * fit: 그릴 크기(CSS px). 없으면 창 전체. 연출 미리보기(tools/showcase)는 카드 안 캔버스 크기를 준다
   */
  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly fit: () => { w: number; h: number } = () => ({ w: window.innerWidth, h: window.innerHeight }),
  ) {
    const ctx = canvas.getContext('2d', { alpha: false });
    if (!ctx) throw new Error('Canvas2D 를 쓸 수 없습니다');
    // 네온 빼기: 더해 밝히기('lighter')를 보통 겹치기로 (그리는 곳 수십 군데를 한 곳에서). LOOK.flat 일 때만
    const gco = Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype, 'globalCompositeOperation');
    // 같은 캔버스에 렌더러를 다시 만들면(미리보기 카드가 화면 밖에 나갔다 돌아옴) 이미 걸려 있다 → 다시 걸지 않는다
    if (gco?.get && gco.set && !Object.getOwnPropertyDescriptor(ctx, 'globalCompositeOperation')) {
      Object.defineProperty(ctx, 'globalCompositeOperation', {
        configurable: true,
        get: () => gco.get!.call(ctx),
        set: (v: GlobalCompositeOperation) => gco.set!.call(ctx, LOOK.flat && v === 'lighter' ? 'source-over' : v),
      });
    }
    const sb = Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype, 'shadowBlur');
    if (sb?.get && sb.set && !Object.getOwnPropertyDescriptor(ctx, 'shadowBlur')) {
      Object.defineProperty(ctx, 'shadowBlur', {
        configurable: true,
        get: () => sb.get!.call(ctx),
        set: (v: number) => sb.set!.call(ctx, LOOK.flat ? 0 : v),
      });
    }
    // 셀 연출 갈고리 (LOOK.toon && TOON.ink 일 때만 하는 일이 있다, fx/toon.ts)
    installToonHooks(ctx);
    // 읽힘 (12-06): 공격 · 범위 · 고리를 그리는 동안만 선 두께에 lwK 를 곱한다 (적 · 숫자 · HUD 는 그대로)
    this.lwHook(ctx);
    this.ctx = ctx;
    this.expFx = new ExpDraw(ctx, this.glow);
    this.chaosFx = new ChaosDraw(ctx, this.glow);
    this.chaosFx.prepLayer = (c) => this.lwHook(c);
    this.sigFx = new SigFx(ctx, (src, fb) => this.chaosFx.srcCol(src, fb));
    this.napalmFx = new NapalmFx(ctx, () => FW);
    this.resize();
  }

  // ─── 화면 맞춤 ─────────────────────────────────────────────

  resize(): void {
    this.dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    const { w, h } = this.fit();
    this.canvas.width = Math.round(w * this.dpr);
    this.canvas.height = Math.round(h * this.dpr);
    this.scale = Math.min(w / FW, h / FH);
    this.ox = (w - FW * this.scale) / 2;
    this.oy = (h - FH * this.scale) / 2;
    this.bg = null;
  }

  viewport(): Viewport {
    return { left: this.ox, top: this.oy, width: FW * this.scale, height: FH * this.scale, scale: this.scale };
  }

  toLogical(clientX: number, clientY: number): { x: number; y: number } {
    const rect = this.canvas.getBoundingClientRect();
    return { x: (clientX - rect.left - this.ox) / this.scale, y: (clientY - rect.top - this.oy) / this.scale };
  }

  reset(): void {
    this.rings.clear();
    this.puffs.clear();
    this.fxArt.clear();
    this.particles.clear();
    this.numbers.clear();
    this.small.length = 0;
    this.bolts.clear();
    this.expFx.reset();
    this.chaosFx.reset();
    this.sigFx.reset();
    this.napalmFx.reset();
    this.shake.trauma = 0;
    this.edge = this.leakFlash = this.whiteFlash = this.levelFlash = this.refundFlash = this.multPop = 0;
    this.banner = null;
    this.chainShown = this.chainPop = 0;
    this.chainResult = { kills: 0, links: 0, t: 0 };
    this.punchReset();
    this.tensionReset();
  }

  /** 슬로모션과 함께 화면 가장자리 발광 */
  edgeFlash(chainKills: number): void {
    this.edge = 1;
    this.edgeColor = chainColor(chainKills);
  }

  // ─── 이벤트 → 연출 ─────────────────────────────────────────

  consume(events: readonly SimEvent[]): void {
    // 미리보기는 한 쪽에 판이 여럿이라 (FX_ART 는 함께 씀) 이 판 값으로
    FX_ART.on = this.fxLive;
    for (const e0 of events) {
      const e = this.readabEv(e0);
      this.punchNote(e);
      this.tensionNote(e);
      this.expFx.consume(e);
      this.chaosFx.consume(e);
      this.sigFx.consume(e);
      this.napalmFx.consume(e);
      switch (e.type) {
        case 'explosion':
          this.onExplosion(e);
          break;
        case 'hit': {
          this.feelNoteHit(e);
          // 도파민 모드: 낸 무기 갈래 색 (흰색과 반쯤 섞어 읽히게). 합친 무기는 안에 든 무기의 피해가 그 갈래 색으로
          const col = e.src && ARMS[e.src] ? tint(this.chaosFx.srcCol(e.src, CATEGORY_COLOR[ARMS[e.src].cat])) : '';
          // 작은 피해 (장판 · 줄기 · 떼 …) 는 같은 무기 · 거의 같은 자리끼리 모아 NUMS.window 초에 숫자 하나 (무기 다듬기 2차)
          if (this.mainNums && !e.crit && this.chaosFx.dimmed(e.src)) break;
          // 개선 dmgnum: 이미 쓰러진 적을 또 친 0 은 안 띄운다
          if (e.amount < 0.05) break;
          if (this.smallHit > 0 && e.src && !e.crit && e.amount < this.smallHit) this.addSmall(e.src, e.x, e.y - 8, e.amount, col);
          else this.numbers.add(e.x, e.y - 8, e.amount, e.crit, col, this.feelNumSize(e.amount, e.src));
          break;
        }
        case 'kill': {
          if (this.punchOn) break;
          const def = getEnemyDef(e.kind);
          this.burst(e.x, e.y, e.boss ? 40 : 6, def.color, 40, e.boss ? 260 : 150, 0.45);
          break;
        }
        case 'shieldBreak':
          this.rings.add(e.x, e.y, 8, 24, '#3cf0e0', 0.25, 2);
          this.burst(e.x, e.y, 6, '#3cf0e0', 60, 160, 0.3);
          break;
        case 'dryTap':
          this.rings.add(e.x, e.y, 4, 16, '#555a70', 0.2, 1.5);
          break;
        case 'leak':
          this.leakFlash = 1;
          this.shake.add(0.35);
          break;
        case 'wallHit': {
          // 벽: 맞은 자리만 번쩍 + 부스러기 (화면 전체 번쩍은 세게 맞을 때만)
          const big = e.damage >= WALL.perLeak * 2.5;
          this.wallHits.push({ x: e.x, t: 0, big });
          if (this.wallHits.length > 24) this.wallHits.shift();
          for (let i = 0; i < (big ? 6 : 3); i++) this.wallChips.push({ x: e.x + (Math.random() - 0.5) * 14, y: LINE_Y - 4, vx: (Math.random() - 0.5) * 70, vy: -40 - Math.random() * 60, t: 0 });
          if (this.wallChips.length > 60) this.wallChips.splice(0, this.wallChips.length - 60);
          this.shake.add(big ? 0.3 : 0.08);
          if (big) this.leakFlash = Math.max(this.leakFlash, 0.6);
          break;
        }
        case 'bolt':
          this.bolts.add(e.x1, e.y1, e.x2, e.y2, e.kind === 'lightning' ? '#9fe8ff' : '#ffd36b', e.kind === 'lightning' ? 0.22 : 0.12);
          break;
        case 'chainEnd':
          if (e.kills >= 5) this.chainResult = { kills: e.kills, links: e.links, t: 1 };
          break;
        case 'wave':
          this.showBanner(`WAVE ${e.wave}`, '', COLORS.text);
          break;
        case 'bossSpawn':
          this.showBanner(e.final ? 'FINAL BOSS' : 'BOSS', getEnemyDef(e.id).boss?.title ?? '', COLORS.boss);
          this.shake.add(0.3);
          break;
        case 'bossSummon':
          this.rings.add(e.x, e.y, 10, 60, '#ffe14d', 0.4, 2);
          break;
        case 'bossKill':
          this.shake.add(0.9);
          this.whiteFlash = 1;
          this.showBanner(e.final ? 'CLEAR' : 'BOSS DOWN', '', COLORS.gold);
          break;
        case 'levelUp':
          this.levelFlash = 1;
          break;
        case 'mult':
          this.multPop = 1;
          break;
        case 'overload':
          this.shake.add(0.6);
          this.leakFlash = 1;
          this.showBanner('폭주!', '과충전 한계를 넘었다', COLORS.life);
          break;
        case 'land':
          this.rings.add(e.x, e.y, 4, 14, '#8a90a8', 0.2, 1.5);
          break;
        case 'shake':
          this.shake.add(e.power);
          break;
        case 'pairBlast': {
          // 짝 폭발: 두 자리를 잇는 번개 + 짝 자리 링
          const c = PAIR_COLORS[e.color % PAIR_COLORS.length];
          this.bolts.add(e.x1, e.y1, e.x2, e.y2, c, 0.3);
          this.rings.add(e.x2, e.y2, 6, 40, c, 0.4, 3);
          break;
        }
        case 'brink':
          this.rings.add(e.x, e.y, 4, 22, COLORS.charge, 0.3, 2);
          break;
        case 'refund':
          // 환급을 만든 자리에서 충전색 링 → 아래 충전 칸이 반짝임
          this.rings.add(e.x, e.y, 6, 34, COLORS.charge, 0.35, 2.5);
          this.refundFlash = 1;
          break;
        default:
          break;
      }
    }
    this.punchStep(events);
  }

  private onExplosion(e: Extract<SimEvent, { type: 'explosion' }>): void {
    const s = e.source;
    // 초신성으로 100% 넘게 모아 쏜 탭 = 큰 연출
    const big = s === 'tap' && e.radius > BALANCE.tap.radius * 1.5;
    const minor = s === 'fission' || s === 'shard' || s === 'lightning';
    const color =
      s === 'tap' ? '#e8fbff'
      : big ? '#ffffff'
      : s === 'mine' ? '#ff9a3c'
      : s === 'lightning' ? '#9fe8ff'
      : s === 'shard' ? COLORS.gold
      : chainColor(e.chainKills);
    // 고유 색: 무기가 낸 연쇄의 고리는 그 무기 색 (파편은 연쇄 색 그대로 = 연쇄 길이)
    const ring = this.chaosFx.srcColors && e.src ? this.chaosFx.srcCol(e.src, color) : color;
    if (this.toon) {
      // 셀 폭발: 겹친 원 송이 (밝은 심 · 그 색 · 그늘 + 남색 테) 가 튀어 커졌다 연기 덩어리로 흩어진다. 보통 겹치기.
      // 연쇄는 자주 · 작게 (반경의 0.3, 덩어리 넷 · 0.36초), 탭 · 큰 것은 크게 + 굵은 충격 띠 하나.
      // 무기가 낸 넓은 폭발 (연쇄 반경의 1.3배 넘게) 은 범위가 보이게 띠를 굵고 조금 길게
      const tap = s === 'tap';
      const wide = !big && !tap && !minor && e.radius > BALANCE.chain.radius * 1.3;
      const pr = clamp(e.radius * (big ? 0.46 : tap ? 0.36 : minor ? 0.26 : 0.3), 5, big ? 40 : 24);
      // 그림체로 구운 폭발 · 고리 (fx/fxArt.ts): 그 연쇄를 낸 무기의 그림체. 그림이 없으면 셀 송이 그대로
      const st = this.fxLive && e.src ? this.chaosFx.theme?.art?.styles?.get(e.src) : undefined;
      const artRing = !!st && !!fxImg('ring', st);
      const ringAdd = (r0: number, r1: number, life: number, w: number) =>
        artRing ? this.fxArt.ring(e.x, e.y, r0, r1, life, st!) : this.rings.add(e.x, e.y, r0, r1, ring, life, w);
      const plife = big ? 0.75 : tap ? 0.5 : minor ? 0.26 : 0.36;
      const pn = big ? 6 : tap ? 5 : minor ? 3 : 4;
      if (st && fxImg('boom', st)) this.fxArt.boom(e.x, e.y, pr, plife, st, pn);
      else this.puffs.add(e.x, e.y, pr, ring, plife, pn);
      if (big || tap) ringAdd(e.radius * 0.35, e.radius * 1.02, big ? 0.5 : 0.3, big ? 5 : 3);
      else if (wide) ringAdd(e.radius * 0.45, e.radius, 0.32, 2.4);
      else if (!minor) ringAdd(e.radius * 0.6, e.radius, 0.2, 1.4);
      this.burst(e.x, e.y, big ? 16 : tap ? 5 : minor ? 0 : 3, ring, 60, big ? 320 : 80 + e.radius * 2.2, big ? 0.6 : 0.36);
      if (e.crit) this.rings.add(e.x, e.y, e.radius * 0.9, e.radius * 1.2, COLORS.gold, 0.26, 2);
      this.shake.add(big ? 0.7 : s === 'tap' ? 0.12 : s === 'mine' ? 0.15 : 0.025 * (e.radius / BALANCE.chain.radius));
      return;
    }
    this.rings.add(e.x, e.y, e.radius * 0.25, e.radius, ring, big ? 0.6 : minor ? 0.22 : ring !== color ? 0.42 : 0.32, big ? 4 : s === 'tap' ? 2.5 : ring !== color ? 2.5 : 2);
    // 개선 ident: 무기가 낸 짧은 연쇄의 불똥은 그 무기 색 · 하나 덜 (chaosDraw.identBits · identBitN)
    this.burst(e.x, e.y, this.chaosFx.identBitN(e.src, e.chainKills, big ? 36 : s === 'tap' ? 10 : minor ? 2 : 5), this.chaosFx.identBits(e.src, e.chainKills, color), 40, big ? 380 : 90 + e.radius * 2.4, big ? 0.7 : 0.4);
    if (e.crit) this.rings.add(e.x, e.y, e.radius, e.radius * 1.25, COLORS.gold, 0.3, 1.5);
    // 흔들림은 폭발 크기에 비례 (연쇄는 작게, 많이 쌓이면 커짐)
    this.shake.add(big ? 0.7 : s === 'tap' ? 0.12 : s === 'mine' ? 0.15 : 0.025 * (e.radius / BALANCE.chain.radius));
  }

  private burst(x: number, y: number, count: number, color: string, vmin: number, vmax: number, life: number): void {
    const n = Math.min(count, this.particleBudget);
    if (n <= 0) return;
    this.particleBudget -= n;
    this.particles.burst(x, y, n, color, vmin, vmax, life);
  }

  private showBanner(text: string, sub: string, color: string): void {
    // 체감 F: 도파민 모드는 위 칸 하나 (보스 3 > 웨이브 2, chaosDraw.fzSlot). 전 모습이면 그대로
    if (this.chaosFx.fzSlotOn()) return this.chaosFx.fzSlot(/BOSS|CLEAR/.test(text) ? 3 : 2, text, sub, color);
    this.banner = { text, sub, color, t: 0, life: 1.4 };
  }

  // ─── 그리기 ────────────────────────────────────────────────

  draw(world: World | null, realDt: number): void {
    const dt = realDt;
    this.particleBudget = PARTICLE_BUDGET_PER_FRAME;
    this.rings.update(dt);
    this.particles.update(dt);
    this.numbers.update(dt);
    this.updateSmall(dt, world);
    this.feelFrame(world);
    this.punchFrame(world, dt);
    this.tensionFrame(world, dt);
    this.bolts.update(dt);
    this.expFx.update(dt);
    this.chaosFx.update(dt);
    this.sigFx.update(dt);
    this.napalmFx.update(dt);
    this.shake.update(dt);
    this.edge = Math.max(0, this.edge - dt * 1.6);
    this.leakFlash = Math.max(0, this.leakFlash - dt * 2.5);
    for (const h of this.wallHits) h.t += dt;
    this.wallHits = this.wallHits.filter((h) => h.t < 0.35);
    for (const c of this.wallChips) {
      c.t += dt;
      c.vy += 260 * dt;
      c.x += c.vx * dt;
      c.y += c.vy * dt;
    }
    this.wallChips = this.wallChips.filter((c) => c.t < 0.6);
    this.whiteFlash = Math.max(0, this.whiteFlash - dt * 3);
    this.levelFlash = Math.max(0, this.levelFlash - dt * 2);
    this.refundFlash = Math.max(0, this.refundFlash - dt * 2.2);
    this.multPop = Math.max(0, this.multPop - dt * 1.5);
    this.chainPop = Math.max(0, this.chainPop - dt * 6);
    this.chainResult.t = Math.max(0, this.chainResult.t - dt);
    if (!world) this.ambient(dt);

    this.puffs.update(dt);
    this.fxArt.update(dt);
    LOOK.flat = this.flat || this.toon;
    LOOK.toon = this.toon;
    TOON.ink = TOON.mute = false;
    // 바닥은 결(flat) · 무대 그림(theme.stage) 이 바뀌면 다시 굽는다 (그림이 아직 안 읽혔으면 다음 프레임에)
    const stage = this.theme?.stage;
    const scr = this.scr;
    const bgKey = scr ? `scr|${scr.key}|${scr.ready()}` : `${LOOK.flat}|${stage?.bg && imgReady(stage.bg) ? stage.key : ''}`;
    if (this.bgFlat !== bgKey) {
      this.bg = null;
      this.bgFlat = bgKey;
    }
    const ctx = this.ctx;
    const k = this.dpr * this.scale;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = COLORS.letterbox;
    ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

    // 월드 레이어 (흔들림 적용)
    const [sx, sy] = this.shake.offset(7);
    ctx.setTransform(k, 0, 0, k, this.dpr * this.ox + sx * k, this.dpr * this.oy + sy * k);
    // 판 화면 시안: 바닥을 판 밖 위아래 빈칸까지 이어 그린다 (검은 띠 없이)
    const ex = this.ox / this.scale;
    const ey = this.oy / this.scale;
    if (scr) {
      if (!this.bg) this.bg = this.buildScreenBg(scr, ex, ey);
      ctx.drawImage(this.bg, -ex, -ey, FW + 2 * ex, FH + 2 * ey);
    }
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, FW, FH);
    ctx.clip();
    if (!scr) {
      if (!this.bg) this.bg = this.buildBackground();
      ctx.drawImage(this.bg, 0, 0, FW, FH);
    }
    if (world?.wallOn) this.drawWall(world);
    else if (scr && !world?.rules.core) scr.line(ctx, this.leakFlash);
    else if (!world?.rules.core) this.drawDefenseLine();
    this.tensionDrawLine();

    if (world) {
      if (world.rules.pile) this.drawPileLimit(world);
      if (world.rules.brink) this.drawBrinkZone();
      // 셀 연출: 공격 · 범위를 그리는 동안만 남색 외곽선 갈고리 (적 · HUD · 글자는 그대로)
      TOON.ink = TOON.mute = this.toon;
      this.lwK = this.lineK;
      // 그림체로 구운 공격 조각 (fx/atkArt.ts): 그림 c11 판에서만, 고치기 전 꼬리표 atkart
      ATK_ART.on = !world.isOld('atkart') && !!this.chaosFx.theme?.art?.styles;
      FX_ART.on = this.fxLive = !world.isOld('fxart') && !!this.chaosFx.theme?.art?.styles;
      this.drawPatches(world);
      this.drawZones(world);
      this.drawMines(world);
      this.expFx.drawUnder(world);
      this.chaosFx.drawUnder(world);
      // 배선 테스트 (data/wire.ts): 이은 무기 A → B 선 (받침 위)
      this.chaosFx.drawWires(world);
      this.chaosFx.drawSpill(world);
      if (world.rules.pairs) this.drawPairLinks(world);
      this.napalmFx.frame(world);
      this.napalmFx.drawGround();
      TOON.ink = TOON.mute = false;
      this.lwK = 1;
      for (const e of world.enemies) {
        if (e.dead) continue;
        this.drawEnemy(e, world.time);
        this.expFx.decorate(e, world);
      }
      TOON.ink = TOON.mute = this.toon;
      this.lwK = this.lineK;
      this.sigFx.draw(world);
      this.chaosFx.drawActors(world);
      // 배선: 열린 자리 표시 (시안 wire-look)
      this.chaosFx.drawWireTop(world);
      this.napalmFx.drawTop();
      this.drawCharging(world);
      this.tensionDrawMarks();
      TOON.ink = TOON.mute = false;
      this.lwK = 1;
      if (this.hpBars) this.hpBar.draw(ctx, world, (scr?.stage ?? this.theme?.stage)?.scale ?? 1);
    }

    this.ident2Pre(world);
    // 읽힘 2: 더해 밝히기 없이 (겹친 고리 · 불똥이 하얗게 진해지지 않게)
    ctx.globalCompositeOperation = this.noAdd || scr?.light ? 'source-over' : 'lighter';
    // 셀: 폭발 · 고리 · 파편 · 번개도 셀 색으로 (외곽선은 각자 그린다)
    TOON.mute = this.toon;
    this.lwK = this.lineK;
    this.rings.draw(ctx, this.glow);
    if (this.toon) this.puffs.draw(ctx);
    this.fxArt.draw(ctx);
    this.particles.draw(ctx);
    this.bolts.draw(ctx);
    this.lwK = 1;
    TOON.mute = false;
    ctx.globalCompositeOperation = 'source-over';
    this.punchDrawUnder();
    this.numbers.draw(ctx, FONT);
    this.ident2Post();
    this.punchDrawOver();
    this.tensionDrawOver();
    if (world) this.expFx.drawOver(world);
    ctx.restore();

    // HUD 레이어 (흔들림 없음)
    ctx.setTransform(k, 0, 0, k, this.dpr * this.ox, this.dpr * this.oy);
    this.drawScreenFx();
    if (world) {
      this.drawHud(world, dt);
      this.expFx.drawHud(world);
      this.chaosFx.drawHud(world);
      this.tensionDrawHud(world, dt);
    }
    if (this.mockUi) (scr ? scr.ui : nowUi)(ctx);
  }

  /** 판 화면 시안 바닥: 판 밖 빈칸 (ex, ey) 까지 한 장 */
  private buildScreenBg(scr: ScreenLook, ex: number, ey: number): HTMLCanvasElement {
    const c = document.createElement('canvas');
    const k = this.scale * this.dpr;
    c.width = Math.max(1, Math.ceil((FW + 2 * ex) * k));
    c.height = Math.max(1, Math.ceil((FH + 2 * ey) * k));
    const g = c.getContext('2d')!;
    g.scale(k, k);
    g.translate(ex, ey);
    scr.bg(g, -ex, -ey, FW + 2 * ex, FH + 2 * ey);
    return c;
  }

  private buildBackground(): HTMLCanvasElement {
    const c = document.createElement('canvas');
    const k = this.scale * this.dpr;
    c.width = Math.max(1, Math.ceil(FW * k));
    c.height = Math.max(1, Math.ceil(FH * k));
    const g = c.getContext('2d')!;
    g.scale(k, k);
    const sbg = this.theme?.stage?.bg;
    if (sbg && imgReady(sbg)) {
      // 무대 그림 (c9 시안): 바닥 · 방어선 난간 · 받침 칸까지 한 장
      g.imageSmoothingQuality = 'high';
      g.drawImage(sbg, 0, 0, FW, FH);
      return c;
    }
    if (LOOK.flat) {
      // 네온 빼기: 보랏빛 번짐 · 격자 빛 없이, 무기 색이 잘 서는 차분한 짙은 회청 + 아주 옅은 격자
      g.fillStyle = '#1a1d25';
      g.fillRect(0, 0, FW, FH);
      g.strokeStyle = 'rgba(255, 255, 255, 0.035)';
      g.lineWidth = 1;
      g.beginPath();
      for (let x = 0; x <= FW; x += 30) ((g.moveTo(x, 0), g.lineTo(x, LINE_Y)));
      for (let y = 0; y <= LINE_Y; y += 30) ((g.moveTo(0, y), g.lineTo(FW, y)));
      g.stroke();
      g.fillStyle = '#12141a';
      g.fillRect(0, LINE_Y, FW, FH - LINE_Y);
      return c;
    }
    g.fillStyle = COLORS.bg;
    g.fillRect(0, 0, FW, FH);
    const rad = g.createRadialGradient(FW / 2, FH * 0.38, 30, FW / 2, FH * 0.45, FH * 0.75);
    rad.addColorStop(0, 'rgba(60, 40, 120, 0.28)');
    rad.addColorStop(1, 'rgba(0, 0, 0, 0)');
    g.fillStyle = rad;
    g.fillRect(0, 0, FW, FH);
    g.strokeStyle = COLORS.grid;
    g.lineWidth = 0.6;
    g.beginPath();
    for (let x = 0; x <= FW; x += 30) {
      g.moveTo(x, 0);
      g.lineTo(x, LINE_Y);
    }
    for (let y = 0; y <= LINE_Y; y += 30) {
      g.moveTo(0, y);
      g.lineTo(FW, y);
    }
    g.stroke();
    // 각진 장식
    g.strokeStyle = 'rgba(110, 130, 255, 0.16)';
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(0, 70); g.lineTo(18, 52); g.lineTo(80, 52);
    g.moveTo(FW, 70); g.lineTo(FW - 18, 52); g.lineTo(FW - 80, 52);
    g.stroke();
    g.fillStyle = 'rgba(0, 0, 0, 0.4)';
    g.fillRect(0, LINE_Y, FW, FH - LINE_Y);
    return c;
  }

  /** 쌓이는 바닥: 한계선 (가까워질수록 붉게) */
  private drawPileLimit(w: World): void {
    const ctx = this.ctx;
    const P = BALANCE.experiment.pile;
    const y = LINE_Y - P.maxRows * P.blockH;
    const near = clamp(w.pileHeight() / P.maxRows, 0, 1);
    ctx.strokeStyle = rgba(COLORS.life, 0.3 + 0.6 * near * near);
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 6]);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(FW, y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = `800 9px ${FONT}`;
    ctx.textAlign = 'right';
    ctx.fillStyle = rgba(COLORS.life, 0.5 + 0.5 * near);
    ctx.fillText('한계', FW - 6, y - 4);
    // 한계에 가까운 칸은 바닥부터 붉게
    for (let i = 0; i < w.pileCols.length; i++) {
      const n = w.pileCols[i].length;
      if (n < P.maxRows - 4) continue;
      const a = 0.08 + 0.12 * (n - (P.maxRows - 4)) / 4;
      ctx.fillStyle = rgba(COLORS.life, a);
      ctx.fillRect(i * P.colWidth, LINE_Y - n * P.blockH, P.colWidth, n * P.blockH);
    }
  }

  /** 실험 규칙 벼랑 끝: 방어선 위 보상 구역 */
  private drawBrinkZone(): void {
    const ctx = this.ctx;
    const top = LINE_Y - BALANCE.experiment.brink.zone;
    ctx.fillStyle = rgba(COLORS.charge, 0.04);
    ctx.fillRect(0, top, FW, LINE_Y - top);
    ctx.strokeStyle = rgba(COLORS.charge, 0.25);
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 6]);
    ctx.beginPath();
    ctx.moveTo(0, top);
    ctx.lineTo(FW, top);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  /**
   * 실험 규칙 과충전: 누르고 있는 동안 손가락 위치에 지금 떼면 터질 원.
   * 100% → 상한으로 갈수록 충전색 → 빨강, 상한 근처에서 떨림.
   */
  private drawCharging(w: World): void {
    const c = w.charging;
    if (!c) return;
    const ctx = this.ctx;
    const OC = BALANCE.experiment.overcharge;
    const t = clamp((w.gauge - 1) / (OC.max - 1), 0, 1);
    const r = w.tapRadiusAt(w.gauge);
    const color = t > 0.8 ? COLORS.life : t > 0.5 ? COLORS.gold : COLORS.charge;
    const jitter = t > 0.8 ? (t - 0.8) * 10 : 0;
    const jx = Math.sin(this.hudTime * 90) * jitter;
    const jy = Math.cos(this.hudTime * 77) * jitter;
    ctx.save();
    if (LOOK.toon) {
      // 셀: 바닥 표시 (옅은 칠 계단 · 두 톤 테 · 도는 굵은 토막)
      const at = (fn: () => void) => () => {
        ctx.beginPath();
        fn();
      };
      decal(ctx, at(() => ctx.arc(c.x + jx, c.y + jy, r, 0, TAU)), color, { fill: t > 0.5 ? 0.18 : 0.12, rim: 0.9, w: 2 + t * 1.5 });
      decal(ctx, at(() => ctx.arc(c.x + jx, c.y + jy, r - 5, 0, TAU)), color, { rim: 0.55, w: 2, dash: [4, 5], dashOff: -this.hudTime * 30 });
      ctx.globalAlpha = 0.9;
    } else {
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.18 + 0.3 * t;
      const s = r * 2;
      ctx.drawImage(this.glow.get(color), c.x + jx - s / 2, c.y + jy - s / 2, s, s);
      ctx.globalAlpha = 0.9;
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5 + t * 1.5;
      ctx.setLineDash([6, 5]);
      ctx.beginPath();
      ctx.arc(c.x + jx, c.y + jy, r, 0, TAU);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.font = `900 13px ${FONT}`;
    ctx.textAlign = 'center';
    ctx.fillStyle = color;
    // 원 가운데에 퍼센트와 연쇄 단계 (위쪽 HUD 와 겹치지 않게)
    ctx.fillText(`${Math.round(w.gauge * 100)}%`, c.x + jx, c.y + jy);
    ctx.font = `800 10px ${FONT}`;
    ctx.fillText(`연쇄 ${w.chainDepthAt(w.gauge)}단계`, c.x + jx, c.y + jy + 13);
    ctx.restore();
  }

  /**
   * 벽 (RunConfig.wall, data/wall.ts): 방어선 자리에 돌벽. 체력이 깎일수록 금이 늘고 (75 · 50 · 25%), 25% 아래면 붉게 깜박.
   * 맞은 자리는 잠깐 밝게 + 부스러기. 네온 없이 단단한 색 (LOOK.flat)
   */
  private drawWall(w: World): void {
    const ctx = this.ctx;
    const f = w.stats.maxLife > 0 ? Math.max(0, w.life / w.stats.maxLife) : 0;
    const top = LINE_Y - 9;
    const low = f < 0.25 ? 0.5 + 0.5 * Math.sin(this.hudTime * 8) : 0;
    ctx.save();
    // 돌 띠 두 줄 (벽돌 엇갈림)
    ctx.fillStyle = low > 0 ? mixHex('#6b6152', '#a8443c', 0.35 * low) : '#6b6152';
    ctx.fillRect(0, top, FW, 9);
    ctx.fillStyle = '#4a4338';
    ctx.fillRect(0, LINE_Y - 1, FW, 2);
    ctx.strokeStyle = '#3a342c';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, top + 4.5);
    ctx.lineTo(FW, top + 4.5);
    for (let x = 0; x < FW; x += 22) {
      ctx.moveTo(x, top);
      ctx.lineTo(x, top + 4.5);
      ctx.moveTo(x + 11, top + 4.5);
      ctx.lineTo(x + 11, top + 9);
    }
    ctx.stroke();
    ctx.strokeStyle = '#8a7f6c';
    ctx.beginPath();
    ctx.moveTo(0, top + 0.5);
    ctx.lineTo(FW, top + 0.5);
    ctx.stroke();
    // 금: 체력이 깎일수록 늘어난다 (자리는 고정)
    const nCrack = Math.round((1 - f) * 12);
    ctx.strokeStyle = '#211d18';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (let i = 0; i < nCrack; i++) {
      const x = ((i * 97 + 31) % FW) + 4;
      const k = (i * 53) % 7;
      ctx.moveTo(x, top);
      ctx.lineTo(x + 3 - k * 0.6, top + 3);
      ctx.lineTo(x - 2 + k * 0.4, top + 6);
      ctx.lineTo(x + 2, top + 9);
    }
    ctx.stroke();
    // 맞은 자리
    for (const h of this.wallHits) {
      const a = 1 - h.t / 0.35;
      ctx.fillStyle = rgba(h.big ? '#ff6b5a' : '#f3e6c8', 0.75 * a);
      const hw = h.big ? 22 : 12;
      ctx.fillRect(h.x - hw / 2, top - 1, hw, 11);
    }
    // 부스러기
    ctx.fillStyle = '#8a7f6c';
    for (const c of this.wallChips) ctx.fillRect(c.x - 1.5, c.y - 1.5, 3, 3);
    ctx.restore();
  }

  private drawDefenseLine(): void {
    const ctx = this.ctx;
    if (this.theme?.stage?.bg) {
      // 무대 그림에 난간이 그려져 있다: 옅은 붉은 선 하나 + 새면 번쩍
      ctx.strokeStyle = rgba(this.leakFlash > 0.05 ? '#ff6b81' : '#d04a64', 0.75 + this.leakFlash * 0.25);
      ctx.lineWidth = 2 + this.leakFlash * 3;
      ctx.beginPath();
      ctx.moveTo(0, LINE_Y);
      ctx.lineTo(FW, LINE_Y);
      ctx.stroke();
      return;
    }
    if (LOOK.flat) {
      // 네온 빼기: 번지는 띠 없이 단단한 선 (새면 굵게 번쩍)
      ctx.fillStyle = rgba('#c9455f', 0.12 + this.leakFlash * 0.3);
      ctx.fillRect(0, LINE_Y - 3, FW, 3);
      ctx.strokeStyle = this.leakFlash > 0.05 ? '#ff6b81' : '#c9455f';
      ctx.lineWidth = 3 + this.leakFlash * 2;
      ctx.beginPath();
      ctx.moveTo(0, LINE_Y);
      ctx.lineTo(FW, LINE_Y);
      ctx.stroke();
      return;
    }
    const a = 0.55 + this.leakFlash * 0.45;
    const grad = ctx.createLinearGradient(0, LINE_Y - 60, 0, LINE_Y);
    grad.addColorStop(0, rgba(COLORS.line, 0));
    grad.addColorStop(1, rgba(COLORS.line, 0.1 + this.leakFlash * 0.35));
    ctx.fillStyle = grad;
    ctx.fillRect(0, LINE_Y - 60, FW, 60);
    ctx.strokeStyle = rgba(COLORS.line, a);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, LINE_Y);
    ctx.lineTo(FW, LINE_Y);
    ctx.stroke();
    ctx.lineWidth = 1;
    ctx.strokeStyle = rgba(COLORS.line, 0.25);
    ctx.beginPath();
    for (let x = 6; x < FW; x += 24) {
      ctx.moveTo(x, LINE_Y + 4);
      ctx.lineTo(x + 10, LINE_Y + 4);
    }
    ctx.stroke();
  }

  private drawZones(w: World): void {
    if (w.zones.length === 0) return;
    const ctx = this.ctx;
    ctx.globalCompositeOperation = 'lighter';
    const sprite = this.glow.get('#ff7a3c');
    for (const z of w.zones) {
      const k = clamp(z.ttl / z.maxTtl, 0, 1);
      // 도파민 모드 다듬은 뒤: 낸 무기 색 (데이터 색, 없으면 갈래 색) · 떨어진 자리에서 퍼진다 · 입자가 피어오른다
      if (w.chaos && !w.config.fxOld) {
        this.drawZone(w, z, k);
        continue;
      }
      ctx.globalAlpha = 0.25 + 0.35 * k;
      const s = z.radius * 2.4;
      ctx.drawImage(sprite, z.x - s / 2, z.y - s / 2, s, s);
    }
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
  }

  private drawMines(w: World): void {
    const ctx = this.ctx;
    for (const m of w.mines) {
      const armed = m.armIn <= 0;
      const blink = armed && Math.floor(w.time * 4) % 2 === 0;
      ctx.save();
      ctx.translate(m.x, m.y);
      ctx.rotate(w.time * 2);
      polygon(ctx, 4, 6, 0);
      ctx.fillStyle = rgba('#ff9a3c', blink ? 0.9 : 0.3);
      ctx.fill();
      ctx.strokeStyle = '#ff9a3c';
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.restore();
    }
  }

  private drawEnemy(e: Enemy, t: number): void {
    const ctx = this.ctx;
    const d = e.def;
    const r = e.radius;
    const flashCol = this.feelHitFlash(e, t);
    const flash = flashCol !== '';
    ctx.save();
    // 벽에 붙어 치는 적: 칠 때 벽 쪽으로 들이받는다 (wallT 가 막 돌아간 0.15초)
    const every = e.speed > WALL.fastSpeed ? WALL.fastEvery : WALL.every;
    const lunge = e.atWall ? Math.max(0, (e.wallT - (every - 0.15)) / 0.15) * 4 : 0;
    ctx.translate(e.x, e.y + lunge);
    this.punchEnemy(e);
    if (e.sig) this.sigFx.pose(e);
    const st = this.scr?.stage ?? this.theme?.stage;
    const sp = st?.enemies?.get(d.boss ? 'boss' : d.id);
    if (st && sp && imgReady(sp.img)) {
      // 무대 그림 (c9 시안): 종류별 그림. 맞으면 흰 실루엣을 덮는다. 표식 (보호막 · 짝 · 불씨) 은 아래에서 그대로
      const size = r * 2 * (st.scale ?? 1.25);
      const kk = size / Math.max(sp.w, sp.h);
      const dw = sp.w * kk;
      const dh = sp.h * kk;
      if (this.scr?.shadow) {
        // 판 화면 시안: 발밑 그림자 (적이 바닥에 선다)
        ctx.beginPath();
        ctx.ellipse(0, size * 0.33, size * 0.3, size * 0.09, 0, 0, TAU);
        ctx.fillStyle = this.scr.shadow;
        ctx.fill();
      }
      if (st.sway) {
        ctx.translate(0, Math.sin(t * 9 + e.id * 1.7) * 0.7);
        ctx.rotate(Math.sin(t * 4.5 + e.id) * 0.06);
      }
      ctx.globalAlpha = e.pileCol >= 0 ? 1 : 0.97;
      ctx.drawImage(sp.img, -dw / 2, -dh / 2, dw, dh);
      if (flash && sp.white) {
        ctx.globalAlpha = 0.75;
        ctx.drawImage(sp.white, -dw / 2, -dh / 2, dw, dh);
      }
      ctx.globalAlpha = 1;
    } else {
    if (d.boss) ctx.rotate(t * 0.4);
    shapePath(ctx, d.shape, r);
    if (LOOK.flat) {
      // 네온 빼기: 속이 찬 단단한 몸 + 어두운 테두리 (맞으면 하얗게)
      ctx.fillStyle = flash ? flashCol : rgba(d.color, e.pileCol >= 0 ? 1 : 0.88);
      ctx.fill();
      ctx.lineWidth = d.mark === 'thick' ? 3.4 : 2;
      ctx.strokeStyle = shade(d.color, 0.38);
      ctx.stroke();
    } else {
      // 쌓인 블록은 속을 더 채워서 굳은 것처럼
      ctx.fillStyle = rgba(d.color, flash ? 0.65 : e.pileCol >= 0 ? 0.42 : 0.16);
      ctx.fill();
      ctx.lineWidth = d.mark === 'thick' ? 3.2 : 1.6;
      ctx.strokeStyle = flash ? '#ffffff' : d.color;
      ctx.stroke();
    }
    if (d.mark === 'dot') {
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.32, 0, TAU);
      ctx.fillStyle = LOOK.flat ? shade(d.color, 0.38) : d.color;
      ctx.fill();
    }
    if (d.boss) {
      ctx.rotate(-t * 1.2);
      shapePath(ctx, 'diamond', r * 0.55);
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    }
    ctx.restore();
    if (e.pairColor >= 0 && e.partner) {
      // 짝 폭발형: 짝 색 테두리
      ctx.beginPath();
      ctx.arc(e.x, e.y, r + 5, 0, TAU);
      ctx.strokeStyle = PAIR_COLORS[e.pairColor % PAIR_COLORS.length];
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }
    if (e.spark) {
      // 불씨: 머리 위에서 흔들리는 불꽃 + 주황 점선 테두리
      const f = 0.5 + 0.5 * Math.sin(t * 18 + e.id);
      ctx.beginPath();
      ctx.arc(e.x, e.y - r - 4, 2.2 + f * 1.4, 0, TAU);
      ctx.fillStyle = rgba('#ffb347', 0.7 + 0.3 * f);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(e.x, e.y, r + 3, 0, TAU);
      ctx.strokeStyle = rgba('#ff9a3c', 0.55 + 0.3 * f);
      ctx.lineWidth = 1.5;
      ctx.setLineDash([3, 3]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    if (e.shield > 0) {
      ctx.beginPath();
      ctx.arc(e.x, e.y, r + 5, 0, TAU);
      ctx.strokeStyle = rgba('#3cf0e0', 0.85);
      ctx.lineWidth = 1.5;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  /** 짝 폭발형: 짝끼리 흐린 선 */
  private drawPairLinks(w: World): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.lineWidth = 1.2;
    ctx.setLineDash([5, 6]);
    for (const e of w.enemies) {
      const m = e.partner;
      if (e.dead || !m || m.dead || e.id > m.id) continue;
      if (e.y < 0 && m.y < 0) continue;
      ctx.strokeStyle = rgba(PAIR_COLORS[e.pairColor % PAIR_COLORS.length], 0.35);
      ctx.beginPath();
      ctx.moveTo(e.x, e.y);
      ctx.lineTo(m.x, m.y);
      ctx.stroke();
    }
    ctx.restore();
  }

  private drawScreenFx(): void {
    const ctx = this.ctx;
    if (this.edge > 0) {
      ctx.globalCompositeOperation = 'lighter';
      const g = 28;
      const c = this.edgeColor;
      const a = this.edge * 0.75;
      const edges: [number, number, number, number, number, number, number, number][] = [
        [0, 0, g, 0, 0, 0, g, FH],
        [FW, 0, FW - g, 0, FW - g, 0, g, FH],
        [0, 0, 0, g, 0, 0, FW, g],
        [0, FH, 0, FH - g, 0, FH - g, FW, g],
      ];
      for (const [x0, y0, x1, y1, rx, ry, rw, rh] of edges) {
        const grad = ctx.createLinearGradient(x0, y0, x1, y1);
        grad.addColorStop(0, rgba(c, a));
        grad.addColorStop(1, rgba(c, 0));
        ctx.fillStyle = grad;
        ctx.fillRect(rx, ry, rw, rh);
      }
      ctx.globalCompositeOperation = 'source-over';
    }
    if (this.whiteFlash > 0) {
      ctx.fillStyle = `rgba(255,255,255,${this.whiteFlash * 0.35})`;
      ctx.fillRect(0, 0, FW, FH);
    }
  }

  /** 벽 체력 (목숨 자리): 막대 + 숫자, 25% 아래면 붉게 */
  private drawWallHud(w: World): void {
    const ctx = this.ctx;
    const max = Math.max(1, w.stats.maxLife);
    const f = Math.max(0, Math.min(1, w.life / max));
    const x = 12;
    const y = 15;
    const bw = 92;
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.45)';
    ctx.fillRect(x - 1, y - 1, bw + 2, 10);
    ctx.fillStyle = f > 0.5 ? '#8fcf6b' : f > 0.25 ? '#e6c25a' : '#e0564a';
    ctx.fillRect(x, y, bw * f, 8);
    ctx.strokeStyle = '#8a7f6c';
    ctx.lineWidth = 1;
    ctx.strokeRect(x - 0.5, y - 0.5, bw + 1, 9);
    ctx.font = `800 10px ${FONT}`;
    ctx.textAlign = 'left';
    ctx.fillStyle = COLORS.text;
    ctx.fillText(`벽 ${Math.max(0, Math.ceil(w.life))}`, x + bw + 6, y + 8);
    ctx.restore();
  }

  private drawHud(w: World, dt: number): void {
    const ctx = this.ctx;
    ctx.textBaseline = 'alphabetic';

    // LIFE (쌓이는 바닥이면 LIFE 대신 더미 높이)
    if (w.rules.pile) {
      const P = BALANCE.experiment.pile;
      const hgt = w.pileHeight();
      ctx.font = `800 11px ${FONT}`;
      ctx.textAlign = 'left';
      ctx.fillStyle = hgt >= P.maxRows - 3 ? COLORS.life : COLORS.text;
      ctx.fillText(`더미 ${hgt}/${P.maxRows}`, 12, 24);
    }
    if (this.scr) this.scr.hudPlate(ctx, this.oy / this.scale);
    if (w.wallOn) this.drawWallHud(w);
    for (let i = 0; i < (w.rules.pile || w.wallOn ? 0 : w.stats.maxLife); i++) {
      if (this.scr?.life) {
        this.scr.life(ctx, 16 + i * 15, 20, i < w.life);
        continue;
      }
      ctx.save();
      ctx.translate(16 + i * 15, 20);
      polygon(ctx, 4, 5.5, 0);
      if (i < w.life) {
        ctx.fillStyle = COLORS.life;
        ctx.fill();
      } else {
        ctx.strokeStyle = rgba(COLORS.life, 0.4);
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      ctx.restore();
    }

    // 레벨 / 웨이브
    ctx.font = `800 12px ${FONT}`;
    ctx.fillStyle = COLORS.text;
    ctx.textAlign = 'center';
    ctx.fillText(`LV ${w.level}`, FW / 2, 24);
    // 실험 규칙 연쇄 잇기: 콤보 수·배율·끊기기까지 남은 시간
    if (w.rules.combo && w.combo.kills > 0) {
      const C = BALANCE.experiment.combo;
      const left = clamp(w.combo.timer / C.windowSec, 0, 1);
      ctx.save();
      ctx.textAlign = 'center';
      ctx.font = `900 13px ${FONT}`;
      ctx.fillStyle = left < 0.35 ? COLORS.life : COLORS.text;
      ctx.fillText(`COMBO ${w.combo.kills}  ×${w.comboMult().toFixed(2)}`, FW / 2, 80);
      ctx.fillStyle = rgba(COLORS.text, 0.15);
      ctx.fillRect(FW / 2 - 50, 85, 100, 2);
      ctx.fillStyle = left < 0.35 ? COLORS.life : COLORS.gold;
      ctx.fillRect(FW / 2 - 50, 85, 100 * left, 2);
      ctx.restore();
    }

    // 피해 배율 (곱연산). 1 보다 클 때만, 오른 직후 잠깐 커짐
    const m = w.stats.damageMult;
    if (m > 1.001) {
      ctx.save();
      ctx.translate(FW / 2, 50);
      const sc = 1 + this.multPop * 0.5;
      ctx.scale(sc, sc);
      ctx.font = `900 12px ${FONT}`;
      ctx.fillStyle = COLORS.gold;
      ctx.fillText(`×${m.toFixed(2)}`, 0, 0);
      ctx.restore();
    }
    ctx.textAlign = 'right';
    const waveText = w.finalBossSpawned
      ? 'FINAL'
      : w.config.mode === 'endless'
        ? `WAVE ${w.wave}`
        : `WAVE ${w.wave}/${w.chapter.waves}`;
    ctx.fillText(waveText, FW - 48, 24);
    if (!w.finalBossSpawned) {
      const p = clamp(w.waveTimer / BALANCE.wave.durationSec, 0, 1);
      ctx.fillStyle = rgba(COLORS.text, 0.15);
      ctx.fillRect(FW - 48 - 64, 28, 64, 2);
      ctx.fillStyle = rgba(COLORS.text, 0.6);
      ctx.fillRect(FW - 48 - 64, 28, 64 * p, 2);
    }

    // 경험치
    const xpP = clamp(w.xp / w.xpNeeded, 0, 1);
    if (this.scr?.xp) this.scr.xp(ctx, xpP, this.levelFlash > 0);
    else {
    ctx.fillStyle = rgba(COLORS.xp, 0.18);
    ctx.fillRect(12, 36, FW - 24, 3);
    ctx.fillStyle = this.levelFlash > 0 ? '#e6c8ff' : COLORS.xp;
    ctx.fillRect(12, 36, (FW - 24) * xpP, 3);
    }

    // 보스 HP
    const boss = w.activeBoss();
    if (boss) {
      ctx.font = `800 10px ${FONT}`;
      ctx.textAlign = 'left';
      ctx.fillStyle = COLORS.boss;
      ctx.fillText(`${boss.isFinalBoss ? 'FINAL · ' : ''}${boss.def.boss?.title ?? boss.def.name}`, 12, 54);
      ctx.fillStyle = rgba(COLORS.boss, 0.2);
      ctx.fillRect(12, 58, FW - 24, 5);
      ctx.fillStyle = COLORS.boss;
      ctx.fillRect(12, 58, (FW - 24) * clamp(boss.hp / boss.maxHp, 0, 1), 5);
    }

    // 연쇄 카운터
    // 연쇄 폭발이 하나라도 터졌으면 "CHAIN ×배율", 탭이 직접 잡은 것뿐이면 "KILLS"
    const cur = w.currentChain();
    if (cur.kills > this.chainShown) this.chainPop = 1;
    this.chainShown = cur.kills;
    const mult = (k: number) => 1 + w.stats.chainMultiplierPerKill * k;
    if (cur.kills >= 3) this.drawChainCounter(cur.kills, 1, cur.links > 0 ? mult(cur.kills) : 0);
    else if (this.chainResult.t > 0) {
      const r = this.chainResult;
      this.drawChainCounter(r.kills, r.t, r.links > 0 ? mult(r.kills) : 0);
    }

    // 배너
    if (this.banner) {
      const b = this.banner;
      b.t += dt;
      const p = b.t / b.life;
      if (p >= 1) this.banner = null;
      else {
        ctx.globalAlpha = p < 0.15 ? p / 0.15 : p > 0.75 ? (1 - p) / 0.25 : 1;
        ctx.textAlign = 'center';
        ctx.font = `900 30px ${FONT}`;
        ctx.fillStyle = b.color;
        ctx.fillText(b.text, FW / 2, 250);
        if (b.sub) {
          ctx.font = `700 13px ${FONT}`;
          ctx.fillStyle = COLORS.text;
          ctx.fillText(b.sub, FW / 2, 272);
        }
        ctx.globalAlpha = 1;
      }
    }

    this.hudTime += dt;
    // 도파민 모드에서 폭탄 탭이 없으면 게이지가 의미 없다
    if (!w.chaos || w.chaos.hasBomb) this.drawGauge(w);
  }

  /** mult = 0 이면 연쇄 없이 탭이 직접 잡은 것 → "KILLS" */
  private drawChainCounter(kills: number, alpha: number, mult: number): void {
    const ctx = this.ctx;
    const color = chainColor(kills);
    ctx.save();
    ctx.translate(FW / 2, 122);
    const s = 1 + this.chainPop * 0.22;
    ctx.scale(s, s);
    ctx.globalAlpha = clamp(alpha, 0, 1);
    ctx.textAlign = 'center';
    ctx.font = `900 46px ${FONT}`;
    ctx.shadowColor = color;
    ctx.shadowBlur = 16;
    ctx.fillStyle = color;
    ctx.fillText(String(kills), 0, 0);
    ctx.shadowBlur = 0;
    ctx.font = `800 11px ${FONT}`;
    ctx.fillStyle = COLORS.text;
    ctx.fillText(mult > 0 ? `CHAIN  ×${mult.toFixed(2)}` : 'KILLS', 0, 16);
    ctx.restore();
  }

  /**
   * 모으는 탭 게이지. 막대 + 왼쪽 원(지금 쏘면 터질 크기) + 퍼센트.
   * 초신성이면 막대가 상한(250%)까지 늘고 100% 넘은 부분은 금색.
   */
  private drawGauge(w: World): void {
    const ctx = this.ctx;
    const g = w.gauge;
    const max = w.stats.gaugeMax;
    // 과충전 규칙이면 100% 가 "가득" (그 위는 누르고 있을 때만)
    const full = g >= (w.overloadable ? 1 : max);
    const width = 150;
    const x0 = FW / 2 - width / 2 + 10;
    const y = 598;
    const pulse = full ? 0.65 + 0.35 * Math.sin(this.hudTime * 8) : 1;

    // 막대
    ctx.fillStyle = rgba(COLORS.charge, 0.14);
    ctx.fillRect(x0, y - 3, width, 6);
    const oneW = width / max;
    if (w.overloadable) {
      // 과충전 구간: 100% 위로 갈수록 붉게. 폭주 직후 과열 중이면 막대 전체가 붉게 깜빡임
      const grad = ctx.createLinearGradient(x0 + oneW, 0, x0 + width, 0);
      grad.addColorStop(0, rgba(COLORS.gold, 0.12));
      grad.addColorStop(1, rgba(COLORS.life, 0.45));
      ctx.fillStyle = grad;
      ctx.fillRect(x0 + oneW, y - 3, width - oneW, 6);
      if (w.overheat > 0) {
        ctx.fillStyle = rgba(COLORS.life, 0.25 + 0.25 * Math.sin(this.hudTime * 30));
        ctx.fillRect(x0 - 2, y - 5, width + 4, 10);
      }
    }
    ctx.fillStyle = rgba(COLORS.charge, 0.9 * pulse);
    ctx.fillRect(x0, y - 3, oneW * Math.min(g, 1), 6);
    if (max > 1) {
      if (g > 1) {
        ctx.fillStyle = rgba(COLORS.gold, 0.9 * pulse);
        ctx.fillRect(x0 + oneW, y - 3, oneW * (g - 1), 6);
      }
      ctx.fillStyle = COLORS.text;
      ctx.fillRect(x0 + oneW - 0.5, y - 6, 1, 12);
    }
    // 최소 발사선
    ctx.fillStyle = rgba(COLORS.text, 0.35);
    ctx.fillRect(x0 + oneW * BALANCE.tap.gauge.minFire - 0.5, y - 5, 1, 10);

    // 지금 쏘면 터질 크기 (100% 일 때 반지름 11)
    const cx = x0 - 20;
    const r = g < BALANCE.tap.gauge.minFire ? 3 : 11 * (w.tapRadiusAt(g) / w.tapRadiusAt(1));
    ctx.beginPath();
    ctx.arc(cx, y, Math.max(3, r), 0, TAU);
    ctx.strokeStyle = rgba(g > 1 ? COLORS.gold : COLORS.charge, pulse);
    ctx.lineWidth = 1.5;
    ctx.stroke();
    if (full) {
      ctx.fillStyle = rgba(g > 1 ? COLORS.gold : COLORS.charge, 0.35 * pulse);
      ctx.fill();
    }

    if (this.refundFlash > 0) {
      // 연쇄 환급: 막대가 커지며 사라지는 테두리 + 늘어난 양
      const f = this.refundFlash;
      const grow = (1 - f) * 8;
      ctx.strokeStyle = rgba(COLORS.charge, f * 0.9);
      ctx.lineWidth = 1.5;
      ctx.strokeRect(x0 - 4 - grow, y - 8 - grow, width + 8 + grow * 2, 16 + grow * 2);
      ctx.font = `900 12px ${FONT}`;
      ctx.textAlign = 'left';
      ctx.fillStyle = rgba(COLORS.charge, f);
      ctx.fillText(`+${Math.round(w.stats.chainRefundGauge * 100)}%`, x0 + width + 8 + grow, y + 4 - (1 - f) * 10);
    }

    ctx.font = `700 9px ${FONT}`;
    ctx.textAlign = 'center';
    ctx.fillStyle = full ? rgba(COLORS.charge, pulse) : COLORS.dim;
    const depth = w.chainDepthAt(g);
    const chainText = depth > 0 ? `연쇄 ${depth}단계` : '연쇄 없음';
    const label =
      w.overheat > 0 ? '폭주! 과열 중'
      : w.charging ? `과충전 ${Math.round(g * 100)}% · ${chainText} — 떼면 발사`
      : w.stats.freeTapDuringChain && w.explosions.length > 0 ? 'FREE TAP'
      : full && w.overloadable ? `FULL · ${chainText} — 꾹 누르면 과충전`
      : full ? `FULL ${Math.round(g * 100)}% · ${chainText}`
      : `CHARGE ${Math.floor(g * 100)}% · ${chainText}`;
    ctx.fillText(label, x0 + width / 2, y + 22);
  }

  /** 타이틀 화면 배경: 가끔 연쇄처럼 번지는 폭발 */
  private ambient(dt: number): void {
    this.ambientTimer -= dt;
    if (this.ambientTimer > 0) return;
    this.ambientTimer = 0.25 + Math.random() * 0.5;
    const x = 30 + Math.random() * (FW - 60);
    const y = 80 + Math.random() * (LINE_Y - 160);
    const step = Math.floor(Math.random() * 28);
    this.rings.add(x, y, 10, 30 + Math.random() * 40, chainColor(step), 0.6, 1.5);
    this.burst(x, y, 4, chainColor(step), 20, 90, 0.6);
  }

  // ─── 무기 다듬기 2차 (data/fx-area.ts) ─────────────────────

  /** 작은 피해 숫자 모으는 중 (같은 무기 · 거의 같은 자리) */
  private readonly small: { src: string; x: number; y: number; sum: number; t: number; color: string }[] = [];
  /** 이 피해보다 작으면 모은다 (0 = 안 모음: 전 모습 · 도파민 모드 아님) */
  private smallHit = 0;

  private addSmall(src: string, x: number, y: number, amount: number, color: string): void {
    for (const b of this.small) {
      if (b.src !== src || b.color !== color) continue;
      const dx = b.x - x;
      const dy = b.y - y;
      if (dx * dx + dy * dy > NUMS.dist * NUMS.dist) continue;
      b.sum += amount;
      b.x = x;
      b.y = y;
      return;
    }
    if (this.small.length >= 96) this.flushSmall(0);
    this.small.push({ src, x, y, sum: amount, t: 0, color });
  }

  /** 모은 지 NUMS.window 초가 된 것을 숫자 하나로 띄운다 */
  private updateSmall(dt: number, w: World | null): void {
    this.smallHit = w?.chaos && !w.config.fxOld ? w.stats.tapDamage * NUMS.small : 0;
    for (const b of this.small) b.t += dt;
    let write = 0;
    for (let i = 0; i < this.small.length; i++) {
      const b = this.small[i];
      if (b.t >= NUMS.window) this.numbers.add(b.x, b.y, b.sum, false, b.color);
      else this.small[write++] = b;
    }
    this.small.length = write;
  }

  private flushSmall(i: number): void {
    const b = this.small[i];
    if (!b) return;
    this.numbers.add(b.x, b.y, b.sum, false, b.color);
    this.small.splice(i, 1);
  }

  /** 장판 하나: 낸 무기 색으로 퍼지고 (ZONE.spread 초), 가장자리 고리 · 피어오르는 입자, 끝날 때 옅어진다 */
  private drawZone(w: World, z: Zone, k: number): void {
    const ctx = this.ctx;
    const src = w.srcOfChain(z.chainId);
    const spec = src ? ARMS[src] : undefined;
    const base = spec ? spec.p.color ?? CATEGORY_COLOR[spec.cat] : '#ff7a3c';
    const col = spec ? this.chaosFx.tone(src, base) : base;
    const age = z.maxTtl - z.ttl;
    const R = z.radius * (0.3 + 0.7 * easeOutCubic(clamp(age / ZONE.spread, 0, 1)));
    const end = clamp(z.ttl / 0.35, 0, 1);
    // 무기별 연출 (12-06, data/fx-artfx.ts): 불고리는 빈 불 고리, 전기장 · 성역 · 독 포자밭은 위에 얹는다
    const zfx = !w.isOld('artfx') && src ? ZONE_FX[src] : undefined;
    const fz: FxZone = { x: z.x, y: z.y, R, end, id: z.id, t: w.time };
    if (zfx === 'firering') {
      drawFireRing(ctx, fz);
      return;
    }
    if (LOOK.toon) {
      // 셀: 바닥에 칠한 표시 (옅은 평평한 칠 · 남색 + 그 색 두 톤 테 · 안쪽 굵은 토막 고리), 깜박임은 두 칸 계단
      const pulse = Math.floor(w.time * 2.5 + z.id * 0.37) % 2;
      const edge = () => {
        ctx.beginPath();
        for (let i = 0; i <= 40; i++) {
          const th = (i / 40) * TAU;
          const rr = R * (1 + 0.04 * Math.sin(th * 5 + w.time * 3 + z.id));
          if (i === 0) ctx.moveTo(z.x + Math.cos(th) * rr, z.y + Math.sin(th) * rr);
          else ctx.lineTo(z.x + Math.cos(th) * rr, z.y + Math.sin(th) * rr);
        }
        ctx.closePath();
      };
      const al = stepA(end, 2);
      // 그림 맞추기 (12-06): 원소 무기 (불 · 얼음 · 독 …) 장판은 그림체 물감 대신 원소 색
      const elem = !w.isOld('artfit') && !!elemOf(src);
      decal(ctx, edge, col, { fill: (0.09 + 0.04 * pulse) * (0.7 + 0.3 * k), rim: 0.9, w: 2.2, alpha: al, elem });
      decal(ctx, () => {
        ctx.beginPath();
        ctx.arc(z.x, z.y, R * 0.66, 0, TAU);
      }, col, { rim: 0.5, w: 2, dash: [5, 6], dashOff: -w.time * 12 - z.id, alpha: al, elem });
      ctx.globalAlpha = 1;
      ctx.fillStyle = col;
      const n = 3 + Math.min(4, Math.floor(z.radius / 18));
      for (let i = 0; i < n; i++) {
        const ph = (w.time * 0.8 + i / n + z.id * 0.37) % 1;
        const ang = z.id * 2.1 + i * 2.39996;
        const rr = R * 0.8 * Math.sqrt(((i * 0.618 + z.id * 0.29) % 1) * 0.85 + 0.15);
        ctx.globalAlpha = stepA(0.9 * Math.sin(Math.PI * ph) * end, 2);
        ctx.fillRect(z.x + Math.cos(ang) * rr - 1.5, z.y + Math.sin(ang) * rr * 0.75 - ph * 16 - 1.5, 3, 3);
      }
      ctx.globalAlpha = 1;
      if (zfx) drawZoneOverlay(ctx, zfx, fz);
      return;
    }
    ctx.globalAlpha = (0.2 + 0.3 * k) * end;
    const s = R * 2.4;
    ctx.drawImage(this.glow.get(col), z.x - s / 2, z.y - s / 2, s, s);
    ctx.globalAlpha = 0.45 * end;
    ctx.strokeStyle = col;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (let i = 0; i <= 40; i++) {
      const th = (i / 40) * TAU;
      const rr = R * (1 + 0.04 * Math.sin(th * 5 + w.time * 3 + z.id));
      if (i === 0) ctx.moveTo(z.x + Math.cos(th) * rr, z.y + Math.sin(th) * rr);
      else ctx.lineTo(z.x + Math.cos(th) * rr, z.y + Math.sin(th) * rr);
    }
    ctx.stroke();
    // 피어오르는 입자 (장판마다 같은 자리에서 반복, 깜박이지 않게)
    ctx.fillStyle = col;
    const n = 4 + Math.min(6, Math.floor(z.radius / 14));
    for (let i = 0; i < n; i++) {
      const ph = (w.time * 0.8 + i / n + z.id * 0.37) % 1;
      const ang = z.id * 2.1 + i * 2.39996;
      const rr = R * 0.8 * Math.sqrt(((i * 0.618 + z.id * 0.29) % 1) * 0.85 + 0.15);
      ctx.globalAlpha = 0.75 * Math.sin(Math.PI * ph) * end;
      const sz = 1.4 + 1.6 * ph;
      ctx.fillRect(z.x + Math.cos(ang) * rr - sz / 2, z.y + Math.sin(ang) * rr * 0.75 - ph * 16 - sz / 2, sz, sz);
    }
    if (zfx) {
      ctx.globalAlpha = 1;
      drawZoneOverlay(ctx, zfx, fz);
    }
  }

  /** 무기별 연출: 얼리는 장판 (타르 · 빙판 · 눈밭) 이 남긴 바닥 자국 (sim 'patch', 꼬리표 artfx) */
  private drawPatches(w: World): void {
    const c = w.chaos;
    if (!c || w.isOld('artfx')) return;
    const ctx = this.ctx;
    for (const a of c.actors) {
      if (a.kind !== 'patch' || !a.src) continue;
      const kind = PATCH_FX[a.src];
      if (kind) drawPatch(ctx, kind, a.x, a.y, a.r, a.t, a.ttl, a.id, w.time);
    }
    ctx.globalAlpha = 1;
  }

  // ─── 체감 (V): 맞은 적 번쩍 · 피해 숫자 크기 (data/feel-v.ts). 전 모습(fxOld) · 도파민 모드 아님이면 예전 그대로 ─────

  /** 예전 모습으로 그리나 · 탭 기준 피해 D · 지금 판 시각 (draw 맨 앞에서) */
  private feelOld = true;
  private feelD = 0;
  private feelNow = 0;
  /** 적마다 번쩍 시작 시각 · 색 */
  private readonly feelFlash = new Map<number, { at: number; col: string }>();
  /** 최근에 맞힌 자리 · 무기 (번쩍 색을 고르려고, 0.2초 남김) */
  private feelHits: { x: number; y: number; src: string; at: number }[] = [];

  private feelFrame(w: World | null): void {
    this.feelOld = !w?.chaos || !!w.config.fxOld;
    this.feelD = w?.stats.tapDamage ?? 0;
    this.feelNow = w?.time ?? 0;
    if (this.feelHits.length) this.feelHits = this.feelHits.filter((h) => this.feelNow - h.at < 0.2);
    if (this.feelFlash.size > 400) for (const [id, f] of this.feelFlash) if (this.feelNow - f.at > 1) this.feelFlash.delete(id);
  }

  private feelNoteHit(e: Extract<SimEvent, { type: 'hit' }>): void {
    if (this.feelOld || !e.src || this.feelHits.length >= 240) return;
    this.feelHits.push({ x: e.x, y: e.y, src: e.src, at: this.feelNow });
  }

  /**
   * 맞은 적 번쩍 (D3): 순백 대신 적 색과 맞힌 무기 색을 반반 (무기를 모르면 흰빛과 반반), 같은 적은 0.15초에 한 번까지
   * (광선 · 번개가 지지는 동안 내내 하얗지 않게). 번쩍이 아니면 ''
   */
  private feelHitFlash(e: Enemy, t: number): string {
    if (this.feelOld || !LOOK.flat) return t - e.lastHitAt < 0.06 ? '#ffffff' : '';
    const F = FEEL_V.flash;
    let f = this.feelFlash.get(e.id);
    if (e.lastHitAt >= 0 && t - e.lastHitAt < F.len && (!f || e.lastHitAt >= f.at + F.gap)) {
      let src = '';
      let best = (e.radius + 14) ** 2;
      for (const h of this.feelHits) {
        const d = (h.x - e.x) ** 2 + (h.y - e.y) ** 2;
        if (d <= best) {
          best = d;
          src = h.src;
        }
      }
      // 무기 색은 옅게 (번쩍이 어둡게 가라앉지 않게)
      const wc = src && ARMS[src] ? feelMix(this.chaosFx.srcCol(src, CATEGORY_COLOR[ARMS[src].cat]), '#ffffff', F.light) : '#ffffff';
      f = { at: e.lastHitAt, col: feelMix(e.def.color, wc, F.mix) };
      this.feelFlash.set(e.id, f);
    }
    return f && t - f.at < F.len ? f.col : '';
  }

  /** 피해 숫자 크기 (px) = 11 + 3·log2(한 방 ÷ 그 무기 기본 한 방), 11~22. 0 = 예전 크기 */
  private feelNumSize(amount: number, src: string | undefined): number {
    const spec = src ? ARMS[src] : undefined;
    if (this.feelOld || !spec || this.feelD <= 0) return 0;
    const N = FEEL_V.num;
    const base = (spec.p.dmg ?? spec.p.dps ?? 1) * this.feelD;
    return clamp(N.base + N.perDouble * Math.log2(Math.max(1e-6, amount / base)), N.min, N.max);
  }

  // ─── 개선 punch: 타격감 (data/fix-punch.ts, feedback/Punch.ts). 그림 · 화면 시간만 (sim 은 읽기만) ───
  // 고치기 전 모습 (RunConfig.olds 'punch') · 다듬기 전 (fxOld) 이면 아무것도 안 하고 예전 처치 불똥 그대로

  /** 묵직한 순간 고르기 · 화면 멈칫 시계. App.frame · 미리보기 runtime 이 punchStop 으로 루프 시간에 곱한다 */
  readonly punch = new Punch();
  private punchOn = false;
  private punchW: World | null = null;
  /** 지난 프레임 적 (자리 · 체력 · 마지막 맞은 시각): 맞아 깎인 몫 · 죽을 때 넘친 피해 */
  private readonly punchPrev = new Map<number, { x: number; y: number; hp: number; max: number; r: number; at: number; g: number }>();
  private punchGen = 0;
  /** 적마다 맞은 반응 (그림만): 시작 판 시각 · 밀림 px · 방향 · 찌그러짐 */
  private readonly punchBodies = new Map<number, { at: number; mag: number; dx: number; dy: number; sq: number }>();
  /** 최근 터짐 (밀리는 방향): 판 시각 */
  private punchBlasts: { x: number; y: number; r: number; t: number }[] = [];
  private punchHit = { x: NaN, y: NaN, a: 0 };
  /** 이번 스텝: 가장 크게 넘친 처치 (적 체력의 배) · 처치 고리 수 */
  private punchOver = 0;
  private punchRingN = 0;
  /** 이번 스텝들의 큰 순간 세기 (소리 · 진동이 punchTakeHeavy 로 가져감) */
  private punchHeavy = 0;
  /** 조각: 자리 · 빠르기 · 나이 · 수명 · 크기 · 돌기 · 색 번호 (구조체 배열, 고정 용량) */
  private readonly pbX = new Float32Array(PUNCH.bits.max);
  private readonly pbY = new Float32Array(PUNCH.bits.max);
  private readonly pbVx = new Float32Array(PUNCH.bits.max);
  private readonly pbVy = new Float32Array(PUNCH.bits.max);
  private readonly pbT = new Float32Array(PUNCH.bits.max);
  private readonly pbLife = new Float32Array(PUNCH.bits.max);
  private readonly pbSize = new Float32Array(PUNCH.bits.max);
  private readonly pbRot = new Float32Array(PUNCH.bits.max);
  private readonly pbSpin = new Float32Array(PUNCH.bits.max);
  private readonly pbCol = new Uint8Array(PUNCH.bits.max);
  private pbN = 0;
  private pbBudget = 0;
  /** 조각 색 (적 색 · 그 어두운 테두리) */
  private readonly pbColors: { fill: string; edge: string }[] = [];
  /** 부풀며 사라지는 몸 */
  private punchPops: { x: number; y: number; r: number; shape: EnemyShape; color: string; light: string; edge: string; t: number }[] = [];
  /** 연쇄 ×N: 자리 · 처치 수 · 마지막으로 커진 뒤 (그림 시간) · 커짐 시계 · 마지막 처치 판 시각 · 색 */
  private punchTags: { x: number; y: number; n: number; t: number; pop: number; at: number; color: string }[] = [];

  /** 실제 시간으로 줄어드는 화면 멈칫: 멈춘 동안 0 (루프 · 그림 시간에 곱한다), 아니면 1 */
  punchStop(realDt: number): number {
    return this.punch.update(realDt);
  }

  /** 지난 스텝들의 큰 순간 세기 (0 없음 · 1 · 2 · 3 보스 처치) 를 가져가고 비운다 */
  punchTakeHeavy(): number {
    const h = this.punchHeavy;
    this.punchHeavy = 0;
    return h;
  }

  /** 이 판에 타격감 개선이 켜져 있나 (소리 · 진동이 같이 본다) */
  get punchActive(): boolean {
    return this.punchOn;
  }

  private punchReset(): void {
    this.punch.reset();
    this.punchPrev.clear();
    this.punchBodies.clear();
    this.punchBlasts = [];
    this.pbN = 0;
    this.punchPops = [];
    this.punchTags = [];
    this.punchHeavy = this.punchOver = this.punchRingN = 0;
  }

  /** 그리기 앞: 켜짐 · 조각 · 몸 · 글 움직이기, 새로 맞은 적 반응 정하기 (지난 프레임과 비교) */
  private punchFrame(w: World | null, dt: number): void {
    this.punchOn = punchOnFor(w);
    this.punchW = w;
    this.pbBudget = PUNCH.bits.perFrame;
    // 조각: 중력 · 끌림, 수명이 끝나면 뒤의 것을 당겨 채운다
    if (this.pbN) {
      const B = PUNCH.bits;
      const drag = Math.exp(-B.drag * dt);
      let wr = 0;
      for (let i = 0; i < this.pbN; i++) {
        const t = this.pbT[i] + dt;
        if (t >= this.pbLife[i]) continue;
        this.pbT[wr] = t;
        this.pbVx[wr] = this.pbVx[i] * drag;
        this.pbVy[wr] = this.pbVy[i] * drag + B.gravity * dt;
        this.pbX[wr] = this.pbX[i] + this.pbVx[wr] * dt;
        this.pbY[wr] = this.pbY[i] + this.pbVy[wr] * dt;
        this.pbLife[wr] = this.pbLife[i];
        this.pbSize[wr] = this.pbSize[i];
        this.pbRot[wr] = this.pbRot[i] + this.pbSpin[i] * dt;
        this.pbSpin[wr] = this.pbSpin[i];
        this.pbCol[wr] = this.pbCol[i];
        wr++;
      }
      this.pbN = wr;
    }
    if (this.punchPops.length) {
      for (const p of this.punchPops) p.t += dt;
      this.punchPops = this.punchPops.filter((p) => p.t < PUNCH.pop.sec);
    }
    if (this.punchTags.length) {
      for (const g of this.punchTags) ((g.t += dt), (g.pop += dt));
      this.punchTags = this.punchTags.filter((g) => g.t < PUNCH.chain.life);
    }
    if (!this.punchOn || !w) return;
    const now = w.time;
    if (this.punchBlasts.length) this.punchBlasts = this.punchBlasts.filter((b) => now - b.t <= 0.1);
    const H = PUNCH.hit;
    const g = ++this.punchGen;
    for (const e of w.enemies) {
      if (e.dead) continue;
      let p = this.punchPrev.get(e.id);
      if (e.lastHitAt >= 0 && (!p || e.lastHitAt > p.at)) {
        const b = this.punchBodies.get(e.id);
        if (!b || e.lastHitAt - b.at >= H.gap) {
          // 밀리는 방향: 이 적을 덮은 최근 터짐의 가운데 → 적, 없으면 위 (받침이 아래에서 쏘니까) 조금 옆으로
          let dx = (((e.id * 37) % 7) - 3) * 0.08;
          let dy = -1;
          let best = Infinity;
          for (const q of this.punchBlasts) {
            const d2 = (e.x - q.x) ** 2 + (e.y - q.y) ** 2;
            if (d2 < best && d2 <= (q.r + e.radius) ** 2 && d2 > 1) ((best = d2), (dx = e.x - q.x), (dy = e.y - q.y));
          }
          const len = Math.hypot(dx, dy) || 1;
          const frac = p ? Math.max(0, p.hp - e.hp) / Math.max(1, e.maxHp) : 0.1;
          const boss = e.def.boss ? H.boss : 1;
          const nb = { at: e.lastHitAt, mag: Math.min(H.knockMax, H.knock + H.knockK * frac) * boss, dx: dx / len, dy: dy / len, sq: Math.min(1, 0.45 + 2.5 * frac) * boss };
          this.punchBodies.set(e.id, nb);
        }
      }
      if (!p) {
        p = { x: e.x, y: e.y, hp: e.hp, max: e.maxHp, r: e.radius, at: e.lastHitAt, g };
        this.punchPrev.set(e.id, p);
      } else ((p.x = e.x), (p.y = e.y), (p.hp = e.hp), (p.max = e.maxHp), (p.r = e.radius), (p.at = e.lastHitAt), (p.g = g));
    }
    // 이번 프레임에 안 보인 적 (죽음 · 나감: 죽은 자리 찾기는 이 프레임 앞에서 끝났다) 은 지운다
    for (const [id, p] of this.punchPrev) if (p.g !== g) (this.punchPrev.delete(id), this.punchBodies.delete(id));
  }

  /** 이벤트 하나: 맞은 자리 · 터짐 기억, 처치는 조각 · 몸 · 연쇄 표시 */
  private punchNote(e: SimEvent): void {
    if (!this.punchOn) return;
    switch (e.type) {
      case 'hit':
        this.punchHit.x = e.x;
        this.punchHit.y = e.y;
        this.punchHit.a = e.amount;
        break;
      case 'explosion':
        if (this.punchBlasts.length < 48) this.punchBlasts.push({ x: e.x, y: e.y, r: e.radius, t: this.punchW?.time ?? 0 });
        break;
      case 'kill':
        this.punchKill(e);
        break;
      default:
        break;
    }
  }

  private punchKill(e: Extract<SimEvent, { type: 'kill' }>): void {
    const def = getEnemyDef(e.kind);
    // 지난 프레임의 그 적 (가장 가까운): 죽이기 전 체력 → 넘친 피해
    let prev: { hp: number; max: number; r: number } | null = null;
    let id = -1;
    let bd = (def.radius + 8) ** 2;
    for (const [k, p] of this.punchPrev) {
      const d = (p.x - e.x) ** 2 + (p.y - e.y) ** 2;
      if (d < bd) ((bd = d), (prev = p), (id = k));
    }
    const r = prev?.r ?? def.radius;
    const blow = this.punchHit.x === e.x && this.punchHit.y === e.y ? this.punchHit.a : 0;
    const over = prev && blow > 0 ? Math.max(0, blow - prev.hp) / Math.max(1, prev.max) : 0;
    if (over > this.punchOver) this.punchOver = over;
    // 조각이 튀는 쪽: 맞아 밀린 쪽으로 (없으면 위)
    const body = id >= 0 ? this.punchBodies.get(id) : undefined;
    const B = PUNCH.bits;
    const oc = Math.min(B.overCap, over);
    const n = e.boss ? B.boss : Math.round((B.base + B.perR * r) * (1 + B.overMul * oc));
    this.punchBits(e.x, e.y, n, def.color, body?.dx ?? 0, body?.dy ?? -1, 1 + 0.25 * oc, r);
    if (this.punchPops.length < PUNCH.pop.max) {
      this.punchPops.push({ x: e.x, y: e.y, r, shape: def.shape, color: def.color, light: mixHex(def.color, '#ffffff', PUNCH.pop.light), edge: shade(def.color, 0.38), t: 0 });
    }
    // 연쇄: 셋부터 그 자리 "연쇄 ×N" (이어지면 같은 글이 커진다) + 단계마다 커지는 고리
    const N = e.chainKills;
    const C = PUNCH.chain;
    if (N < C.min) return;
    const col = chainColor(N);
    const R = PUNCH.ring;
    if (this.punchRingN < R.perStep) {
      this.punchRingN++;
      this.rings.add(e.x, e.y, R.r0 * 0.4, R.r0 + R.perKill * Math.min(N, R.cap), col, R.life, Math.min(R.wMax, R.w0 + R.perKillW * N));
    }
    const now = this.punchW?.time ?? 0;
    let tag = this.punchTags.find((g) => g.n === N - 1 && now - g.at <= C.link);
    if (tag) {
      tag.n = N;
      tag.x += (e.x - tag.x) * 0.35;
      tag.y += (e.y - C.above - tag.y) * 0.35;
    } else {
      if (this.punchTags.length >= C.max) {
        // 가득이면 가장 작은 것을 뺀다
        let lo = 0;
        for (let i = 1; i < this.punchTags.length; i++) if (this.punchTags[i].n < this.punchTags[lo].n) lo = i;
        if (this.punchTags[lo].n > N) return;
        this.punchTags.splice(lo, 1);
      }
      tag = { x: e.x, y: e.y - C.above, n: N, t: 0, pop: 0, at: now, color: col };
      this.punchTags.push(tag);
    }
    tag.t = 0;
    tag.pop = 0;
    tag.at = now;
    tag.color = col;
  }

  /** 적 색 조각 n 개: 반쯤은 (dx, dy) 쪽으로, 나머지는 사방 */
  private punchBits(x: number, y: number, n: number, color: string, dx: number, dy: number, sp: number, r: number): void {
    const B = PUNCH.bits;
    n = Math.min(n, this.pbBudget, B.max - this.pbN);
    if (n <= 0) return;
    this.pbBudget -= n;
    let ci = this.pbColors.findIndex((c) => c.fill === color);
    if (ci < 0) {
      if (this.pbColors.length >= 32) this.pbColors.length = 0;
      ci = this.pbColors.push({ fill: color, edge: shade(color, 0.38) }) - 1;
    }
    const base = Math.atan2(dy, dx);
    const big = Math.min(1.6, 0.8 + r / 22);
    for (let k = 0; k < n; k++) {
      const i = this.pbN++;
      const a = k % 2 === 0 ? base + (Math.random() - 0.5) * 1.6 : Math.random() * TAU;
      const v = (B.speed[0] + Math.random() * (B.speed[1] - B.speed[0])) * sp;
      const off = Math.random() * r * 0.6;
      this.pbX[i] = x + Math.cos(a) * off;
      this.pbY[i] = y + Math.sin(a) * off;
      this.pbVx[i] = Math.cos(a) * v;
      this.pbVy[i] = Math.sin(a) * v - 40;
      this.pbT[i] = 0;
      this.pbLife[i] = B.life[0] + Math.random() * (B.life[1] - B.life[0]);
      this.pbSize[i] = (B.size[0] + Math.random() * (B.size[1] - B.size[0])) * big;
      this.pbRot[i] = Math.random() * TAU;
      this.pbSpin[i] = (Math.random() - 0.5) * 18;
      this.pbCol[i] = ci;
    }
  }

  /** 한 스텝 끝: 묵직한 순간 → 멈칫 · 흔들림 · 이정표 고리 */
  private punchStep(events: readonly SimEvent[]): void {
    const w = this.punchW;
    const over = this.punchOver;
    this.punchOver = 0;
    this.punchRingN = 0;
    if (!this.punchOn || !w) return;
    const m = this.punch.step(events, w, over);
    if (!m) return;
    const cap = PUNCH.shake.cap;
    if (m.shake > 0 && this.shake.trauma < cap) this.shake.trauma = Math.min(cap, this.shake.trauma + m.shake);
    if (m.heavy > this.punchHeavy) this.punchHeavy = m.heavy;
    if (m.mile) {
      // 연쇄 이정표: 그 자리 큰 고리 (연쇄 색)
      const col = chainColor(m.mile);
      this.rings.add(m.x, m.y, 12, Math.min(120, 46 + m.mile * 1.2), col, 0.42, 3.5);
    }
  }

  /** 맞은 적: 맞은 쪽 반대로 몇 px · 맞은 축으로 찌그러짐 (drawEnemy 의 translate 바로 뒤, 그림만) */
  private punchEnemy(e: Enemy): void {
    if (!this.punchOn) return;
    const b = this.punchBodies.get(e.id);
    if (!b) return;
    const age = (this.punchW?.time ?? 0) - b.at;
    if (age < 0 || age >= PUNCH.hit.sec) return;
    const k = 1 - age / PUNCH.hit.sec;
    const kk = k * k;
    const ctx = this.ctx;
    ctx.translate(b.dx * b.mag * kk, b.dy * b.mag * kk);
    const s = PUNCH.hit.squash * b.sq * kk;
    if (s > 0.01) {
      const a = Math.atan2(b.dy, b.dx);
      ctx.rotate(a);
      ctx.scale(1 - s, 1 + s * 0.8);
      ctx.rotate(-a);
    }
  }

  /** 조각 · 부풀며 사라지는 몸 (피해 숫자 아래) */
  private punchDrawUnder(): void {
    if (!this.pbN && !this.punchPops.length) return;
    const ctx = this.ctx;
    for (const p of this.punchPops) {
      const q = p.t / PUNCH.pop.sec;
      ctx.save();
      ctx.translate(p.x, p.y);
      const sc = 1 + PUNCH.pop.grow * easeOutCubic(q);
      ctx.scale(sc, sc);
      shapePath(ctx, p.shape, p.r);
      ctx.globalAlpha = 0.85 * (1 - q);
      ctx.fillStyle = q < 0.35 ? p.light : p.color;
      ctx.fill();
      ctx.lineWidth = 2 / sc;
      ctx.strokeStyle = p.edge;
      ctx.stroke();
      ctx.restore();
    }
    if (!this.pbN) return;
    // 조각: 색마다 두 번에 (어두운 테두리 몫 = 조금 큰 어두운 네모, 그 위에 적 색 네모. 선 긋기보다 싸다), 끝에 작아짐
    ctx.globalAlpha = 1;
    for (let ci = 0; ci < this.pbColors.length; ci++) {
      if (!this.punchQuads(ci, 0.85)) continue;
      ctx.fillStyle = this.pbColors[ci].edge;
      ctx.fill();
      this.punchQuads(ci, 0);
      ctx.fillStyle = this.pbColors[ci].fill;
      ctx.fill();
    }
  }

  /** 색 ci 조각들의 네모 길 (반 변 + grow px). 하나라도 있으면 true */
  private punchQuads(ci: number, grow: number): boolean {
    const ctx = this.ctx;
    let any = false;
    ctx.beginPath();
    for (let i = 0; i < this.pbN; i++) {
      if (this.pbCol[i] !== ci) continue;
      const left = this.pbLife[i] - this.pbT[i];
      const h0 = this.pbSize[i] * Math.min(1, left / 0.15) * 0.5;
      if (h0 < 0.3) continue;
      any = true;
      const h = h0 + grow;
      const c = Math.cos(this.pbRot[i]) * h;
      const s = Math.sin(this.pbRot[i]) * h;
      const x = this.pbX[i];
      const y = this.pbY[i];
      ctx.moveTo(x + c - s, y + s + c);
      ctx.lineTo(x - c - s, y - s + c);
      ctx.lineTo(x - c + s, y - s - c);
      ctx.lineTo(x + c + s, y + s - c);
      ctx.closePath();
    }
    return any;
  }

  /** "연쇄 ×N": N 이 클수록 크고 연쇄 색, 이어질 때마다 커졌다 돌아온다 (단단한 색 + 어두운 테두리) */
  private punchDrawOver(): void {
    if (!this.punchTags.length) return;
    const ctx = this.ctx;
    const C = PUNCH.chain;
    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    for (const g of this.punchTags) {
      const px = Math.round(Math.min(C.maxPx, C.base + C.perKill * (g.n - C.min)));
      const pop = 1 + C.popScale * Math.max(0, 1 - g.pop / C.popSec);
      const q = g.t / C.life;
      const x = clamp(g.x, 34 + px, FW - 34 - px);
      const y = clamp(g.y - C.rise * q, C.top, LINE_Y - 12);
      ctx.globalAlpha = q > 0.7 ? (1 - q) / 0.3 : 1;
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(pop, pop);
      ctx.font = `900 ${px}px ${FONT}`;
      const text = `연쇄 ×${g.n}`;
      ctx.lineWidth = Math.max(3, px * 0.22);
      ctx.strokeStyle = shade(g.color, 0.22);
      ctx.strokeText(text, 0, 0);
      ctx.fillStyle = g.color;
      ctx.fillText(text, 0, 0);
      ctx.restore();
    }
    ctx.restore();
  }

  // ─── 개선 tension: 방어선 앞 긴장 (data/fix-tension.ts, feedback/Tension.ts). 그림 · 화면 시간만 (아슬 경험치는 sim) ───
  // 고치기 전 모습 (RunConfig.olds 'tension') · 다듬기 전 (fxOld) · 벽 · 다른 판 규칙이면 아무것도 안 함.
  // 네온 없음: 단단한 색 + 어두운 테두리, 판 위로는 선 눈금 (최대 9px) · 가까운 적 꺾쇠 · 글만 (화면을 물들이지 않음)

  /** 신호 고르기 · 멈칫 시계. App.frame · 미리보기 runtime 이 tensionStop 으로 루프 시간에 곱한다 */
  readonly tension = new Tension();
  private tzOn = false;
  /** 지난 프레임 목숨 (깎인 칸 번호) */
  private tzLife = -1;
  /** 그림 시계 (깜빡임) */
  private tzTime = 0;
  /** 선에 금: 자리 · 나이 */
  private tzCracks: { x: number; t: number }[] = [];
  /** "−N": 자리 · 수 · 나이 */
  private tzMinus: { x: number; n: number; t: number }[] = [];
  /** 깨진 목숨 칸: 칸 번호 · 나이 */
  private tzLost: { i: number; t: number }[] = [];
  /** 목숨 칸 조각 (HUD): 자리 · 빠르기 · 나이 · 돌기 */
  private tzBits: { x: number; y: number; vx: number; vy: number; t: number; rot: number; spin: number }[] = [];
  private tzFlash = 0;
  /** 아슬 경험치 점: 처치 자리 → 경험치 막대 */
  private tzOrbs: { x: number; y: number; t: number }[] = [];
  private tzXpFlash = 0;
  /** 선 눈금 색 (가까움 8칸) */
  private readonly tzTickCols = Array.from({ length: 8 }, (_, k) => mixHex(TENSION.tick.far, TENSION.tick.near, k / 7));

  /** 실제 시간으로 줄어드는 멈칫 (목숨 깎임 · 선 바로 앞 아슬): 멈춘 동안 0, 아니면 1 */
  tensionStop(realDt: number): number {
    return this.tension.update(realDt);
  }

  /** 소리 · 진동 몫 (심장 · 아슬 · 깎임) 을 가져가고 비운다 */
  tensionTake(): TensionCue {
    return this.tension.take();
  }

  /** 이 판에 긴장 개선이 켜져 있나 (소리 · 진동이 같이 본다) */
  get tensionActive(): boolean {
    return this.tzOn;
  }

  private tensionReset(): void {
    this.tension.reset();
    this.tzLife = -1;
    this.tzCracks = [];
    this.tzMinus = [];
    this.tzLost = [];
    this.tzBits = [];
    this.tzOrbs = [];
    this.tzFlash = this.tzXpFlash = 0;
  }

  /** 이벤트 하나: 아슬 → 글 · 경험치 점, 깎임 → 멈칫 · 흔들림 · 금 · −N · 목숨 칸 조각 · 테두리 */
  private tensionNote(e: SimEvent): void {
    if (!this.tzOn) return;
    const t = this.punchW?.time ?? 0;
    if (e.type === 'clutch') {
      this.tension.note(e, t);
      if (e.xp > 0 && this.tzOrbs.length < TENSION.clutch.orbMax) this.tzOrbs.push({ x: e.x, y: e.y, t: 0 });
    } else if (e.type === 'leak') {
      this.tension.note(e, t);
      const L = TENSION.leak;
      this.shake.add(L.shake);
      this.tzFlash = 1;
      this.tzCracks.push({ x: e.x, t: 0 });
      if (this.tzCracks.length > 6) this.tzCracks.shift();
      this.tzMinus.push({ x: e.x, n: e.damage, t: 0 });
      if (this.tzMinus.length > 5) this.tzMinus.shift();
      // 깎인 칸: 지난 프레임 목숨부터 아래로
      const from = this.tzLife >= 0 ? this.tzLife : 0;
      for (let k = 1; k <= Math.min(e.damage, 5); k++) {
        const i = Math.floor(from - k);
        if (i < 0) break;
        this.tzLost.push({ i, t: 0 });
        const cx = 16 + i * 15;
        for (let j = 0; j < L.bits; j++) {
          const a = (j / L.bits) * TAU + Math.random() * 0.6;
          const v = 50 + Math.random() * 70;
          this.tzBits.push({ x: cx, y: 20, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 40, t: 0, rot: Math.random() * TAU, spin: (Math.random() - 0.5) * 16 });
        }
      }
      if (this.tzBits.length > 60) this.tzBits.splice(0, this.tzBits.length - 60);
      this.tzLife = Math.max(0, from - e.damage);
    }
  }

  /** 그리기 앞: 켜짐 · 신호 (선 눈금 · 적 표시 · 심장) · 글 · 조각 나이 */
  private tensionFrame(w: World | null, dt: number): void {
    this.tzOn = tensionOnFor(w);
    this.tzTime += dt;
    this.tzFlash = Math.max(0, this.tzFlash - dt / TENSION.leak.frameSec);
    this.tzXpFlash = Math.max(0, this.tzXpFlash - dt * 3);
    if (this.tzCracks.length) {
      for (const c of this.tzCracks) c.t += dt;
      this.tzCracks = this.tzCracks.filter((c) => c.t < TENSION.leak.crack);
    }
    if (this.tzMinus.length) {
      for (const m of this.tzMinus) m.t += dt;
      this.tzMinus = this.tzMinus.filter((m) => m.t < TENSION.leak.text);
    }
    if (this.tzLost.length) {
      for (const l of this.tzLost) l.t += dt;
      this.tzLost = this.tzLost.filter((l) => l.t < 0.35);
    }
    if (this.tzBits.length) {
      for (const b of this.tzBits) {
        b.t += dt;
        b.vy += 320 * dt;
        b.x += b.vx * dt;
        b.y += b.vy * dt;
        b.rot += b.spin * dt;
      }
      this.tzBits = this.tzBits.filter((b) => b.t < 0.6);
    }
    if (this.tzOrbs.length) {
      for (const o of this.tzOrbs) o.t += dt;
      const before = this.tzOrbs.length;
      this.tzOrbs = this.tzOrbs.filter((o) => o.t < TENSION.clutch.orbSec);
      if (this.tzOrbs.length < before) this.tzXpFlash = 1;
    }
    if (!this.tzOn || !w) {
      if (!this.tzOn) this.tension.reset();
      return;
    }
    this.tension.frame(w, dt);
    this.tzLife = w.life;
  }

  /** 선 눈금: 선 zone 안 적 아래 선 위에 솟는 막대 (가까울수록 높고 주황, 아주 가까우면 깜빡) + 깎인 자리 금 */
  private tensionDrawLine(): void {
    if (!this.tzOn) return;
    const ctx = this.ctx;
    const K = TENSION.tick;
    const cells = this.tension.cells;
    const blinkOff = Math.floor(this.tzTime * K.blink * 2) % 2 === 1;
    // 색 (8칸) × 깜빡 (2) 묶음마다 한 번에 칠한다 (막대 수십 개를 한 번씩 칠하지 않게)
    ctx.save();
    ctx.lineWidth = 1;
    ctx.strokeStyle = K.edge;
    for (let pass = 0; pass < 16; pass++) {
      const col = pass & 7;
      const dim = pass >= 8;
      let any = false;
      ctx.beginPath();
      for (let i = 0; i < cells.length; i++) {
        const v = cells[i];
        if (v <= 0.01 || Math.min(7, Math.round(v * 7)) !== col || (v >= K.blinkQ && blinkOff) !== dim) continue;
        const h = K.h0 + (K.h1 - K.h0) * v ** 1.3;
        ctx.rect(i * K.cell + 1.5, LINE_Y - 1 - h, K.cell - 3, h - 1);
        any = true;
      }
      if (!any) continue;
      ctx.globalAlpha = dim ? 0.5 : 1;
      ctx.fillStyle = this.tzTickCols[col];
      ctx.fill();
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    // 깎인 자리: 선이 갈라진 금 (어두운 홈 + 갈라진 선), 사라지며 옅어짐
    for (const c of this.tzCracks) {
      const a = 1 - c.t / TENSION.leak.crack;
      ctx.globalAlpha = a;
      ctx.fillStyle = '#0b0c10';
      ctx.fillRect(c.x - 7, LINE_Y - 3, 14, 6);
      ctx.strokeStyle = '#ff4d6d';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(c.x - 7, LINE_Y);
      ctx.lineTo(c.x - 3, LINE_Y - 5 - 6 * a);
      ctx.lineTo(c.x + 1, LINE_Y + 2);
      ctx.lineTo(c.x + 4, LINE_Y - 8 - 8 * a);
      ctx.lineTo(c.x + 7, LINE_Y);
      ctx.stroke();
    }
    ctx.restore();
  }

  /** 적 표시: 선 close 안 가장 가까운 몇 마리 아래에 꺾쇠 ⌄ (선 쪽, 아주 가까우면 두 겹), 가까울수록 크고 빨리 깜빡. 돌격형 ▼ 몸과 헷갈리지 않게 속이 빈 꺾쇠 */
  private tensionDrawMarks(): void {
    if (!this.tzOn || !this.tension.marks.length) return;
    const ctx = this.ctx;
    const M = TENSION.mark;
    ctx.save();
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    for (const m of this.tension.marks) {
      const rate = M.blink[0] + (M.blink[1] - M.blink[0]) * m.q;
      ctx.globalAlpha = Math.sin(this.tzTime * rate * TAU) > -0.3 ? 1 : 0.4;
      const sz = M.s0 + (M.s1 - M.s0) * m.q;
      const n = m.q >= 0.55 ? 2 : 1;
      const y0 = Math.min(LINE_Y - 3 - sz * 0.55 - (n - 1) * sz * 0.6, m.y + m.r + M.gap + sz * 0.3);
      ctx.beginPath();
      for (let k = 0; k < n; k++) {
        const y = y0 + k * sz * 0.6;
        ctx.moveTo(m.x - sz, y - sz * 0.3);
        ctx.lineTo(m.x, y + sz * 0.55);
        ctx.lineTo(m.x + sz, y - sz * 0.3);
      }
      ctx.lineWidth = 4.2;
      ctx.strokeStyle = M.edge;
      ctx.stroke();
      ctx.lineWidth = 2.2;
      ctx.strokeStyle = M.col;
      ctx.stroke();
    }
    ctx.restore();
  }

  /** 아슬 글 · "−N" (단단한 색 + 어두운 테두리) */
  private tensionDrawOver(): void {
    if (!this.tension.tags.length && !this.tzMinus.length) return;
    const ctx = this.ctx;
    const C = TENSION.clutch;
    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    for (const g of this.tension.tags) {
      const q = g.t / C.life;
      const pop = 1 + 0.5 * Math.max(0, 1 - g.pop / 0.12);
      const px = Math.min(C.px + 4, C.px + (g.n - 1));
      const x = clamp(g.x, 30, FW - 30);
      // 선 바로 위 "−N" 과 안 겹치게 조금 위에
      const y = clamp(g.y - 30 - 14 * q, 120, LINE_Y - 46);
      ctx.globalAlpha = q > 0.7 ? (1 - q) / 0.3 : 1;
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(pop, pop);
      ctx.font = `900 ${px}px ${FONT}`;
      const text = g.n > 1 ? `아슬 ×${g.n}` : '아슬!';
      ctx.lineWidth = 4;
      ctx.strokeStyle = C.edge;
      ctx.strokeText(text, 0, 0);
      ctx.fillStyle = C.col;
      ctx.fillText(text, 0, 0);
      ctx.restore();
    }
    const L = TENSION.leak;
    for (const m of this.tzMinus) {
      const q = m.t / L.text;
      const pop = 1 + 0.6 * Math.max(0, 1 - m.t / 0.12);
      ctx.globalAlpha = q > 0.6 ? (1 - q) / 0.4 : 1;
      ctx.save();
      ctx.translate(clamp(m.x, 24, FW - 24), LINE_Y - 15 - 14 * q);
      ctx.scale(pop, pop);
      ctx.font = `900 ${L.px}px ${FONT}`;
      ctx.lineWidth = 5;
      ctx.strokeStyle = TENSION.heart.edge;
      ctx.strokeText(`−${m.n}`, 0, 0);
      ctx.fillStyle = TENSION.heart.col;
      ctx.fillText(`−${m.n}`, 0, 0);
      ctx.restore();
    }
    ctx.restore();
  }

  /** HUD: 마지막 목숨 테두리 · 뛰는 목숨 칸, 깎일 때 테두리 번쩍 · 깨진 칸 · 조각, 아슬 경험치 점 · 막대 반짝 */
  private tensionDrawHud(w: World, _dt: number): void {
    if (!this.tension.last && this.tzFlash <= 0 && !this.tzLost.length && !this.tzBits.length && !this.tzOrbs.length && this.tzXpFlash <= 0) return;
    const ctx = this.ctx;
    const H = TENSION.heart;
    ctx.save();
    // 마지막 목숨: 테두리 (판 가장자리 3px 만) 가 박동에 맞춰, 남은 칸이 뛴다
    const p = this.tension.heartPulse();
    if (this.tension.last) {
      ctx.globalAlpha = H.alpha[0] + (H.alpha[1] - H.alpha[0]) * p;
      ctx.strokeStyle = H.col;
      ctx.lineWidth = H.frame;
      ctx.strokeRect(H.frame / 2, H.frame / 2, FW - H.frame, FH - H.frame);
      ctx.strokeStyle = H.edge;
      ctx.lineWidth = 1;
      ctx.strokeRect(H.frame + 0.5, H.frame + 0.5, FW - 2 * H.frame - 1, FH - 2 * H.frame - 1);
      ctx.globalAlpha = 1;
      for (let i = 0; i < Math.ceil(w.life); i++) {
        ctx.save();
        ctx.translate(16 + i * 15, 20);
        polygon(ctx, 4, 5.5 * (1 + H.pulse * p), 0);
        ctx.fillStyle = H.col;
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = H.edge;
        ctx.stroke();
        ctx.restore();
      }
    }
    // 깎일 때: 테두리 번쩍 (굵게 → 사라짐)
    if (this.tzFlash > 0) {
      const L = TENSION.leak;
      ctx.globalAlpha = this.tzFlash;
      ctx.strokeStyle = H.col;
      ctx.lineWidth = L.frame * this.tzFlash;
      ctx.strokeRect((L.frame * this.tzFlash) / 2, (L.frame * this.tzFlash) / 2, FW - L.frame * this.tzFlash, FH - L.frame * this.tzFlash);
      ctx.globalAlpha = 1;
    }
    // 깨진 칸: 하얗게 번쩍 → 커지는 빈 테
    for (const l of this.tzLost) {
      const q = l.t / 0.35;
      ctx.save();
      ctx.translate(16 + l.i * 15, 20);
      polygon(ctx, 4, 5.5 + 6 * q, 0);
      ctx.globalAlpha = 1 - q;
      ctx.lineWidth = 2;
      ctx.strokeStyle = q < 0.3 ? '#ffffff' : H.col;
      ctx.stroke();
      ctx.restore();
    }
    // 조각
    if (this.tzBits.length) {
      ctx.fillStyle = H.col;
      ctx.strokeStyle = H.edge;
      ctx.lineWidth = 1;
      for (const b of this.tzBits) {
        ctx.globalAlpha = 1 - b.t / 0.6;
        ctx.save();
        ctx.translate(b.x, b.y);
        ctx.rotate(b.rot);
        ctx.fillRect(-1.8, -1.8, 3.6, 3.6);
        ctx.strokeRect(-1.8, -1.8, 3.6, 3.6);
        ctx.restore();
      }
      ctx.globalAlpha = 1;
    }
    // 아슬 경험치 점: 처치 자리 → 경험치 막대 끝, 닿으면 막대가 반짝
    const xpP = clamp(w.xp / w.xpNeeded, 0, 1);
    const tx = 12 + (FW - 24) * xpP;
    for (const o of this.tzOrbs) {
      const q = easeOutCubic(Math.min(1, o.t / TENSION.clutch.orbSec));
      const x = o.x + (tx - o.x) * q;
      const y = o.y + (37 - o.y) * q - Math.sin(q * Math.PI) * 30;
      ctx.beginPath();
      ctx.arc(x, y, 3.2, 0, TAU);
      ctx.fillStyle = '#c78bff';
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = TENSION.clutch.edge;
      ctx.stroke();
    }
    if (this.tzXpFlash > 0) {
      ctx.globalAlpha = this.tzXpFlash;
      ctx.fillStyle = '#e6c8ff';
      ctx.fillRect(12, 35, (FW - 24) * xpP, 5);
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  }
  // ─── 개선 ident2: 고른 순간 그 무기만 또렷하게 · 같은 색 무기에 무늬 (data/fix-ident2.ts, chaosDraw 끝 ident2 블록) ───

  /**
   * 터짐 고리 · 불똥 · 번개 · 숫자 앞 (판 물체 · chaosDraw 의 막 (적은 막 위에 다시) 위): 고른 무기 집중 중이면 그 무기 장판을 막 위에 다시 그리고,
   * 다른 무기의 터짐 고리 · 숫자는 막만큼 어두운 색으로, 불똥은 막만큼 옅게 (그 무기 것은 그대로). ident2Post 가 되돌린다
   */
  private ident2Pre(w: World | null): void {
    const f = w?.chaos ? this.chaosFx.ident2Focus() : null;
    if (!f || !w) return;
    const ctx = this.ctx;
    for (const z of w.zones) {
      const src = w.srcOfChain(z.chainId);
      if (src && f.team.has(src)) this.drawZone(w, z, clamp(z.ttl / z.maxTtl, 0, 1));
    }
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    const keep = new Set([f.col, shade(f.col, IDENT.bitsShade), tint(f.col)]);
    const dim = (c: string): string | null => (keep.has(c) ? null : ident2Dark(c, f.alpha));
    this.rings.ident2Swap(dim);
    this.numbers.ident2Swap(dim);
    this.particles.ident2Dim(ctx, keep, 1 - f.alpha);
  }

  /** 숫자 뒤: 바꾼 색 · 뺀 불똥을 되돌리고, 같은 색을 나중에 받은 무기의 터짐 고리 · 불똥에 무늬 (어두운 점선) */
  private ident2Post(): void {
    // 막 위에 적을 다시 (chaosDraw.ident2Veil 이 부른다): 가려지는 건 다른 무기 공격만
    this.chaosFx.ident2Foes ??= (w) => {
      for (const e of w.enemies) if (!e.dead) this.drawEnemy(e, w.time);
    };
    this.rings.ident2Restore();
    this.numbers.ident2Restore();
    this.particles.ident2Restore();
    if (!this.chaosFx.ident2Live) return;
    const M = IDENT2.mark;
    this.rings.ident2Marks(this.ctx, identMark, M.dash, M.gapShade);
    this.particles.ident2Marks(this.ctx, identMark, M.dash, M.gapShade);
  }
}

/** 읽힘 2 (리서치 12-06, docs/design/readability-research.md): 보조 무기 흐리게 · 고리 빨리 옅게 · 숫자는 메인만 */
export interface ReadabMore {
  /** 합친 몸 밖 무기 그림을 채도 · 밝기 낮게 (ChaosDraw.tierDim) */
  tierDim?: boolean;
  /** 터짐 고리 수명 배율 (빨리 옅게) */
  ringLife?: number;
  /** 합친 몸 밖 무기는 치명타 아닌 숫자를 안 띄움 */
  mainNums?: boolean;
  /** 고리 · 불똥을 더해 밝히지 않고 덮어 그림 (겹쳐도 하얗게 안 진해짐) */
  noAdd?: boolean;
  /** 읽힘 3: 판 위 무기 물체에 그 무기 색 테두리 (px) */
  outline?: number;
  /** 읽힘 4: 공격 자리 표시 원 (바닥 표시 · 갈매기) 선 두께 배율 */
  markK?: number;
}

/** 개선 ident2: 막(#05060c)을 a 만큼 덮은 색 (#rrggbb · rgb(r, g, b) · 빈 값 = 흰 숫자) */
function ident2Dark(c: string, a: number): string {
  if (c[0] === '#' && c.length === 7) return mixHex(c, '#05060c', a);
  const m = /rgb\((\d+), (\d+), (\d+)\)/.exec(c || 'rgb(242, 244, 250)');
  if (!m) return c;
  const k = 1 - a;
  return `rgb(${Math.round(+m[1] * k + 5 * a)}, ${Math.round(+m[2] * k + 6 * a)}, ${Math.round(+m[3] * k + 12 * a)})`;
}

/** 체감 (V): 두 색을 t 만큼 섞는다 (#rrggbb) */
function feelMix(a: string, b: string, t: number): string {
  const x = parseInt(a.slice(1, 7), 16);
  const y = parseInt(b.slice(1, 7), 16);
  const ch = (sh: number) => Math.round(((x >> sh) & 255) * (1 - t) + ((y >> sh) & 255) * t);
  return `#${((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1)}`;
}

// ─── 도형 ────────────────────────────────────────────────────

/** 그림이 읽혔는지 (캔버스는 늘 준비됨) */
function imgReady(img: CanvasImageSource): boolean {
  return !(img instanceof HTMLImageElement) || (img.complete && img.naturalWidth > 0);
}

function polygon(ctx: CanvasRenderingContext2D, sides: number, r: number, rot: number): void {
  ctx.beginPath();
  for (let i = 0; i < sides; i++) {
    const a = rot + (TAU * i) / sides;
    const x = Math.cos(a) * r;
    const y = Math.sin(a) * r;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.closePath();
}

/** 색맹 대응: 적 종류마다 모양이 다르다 */
function shapePath(ctx: CanvasRenderingContext2D, shape: EnemyShape, r: number): void {
  switch (shape) {
    case 'square':
      ctx.beginPath();
      ctx.rect(-r * 0.85, -r * 0.85, r * 1.7, r * 1.7);
      break;
    case 'octagon':
      polygon(ctx, 8, r, Math.PI / 8);
      break;
    case 'triangle':
      // 아래(방어선)를 향한 삼각형 = 돌진
      ctx.beginPath();
      ctx.moveTo(0, r);
      ctx.lineTo(-r * 0.92, -r * 0.7);
      ctx.lineTo(r * 0.92, -r * 0.7);
      ctx.closePath();
      break;
    case 'diamond':
      polygon(ctx, 4, r, -Math.PI / 2);
      break;
    case 'hexagon':
      polygon(ctx, 6, r, 0);
      break;
  }
}

/** 갈래 색을 흰색과 섞는다 (피해 숫자가 어두운 바탕에서 읽히게) */
const TINT = new Map<string, string>();
function tint(hex: string): string {
  let t = TINT.get(hex);
  if (!t) {
    const n = parseInt(hex.slice(1, 7), 16);
    const mix = (v: number) => Math.round(v + (255 - v) * 0.4);
    t = `rgb(${mix((n >> 16) & 255)}, ${mix((n >> 8) & 255)}, ${mix(n & 255)})`;
    TINT.set(hex, t);
  }
  return t;
}
