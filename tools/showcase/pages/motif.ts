import { ART, ART_SKINS, ART_SKINS_C12, MOTIF, type ArtSkin } from '../../../src/render/fx/artSkin';
import { MOTIF_NAME, MOTIF_OF, motifDrag, motifMark, motifVortex, type MotifKey } from '../../../src/render/fx/artMotif';
import { chevron, decal } from '../../../src/render/fx/toon';
import { LOOK } from '../../../src/render/palette';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 그림체 무늬 표시 시안 (12-06 유저: "공격 위치 마크해 주는 동그란 거나 빨아들이는 이펙트가 색깔 정도로만 차이가 있고 애매하다.
 * 그림체에 맞는 이펙트로 그려서 해 볼 수도 있나?").
 * 견본: 그림체 25 가지마다 지금 표시 · 새 표시 · 새 끌어모으기 (canvas 에 직접). 판: 같은 판을 그림체 하나로 (styleAll) 무늬 켠 채.
 */

const STYLE_NAME: Record<string, string> = {
  sumi: '수묵', ukiyo: '우키요에', dancheong: '단청', pen: '펜 판화', noir: '느와르', greek: '그리스 도기', egypt: '이집트', codex: '코덱스',
  poster: '포스터', popart: '팝아트', glass: '스테인드글라스', oil: '유화', nouveau: '아르누보', gameicon: '게임 아이콘', pixel: '픽셀',
  blueprint: '도면', stencil: '스텐실', retrosf: '70년대 SF', palekh: '팔레흐', natural: '박물학 도판', norse: '노르드 목각',
  deco: '아르데코', persian: '페르시아', papercut: '중국 전지', tapestry: '바이외 자수',
};
const KEYS = Object.keys(MOTIF_OF);
const skin = (k: string): ArtSkin => ART_SKINS[k] ?? ART_SKINS_C12[k];
const isNew = (k: string) => !ART_SKINS[k];

// ─── 견본 (그림체마다 세 칸) ───────────────────────────────────

const W = 360;
const H = 118;
const BOARD = '#2f2d35';

function panel(g: CanvasRenderingContext2D, k: string, which: 0 | 1 | 2, cx: number, cy: number, t: number): void {
  const sk = skin(k);
  const was = { on: MOTIF.on, toon: LOOK.toon, skin: ART.skin };
  LOOK.toon = true;
  MOTIF.t = t;
  try {
    if (which === 2) {
      MOTIF.on = true;
      ART.skin = sk;
      const k2 = (t % 2.2) / 2.2;
      const R = 44 * (1 - 0.35 * k2);
      decal(g, () => {
        g.beginPath();
        g.arc(cx, cy, R, 0, Math.PI * 2);
      }, sk.pal[0], { fill: 0.08, rim: 0.85 });
      const mk = MOTIF_OF[k] as MotifKey;
      motifVortex(g, sk, mk, cx, cy, R, k2, 3);
      // 끌려가는 적 셋: 범위 가장자리에서 맴돌며 가운데로, 뒤로 그 그림체 꼬리
      for (let i = 0; i < 3; i++) {
        const q = (k2 + i * 0.3) % 1;
        const ang = i * 2.1 + q * 1.6;
        const d = 52 * (1 - q) + 10;
        const ex = cx + Math.cos(ang) * d;
        const ey = cy + Math.sin(ang) * d * 0.85;
        const ux0 = cx - ex;
        const uy0 = cy - ey;
        const l = Math.hypot(ux0, uy0) || 1;
        const ux = (ux0 / l) * 0.93 - (uy0 / l) * 0.37;
        const uy = (uy0 / l) * 0.93 + (ux0 / l) * 0.37;
        motifDrag(g, sk, mk, ex, ey, ux, uy, 22, 6, i);
        g.beginPath();
        g.arc(ex, ey, 6, 0, Math.PI * 2);
        g.fillStyle = '#c0425a';
        g.fill();
        g.strokeStyle = '#1a0d12';
        g.lineWidth = 1.5;
        g.stroke();
      }
      return;
    }
    if (which === 1) {
      // 새 공격 자리: 크기 그대로, 무늬가 차오르고 조각이 다가온다 (1.6초 되풀이)
      MOTIF.on = true;
      ART.skin = sk;
      motifMark(g, sk, MOTIF_OF[k] as MotifKey, cx, cy, 34, (t % 1.6) / 1.6);
      return;
    }
    // 지금: 고리가 조여 들고 갈매기 넷이 다가온다 (1.6초 되풀이)
    MOTIF.on = false;
    ART.skin = isNew(k) ? null : sk;
    const f = (t % 1.6) / 1.6;
    const st = f < 0.33 ? 0 : f < 0.66 ? 0.5 : 1;
    const rr = 34 * (1.12 - 0.12 * f);
    const col = sk.pal[0];
    decal(g, () => {
      g.beginPath();
      g.arc(cx, cy, rr, 0, Math.PI * 2);
    }, col, { fill: 0.05 + 0.11 * st, rim: 0.45 + 0.5 * st, w: 1 });
    const cr = rr + 4 + 10 * (1 - st);
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
      chevron(g, cx + Math.cos(a) * cr, cy + Math.sin(a) * cr, a + Math.PI, 6, col, 0.4 + 0.5 * st);
    }
  } finally {
    MOTIF.on = was.on;
    LOOK.toon = was.toon;
    ART.skin = was.skin;
  }
}

