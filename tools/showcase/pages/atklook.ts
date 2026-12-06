import { mount, type Page, type Scene } from '../runtime';

/**
 * 공격 모양 ≠ 무기 그림 (12-07, 유저: "해일은 하나만 딱 나가는 게 이상, 원반은 동그란 판이 날아다녀야 하는데 아이콘이 그대로 날아간다.
 * 무기랑 아이콘은 분리"). 점검 docs/design/atk-look.md, 표 src/data/atk-look.ts, 그리기 src/render/fx/atkLook.ts. 그림만, 꼬리표 atklook.
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 16, hpMul: 6, seconds: 20, colors: true, art: true };
const old = ['atklook'];
const pair = (ids: string[], name: string, now: string, lv = 3): Scene[] => {
  const b = { ...look, weapons: ids, levels: Object.fromEntries(ids.map((i) => [i, lv])) };
  return [
    { ...b, olds: old, title: `${name} · 전`, tag: '기준', desc: '무기 그림이 그대로 날아감.' },
    { ...b, title: `${name} · 지금`, tag: '맞춤', desc: now },
  ];
};
/** 그림체로 구운 공격 조각 (12-07 2차, 꼬리표 atkart): 전 = 어제 벡터 그림, 지금 = 그 무기 그림체 키트로 구운 그림 */
const art = (ids: string[], name: string, style: string, now: string, lv = 3): Scene[] => {
  const b = { ...look, weapons: ids, levels: Object.fromEntries(ids.map((i) => [i, lv])) };
  return [
    { ...b, olds: ['atkart'], title: `${name} · 전`, tag: '벡터', desc: '게임 쪽에서 캔버스로 그린 모양 (그림체 없음).' },
    { ...b, title: `${name} · 지금`, tag: style, desc: now },
  ];
};
const page: Page = {
  name: '공격 모양',
  title: '공격도 그 무기 그림체로: 해일 · 원반 · 불고리 · 타르 … + 무기 그림과 공격 모양 나누기',
  lead: '판 위 공격을 무기 카드와 같은 그림체 키트 (Blender) 로 구웠다. 맨 위가 이번에 구운 것 (전 = 캔버스 벡터), 아래는 그림에서 하나만 잘라 쓰는 것. 피해 · 범위 · 시간은 그대로.',
  sections: [
    {
      id: 'art-wall',
      title: '그림체로 구움 ① 넓은 쓸기 벽',
      scenes: [
        ...art(['arm_tsunami'], '해일', '우키요에', '가나가와 큰 파도 물마루를 화면 폭으로 이어 붙임.'),
        ...art(['arm_c_surf'], '해일 돌격', '수묵', '먹 물결 물마루.'),
        ...art(['arm_m_flood'], '홍수', '페르시아', '세밀화 소용돌이 물결.'),
        ...art(['arm_m_avalanche'], '눈사태', '수묵', '먹 번진 눈 더미.'),
        ...art(['arm_c_dozer'], '불도저', '도면', '도면 선 흙 · 돌 더미 + 불도저 셋.'),
      ],
    },
    {
      id: 'art-body',
      title: '그림체로 구움 ② 날아가는 몸',
      scenes: [
        ...art(['arm_sp_disc'], '원반', '흑회식', '위에서 본 흑회식 원반이 돌며 튕긴다.'),
        ...art(['arm_m_frogs'], '독침 비', '태피스트리', '자수 화살비.'),
        ...art(['arm_m_hellrain'], '지옥불 비', '느와르', '검정 + 유황 주황 불덩이.'),
        ...art(['arm_sw_snakes'], '뱀 떼', '노르드 목각', '우르네스 뱀.'),
      ],
    },
    {
      id: 'art-zone',
      title: '그림체로 구움 ③ 장판 · 바닥 자국',
      scenes: [
        ...art(['arm_f_firering'], '불고리', '코덱스', '코덱스 불꽃 혀가 고리 둘레에.'),
        ...art(['arm_f_electric'], '전기장', '팝아트', '코믹 번개가 번쩍.'),
        ...art(['arm_f_holy'], '성역', '스테인드글라스', '장미창이 바닥에서 돈다.', 4),
        ...art(['arm_f_flowers'], '독 포자밭', '박물학 도판', '독꽃이 피어난다.'),
        ...art(['arm_f_tar'], '타르', '느와르', '번들거리는 검은 웅덩이.'),
        ...art(['arm_f_ice'], '빙판', '스테인드글라스', '납선 금 간 얼음판.'),
        ...art(['arm_f_snow'], '눈밭', '팔레흐', '금선 눈밭.'),
      ],
    },
    {
      id: 'wall',
      title: '넓은 쓸기: 가운데 그림 하나 → 화면 폭 전체 벽',
      scenes: [
        ...pair(['arm_tsunami'], '해일', '말려 오는 물마루가 화면 폭 전체로 밀려 올라간다.'),
        ...pair(['arm_c_surf'], '해일 돌격', '물 벽.'),
        ...pair(['arm_m_flood'], '홍수', '물 벽.'),
        ...pair(['arm_m_avalanche'], '눈사태', '눈더미 줄 + 앞서 구르는 눈덩이.'),
        ...pair(['arm_c_dozer'], '불도저', '불도저 셋이 흙더미를 밀어 올린다.'),
      ],
    },
    {
      id: 'shape',
      title: '그림이 공격하는 물체가 아닌 것 → 그 물체를 그림',
      scenes: [
        ...pair(['arm_sp_disc'], '원반', '옆에서 본 원반 + 꼬리 → 위에서 본 둥근 날 판이 돌며 튕긴다.'),
        ...pair(['arm_m_frogs'], '독침 비', '다트 셋 그린 판 → 독침 하나씩 쏟아진다.'),
        ...pair(['arm_m_hellrain'], '지옥불 비', '불 붙은 화로 → 지옥불 덩이.'),
        ...pair(['arm_sw_snakes'], '뱀 떼', '뱀 무늬 네모 판 → 기는 뱀.'),
      ],
    },
    {
      id: 'crop',
      title: '그림 한 장에 여럿 · 꼬리 · 받침 → 하나만 잘라 씀',
      scenes: [
        ...pair(['arm_sp_yoyo'], '쌍날 원반', '표창 둘 그림 × 2 개 = 넷 → 둘.'),
        ...pair(['arm_sp_donut'], '고리 칼날', '고리 둘 그림 × 2 → 둘.'),
        ...pair(['arm_th_volley'], '쌍 수류탄', '수류탄 둘 그림 × 2 → 둘.'),
        ...pair(['arm_chicken'], '폭탄 까마귀', '까마귀 셋 그림 × 3 → 셋.'),
        ...pair(['arm_m_cards'], '칼날 비', '칼날 넷 그림 → 칼날 하나씩.'),
        ...pair(['arm_stars'], '유성 파편', '별 + 옆 꼬리 → 별.'),
        ...pair(['arm_th_snowball'], '얼음 덩이', '꼬리째 돌던 것 → 눈덩이.'),
        ...pair(['arm_whale'], '중력 폭탄', '받침 고리째 떨어지던 것 → 구슬.'),
        ...pair(['arm_sw_doves'], '칼새 떼', '칼새 둘 그림 × 4 → 넷.'),
      ],
    },
    {
      id: 'turn',
      title: '가는 쪽에 맞춰 돌림 · 세움',
      scenes: [
        ...pair(['arm_m_comet'], '혜성', '옆으로 가는 그림 그대로 곧게 떨어짐 → 머리가 아래, 꼬리가 위.'),
        ...pair(['arm_a_moon'], '위성 추락', '불꼬리가 옆 → 위.'),
        ...pair(['arm_th_moai'], '석상 투척', '머리가 빙글빙글 돌며 날아감 → 세운 채 날아가 쿵.'),
      ],
    },
  ],
};
mount(page);
