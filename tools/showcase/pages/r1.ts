import './_combo';
import { mount, type Page } from '../runtime';
import { sections as ex } from './r1-explain';
import { sections as lv } from './r1-lvfix';
import { sections as rf } from './r1-rulefix';

/**
 * 개선 1라운드 묶음 (12-01 유저: "기본 무기 쪽이랑 합성 쪽 퀄리티 계속 개선. 돌리면서 디벨롭 쭉").
 * 무기 누르면 설명 (explain) · 레벨 업 카드가 적힌 대로 (lvfix) · 합성 규칙 넷 (rulefix). 왼쪽 전 (olds) · 오른쪽 지금. 기록 docs/design/devlog.md
 */
const pre = (k: string) => (s: (typeof ex)[number]) => ({ ...s, id: `${k}-${s.id}` });
const page: Page = {
  name: '개선 1라운드',
  title: '개선 1라운드: 누르면 설명 · 레벨 업 카드 · 합성 규칙',
  lead: '왼쪽 전, 오른쪽 지금. ① 무기를 누르면 어떻게 싸우나 한 줄 (합친 무기는 안에 든 무기마다) ② 레벨 업 카드가 적힌 대로 먹게 (빠른 총 · 도탄총 · 광선 관통 · 헛카드 · 떼 · 쿨 긴 무기) ③ 합성 규칙 넷 (음파 · 장판 재료, 버프 주문은 재료 쪽, 주문 재료는 제 쿨다운).',
  notes: ['어색한 카드는 제목으로 알려 주면 고친다.'],
  sections: [...ex.map(pre('ex')), ...lv.map(pre('lv')), ...rf.map(pre('rf'))],
};
mount(page);
