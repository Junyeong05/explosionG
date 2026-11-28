import './_combo';
import { mount, type Page } from '../runtime';
import { sections as v } from './feel-v';
import { sections as f } from './feel-f';
import { sections as g } from './feel-g';

/**
 * 체감 묶음 (11-28 유저 "합성을 해. 근데 내가 얼마나 세졌나 이게 데미지도 있지만 시각적으로도 확확 느껴져야 하는데 덜하다. 내부 회의 돌려 보고 정리해서 진행").
 * 회의 docs/design/feel-meeting.md → V 보이게 · F 합성 순간 · G 성장. 왼쪽 전(fxOld: 오늘 회의 전) · 오른쪽 지금.
 */
const pre = (k: string) => (s: (typeof v)[number]) => ({ ...s, id: `${k}-${s.id}` });
const page: Page = {
  name: '세진 게 보이게',
  title: '세진 게 숫자 · 눈으로: 보이게 · 합성 순간 · 성장',
  lead: '왼쪽 전(오늘 회의 전), 오른쪽 지금. 보이게(레벨 = 크기 · 받침 레벨 고리 · 숫자 크기 · 레벨 업 바로 쏨 · 네온 잔재) · 합성 순간(시연 · 변신 장면 · 조용한 창 · 글 한 줄) · 성장(몫 상한 + 넘침 · 따라잡기 · 등급 평평 · 죽은 카드 · 카드 화력 %).',
  notes: ['어색한 카드는 제목으로 알려 주면 그 규칙을 고친다.'],
  sections: [...v.map(pre('v')), ...f.map(pre('f')), ...g.map(pre('g'))],
};
mount(page);
