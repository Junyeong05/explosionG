import { mount, type Page, type Scene } from '../runtime';

/**
 * 움직임 다듬기 (12-07 유저: "부메랑이 날아갔다 돌아올 때 휙 돌아서 오고 속도가 바뀌는 게 이상하다,
 * 무기 컨셉이랑 안 맞는 이상한 움직임 더 있는지 체크해 봐" · "천사는 뭔 기술인지 모르겠다").
 * 부메랑 (회전체 공통): 꼬리표 sawback, 수치 src/data/fx-lines.ts SAW_BACK. 천사: angel (fix-spirit.ts ANGEL_ARROW).
 * 연사총 몰아 쏘기: gunspurt (fix-gun.ts GUN_RATE.spurt). 그림 판 화살 · 로켓 제 모양: arrowfx (chaosDraw.bullet). 전/지금.
 */
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 12, hpMul: 6, seconds: 20, colors: true, art: true };
const one = (id: string, lv: number): Omit<Scene, 'title' | 'desc'> => ({ ...look, weapons: [id], levels: { [id]: lv } });
const pair = (b: Omit<Scene, 'title' | 'desc'>, old: string[], name: string, before: string, now: string): Scene[] => [
  { ...b, olds: old, title: `${name} · 전`, tag: '전', desc: before },
  { ...b, title: `${name} · 지금`, tag: '지금', desc: now },
];
const sections: Page['sections'] = [
  {
    id: 'boomerang',
    title: '부메랑: 빠르기 그대로 큰 호로 돌아온다',
    scenes: [
      ...pair(one('arm_sp_boomerang', 3), ['sawback'], '부메랑 Lv3', '끝 0.5초에 휙 돌아서고, 남은 시간에 닿으려 빨라진다 (최대 2.4배).', '끝 1초 전부터 같은 빠르기로 호를 그리며 돌아와 손에 닿는다.'),
      ...pair(one('arm_sp_disc', 3), ['sawback'], '원반 Lv3', '같은 코드: 휙 돌고 빨라짐.', '부드럽게 돌아온다.'),
    ],
  },
  {
    id: 'spin',
    title: '회전체: 모두 부메랑이던 것 → 무기마다 움직임',
    scenes: [
      ...pair(one('arm_sp_soccer', 3), ['sawmode'], '철퇴구 Lv3', '공이 유도탄처럼 휘어 적을 쫓다 받침으로 돌아온다.', '곧게 날아 맞은 적에서 다음 적 쪽으로 튕긴다 (벽도), 튈 때마다 조금 느려진다.'),
      ...pair(one('arm_sp_saturn', 3), ['sawmode'], '궤도 고리 Lv3', '쫓다 돌아온다. 크기도 다른 날과 같은 24px.', '무리 가운데로 가서 크게 돈다 (반지름이 숨 쉬듯), 36px.'),
      ...pair(one('arm_saw', 3), ['sawmode'], '회전톱 Lv3', '끝 1초에 받침으로 돌아온다.', '튕겨 다니며 쫓다 끝에 가던 쪽으로 옅어진다.'),
      ...pair(one('arm_sp_star', 3), ['sawmode'], '대형 표창 Lv3', '"대형" 인데 24px, 돌아온다.', '34px · 맞는 범위도 크게, 안 돌아온다.'),
    ],
  },
  {
    id: 'toss',
    title: '투척: 수류탄 · 병 · 통은 한 번 크게 터진다',
    scenes: [
      ...pair(one('arm_th_barrel', 3), ['tossblast'], '기름통 Lv3', '"크게 터져 불바다" 인데 24px 작은 펑 네 번, 터지고도 튀어 다음 적으로.', '떨어진 자리에서 64px 한 번 크게 + 2초 불 장판.'),
      ...pair(one('arm_th_moai', 3), ['tossblast'], '석상 투척 Lv3', '석상이 통통 튄다.', '한 번 쿵, 70px.'),
      ...pair(one('arm_th_melon', 3), ['tossblast'], '파쇄 수류탄 Lv3', '터진 뒤에도 튀어 간다.', '한 번 퍽.'),
      ...pair(one('arm_th_curling', 3), ['tossblast'], '쇳덩이 Lv3 (그대로)', '미끄러지며 튕기는 건 맞는 모양이라 그대로.', '같음.'),
    ],
  },
  {
    id: 'sky',
    title: '하늘: 낙하산 · 풍선은 천천히, 편대는 V 자 급강하, 폭격기는 비행기가',
    scenes: [
      ...pair(one('arm_a_para', 3), ['skyfall'], '낙하산 폭탄 Lv3', '바위처럼 가속해 꽂힌다.', '같은 빠르기로 흔들리며 내려온다.'),
      ...pair(one('arm_a_balloons', 3), ['skyfall'], '부유 기뢰 Lv3', '풍선이 떨어진다.', '느리게 바람 따라 흘러 내려온다.'),
      ...pair(one('arm_a_ducks', 3), ['skyfall'], '급강하 편대 Lv3', '위에서 비처럼 똑바로.', '한쪽에서 V 자로 들어와 저마다 급강하.'),
      ...pair(one('arm_a_bomber', 3), ['skyfall'], '폭격기 Lv3', '비행기 없이 폭탄만.', '폭격기가 가로지르며 그 아래로 차례로 떨군다.'),
      ...pair(one('arm_volcano', 3), ['skyfall'], '화산 Lv3', '방어선에서 박격포처럼 던진다.', '표적 발밑 땅에서 솟구친다.'),
    ],
  },
  {
    id: 'ground',
    title: '떼 · 소환수 · 돌격 · 구르기',
    scenes: [
      ...pair(one('arm_sw_ants', 3), ['crawl'], '개미 떼 Lv3', '"기어가 문다" 인데 파리처럼 빙빙 돈다.', '바닥에 흩어진 채 가는 쪽으로 머리, 적 위에서는 제자리에서 떤다.'),
      ...pair(one('arm_sw_snakes', 3), ['crawl'], '뱀 떼 Lv3', '공중에서 원을 그린다.', '바닥에 흩어져 기어간다.'),
      ...pair(one('arm_bear', 3), ['unitend'], '곰 Lv3', '마지막 한 대 뒤 뿅 사라진다.', '돌아서 아래로 물러나며 옅어진다.'),
      ...pair(one('arm_su_turtle', 3), ['unitend'], '폭뢰 거북 Lv3', '못 닿고 시간이 다 되면 안 터지고 사라진다.', '시간이 다 되면 그 자리에서 터진다.'),
      ...pair(one('arm_c_tram', 3), ['train'], '전동차 Lv3', '세 칸이 서로 다른 높이로 따로 가고 적 쪽으로 꺾는다.', '세 칸이 한 줄로 붙어 곧게 가로지른다.'),
      ...pair(one('arm_bowling', 3), ['roll'], '철구 Lv3', '그림체 판에서 세운 채 미끄러져 올라간다.', '구른 거리만큼 돈다.'),
    ],
  },
  {
    id: 'angel',
    title: '천사: 카드대로 빛 화살',
    scenes: [
      ...pair(one('arm_sl_angel', 3), ['angel'], '천사 Lv3', '카드는 "빛 화살" 인데 표적 세로줄에 화면 위부터 빛 띠가 0.35초 뜬다. 천사와 안 이어진다.', '천사가 큰 빛 화살 한 발을 쏴 셋을 꿰뚫는다.'),
    ],
  },
  {
    id: 'spirit',
    title: '정령: 쏘는 게 정령에서 나간다',
    scenes: [
      ...pair(one('arm_sl_frost', 3), ['spirit2'], '서리 정령 Lv3', '카드는 "얼음 창" 인데 표적 자리에 냉기 원만 터진다.', '얼음 창이 위에서 떨어져 꽂히고 둘레를 얼린다.'),
      ...pair(one('arm_sl_alien', 3), ['spirit2'], '외계인 Lv3', '적이 그냥 뒤로 밀린다. 누가 끄는지 안 보인다.', '외계인에서 초록 견인 광선이 이어져 끌어 올린다.'),
      ...pair(one('arm_sl_crystal', 3), ['spirit2'], '수정 정령 Lv3', '적이 말없이 멈춘다.', '수정 줄이 닿고, 갇힌 적마다 수정 고리가 돈다.'),
      ...pair(one('arm_sl_genie', 3), ['spirit2'], '지니 Lv3', '소용돌이가 혼자 생긴다.', '지니에서 소용돌이 자리로 바람 줄이 이어진다.'),
      ...pair(one('arm_sl_eye', 3), ['spirit2'], '감시의 눈 Lv3', '카드는 "단단한 적" 인데 맨 앞 적을 노린다.', '체력 많은 적을 노려 꿰뚫는다.'),
    ],
  },
  {
    id: 'spurt',
    title: '연사총: 0.5초마다 한 덩이 → 1초마다 세 발 몰아 쏘기',
    scenes: [
      ...pair(one('arm_flamer', 3), ['gunspurt'], '화염방사기 Lv3', '0.5초마다 불 한 덩이 (줄기가 안 됨).', '1초마다 불 세 덩이를 몰아 뿜는다. 초당 탄 수 · 딜은 같다.'),
      ...pair(one('arm_minigun', 3), ['gunspurt'], '미니건 Lv3', '0.5초마다 한 발씩, 메트로놈처럼.', '1초마다 세 발 연사.'),
    ],
  },
  {
    id: 'arrow',
    title: '그림 판에서 화살 · 로켓은 제 모양',
    scenes: [
      ...pair(one('arm_archer', 3), ['arrowfx'], '궁수 Lv3', '그림체 공통 탄 하나로 그려져 화살로 안 보였다.', '화살이 화살 모양으로 날아간다.'),
      ...pair(one('arm_rocket', 3), ['arrowfx'], '로켓 런처 Lv3', '공통 탄으로 그려졌다.', '로켓 모양 그대로.'),
    ],
  },
];
const page: Page = {
  name: '움직임 다듬기',
  title: '무기 움직임: 컨셉과 안 맞는 것 고치기',
  lead: '날아갔다 돌아오는 것 · 쏘는 것 · 떠 있는 것이 이름대로 보이게. 카드마다 전 / 지금.',
  sections,
};
mount(page);
