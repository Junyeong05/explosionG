import { ARMS } from '../../../src/data/chaos';
import type { ThemeSet } from '../../../src/render/themeSprites';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { MIX, SET, STYLES, idsOf, passSet } from './c11-common';

/**
 * 12-05 c11 판 다듬기 (유저, styles-c11 실제 판을 보고):
 *  1. "유닛들 움직일 때 비틀비틀거리는 게 어색할 때가 있다"
 *  2. "아이콘 테두리 (색으로 구분하려고 둔 것) 가 너무 별로 · 촌스럽다"
 *  3. "하늘에서 떨어지는 닻이나 망치 같은 게 떨어져서 박혀 있는 게 살짝 있어야 뭐가 떨어졌구나 느껴진다"
 *  4. "무기는 그림체가 들어갔는데 이펙트 (공격 경로 점선 · 공격 위치 원이 조여 오는 것) 는 그렇지가 않다"
 *  5. "총알 속도가 너무 빠른 느낌이 들 때가 있다, 조잡하거나 난잡해 보이지 않게"
 * 전 = 그림체 판 (styles-c11 처음 판) 그대로, 지금 = 판 다듬기 (ThemeSet.art) + 나는 것 빠르기 (꼬리표 artpace).
 */

const BEFORE: ThemeSet = SET;
const OLDS = ['artpace'];

/** 전 · 지금 한 쌍 */
function pair(title: string, weapons: string[], before: string, after: string, o: { keep?: number; seconds?: number; after?: ThemeSet; level?: number } = {}): Scene[] {
  const base = { weapons, keep: o.keep ?? 16, seconds: o.seconds ?? 16, colors: true, toon: true, hpBars: true, mix: MIX, level: o.level };
  return [
    { ...base, title, tag: '전', desc: before, theme: BEFORE, olds: OLDS },
    { ...base, title, tag: '지금', desc: after, theme: o.after ?? passSet() },
  ];
}

const names = (ids: string[]) => ids.map((id) => ARMS[id]?.name ?? id).join(' · ');
const WALK = ['arm_su_zombie', 'arm_bear', 'arm_robot', 'arm_dog', 'arm_su_turtle', 'arm_su_tiger', 'arm_rhino', 'arm_c_bikers'].filter((id) => ARMS[id]);
const DROP = ['arm_hammer', 'arm_a_anchor', 'arm_a_para', 'arm_eagle', 'arm_su_owl'].filter((id) => ARMS[id]);
const SHOT = ['arm_revolver', 'arm_dual', 'arm_archer', 'arm_dart', 'arm_sl_angel', 'arm_sl_imp'].filter((id) => ARMS[id]);
const MOUNT = idsOf('greek');
/** 12-05 2차: 공격 자리 표시가 있는 무기 (낙하 · 포격 · 함정) 그림체 섞어서 */
const AIM = ['arm_hammer', 'arm_a_anchor', 'arm_t_rapid', 'arm_tr_tnt', 'arm_su_owl', 'arm_eagle', 'arm_mlrs', 'arm_a_para'].filter((id) => ARMS[id]);
const MIXED = STYLES.map((s) => idsOf(s.key)[0]).filter(Boolean);

