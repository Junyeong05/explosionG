import { BALANCE } from '../../data/balance';
import { c9Theme } from '../art/c9Theme';
import type { StageArt } from '../themeSprites';
import { enemySprites } from './enemyArt';

/**
 * 판 화면 시안 (12-07 유저: "적군들이나 아이콘 배치들이나 게임 화면 … 무기 쪽 말고 … 어색한 느낌 안 들게 다듬어 봐, 시안 여러 개 뽑아 보고 내가 고를게").
 * 한 벌 = 바닥 (판 밖 위아래 빈칸까지 이어 그림) · 적 그림 · 방어선 · 아래 칸 (무기 받침 자리 열 칸) · 위 HUD 받침 · 목숨 · 경험치 막대.
 * Renderer.screen 으로 켠다 (없으면 지금 그대로). 시안 페이지 screen 에서만 쓰고 게임은 아직 그대로.
 */

const FW = BALANCE.field.width;
const FH = BALANCE.field.height;
const LINE_Y = BALANCE.field.defenseLineY;
const TAU = Math.PI * 2;
/** 무기 받침 첫 줄 (sim chaos.layoutMounts: 방어선 + 16, 열 칸) */
const SOCKET_Y = LINE_Y + 16;
export const SOCKETS: number[] = Array.from({ length: 10 }, (_, i) => 12 + (i * (FW - 24)) / 9);

type G = CanvasRenderingContext2D;

export interface ScreenLook {
  key: string;
  name: string;
  /** 바닥 그림이 준비됐나 (이미지가 아직 안 읽혔으면 다음 프레임에 다시 굽는다) */
  ready(): boolean;
  /** 바닥 한 장: 판 좌표 (x0, y0) 부터 w × h (판 밖 빈칸까지) */
  bg(g: G, x0: number, y0: number, w: number, h: number): void;
  /** 적 그림 (무대 그림과 같은 꼴: 종류 → 그림, 크기 배율, 흔들림) */
  stage: StageArt;
  /** 적 발밑 그림자 색 (없으면 안 그림) */
  shadow?: string;
  /** 밝은 바닥: 고리 · 불똥을 더해 밝히지 않는다 (흰 바닥에 하얗게 사라지지 않게) */
  light?: boolean;
  /** 방어선 (매 프레임, 새면 leak 0~1) */
  line(g: G, leak: number): void;
  /** 위 HUD 받침 (판 밖 위 빈칸 높이 top) */
  hudPlate(g: G, top: number): void;
  life?(g: G, x: number, y: number, on: boolean): void;
  xp?(g: G, p: number, flash: boolean): void;
  /** 손공격 안내 글 y (지금 600: 받침 위에 겹친다) */
  hintY: number;
  /** 시안에서만: DOM 단추 (일시정지 · 실험 · 배속) 가 이 결이면 어떻게 보일지 */
  ui(g: G): void;
}

function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function rrect(g: G, x: number, y: number, w: number, h: number, r: number): void {
  g.beginPath();
  g.moveTo(x + r, y);
  g.lineTo(x + w - r, y);
  g.quadraticCurveTo(x + w, y, x + w, y + r);
  g.lineTo(x + w, y + h - r);
  g.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  g.lineTo(x + r, y + h);
  g.quadraticCurveTo(x, y + h, x, y + h - r);
  g.lineTo(x, y + r);
  g.quadraticCurveTo(x, y, x + r, y);
  g.closePath();
}

/** 단추 자리 (DOM .hud: 일시정지 오른위 · 실험 왼아래 · 배속 오른아래). 새 결은 받침과 안 겹치게 조금 작게 아래로 */
const BTN = {
  pause: { x: FW - 7 - 31, y: 8, w: 31, h: 31 },
  lab: { x: 7, y: 610, w: 36, h: 22 },
  speed: { x: FW - 7 - 36, y: 610, w: 36, h: 22 },
};
function buttons(g: G, fill: string, stroke: string, text: string, font: string, r = 4): void {
  const draw = (b: { x: number; y: number; w: number; h: number }, t: string, size: number) => {
    rrect(g, b.x, b.y, b.w, b.h, r);
    g.fillStyle = fill;
    g.fill();
    g.strokeStyle = stroke;
    g.lineWidth = 1;
    g.stroke();
    g.fillStyle = text;
    g.font = `800 ${size}px ${font}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(t, b.x + b.w / 2, b.y + b.h / 2 + 0.5);
    g.textBaseline = 'alphabetic';
  };
  draw(BTN.pause, 'II', 12);
  draw(BTN.lab, '실험', 10);
  draw(BTN.speed, '×1', 10);
}
const FONT = 'system-ui, sans-serif';

/** 지금 단추 (시안 비교용, style.css 그대로: 남색 상자 · 파란 테, 받침과 겹치는 자리) */
export function nowUi(g: G): void {
  const draw = (x: number, y: number, w: number, h: number, t: string) => {
    g.fillStyle = 'rgba(14, 16, 34, 0.86)';
    g.fillRect(x, y, w, h);
    g.strokeStyle = '#2f3a78';
    g.lineWidth = 1;
    g.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    g.fillStyle = '#dfe4ff';
    g.font = `800 11px ${FONT}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(t, x + w / 2, y + h / 2 + 0.5);
    g.textBaseline = 'alphabetic';
  };
  draw(FW - 7 - 31, 8, 31, 31, 'II');
  draw(7, 596, 41, 28, '실험');
  draw(FW - 7 - 41, 596, 41, 28, '×1');
}

