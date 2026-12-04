import { ARMS } from '../../../src/data/chaos';
import { mount, type Page, type Scene, type Section } from '../runtime';

/**
 * 개선 2라운드 audit: 기본 무기 전수 점검 + 1라운드에서 남은 것 (docs/design/weapon-audit-r2.md, src/data/fix-audit.ts).
 * 같은 장면을 전 (olds: ['audit']) · 지금으로 나란히. 눈으로 보이는 것: 피해 숫자 색 (어느 무기 피해인가) · 광선 · 분광 광선.
 */
const N = (id: string) => ARMS[id]?.name ?? id;
const OLD = ['audit'];

const pair = (base: Omit<Scene, 'title' | 'desc'>, title: string, descOld: string, descNow: string, extra?: [string[], string[]]): Scene[] => [
  { ...base, title: `${title} · 전`, tag: '전', desc: descOld, olds: OLD, colors: true, extra: extra?.[0] },
  { ...base, title: `${title} · 지금`, tag: '지금', desc: descNow, colors: true, extra: extra?.[1] },
];

export const sections: Section[] = [
  {
    id: 'rule',
    title: '바뀐 것',
    list: [
      '피해에 무기 이름: 지뢰 손 · 폭탄 탭 · 매혹 (우리 편 된 적이 친 피해) · 불 (번진 불까지) 피해가 어느 무기에도 안 잡혔다. 무기 34종이 피해의 2~100% 를 이름 없이 냈다 → 0종. 판 끝 무기별 피해 · 피해 숫자 색 · 몫 상한 · 카드 어림이 이제 이 피해를 본다',
      '줄기 광선 피해 박자: 0.1초라 적혀 있지만 7프레임 (0.117초) 마다 → 0.1초마다. 불 없는 줄기 광선 9종 피해 가운데 ×1.11~1.13. 광선은 고친 뒤에도 공격 갈래 중 둘째로 약하다',
      '분광 광선: 쿨 2초라 충전 광선 (한 방) 인데 피해는 줄기 때 값이라 한 방이 레일건의 ¼ → 충전 광선 형제와 같은 초당 세기 (피해 2.5 → 5). Lv1 피해 ×2.0, 광선 가운데의 0.32 → 0.63배',
      '레벨 업 카드: 얼림 · 밀어내기 · 퍼짐 · 속도 · 유도 · (거품 · 끌어모으기의) 붙잡는 시간은 피해가 아니라 값 0 → "죽은 카드" 로 걸러져 그 무기가 그 레벨에서 멈췄다. 이제 거르지 않고, 칩은 "화력 +0%" 대신 그 말 그대로 ("얼림 +0.5초")',
      '투척 "튕김 +1" (19종 두 단계, 잰 값 +7~20%) · 총알 "관통 +1" (0 → 1 이면 +49~93%) 은 값을 어림한다 (전: 0 이라 걸러졌다)',
      '도탄총 설명 "탄이 벽에 세 번 튕긴다" → "탄이 적 · 벽에 세 번 튕긴다" (1라운드부터 적에게도 튕긴다)',
    ],
    scenes: [],
  },
  {
    id: 'name',
    title: '피해에 무기 이름',
    lead: '피해 숫자는 그 피해를 낸 무기 색이다. 전에는 지뢰 · 폭탄 탭 · 불 · 매혹 피해가 이름이 없어 흰 숫자 (판 끝 표에도 0).',
    scenes: [
      ...pair({ weapons: ['arm_mine', 'arm_bomb'], level: 3, taps: true, keep: 14 }, `${N('arm_mine')} · ${N('arm_bomb')}`, '지뢰 · 탭 폭발 숫자가 흰색. 판 끝 표에 둘 다 0.', '지뢰는 지뢰 손 색, 탭 폭발은 폭탄 탭 색.', [['18초 여섯 판: 지뢰 손 0 · 폭탄 탭 0'], ['지뢰 손 5,493 · 폭탄 탭 7,181 (Lv3)']]),
      ...pair({ weapons: ['arm_flamer', 'arm_th_molotov'], level: 3, keep: 16 }, `${N('arm_flamer')} · ${N('arm_th_molotov')}`, '불이 번지며 치는 피해는 흰색.', '번진 불도 붙인 무기 색.', [['화염방사기 피해의 17%, 화염병 18% 이름 없음'], ['이름 없는 피해 0%']]),
      ...pair({ weapons: ['arm_m_charm', 'arm_cannon'], level: 3, keep: 16 }, `${N('arm_m_charm')} · ${N('arm_cannon')}`, '우리 편이 된 적이 부딪쳐 치는 피해가 흰색 (매혹 피해 0).', '매혹 색으로 친다.', [['매혹 Lv3 피해 0'], ['매혹 Lv3 5,092']]),
    ],
  },
  {
    id: 'ray',
    title: '광선',
    lead: '줄기 광선은 0.1초마다 지진다 (전: 0.117초). 분광 광선은 충전 광선 형제만큼.',
    scenes: [
      ...pair({ weapons: ['arm_laser', 'arm_r_flashlight'], level: 3, keep: 16 }, `${N('arm_laser')} · ${N('arm_r_flashlight')} Lv3`, '초당 8.6번 지진다.', '초당 10번.', [['18초 여섯 판 6,077 · 7,206'], ['6,747 · 8,393']]),
      ...pair({ weapons: ['arm_r_rainbow'], level: 1, keep: 16 }, `${N('arm_r_rainbow')} Lv1`, '충전해 쏘는 한 방이 레일건의 ¼.', '한 방이 두 배 (충전 광선 형제와 같은 초당 세기).', [['18초 여섯 판 1,166'], ['2,301 (레일건 3,024 · 죽음의 광선 2,622)']]),
      ...pair({ weapons: ['arm_r_rainbow'], level: 5, keep: 16 }, `${N('arm_r_rainbow')} Lv5`, '피해 +82% · 굵기 +2 · 연사 +20%.', '같은 레벨 업에 한 방이 두 배.', [['18초 여섯 판 2,705'], ['5,168 (레일건 6,620)']]),
    ],
  },
];

const page: Page = {
  name: '무기 전수 점검',
  title: '기본 무기 전수 점검: 피해 이름 · 광선 · 카드',
  lead: '왼쪽 전, 오른쪽 지금 (같은 장면 · 같은 난수). 무기 342 를 혼자 Lv1 · 3 · 5, 씨앗 여섯으로 돌려 찾은 것.',
  notes: ['수치 src/data/fix-audit.ts, 점검 표 docs/design/weapon-audit-r2.md. 고치기 전은 꼬리표 audit (봇 OLDS=audit).'],
  sections,
};

// 묶음 페이지(r2.ts)에서 불러올 땐 따로 띄우지 않는다
if (!(globalThis as { __combo?: boolean }).__combo) mount(page);