const sections: Section[] = [
  {
    id: 'about',
    title: '무엇을 고쳤나',
    lead: '왼쪽 "전" 은 그림체 판 처음 그대로, 오른쪽 "지금" 은 고친 판. 같은 무기 · 같은 적. 판을 누르면 처음부터.',
    table: [
      ['짚은 것', '고친 것', '어디서'],
      ['유닛이 비틀비틀', '통통 튀기 · 좌우 흔들림을 그림에서 빼고 부드럽게 따라감. 위아래로 갈 땐 보던 쪽 그대로, 좌우로 확실히 갈 때만 0.12초에 돌아봄 (휙휙 안 뒤집힘)', '판정 위치는 그대로'],
      ['받침 색 테 촌스러움', '무기 색 테 대신 어두운 돌 받침 (윗면 · 두께 · 그늘). 레벨은 받침 위 작은 눈금 (5 면 금빛)', '무기 구분은 그림이 한다'],
      ['떨어진 게 안 느껴짐', '망치 · 닻 같은 낙하 무기는 땅에 박혀 1.6초 남았다가 가라앉음 (닿을 때 눌렸다 펴짐 · 갈라진 금 · 흙 턱). 운석은 그을린 구덩이', '새 · 비 (낙하산 · 빗발) 는 그대로 (날아오르거나 많고 터지는 것)'],
      ['이펙트가 그림체와 따로 놂', '그 무기의 조준 원 · 경로 점선 · 고리 · 장판 · 불똥 · 번개를 그림체 물감 · 선으로 (수묵은 옅은 먹 번짐, 펜은 흑백 굵은 테, 유리는 보석 색 납선, 픽셀은 네모 토막, 도면은 가는 흰 일점쇄선, 잉크 그림체는 번지는 빛 거의 뺌)', '무기 80여 곳 손대지 않고 공통 그리기 층에서'],
      ['(2차) 공격 자리 표시가 그림체와 안 맞음', '떨어질 자리 · 포격 · 함정 바닥 표시와 조여 드는 화살을 그림체마다 (붓 테 · 해칭 · 망점 · 납 테 · 번지는 빛 · 픽셀 · 도면 치수선), 색도 그림체 표시 색 하나', '조여 드는 움직임은 그대로'],
      ['(2차) 망치가 머리부터 안 떨어짐', '그림의 긴 축과 무게 쏠린 끝을 재서 무거운 쪽 (망치 머리 · 닻 갈고리) 이 아래로 곧게 떨어지고 그대로 박힘', '그림마다 자동'],
      ['총알이 너무 빠름', '떨어지는 것 1000 → 660 px/초 (망치 · 닻), 낙하산 850 → 650, 독수리 급강하 1.25배 느리게, 총알 600 → 490, 혼 550 → 470', '초당 피해는 봇으로 전과 3% 안 (몇 개는 피해 배로 되돌림)'],
    ],
    scenes: [],
  },
  {
    id: 'walk',
    title: '1. 유닛 걸음',
    lead: '걷고 달리는 소환수 · 돌격. 전: 통통 튀고 좌우로 흔들리고, 가는 쪽이 조금만 바뀌어도 휙 뒤집힘. 지금: 미끄러지듯 따라가고 돌아볼 때만 납작했다 펴짐',
    scenes: pair('걷는 것 여덟', WALK, `통통 · 흔들림 · 휙 뒤집힘. ${names(WALK)}`, '부드럽게 따라감 · 돌아볼 때만 천천히', { keep: 20 }),
  },
  {
    id: 'mount',
    title: '2. 받침',
    lead: '아래 받침 줄. 전: 무기마다 다른 색 테 (레벨 칸). 지금: 같은 돌 받침 + 위 눈금',
    scenes: pair('그리스 넷', MOUNT, '무기 색 테 (칸 = 레벨)', '돌 받침 + 레벨 눈금 (Lv3 = 셋)'),
  },
  {
    id: 'drop',
    title: '3. 떨어지는 것',
    lead: '하늘에서 떨어지는 무기. 지금은 박혀서 잠깐 남았다 가라앉고, 떨어지는 빠르기도 느려짐',
    scenes: pair('낙하 다섯', DROP, `닿으면 섬광 · 먼지만, 1000 px/초. ${names(DROP)}`, '박힘 1.6초 · 금 · 흙 턱, 660 px/초', { keep: 18 }),
  },
  {
    id: 'aim',
    title: '6. 공격 자리 표시 · 머리부터 (2차)',
    lead: '떨어질 자리 · 포격 자리 · 깔린 함정 표시를 그 무기 그림체 결로 (유화 = 번지는 금빛 띠, 펜 = 해칭 + 검은 테, 팝아트 = 망점, 도면 = 가는 흰 선 + 치수 화살). 망치 · 닻은 무거운 쪽부터 곧게 내리꽂혀 머리가 박힌다',
    scenes: pair('표시 있는 무기 여덟', AIM, `셀 표시 (같은 남색 테 · 갈매기). ${names(AIM)}`, '그림체 표시 · 머리부터 박힘', { keep: 20 }),
  },
  {
    id: 'shots',
    title: '5. 총알 빠르기',
    lead: '총알 · 화살 · 혼이 많은 판. 전 600 px/초 → 지금 490',
    scenes: pair('총알 여섯', SHOT, `총알 550~600 · 혼 550 px/초. ${names(SHOT)}`, '총알 450~490 · 혼 470 px/초'),
  },
  {
    id: 'mixed',
    title: '모두 합쳐 (16 그림체 한 판)',
    lead: '그림체마다 하나씩. 다섯 가지를 다 켠 판과 전',
    scenes: pair('16 그림체 한 판', MIXED, '그림체 판 처음 그대로', '다섯 가지 다 켬', { keep: 24, seconds: 22 }),
  },
  ...STYLES.map((s): Section => ({
    id: s.key,
    title: `4. 이펙트 결 · ${s.name}`,
    lead: `${s.look}. 같은 무기 넷의 조준 원 · 점선 · 고리 · 불똥을 그림체 결로 (판 다듬기 나머지도 켬)`,
    compact: true,
    scenes: pair(`${s.name} 넷`, idsOf(s.key), '셀 연출 (모든 그림체 같은 남색 테 · 같은 색)', `${s.name} 결 연출`),
  })),
];

const page: Page = {
  name: '그림체 판 다듬기',
  title: '그림체 판 다듬기: 걸음 · 받침 · 박힘 · 이펙트 결 · 빠르기',
  lead: '12-05 실제 판을 보고 짚은 다섯 가지를 고친 전 / 지금. 무기 그림은 c11 판 컷 그대로.',
  sections,
};

mount(page);