/** 받침 자리 열 칸 (비어 있어도 보이게: 무기가 늘면 하나씩 찬다) */
function sockets(draw: (x: number, y: number) => void): void {
  for (const x of SOCKETS) draw(x, SOCKET_Y);
}

/** 위 HUD 받침: 위에서 짙고 아래로 빠지는 띠 */
function fadePlate(g: G, top: number, rgb: string, a: number, to = 52): void {
  const gr = g.createLinearGradient(0, -top, 0, to);
  gr.addColorStop(0, `rgba(${rgb}, ${a})`);
  gr.addColorStop(Math.min(0.99, (top + 30) / (top + to)), `rgba(${rgb}, ${a * 0.8})`);
  gr.addColorStop(1, `rgba(${rgb}, 0)`);
  g.fillStyle = gr;
  g.fillRect(0, -top, FW, top + to);
}

function leakWash(g: G, leak: number): void {
  if (leak <= 0.02) return;
  const gr = g.createLinearGradient(0, LINE_Y - 40, 0, LINE_Y);
  gr.addColorStop(0, 'rgba(255, 70, 90, 0)');
  gr.addColorStop(1, `rgba(255, 70, 90, ${0.45 * leak})`);
  g.fillStyle = gr;
  g.fillRect(0, LINE_Y - 40, FW, 40);
}

// ─── A 다듬기: 지금 그림 그대로, 어색한 곳만 ─────────────────────────

function polish(): ScreenLook {
  const base = c9Theme('full').stage!;
  const img = base.bg as HTMLImageElement;
  return {
    key: 'polish',
    name: '다듬기',
    ready: () => img.complete && img.naturalWidth > 0,
    bg(g, x0, y0, w, h) {
      g.fillStyle = '#111216';
      g.fillRect(x0, y0, w, h);
      g.drawImage(img, 0, 0, FW, FH);
      const iw = img.naturalWidth;
      const ih = img.naturalHeight;
      // 판 밖 위: 바닥 윗줄을 거울로 이어 붙이고 위로 갈수록 어둡게 (적이 어둠에서 걸어 나온다)
      if (y0 < 0) {
        const e = -y0;
        g.save();
        g.translate(0, 0);
        g.scale(1, -1);
        g.drawImage(img, 0, 0, iw, (ih * e) / FH, 0, 0, FW, e);
        g.restore();
      }
      // 판 밖 아래: 아래 벽돌을 거울로
      if (y0 + h > FH) {
        const e = y0 + h - FH;
        g.save();
        g.translate(0, FH * 2);
        g.scale(1, -1);
        g.drawImage(img, 0, ih - (ih * e) / FH, iw, (ih * e) / FH, 0, FH - e, FW, e);
        g.restore();
      }
      const fog = g.createLinearGradient(0, y0, 0, 150);
      fog.addColorStop(0, 'rgba(8, 8, 11, 0.95)');
      fog.addColorStop(1, 'rgba(8, 8, 11, 0)');
      g.fillStyle = fog;
      g.fillRect(x0, y0, w, 150 - y0);
      // 아래 칸: 난간 아래를 한 톤 가라앉혀 판과 띄우고, 받침 자리 열 칸을 판다
      g.fillStyle = 'rgba(0, 0, 0, 0.28)';
      g.fillRect(x0, LINE_Y + 6, w, y0 + h - LINE_Y - 6);
      sockets((x, y) => {
        g.beginPath();
        g.arc(x, y + 2, 17, 0, TAU);
        g.fillStyle = 'rgba(0, 0, 0, 0.45)';
        g.fill();
        g.beginPath();
        g.arc(x, y + 1, 15.5, 0, TAU);
        g.fillStyle = '#17181c';
        g.fill();
        g.beginPath();
        g.arc(x, y + 1, 15.5, 0.15 * Math.PI, 0.85 * Math.PI);
        g.strokeStyle = 'rgba(255, 255, 255, 0.09)';
        g.lineWidth = 1.2;
        g.stroke();
      });
    },
    stage: base,
    shadow: 'rgba(0, 0, 0, 0.42)',
    line(g, leak) {
      g.fillStyle = `rgba(208, 74, 100, ${0.1 + leak * 0.3})`;
      g.fillRect(0, LINE_Y - 5, FW, 5);
      g.strokeStyle = leak > 0.05 ? '#ff6b81' : 'rgba(208, 74, 100, 0.85)';
      g.lineWidth = 1.5 + leak * 3;
      g.beginPath();
      g.moveTo(0, LINE_Y);
      g.lineTo(FW, LINE_Y);
      g.stroke();
      leakWash(g, leak);
    },
    hudPlate: (g, top) => fadePlate(g, top, '8, 8, 11', 0.82),
    hintY: 631,
    ui: (g) => buttons(g, 'rgba(22, 22, 27, 0.92)', 'rgba(255, 255, 255, 0.14)', '#d9d6cf', FONT),
  };
}

