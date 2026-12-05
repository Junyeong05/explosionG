/**
 * 개선 sig (12-05 유저: "무기는 엄청 많은데 거의 다 비슷한 느낌이 살짝씩 난다. 특히 정령 쪽. 그냥 색깔이랑 그림만 다른 애고
 * 공격 자체가 너무 비슷하다. 모든 무기가 본인만의 아이덴티티가 있어야 하는데 … 한 무기에 여러 개를 박을 게 아니니 딱 하나씩만 맛을 살려서").
 *
 * 무기마다 맛 (sig) 하나. 맛은 세 무리:
 *   - 맞힐 때 (hit): 그 무기가 맞힌 적에게 무언가가 남는다 (표적 · 금 · 출혈 · 독 · 기절 · 시한폭탄 …)
 *   - 잡을 때 (kill): 그 무기가 쓰러뜨린 적에서 무언가가 나온다 (시체 폭발 · 해골 · 혼 · 파편 · 바로 다시 …)
 *   - 나는 길 (path, 탄 무기만): 탄이 나는 모양 (물결 · 휘어짐 · 가속 · 근접 · 갈라짐 · 파고듦 · 되돌아옴)
 * 같은 행동 틀 (kind) · 같은 수치 무리 (예: 총 44 가운데 꿰뚫는 12) 안에서는 맛이 겹치지 않게 골랐다 (tests/sig.test.ts 가 잰다).
 * 판 규칙: sim/sig.ts (World.hitEnemy · killEnemy · moveEnemies · Chaos.stepBullet 에서 부름), 그림: render/fx/sigFx.ts.
 * 맛이 더하는 피해는 그 무기 피해를 VERB[v].cost 만큼 깎아 비슷하게 맞춘다 (tools/meeting/sig-audit.ts).
 * 고치기 전 모습은 꼬리표 'sig' (RunConfig.olds, 미리보기 olds: ['sig'], 봇 OLDS=sig).
 */

export type SigVerb =
  // 맞힐 때
  | 'mark' | 'crack' | 'execute' | 'ramp' | 'nth' | 'shatter' | 'bleed' | 'poison' | 'stun' | 'launch' | 'pull' | 'scatter'
  | 'echo' | 'slow' | 'confuse' | 'bomb' | 'split' | 'tether' | 'static' | 'stone' | 'shrink' | 'flat' | 'hop' | 'spread'
  // 잡을 때
  | 'corpse' | 'raise' | 'soul' | 'splinter' | 'refire' | 'nova' | 'ember' | 'fear' | 'breed'
  // 나는 길 (탄)
  | 'wave' | 'curve' | 'accel' | 'close' | 'fork' | 'drill' | 'return';

export interface VerbDef {
  /** 카드 · 미리보기에 붙는 맛 이름 (두세 글자) */
  name: string;
  /** 한 줄 (무기 이름 없이) */
  line: string;
  /** 무기 피해 배율 (맛이 더하는 몫만큼 깎음) */
  cost: number;
  /** 무리: 맞힐 때 · 잡을 때 · 나는 길 */
  on: 'hit' | 'kill' | 'path';
}

