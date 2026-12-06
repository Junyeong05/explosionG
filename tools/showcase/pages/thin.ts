import { mount, type Page, type Scene } from '../runtime';

/**
 * 개선 thin (12-06 유저: "투사체 · 유닛 · 소환 수 · 소환 시간 · 발사 속도 전반적으로 확 줄여 보자" →
 * "상한이 아니라 초반에 소환되는 양이 확 적게. 적게 나오던 게 합성하고 업글해서 미친 듯이 뿜어내는 건 그것대로 도파민").
 * 레벨이 낮을수록 수 · 연발 · 남는 시간을 크게 줄이고 (발사 속도는 조금), Lv5 와 합친 몸은 예전 그대로. 한 발은 세게 (레벨마다 딜 그대로).
 * 수치 src/data/fix-thin.ts, 꼬리표 thin. 초반 판 (무기 10 모두 Lv1, 합성 없음) · 후반 판 (레벨 올림 + 합친 몸 둘) 전/지금.
 */
const weapons = ['arm_pistol', 'arm_tr_cheese', 'arm_th_axe', 'arm_bear', 'arm_f_quicksand', 'arm_sw_butterfly', 'arm_sl_queen', 'arm_sp_compass', 'arm_s_guitar', 'arm_a_bomber'];
const lv1 = Object.fromEntries(weapons.map((w) => [w, 1]));
const late = { arm_pistol: 2, arm_tr_cheese: 3, arm_th_axe: 4, arm_bear: 4, arm_f_quicksand: 4, arm_sw_butterfly: 5, arm_sl_queen: 1, arm_sp_compass: 2, arm_s_guitar: 1, arm_a_bomber: 1 };
const fuse: [string, string][] = [['arm_th_axe', 'arm_tr_cheese'], ['arm_f_quicksand', 'arm_sw_butterfly']];
const look: Omit<Scene, 'title' | 'desc' | 'weapons'> = { keep: 24, hpMul: 9, seconds: 30, wide: true, colors: true, art: true };
const early: Omit<Scene, 'title' | 'desc'> = { ...look, weapons, levels: lv1, hpMul: 4 };
const lateB: Omit<Scene, 'title' | 'desc'> = { ...look, weapons, levels: late, fuse, fuse4: true, v5: true };
const page: Page = {
  name: '물체 줄이기',
  title: '초반엔 적게, 키우고 합치면 뿜어내게',
  lead: '레벨이 낮은 무기일수록 한 번에 나가는 수 · 남는 시간을 크게 줄이고 한 발을 세게. Lv5 와 합친 몸은 예전 그대로라 키울수록 화면이 차오른다. 상한은 없다.',
  sections: [
    {
      id: 'rule',
      title: '레벨마다',
      table: [
        ['', 'Lv1', 'Lv2', 'Lv3', 'Lv4', 'Lv5 · 합친 몸'],
        ['한 번에 나가는 수 · 연발', '×0.55', '×0.65', '×0.75', '×0.9', '그대로'],
        ['남는 시간 (소환수 · 떼 · 함정 · 회전체 · 장판)', '×0.5', '×0.6', '×0.7', '×0.85', '그대로'],
        ['발사 속도', '×0.87', '×0.91', '×0.95', '그대로', '그대로'],
        ['한 발 피해', '줄어든 만큼 + ×1.3', '+ ×1.25', '+ ×1.15', '+ ×1.05', '그대로'],
      ],
      list: [
        '발사 속도는 조금만: 초반 적은 한 방에 죽어서 세게 쏴도 잡는 속도는 쏜 횟수만큼 (발사 속도 0.63배로 해 보니 봇 웨이브 18.4 → 12.9)',
        '한 발 피해: 무기마다 혼자 든 판 딜이 전과 같게 잰 배율 (src/data/fix-thin-k.ts) 에 레벨별 덤 (여럿이 싸우는 판에서 적은 탄이 덜 맞는 몫)',
        '정령 부채꼴 · 떼 · 혼탄처럼 수치 밖에 박힌 수도 같이. 고치기 전 꼬리표 thin',
      ],
      scenes: [],
    },
    {
      id: 'early',
      title: '초반 판: 무기 열 모두 Lv1',
      scenes: [
        { ...early, olds: ['thin'], title: '초반 · 전', tag: '기준', desc: '줄이기 전.' },
        { ...early, title: '초반 · 지금', tag: '적게', desc: '물체 28 → 16. 한 발이 세다.' },
      ],
    },
    {
      id: 'late',
      title: '후반 판: 키우고 합친 몸 둘',
      scenes: [
        { ...lateB, olds: ['thin'], title: '후반 · 전', tag: '기준', desc: '줄이기 전.' },
        { ...lateB, title: '후반 · 지금', tag: '뿜어냄', desc: '합친 몸 · Lv5 는 그대로 쏟아 낸다. 낮은 레벨 무기만 줄었다.' },
      ],
    },
    {
      id: 'num',
      title: '잰 값',
      table: [
        ['', '전', '지금'],
        ['초반 판 물체 (평균 · 많을 때)', '28.2 · 46', '15.8 · 27'],
        ['후반 판 물체 (평균 · 많을 때)', '37.5 · 67', '30.9 · 60'],
        ['무기 하나만 든 판 물체 수 최대 Lv1 · 3 · 5', '4.3 · 5.9 · 7.7', '3.0 · 4.9 · 7.7'],
        ['봇 엔드리스 48판 웨이브', '18.4', '17.3'],
        ['봇 1웨이브 적 잡는 시간', '3.8초', '4.4초'],
      ],
      list: ['초반 판 · 후반 판: tools/meeting/clutter-count.ts (EARLY=1), 봇: tools/meeting/arm-count.ts', '초반이 조금 빡빡해졌다 (웨이브 −1.1). 덤 피해를 더 올려도 17.3 에서 안 오른다: 초반은 쏜 횟수가 잡는 속도라서'],
      scenes: [],
    },
  ],
};
mount(page);
