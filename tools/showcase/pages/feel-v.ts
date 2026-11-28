import { ARMS } from '../../../src/data/chaos';
import { WEAPON_PALETTE } from '../../../src/render/weaponColors';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 체감 (V): 세진 게 눈에 보이게 (11-28 회의 "세진 게 숫자 · 눈으로 확확", docs/design/feel-meeting.md 종합 V).
 * 왼쪽 전(RunConfig.fxOld), 오른쪽 지금. 둘 다 무기 고유 색 켬 · 네온 뺀 판.
 */
const N = (id: string) => ARMS[id]?.name ?? id;

function pair(base: Omit<Scene, 'title' | 'desc' | 'old'>, title: string, before: string, after: string): Scene[] {
  return [
    { ...base, colors: true, old: true, title: `${title} · 전`, tag: '전', desc: before },
    { ...base, colors: true, title: `${title} · 지금`, tag: '지금', desc: after },
  ];
}
/** Lv1 로 시작해 3 · 7 · 11 · 15초에 레벨 업 카드를 고른다 (19초마다 처음부터) */
const climb = (id: string, from = 1): Pick<Scene, 'levels' | 'levelUps' | 'seconds'> => ({
  levels: { [id]: from },
  levelUps: [3, 7, 11, 15].slice(0, 5 - from).map((t) => [t, id] as [number, string]),
  seconds: 19,
});

/** 예전 팔레트 (11-28 고유 색 처음) */
const OLD_PALETTE = ['#3ce0ff', '#ffd23e', '#7dff4d', '#c58cff', '#ff8a3c', '#ff6ad5', '#3effb0', '#6f9bff', '#e8ff5a', '#ffb08a', '#2fc9b5', '#f0f4ff'];
const ENEMY = ['#ff4d6d', '#ff9a3c', '#ffe14d', '#4d7cff', '#3cf0e0', '#b05cff', '#d49cff', '#ff3cc8'];

function lab(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const [r, g, b] = [lin((n >> 16) & 255), lin((n >> 8) & 255), lin(n & 255)];
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047;
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  const z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883;
  return [116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))];
}
const dE = (a: string, b: string) => {
  const p = lab(a);
  const q = lab(b);
  return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
};