// ─── B 먹과 종이: 화선지 바닥 · 먹 괴물 · 옻칠 틀 ─────────────────────

function ink(): ScreenLook {
  let sprites: StageArt['enemies'] | null = null;
  const stage: StageArt = { key: 'ink', scale: 1.5, sway: true };
  Object.defineProperty(stage, 'enemies', { get: () => (sprites ??= enemySprites('ink')) });
  const LACQ = '#1b1411';
  return {
    key: 'ink',
    name: '먹과 종이',
    ready: () => true,
    bg(g, x0, y0, w, h) {
      const r = rng(7);
      const paper = g.createLinearGradient(0, y0, 0, LINE_Y);
      paper.addColorStop(0, '#d6ccb4');
      paper.addColorStop(0.35, '#e6dcc6');
      paper.addColorStop(1, '#ebe3cf');
      g.fillStyle = paper;
      g.fillRect(x0, y0, w, LINE_Y - y0);
      // 번진 먹 얼룩 (옅게)
      for (let i = 0; i < 9; i++) {
        const x = x0 + r() * w;
        const y = y0 + r() * (LINE_Y - y0);
        const rr = 40 + r() * 90;
        const gr = g.createRadialGradient(x, y, 0, x, y, rr);
        gr.addColorStop(0, 'rgba(60, 48, 36, 0.07)');
        gr.addColorStop(1, 'rgba(60, 48, 36, 0)');
        g.fillStyle = gr;
        g.fillRect(x - rr, y - rr, rr * 2, rr * 2);
      }
      // 먼 산 (먹 번짐 두 겹): 적이 저 너머에서 온다
      for (const [yy, a, amp] of [[60, 0.1, 26], [110, 0.07, 18]] as const) {
        g.beginPath();
        g.moveTo(x0, yy + 30);
        for (let x = x0; x <= x0 + w; x += 6) g.lineTo(x, yy - amp * (0.5 + 0.5 * Math.sin(x * 0.021 + yy) * Math.sin(x * 0.007 + 1.3)));
        g.lineTo(x0 + w, yy + 40);
        g.lineTo(x0, yy + 40);
        g.closePath();
        const mg = g.createLinearGradient(0, yy - amp, 0, yy + 40);
        mg.addColorStop(0, `rgba(40, 34, 28, ${a})`);
        mg.addColorStop(1, 'rgba(40, 34, 28, 0)');
        g.fillStyle = mg;
        g.fill();
      }
      // 종이 섬유
      g.lineCap = 'round';
      for (let i = 0; i < 1600; i++) {
        const x = x0 + r() * w;
        const y = y0 + r() * (LINE_Y - y0);
        const a = r() * TAU;
        const l = 2 + r() * 6;
        g.beginPath();
        g.moveTo(x, y);
        g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l);
        g.strokeStyle = `rgba(120, 98, 70, ${0.04 + r() * 0.06})`;
        g.lineWidth = 0.5;
        g.stroke();
      }
      // 방어선: 마른 붓 한 획 (가닥마다 끊김) + 붉은 낙관
      for (let k = 0; k < 16; k++) {
        const yy = LINE_Y - 4 + k * 0.55 + (r() - 0.5);
        let x = x0 - 4;
        g.beginPath();
        g.moveTo(x, yy);
        while (x < x0 + w + 4) {
          const seg = 20 + r() * 70;
          const nx = x + seg;
          if (r() < 0.82 - Math.abs(k - 8) * 0.04) g.lineTo(nx, yy + (r() - 0.5) * 1.2);
          else g.moveTo(nx, yy + (r() - 0.5) * 1.2);
          x = nx;
        }
        g.strokeStyle = `rgba(22, 18, 14, ${0.35 + r() * 0.5})`;
        g.lineWidth = 0.7 + r() * 0.8;
        g.stroke();
      }
      g.fillStyle = '#a8302a';
      g.fillRect(FW - 24, LINE_Y - 24, 14, 14);
      g.strokeStyle = 'rgba(235, 227, 207, 0.85)';
      g.lineWidth = 1.2;
      g.beginPath();
      g.moveTo(FW - 21, LINE_Y - 20);
      g.lineTo(FW - 13, LINE_Y - 20);
      g.moveTo(FW - 17, LINE_Y - 21);
      g.lineTo(FW - 17, LINE_Y - 12);
      g.moveTo(FW - 21, LINE_Y - 15);
      g.lineTo(FW - 13, LINE_Y - 15);
      g.stroke();
      // 아래 칸: 옻칠 틀 (나뭇결) · 위 주홍 테 · 금 실선
      const ty = LINE_Y + 7;
      g.fillStyle = LACQ;
      g.fillRect(x0, ty, w, y0 + h - ty);
      for (let i = 0; i < 26; i++) {
        const yy = ty + r() * (y0 + h - ty);
        g.beginPath();
        g.moveTo(x0, yy);
        g.bezierCurveTo(x0 + w * 0.3, yy + (r() - 0.5) * 6, x0 + w * 0.7, yy + (r() - 0.5) * 6, x0 + w, yy);
        g.strokeStyle = `rgba(255, 220, 180, ${0.02 + r() * 0.025})`;
        g.lineWidth = 0.8;
        g.stroke();
      }
      g.fillStyle = '#8f2a22';
      g.fillRect(x0, ty, w, 2.5);
      g.fillStyle = 'rgba(200, 163, 90, 0.7)';
      g.fillRect(x0, ty + 3.5, w, 0.6);
      sockets((x, y) => {
        g.beginPath();
        g.arc(x, y + 1, 16, 0, TAU);
        g.fillStyle = '#0d0907';
        g.fill();
        g.strokeStyle = 'rgba(200, 163, 90, 0.75)';
        g.lineWidth = 1;
        g.stroke();
      });
      // 옆 · 위 빈칸도 옻칠 틀 (표구)
      g.fillStyle = LACQ;
      if (x0 < 0) g.fillRect(x0, y0, -x0, h);
      if (x0 + w > FW) g.fillRect(FW, y0, x0 + w - FW, h);
    },
    stage,
    shadow: 'rgba(70, 54, 38, 0.2)',
    light: true,
    line: (g, leak) => leakWash(g, leak),
    hudPlate(g, top) {
      // 옻칠 띠 (적은 이 띠 밑에서 걸어 나온다) + 아래 주홍 · 금 테
      g.fillStyle = LACQ;
      g.fillRect(0, -top, FW, top + 42);
      g.fillStyle = '#8f2a22';
      g.fillRect(0, 42, FW, 2);
      g.fillStyle = 'rgba(200, 163, 90, 0.7)';
      g.fillRect(0, 44.6, FW, 0.6);
    },
    life(g, x, y, on) {
      g.fillStyle = on ? '#c23a2f' : 'rgba(184, 53, 44, 0.22)';
      g.fillRect(x - 5, y - 5, 10, 10);
      if (on) {
        g.fillStyle = 'rgba(240, 226, 200, 0.85)';
        g.fillRect(x - 1, y - 3.5, 2, 7);
      }
    },
    xp(g, p, flash) {
      g.fillStyle = 'rgba(200, 163, 90, 0.18)';
      g.fillRect(12, 35, FW - 24, 2.5);
      g.fillStyle = flash ? '#fff0c8' : '#d1ac5c';
      g.fillRect(12, 35, (FW - 24) * p, 2.5);
    },
    hintY: 631,
    ui: (g) => buttons(g, '#120d0b', 'rgba(200, 163, 90, 0.7)', '#e9dcc0', FONT, 2),
  };
}

