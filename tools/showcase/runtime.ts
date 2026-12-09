/**
 * 연출 미리보기 런타임: 실제 게임 규칙(src/sim)과 그리기(src/render)를 카드마다 하나씩 돌린다.
 * 페이지 정의(pages/*.ts)가 mount(page) 를 부르면 DOM 을 만들고, 보이는 카드만 돌린다.
 * 빌드: node tools/showcase/build.mjs <페이지 이름> → docs/showcase/<이름>.html (한 파일, 외부 의존 없음)
 */
import { BALANCE, FIXED_DT } from '../../src/data/balance';
import { ARMS } from '../../src/data/chaos';
import { type ReadabMore, Renderer } from '../../src/render/Renderer';
import type { CdLook, WireLook } from '../../src/render/chaosDraw';
import { c11Theme } from '../../src/render/art/c11Theme';
import { screenLook } from '../../src/render/screen/screenLook';
import { NO_META } from '../../src/sim/stats';
import type { Command, RunConfig } from '../../src/sim/types';
import { World } from '../../src/sim/World';
import type { InputPattern } from '../../src/data/combineV2';
import { fuseId } from '../../src/data/combineV4';
import type { SimEvent } from '../../src/sim/events';
import { InputDriver } from '../carry/input';
import { Bot } from '../../src/sim/bot';
// 개선 punch: 미리보기에서도 화면 멈칫 · (켜면) 소리
import { Sfx } from '../../src/feedback/Sfx';

