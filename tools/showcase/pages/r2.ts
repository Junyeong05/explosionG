import './_combo';
import { mount, type Page } from '../runtime';
import { sections as id } from './r2-ident';
import { sections as fv } from './r2-fusevis';
import { sections as au } from './r2-audit';

/**
 * 개선 2라운드 묶음 (12-01 유저: "기본 무기 쪽이랑 합성 쪽 퀄리티 계속 개선").
 * 어느 무기 공격인지 그림으로 (ident) · 합성 반응은 몸이 닿은 자리에서 (fusevis) · 무기 전수 점검 + 카드 값 (audit). 왼쪽 전 (olds) · 오른쪽 지금. 기록 docs/design/devlog.md
 */
const pre = (k: string) => (s: (typeof id)[number]) => ({ ...s, id: `${k}-${s.id}` });
const page: Page = {
  name: '개선 2라운드',
  title: '개선 2라운드: 공격 구분 · 합성 반응 · 전수 점검',
  lead: '왼쪽 전, 오른쪽 지금. ① 어느 무기 공격인지 판 위 그림으로 (터짐 색 · 받침 반동 · 하늘 공격 출처 선) ② 합성 반응이 새로 서지 않고 몸이 닿은 자리에서 터진다 (테슬라 + 산탄총: 포탑 대신 산탄) ③ 무기 342 전수 점검 · 피해에 무기 이름 · 얼림 · 밀어내기 카드가 걸러지지 않게.',
  notes: ['어색한 카드는 제목으로 알려 주면 고친다.'],
  sections: [...id.map(pre('id')), ...fv.map(pre('fv')), ...au.map(pre('au'))],
};
mount(page);