// ─── C 밤 성벽: 어두운 들판 · 성가퀴 · 쇠 무리 ──────────────────────

function fort(): ScreenLook {
  let sprites: StageArt['enemies'] | null = null;
  const stage: StageArt = { key: 'fort', scale: 1.5, sway: true };
  Object.defineProperty(stage, 'enemies', { get: () => (sprites ??= enemySprites('iron')) });
  const WALL = LINE_Y - 12;
  return {
    key: 'fort',
    name: '밤 성벽',
    ready: () => true,
    bg(g, x0, y0, w, h) {
      const r = rng(3);
      g.fillStyle = '#1c1f19';
      g.fillRect(x0, y0, w, WALL - y0);
      // 흙 · 이끼 얼룩
      for (let i = 0; i < 40; i++) {
        const x = x0 + r() * w;
        const y = y0 + r() * (WALL - y0);
        const rr = 20 + r() * 60;
        const gr = g.createRadialGradient(x, y, 0, x, y, rr);
        const c = r() < 0.5 ? '44, 38, 30' : '34, 44, 30';
        gr.addColorStop(0, `rgba(${c}, 0.55)`);
        gr.addColorStop(1, `rgba(${c}, 0)`);
        g.fillStyle = gr;
        g.fillRect(x - rr, y - rr, rr * 2, rr * 2);
      }
      // 길: 위 가운데에서 성문 쪽으로 넓어지는 흙길 + 바퀴 자국
      g.beginPath();
      g.moveTo(150, y0);
      g.lineTo(210, y0);
      g.lineTo(272, WALL);
      g.lineTo(88, WALL);
      g.closePath();
      g.fillStyle = 'rgba(52, 45, 36, 0.55)';
      g.fill();
      for (const s of [-1, 1]) {
        g.beginPath();
        g.moveTo(180 + s * 14, y0);
        g.lineTo(180 + s * 56, WALL);
        g.strokeStyle = 'rgba(20, 17, 13, 0.5)';
        g.lineWidth = 2.2;
        g.stroke();
      }
      // 풀 · 돌
      for (let i = 0; i < 520; i++) {
        const x = x0 + r() * w;
        const y = y0 + r() * (WALL - y0);
        if (r() < 0.82) {
          g.beginPath();
          g.moveTo(x - 1.5, y - 3);
          g.lineTo(x, y);
          g.lineTo(x + 1.6, y - 3.2);
          g.strokeStyle = `rgba(${r() < 0.5 ? '70, 86, 56' : '88, 80, 58'}, ${0.35 + r() * 0.3})`;
          g.lineWidth = 0.7;
          g.stroke();
        } else {
          g.beginPath();
          g.ellipse(x, y, 1.5 + r() * 2.5, 1 + r() * 1.6, r(), 0, TAU);
          g.fillStyle = 'rgba(70, 68, 62, 0.75)';
          g.fill();
        }
      }
      // 안개: 위가 하얗게 흐리고, 옆이 어둡다
      const fog = g.createLinearGradient(0, y0, 0, 220);
      fog.addColorStop(0, 'rgba(120, 130, 140, 0.3)');
      fog.addColorStop(1, 'rgba(120, 130, 140, 0)');
      g.fillStyle = fog;
      g.fillRect(x0, y0, w, 220 - y0);
      const vg = g.createRadialGradient(FW / 2, 300, 120, FW / 2, 300, 420);
      vg.addColorStop(0, 'rgba(0, 0, 0, 0)');
      vg.addColorStop(1, 'rgba(0, 0, 0, 0.5)');
      g.fillStyle = vg;
      g.fillRect(x0, y0, w, WALL - y0);
      // 성벽 위 길 (돌 판): 엇갈린 돌 줄눈, 아래로 갈수록 어둡게
      g.fillStyle = '#34312c';
      g.fillRect(x0, WALL, w, y0 + h - WALL);
      for (let row = 0; WALL + 10 + row * 13 < y0 + h; row++) {
        const yy = WALL + 10 + row * 13;
        g.fillStyle = 'rgba(0, 0, 0, 0.32)';
        g.fillRect(x0, yy, w, 1);
        for (let x = x0 + ((row % 2) * 16) - 16; x < x0 + w; x += 32) g.fillRect(x, yy - 13, 1, 13);
        g.fillStyle = 'rgba(255, 240, 210, 0.03)';
        g.fillRect(x0, yy + 1, w, 1);
      }
      const dk = g.createLinearGradient(0, WALL, 0, y0 + h);
      dk.addColorStop(0, 'rgba(0, 0, 0, 0)');
      dk.addColorStop(1, 'rgba(0, 0, 0, 0.5)');
      g.fillStyle = dk;
      g.fillRect(x0, WALL, w, y0 + h - WALL);
      // 성가퀴 (방어선): 벽 그늘 · 돌 이빨
      g.fillStyle = 'rgba(0, 0, 0, 0.55)';
      g.fillRect(x0, WALL - 3, w, 4);
      for (let x = x0 - 6; x < x0 + w; x += 24) {
        g.fillStyle = 'rgba(0, 0, 0, 0.45)';
        g.fillRect(x + 1, WALL - 8, 16, 22);
        const sg = g.createLinearGradient(0, WALL - 10, 0, WALL + 10);
        sg.addColorStop(0, '#78726a');
        sg.addColorStop(1, '#4b4741');
        g.fillStyle = sg;
        g.fillRect(x, WALL - 10, 15, 19);
        g.fillStyle = '#8b857b';
        g.fillRect(x, WALL - 10, 15, 3);
      }
      // 횃불 둘 (성가퀴 양끝)
      for (const x of [10, FW - 10]) {
        const fg = g.createRadialGradient(x, WALL - 4, 0, x, WALL - 4, 60);
        fg.addColorStop(0, 'rgba(255, 160, 70, 0.32)');
        fg.addColorStop(1, 'rgba(255, 160, 70, 0)');
        g.fillStyle = fg;
        g.fillRect(x - 60, WALL - 64, 120, 120);
        g.beginPath();
        g.moveTo(x - 3, WALL - 6);
        g.quadraticCurveTo(x, WALL - 18, x + 3, WALL - 6);
        g.closePath();
        g.fillStyle = '#ffb35a';
        g.fill();
      }
      sockets((x, y) => {
        g.beginPath();
        g.arc(x, y + 2, 17.5, 0, TAU);
        g.fillStyle = 'rgba(0, 0, 0, 0.45)';
        g.fill();
        g.beginPath();
        g.arc(x, y, 16.5, 0, TAU);
        g.fillStyle = '#2a2723';
        g.fill();
        g.strokeStyle = '#5c564d';
        g.lineWidth = 1.4;
        g.stroke();
        g.beginPath();
        g.arc(x, y, 13.5, 0, TAU);
        g.strokeStyle = 'rgba(0, 0, 0, 0.5)';
        g.lineWidth = 1;
        g.stroke();
      });
    },
    stage,
    shadow: 'rgba(0, 0, 0, 0.5)',
    line(g, leak) {
      g.strokeStyle = `rgba(255, 110, 70, ${0.28 + leak * 0.6})`;
      g.lineWidth = 1 + leak * 3;
      g.beginPath();
      g.moveTo(0, LINE_Y);
      g.lineTo(FW, LINE_Y);
      g.stroke();
      leakWash(g, leak);
    },
    hudPlate: (g, top) => fadePlate(g, top, '10, 11, 9', 0.86),
    life(g, x, y, on) {
      g.beginPath();
      g.moveTo(x - 5, y - 5);
      g.lineTo(x + 5, y - 5);
      g.lineTo(x + 5, y);
      g.lineTo(x, y + 6);
      g.lineTo(x - 5, y);
      g.closePath();
      g.fillStyle = on ? '#c8423a' : 'rgba(0, 0, 0, 0.3)';
      g.fill();
      g.strokeStyle = on ? '#e9c58a' : 'rgba(233, 197, 138, 0.35)';
      g.lineWidth = 1;
      g.stroke();
    },
    xp(g, p, flash) {
      g.fillStyle = 'rgba(216, 162, 74, 0.18)';
      g.fillRect(12, 35, FW - 24, 3);
      g.fillStyle = flash ? '#fff0c8' : '#d8a24a';
      g.fillRect(12, 35, (FW - 24) * p, 3);
    },
    hintY: 631,
    ui: (g) => buttons(g, 'rgba(40, 37, 33, 0.95)', '#6a6359', '#e7dccb', FONT, 2),
  };
}