export interface Scene {
  /** 카드 제목 (이모지 포함) */
  title: string;
  /** 제목 옆 꼬리표 */
  tag?: string;
  /** 처음부터 들고 있는 무기 id 와 레벨 */
  weapons: string[];
  level?: number;
  /** 어떻게 싸우나 (한두 문장) */
  desc: string;
  /** 앞줄 적을 자동으로 탭 (손공격) */
  taps?: boolean;
  /** 개선 mhand: 이 자리들을 차례로 탭 (화면 폭 · 높이 비율 0~1), every 초마다 (기본 1.2) */
  tapSpots?: { at: [number, number][]; every?: number };
  /** 몇 초마다 처음부터 (기본 18) */
  seconds?: number;
  /** 적: 화면에 늘 이만큼 살아 있게 (기본 14), 체력 배율 (기본 3). 위쪽 절반에서 바로 나타난다 (빨리 보려고) */
  keep?: number;
  hpMul?: number;
  /** 카드를 한 줄 전체로 */
  wide?: boolean;
  /** 합성: [나르는 무기, 실을 무기] 순서대로 싣는다 (Chaos.attach) */
  attach?: [string, string][];
  /** 설명 아래 작은 줄들 (특이점 등) */
  extra?: string[];
  /** 카드 맨 아래 작은 고정폭 글씨 (알려 줄 때 쓰는 이름, 예: gun>summon) */
  code?: string;
  /** 합성 v2: [A, B] 순서대로 B 를 A 안에 합친다 (Chaos.fuse) */
  fuse?: [string, string][];
  /** 합성 v3 (융합): fuse 를 Chaos.fuse3 로 합친다 */
  fuse3?: boolean;
  /** 합성 v4 (상태 반응): fuse 를 Chaos.fuse4 로 */
  fuse4?: boolean;
  /** v4 극적 반응을 켠다 (combineV4.ts V4D) */
  drama?: boolean;
  /** 천장 후보를 켠다 (src/data/combineCeil.ts) */
  ceil?: boolean;
  /** 합성 v5 (한 몸 · 무기 이름 · 무기 성질 · 공명). drama 도 같이 켠다 */
  v5?: boolean;
  /** 이 무기를 누른 채로 (집중 보기: 그 무기가 낸 공격만 밝게 · 정보창) */
  select?: string;
  /** 손 입력을 이 모양으로 자동으로 누른다 (taps 대신) */
  input?: InputPattern;
  /** 무기마다 고유 색 (src/render/weaponColors.ts): 그 무기 · 그 몸이 낸 것 모두 그 색 톤 */
  colors?: boolean;
  /** 예전 네온 그림 (Renderer.flat = false) */
  neon?: boolean;
  /** 무기마다 레벨 (없으면 level) */
  levels?: Record<string, number>;
  /** 다듬기 전 모습 (RunConfig.fxOld): 미사일 일자 · 연사 같은 각도 · 포격 동시 · 합성 상태 다리 · 안에 든 무기 표시 없음 */
  old?: boolean;
  /** 무기 빠르기 낮추기 전 (RunConfig.paceOld) */
  paceOld?: boolean;
  /** 12-01 개선 라운드: 이 꼬리표들의 고치기 전 모습 (RunConfig.olds, World.isOld) */
  olds?: string[];
  /** 12-01 벽: 목숨 대신 벽 체력, 닿은 적은 벽에 붙어 친다 (RunConfig.wall). 체력이 30% 아래로 내려가야 다시 채운다 (깎이는 게 보이게) */
  wall?: boolean;
  /** 게임 그림 (c11 그림체 무기 · 돌 받침 · c9 무대, App 기본과 같음) */
  art?: boolean;
  /** 쿨타임 보이는 법 (Renderer.cdLook, 시안 cd-chip) */
  cd?: CdLook;
  /** 배선 테스트: 이 짝들을 잇는다 (RunConfig.wire, Chaos.applyWire) */
  wires?: [string, string][];
  /** 배선 이음 보이는 법 (Renderer.wireLook) */
  wireLook?: WireLook;
  /** 배선 규칙 (RunConfig.wireRule): relay 지금 · mark 표시 → 거둠 → 터짐 */
  wireRule?: 'relay' | 'mark';
  /** 판 화면 시안 (Renderer.screen, screen/screenLook.ts): polish · ink · fort · gallery · mono. 없으면 지금 */
  screen?: string;
  /** 폰 화면 비율 (390 × 844) 카드: 판 밖 위아래 빈칸 · DOM 단추 자리까지 보인다 */
  phone?: boolean;
  /** 그림체 무늬 표시 (Renderer.motif, 시안 motif) */
  motif?: boolean;
  /** 연출 결을 이 그림체로 (모든 무기, 그림은 그대로). 시안 motif 의 그림체별 카드 */
  styleAll?: string;
  /** 읽힘 (12-06): 이 카드만 판 빠르기 배율 (위 1× · 0.5× 단추에 곱한다) */
  timeScale?: number;
  /** 읽힘: 무기 그림 · 터짐 크기 배율 (Renderer.setReadab) */
  fxScale?: number;
  /** 읽힘: 합친 몸만 또렷 (나머지 무기는 작게, 막 없이) */
  focusFused?: boolean;
  /** 읽힘: 공격 · 범위 · 고리 선 두께 배율 */
  lineK?: number;
  /** 읽힘 2 (리서치): 보조 무기 흐리게 · 고리 빨리 옅게 · 숫자는 메인만 (Renderer.setReadab) */
  readab?: ReadabMore;
  /** 12-06 물체 상한 (RunConfig.actorCap): 무기마다 판에 동시에 떠 있는 물체 수, 넘친 몫은 다음 물체에 */
  actorCap?: number;
  /** 체감 (V): [초, 무기] 그때 그 무기 레벨 업 카드를 고른다 (World.choose 흐름 그대로: 바로 쏘기 · 전 → 후 글) */
  levelUps?: [number, string][];
  /** 체감 F: 이 초에 합성 카드 [A, B] 를 고른 것처럼 (Chaos.applyFuse: 시연 · 변신 장면 · 조용한 창) */
  pick?: { at: number; a: string; b: string }[];
  /** 체감 F: 이 초에 그림 쪽에만 이벤트를 더 보낸다 (WAVE · BOSS · 마법 배너가 겹치는지 보기) */
  cue?: { at: number; ev: SimEvent }[];
  /** 체감 F: 피버를 켠 채로 (FEVER 글이 다른 글과 겹치는지 보기) */
  fever?: boolean;
  /**
   * 개선 tempo: 웨이브가 도는 실제 엔드리스 판 (sandbox 아님, 적은 판이 낸다). 봇이 탭하고 카드를 고른다.
   * wave 에서 시작 (그 앞 웨이브는 건너뜀: weapons · levels · fuse · runMult 로 그때 봇 판을 옮겨 둠). weapons 가 비면 시작 무기 카드부터
   */
  run?: { wave: number; seed: number; level?: number; runMult?: number; fuse?: [string, string][]; cfg?: Partial<RunConfig> };
  /** 판의 주인공 (12-04): 상태 줄에 몸 수 · 피해 몫 1·2·3등 (장면 시작부터) */
  shares?: boolean;
  /** 개선 punch: 챕터 모드 (도파민 아님: 무기 없이 모으는 탭 · 폭발형 적이 죽으며 터져 연쇄) */
  classic?: boolean;
  /** 개선 punch: 나오는 적 종류와 몫 (기본 일반 70 · 장갑 15 · 돌격 15) */
  kinds?: Record<string, number>;
  /** 개선 punch: 게이지가 가득 차면 적이 가장 몰린 곳을 탭 (taps 대신) */
  tapFull?: boolean;
  /** 개선 punch: 일반 증강 (챕터 모드: 연쇄 단계 · 연쇄 반경 …) */
  augs?: string[];
  /** 개선 punch: 처음에 보스 하나 (체력 배율), 죽으면 every 초 뒤 다시 */
  boss?: { id: string; hpMul: number; every?: number };
  /** 개선 tension: run 장면에서 목숨을 이 값으로 (1 = 마지막 목숨: 심장 박동 · 테두리). 판은 안 끝난다 (스텝 동안은 가득) */
  tensionLife?: number;
}

