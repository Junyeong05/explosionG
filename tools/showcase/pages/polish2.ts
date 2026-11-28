import './_combo';
import { mount, type Page } from '../runtime';
import { sections as sky } from './polish2-sky';
import { sections as units } from './polish2-units';
import { sections as area } from './polish2-area';
import { sections as lines } from './polish2-lines';

/**
 * 무기 다듬기 2차 묶음 (11-28 유저 "이런 식으로 기본 무기들 기본 퀄리티 향상을 해 놓자").
 * 점검 docs/design/weapon-polish-audit.md 19행 중 상위를 발사 모양마다 한 규칙으로. 왼쪽 전(fxOld) · 오른쪽 지금.
 */
const pre = (k: string) => (s: (typeof sky)[number]) => ({ ...s, id: `${k}-${s.id}` });
const page: Page = {
  name: '무기 다듬기 2차',
  title: '무기 다듬기 2차: 하늘 · 유닛 · 범위 · 줄과 날',
  lead: '왼쪽 전, 오른쪽 지금. 같은 씨앗 · 같은 적이고 바뀐 규칙만 다르다. 모두 무기 하나하나가 아니라 발사 모양마다 한 규칙 (모양 평균 세기 ±15% 안).',
  notes: ['어색한 카드는 제목으로 알려 주면 그 모양 규칙을 고친다 (같은 모양 무기 전부에 같이).'],
  sections: [...sky.map(pre('sky')), ...units.map(pre('units')), ...area.map(pre('area')), ...lines.map(pre('lines'))],
};
mount(page);