// ─── D 전시실: 차분한 석판 바닥 · 흑요석 결정 · 놋쇠 받침 ──────────────

function gallery(): ScreenLook {
  let sprites: StageArt['enemies'] | null = null;
  const stage: StageArt = { key: 'gallery', scale: 1.45 };
  Object.defineProperty(stage, 'enemies', { get: () => (sprites ??= enemySprites('crystal')) });
  const BRASS = '#b89a5c';
  return {
    key: 'gallery',
    name: '전시실',
    ready: () => true,
    bg(g, x0, y0, w, h) {
      const r = rng(5);
      g.fillStyle = '#1f2228';
      g.fillRect(x0, y0, w, LINE_Y - y0);
      // 큰 석판: 판마다 톤 조금씩 · 줄눈
      const T = 72;
      for (let ty = Math.floor(y0 / T) * T; ty < LINE_Y; ty += T) {
        for (let tx = Math.floor(x0 / T) * T - T / 2; tx < x0 + w; tx += T) {
          const v = (r() - 0.5) * 10;
          g.fillStyle = `rgba(${v > 0 ? '255, 255, 255' : '0, 0, 0'}, ${Math.abs(v) / 100})`;
          g.fillRect(tx, ty, T, T);
          g.fillStyle = 'rgba(0, 0, 0, 0.35)';
          g.fillRect(tx, ty, T, 1);
          g.fillRect(tx, ty, 1, T);
          g.fillStyle = 'rgba(255, 255, 255, 0.035)';
          g.fillRect(tx + 1, ty + 1, T - 1, 1);
        }
      }
      // 가운데 조명 · 가장자리 어둡게
      const sp = g.createRadialGradient(FW / 2, 320, 20, FW / 2, 320, 380);
      sp.addColorStop(0, 'rgba(255, 244, 226, 0.07)');
      sp.addColorStop(1, 'rgba(255, 244, 226, 0)');
      g.fillStyle = sp;
      g.fillRect(x0, y0, w, LINE_Y - y0);
      const vg = g.createLinearGradient(0, y0, 0, 180);
      vg.addColorStop(0, 'rgba(8, 9, 12, 0.9)');
      vg.addColorStop(1, 'rgba(8, 9, 12, 0)');
      g.fillStyle = vg;
      g.fillRect(x0, y0, w, 180 - y0);
      for (const [a, b] of [[x0, 0], [x0 + w, FW]] as const) {
        const sg = g.createLinearGradient(a, 0, b === 0 ? 60 : FW - 60, 0);
        sg.addColorStop(0, 'rgba(0, 0, 0, 0.4)');
        sg.addColorStop(1, 'rgba(0, 0, 0, 0)');
        g.fillStyle = sg;
        g.fillRect(Math.min(a, b === 0 ? 60 : FW - 60), y0, Math.abs((b === 0 ? 60 : FW - 60) - a), LINE_Y - y0);
      }
      // 아래 칸: 검은 융 · 놋쇠 난간
      g.fillStyle = '#131317';
      g.fillRect(x0, LINE_Y, w, y0 + h - LINE_Y);
      for (let i = 0; i < 900; i++) {
        g.fillStyle = `rgba(255, 255, 255, ${0.012 + r() * 0.02})`;
        g.fillRect(x0 + r() * w, LINE_Y + r() * (y0 + h - LINE_Y), 1, 1);
      }
      sockets((x, y) => {
        g.beginPath();
        g.arc(x, y + 1, 16, 0, TAU);
        g.fillStyle = '#0b0b0e';
        g.fill();
        g.strokeStyle = 'rgba(184, 154, 92, 0.85)';
        g.lineWidth = 1.2;
        g.stroke();
        g.fillStyle = 'rgba(184, 154, 92, 0.55)';
        g.fillRect(x - 6, y + 21, 12, 2.5);
      });
    },
    stage,
    shadow: 'rgba(0, 0, 0, 0.45)',
    line(g, leak) {
      g.fillStyle = 'rgba(0, 0, 0, 0.5)';
      g.fillRect(0, LINE_Y, FW, 3);
      g.fillStyle = leak > 0.05 ? '#ff6b81' : BRASS;
      g.fillRect(0, LINE_Y - 1.5, FW, 2 + leak * 2);
      g.fillStyle = 'rgba(255, 236, 190, 0.6)';
      g.fillRect(0, LINE_Y - 1.5, FW, 0.6);
      leakWash(g, leak);
    },
    hudPlate(g, top) {
      fadePlate(g, top, '9, 10, 13', 0.88, 48);
      g.fillStyle = 'rgba(184, 154, 92, 0.35)';
      g.fillRect(12, 42, FW - 24, 0.6);
    },
    life(g, x, y, on) {
      g.beginPath();
      g.moveTo(x, y - 6);
      g.lineTo(x + 4.5, y);
      g.lineTo(x, y + 6);
      g.lineTo(x - 4.5, y);
      g.closePath();
      g.fillStyle = on ? '#d9534f' : 'rgba(0, 0, 0, 0.35)';
      g.fill();
      g.strokeStyle = on ? BRASS : 'rgba(184, 154, 92, 0.4)';
      g.lineWidth = 1;
      g.stroke();
    },
    xp(g, p, flash) {
      g.fillStyle = 'rgba(184, 154, 92, 0.16)';
      g.fillRect(12, 35, FW - 24, 2);
      g.fillStyle = flash ? '#fff3d6' : '#cfb072';
      g.fillRect(12, 35, (FW - 24) * p, 2);
    },
    hintY: 631,
    ui: (g) => buttons(g, 'rgba(14, 14, 18, 0.92)', 'rgba(184, 154, 92, 0.7)', '#e8dcc0', FONT, 3),
  };
}

