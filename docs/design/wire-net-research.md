# 배선 "그물" 리서치: 메인 하나 없이 여러 무기가 같이 크는 법 (2026-12-10)

> 목적: 배선 (A 의 순간 → B) 을 **나무 (뿌리 하나 = 메인 무기)** 가 아니라 **그물** 로. 여러 무기가 고르게 중요하고 고르게 강화되면서, 모바일 캐주얼에게 직관적인 구조를 찾는다.
> 기존 정리: [wire.md](wire.md) (A1 규칙 · 보이는 법 시안 · 배선판 시안), [combine-research.md](combine-research.md) (합성 리서치).

**조사 한계.** 웹 검색 요약과 일부 위키 원문 (Backpack Battles Game Mechanics, Super Auto Pets Glossary, Brotato Weapon class, Peglin Relics) 만 직접 읽었다. Mobalytics · PC Gamer · GameSkinny 등 몇 곳은 403 이나 본문 잘림으로 못 읽었다. 출처끼리 엇갈리거나 원문 확인을 못 한 내용은 **(미검증)** 으로 적었다. **"제안"** 이라 적은 부분은 출처 사실이 아니라 이 문서의 해석이다.

- **Spell Chain Defense (KAYAC)**: 영어 · 일본어로 찾아도 공개 자료가 나오지 않았다. 내부 요약 ([wire.md](wire.md) 6–10행) 말고는 정보가 없다. 같은 이름의 *SpellChain* (Steam 3573120) 은 1인칭 마법 제작 RPG 라서 다른 게임이다 ([Steam](https://store.steampowered.com/app/3573120))
- **2024–2026 모바일 로그라이트 중 "트리거를 직접 잇는" 게임**: 확인된 것이 없다. 가까운 것만 있다 (아래 §15)

---

## 한눈에

| 게임 | 무기끼리 묶이는 방식 | 메인 / 그물 | 트리거 어휘 (대략) | 결정 · 시점 |
|---|---|---|---|---|
| Backpack Battles | 격자 이웃 (★ · ◆ 칸) + 공유 버프 (Heat · Empower …) + 자원 (스태미나 · 마나) | 그물 (이웃 여럿) | Start of battle · On hit · 시간마다 · 버프 쌓임 | 배치 · 회전 (라운드 사이) |
| The Bazaar | 한 줄 10칸 이웃 · 맨 왼쪽/오른쪽 · 태그 (Weapon · Tool · Friend …) · 상태 (Haste · Slow · Freeze · Charge) | 그물 (태그로 묶임) | 아이템 쓸 때 · 이웃이 쓸 때 · 맨 왼쪽이 쓸 때 | 배치 (전투 사이) |
| Balatro | 왼쪽 → 오른쪽 차례 · 오른쪽 이웃 복사 (Blueprint) · 맨 왼쪽 복사 (Brainstorm) | 파이프라인 (순서) | 카드 점수 낼 때 · 손에 있을 때 · 조건부 | 순서 · 고르기 (상점) |
| Luck be a Landlord | 격자 이웃 (고양이 + 우유, 벌 + 꽃) · 이웃 파괴 · 와일드카드 | 그물 (이웃) | 이웃에 X 가 있으면 · 파괴할 때 | 심볼 고르기 (돌린 뒤) · 배치는 무작위 |
| Super Auto Pets | 줄 순서 (앞 · 뒤 친구) + 이벤트 | 그물 (5마리) | 14개 (Faint · Start of battle · Hurt …) | 사기 · 순서 · 합치기 (턴 사이) |
| Brotato | 무기 종류 (Blade · Gun …) 세트 보너스 · 스탯 공유 | 그물 (스탯 · 세트) | 거의 없음 (스탯) | 사기 (웨이브 사이) |
| Hades | 칸 다섯 (공격 · 특수 · 시전 · 대시 · 소환) 에 신 하나씩 · 두 신 → 듀오 | 그물 (신 둘 이상) | 상태 (Weak · Doom …) 를 건 적에게 | 고르기 (방마다) |
| Ball x Pit | 공 Lv3 둘 → 융합 / 진화 | 짝 (둘 다 키워야) | 공 효과 (독 · 불 …) | 레벨업 고르기 (판 중) |
| Mechabellum | 유닛 종류마다 테크 · 같은 유닛에 테크 더 얹을수록 비쌈 | 그물 (비용이 퍼뜨림) | — | 배치 · 카드 · 테크 (라운드 사이) |
| Slay the Spire · Peglin | 렐릭 = 전역 규칙 ("공격 10번마다", 크리 · 리프레시 페그) | 전역 (렐릭끼리는 느슨) | N번마다 · 전투 시작 · 크리 · 폭탄 | 고르기 |
| Loop Hero | 타일 이웃 조합 (흡혈귀 저택 + 마을 …) | 그물 (이웃) | 이웃이면 변함 | 카드 배치 (판 중, 실시간이지만 멈출 수 있음) |
| Noita (대조) | 지팡이 안 순서 · 트리거 주문이 맞은 자리에서 다음 주문 | **나무** (지팡이 하나에 몰림) | 맞으면 · 시간 · 사라질 때 | 지팡이 편집 |

---

## 게임별

### 1. Backpack Battles (PlayWithFurcifer, 2024 · 모바일 2025)

1. **관계**: 가방 격자에 놓는다. 많은 아이템이 이웃에 따라 특수 효과를 얻는다. 이웃 조건은 ★ 칸으로, 효과가 둘이면 ◆ 칸으로 표시한다. 한 아이템은 보통 다른 아이템의 ★ 하나와 ◆ 하나만 채운다 ([wiki: Game Mechanics](https://backpackbattles.wiki.gg/wiki/Game_Mechanics)). 이웃 말고도 **공유 버프**로 묶인다: Empower (무기 피해 +1/중첩) · Heat (아이템 발동 2%/중첩 빨라짐) · Luck · Mana (마법 아이템 자원) · Regeneration · Spikes · Vampirism, 디버프 Blind · Cold · Poison. 자원은 Stamina (무기가 쓸 수 있는지 정함) 와 Mana (마법 아이템이 씀) (같은 출처). 젬은 다른 아이템 소켓에 끼우고, 끼우면 거리는 무시하지만 이웃은 따진다 ([wiki: Gemstone (demo)](https://backpackbattles.wiki.gg/wiki/Gemstone_(demo))). 메인 하나가 아니라 **여러 이웃이 서로 채워 주는 그물**이다. Steam 유저 팁 중에는 "★ · ◆ 칸이 아이템 자체보다 값질 때가 많다" 는 말이 있다 ([Steam 토론](https://steamcommunity.com/app/2427700/discussions/0/3883851232917366966), 검색 요약)
2. **트리거**: 아이템 글은 "Start of battle:" 같은 머리말로 시작한다 (Whetstone: "Start of battle: ★ Weapons gain 1 damage", [wiki: Whetstone](https://backpackbattles.wiki.gg/wiki/Whetstone) · [Hero Sword](https://backpackbattles.wiki.gg/wiki/Hero_Sword)). 공격마다 / 맞았을 때만 / 빗나갔을 때만 발동하는 것도 있고 ([fandom: Accuracy](https://backpack-battles.fandom.com/wiki/Accuracy)), 시간마다 (예: 3.4초) 발동하는 것도 있다 ([dood.gg tier](https://dood.gg/bpb/tier)). 위키 자체도 "아이템 발동 규칙" 문서는 아직 쓸 일로 남아 있어서 **전체 어휘 목록은 못 찾음**
3. **결정 · 시점**: 상점에서 사기 · 가방 배치 · 회전. 라운드 사이에만 하고, 전투는 자동이다. 들어맞아도 회전이 틀리면 ★ 를 못 채운다 ([GamePressure 초보 가이드](https://www.gamepressure.com/newsroom/backpack-battles-guide-tips-for-beginners/ze5cbd), 검색 요약)
4. **보이는 법**: 정리 화면에서 아이템 둘레에 ★ · ◆ 가 보이고, 채워지면 "채워진" 모양이 된다 ([GameSkinny](https://www.gameskinny.com/tips/backpack-battles-best-combinations-guide/), 검색 요약. 원문은 403 이라 **미검증**). 툴팁으로 시너지를 확인한다 (wiki). 전투 중 선 표시에 대한 자료는 못 찾음
5. **처음 배우기**: 튜토리얼 · 온보딩이 없고 레시피북을 훑는 게 지루하다는 리뷰 요약이 있다 ([Vaporlens](https://vaporlens.app/app/2427700/backpack_battles), 기계 요약이라 주의)
6. **여러 아이템이 살아남는 이유**: ★ 하나에 하나만 채움 (한 아이템이 모든 이웃 효과를 독점하지 못함) · 공간 제한 · 공유 버프가 같은 종류 여럿에 걸림

### 2. The Bazaar (Tempo, 2024–2025)

1. **관계**: 한 줄 10칸 판에 작은 · 중간 · 큰 아이템이 1 · 2 · 3칸을 차지한다 ([Load Last Save 리뷰](https://loadlastsave.substack.com/p/the-bazaar-review)). 묶는 방식은 넷: ① **이웃** (예: Pendulum 은 이웃 아이템을 쓰면 다른 이웃을 충전, [bazaardb Pendulum](https://www.bazaardb.gg/card/27k5gfssfvl4omw3p77g5bttt/Pendulum), 검색 요약) ② **자리** (맨 왼쪽 아이템을 쓰면 맨 오른쪽 충전, 리뷰) ③ **태그**: 리뷰는 "이 키워드가 아이템끼리의 상호작용을 정한다" 고 쓴다. 한 아이템에 여러 개가 붙는다 (Weapon · Tool · Friend · Tech · Vehicle · Aquatic · Toy · Drone · Relic · Apparel · Property, [Mobalytics 아이템 목록](https://mobalytics.gg/the-bazaar/vanessa-items), 숨은 태그도 있음 [bazaardb docs](https://bazaardb.gg/docs)) ④ **쿨다운을 건드리는 상태** (아래 2.)
2. **트리거 · 키워드**: 기본은 **쿨다운이 차면 쓴다** 하나뿐이다. 그 위에 상태가 얹힌다: Haste (2배로 참) · Slow (절반) · Freeze (차지도 쓰지도 못함) · Charge (쿨다운을 바로 당김) · Multicast (한 번에 여러 번) · Ammo (다 쓰면 멈춤) · Crit · Burn · Poison · Shield · Heal · Regen · Lifesteal ([bazaar-builds 용어](https://bazaar-builds.net/the-bazaar-essential-keywords-and-terms-explained-for-gamers/)). 이음 조건은 "아이템을 쓸 때" · "이웃 아이템을 쓸 때" · "맨 왼쪽을 쓸 때" · "Weapon 을 쓸 때" 같은 꼴이다 (공식 목록 **못 찾음**)
3. **결정 · 시점**: 사기 · 배치 (어디에 두나, 이웃 보너스 대 자리 스킬, 리뷰). 전투는 자동이다
4. **보이는 법 (전투)**: 아이템이 발동하면 "살짝 내려갔다 튀어 오름", 카드 위로 다음 발동까지 차오르는 스캔선, Haste · Slow 는 "작은 빛 한 알을 대상에게 쏨" (리뷰 인용). 반대로 "모든 것에 작은 애니메이션이 있어서" 느리다는 불만도 있다 (같은 리뷰)
5. **처음 배우기**: 리뷰는 정보가 숨어 있는 "위키 게임" 이라 새 사람에게 나쁘다고 평한다 (같은 리뷰)
6. **여러 아이템이 살아남는 이유**: 10칸뿐이고, 태그 하나로 여러 아이템이 한꺼번에 받는다 ("Weapon 을 쓸 때"). 리뷰는 "처음엔 쓸모없어 보이던 아이템이 희귀 아이템과 짝지으면 쓸모가 생긴다" 고 쓴다. 다만 Pyg 무기처럼 한 종류가 후반을 휩쓴다는 말도 있다 (같은 리뷰)

### 3. Balatro (LocalThunk, 2024)

1. **관계**: 조커 칸 기본 5개, **왼쪽부터 오른쪽으로 차례 발동**. Blueprint 는 바로 오른쪽 조커를 베끼고, Brainstorm 은 맨 왼쪽 조커를 베낀다 ([게임 메커닉 정리](https://saschb2b.github.io/game-mechanics/games/balatro/jokers) · [Destructoid](https://www.destructoid.com/how-to-order-jokers-in-balatro/) · [Steam 토론](https://steamcommunity.com/app/2379780/discussions/0/604155219069118124)). 대부분 장비 체계는 교환 법칙이 성립 (순서 무관) 하는데 발라트로는 왼→오 발동으로 그걸 깨서 같은 칸 수에서 깊이가 더 난다는 분석이 있다 (saschb2b). 그래서 **파이프라인**이다. 덧셈 조커를 먼저, 곱셈 조커를 나중에 두면 크게 터진다
2. **트리거**: 카드가 점수 낼 때 · 손에 들고 있을 때 · 특정 패일 때 · 재발동 (Hack 등) · 런 동안 자라는 조커 (saschb2b 분류: 고정 · 무늬/숫자 · 패 종류 · 조건부 · 누적 · 메타/사슬)
3. **결정 · 시점**: 상점에서 고르기 · 팔기 · 끌어서 순서 바꾸기 (판 사이)
4. **보이는 법**: 점수 계산이 차례로 보인다. 개발자는 점수 미리보기를 일부러 넣지 않았다고 말했다 (영상 에세이 자막, [amara](https://amara.org/videos/qZaMrU6iDy4J/en/4529388), 검색 요약). GamesHub 는 이 연출이 "빌드 조각을 잘 놓고 시너지가 눈앞에서 펼쳐지는 걸 보는 보상" 을 판다고 평한다 ([GamesHub](https://www.gameshub.com/news/features/balatro-roguelike-deckbuilder-2637397)). "점수 연출이 시너지를 가르친다" 는 걸 직접 분석한 자료는 **못 찾음**
5. **처음 배우기**: 조커 150 가운데 45 는 조건을 채워야 상점에 나온다 ([Prima](https://primagames.com/gaming/how-to-unlock-everything-in-balatro-jokers-decks-vouchers-and-more), 검색 요약). 첫 판에 정확히 몇 개가 나오는지는 **미검증**
6. **캐리 위험**: 베끼는 조커와 재발동이 겹치면 활성 횟수가 곱으로 늘어난다 ([Steam 토론](https://steamcommunity.com/app/2379780/discussions/0/4293691425577012314), 검색 요약). 순서 체계는 "제일 센 것 하나를 여럿이 베끼는" 메인형으로 흐르기 쉽다 (**제안**: 그물을 원하면 베끼기는 피할 것)

### 4. Luck be a Landlord (TrampolineTales, 2021 · 모바일)

1. **관계**: 슬롯머신 판 (출처에 따라 4×5 / 5줄, **미검증**). 심볼이 주로 **이웃끼리** 엮인다: 고양이 + 우유, 벌 + 꽃 ([Wikipedia](https://en.wikipedia.org/wiki/Luck_Be_a_Landlord)), 쥐가 이웃 치즈를 먹고 20코인, Midas Bomb 이 이웃을 부수고 값의 7배, Card Dealer 가 이웃 카드를 와일드로 바꿈 (검색 요약, [Steam 토론](https://steamcommunity.com/app/1404850/discussions/0/3128289956321728971)). 대각선도 이웃인지는 **미검증**
2. **트리거**: "이웃에 X 가 있으면" · "부술 때" · 스스로 부서짐 (캡슐) · 만들어 냄 (굴 · 미다스)
3. **결정 · 시점**: 돌린 뒤 심볼 하나 고르기 (또는 넘기기). **배치는 매번 무작위**라 이웃은 확률이다
4. **보이는 법**: 자료 **못 찾음**
5. **처음 배우기**: "처음 넣은 심볼끼리 시너지가 없어서 판 80% 가 망한다" vs "연습하면 는다" 로 유저 의견이 갈린다 (Steam 토론, 검색 요약)
6. **여러 심볼이 살아남는 이유**: 배치가 무작위라 한 심볼만으로는 이웃 조건이 안 터진다. 같은 짝을 **여러 장** 넣어야 한다. 그래서 자연히 그물이 된다 (**제안적 해석**)

### 5. Super Auto Pets (Team Wood, 2021–)

1. **관계**: 다섯 마리 줄 + 이벤트 트리거. "앞 친구 · 뒤 친구" 같은 자리 표적이 있다 (Dodo: 앞 친구 공격력 +, 검색 요약)
2. **트리거 (위키 Glossary 14개)**: Buy · Buy food · Buy tier 1 pet · Eat shop food · End turn · Faint · Friend bought · Friend faints · Friend summoned · Knockout · Level-up · Sell · Start of battle · Start of turn ([wiki: Glossary](https://superautopets.wiki.gg/wiki/Glossary)). 위키 Glossary 에는 없지만 Hurt 도 트리거다 ([wiki: Hurt](https://superautopets.wiki.gg/wiki/Hurt_(Trigger))). Before/After attack 도 버전마다 있었다 (검색 요약)
3. **결정 · 시점**: 상점에서 사기 · 팔기 · 같은 펫 합쳐 레벨 업 · 줄 순서 (턴 사이). 전투는 자동이다. Start of battle 은 공격력 높은 펫부터 해결한다 (Glossary)
4. **보이는 법**: 전투 재생이 있다. 유저는 **발동 순서가 안 보이고 일관되지 않다**고 불만이고, 다시 보기에 스탯을 보여 달라고 한다 ([Steam 토론](https://steamcommunity.com/app/1714040/discussions/0/3198118348349750330))
5. **처음 배우기**: **상점 등급이 턴마다 열린다**: 1턴 Tier 1, 3턴 2, 5턴 3 … 11턴 6 ([wiki: The Basics](https://superautopets.wiki.gg/wiki/The_Basics)). 트리거가 많아도 처음엔 낮은 등급 펫 (단순 트리거) 만 보인다
6. **여러 펫이 살아남는 이유**: 줄이 다섯이고 Faint · Friend faints · Friend summoned 처럼 **죽음 · 소환이 다음 펫의 신호**가 된다. 한 마리가 혼자 다 하지 않는 구조다

### 6. Brotato (Blobfish, 2023 · 모바일)

1. **관계**: 무기마다 종류 (16종: Blade · Blunt · Elemental · Gun · Medical · Precise …) 가 있고, 일부는 두 종류다. 같은 종류를 2개부터 6개까지 들면 **세트 보너스**가 붙는다. 예: Blade (2) 근접 +1 · 흡혈 1% → (6) 근접 +5 · 흡혈 5%, Blunt (2) 방어 +1 · 속도 −2% → (6) 방어 +3 · 체력 +6 · 속도 −10% ([wiki: Weapon class](https://brotato.wiki.spellsandguns.com/Weapon_class)). 두 종류 무기는 양쪽 무기가 상점에 더 잘 뜨게 한다 (같은 문서). 아이템은 무기와 직접 잇지 않고 **공유 스탯** (근접 피해 · 원소 피해 …) 으로 엮인다 ([wiki: Stats](https://brotato.wiki.spellsandguns.com/Stats))
2. **트리거**: 거의 없다 (스탯 위주)
3. **결정 · 시점**: 웨이브 사이 상점에서 사기 · 합치기
4. **보이는 법**: 상점에서 종류 보너스 표시 (상세는 **못 찾음**). 탄 · 폭발 투명도 설정 ([wiki: Patch 1.0.1.3](https://brotato.wiki.spellsandguns.com/Patch_1.0.1.3))
5. **처음 배우기**: 캐릭터마다 시작 무기 · 성향이 정해져 있다 (숨은 아이템 태그가 그 캐릭터에 맞는 아이템을 상점에 더 띄움, wiki: Stats)
6. **여러 무기가 살아남는 이유**: 세트 보너스가 "**같은 종류를 여럿**" 에 준다. 무기 하나를 키우는 것보다 같은 종류 여섯을 고르게 드는 게 이득이다

### 7. Hades · Hades II (Supergiant)

1. **관계**: 기본 칸 다섯 (Hades: 공격 · 특수 · 시전 · 대시 · 소환, II: 공격 · 특수 · 시전 · 질주 · 마법) 에 칸마다 신 하나의 은혜가 들어간다. 다른 신이 그 칸을 바꿔 주겠다고 할 수 있다 ([Fextralife](https://hades.wiki.fextralife.com/Boons), 검색 요약). **듀오 은혜**는 두 신 각각의 은혜를 하나 이상 들고 있어야 제안된다 ([Prima](https://primagames.com/tips/hades-what-are-duo-boons-how-get-duo-boons) · [Twinfinite](https://twinfinite.net/guides/hades-duo-boons-list-how-work/)). 조건을 채워도 매번 뜨지는 않는다 (12% 라는 글이 있으나 **미검증**). II 에서는 "약화 (Weak) 를 거는 아프로디테 은혜 + 파멸 (Doom) 을 거는 아레스 은혜" 처럼 **상태를 거는 은혜끼리** 짝지어진다 ([Twinfinite Hades 2](https://twinfinite.net/guides/how-to-get-duo-boons-hades-2/), 검색 요약)
2. **트리거**: 상태 (Weak · Doom · Jolted · Chill …) 를 건 적을 다른 공격이 맞히면 터지는 식. 상태가 **신과 신 사이의 접점**이다
3. **결정 · 시점**: 방마다 셋 중 하나 고르기 (판 중, 전투 사이)
4. **보이는 법**: Hades II 는 "Insight into Offerings" 를 익히면 Insight 키로 듀오 조건을 볼 수 있다 ([Twinfinite Hades 2](https://twinfinite.net/guides/how-to-get-duo-boons-hades-2/)). 전투 중 보이는 법 자료는 **못 찾음**
5. **처음 배우기**: 처음엔 신을 만나야 은혜가 열리고, 듀오는 두 신과 다 이야기해야 한다 (II, 검색 요약). 칸 다섯이 늘 같은 자리라 익히기 쉽다
6. **여러 갈래가 살아남는 이유**: 칸 하나에 신 하나라서 **한 신으로 다섯 칸을 채우면 듀오가 안 나온다**. 듀오는 두 신에 고르게 투자한 보상이다

### 8. Ball x Pit (Kenny Sun, 2025)

1. **관계**: 레벨업 때 Fission (장비 하나를 무작위로 +1) · Fusion · Evolution 을 고른다. 공의 최대 레벨은 3 이고, 합치려면 **둘 다 Lv3** 이어야 한다. 합친 공은 다시 합치지 못한다 ([Deltia's](https://deltiasgaming.com/?p=381498) · [PCGamesN](https://www.pcgamesn.com/ball-x-pit/evolutions-tier-list), 검색 요약). 합성은 "두 효과를 한 공에 얹어 칸을 아낌", 정해진 짝은 새 힘으로 진화 ([AOL 리뷰](https://www.aol.com/articles/ball-x-pit-review-003153390.html), 검색 요약). 어느 쪽이 칸을 비우는지는 출처마다 다르다 (**미검증**)
2. **트리거**: 공 효과 (독 · 불 · 얼음 …) 가 적에 쌓이는 식. 트리거 어휘 목록은 **못 찾음**
3. **결정 · 시점**: 판 중 레벨업 카드 (**우리 게임과 같은 자리**)
4. **보이는 법**: 자료 **못 찾음**
5. **처음 배우기**: 진화식은 숨겨져 있고 가이드가 많이 나왔다 (가이드가 많다는 건 관찰이지 출처가 아님)
6. **여러 공이 살아남는 이유**: **합성 조건이 "둘 다 최대 레벨"** 이라서 공 하나만 키우면 합성 카드가 아예 안 뜬다

### 9. Mechabellum (Game River, 2024)

1. **관계**: 유닛 종류마다 테크를 산다. 테크는 그 유닛 종류 전부에 적용된다. **같은 유닛에 테크를 하나 더 얹을 때마다 +200** 이 비싸져서 넷을 다 얹으면 1200 이 더 든다. 그래서 여러 유닛에 하나 둘씩 퍼뜨리라는 권고가 나온다 ([ProGameGuides](https://progameguides.com/mechabellum/mechabellum-tips-guide-reinforcements-research-points-specialists/), 검색 요약)
2. **트리거**: 해당 없음 (유닛 성능 · 상성)
3. **결정 · 시점**: 라운드 사이 강화 카드 (필수 고르기, 넘기면 보급 50) · 배치 · 테크 ([mbwiki](https://mbwiki.dreamhaven.com/mechanics/unit-reinforcements)). 처음 놓은 뒤에는 특기 · 장비가 있어야 옮길 수 있다 (검색 요약)
4. **보이는 법**: 해당 자료 없음
5. **처음 배우기**: 자료 **못 찾음**
6. **여러 유닛이 살아남는 이유**: **같은 것에 몰수록 비싸지는 비용 규칙** (가장 직접적인 반 캐리 장치)

### 10. Slay the Spire · Peglin (렐릭)

- Slay the Spire 렐릭은 덱 전체에 걸리는 규칙이다: Pen Nib (공격 10번째마다 피해 2배) · Nunchaku (공격 10번마다 에너지 +1) · Shuriken (한 턴에 공격 3번마다 힘 +1) ([wiki.gg Relics List](https://slaythespire.wiki.gg/wiki/Relics_List), 검색 요약). StS2 에서는 Shiv 같은 카드가 카운터를 +3 씩 밀어 준다 (검색 요약). 아이콘 위 카운터 · 반짝임 표시에 대한 출처는 **못 찾음**
- Peglin 렐릭 184 (위키 분류: Critical · Refresh · Bomb · Peg · Offensive · Buff · Debuff …) ([wiki: Relics](https://peglin.wiki.gg/wiki/Relics)). 크리 페그 · 리프레시 페그처럼 **판 위 공유 대상**에 반응하는 렐릭이 묶음을 이룬다 ([wiki: Critical Peg](https://peglin.wiki.gg/wiki/Critical_Peg) · [Refresh Peg](https://peglin.wiki.gg/wiki/Refresh_Peg)). 예: 리프레시 페그를 맞히면 구슬 +1, 크리 때 피해 (검색 요약, 이름과 효과 **미검증**)
- 정리: 렐릭은 서로 잇지 않는다. 대신 **같은 신호 (공격 횟수 · 크리 · 리프레시)** 를 여럿이 듣는다. 신호 하나에 여럿이 반응하는 **방송형 그물**이다

### 11. Loop Hero (Four Quarters, 2021)

- 길 옆에 카드 (타일) 를 놓으면 이웃끼리 바뀐다. 마을 옆 흡혈귀 저택 → 약탈된 마을 → 3턴 뒤 백작령, 늪 + 흡혈귀 → 흡혈 회복이 피해로, 책방 + 흡혈귀 저택 → 흡혈 마법사, 망각으로 숲을 지우면 굶주린 숲 ([PC Gamer](https://www.pcgamer.com/loop-hero-combos-cards-tile) · [Steam 토론](https://steamcommunity.com/app/1282730/discussions/0/3112522283873159052/?ctp=3), 검색 요약. 수치는 출처마다 다름)
- 결정은 실시간 진행 중에 카드 놓기다. 조합은 대부분 **설명에 없고 발견하는 것**이다 (유저가 정리한 목록이 따로 돌아다님, 같은 토론)

### 12. Dicey Dungeons (Terry Cavanagh, 2019)

- 주사위를 굴려 장비 칸에 넣는다. 장비마다 조건이 있다 (짝수만 · 4만 · 쌍 · 여러 개, 쪼개기, 카운트다운) ([Wikipedia](https://en.wikipedia.org/wiki/Dicey_Dungeons) · 리뷰 검색 요약). 장비끼리는 **주사위라는 공유 자원**으로 엮인다 (A 가 주사위를 쪼개거나 바꾸면 B 가 쓴다). 개발자는 고정 장비와 무작위의 긴장을 "equipment problem" 이라 불렀다 ([Game Developer](https://gamedeveloper.com/design/witch-craft-how-i-dicey-dungeons-i-balances-chance-and-predictability))
- 우리 게임 (자동 발사) 과 거리가 멀어 짧게만 적는다

### 13. Nodebuster (2025)

- 커서로 노드를 부수는 반 방치형이다. 업그레이드 **트리**를 재화 (bits · nodes · netcoin) 로 산다 ([Mancunion 리뷰](https://mancunion.com/2025/05/08/nodebuster-review-a-short-and-sweet-incremental-game/) · [IncrementalDB 리뷰](https://www.incrementaldb.com/community/review/5808)). 무기끼리 잇는 체계는 없다. 유저 요청에는 "살 수 있는 노드 강조" 가 있다 (itch 댓글, 검색 요약)
- **무기 그물 참고로는 해당 없음**

### 14. Noita (대조: 나무형)

- 지팡이 안 주문이 왼쪽부터 차례로 나가고, "with Trigger" 주문은 맞은 자리에서 다음 주문 (페이로드) 을 낸다. Timer 는 시간이 지나면, Expiration 은 사라질 때 낸다 ([wiki: Trigger payload](https://noita.wiki.gg/wiki/Trigger_payload) · [Wand Mechanics](https://noita.wiki.gg/wiki/Guide:_Wand_Mechanics)). 힘이 **지팡이 하나**로 모이는 나무형이다. 유저가 피하고 싶은 모양의 기준점이다

### 15. 2024–2026 모바일 · 신작 (트리거 잇기 비슷한 것)

- **Backpack Brawl** (iOS · Android): 백팩 배틀과 가장 비슷하다는 유저 평. 이웃끼리 서로 강화하고, 합치기가 있다. 개발사 답변에 "아이템 메뉴에서 조합을 보여 준다" 가 있다 ([App Store](https://apps.apple.com/us/app/backpack-brawl/id6479175676), 리뷰 검색 요약)
- **Backpack Battles 모바일 출시** ([PocketGamer](https://www.pocketgamer.com/backpack-battles/official-launch-android-ios))
- **RiftCraft: Synergy Roguelike** (iOS · Android, 2025): 유물 · 심볼을 뽑아 효과를 연쇄 반응으로 묶는 턴제 격자 게임 ([App Store](https://apps.apple.com/us/app/riftcraft-synergy-roguelike/id6744392381) · [PocketGamer](https://www.pocketgamer.com/riftcraft/out-now/)). 세부 규칙은 **못 찾음**
- **ZakuzakuSlash** (iOS · Android 예정): "연쇄 효과가 있는 자동 전투 덱빌더" 라는 소개만 있다 ([PocketGamer](https://www.pocketgamer.com/zakuzakuslash/announcement))
- **Nodes Survivors** (itch 시제품): 레벨업마다 노드를 고르고, 그래프 편집기에서 서로 잇는다. 노드 종류는 Base · Secondary · Aux · Cast · Elemental · Quantity · Stat ([itch](https://vassago-labs.itch.io/nodes-survivors)). 서바이버류에서 "잇기 = 레벨업 보상" 인 가장 가까운 예다
- **Skigill** (Steam, 스킬 트리가 전장이 됨, [Steam](https://store.steampowered.com/app/3657180/Skigill/)): 세부 규칙은 **못 찾음**
- "판 중 레벨업 카드로 A → B 트리거를 직접 잇는 모바일 디펜스" 는 **찾지 못했다**

---

## 종합: 받침 줄 + 자동 발사 + 레벨업 카드에 맞는 패턴

먼저 관찰한 것 (출처 위 사실을 묶은 해석):

- **그물을 만드는 장치는 셋이다.** ① 이웃 (Backpack Battles ★ · Bazaar 이웃 · LBAL · Loop Hero) ② 공유 대상 · 신호 (Bazaar 태그 · Hades 상태 · Peglin 페그 · StS 횟수 렐릭 · Brotato 세트) ③ 몰면 손해인 규칙 (Mechabellum +200 · Ball x Pit 둘 다 Lv3 · Hades 칸 하나에 신 하나 · Backpack Battles ★ 하나에 하나)
- **나무 · 메인을 만드는 장치는** "한 대상에 다른 것들을 꽂음" (Noita 지팡이 · 발라트로 베끼기 · 진화 대상 하나) 이다
- **트리거 어휘는 적게 시작한다.** Bazaar 는 "쿨다운 차면 씀" 하나에 상태를 얹는다. SAP 는 14개 이상이지만 상점 등급이 2턴마다 열려서 차례로 보인다
- **보이는 법**: 정리 화면에서는 칸 표시 (★ 채움). 전투에서는 발동한 것이 움찔하고 영향은 빛 한 알이 날아간다 (Bazaar). 순서가 안 보이면 불만이 나온다 (SAP)

### 패턴 1. 표식 허브: 적이 연결점 (Hades 상태 · Peglin 페그 · Bazaar 상태)

- A 가 적에 표식 (갈래 색) 을 건다 → **어떤 무기든** 그 적을 맞히면 B 가 열린다. 잇는 건 무기 ↔ 무기가 아니라 "표식 하나 ↔ 받는 무기들"
- 장점: 메인 없이 **모든 무기가 방아쇠**가 된다 (많이 쏘는 무기도 · 느린 무기도). 판 위에서 "표식 적이 터진다" 로 보인다. 지금 sim 의 `wireOpen` 자리와 맞는다
- 단점: 누가 터뜨렸는지가 흐려진다 (원인 무기 표시 필요, Hades II 도 Insight 로 조건만 보여 줌). 표식 종류가 많으면 읽기 어렵다 → 표식은 3–4종

### 패턴 2. 받침 이웃 = 배선 (Backpack Battles ★ · Bazaar 이웃 · 맨 왼쪽/오른쪽)

- 받침 줄은 이미 한 줄 (Bazaar 10칸과 같은 모양). "왼쪽 이웃이 쏘면 · 맨 오른쪽 받침이 …" 처럼 **자리가 곧 선**이다. 레벨업 카드로 "받침 자리 바꾸기" · "이웃 칸 ★ 하나 더"
- 장점: 선을 안 그려도 된다 (판이 안 덮임). 모바일에서 끌어 바꾸기 하나로 끝난다. 한 무기가 받는 ★ 가 하나 둘이라 **독점이 안 된다**
- 단점: 한 줄이면 이웃이 둘뿐이라 조합이 좁다. 지금 받침 줄 (두 줄 자리 12 안) 이면 위아래도 이웃으로 칠 수 있다. 받침 자리를 옮기는 화면이 필요하다

### 패턴 3. 꼬리표 방송 (Bazaar "Weapon 을 쓸 때" · Brotato 세트 · StS 횟수)

- "**총 갈래가 10발 쏠 때마다** → 이 무기 한 번 더" 처럼 갈래 · 꼬리표 단위로 듣는다. 같은 갈래 무기가 많을수록 빨라진다
- 장점: 갈래 안 여러 무기가 고르게 쓸모 있다 (Brotato 세트처럼). 잇는 화면이 없어도 된다. 카드 글 한 줄로 이해된다
- 단점: "내가 설계했다" 는 느낌이 약하다 (유저가 12-09 에 짚은 지점, [wire.md](wire.md) 3행). 갈래 몰기가 다시 하나의 "메인 갈래" 가 될 수 있다

### 패턴 4. 몰면 손해 규칙 (Mechabellum · Ball x Pit · Hades · ★ 하나)

- 같은 A 에서 나가는 선이 늘수록 하나당 세기가 줄거나 카드가 덜 뜬다 (Mechabellum +200). 이음 세기 = **두 무기 중 낮은 레벨**에 맞춘다 (Ball x Pit "둘 다 Lv3" 의 연속판, **제안**). 받는 무기 B 는 선 하나만 (지금 규칙 유지)
- 장점: 다른 패턴과 같이 쓰는 바닥 규칙이다. 고른 강화가 수치로 이득이 된다
- 단점: 숫자 규칙이라 안 보인다. 카드에 "이음 세기 Lv2 (낮은 쪽)" 를 보여 줘야 한다

### 패턴 5. 순서 파이프라인 (발라트로 왼→오 · Noita)

- 받침 왼쪽부터 차례로 신호가 흐르고, 베끼기 · 재발동 무기를 둔다
- 장점: 순서 고민이 깊고, 연출이 "통통통" 으로 시원하다
- 단점: 베끼기 · 재발동이 제일 센 무기 하나에 몰려 **메인형이 된다** (유저가 피하려는 모양). 자동 발사 판에서는 "차례" 가 실제 시간과 어긋난다. **비추천**

### 추천

**1 (표식 허브) + 2 (받침 이웃) + 바닥 규칙 4 (몰면 손해).**

- 트리거 어휘는 넷 정도로 시작한다: 쏠 때 · 맞힐 때 · N번째마다 · 표식 적이 맞을 때. SAP 처럼 웨이브가 지나야 "죽일 때 · 웨이브 시작" 을 연다
- 보이는 법은 Bazaar 를 따른다. 보낸 받침이 움찔하고 빛 한 알이 대상으로 간다. 표식은 적 머리 위 갈래 색 무늬 (지금 `motif` 를 쓸 수 있음), 열린 무기는 받침이 번쩍. 순서 · 원인이 안 보인다는 SAP 불만을 피하려면 누를 때 원인 선 (`wire-look` J peek) 을 같이 둔다
- 3 (꼬리표 방송) 은 레벨업 카드 일부 ("총 갈래 전체가 듣는 이음") 로만 섞는다. 5 는 쓰지 않는다

## 출처 (본문 링크 모음)

- Backpack Battles: [wiki Game Mechanics](https://backpackbattles.wiki.gg/wiki/Game_Mechanics) · [Whetstone](https://backpackbattles.wiki.gg/wiki/Whetstone) · [Hero Sword](https://backpackbattles.wiki.gg/wiki/Hero_Sword) · [Gemstone (demo)](https://backpackbattles.wiki.gg/wiki/Gemstone_(demo)) · [fandom Accuracy](https://backpack-battles.fandom.com/wiki/Accuracy) · [dood.gg tier](https://dood.gg/bpb/tier) · [GamePressure](https://www.gamepressure.com/newsroom/backpack-battles-guide-tips-for-beginners/ze5cbd) · [GameSkinny](https://www.gameskinny.com/tips/backpack-battles-best-combinations-guide/) · [Steam 토론](https://steamcommunity.com/app/2427700/discussions/0/3883851232917366966) · [Vaporlens](https://vaporlens.app/app/2427700/backpack_battles) · [PocketGamer 모바일](https://www.pocketgamer.com/backpack-battles/official-launch-android-ios)
- The Bazaar: [Load Last Save 리뷰](https://loadlastsave.substack.com/p/the-bazaar-review) · [bazaar-builds 용어](https://bazaar-builds.net/the-bazaar-essential-keywords-and-terms-explained-for-gamers/) · [bazaardb Pendulum](https://www.bazaardb.gg/card/27k5gfssfvl4omw3p77g5bttt/Pendulum) · [bazaardb docs](https://bazaardb.gg/docs) · [Mobalytics Vanessa 아이템](https://mobalytics.gg/the-bazaar/vanessa-items)
- Balatro: [saschb2b 조커 정리](https://saschb2b.github.io/game-mechanics/games/balatro/jokers) · [Destructoid](https://www.destructoid.com/how-to-order-jokers-in-balatro/) · [Steam 토론 1](https://steamcommunity.com/app/2379780/discussions/0/604155219069118124) · [Steam 토론 2](https://steamcommunity.com/app/2379780/discussions/0/4293691425577012314) · [GamesHub](https://www.gameshub.com/news/features/balatro-roguelike-deckbuilder-2637397) · [amara 영상 자막](https://amara.org/videos/qZaMrU6iDy4J/en/4529388) · [Prima 해금](https://primagames.com/gaming/how-to-unlock-everything-in-balatro-jokers-decks-vouchers-and-more)
- Luck be a Landlord: [Wikipedia](https://en.wikipedia.org/wiki/Luck_Be_a_Landlord) · [Steam 토론](https://steamcommunity.com/app/1404850/discussions/0/3128289956321728971)
- Super Auto Pets: [wiki Glossary](https://superautopets.wiki.gg/wiki/Glossary) · [Hurt](https://superautopets.wiki.gg/wiki/Hurt_(Trigger)) · [The Basics](https://superautopets.wiki.gg/wiki/The_Basics) · [Steam 토론 (발동 순서)](https://steamcommunity.com/app/1714040/discussions/0/3198118348349750330)
- Brotato: [wiki Weapon class](https://brotato.wiki.spellsandguns.com/Weapon_class) · [Stats](https://brotato.wiki.spellsandguns.com/Stats) · [Patch 1.0.1.3](https://brotato.wiki.spellsandguns.com/Patch_1.0.1.3)
- Hades: [Fextralife Boons](https://hades.wiki.fextralife.com/Boons) · [Prima 듀오](https://primagames.com/tips/hades-what-are-duo-boons-how-get-duo-boons) · [Twinfinite 듀오](https://twinfinite.net/guides/hades-duo-boons-list-how-work/) · [Twinfinite Hades 2 듀오](https://twinfinite.net/guides/how-to-get-duo-boons-hades-2/)
- Ball x Pit: [Deltia's](https://deltiasgaming.com/?p=381498) · [PCGamesN](https://www.pcgamesn.com/ball-x-pit/evolutions-tier-list) · [AOL 리뷰](https://www.aol.com/articles/ball-x-pit-review-003153390.html)
- Mechabellum: [ProGameGuides](https://progameguides.com/mechabellum/mechabellum-tips-guide-reinforcements-research-points-specialists/) · [mbwiki 강화](https://mbwiki.dreamhaven.com/mechanics/unit-reinforcements)
- Slay the Spire · Peglin: [StS Relics List](https://slaythespire.wiki.gg/wiki/Relics_List) · [Peglin Relics](https://peglin.wiki.gg/wiki/Relics) · [Critical Peg](https://peglin.wiki.gg/wiki/Critical_Peg) · [Refresh Peg](https://peglin.wiki.gg/wiki/Refresh_Peg)
- Loop Hero: [PC Gamer](https://www.pcgamer.com/loop-hero-combos-cards-tile) · [Steam 토론](https://steamcommunity.com/app/1282730/discussions/0/3112522283873159052/?ctp=3)
- Dicey Dungeons: [Wikipedia](https://en.wikipedia.org/wiki/Dicey_Dungeons) · [Game Developer](https://gamedeveloper.com/design/witch-craft-how-i-dicey-dungeons-i-balances-chance-and-predictability)
- Nodebuster: [Mancunion](https://mancunion.com/2025/05/08/nodebuster-review-a-short-and-sweet-incremental-game/) · [IncrementalDB](https://www.incrementaldb.com/community/review/5808)
- Noita: [Trigger payload](https://noita.wiki.gg/wiki/Trigger_payload) · [Wand Mechanics](https://noita.wiki.gg/wiki/Guide:_Wand_Mechanics)
- 신작: [Backpack Brawl](https://apps.apple.com/us/app/backpack-brawl/id6479175676) · [RiftCraft](https://apps.apple.com/us/app/riftcraft-synergy-roguelike/id6744392381) · [RiftCraft 출시](https://www.pocketgamer.com/riftcraft/out-now/) · [ZakuzakuSlash](https://www.pocketgamer.com/zakuzakuslash/announcement) · [Nodes Survivors](https://vassago-labs.itch.io/nodes-survivors) · [Skigill](https://store.steampowered.com/app/3657180/Skigill/) · [SpellChain (다른 게임)](https://store.steampowered.com/app/3573120)
