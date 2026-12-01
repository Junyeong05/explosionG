import { ARMS } from '../../../src/data/chaos';
import type { UnitLook } from '../../../src/render/unitLook';
import { mount, type Page, type Scene, type Section } from '../runtime';
import { themeSet, type ArtMode } from './themes-art';
import { THEME_ART } from './themes-data';

/**
 * 무기 느낌 다듬기 (12-01 유저: "봤는데 왜 이렇게 짜치지? 병사들은 지금처럼 아이콘이나 정말 간단한 도형 모양에 무기 있으면 그거 쥐어 주는 정도로.
 * 움직일 때 통통 튀는 것도 좀 그렇다. 지금 테마랑 안 맞는 느낌이라서 그런가. 전반적으로 느낌 좀 다듬어서 정리해 봐").
 * 정리한 규칙: 판 위를 움직이는 것 = 위에서 본 간단한 도형 + 쥔 무기, 튀지 않게. 테마 그림은 서 있는 받침에만.
 */
const byName = new Map(THEME_ART.map((a) => [a.name, a.id]));
function ids(list: string[]): string[] {
  return list.map((x) => {
    const id = ARMS[x] ? x : byName.get(x);
    if (!id || !ARMS[id]) throw new Error(`무기 없음: ${x}`);
    return id;
  });
}
const names = (list: string[]) => list.map((id) => ARMS[id].name).join(' · ');

const NEW: UnitLook = { shape: true, smooth: true };
const SMOOTH: UnitLook = { shape: false, smooth: true };
/** 받침에만 테마 그림 (×1.5) */
const mounts = (mode: ArtMode) => themeSet(1.5, mode, 1.2, false);

const MIX = ids(['arm_soldier', 'arm_robot', 'arm_su_fox', 'arm_bear', 'arm_su_turtle', 'arm_c_ambulance', 'arm_c_bikers', 'arm_knight', '돌격소총', '회전톱', '앰프', '드론 편대']);
const SUMMON = ids(['arm_soldier', 'arm_granny', 'arm_robot', 'arm_su_kangaroo', 'arm_su_gorilla', 'arm_dog', 'arm_su_wolf', 'arm_su_fox', 'arm_bear', 'arm_su_turtle']);
const CHARGE = ids(['arm_c_ambulance', 'arm_c_bikers', 'arm_c_bumper', 'arm_c_tractor', 'arm_knight', 'arm_rhino', 'arm_cows', 'arm_su_tiger', 'arm_c_mammoth']);

const sc = (list: string[], title: string, tag: string, desc: string, extra: Partial<Scene> = {}): Scene => ({
  // 실제 게임처럼 무기 고유 색 켬 (App.ts srcColors)
  title, tag, weapons: list, keep: 18, seconds: 22, desc, colors: true, ...extra,
});