export const VERB: Record<SigVerb, VerbDef> = {
  mark: { name: '표적', line: '맞은 적에 표적: 3초 동안 모든 무기에 30% 더 맞는다', cost: 0.9, on: 'hit' },
  crack: { name: '갑옷 깨기', line: '맞힐 때마다 금이 간다 (한 금에 받는 피해 +8%, 다섯까지, 안 사라짐)', cost: 0.9, on: 'hit' },
  execute: { name: '처형', line: '체력이 22% 아래로 떨어지면 그 자리에서 베어 끝낸다', cost: 0.88, on: 'hit' },
  ramp: { name: '달아오름', line: '쉬지 않고 맞힐수록 세진다 (최대 ×2, 0.7초 멈추면 식는다)', cost: 0.8, on: 'hit' },
  nth: { name: '여섯째 탄', line: '여섯 번째 맞힘마다 ×3.5 한 방', cost: 0.9, on: 'hit' },
  shatter: { name: '깨부수기', line: '언 적을 맞히면 얼음이 깨져 둘레로 파편이 튄다', cost: 0.86, on: 'hit' },
  bleed: { name: '출혈', line: '맞은 적이 피를 흘린다 (2.5초 동안 맞힌 피해의 40%, 셋까지 쌓임)', cost: 0.82, on: 'hit' },
  poison: { name: '독 누적', line: '독이 쌓인다 (다섯 겹이면 독이 터져 둘레까지)', cost: 0.75, on: 'hit' },
  stun: { name: '기절', line: '세 번째 맞힘마다 별이 돌며 0.6초 멈춘다', cost: 0.98, on: 'hit' },
  launch: { name: '띄워 날리기', line: '맞은 적을 위로 크게 날려 보낸다', cost: 1.05, on: 'hit' },
  pull: { name: '끌어오기', line: '맞은 적 둘레 적을 그쪽으로 끌어모은다', cost: 0.92, on: 'hit' },
  scatter: { name: '흩어 놓기', line: '맞은 자리에서 둘레 적을 밀쳐 낸다', cost: 1.08, on: 'hit' },
  echo: { name: '메아리', line: '0.4초 뒤 같은 적이 한 번 더 맞는다 (절반)', cost: 0.82, on: 'hit' },
  slow: { name: '늪', line: '맞은 적이 2초 동안 절반 빠르기로 걷는다', cost: 0.93, on: 'hit' },
  confuse: { name: '혼란', line: '맞은 적이 가끔 돌아서서 위로 걸어간다', cost: 0.93, on: 'hit' },
  bomb: { name: '시한폭탄', line: '맞은 적에 폭탄이 붙어 1.4초 뒤 터진다', cost: 0.82, on: 'hit' },
  split: { name: '갈라치기', line: '맞으면 작은 조각 둘이 양옆 적으로 튄다', cost: 0.84, on: 'hit' },
  tether: { name: '묶기', line: '맞은 적을 그 자리에 1초 묶는다', cost: 1, on: 'hit' },
  static: { name: '대전', line: '맞은 적에 전기가 남아, 전기 띤 적끼리 번개가 오간다', cost: 0.82, on: 'hit' },
  stone: { name: '석화', line: '세 번 맞은 적이 돌이 된다 (1.4초 멈춤, 받는 피해 +50%)', cost: 0.96, on: 'hit' },
  shrink: { name: '줄이기', line: '맞을 때마다 적이 작아지고 느려진다 (셋까지)', cost: 0.98, on: 'hit' },
  flat: { name: '납작', line: '세 번째 맞힘마다 적이 납작하게 눌려 0.7초 못 움직인다', cost: 0.92, on: 'hit' },
  hop: { name: '튕겨 올림', line: '맞은 적이 통 튀어 올랐다 떨어지며 둘레를 친다', cost: 0.8, on: 'hit' },
  spread: { name: '불 옮기기', line: '불붙은 적을 맞히면 불이 옆 적 둘에게 옮겨 붙는다', cost: 0.9, on: 'hit' },
  corpse: { name: '시체 폭발', line: '쓰러뜨린 적이 그 자리에서 터진다', cost: 0.86, on: 'kill' },
  raise: { name: '해골', line: '쓰러뜨린 적이 가끔 해골로 일어나 다른 적을 문다', cost: 0.9, on: 'kill' },
  soul: { name: '혼', line: '쓰러뜨린 적의 혼이 다음 적에게 날아가 꽂힌다', cost: 0.86, on: 'kill' },
  splinter: { name: '파편', line: '쓰러뜨린 적이 다섯 갈래 파편으로 터져 나간다', cost: 0.88, on: 'kill' },
  refire: { name: '바로 다시', line: '쓰러뜨리면 다음 공격이 곧바로 준비된다', cost: 0.9, on: 'kill' },
  nova: { name: '얼음꽃', line: '쓰러뜨린 자리에 얼음꽃이 피어 둘레를 얼린다', cost: 0.92, on: 'kill' },
  ember: { name: '불씨', line: '쓰러뜨린 자리에 작은 불바다가 남는다', cost: 0.9, on: 'kill' },
  fear: { name: '공포', line: '쓰러뜨리면 둘레 적이 겁먹고 잠깐 물러난다', cost: 0.93, on: 'kill' },
  breed: { name: '번식', line: '쓰러뜨린 자리에서 새끼 둘이 나와 다른 적을 쫓는다', cost: 0.88, on: 'kill' },
  wave: { name: '물결 탄', line: '탄이 물결치며 날아 옆 적까지 스친다', cost: 0.95, on: 'path' },
  curve: { name: '휘는 탄', line: '탄이 크게 휘어 들어가 옆에서 친다', cost: 1.2, on: 'path' },
  accel: { name: '가속탄', line: '탄이 날수록 빨라지고, 멀리 맞힐수록 세다', cost: 0.85, on: 'path' },
  close: { name: '근접', line: '가까울수록 세다 (90px 안 ×1.7, 멀면 ×0.7)', cost: 1, on: 'path' },
  fork: { name: '세 갈래', line: '날아가다 셋으로 갈라진다', cost: 0.82, on: 'path' },
  drill: { name: '파고들기', line: '첫 적에 박혀 갈아 대다가 뚫고 나간다', cost: 0.8, on: 'path' },
  return: { name: '되돌아옴', line: '끝까지 갔다가 되돌아오며 한 번 더 친다', cost: 0.98, on: 'path' },
};