function swatches(host: HTMLElement): void {
  const wrap = document.createElement('div');
  wrap.style.cssText = 'display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin-top:10px';
  host.append(wrap);
  const items: { c: HTMLCanvasElement; k: string; vis: boolean }[] = [];
  for (const k of KEYS) {
    const box = document.createElement('div');
    box.style.cssText = 'background:#1c1b21;color:#ece8df;border-radius:10px;padding:8px 8px 6px;min-width:0';
    const h = document.createElement('div');
    h.style.cssText = 'font-size:13px;margin-bottom:4px;display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap';
    const name = document.createElement('b');
    name.textContent = STYLE_NAME[k] ?? k;
    const m = document.createElement('span');
    m.style.cssText = 'opacity:.75;font-size:12px';
    m.textContent = MOTIF_NAME[MOTIF_OF[k]] + (isNew(k) ? ' · 전엔 결 없음' : '');
    h.append(name, m);
    const c = document.createElement('canvas');
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    c.width = W * dpr;
    c.height = H * dpr;
    c.style.cssText = 'width:100%;height:auto;display:block;border-radius:6px';
    const cap = document.createElement('div');
    cap.style.cssText = 'display:grid;grid-template-columns:1fr 1fr 1fr;font-size:11px;opacity:.7;text-align:center;margin-top:3px';
    for (const s of ['지금 (조여 듦)', '새 · 공격 자리', '새 · 끌려가는 적']) {
      const d = document.createElement('span');
      d.textContent = s;
      cap.append(d);
    }
    box.append(h, c, cap);
    wrap.append(box);
    items.push({ c, k, vis: false });
  }
  const io = new IntersectionObserver((es) => {
    for (const e of es) {
      const it = items.find((i) => i.c === e.target);
      if (it) it.vis = e.isIntersecting;
    }
  });
  for (const it of items) io.observe(it.c);
  const t0 = performance.now();
  const frame = () => {
    const t = (performance.now() - t0) / 1000;
    for (const it of items) {
      if (!it.vis) continue;
      const g = it.c.getContext('2d')!;
      const dpr = it.c.width / W;
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.fillStyle = BOARD;
      g.fillRect(0, 0, W, H);
      g.fillStyle = 'rgba(255,255,255,0.05)';
      g.fillRect(W / 3, 0, 1, H);
      g.fillRect((W * 2) / 3, 0, 1, H);
      for (const p of [0, 1, 2] as const) panel(g, it.k, p, W / 6 + (p * W) / 3, H / 2, t);
    }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

// ─── 판 ───────────────────────────────────────────────────

/** 포격 (박격포) · 하늘 낙하 (운석) · 끌어모으기 (중력장) · 깔린 함정 (지뢰) + 소총 */
const LOAD = ['arm_mortar', 'arm_meteor', 'arm_f_gravity', 'arm_tr_mines', 'arm_rifle'];
const base: Omit<Scene, 'title' | 'desc'> = { weapons: LOAD, level: 3, keep: 18, hpMul: 5, seconds: 18, art: true, taps: true };

const PAIRS = ['sumi', 'glass', 'norse', 'papercut'];

const sections: Section[] = [
  {
    id: 'what',
    title: '무엇이 바뀌나',
    lead: '지금은 그림체마다 원의 색 · 선 굵기만 달라서 (그리고 새 그림체 아홉은 아예 기본 셀 그대로) 원은 다 "원" 이었다. 이번엔 모양을 그림체 것으로.',
    list: [
      '바닥 원 (떨어질 자리 · 포격 자리 · 깔린 함정 · 끌림 범위): 그림체 무늬 테 — 수묵은 붓 원상, 우키요에는 물결, 단청은 꽃잎, 그리스는 뇌문, 유리는 장미창 …',
      '2차: 공격 자리 원이 줄어들지 않는다. 크기는 실제로 맞는 범위 그대로, 무늬가 12시부터 시계 방향으로 차오르는 게 남은 시간 (다 차면 두 번 깜박 = 곧). 칠도 차오를수록 짙게',
      '갈매기 자리엔 그 무늬의 조각 넷 (꽃잎 · 물결 · 룬 · 십자수 · 핀 …) 이 바깥에서 테로 다가온다',
      '2차: 끌려가는 적 뒤로 그 그림체 결의 끌린 자국 (수묵 · 우키요에는 붓 자국, 픽셀은 네모 점, 도면은 이동 화살, 유화 · 아이콘은 번진 띠, 나머지는 외곽선 진 속도선) + 무늬 조각이 떨어져 나와 흩날린다',
      '끌어모으기 가운데: 색 나선 대신 그 조각들이 나선을 따라 빨려 든다',
      '그림체 25 가지 전부 (전엔 결이 없던 스텐실 · SF · 팔레흐 · 도판 · 노르드 · 아르데코 · 페르시아 · 전지 · 자수 포함). 무늬 색은 그림체 물감, 불 · 얼음 · 독 무기는 원소 색 그대로',
      '판 · 숫자는 그대로 (그림만). 게임에는 아직 안 넣음 (스위치 Renderer.motif)',
    ],
    scenes: [],
  },
  {
    id: 'swatch',
    title: '견본 25',
    lead: '그림체마다 세 칸: 지금 (조여 드는 원) · 새 공격 자리 (크기 그대로 차오름) · 새 끌려가는 적 (꼬리). 실제 게임 그리기 코드 그대로 돌린다.',
    render: swatches,
    scenes: [],
  },
  {
    id: 'pairs',
    title: '판에서: 지금 vs 새',
    lead: '같은 판 (박격포 · 운석 · 중력장 · 지뢰 · 소총 Lv3). 연출 결만 그 그림체로 맞췄다 (무기 그림은 제 그림 그대로).',
    scenes: PAIRS.flatMap((k) => [
      { ...base, styleAll: k, title: `${STYLE_NAME[k]} · 지금`, tag: '지금', desc: isNew(k) ? '결이 없어 기본 셀 원 · 갈매기.' : '그림체 색 · 선 굵기만 다른 원.' },
      { ...base, styleAll: k, motif: true, title: `${STYLE_NAME[k]} · 새`, tag: '새', desc: `${MOTIF_NAME[MOTIF_OF[k]]}. 갈매기 · 끌림도 같은 무늬.` },
    ]),
  },
  {
    id: 'all',
    title: '판에서: 그림체 25',
    lead: '같은 판을 그림체 하나씩 (새 표시만).',
    scenes: KEYS.map((k) => ({ ...base, styleAll: k, motif: true, title: STYLE_NAME[k] ?? k, tag: MOTIF_NAME[MOTIF_OF[k]].split(' (')[0], desc: MOTIF_NAME[MOTIF_OF[k]] + '.' })),
  },
];

const page: Page = {
  name: '그림체 무늬 표시',
  title: '공격 자리 · 끌어모으기 표시를 그림체 모양으로',
  lead: '공격 자리 원 · 갈매기 · 끌려가는 적이 색만 달라 애매하던 것. 그림체 25 가지마다 제 무늬로 (2차: 원은 크기 그대로 차오름, 끌려가는 적에 그림체 꼬리).',
  sections,
};
mount(page);
