// 만든 값: 투척 혼자 든 판 딜 (weapon-audit ONLY=throw, OLDS=tossblast 와 지금) 의 비로 맞춤 (12-07)
import { lvK } from './fix-saw-k';

/** 개선 tossblast: 한 번 터지게 바꾼 뒤 혼자 든 판 딜이 전과 같게 하는 피해 배율 [Lv1, Lv3, Lv5]. 없으면 1 */
export const TOSS_K: Record<string, [number, number, number]> = {
  arm_cat: [2.183, 1.577, 1.409],
  arm_monkey: [2.205, 1.472, 1.289],
  arm_octopus: [1.445, 1.487, 1.216],
  arm_th_barrel: [1.583, 1.474, 1.259],
  arm_th_cake: [1.651, 1.396, 1.293],
  arm_th_garlic: [2.5, 2.387, 2.347],
  arm_th_melon: [1.577, 1.674, 1.443],
  arm_th_moai: [1.62, 2.5, 2.5],
  arm_th_molotov: [2.052, 2.095, 2.223],
  arm_th_pinata: [1.642, 1.134, 1.238],
  arm_th_snowball: [1.251, 1.606, 1.72],
  arm_th_tomato: [1.89, 1.679, 1.875],
};

export const tossK = (id: string, L: number): number => lvK(TOSS_K, id, L);