/** 수치 (sim/sig.ts) */
export const SIG = {
  /** 강인함 (12-05 유저: "웨이브 올라가면 강인함처럼 내성을 올려 주면"): 멈춤 · 느림 · 혼란 · 얼음꽃 길이 × 1 / (1 + perWave × (웨이브 − 1)), min 아래로는 안 줄인다 (웨이브 15 = ×0.54) */
  tough: { perWave: 0.06, min: 0.45 },
  /** 같은 적 · 같은 무기 맞힘 효과 간격 (장판 · 불처럼 자주 닿는 것이 매 틱 터지지 않게) */
  gap: 0.25,
  mark: { sec: 3, mul: 1.3 },
  crack: { per: 0.08, max: 5, gap: 0.4 },
  execute: { th: 0.22 },
  ramp: { per: 0.06, max: 16, cool: 0.7 },
  nth: { n: 6, mul: 3.5 },
  shatter: { r: 44, mul: 0.6 },
  bleed: { sec: 2.5, part: 0.4, max: 3 },
  poison: { sec: 4, part: 0.05, max: 5, popR: 42, popMul: 1.5 },
  stun: { every: 3, sec: 0.6 },
  launch: { force: 210 },
  pull: { r: 75, force: 170 },
  scatter: { r: 50, force: 150 },
  echo: { delay: 0.4, part: 0.5 },
  slow: { sec: 2, mul: 0.5 },
  confuse: { chance: 0.22, sec: 1.1 },
  bomb: { sec: 1.4, mul: 0.9, r: 46 },
  split: { n: 2, part: 0.3, speed: 340, ttl: 0.35 },
  tether: { sec: 1, again: 1.8 },
  static: { sec: 2.5, r: 85, part: 0.22, tick: 0.5 },
  stone: { hits: 3, sec: 1.4, mul: 1.5, again: 3 },
  shrink: { per: 0.12, max: 3 },
  flat: { every: 3, sec: 0.7 },
  hop: { sec: 0.55, r: 40, part: 0.3, again: 2 },
  spread: { n: 2, r: 62 },
  corpse: { r: 44, mul: 0.9 },
  raise: { chance: 0.35, mul: 0.7, speed: 120, ttl: 3, bites: 2 },
  soul: { mul: 0.8, speed: 380 },
  splinter: { n: 5, mul: 0.35, speed: 320, ttl: 0.32 },
  refire: { left: 0.3, most: 0.8 },
  nova: { r: 50, sec: 0.9 },
  ember: { r: 30, dps: 0.6, sec: 1.6 },
  fear: { r: 72, sec: 0.9 },
  breed: { n: 2, mul: 0.35, speed: 230, ttl: 1.6 },
  wave: { amp: 0.6, freq: 11 },
  curve: { turn: 2.4 },
  accel: { from: 0.45, top: 1.7, far: 320, dmgNear: 0.8, dmgFar: 1.4 },
  close: { near: 90, mid: 180, nearMul: 1.7, farMul: 0.7 },
  fork: { at: 0.38, n: 2, spread: 0.36, part: 0.6 },
  drill: { ticks: 3, gap: 0.15, part: 0.3 },
  return: { at: 0.92 },
} as const;