export interface Section {
  id: string;
  title: string;
  lead?: string;
  /** 카드 앞에 놓는 표 (첫 줄이 머리) */
  table?: string[][];
  /** 카드 앞에 놓는 목록 */
  list?: string[];
  /** 카드를 작게 (한 줄에 더 많이) */
  compact?: boolean;
  /** 표·목록 대신 직접 그리는 칸 (도감 등) */
  render?: (host: HTMLElement) => void;
  scenes: Scene[];
}

export interface Page {
  /** 페이지 이름 (탭·앱 목록에 보이는 짧은 이름, 2~4 낱말) */
  name: string;
  /** 맨 위 제목 */
  title: string;
  lead: string;
  notes?: string[];
  sections: Section[];
}

const FW = BALANCE.field.width;
let speed = 1;
/** 개선 punch: "소리" 를 켜면 만든다. 화면 가운데에 가장 가까운 카드 하나만 소리를 낸다 */
let sfx: Sfx | null = null;
let soundStage: unknown = null;
/** 합성 v2: 이 페이지의 카드들이 지금까지 해낸 짝 (갈래 A>B) — 도감이 읽는다 */
export const discovered = new Set<string>();

/** 레벨 업·시작 무기 고르기 창은 건너뛴다 (카드는 정해진 무기만 보여 준다) */
function skipOffers(w: World): void {
  const a = w as unknown as { offerQueue: unknown[]; offer: unknown; phase: string };
  a.offerQueue.length = 0;
  if (a.phase === 'choosing') {
    a.offer = null;
    a.phase = 'playing';
  }
}