const sections: Section[] = [
  {
    id: 'rule',
    title: '정리한 규칙',
    list: [
      '판 위를 움직이는 것(소환수 · 돌격)은 그림 대신 위에서 내려다본 간단한 도형. 몸은 무기 색, 테두리는 같은 색 어둡게, 바닥 그림자 하나. 적(네모)과 같은 납작한 결.',
      '무기가 있으면 쥐여 준다: 자폭 계열은 폭탄(심지 불꽃), 고릴라 · 골렘 · 로봇은 주먹, 게는 집게, 불여우는 여우불, 기사 · 뿔 기병은 창, 들소 · 코뿔소 · 매머드는 뿔. 쥔 것은 모두 같은 어두운 쇠색.',
      '몸 모양은 아홉 가지만: 사람 · 짐승 · 큰 짐승 · 기계 · 새 · 벌레 · 게 · 등딱지 · 차(+ 바이크 · 탄 것). 무엇인지는 모양과 쥔 것으로, 어느 무기인지는 색으로.',
      '통통 튀기를 뺐다: 걸을 때 위로 3px 튀던 것, 서 있을 때 들썩임, 좌우로 5px 흔들리던 걸음(그림만, 맞는 자리는 그대로), 돌격 발 구르기 · 달리며 들썩임, 정령이 좌우로 뒤집히던 것. 돌진할 때 늘어나기 · 들이받기 · 자폭 부풂은 남김(움직임의 뜻이 있는 것).',
      '테마 그림(갈래별 테마 45)은 서 있는 받침에만. 그림체가 제각각이라 두 가지로 묶어 본다: 투톤(두 색으로 눌러 한 판처럼) · 원래 색 + 밝은 테두리.',
    ],
    scenes: [],
  },
  {
    id: 'all',
    title: '한 판: 지금 · 다듬은 안',
    lead: '소환수 다섯 · 돌격 셋 · 총 · 회전톱 · 앰프 · 드론. 같은 씨앗이라 적과 폭발은 같다.',
    scenes: [
      sc(MIX, '지금', '지금 게임', names(MIX)),
      sc(MIX, '다듬은 안 · 받침 투톤', '도형 + 안 튐', '판 위는 도형 + 쥔 무기, 받침은 테마 그림을 두 색으로.', { units: NEW, theme: mounts('duo') }),
      sc(MIX, '다듬은 안 · 받침 원래 색', '도형 + 안 튐', '판 위는 도형 + 쥔 무기, 받침은 테마 그림 원래 색 + 밝은 테두리.', { units: NEW, theme: mounts('light') }),
    ],
  },
  {
    id: 'summon',
    title: '병사 (소환수)',
    lead: '자폭 병사 · 폭파 공병 · 로봇 · 골렘 · 고릴라 · 군견 · 늑대 · 불여우 · 곰 · 거북. 받침은 셋 다 지금 아이콘 (움직임만 비교).',
    scenes: [
      sc(SUMMON, '지금', '아이콘 + 통통', '걸을 때 위로 튀고 좌우로 흔들린다.'),
      sc(SUMMON, '움직임만 다듬음', '아이콘 + 안 튐', '그림은 지금 아이콘, 튀기 · 흔들기만 뺌.', { units: SMOOTH }),
      sc(SUMMON, '도형 + 쥔 무기', '다듬은 안', '사람은 어깨 + 머리, 짐승은 긴 몸 + 머리 + 귀, 기계는 네모 + 눈. 폭탄 · 주먹 · 여우불을 쥔다.', { units: NEW }),
    ],
  },
  {
    id: 'charge',
    title: '돌격',
    lead: '돌격 차량 · 폭주족 · 장갑차 · 트랙터 · 기사단 · 코뿔소 · 들소 · 호랑이 · 매머드.',
    scenes: [
      sc(CHARGE, '지금', '쐐기 + 발 구르기', '출발 전 발을 구르고 달리며 들썩인다.'),
      sc(CHARGE, '도형 + 안 튐', '다듬은 안', '차는 위에서 본 차체 + 바퀴 + 앞유리, 짐승은 긴 몸 + 뿔, 기사는 말 위 사람 + 창. 달리며 앞으로 늘어나기만.', { units: NEW }),
    ],
  },
  {
    id: 'mounts',
    title: '받침 그림',
    lead: '판 위는 다듬은 안(도형 + 안 튐)으로 두고 받침만 바꿔서. ×1.5 (28px).',
    scenes: [
      sc(MIX, '지금 아이콘', '갈래 도형', '지금 게임의 갈래별 도형 그림.', { units: NEW }),
      sc(MIX, '투톤', '두 색', '테마 그림의 밝기를 어두운 회청 → 밝은 미색 두 색으로. 그림체는 달라도 색이 같아 한 판처럼.', { units: NEW, theme: mounts('duo') }),
      sc(MIX, '원래 색 + 밝은 테두리', '스티커', '그린 색 그대로, 둘레에 밝은 선.', { units: NEW, theme: mounts('light') }),
      sc(MIX, '원래 색', '그대로', '그린 색 그대로, 테두리 없음.', { units: NEW, theme: mounts('color') }),
    ],
  },
];

const page: Page = {
  name: '무기 느낌 다듬기',
  title: '무기 느낌 다듬기 — 판 위는 도형, 받침은 테마',
  lead: '병사 · 돌격은 간단한 도형에 무기를 쥐여 주고 통통 튀지 않게. 테마 그림은 서 있는 받침에만. 카드마다 진짜 게임이 돈다 (누르면 처음부터).',
  sections,
};

mount(page);