/**
 * 무기마다 맛 하나 (무기 id 에서 'arm_' 뺀 것 → 맛). 공격 무기 333 가운데 정령 13 을 뺀 320.
 * 고르는 기준: 그 무기 이름 · 모양에서 바로 떠오르는 것, 같은 틀 · 같은 수치 무리 안에서는 겹치지 않게.
 */
export const SIG_BY: Record<string, SigVerb> = {
  // ── 손공격 (26) ──
  bomb: 'corpse', zap: 'static', h_chain: 'echo', mine: 'hop', slash: 'execute', h_blades: 'bleed',
  flame: 'spread', poison: 'poison', h_lava: 'ember', snipe: 'mark', h_pointer: 'ramp', frostHand: 'shatter',
  h_honey: 'tether', shock: 'scatter', h_kick: 'launch', punch: 'flat', grenade: 'splinter', h_star: 'confuse',
  strike: 'refire', h_trident: 'pull', missile: 'nth', h_fireworks: 'split', hole: 'shrink', h_gravity: 'slow',
  coins: 'stun', h_rocks: 'crack',
  // ── 총 (44: 무리 '그냥' 13 · 꿰뚫음 12 · 터짐 · 유도 · 그 밖) ──
  pistol: 'refire', dual: 'curve', smg: 'bleed', rifle: 'mark', shotgun: 'close', double: 'scatter', minigun: 'ramp',
  gatling: 'slow', musket: 'stun', g_burst: 'echo', g_lmg: 'confuse', g_autoshot: 'hop', g_spread: 'fork',
  revolver: 'nth', sniper: 'execute', amr: 'crack', crossbow: 'accel', nailgun: 'tether', archer: 'ember', g_magnum: 'flat',
  g_carbine: 'drill', g_slug: 'launch', g_dmr: 'stone', ninja: 'split', t_ballista: 'pull',
  glauncher: 'bomb', plasma: 'wave', rocket: 'fear', mlrs: 'corpse', missilepod: 'fork',
  flamer: 'spread', water: 'slow', freezegun: 'shatter', dart: 'poison', teslagun: 'static', g_arc: 'echo',
  bouncer: 'return', popcorn: 'splinter', g_candy: 'breed', orbgun: 'shrink', g_harpoon: 'tether', g_flare: 'mark',
  g_coldrifle: 'nova', g_ricochet: 'split',
  // ── 포격 (11) ──
  cannon: 'hop', mortar: 'scatter', t_howitzer: 'crack', t_flak: 'splinter', t_catapult: 'flat', t_cluster: 'fork',
  t_fortress: 'corpse', t_rapid: 'ramp', t_incendiary: 'ember', t_frostshell: 'shatter', t_shockshell: 'static',
  // ── 소환수 (17) ──
  soldier: 'fear', sheep: 'launch', chicken: 'confuse', granny: 'corpse', rats: 'breed', su_turtle: 'shrink', su_pigs: 'splinter',
  bees: 'poison', dog: 'tether', bear: 'flat', su_wolf: 'bleed', su_gorilla: 'stun', su_zombie: 'raise', su_crab: 'crack',
  su_kangaroo: 'hop', robot: 'mark', su_fox: 'spread',
  // ── 주문 (15) ──
  m_timestop: 'stone', m_poly: 'shrink', m_polyX: 'confuse', m_recall: 'echo', m_recallX: 'fear', m_clone: 'split',
  m_cloneX: 'breed', m_charm: 'raise', m_charmX: 'soul', m_haste: 'refire', ufo: 'launch', jackpot: 'nth',
  blackhole: 'shrink', m_wormhole: 'return', icestorm: 'shatter',
  // ── 함정 (17) ──
  tr_mines: 'launch', tr_bear: 'tether', tr_spikes: 'bleed', tr_glue: 'slow', tr_ember: 'ember', tr_ice: 'shatter',
  tr_spring: 'hop', tr_tnt: 'corpse', tr_claymore: 'splinter', tr_peel: 'confuse', tr_shock: 'static', tr_lego: 'stun',
  tr_crackers: 'echo', tr_poison: 'poison', tr_nuke: 'fear', tr_cactus: 'crack', tr_cheese: 'flat',
  // ── 공중 (51: 비 16 · 낙하 10 · 기둥 · 벼락 · 난입 …) ──
  stars: 'splinter', pizza: 'ember', m_rockfall: 'flat', m_frogs: 'poison', m_cards: 'bleed', a_bomber: 'corpse',
  a_para: 'bomb', a_boulders: 'crack', a_cluster: 'split', a_ducks: 'stun', a_balloons: 'hop', a_hail: 'shatter',
  acid: 'shrink', m_hellrain: 'spread', a_chili: 'fear', volcano: 'launch',
  eagle: 'tether', whale: 'pull', hammer: 'stone', su_owl: 'mark', m_comet: 'scatter', a_anchor: 'slow', a_piano: 'nth',
  a_toilet: 'confuse', a_gifts: 'breed', a_moon: 'echo',
  orbital: 'ramp', m_lasergrid: 'static', a_galaxy: 'soul', a_sunray: 'execute',
  bolttower: 'static', t_torii: 'refire', a_thundercloud: 'echo', a_boltrain: 'stun',
  satellite: 'mark', r_sunbeam: 'ember', r_moonbeam: 'nova',
  storm: 'confuse', m_zeus: 'execute', nuke: 'fear', m_supernova: 'corpse',
  meteor: 'splinter', airstrike: 'scatter', santa: 'breed', donkey: 'flat',
  // ── 돌격 (33: 밟기 22 · 쓸기 7 · 난입) ──
  knight: 'execute', dino: 'fear', cows: 'scatter', rhino: 'launch', elephant: 'flat', su_tiger: 'bleed', su_unicorn: 'pull',
  su_shark: 'raise', c_tractor: 'crack', c_bikers: 'confuse', c_bus: 'breed', c_ambulance: 'refire', c_horses: 'hop',
  c_boars: 'stun', c_skate: 'echo', c_mammoth: 'shatter', c_tram: 'static', penguin: 'slow', c_sled: 'nova',
  c_bumper: 'mark', c_firetruck: 'shrink', c_rocketcart: 'ember',
  tsunami: 'pull', m_flood: 'slow', c_dozer: 'corpse', c_surf: 'hop', bowling: 'splinter', c_roller: 'flat', m_avalanche: 'stone',
  dragonling: 'spread', dragon: 'fear', tornado: 'confuse', train: 'launch',
  // ── 음파 (17) ──
  bell: 'echo', s_drum: 'stun', s_megaphone: 'fear', s_janggu: 'ramp', s_siren: 'confuse', s_flute: 'raise',
  s_guitar: 'static', s_sax: 'slow', s_violin: 'bleed', s_orchestra: 'nth', s_accordion: 'pull',
  s_speaker: 'scatter', s_trumpet: 'launch', s_woofer: 'flat', s_howl: 'spread', t_fountain: 'shrink', quake: 'crack',
  // ── 회전체 (15) ──
  saw: 'bleed', sp_boomerang: 'return', sp_disc: 'split', sp_yoyo: 'pull', sp_star: 'execute', sp_soccer: 'stun',
  sp_basket: 'hop', sp_frisbee: 'echo', sp_donut: 'tether', sp_saturn: 'static', sp_compass: 'crack', sp_wheel: 'ramp',
  sp_goldcd: 'nth', sp_firewheel: 'spread', sp_icering: 'shatter',
  // ── 장판 (23) ──
  flametower: 'ember', gas: 'poison', t_inferno: 'spread', f_lava: 'crack', f_swamp: 'raise', f_electric: 'static',
  f_flowers: 'confuse', f_firering: 'fear', f_acid: 'shrink', f_holy: 'soul',
  frost: 'nova', t_icewall: 'tether', f_ice: 'hop', f_tar: 'slow', f_snow: 'shatter',
  magnet: 'pull', t_blacktower: 'stone', f_quicksand: 'execute', f_whirlpool: 'echo', f_gravity: 'flat',
  bubble: 'launch', f_soap: 'scatter', f_jelly: 'bomb',
  // ── 광선 (18) ──
  laser: 'crack', railgun: 'accel', g_pulse: 'ramp', r_flashlight: 'confuse', r_prism: 'split', r_death: 'execute',
  r_eyes: 'mark', r_rainbow: 'fork', r_mirror: 'echo', r_signal: 'nth', r_hyper: 'scatter', r_magnifier: 'spread',
  r_cutter: 'bleed', r_freeze: 'shatter', r_ion: 'static', tesla: 'stun', wizard: 'soul', t_battery: 'refire',
  // ── 투척 (19) ──
  monkey: 'stun', th_curling: 'scatter', th_melon: 'splinter', th_pan: 'flat', th_axe: 'execute', th_pot: 'crack',
  th_tomato: 'shrink', th_volley: 'echo', th_pinata: 'breed', th_moai: 'stone', th_spoons: 'bleed',
  cat: 'fear', th_molotov: 'spread', th_garlic: 'confuse', th_barrel: 'corpse', octopus: 'tether', th_snowball: 'slow',
  th_cake: 'nova', banana: 'split',
  // ── 떼 (14) ──
  sw_mosquito: 'bleed', sw_flies: 'breed', sw_butterfly: 'confuse', sw_sparrows: 'mark', sw_piranha: 'execute',
  sw_ants: 'crack', sw_spiders: 'tether', sw_ladybug: 'corpse', sw_beetles: 'spread', sw_doves: 'split', sw_snakes: 'poison',
  sw_bats: 'soul', sw_locusts: 'ramp', sw_jelly: 'static',
  // ── 정령 13 은 맛 없음 (12-05 유저: "정령은 제 공격만, 합성으로 또 살릴 거 있으니까"). 정령의 맛 = 개선 spirit 의 제 공격 (data/fix-spirit.ts) ──
  // ── 방벽 (6) ──
  wa_thorn: 'bleed', wa_wire: 'static', wa_mines: 'corpse', wa_frost: 'shatter', wa_shield: 'launch', wa_moat: 'spread',
};

