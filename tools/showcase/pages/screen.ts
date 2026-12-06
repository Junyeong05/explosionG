import { c9Theme } from '../../../src/render/art/c9Theme';
import { ENEMY_KINDS } from '../../../src/render/screen/enemyArt';
import { screenLook, type ScreenLook } from '../../../src/render/screen/screenLook';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 판 화면 시안 (12-07 유저: "적군들이나 아이콘 배치들이나 게임 화면 있잖아. 무기 쪽들 말고 … 도파민 모드 시작하면 적 나오고 배경 있고
 * 밑에 아이콘 놓는 칸 있고 … 어색한 느낌 안 들게 다듬어 봐. 시안 여러 개 뽑아 보고 내가 고를게").
 * 지금 + 다섯 방향, 같은 봇 판 (웨이브 10 · 무기 여섯) 을 폰 화면 비율로. 무기 그림 · 공격은 그대로 (다른 세션), 바꾸는 건 판 · 적 · 칸 · HUD.
 * 그리기는 src/render/screen/ (screenLook.ts 한 벌, enemyArt.ts 적 그림), 켜는 곳 Renderer.screen. 게임은 아직 그대로.
 */

const SIX = ['arm_gatling:3', 'arm_zap:3', 'arm_area:2', 'arm_minigun:1', 'arm_a_sunray:1', 'arm_su_gorilla:1'];
const load = (xs: string[]) => ({ weapons: xs.map((x) => x.split(':')[0]), levels: Object.fromEntries(xs.map((x) => [x.split(':')[0], Number(x.split(':')[1])])) });
const RUN: Omit<Scene, 'title' | 'desc'> = { ...load(SIX), run: { wave: 10, seed: 4, level: 15, runMult: 1.331 }, seconds: 40, art: true, colors: true, motif: true, phone: true };

const LOOKS: { key: string | null; tag: string; title: string; desc: string; extra: string[] }[] = [
  {
    key: null,
    tag: '지금',
    title: '지금',
    desc: '돌바닥 · 장난감 같은 분홍 괴물 · 방어선 아래 벽돌 띠.',
    extra: ['어색한 곳: 위아래 검은 띠 · "실험 26.도파민 모드" 글이 경험치 막대에 걸침 · 손공격 안내 글이 받침 위에 겹침 · 단추가 받침 자리와 겹침 · 적이 바닥에 안 섬 (그림자 없음)'],
  },
  {
    key: 'polish',
    tag: 'A',
    title: 'A 다듬기',
    desc: '그림은 지금 그대로, 어색한 곳만. 바닥을 위아래 빈칸까지 이어 그리고 위는 어둠 (적이 걸어 나옴), 받침 자리 열 칸을 판다.',
    extra: ['적 발밑 그림자 · 실험 글 뺌 · 안내 글은 맨 아래 단추 사이로 · 단추는 작게 받침 아래로 · 위 HUD 는 어두운 띠 위에'],
  },
  {
    key: 'ink',
    tag: 'B',
    title: 'B 먹과 종이',
    desc: '화선지 바닥에 먹 괴물, 판은 옻칠 틀에 끼운 그림. 방어선은 마른 붓 한 획 + 낙관, 받침 자리는 금 테 구멍.',
    extra: ['무기 그림체 (수묵 · 우키요에 · 펜 …) 가 "그림 위의 그림" 으로 묶인다. 밝은 바닥이라 고리 · 불똥은 더해 밝히지 않음 · 적은 위 틀 밑에서 걸어 나옴'],
  },
  {
    key: 'fort',
    tag: 'C',
    title: 'C 밤 성벽',
    desc: '안개 낀 밤 들판에서 쇠 갑옷 무리가 길 따라 내려오고, 방어선은 성가퀴 · 받침 자리는 성벽 위 돌 포대.',
    extra: ['적은 모양으로 갈린다 (두건 졸개 · 사냥개 · 방패병 · 화약 짐꾼 · 결계 술사 · 무리 · 장군), 색은 눈빛만 · 횃불 둘'],
  },
  {
    key: 'gallery',
    tag: 'D',
    title: 'D 전시실',
    desc: '차분한 석판 바닥 · 가운데 조명, 적은 깎은 흑요석 결정 (금 사이로 종류 색). 받침 자리는 검은 융 위 놋쇠 테 + 이름판.',
    extra: ['무대가 가장 조용해서 25 그림체 무기가 다 산다 · 생물 아닌 적 (판 · 창 · 핵 · 군집 · 비석)'],
  },
  {
    key: 'mono',
    tag: 'E',
    title: 'E 무채색',
    desc: '바닥 · 적 · 틀 전부 흑백 (판화 칼자국 · 빗금 그늘), 색은 무기만 갖는다.',
    extra: ['"뭐가 뭔지 안 들어온다" (12-06) 쪽 답: 색 = 내 무기, 흑백 = 적 · 판. 붉은색은 화약 핵 · 장군 눈 · 샐 때만'],
  },
];

/** 적 여덟 종류: 방향마다 그 바닥 위에 한 줄 */
function roster(host: HTMLElement): void {
  const NAMES: Record<string, string> = { normal: '일반', rusher: '돌격', armored: '장갑', explosive: '폭발', shielded: '보호막', splitter: '분열', splitling: '분열체', boss: '보스' };
  const wrap = document.createElement('div');
  wrap.style.cssText = 'display:grid;gap:10px;margin-top:10px';
  const W = 360;
  const H = 74;
  for (const L of LOOKS) {
    const row = document.createElement('div');
    const cap = document.createElement('div');
    cap.textContent = L.title;
    cap.style.cssText = 'font-size:13px;color:var(--mute);margin-bottom:3px';
    const cv = document.createElement('canvas');
    cv.style.cssText = 'width:100%;max-width:720px;aspect-ratio:360/74;border-radius:8px;display:block';
    row.append(cap, cv);
    wrap.append(row);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = W * 2 * dpr;
    cv.height = H * 2 * dpr;
    const draw = () => {
      const g = cv.getContext('2d')!;
      g.setTransform(2 * dpr, 0, 0, 2 * dpr, 0, 0);
      const s: ScreenLook | null = L.key ? screenLook(L.key) : null;
      const base = c9Theme('full').stage!;
      // 바닥: 판 y 300 근처를 잘라 깐다
      g.save();
      g.translate(0, -300);
      if (s) {
        if (!s.ready()) return false;
        s.bg(g, 0, 300, W, H);
      } else {
        const img = base.bg as HTMLImageElement;
        if (!img.complete || !img.naturalWidth) return false;
        g.drawImage(img, 0, 0, 360, 640);
      }
      g.restore();
      const st = s?.stage ?? base;
      ENEMY_KINDS.forEach((k, i) => {
        const sp = st.enemies?.get(k);
        const x = 24 + i * 44.5;
        const r = k === 'boss' ? 17 : k === 'splitling' ? 7 : k === 'armored' ? 13 : 11;
        const size = r * 2 * (st.scale ?? 1.3);
        if (!sp) return;
        const img = sp.img as HTMLImageElement;
        if (img instanceof HTMLImageElement && (!img.complete || !img.naturalWidth)) return;
        if (s?.shadow) {
          g.beginPath();
          g.ellipse(x, 34 + size * 0.33, size * 0.3, size * 0.09, 0, 0, Math.PI * 2);
          g.fillStyle = s.shadow;
          g.fill();
        }
        const kk = size / Math.max(sp.w, sp.h);
        g.drawImage(sp.img, x - (sp.w * kk) / 2, 34 - (sp.h * kk) / 2, sp.w * kk, sp.h * kk);
        g.font = '700 8px system-ui, sans-serif';
        g.textAlign = 'center';
        g.fillStyle = s?.light ? '#2a2018' : '#e9e6df';
        g.fillText(NAMES[k], x, 68);
      });
      return true;
    };
    const tryDraw = () => {
      if (!draw()) setTimeout(tryDraw, 200);
    };
    tryDraw();
  }
  host.append(wrap);
}

const sections: Section[] = [
  {
    id: 'pick',
    title: '판 화면 다섯 방향',
    lead: '같은 봇 판 (웨이브 10 · 무기 여섯, 씨앗 4) 을 폰 화면 비율로. 판 밖 위아래 빈칸 · 단추 (일시정지 · 실험 · 배속) 자리까지 보인다. 무기 · 공격 그림은 그대로.',
    scenes: LOOKS.map((L) => ({ ...RUN, title: L.title, tag: L.tag, desc: L.desc, extra: L.extra, screen: L.key ?? undefined })),
  },
  {
    id: 'enemies',
    title: '적 여덟 종류',
    lead: '방향마다 그 바닥 위에 일반 · 돌격 · 장갑 · 폭발 · 보호막 · 분열 · 분열체 · 보스. 크기는 판에서와 같은 비율.',
    render: roster,
    scenes: [],
  },
  {
    id: 'same',
    title: '다섯 방향 공통으로 고친 것',
    list: [
      '위아래 검은 띠 → 바닥을 빈칸까지 이어 그림 (폰마다 길이가 달라도 판 크기 · 판정은 그대로)',
      '위 HUD: "실험 26.도파민 모드" 글 뺌, 목숨 · LV · WAVE · 경험치 막대가 받침 띠 위에 (적이 그 밑에서 나옴)',
      '아래 칸: 받침 자리 열 칸이 비어 있어도 보임 (무기를 얻으면 하나씩 찬다), 손공격 안내 글은 받침 위가 아니라 맨 아래 단추 사이로',
      '단추: 받침 첫 줄 (방어선 + 16) 과 안 겹치게 작게 맨 아래로, 결은 그 방향 틀에 맞춤 (게임에 넣을 때 style.css)',
      '적: 발밑 그림자 (전시실 · 다듬기 포함), 종류는 모양으로 먼저 갈림',
    ],
    scenes: [],
  },
];

const page: Page = {
  name: '판 화면 시안',
  title: '판 화면 시안 — 적 · 바닥 · 아래 칸 · HUD',
  lead: '무기 말고 판 쪽 (적 · 배경 · 받침 칸 · 위 HUD · 단추) 을 다섯 방향으로. 마음에 드는 걸 고르면 (섞어도 됨) 게임에 넣는다.',
  sections,
};
mount(page);
