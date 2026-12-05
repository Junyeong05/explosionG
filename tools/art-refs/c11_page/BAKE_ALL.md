# c11 무기 전부 굽기 (12-05, 게임에 넣기)

유저 12-05: "실제 게임에 적용하게 다른 무기들도 다 똑같이 만들어서 실제로 적용해 봐 볼까?"

목표: `style-map.json` 의 무기 307 하나하나를 **배정된 그림체**로 두 컷 굽는다.
- 카드 컷 → `docs/design/concept-art/c11/<그림체>/<id>.png` (`--set c11`)
- 판 컷 → `docs/design/concept-art/c11board/<그림체>/<id>.png` (`C11_CUT=board` + `--set c11board`)

이미 있는 판 컷 (64, 그림체마다 넷) 은 그대로 둔다.

## 무엇을 만드나

- 무기 정보: `tools/art-refs/c11_page/style-map.json` (`id` · `name` · `emoji` · `cat` · `style` · `why`). `why` 가 그 그림체로 무엇을 그릴지 한 줄이다.
- 게임 속 무기 설명: `src/data/chaos.ts` 의 `ARMS[id]` (`name` · `desc` · `cat` · `kind`). 판 위에서 날아가거나 걷는 것이면 그 모습 (옆모습 · 위에서 본 것) 으로.
- 모델: `tools/art-refs/c9_blender/samples_<그림체>.py` 의 `WEAPONS` 에 `id: (build, view, outline[, tilt])` 로 더한다.
  - 같은 파일의 4차 무기 넷 (BOARD 분기 포함) 을 먼저 읽고 결 · 비율 · 색 절제를 그대로 따른다.
  - 그림체 키트는 `style_<그림체>.py` (+ `_post.py`) 다.
  - `weapons.py` · `weapons_*.py` 에 c9 모델이 있는 무기는 그 모델을 그 그림체 키트로 구워 봐도 된다. 그림체 결이 안 살면 새로 만든다. 다른 그림체 samples 파일의 모델은 그 키트 전용이라 보통 안 맞는다.

## 굽기

Blender: `C:\Users\user\AppData\Local\Temp\claude\bc02e0eda3b666ea\fd30b24f-1655-493d-b3e0-441f211fa714\scratchpad\blender\blender-4.2.23-windows-x64\blender.exe`

```
cd tools/art-refs/c9_blender
py -3 -I run.py --blender <blender.exe> --work <나만의 폴더> --style <키> --set c11 --final <id …>
C11_CUT=board py -3 -I run.py --blender <blender.exe> --work <나만의 폴더>_b --style <키> --set c11board --final <id …>
```

- `--work` 는 묶음마다 다른 폴더를 쓴다. 여러 Blender 가 동시에 돈다.
- ukiyo · blueprint 는 `%TEMP%` 옆 파일로 설정을 넘긴다. 그래서 굽기 직후 post 를 바로 돌린다 (run.py 가 한다).

## 기준 (유저)

- 유아틱 · 동글동글 · 귀여움은 금지한다. 실사도 금지한다. 그 그림체 원래 매체처럼 보여야 한다.
- 판 컷은 28px 받침과 22px 유닛으로 쓴다. 덩어리 실루엣 하나로 읽혀야 하고, 잔 무늬는 덜어 낸다.
- 같은 그림체 안에서 무기끼리 실루엣과 주색이 겹치지 않게 한다.
- 무기 하나에 손을 오래 쓰지 않는다. 한 번 굽고 64px 로 줄여 보고, 크게 이상한 것만 한 번 더 고친다.

## 하지 말 것

- git commit · push 를 하지 않는다 (조정하는 세션이 한다).
- 다른 그림체 파일을 고치지 않는다. 공통 파일 (`rig.py` · `render_all.py` · `post.py`) 도 고치지 않는다. 꼭 필요하면 보고에 적는다.
- 내려받은 그림을 저장소에 넣지 않는다. 유료 API 를 쓰지 않는다.

## 12-05 25종으로 다시 (유저: "신규 9종까지 25개에 분배했으니 실제로 그려 봐")

- `style-map.json` 에 c12 의 옮김 98 을 넣었다. 옮긴 무기는 `from` 에 예전 그림체가 남아 있다. 이 무기들의 `why` 는 예전 그림체 기준이니, 새 그림체로 무엇을 그릴지는 `NEW_STYLES.md` 의 "받는 무기 무리" · "매체 · 결" 을 따른다.
- 새 9종 (`stencil` · `retrosf` · `palekh` · `natural` · `norse` · `deco` · `persian` · `papercut` · `tapestry`) 도 같은 굽기 명령이다 (`--style <키>`).
- `pending/` 에는 멈춘 굽기의 반쯤 된 모델이 있다 (`pen_a.py` · `popart_pop5.py` · `ukiyo_uk1.py`). 그 그림체를 맡으면 먼저 읽고, 쓸 만하면 `samples_<키>.py` 로 옮긴다.
- 노르드 목각: 샘플 넷 중 텍스처가 빠져 분홍 · 빈 면으로 나온 것이 있다 (유저 12-05). 굽기 전에 넷을 64px 로 보고 고친 뒤 다시 굽는다.

## 12-05 끝: 307 전부 (카드 · 판)

- 25종 배정 그대로 무기 307 두 컷이 다 있다. 전체 보기 `py -3 -I tools/art-refs/c11_page/gallery.py` → `docs/design/concept-art/c11/all.html` (틀 `gallery.tpl.html`), 올린 곳 https://claude.ai/artifact/WpkPwcwgUJGDHNrNZVNZVt (유저가 "다시" 누른 무기는 그 페이지 db `redo`).
- 알아 둘 점: 우키요에 `ground_pat` 는 `asanoha` · `seigaiha` 만. 노르드 `plank()` 룬 낱말은 `RUNES` 에 있는 글자만 (g · j · d 없음). 느와르 post 는 별색을 빛나는 화소에서 찾아서, 별색 화소가 없는 판 컷은 빨간 테가 된다.
- 노르드 "텍스처 빠짐" 은 철퇴구 쇠 (녹 섞인 분홍 얼룩 · 결 없는 면) 로 보고 `style_norse.py` 쇠 결을 고쳐 다시 구웠다.

## 12-05 다시 배정 (110 옮김, 유저 "이대로 그려")

- `style-map.json` = `remap/style-map.new.json`. 방법 · 표는 `remap/remap.md`. 무기마다 `why` 가 "무엇을 그리나 = 왜 이 그림체" 이고 `fit` (2 · 3) 이 있다.
- **그릴 것 = 무기 그 자체** (이름 · 설명 · 공격). 이모지가 다른 걸 가리켜도 이름을 따른다 (중력 폭탄 = 폭탄, 고래 아님). 그림을 보면 실제 공격이 떠올라야 한다 (`remap.md` 의 "기대하는 공격 → 실제 공격").
- 예전 그림체 폴더의 옛 그림은 지우지 않는다 (보기 페이지는 배정된 그림체 폴더만 읽는다).
- 픽셀은 12-05 새 방식 (`style_pixel.py` 가 재질 · 빛 · 깊이만, `style_pixel_post.py` 가 점을 찍음). 픽셀로 오는 무기는 `samples_pixel.py` 5차 무기들 (쌍권총 · 분열 폭탄 …) 을 본보기로.