/** 무기 하나 맞춤 (혼자 Lv3 피해가 맛 끈 판의 0.8 ~ 1.2 배 밖이면, tools/meeting/weapon-audit.ts OLDS=sig 와 비교해 1.05 · 0.9 쪽으로). VERB.cost 위에 곱한다 */
export const SIG_TRIM: Record<string, number> = { a_para: 0.67, a_piano: 1.28, bell: 0.79, bolttower: 0.83, bubble: 0.81, c_ambulance: 0.69, c_bus: 0.79, c_skate: 0.86, c_surf: 0.62, cannon: 0.77, dart: 0.74, drone: 0.75, f_electric: 0.84, f_ice: 0.63, f_jelly: 0.82, f_snow: 0.69, frostHand: 0.79, g_arc: 0.87, g_flare: 0.86, g_pulse: 0.84, g_ricochet: 0.78, g_spread: 0.59, gas: 0.48, glauncher: 0.81, icestorm: 0.81, mine: 0.66, minigun: 0.72, missile: 0.86, poison: 0.60, r_freeze: 0.63, r_ion: 0.86, r_magnifier: 0.83, r_prism: 0.44, s_speaker: 1.51, s_trumpet: 1.39, sheep: 0.77, sl_angel: 0.84, sniper: 1.17, sp_disc: 0.84, sp_saturn: 0.86, su_unicorn: 0.69, sw_doves: 0.71, sw_snakes: 0.73, t_catapult: 1.14, tr_glue: 1.13, tr_poison: 0.71 };

/** 무기 id ('arm_…') 의 맛 */
export function sigOf(id: string | undefined): SigVerb | undefined {
  return id && id.startsWith('arm_') ? SIG_BY[id.slice(4)] : undefined;
}