class Stage {
  private w: World | null = null;
  private r: Renderer | null = null;
  private t = 0;
  private spawnT = 0;
  private tapT = 0;
  private spotI = 0;
  private acc = 0;
  private runs = 0;
  private leaks = 0;
  /** 개선 tension: 아슬 처치 수 */
  private clutch = 0;
  private drv: InputDriver | null = null;
  private bot: Bot | null = null;
  /** 개선 punch: 보스가 죽은 뒤 다시 나오기까지 */
  private bossT = 0;
  visible = false;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly scene: Scene,
    private readonly stat: HTMLElement,
  ) {}

  /** 화면 안 자리 (소리 낼 카드 고르기) */
  box(): DOMRect {
    return this.canvas.getBoundingClientRect();
  }

  /** 보일 때 처음 만들고, 안 보이면 놓는다 (카드가 수백 장이어도 보이는 것만 메모리를 쓴다) */
  show(on: boolean): void {
    this.visible = on;
    if (on && !this.r) {
      const cv = this.canvas;
      this.r = new Renderer(cv, () => ({ w: cv.clientWidth || 300, h: cv.clientHeight || 533 }));
      this.reset();
    } else if (!on && this.r) {
      this.r = null;
      this.w = null;
      this.canvas.width = 1;
      this.canvas.height = 1;
    }
  }

  reset(): void {
    if (!this.r) return;
    this.runs++;
    const run = this.scene.run;
    const w = run
      ? new World({ seed: run.seed, mode: 'endless', chapterId: 'endless', meta: NO_META, rules: { chaos: true }, recordEvents: true, wall: !!this.scene.wall, olds: this.scene.olds ?? [], ...(run.cfg ?? {}) })
      : new World({ seed: 11 + this.runs, mode: 'chapter', chapterId: 'ch1', meta: NO_META, sandbox: true, rules: this.scene.classic ? {} : { chaos: true }, recordEvents: true, fxOld: !!this.scene.old, paceOld: !!this.scene.paceOld, wall: !!this.scene.wall, olds: this.scene.olds ?? [], actorCap: this.scene.actorCap, wire: !!this.scene.wires, wireRule: this.scene.wireRule });
    if (!run || this.scene.weapons.length) skipOffers(w);
    this.bot = run ? new Bot({ seed: run.seed, pressDelay: [0.12, 0.28] }) : null;
    if (run) {
      w.wave = run.wave;
      if (run.level) w.level = run.level;
      if (run.runMult) w.multiplyRunMult(run.runMult);
    }
    for (const id of this.scene.weapons) {
      if (!ARMS[id]) throw new Error(`무기 없음: ${id}`);
      for (let i = 0; i < (this.scene.levels?.[id] ?? this.scene.level ?? 3); i++) w.augments.acquire(id, w);
    }
    for (const [a, b] of this.scene.attach ?? []) if (!w.chaos!.attach(a, b)) throw new Error(`못 합침: ${a} > ${b}`);
    for (const [a, b] of this.scene.wires ?? []) if (!w.chaos!.applyWire(a, b)) throw new Error(`못 이음: ${a} > ${b}`);
    for (const [a, b] of this.scene.fuse ?? []) if (!(this.scene.fuse4 ? w.chaos!.fuse4(a, b) : this.scene.fuse3 ? w.chaos!.fuse3(a, b) : w.chaos!.fuse(a, b))) throw new Error(`못 합침: ${a} > ${b}`);
    for (const [a, b] of run?.fuse ?? []) if (!w.chaos!.applyFuse(fuseId(a, b))) throw new Error(`못 합침: ${a} > ${b}`);
    if (run && this.scene.weapons.length) skipOffers(w);
    if (this.scene.ceil) w.chaos!.fusion.ceil = true;
    if (this.scene.drama || this.scene.v5) w.chaos!.fusion.drama = true;
    if (this.scene.v5) w.chaos!.fusion.v5 = true;
    for (const id of this.scene.augs ?? []) w.augments.acquire(id, w);
    this.bossT = 0;
    if (this.scene.boss) w.spawnEnemy(this.scene.boss.id, FW / 2, 150, this.scene.boss.hpMul);
    this.drv = this.scene.input ? new InputDriver(this.scene.input) : null;
    this.w = w;
    this.r.reset();
    this.r.srcColors = !!this.scene.colors;
    this.r.flat = !this.scene.neon;
    if (this.scene.art) {
      this.r.toon = true;
      this.r.hpBars = true;
      this.r.theme = c11Theme('full');
    }
    this.r.cdLook = this.scene.cd ?? 'top';
    this.r.wireLook = this.scene.wireLook ?? 'arc';
    this.r.motif = !!this.scene.motif;
    this.r.screen = this.scene.screen ? screenLook(this.scene.screen) : null;
    this.r.mockUi = !!this.scene.phone;
    if (this.scene.styleAll && this.r.theme?.art) this.r.theme = { ...this.r.theme, art: { ...this.r.theme.art, styles: new Map(Object.keys(ARMS).map((id) => [id, this.scene.styleAll!])) } };
    this.r.setReadab(this.scene.fxScale ?? 1, !!this.scene.focusFused, this.scene.lineK ?? 1, this.scene.readab);
    this.t = 0;
    this.spawnT = 0;
    this.tapT = 1;
    this.spotI = 0;
    this.leaks = 0;
    this.clutch = 0;
  }

  resize(): void {
    this.r?.resize();
  }

  private stepOnce(): void {
    const w = this.w!;
    const sc = this.scene;
    const cmds: Command[] = [];
    // 개선 tempo: 실제 판 장면은 판이 적을 내고 봇이 탭 · 카드 고르기
    if (this.bot) {
      // 개선 tension: 목숨을 정한 값으로 보여 줄 때도 스텝 동안은 가득 (판이 안 끝나게)
      if (sc.tensionLife !== undefined) (w as unknown as { life: number }).life = w.stats.maxLife;
      w.step(FIXED_DT, this.bot.think(w, FIXED_DT));
      const evs = w.drainEvents();
      for (const e of evs) if (e.type === 'leak') this.leaks++;
      for (const e of evs) if (e.type === 'clutch') this.clutch++;
      if (evs.length) this.r!.consume(evs);
      // 개선 tension: 실제 판 장면도 소리 (켜면, 가운데 카드만)
      const heavyRun = this.r!.punchTakeHeavy();
      if (sfx && soundStage === this && evs.length) {
        sfx.consume(evs);
        sfx.punch(evs, heavyRun, this.r!.punchActive);
      }
      (w as unknown as { life: number }).life = sc.tensionLife ?? w.stats.maxLife;
      this.t += FIXED_DT;
      if (this.t >= (sc.seconds ?? 18)) this.reset();
      return;
    }
    // 살아 있는 적이 keep 보다 적으면 위쪽 절반 아무 데서나 하나씩 (초당 최대 8마리)
    this.spawnT -= FIXED_DT;
    if (this.spawnT <= 0) {
      let alive = 0;
      for (const e of w.enemies) if (!e.dead) alive++;
      if (alive < (sc.keep ?? 14)) {
        this.spawnT = 1 / 8;
        const roll = w.rng.next();
        let kind = roll < 0.7 ? 'normal' : roll < 0.85 ? 'armored' : 'rusher';
        if (sc.kinds) {
          // 개선 punch: 정한 몫대로
          const tot = Object.values(sc.kinds).reduce((a, b) => a + b, 0);
          let q = roll * tot;
          for (const [k, v] of Object.entries(sc.kinds)) if ((q -= v) < 0) ((kind = k), (q = Infinity));
        }
        // 벽 장면: 벽 가까이에서 (붙어서 치는 게 바로 보이게)
        const lo = sc.wall ? BALANCE.field.defenseLineY - 260 : 90;
        const hi = sc.wall ? BALANCE.field.defenseLineY - 110 : BALANCE.field.height * 0.52;
        w.spawnEnemy(kind, w.rng.range(30, FW - 30), w.rng.range(lo, hi), sc.hpMul ?? 3);
      }
    }
    if (sc.boss && !w.enemies.some((e) => !e.dead && e.def.boss)) {
      // 개선 punch: 보스가 죽으면 every 초 뒤 다시
      this.bossT += FIXED_DT;
      if (this.bossT >= (sc.boss.every ?? 3)) ((this.bossT = 0), w.spawnEnemy(sc.boss.id, FW / 2, 150, sc.boss.hpMul));
    }
    if (this.drv) cmds.push(...this.drv.step(w, FIXED_DT));
    else if (sc.tapFull) {
      // 개선 punch: 게이지가 차면 (폭발형을 두 배로 쳐서) 가장 몰린 곳을 탭
      if (w.gauge >= 1 && !w.charging) {
        let best: { x: number; y: number } | null = null;
        let bs = 0;
        for (const e of w.enemies) {
          if (e.dead || e.y < 80) continue;
          let sco = 0;
          for (const o of w.enemies) if (!o.dead && (o.x - e.x) ** 2 + (o.y - e.y) ** 2 < 70 * 70) sco += o.def.deathBlast ? 2 : 1;
          if (sco > bs) ((bs = sco), (best = e));
        }
        if (best) cmds.push({ t: 'press', x: best.x, y: best.y }, { t: 'release', x: best.x, y: best.y });
      }
    } else if (sc.tapSpots) {
      this.tapT -= FIXED_DT;
      if (this.tapT <= 0) {
        this.tapT = sc.tapSpots.every ?? 1.2;
        const [fx, fy] = sc.tapSpots.at[this.spotI++ % sc.tapSpots.at.length];
        const x = fx * w.field.width;
        const y = fy * w.field.height;
        cmds.push({ t: 'press', x, y }, { t: 'release', x, y });
      }
    } else if (sc.taps) {
      this.tapT -= FIXED_DT;
      if (this.tapT <= 0) {
        this.tapT = 0.45;
        let best: { x: number; y: number } | null = null;
        for (const e of w.enemies) if (!e.dead && e.y > 60 && (!best || e.y > best.y)) best = e;
        if (best) cmds.push({ t: 'press', x: best.x, y: best.y }, { t: 'release', x: best.x, y: best.y });
      }
    }
    skipOffers(w);
    this.feelPick(w, cmds);
    if (sc.fever && w.chaos) w.chaos.fever = Math.max(w.chaos.fever, 5);
    w.step(FIXED_DT, cmds);
    skipOffers(w);
    if (sc.select && w.chaos) w.chaos.selected = { id: sc.select, until: w.time + 1 };
    const t1 = this.t + FIXED_DT;
    for (const p of sc.pick ?? []) if (this.t < p.at && t1 >= p.at && !w.chaos!.applyFuse(fuseId(p.a, p.b))) throw new Error(`못 합침: ${p.a} > ${p.b}`);
    const evs = w.drainEvents();
    for (const c of sc.cue ?? []) if (this.t < c.at && t1 >= c.at) evs.push(c.ev);
    for (const e of evs) if (e.type === 'leak') this.leaks++;
    if (evs.length) this.r!.consume(evs);
    // 개선 punch: 그림 쪽이 고른 큰 순간 (소리를 켰으면 이 카드가 가운데일 때만 소리)
    const heavy = this.r!.punchTakeHeavy();
    if (sfx && soundStage === this && evs.length) {
      sfx.consume(evs);
      sfx.punch(evs, heavy, this.r!.punchActive);
    }
    // 판이 끝나지 않게 (놓친 수만 센다)
    if (!this.scene.wall || w.life < w.stats.maxLife * 0.3) (w as unknown as { life: number }).life = w.stats.maxLife;
    this.t += FIXED_DT;
    if (this.t >= (sc.seconds ?? 18)) this.reset();
  }

  frame(realDt0: number): void {
    if (!this.visible || !this.r || !this.w) return;
    const realDt = realDt0 * (this.scene.timeScale ?? 1);
    // 개선 punch: 화면 멈칫 (히트스톱) 은 게임처럼 루프 시간에만 곱한다. 미리보기 속도를 따라가서 0.25× 면 네 배 길게 보인다
    const stop = this.r.punchStop(realDt * speed) * this.r.tensionStop(realDt * speed);
    this.acc += realDt * speed * stop;
    let n = 0;
    while (this.acc >= FIXED_DT && n < 6) {
      this.stepOnce();
      this.acc -= FIXED_DT;
      n++;
    }
    if (n === 6) this.acc = 0;
    this.r.draw(this.w, realDt * speed * stop);
    // 개선 tension: 심장 박동 · 아슬 · 쿵 소리
    const tz = this.r.tensionTake();
    if (sfx && soundStage === this) sfx.tension(tz, this.r.tensionActive);
    const left = Math.max(0, (this.scene.seconds ?? 18) - this.t);
    let opens = 0;
    if (this.scene.attach || this.scene.wires) for (const n of this.w.chaos!.opened.values()) opens += n;
    let fired = 0;
    if (this.scene.fuse) {
      for (const [k, n] of this.w.chaos!.fusion.fired) {
        fired += n;
        const [a, b] = k.split('>');
        if (n > 0 && ARMS[a] && ARMS[b]) discovered.add(`${ARMS[a].cat}>${ARMS[b].cat}`);
      }
    }
    let shown = 0;
    if (this.scene.run) for (const e of this.w.enemies) if (!e.dead && e.y > 0) shown++;
    const pre = this.scene.shares ? this.shareText() : this.scene.run ? `웨이브 ${this.w.wave} · 화면 적 ${shown} · ` : this.scene.wireRule === 'mark' ? `거둠 ${this.w.chaos!.reapN} · ` : this.scene.attach || this.scene.wires ? `열림 ${opens} · ` : this.scene.fuse ? `합성 ${fired} · ` : '';
    const stops = this.r.punchActive ? ` · 멈칫 ${this.r.punch.stops + this.r.tension.stops}` : '';
    const clutch = this.r.tensionActive ? ` · 아슬 ${this.clutch}` : '';
    this.stat.textContent = `${pre}처치 ${this.w.kills} · 놓침 ${this.leaks}${clutch}${stops} · 다시 시작까지 ${left.toFixed(0)}초`;
  }

  /** 판의 주인공: 몸 수 · 피해 몫 1·2·3등 (장면 시작부터) */
  private shareText(): string {
    const c = this.w!.chaos!;
    const by = new Map<string, number>();
    let T = 0;
    for (const [k, v] of c.dmgBy) {
      if (!ARMS[k] || ARMS[k].cat === 'passive' || c.lv(k) <= 0) continue;
      const r = c.rootOf(k);
      by.set(r, (by.get(r) ?? 0) + v);
      T += v;
    }
    const bodies = c.attackOwned().filter((id) => c.rootOf(id) === id).length;
    const sh = [...by.values()].sort((a, b) => b - a).slice(0, 3).map((v) => Math.round((100 * v) / Math.max(1, T)) + '%');
    return `몸 ${bodies} · 피해 몫 ${sh.join(' · ') || '-'} · `;
  }

  /** 체감 (V): Scene.levelUps 때가 되면 레벨 업 카드 한 장을 띄우고 고른다 */
  private feelPick(w: World, cmds: Command[]): void {
    for (const [at, id] of this.scene.levelUps ?? []) {
      if (this.t < at || this.t - FIXED_DT >= at) continue;
      const a = w as unknown as { offer: unknown; phase: string };
      a.offer = { kind: 'level', choices: [id] };
      a.phase = 'choosing';
      cmds.unshift({ t: 'choose', index: 0 });
    }
  }
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
}

