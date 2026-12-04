import { FUSE_RULE_IDS, type FuseRule } from '../data/fuseRules';
import type { UpgradeId } from '../data/upgrades';
import { RULE_IDS, type RuleId, type RunSummary } from '../sim/types';
import type { KeyValueStore } from './storage';

export const SAVE_KEY = 'explosion-g/save';
export const SAVE_VERSION = 1;
const HISTORY_LIMIT = 50;

/**
 * 아웃게임 세이브.
 * 재화 3종(기획서 아웃게임 탭) 중 지금은 부품만. 기폭 장치·유료 재화는 필드 추가 + 버전 올리고 migrate 에서 처리.
 */
export interface SaveData {
  version: number;
  parts: number;
  upgrades: Partial<Record<UpgradeId, number>>;
  records: {
    runs: number;
    bestWave: number;
    bestChain: number;
    chapterClears: Record<string, number>;
    dailyBest: Record<string, number>;
  };
  /** speed = 게임 배속 (GAME_SPEEDS 중 하나), rules = 켜 둔 실험 규칙 */
  settings: { sound: boolean; haptics: boolean; speed: number; rules: Record<RuleId, boolean>; /** 합성 문 샘플 (도파민 모드) */ fuseRule: FuseRule; /** 개선 hero: 기본 합성 규칙을 '지금 규칙' 으로 한 번 바꿨나 */ fuseRuleV?: number };
  /** 최근 판 기록 (플레이테스트 지표 추출용). 오래된 것부터 버림 */
  history: RunSummary[];
  /** 반응 도감: 합성으로 본 반응 이름 (도파민 모드, combineV4.ts allReacts) */
  reacts: string[];
}

export function defaultSave(): SaveData {
  return {
    version: SAVE_VERSION,
    parts: 0,
    upgrades: {},
    records: { runs: 0, bestWave: 0, bestChain: 0, chapterClears: {}, dailyBest: {} },
    settings: { sound: true, haptics: true, speed: 1, rules: Object.fromEntries(RULE_IDS.map((id) => [id, false])) as Record<RuleId, boolean>, fuseRule: 'now', fuseRuleV: 1 },
    history: [],
    reacts: [],
  };
}

/** 고를 수 있는 게임 배속. 배속은 루프 timeScale 만 바꾸므로 sim 결과(결정론)는 그대로 */
export const GAME_SPEEDS: readonly number[] = [1, 1.5, 2];

function migrateSettings(base: SaveData['settings'], raw: unknown): SaveData['settings'] {
  const r = raw && typeof raw === 'object' ? (raw as Partial<SaveData['settings']>) : {};
  const s = { ...base, ...r };
  if (!GAME_SPEEDS.includes(s.speed)) s.speed = 1;
  if (!FUSE_RULE_IDS.includes(s.fuseRule)) s.fuseRule = base.fuseRule;
  // 개선 hero (12-05): 옛 기본 '칸' 세이브를 한 번 '지금 규칙' 으로 (data/fix-hero.ts)
  if (r.fuseRuleV !== 1) {
    s.fuseRule = 'now';
    s.fuseRuleV = 1;
  }
  const rules = { ...base.rules };
  for (const id of RULE_IDS) rules[id] = r.rules?.[id] === true;
  s.rules = rules;
  return s;
}

/** 깨졌거나 옛 버전인 세이브를 현재 형식으로. 모르는 값은 기본값으로 */
export function migrate(raw: unknown): SaveData {
  const base = defaultSave();
  if (!raw || typeof raw !== 'object') return base;
  const r = raw as Partial<SaveData>;
  return {
    version: SAVE_VERSION,
    parts: typeof r.parts === 'number' && Number.isFinite(r.parts) ? Math.max(0, Math.floor(r.parts)) : 0,
    upgrades: typeof r.upgrades === 'object' && r.upgrades ? { ...r.upgrades } : {},
    records: { ...base.records, ...(r.records ?? {}) },
    settings: migrateSettings(base.settings, r.settings),
    history: Array.isArray(r.history) ? r.history.slice(-HISTORY_LIMIT) : [],
    reacts: Array.isArray(r.reacts) ? r.reacts.filter((x): x is string => typeof x === 'string') : [],
  };
}

export class SaveManager {
  data: SaveData;

  constructor(private readonly store: KeyValueStore) {
    this.data = this.load();
  }

  load(): SaveData {
    const text = this.store.get(SAVE_KEY);
    if (!text) return defaultSave();
    try {
      return migrate(JSON.parse(text));
    } catch {
      return defaultSave();
    }
  }

  persist(): void {
    this.store.set(SAVE_KEY, JSON.stringify(this.data));
  }

  /** 플레이테스트용: 최근 판 기록을 JSON 으로 */
  exportHistory(): string {
    return JSON.stringify(this.data.history, null, 2);
  }
}

export { HISTORY_LIMIT };
