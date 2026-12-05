# 서바이버 · 로그라이크 디펜스: 판이 덮일 때 어떻게 푸나 (12-06 리서치)

유저 (12-06): "디펜스류 로그라이크 게임들은 복잡해 보이는 느낌을 어떻게 풀고, 메인 무기가 잘 보여서 화력이 팍팍 나가는 걸 어떻게 전달하나".
웹 조사 (위키 · 패치 노트 · 플레이어 토론 · 개발 강연). **[출처]** 는 링크로 확인한 것, **[추정]** 은 판단. 개발사 1차 자료는 드물다.

## 다른 게임이 하는 것

| 기법 | 게임 | 출처 |
|---|---|---|
| 합성 · 진화하면 재료 무기가 빠진다 (그림 수가 준다) · 무기 6칸 + 패시브 6칸 | Vampire Survivors, Survivor.io, Ball x Pit | [VS 위키](https://vampire-survivors.fandom.com/wiki/Evolution) · [Survivor.io](https://www.bluestacks.com/blog/game-guides/survivor-io/sio-skills-evolution-guide-en.html) · [Ball x Pit](https://deltiasgaming.com/?p=381498) |
| 탄 · 폭발 투명도 설정 | Brotato (1.0.1.3), Soulstone Survivors (효과 보이기 슬라이더, 유저들은 10~25%) | [Brotato](https://brotato.wiki.spellsandguns.com/Patch_1.0.1.3) · [Soulstone 토론](https://steamcommunity.com/app/2066020/discussions/0/3591086730691827584) |
| 겹치면 옅게 해도 결국 진해진다 → 적 공격 표시는 맨 위에 | Soulstone 유저 지적 | 위 토론 |
| 개발사가 폭발 · 바닥 효과를 직접 줄임 | Deep Rock Galactic: Survivor Update 2 | [요약](https://dotesports.com/deep-rock-galactic/news/deep-rock-galactic-survivor-patch-notes-for-update-02) (원문 못 엶) |
| 중요한 것만 시끄럽게 (밝기 폭 = 눈길), 기본 공격이 너무 밝아 투명하게 고친 예 | League of Legends (장르 밖, 가장 체계적) | [Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/) · [VFX 가이드](https://nexus.leagueoflegends.com/en-us/2017/10/dev-leagues-vfx-style-guide/) |
| 피해 숫자 끄기 · 수 상한 | VS, Brotato, 소품 게임들 | [예](https://danmarchand.itch.io/dont-die-collect-loot/devlog/512934/minor-qol-damage-numbers) (신뢰 낮음) |
| 입자 대신 타격감 (히트스톱 · 넉백 · 반동 · 소리) · 탄을 크게 | Vlambeer (Nuclear Throne) | [강연 정리](https://gamedeveloper.com/design/vlambeer-co-founder-shares-advice-on-building-better-action-games) |

## 우리 판과 맞춰 보면 [추정]

잰 값 (`tools/meeting/clutter-count.ts`, 봇 판 6분): 판 위 물체 평균 37.5 · 많을 때 67, 무기 셋 (합친 몸 둘 · 군주 정령) 이 80%.

| 순서 | 할 일 | 우리 상태 |
|---|---|---|
| 1 | 무기마다 동시에 떠 있는 수 상한, 넘친 몫은 한 발 크기 · 피해로 | 스위치 있음 `RunConfig.actorCap` (상한 4: 37.5 → 15.5, 딜 그대로), 시안 `objcap`. 게임은 꺼짐 |
| 2 | 메인(합친) 무기와 보조 무기 단계: 보조는 작고 채도 · 밝기 낮게 (막으로 덮지 않고), 적 공격은 맨 위 | 시안 `readab` "합친 무기만" (크기만). 채도 · 밝기 낮추기는 아직 |
| 3 | 겹쳐도 진해지지 않게: 같은 무기 범위 원 · 장판은 한 층에 (더하기 대신 최댓값), 링은 얇고 빨리 옅게 | 선 ×0.5 시안 `readab`. 한 층 그리기는 아직 |
| 4 | 합치면 재료 무기 그림을 지운다 (성질은 작은 표시로만) | v4 한 몸이라 재료 자리는 안 보임. 재료 성질 그림 (상태 다리 · 실린 아이콘) 이 아직 많음 |
| 5 | 세기는 입자 대신 타격감으로, 숫자는 큰 것만 · 초당 상한 | 히트스톱 · 흔들림 있음 (punch). 메인 무기만 주는 건 아직. 작은 숫자는 모아 보이기만 |
| 덤 | 설정에 "효과 진하기" 슬라이더 | 없음 (넣기 쉬움) |
