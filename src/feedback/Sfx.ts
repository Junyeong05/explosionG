import type { SimEvent } from '../sim/events';
// 개선 punch
import { PUNCH } from '../data/fix-punch';
// 개선 tension
import { TENSION } from '../data/fix-tension';
import type { TensionCue } from './Tension';

/** 펜타토닉: 연쇄 한 칸마다 음이 한 칸씩 올라가도 불협화음이 안 난다 */
const PENTA = [0, 2, 4, 7, 9];
const BASE_HZ = 160;
const MAX_STEP = 19;
const BLAST_MIN_GAP = 0.03;

/**
 * WebAudio 합성 효과음 (에셋 없이 시작하기 위한 임시 사운드).
 * 기획서: 연쇄 수에 따라 폭발음 피치가 한 칸씩 올라간다.
 * iOS 는 사용자 제스처 안에서 unlock() 해야 소리가 난다.
 */
export class Sfx {
  enabled = true;
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private noise: AudioBuffer | null = null;
  private lastBlast = 0;

  unlock(): void {
    if (this.ctx) {
      if (this.ctx.state === 'suspended') void this.ctx.resume();
      return;
    }
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AC) return;
    const ctx = new AC();
    const master = ctx.createGain();
    master.gain.value = 0.32;
    master.connect(ctx.destination);
    const buf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.4), ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    this.ctx = ctx;
    this.master = master;
    this.noise = buf;
  }

  consume(events: readonly SimEvent[]): void {
    if (!this.enabled || !this.ctx || this.ctx.state !== 'running') return;
    let step = -1;
    let big = false;
    for (const e of events) {
      switch (e.type) {
        case 'explosion':
          if (e.source === 'tap') big = true;
          step = Math.max(step, e.chainKills);
          break;
        case 'shieldBreak':
          this.tone(1800, 0.05, 'square', 0.08);
          break;
        case 'dryTap':
          this.tone(120, 0.05, 'square', 0.06);
          break;
        case 'leak':
          this.tone(70, 0.25, 'sawtooth', 0.35, 40);
          break;
        case 'wallHit':
          // 벽: 짧은 둔탁한 쿵 (세게 맞으면 낮고 길게)
          this.tone(e.damage >= 15 ? 60 : 95, e.damage >= 15 ? 0.18 : 0.07, 'square', e.damage >= 15 ? 0.22 : 0.08, 50);
          break;
        case 'bossKill':
          this.burst(0.6, 0.6, 500);
          this.tone(90, 0.6, 'triangle', 0.5, 40);
          break;
        case 'mult':
          // 배율 상승: 두 음 올라감
          this.tone(660, 0.08, 'triangle', 0.1);
          this.tone(990, 0.12, 'triangle', 0.1, undefined, 0.07);
          break;
        case 'overload':
          this.burst(0.35, 0.45, 300);
          this.tone(110, 0.3, 'sawtooth', 0.25, 50);
          break;
        case 'land':
          this.tone(95, 0.06, 'square', 0.05);
          break;
        case 'chaos':
          this.tone(220, 0.35, 'sawtooth', 0.12, 880);
          break;
        case 'fever':
          if (e.on) {
            this.tone(523, 0.12, 'square', 0.1, 784);
            this.tone(784, 0.3, 'triangle', 0.12, 1568);
          }
          break;
        case 'cookie':
          this.tone(1568, 0.2, 'triangle', 0.14, 2093);
          break;
        case 'slot':
          this.tone(e.reels[0] === e.reels[2] ? 1760 : 440, 0.25, 'square', 0.1, e.reels[0] === e.reels[2] ? 2637 : 330);
          break;
        case 'nuke':
          this.tone(60, 0.9, 'sawtooth', 0.5, 25);
          break;
        case 'gate':
          this.tone(1200, 0.06, 'triangle', 0.06, 1800);
          break;
        case 'beat':
          this.tone(1320, 0.03, 'square', 0.035);
          break;
        case 'beatShot':
          if (e.on) this.tone(1760, 0.12, 'triangle', 0.12, 2640);
          break;
        case 'sweetShot':
          this.tone(1480, 0.12, 'triangle', 0.1, 2200);
          break;
        case 'freeze':
          this.tone(2400, 0.04, 'sine', 0.03, 3200);
          break;
        case 'seed':
          this.tone(660, 0.06, 'triangle', 0.08, 990);
          break;
        case 'golden':
          this.tone(e.ok ? 1320 : 220, 0.25, 'triangle', 0.18, e.ok ? 2640 : 110);
          break;
        case 'pairBlast':
          // 짝 폭발: 멀리서 울리는 두 번째 펑
          this.tone(520, 0.08, 'triangle', 0.12, 1040);
          break;
        case 'brink':
          this.tone(1500, 0.04, 'square', 0.05);
          break;
        case 'gaugeFull':
          // 게이지가 가득: 작게 "준비됨"
          this.tone(990, 0.05, 'sine', 0.05);
          break;
        case 'refund':
          // 충전이 돌아오는 짧은 상승음
          this.tone(1320, 0.06, 'square', 0.07, 1980);
          break;
        case 'levelUp':
          [0, 4, 7, 12].forEach((s, i) => this.tone(440 * 2 ** (s / 12), 0.12, 'triangle', 0.12, undefined, i * 0.05));
          break;
        case 'augment':
          this.tone(e.rarity === 'prism' ? 1320 : 880, 0.25, 'sine', 0.15);
          break;
        default:
          break;
      }
    }
    if (step >= 0) this.blast(step, big);
  }

  private blast(step: number, big: boolean): void {
    const now = this.ctx!.currentTime;
    if (now - this.lastBlast < BLAST_MIN_GAP) return;
    this.lastBlast = now;
    const s = Math.min(step, MAX_STEP);
    const semis = Math.floor(s / PENTA.length) * 12 + PENTA[s % PENTA.length];
    const hz = BASE_HZ * 2 ** (semis / 12);
    this.tone(hz, big ? 0.22 : 0.14, 'triangle', big ? 0.35 : 0.2, hz * 0.55);
    this.burst(big ? 0.25 : 0.1, big ? 0.35 : 0.15, 900 + hz);
  }

  private tone(hz: number, dur: number, type: OscillatorType, gain: number, endHz?: number, delay = 0): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(hz, t);
    if (endHz) osc.frequency.exponentialRampToValueAtTime(Math.max(20, endHz), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(g).connect(this.master!);
    osc.start(t);
    osc.stop(t + dur + 0.02);
  }

  private burst(dur: number, gain: number, cutoff: number): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime;
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    const f = ctx.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.setValueAtTime(cutoff, t);
    f.frequency.exponentialRampToValueAtTime(120, t + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(this.master!);
    src.start(t);
    src.stop(t + dur + 0.02);
  }

  // ─── 개선 punch: 맞음 · 처치 · 연쇄 · 큰 순간 소리 (data/fix-punch.ts) ───
  // 겹치면: 종류마다 간격 아래는 건너뛰고, 한 스텝에 여럿이면 한 번을 조금 크게, 묶음 버스에 눌러 주기 (시끄럽지 않게)

  private punchBus: GainNode | null = null;
  private punchLast = { thump: -9, pluck: -9, boom: -9, tick: -9 };

  /**
   * 한 스텝의 이벤트. heavy = 그림 쪽이 고른 큰 순간 세기 (멈칫과 같이: 0 없음 · 1 · 2 · 3 보스 처치), on = 이 판에 켜져 있나
   * (고치기 전 모습이면 예전 소리만)
   */
  punch(events: readonly SimEvent[], heavy: number, on: boolean): void {
    if (!on || !this.enabled || !this.ctx || this.ctx.state !== 'running') return;
    const ctx = this.ctx;
    if (!this.punchBus) {
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -20;
      comp.knee.value = 8;
      comp.ratio.value = 6;
      comp.attack.value = 0.003;
      comp.release.value = 0.15;
      const bus = ctx.createGain();
      bus.gain.value = 0.9;
      bus.connect(comp).connect(this.master!);
      this.punchBus = bus;
    }
    const S = PUNCH.sfx;
    const L = this.punchLast;
    const now = ctx.currentTime;
    let kills = 0;
    let chain = 0;
    let hits = 0;
    for (const e of events) {
      if (e.type === 'kill') {
        kills++;
        if (e.chainKills > chain) chain = e.chainKills;
      } else if (e.type === 'hit') hits++;
    }
    if (heavy > 0 && now - L.boom >= S.boomGap) {
      // 큰 순간: 낮게 떨어지는 붐 + 둔한 잡음
      L.boom = L.thump = now;
      const k = Math.min(3, heavy);
      this.punchTone(120, 0.2 + 0.08 * k, 'sine', 0.26 + 0.06 * k, 34);
      this.punchNoise(0.18 + 0.05 * k, 0.16 + 0.05 * k, 700, 90);
    } else if (kills > 0 && now - L.thump >= S.thumpGap) {
      // 처치: 짧은 쿵 (여럿이면 조금 크고 낮게)
      L.thump = now;
      const many = Math.min(1, Math.log2(kills) / 3);
      this.punchTone(170 - 40 * many, 0.085, 'triangle', 0.15 + 0.1 * many, 52);
      this.punchNoise(0.045, 0.07 + 0.05 * many, 1600, 300);
    }
    if (chain >= PUNCH.chain.min && now - L.pluck >= S.pluckGap) {
      // 연쇄: 한 칸씩 오르는 음 (펜타토닉, 불협 없이)
      L.pluck = now;
      const st = Math.min(chain - PUNCH.chain.min, 17);
      const semis = Math.floor(st / PENTA.length) * 12 + PENTA[st % PENTA.length];
      const hz = 330 * 2 ** (semis / 12);
      this.punchTone(hz, 0.1, 'triangle', 0.075, hz * 1.02);
    }
    if (hits > 0 && kills === 0 && now - L.tick >= S.tickGap && now - L.thump >= S.tickGap) {
      // 맞음: 아주 짧은 톡
      L.tick = now;
      this.punchNoise(0.025, 0.035, 2400, 900);
    }
  }

  private punchTone(hz: number, dur: number, type: OscillatorType, gain: number, endHz: number): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(hz, t);
    osc.frequency.exponentialRampToValueAtTime(Math.max(20, endHz), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(g).connect(this.punchBus!);
    osc.start(t);
    osc.stop(t + dur + 0.02);
  }

  private punchNoise(dur: number, gain: number, cutoff: number, endCut: number): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime;
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    const f = ctx.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.setValueAtTime(cutoff, t);
    f.frequency.exponentialRampToValueAtTime(endCut, t + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(this.punchBus!);
    src.start(t);
    src.stop(t + dur + 0.02);
  }

  // ─── 개선 tension: 마지막 목숨 심장 박동 · 아슬 · 목숨 깎일 때 쿵 (data/fix-tension.ts) ───
  // 묶음 버스에 눌러 주기 (컴프레서). on = 이 판에 켜져 있나 (고치기 전 모습이면 예전 소리만)

  private tzBus: GainNode | null = null;
  private tzLast = { clutch: -9, thud: -9 };

  tension(c: TensionCue, on: boolean): void {
    if (!on || !this.enabled || !this.ctx || this.ctx.state !== 'running') return;
    if (c.beat === 0 && c.clutch === 0 && c.leak === 0) return;
    const ctx = this.ctx;
    if (!this.tzBus) {
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -18;
      comp.knee.value = 6;
      comp.ratio.value = 5;
      comp.attack.value = 0.003;
      comp.release.value = 0.2;
      const bus = ctx.createGain();
      bus.gain.value = 0.9;
      bus.connect(comp).connect(this.master!);
      this.tzBus = bus;
    }
    const S = TENSION.sfx;
    const now = ctx.currentTime;
    if (c.leak > 0 && now - this.tzLast.thud >= S.thudGap) {
      // 쿵: 낮게 떨어지는 몸통 + 둔한 잡음 + 짧게 갈라지는 소리
      this.tzLast.thud = now;
      const k = Math.min(3, c.leak);
      this.tzTone(105, 0.42 + 0.06 * k, 'sine', 0.5 + 0.05 * k, 30, 0);
      this.tzNoise(0.3, 0.3, 600, 70, 0);
      this.tzNoise(0.05, 0.1, 3200, 900, 0.01);
    }
    if (c.beat > 0) {
      // 심장: 쿵 · 짝 (가까운 적이 있으면 조금 크게)
      const g = c.fast ? 0.42 : 0.32;
      this.tzTone(64, 0.12, 'sine', g, 46, 0);
      this.tzTone(56, 0.11, 'sine', g * 0.7, 42, 0.19);
    }
    if (c.clutch > 0 && now - this.tzLast.clutch >= S.clutchGap) {
      // 아슬: 짧게 오르는 두 음 (안도)
      this.tzLast.clutch = now;
      this.tzTone(784, 0.06, 'triangle', 0.08, 800, 0);
      this.tzTone(1175, 0.11, 'triangle', 0.075, 1190, 0.055);
    }
  }

  private tzTone(hz: number, dur: number, type: OscillatorType, gain: number, endHz: number, delay: number): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(hz, t);
    osc.frequency.exponentialRampToValueAtTime(Math.max(20, endHz), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(gain, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    osc.connect(g).connect(this.tzBus!);
    osc.start(t);
    osc.stop(t + dur + 0.02);
  }

  private tzNoise(dur: number, gain: number, cutoff: number, endCut: number, delay: number): void {
    const ctx = this.ctx!;
    const t = ctx.currentTime + delay;
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    const f = ctx.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.setValueAtTime(cutoff, t);
    f.frequency.exponentialRampToValueAtTime(endCut, t + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(gain, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(this.tzBus!);
    src.start(t);
    src.stop(t + dur + 0.02);
  }
}