/** 팔레트 줄: 색 칸 + 가장 가까운 적 색과 ΔE */
function paletteRow(host: HTMLElement, label: string, pal: readonly string[], dist = true): void {
  const row = document.createElement('div');
  row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:6px 0 12px';
  const h = document.createElement('div');
  h.textContent = label;
  h.style.cssText = 'width:100%;font-size:13px;opacity:.8';
  row.append(h);
  for (const p of pal) {
    const d = Math.min(...ENEMY.map((e) => dE(p, e)));
    const cell = document.createElement('div');
    cell.style.cssText = 'display:flex;flex-direction:column;align-items:center;font:11px/1.3 ui-monospace,monospace;width:44px';
    const sw = document.createElement('div');
    sw.style.cssText = `width:30px;height:30px;border-radius:50%;background:${p};border:2.5px solid rgba(0,0,0,.55)`;
    const t = document.createElement('div');
    t.textContent = dist ? `ΔE ${Math.round(d)}` : p.slice(1);
    t.style.color = dist && d < 25 ? '#ff6b81' : 'inherit';
    cell.append(sw, t);
    row.append(cell);
  }
  host.append(row);
}

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '레벨 = 크기: 점 같은 탄 · 소환수 · 던진 것 · 회전체 · 낙하물 그림, 예광탄 굵기, 고리 굵기 ×(1 + 0.1·(레벨−1)). Lv5 는 ×1.4. 판정 크기 · 피해는 그대로, 장판 · 소용돌이는 그대로. 합친 몸은 등급(안에 든 무기 중 가장 낮은 레벨)',
      '받침 레벨 고리: 1.6px 금색 점 대신 무기 색 고리를 레벨 수만큼 칸으로 나눈다. Lv5 는 안쪽에 고리 한 겹 더 (겹고리). 합친 몸은 안에 든 무기 수만큼 칸',
      '레벨 업 고른 순간: 그 무기(합친 몸 안이면 몸)를 바로 쏜다 (쿨 0). 받침 위 글이 전 → 후 수치 ("한 방 22 → 28", "한 번에 탄 1 → 2"). 받침 없는 손공격은 탭 안내 위에. 다음 카드가 기다리면(한 번에 두 레벨) 안 한다',
      '피해 숫자 크기 = 11 + 3·log2(한 방 ÷ 그 무기 기본 한 방), 11~22px. 큰 숫자는 동시에 6개까지',
      '네온 잔재 빼기: 광선 굵기가 레벨을 따름 (전엔 Lv1 굵기 그대로) · 탄 둘레 빛 원판(막대사탕) 없음 · 맞은 적은 순백 대신 적 색 + 맞힌 무기 색 반반, 같은 적은 0.15초에 한 번까지 · 번개 · 주문 · 칼선 · 충전 광선의 흰 심 없음 · 함정 흰 고리 → 무기 색 · 레벨 업 · 공명은 고리만 (원판 없음)',
      '무기 색: 모든 색이 모든 적 색과 ΔE 25 이상, 흰색 뺌 (아래 색 줄)',
    ],
    table: [
      ['잰 것', '전', '지금'],
      ['레벨 업 고른 뒤 그 무기 첫 발 (봇 8판 · 6분, 가운데)', '1.30초', '0.00초'],
      ['… 0.05초 안에 쏜 비율', '4%', '81%'],
      ['광선 · 번개 18 중 레벨 따라 굵어지는 것', '0', '15'],
      ['광선이 지지는 적이 하얀 시간', '60% (순백)', '0% (30% 무기 색 반반)'],
      ['무기 색 ↔ 적 색 가장 가까운 ΔE', '8', '27'],
      ['무기 색끼리 가장 가까운 ΔE2000', '11.7', '18.6'],
      ['피해 숫자 크기', '11px 고정', '11~22px'],
      ['받침 레벨 표시', '1.6px 금색 점', '2.5px 무기 색 고리 칸'],
      ['피해 · 처치 (pair.ts 8개, 20초)', '—', '출력 같음'],
    ],
    scenes: [],
  },
  {
    id: 'levelup',
    title: '레벨 업 순간',
    lead: 'Lv1 에서 시작해 3 · 7 · 11 · 15초에 레벨 업 카드를 고른다. 전: 다음 쿨까지 안 쏘고 12px 글 "효과 이름" 만. 지금: 고른 순간 쏘고, 전 → 후 수치, 받침 고리 칸이 하나씩 는다.',
    scenes: [
      ...pair({ weapons: ['arm_sniper'], ...climb('arm_sniper') }, N('arm_sniper'), '쿨 2초 무기: 고르고 다음 쿨까지 그대로.', '고르자마자 한 발. "한 방 64 → 83" 처럼 수치가, 탄 굵기도 레벨마다 굵어진다.'),
      ...pair({ weapons: ['arm_shotgun'], ...climb('arm_shotgun') }, N('arm_shotgun'), '산탄 수가 늘어도 글만 잠깐.', '"산탄 7 → 9" · 바로 한 번 쏜다.'),
      ...pair({ weapons: ['arm_sheep'], ...climb('arm_sheep') }, N('arm_sheep'), '숫양 크기가 레벨과 상관없이 같다.', '레벨마다 숫양이 10%씩 커진다 (판정은 그대로).'),
      ...pair({ weapons: ['arm_punch'], taps: true, ...climb('arm_punch') }, N('arm_punch'), '손공격은 받침이 없어 레벨 업해도 아무것도 안 뜬다.', '탭 안내 위에 "충격 타격 Lv 1 → 2 · 한 방 …" 이 뜬다.'),
    ],
  },
  {
    id: 'size',
    title: '레벨 = 크기 · 받침 고리',
    lead: '같은 무기 Lv1 · Lv3 · Lv5 (지금 모습). 받침 고리 칸 = 레벨, Lv5 는 겹고리. 합친 몸은 안에 든 무기 수만큼 칸.',
    scenes: [
      { weapons: ['arm_mlrs'], level: 1, colors: true, title: `${N('arm_mlrs')} Lv1`, tag: 'Lv1', desc: '고리 한 칸.' },
      { weapons: ['arm_mlrs'], level: 3, colors: true, title: `${N('arm_mlrs')} Lv3`, tag: 'Lv3', desc: '고리 세 칸, 로켓 ×1.2.' },
      { weapons: ['arm_mlrs'], level: 5, colors: true, title: `${N('arm_mlrs')} Lv5`, tag: 'Lv5', desc: '고리 다섯 칸 + 안쪽 겹고리, 로켓 ×1.4.' },
      { weapons: ['arm_smg', 'arm_chicken', 'arm_sp_disc'], level: 1, colors: true, title: '기관단총 · 닭 · 원반 Lv1', tag: 'Lv1', desc: '예광탄 · 소환수 · 회전체.' },
      { weapons: ['arm_smg', 'arm_chicken', 'arm_sp_disc'], level: 5, colors: true, title: '기관단총 · 닭 · 원반 Lv5', tag: 'Lv5', desc: '예광탄 굵기 · 닭 · 원반이 ×1.4.' },
      { weapons: ['arm_mlrs', 'arm_su_tiger', 'arm_cannon'], fuse: [['arm_mlrs', 'arm_su_tiger'], ['arm_mlrs', 'arm_cannon']], fuse4: true, v5: true, level: 3, colors: true, title: '합친 몸 (셋)', tag: '합성', desc: '안에 든 무기 셋 = 고리 세 칸. 몸의 탄은 등급(가장 낮은 레벨 3) 크기.' },
    ],
  },
  {
    id: 'neon',
    title: '네온 잔재 빼기',
    lead: '전 · 지금. 흰 심 · 흰 번쩍 · 둘레 원판이 없어지고 무기 색이 남는다.',
    scenes: [
      ...pair({ weapons: ['arm_laser'], level: 5 }, `${N('arm_laser')} Lv5`, '줄기가 Lv1 굵기 그대로, 지지는 적이 내내 하얗다.', '줄기가 Lv5 굵기(5), 맞은 적은 0.15초에 한 번 무기 색과 반반으로 번쩍.'),
      ...pair({ weapons: ['arm_tesla'], level: 3 }, N('arm_tesla'), '방전 줄기 가운데 흰 심, 끝에 원판.', '어두운 테두리 + 무기 색 + 옅은 속 (흰 심 없음).'),
      ...pair({ weapons: ['arm_railgun'], level: 3 }, N('arm_railgun'), '충전 빛줄기에 흰 심 · 무기 끝 원판.', '단단한 색 줄기만.'),
      ...pair({ weapons: ['arm_slash'], taps: true, level: 3 }, N('arm_slash'), '칼선 가운데 흰 줄.', '칼선이 무기 색.'),
      ...pair({ weapons: ['arm_m_poly'], level: 3 }, N('arm_m_poly'), '주문 빛줄기에 흰 심.', '무기 색 줄기.'),
      ...pair({ weapons: ['arm_tr_mines'], level: 3 }, N('arm_tr_mines'), '밟히면 흰 고리 · 흰 원판이 깜박인다.', '무기 색 고리가 깜박인다.'),
      ...pair({ weapons: ['arm_smg', 'arm_sheep'], fuse: [['arm_smg', 'arm_sheep']], fuse4: true, v5: true, level: 3 }, '합친 몸 · 공명', '탄마다 둘레 원판(막대사탕), 공명 중 받침에 큰 원판 · 흰 고리.', '원판 없이 탄만, 공명 게이지는 무기 색 고리.'),
    ],
  },
  {
    id: 'nums',
    title: '피해 숫자 크기',
    lead: '센 한 방은 크게, 잔 피해는 11px 그대로.',
    scenes: [
      ...pair({ weapons: ['arm_amr', 'arm_smg'], level: 4 }, `${N('arm_amr')} + ${N('arm_smg')}`, '대물저격 한 방도 기관단총 한 발도 11px.', '대물저격은 한 방이 기본의 몇 배냐에 따라 최대 22px, 기관단총은 11px.'),
    ],
  },
  {
    id: 'palette',
    title: '무기 색',
    lead: '모든 무기 색이 모든 적 색(빨강 · 주황 · 노랑 · 파랑 · 청록 · 보라 · 연보라 · 보스 자홍)과 ΔE 25 이상. 숫자 = 가장 가까운 적 색과의 ΔE, 빨간 숫자는 25 미만.',
    render: (host) => {
      paletteRow(host, `전 (${OLD_PALETTE.length}색)`, OLD_PALETTE);
      paletteRow(host, `지금 (${WEAPON_PALETTE.length}색)`, WEAPON_PALETTE);
      paletteRow(host, '적 색', ENEMY, false);
    },
    scenes: [
      { weapons: ['arm_pistol', 'arm_shotgun', 'arm_smg', 'arm_rifle', 'arm_mlrs', 'arm_sniper', 'arm_cannon', 'arm_chicken'], level: 3, colors: true, title: '무기 여덟', tag: '지금', desc: '앞에서부터 하늘 · 연두 · 분홍 · 다홍 · 연파랑 · 초록 · 살구 · 청록.' },
    ],
  },
];

const page: Page = {
  name: '체감 보이게',
  title: '체감 (V): 세진 게 눈에 보이게',
  lead: '레벨이 오르면 크기 · 받침 고리 · 숫자 · 바로 쏘기로 보이게, 네온 잔재(흰 심 · 흰 번쩍 · 원판)는 빼고. 왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적.',
  notes: ['어색한 카드는 제목으로 알려 주면 그 규칙을 고친다 (모든 무기에 같이).'],
  sections,
};

// 묶음 페이지(feel.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
