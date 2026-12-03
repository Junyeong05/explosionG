import { ARMS, ATTACK_CATEGORIES, CATEGORY_COLOR, CATEGORY_LABEL } from '../../../src/data/chaos';
import { toonColor } from '../../../src/render/palette';
import { WEAPON_PALETTE } from '../../../src/render/weaponColors';
import type { EnemyKind } from '../../../src/data/enemies';
import type { EnemySprite, StageArt, ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { sprites } from './themes-art';
import { C9_BLENDER } from './c9-data';
import { C9_STAGE, type StagePic } from './c9-stage-data';

/**
 * c9 연출 셀 결 (12-03 유저: "그 무기 공격범위 나오는 이펙트랑. 뭐 공격 효과들 이펙트 그런거들 싹 한번 같이 작업해봐주면은 좋겠네").
 * 무기 · 적 · 판은 c9 셀 렌더 그대로 (stage-c9 의 '전부'), 연출만 지금(네온 뺀 flat) ↔ 셀(Renderer.toon) 나란히.
 * 셀 결: src/render/fx/toon.ts (공통 도우미 + ctx 갈고리), 폭발 송이 effects.ts Puffs, 범위 표시 Renderer.drawZone · chaosDraw.
 */

const WEAPONS = sprites('color', C9_BLENDER, 'c9bl');

function img(p: StagePic | undefined): HTMLImageElement | null {
  if (!p) return null;
  const i = new Image();
  i.src = p.src;
  return i;
}

/** 종류별 그림 + 흰 실루엣 (맞을 때) */
function enemySet(pics: Record<string, StagePic>): Map<string, EnemySprite> {
  const m = new Map<string, EnemySprite>();
  for (const [kind, p] of Object.entries(pics)) {
    const i = img(p)!;
    const sp: EnemySprite = { img: i, white: null, w: p.w, h: p.h };
    i.onload = () => {
      const c = document.createElement('canvas');
      c.width = i.naturalWidth;
      c.height = i.naturalHeight;
      const g = c.getContext('2d')!;
      g.drawImage(i, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = '#ffffff';
      g.fillRect(0, 0, c.width, c.height);
      sp.white = c;
    };
    m.set(kind, sp);
  }
  return m;
}

const STAGE: StageArt = { key: 'full', bg: img(C9_STAGE.bg.full), enemies: enemySet(C9_STAGE.beast), scale: 1.3, sway: true };
const THEME: ThemeSet = { sprites: WEAPONS, mount: 1.5, unit: 1.2, stage: STAGE };

const MIX: [EnemyKind, number][] = [
  ['normal', 40], ['armored', 12], ['rusher', 12], ['explosive', 12], ['shielded', 10], ['splitter', 8], ['splitling', 6],
];

const N = (id: string) => ARMS[id]?.name ?? id;

type Base = Omit<Scene, 'title' | 'desc' | 'tag' | 'toon'>;

/** 지금 (flat) · 셀 (toon) 한 쌍. 같은 씨앗 · 같은 적 */
function pair(base: Base, title: string, now: string, toon: string): Scene[] {
  for (const id of base.weapons) if (!ARMS[id]) throw new Error(`무기 없음: ${id}`);
  const common = { level: 4, seconds: 12, colors: true, theme: THEME, mix: MIX, ...base };
  return [
    { ...common, title: `${title} · 지금`, tag: '지금', desc: now },
    { ...common, toon: true, title: `${title} · 셀`, tag: '셀', desc: toon },
  ];
}

interface Cat {
  id: string;
  title: string;
  base: Base;
  now: string;
  toon: string;
}

const CATS: Cat[] = [
  {
    id: 'hand', title: '손공격', base: { weapons: ['arm_punch', 'arm_slash'], taps: true },
    now: '맨 앞 적을 0.45초마다 누른다. 얇은 고리 두 겹과 회색 칼선.',
    toon: '누른 자리에 셀 송이가 툭 터지고 굵은 충격 띠 하나. 가시는 남색 테 낀 굵은 선, 칼선은 계단 세 칸.',
  },
  {
    id: 'gun', title: '총', base: { weapons: ['arm_rocket', 'arm_shotgun'] },
    now: '로켓 연기는 옅은 점, 터진 자리는 얇은 고리와 작은 빛 점.',
    toon: '탄은 남색 테 낀 단단한 색, 로켓 연기는 테 낀 회색 덩이. 터지면 겹친 원 송이가 튀어 커졌다 연기 덩이로 흩어진다.',
  },
  {
    id: 'turret', title: '포격', base: { weapons: ['arm_mortar', 'arm_t_incendiary'] },
    now: '떨어질 자리에 가는 점선 고리, 불 장판은 번지는 빛 원.',
    toon: '떨어질 자리는 바닥에 칠한 표시 (옅은 칠 · 두 톤 테 · 굵은 토막), 불 장판도 같은 결.',
  },
  {
    id: 'summon', title: '소환수', base: { weapons: ['arm_su_wolf', 'arm_bear'] },
    now: '물고 할퀼 때 작은 빛 점과 얇은 고리.',
    toon: '맞은 자리에 외곽선 낀 각진 파편과 굵은 띠.',
  },
  {
    id: 'magic', title: '주문', base: { weapons: ['arm_blackhole', 'arm_m_timestop'] },
    now: '블랙홀 경계는 가는 점선, 나선은 반투명 선. 시간 정지는 옅은 그러데이션.',
    toon: '경계는 굵은 토막 테, 나선 팔은 남색 테 낀 띠. 시간 정지 구역은 계단 세 칸 칠.',
  },
  {
    id: 'trap', title: '함정', base: { weapons: ['arm_tr_mines', 'arm_tr_lego'], keep: 8 },
    now: '깔린 함정 둘레에 아주 옅은 1px 점선.',
    toon: '깔린 함정마다 바닥 표시 (옅은 칠 · 두 톤 테 · 굵은 토막). 밟히면 테가 깜박이며 부푼다.',
  },
  {
    id: 'air', title: '공중', base: { weapons: ['arm_satellite', 'arm_meteor'], level: 5 },
    now: '기둥 조준은 옅은 띠와 가는 점선, 운석 떨어질 자리는 아주 옅은 1px 고리.',
    toon: '기둥 조준은 칠한 띠 (계단으로 짙어짐) + 두 톤 가장자리 + 내려오는 갈매기. 떨어질 자리는 바닥 표시와 조여 드는 갈매기 넷.',
  },
  {
    id: 'charge', title: '돌격', base: { weapons: ['arm_c_bikers', 'arm_rhino'] },
    now: '밟은 자리에 둥근 빛, 발밑 먼지는 옅은 원.',
    toon: '밟은 자리는 평평한 별 번쩍, 먼지는 남색 테 낀 덩이 (알파 계단).',
  },
  {
    id: 'sound', title: '음파', base: { weapons: ['arm_s_trumpet', 'arm_quake'] },
    now: '물결 고리 세 겹 (반투명), 지진 금은 어두운 틈 + 색 속.',
    toon: '고리마다 남색 테 · 그 색 띠. 지진 앞 띠는 계단 칠, 흙 알갱이는 테 낀 조각.',
  },
  {
    id: 'spinner', title: '회전체', base: { weapons: ['arm_saw', 'arm_sp_boomerang'] },
    now: '톱 꼬리는 겹친 반투명 줄.',
    toon: '꼬리는 짧은 계단 줄 넷, 튀는 불똥은 테 낀 짧은 획.',
  },
  {
    id: 'field', title: '장판', base: { weapons: ['arm_f_swamp', 'arm_f_electric'] },
    now: '번지는 빛 원 + 가는 테 + 작은 점.',
    toon: '바닥에 칠한 웅덩이: 옅은 칠 (두 칸 깜박) · 두 톤 테 · 안쪽 도는 굵은 토막 · 테 낀 기포 조각.',
  },
  {
    id: 'ray', title: '광선', base: { weapons: ['arm_tesla', 'arm_r_flashlight'], hpMul: 8 },
    now: '번개 · 빛줄기는 어두운 테 + 색 + 옅은 속.',
    toon: '번개는 꺾인 지그재그에 흰 심 · 그 색 띠 · 남색 테, 불똥은 테 낀 획.',
  },
  {
    id: 'throw', title: '투척', base: { weapons: ['arm_th_molotov', 'arm_th_melon'] },
    now: '튕길 때 작은 빛 점, 불 장판은 번지는 빛.',
    toon: '튕긴 자리는 별 번쩍과 테 낀 파편, 불 장판은 바닥 칠.',
  },
  {
    id: 'swarm', title: '떼', base: { weapons: ['arm_sw_mosquito', 'arm_sw_bats'] },
    now: '덮인 적 둘레에 옅은 1px 고리와 작은 점.',
    toon: '덮인 적 표시는 남색 테 낀 고리와 테 낀 점, 나는 떼 꼬리도 테 낀 짧은 획.',
  },
  {
    id: 'spirit', title: '정령', base: { weapons: ['arm_drone', 'arm_sl_crystal'] },
    now: '정령 탄은 빛 원, 맞은 자리는 얇은 고리.',
    toon: '정령 탄은 셀 원판 (그늘 · 제 색 · 밝은 점), 맞은 자리는 굵은 띠와 별.',
  },
];

/** 색 견본: 지금 색 (위) · 셀 색 (아래) 나란히. 갈래 15 + 무기 고유 색 11 */
function swatches(host: HTMLElement): void {
  const st = document.createElement('style');
  st.textContent = `.sw{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:6px;margin:8px 0 14px}
.sw figure{margin:0;border-radius:8px;overflow:hidden;background:#1a1d25;font-size:11px;color:#c9c4b4;text-align:center;min-width:0}
.sw i{display:block;height:22px}.sw figcaption{padding:3px 2px;line-height:1.2}
.swl{font-size:13px;margin:10px 0 0;color:var(--fg)}`;
  host.append(st);
  const row = (title: string, items: [string, string][]) => {
    const h = document.createElement('p');
    h.className = 'swl';
    h.textContent = title;
    const box = document.createElement('div');
    box.className = 'sw';
    for (const [label, c] of items) {
      const f = document.createElement('figure');
      f.innerHTML = `<i style="background:${c}"></i><i style="background:${toonColor(c)};border-top:2px solid #0e1019"></i><figcaption>${label}</figcaption>`;
      box.append(f);
    }
    host.append(h, box);
  };
  row('갈래 색 15 (위 지금 · 아래 셀)', ATTACK_CATEGORIES.filter((c) => c !== 'wall').map((c) => [CATEGORY_LABEL[c], CATEGORY_COLOR[c]]));
  row('무기 고유 색 11 (얻은 차례대로)', WEAPON_PALETTE.map((c, i) => [`${i + 1}`, c]));
}

const ALL = ['arm_rocket', 'arm_mortar', 'arm_satellite', 'arm_f_swamp', 'arm_s_trumpet', 'arm_c_bikers'];

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 보나',
    list: [
      '무기 · 적 · 판은 c9 셀 렌더 그대로 (무대 비교의 "전부"). 바꾼 건 공격 연출과 범위 표시뿐. 왼쪽 지금, 오른쪽 셀. 같은 씨앗 · 같은 적.',
      '셀 결: 평평한 2~3톤 (거의 흰 밝은 칸 · 그 무기 색 · 그늘) + 닫힌 남색 외곽선 (#0e1019, 무기 그림과 같은 색). 빛 번짐 · 더해 밝히기 없이 보통 겹치기, 사라질 때는 스르르 대신 계단으로 툭툭.',
      '폭발: 겹친 원 송이가 튀어 커지고 (밝은 심 → 그 색 → 그늘) 연기 덩이 3~6개로 흩어진다. 연쇄는 작고 짧게, 탭 · 큰 것은 크게 + 굵은 충격 띠 하나.',
      '범위 표시: 바닥에 칠한 표시 — 옅은 평평한 칠 (0.10~0.18) · 남색 바깥 + 그 색 안쪽 두 톤 테 · 굵은 토막이나 갈매기, 깜박임은 두 칸 계단. 적을 가리지 않게 칠은 옅게.',
      '색은 셀 색으로 가라앉힌다 (12-03 유저: "너무 쨍한 느낌은 좀 촌스러운 맛"): 같은 색조에 채도 0.6 배 · 따뜻한 물감 쪽. 탄 · 폭발 · 범위 표시 · 받침 고리 · 무기 칩 · 무기 그림 모두. 무기끼리 색은 그대로 갈린다.',
      '피해 숫자 · 적 색은 그대로 (읽기 · 색맹 대응). 카드를 누르면 처음부터.',
    ],
    scenes: [],
  },
  {
    id: 'palette',
    title: '셀 색 (덜 쨍하게)',
    lead: '같은 색조에 채도 0.6 배 · 밝기 조금 낮춤 · 따뜻한 물감 쪽 10% (palette.ts toonColor). 무기끼리 색은 그대로 갈리고, 적 색은 그대로 (색맹 대응).',
    render: swatches,
    scenes: [],
  },
  {
    id: 'icons',
    title: '받침 · 무기 칩',
    lead: '아래 받침 줄의 레벨 고리와 오른쪽 위 무기 칩. 지금: 빛나는 고리. 셀: 어두운 원판 위 칠한 띠 (남색 테 · 셀 색), 그림 (Blender 렌더가 아닌 무기) 도 셀 색.',
    scenes: pair({ weapons: ['arm_shotgun', 'arm_tesla', 'arm_f_swamp', 'arm_s_trumpet', 'arm_sw_mosquito', 'arm_sl_crystal', 'arm_th_melon'], levels: { arm_shotgun: 2, arm_tesla: 3, arm_f_swamp: 4, arm_s_trumpet: 5, arm_sw_mosquito: 1, arm_sl_crystal: 3, arm_th_melon: 4 }, seconds: 10 }, '받침 줄 · 무기 칩', '받침마다 빛나는 갈래 색 고리 · 칩도 쨍한 고리.', '어두운 원판 위 칠한 고리 (칸 = 레벨), 칩은 어두운 원판 · 셀 색 쿨다운 띠.'),
  },
  {
    id: 'range',
    title: '사거리 · 범위 표시',
    lead: '무기를 누르면 나오는 사거리 원 (산탄총), 벼락 예고점 (뇌운).',
    scenes: [
      ...pair({ weapons: ['arm_shotgun', 'arm_minigun'], select: 'arm_shotgun' }, '사거리 원', '하늘색 1.5px 점선 원과 아주 옅은 칠.', '바닥에 칠한 원: 옅은 칠 · 두 톤 테 · 도는 굵은 토막 · 안쪽을 가리키는 갈매기 여덟.'),
      ...pair({ weapons: ['arm_a_thundercloud'], seconds: 8 }, '벼락 예고점', '맡은 적 둘레 가는 고리가 조여 들고 하늘에서 가는 선.', '고리는 두 톤 굵은 테, 가시는 테 낀 획, 떨어지는 선도 테 낀 지그재그.'),
    ],
  },
  ...CATS.map((c): Section => ({ id: c.id, title: c.title, scenes: pair(c.base, `${c.title}: ${c.base.weapons.map(N).join(' · ')}`, c.now, c.toon) })),
  {
    id: 'all',
    title: '한꺼번에',
    lead: '갈래 여섯 · 적 24마리. 판이 너무 덮이는지, 적이 보이는지.',
    scenes: pair({ weapons: ALL, keep: 24, seconds: 16, wide: false }, '여섯 갈래 한 판', '로켓 · 박격포 · 위성 · 독늪 · 트럼펫 · 폭주족.', '같은 판을 셀 결로.'),
  },
];

const page: Page = {
  name: '셀 연출',
  title: '공격 연출 · 범위 표시를 셀 그림체에 맞추기',
  lead: '무기 · 적 · 판은 이미 셀 렌더인데 공격 연출은 예전 빛 번짐 결이라 다른 게임처럼 보였다. 공통 그리기를 셀 결로 바꿔 갈래 15개 + 사거리를 나란히 돌린다.',
  sections,
};

mount(page);