export function mount(page: Page): void {
  const main = document.querySelector('main')!;
  main.append(el('h1', '', page.title), el('p', 'lead', page.lead));
  for (const n of page.notes ?? []) main.append(el('p', 'note', n));

  const top = el('div', 'top');
  const nav = el('nav');
  for (const s of page.sections) {
    const a = el('a', '', s.title);
    a.href = `#${s.id}`;
    nav.append(a);
  }
  const sp = el('div');
  sp.id = 'speed';
  sp.append(el('span', '', '속도'));
  // 움직임 줄이기 설정이면 멈춘 채로 시작 (버튼으로 재생)
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) speed = 0;
  for (const s of [2, 1, 0.5, 0.25, 0]) {
    const b = el('button', '', s === 0 ? '멈춤' : `${s}×`);
    b.setAttribute('aria-pressed', String(s === speed));
    b.onclick = () => {
      speed = s;
      for (const x of sp.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
    };
    sp.append(b);
  }
  // 개선 punch: 소리 켜기 (브라우저는 누른 뒤에만 소리를 낸다). 화면 가운데 카드 하나만
  const snd = el('button', '', '소리 끔');
  snd.setAttribute('aria-pressed', 'false');
  snd.onclick = () => {
    if (!sfx) {
      sfx = new Sfx();
      sfx.unlock();
    } else sfx.enabled = !sfx.enabled;
    if (sfx.enabled) sfx.unlock();
    snd.textContent = sfx.enabled ? '소리 켬' : '소리 끔';
    snd.setAttribute('aria-pressed', String(sfx.enabled));
  };
  sp.append(snd);
  top.append(nav, sp);
  main.append(top);

  const stages: Stage[] = [];
  const io = new IntersectionObserver((ents) => {
    for (const en of ents) {
      const st = (en.target as HTMLElement & { stage?: Stage }).stage;
      if (st) st.show(en.isIntersecting);
    }
  }, { rootMargin: '120px' });

  for (const sec of page.sections) {
    const h = el('h2', '', sec.title);
    h.id = sec.id;
    main.append(h);
    if (sec.lead) main.append(el('p', 'lead', sec.lead));
    if (sec.table) {
      const wrap = el('div', 'tablewrap');
      const tb = el('table');
      sec.table.forEach((row, i) => {
        const tr = el('tr');
        for (const c of row) tr.append(el(i === 0 ? 'th' : 'td', '', c));
        tb.append(tr);
      });
      wrap.append(tb);
      main.append(wrap);
    }
    if (sec.render) {
      const host = el('div');
      main.append(host);
      sec.render(host);
    }
    if (sec.list) {
      const ul = el('ul', 'list');
      for (const li of sec.list) ul.append(el('li', '', li));
      main.append(ul);
    }
    if (sec.scenes.length === 0) continue;
    const grid = el('div', sec.compact ? 'grid compact' : 'grid');
    main.append(grid);
    for (const sc of sec.scenes) {
      const card = el('div', sc.wide ? 'card wide' : 'card');
      if (sc.phone) card.classList.add('phone');
      const cv = el('canvas');
      cv.title = '눌러서 처음부터';
      const stat = el('div', 'stat');
      const h4 = el('h4', '', sc.title);
      if (sc.tag) h4.append(' ', el('span', 'tag', sc.tag));
      const names = sc.weapons.map((id) => ARMS[id].name).join(' · ');
      // 개선 tempo: 실제 판 장면 · 개선 punch: 챕터 모드 장면은 무기 없이 모으는 탭
      const weap = sc.run && !sc.weapons.length ? '무기: 봇이 시작 무기 카드부터 고름' : sc.run ? `무기 (그때 봇 판): ${names}` : sc.weapons.length ? `무기 (${sc.level ?? 3}레벨): ${names}` : '무기 없음: 모으는 탭 (챕터 모드)';
      card.append(cv, stat, h4, el('p', 'weap', weap), el('p', '', sc.desc));
      for (const x of sc.extra ?? []) card.append(el('p', 'extra', x));
      if (sc.code) card.append(el('p', 'code', sc.code));
      grid.append(card);
      const st = new Stage(cv, sc, stat);
      (cv as HTMLCanvasElement & { stage?: Stage }).stage = st;
      cv.onclick = () => st.reset();
      io.observe(cv);
      new ResizeObserver(() => st.resize()).observe(cv);
      stages.push(st);
    }
  }

  let last = performance.now();
  let pickT = 0;
  const tick = (now: number) => {
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    last = now;
    // 소리 낼 카드: 화면 가운데에 가장 가까운 보이는 카드 (0.3초마다)
    pickT -= dt;
    if (sfx && pickT <= 0) {
      pickT = 0.3;
      let best = Infinity;
      soundStage = null;
      for (const st of stages) {
        if (!st.visible) continue;
        const b = st.box();
        const d = Math.abs(b.top + b.height / 2 - innerHeight / 2) + Math.abs(b.left + b.width / 2 - innerWidth / 2) * 0.5;
        if (d < best) ((best = d), (soundStage = st));
      }
    }
    for (const s of stages) s.frame(dt);
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