// ─── E 무채색: 바닥 · 적 · 틀은 흑백, 색은 무기만 ────────────────────

function mono(): ScreenLook {
  let sprites: StageArt['enemies'] | null = null;
  const stage: StageArt = { key: 'mono', scale: 1.45, sway: true };
  Object.defineProperty(stage, 'enemies', { get: () => (sprites ??= enemySprites('engrave')) });
  return {
    key: 'mono',
    name: '무채색',
    ready: () => true,
    bg(g, x0, y0, w, h) {
      const r = rng(9);
      g.fillStyle = '#2a2a2a';
      g.fillRect(x0, y0, w, LINE_Y - y0);
      // 판화 칼자국: 가로로 흐르는 흰 끌 자국 (드문드문)
      g.lineCap = 'round';
      for (let i = 0; i < 420; i++) {
        const x = x0 + r() * w;
        const y = y0 + r() * (LINE_Y - y0);
        const l = 6 + r() * 26;
        g.beginPath();
        g.moveTo(x, y);
        g.quadraticCurveTo(x + l / 2, y + (r() - 0.5) * 3, x + l, y + (r() - 0.5) * 2);
        g.strokeStyle = `rgba(235, 235, 235, ${0.025 + r() * 0.04})`;
        g.lineWidth = 0.6 + r() * 0.9;
        g.stroke();
      }
      // 위쪽 빗금 그늘 (멀수록 짙게)
      g.save();
      g.beginPath();
      g.rect(x0, y0, w, 200 - y0);
      g.clip();
      for (let d = -400; d < 800; d += 4) {
        const k = 1 - Math.min(1, Math.max(0, (d * 0.2) / 200));
        g.beginPath();
        g.moveTo(x0 + d, y0);
        g.lineTo(x0 + d - 300, y0 + 300);
        g.strokeStyle = `rgba(0, 0, 0, ${0.22 * k + 0.05})`;
        g.lineWidth = 1;
        g.stroke();
      }
      g.restore();
      const fade = g.createLinearGradient(0, y0, 0, 200);
      fade.addColorStop(0, 'rgba(0, 0, 0, 0.55)');
      fade.addColorStop(1, 'rgba(0, 0, 0, 0)');
      g.fillStyle = fade;
      g.fillRect(x0, y0, w, 200 - y0);
      // 아래 칸: 검정 · 흰 새김 테
      g.fillStyle = '#121212';
      g.fillRect(x0, LINE_Y, w, y0 + h - LINE_Y);
      g.fillStyle = 'rgba(230, 230, 230, 0.5)';
      g.fillRect(x0, LINE_Y + 4.5, w, 0.6);
      sockets((x, y) => {
        g.beginPath();
        g.arc(x, y + 1, 16, 0, TAU);
        g.fillStyle = '#080808';
        g.fill();
        g.strokeStyle = 'rgba(220, 220, 220, 0.7)';
        g.lineWidth = 1;
        g.stroke();
        g.beginPath();
        g.arc(x, y + 1, 13.5, 0, TAU);
        g.strokeStyle = 'rgba(220, 220, 220, 0.2)';
        g.lineWidth = 0.6;
        g.stroke();
      });
    },
    stage,
    shadow: 'rgba(0, 0, 0, 0.5)',
    line(g, leak) {
      g.fillStyle = leak > 0.05 ? '#ff5a5a' : '#e6e6e6';
      g.fillRect(0, LINE_Y - 1, FW, 2 + leak * 3);
      leakWash(g, leak);
    },
    hudPlate: (g, top) => fadePlate(g, top, '0, 0, 0', 0.9, 50),
    life(g, x, y, on) {
      g.fillStyle = on ? '#ececec' : 'rgba(236, 236, 236, 0.2)';
      g.fillRect(x - 2.5, y - 6, 5, 12);
    },
    xp(g, p, flash) {
      g.fillStyle = 'rgba(255, 255, 255, 0.14)';
      g.fillRect(12, 35, FW - 24, 2);
      g.fillStyle = flash ? '#ffffff' : '#d6d6d6';
      g.fillRect(12, 35, (FW - 24) * p, 2);
    },
    hintY: 631,
    ui: (g) => buttons(g, '#0c0c0c', 'rgba(230, 230, 230, 0.55)', '#eeeeee', FONT, 0),
  };
}

const MAKERS: Record<string, () => ScreenLook> = { polish, ink, fort, gallery, mono };
export const SCREEN_KEYS = Object.keys(MAKERS);
const cache = new Map<string, ScreenLook>();

/** 시안 한 벌 (처음 부를 때 한 번 만든다, 브라우저에서만) */
export function screenLook(key: string): ScreenLook {
  let s = cache.get(key);
  if (!s) {
    const mk = MAKERS[key];
    if (!mk) throw new Error(`판 화면 시안 없음: ${key}`);
    s = mk();
    cache.set(key, s);
  }
  return s;
}
