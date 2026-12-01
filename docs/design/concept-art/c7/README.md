# 화풍별 실제 게임 샘플 (2026-12-01)

[무기 그림체 배정](../../art-assign.md)의 화풍 34가지마다 무기 다섯쯤을 그 화풍으로 그려 실제 게임 판에 끼웠다.
미리보기: https://claude.ai/artifact/FWvsW7uYPa1HvxcUgGfuyq (`npm run showcase -- styles-live`)

- 그림 162개 = 새로 그린 SVG 123 + 지난 테마 시안(c6) 그림 39 (페이지에서 흐린 이름)
- 화풍 33개는 판 카드 하나씩 (무기 3레벨, 실제 World + Renderer). 페인터리 3D 는 손공격(주먹 · 발차기 · 장풍)이라 판 위에 그림이 안 나와 확대 그림만
- 묶음(서양 회화 · 동양화 · 카툰 · 유사실사 · 평면 · 픽셀 · 종이)마다 확대 그림 표 + 판 카드. 위 단추로 그림 둘레 테두리 켜고 끄기

## 파일

| 파일 | 무엇 |
| --- | --- |
| `pick.py` · `pick.json` | 화풍마다 고른 무기와 그릴 것 (`R` = c6 그림 다시 씀) |
| `brief.md` | 그리는 기준 (판 위 28px 받침 · 40px 에서도 화풍 표시가 남게 · 오른쪽을 봄 · 바탕 없음) |
| `briefs/A1~A6.md` | 그린 몫 여섯 (화풍 · 무기 · 게임에서 어떻게 쓰이나 · 그릴 것) |
| `<화풍 slug>/<무기 id>.svg` | 그림 원본 123개 |

## 다시 만들기

```bash
node tools/art-refs/sprites.cjs docs/design/concept-art/c7 <PNG 폴더>
python3 tools/art-refs/gen_styles_data.py docs/design/concept-art/c7/pick.json <PNG 폴더>
npm run showcase -- styles-live
```

`sprites.cjs` 가 SVG 를 긴 변 192px 투명 PNG 로, `gen_styles_data.py` 가 PNG + c6 그림을 `tools/showcase/pages/styles-data.ts` 로 묶는다.

## 판 위에서 본 것

- 잘 읽힘: 굵은 윤곽 + 평면 색 쪽 (우키요에 · 코믹 페인터리 · 고무호스 카툰 · 플래시 카툰 · 카툰 디펜스 · 픽셀 넷 · 도형 서바이버 · 미니멀 로우폴리)
- 받침에서는 되지만 판 위에선 약함: 유화 · 수채 · 동양 반실사 · 세미 리얼 (판 위 20~30px 에서 얼룩이 됨, 카드 · 도감 쪽)
- 어두운 그림체(다크 판타지 · 고딕 잉크 · 홀로우 나이트 · 실루엣)는 밝은 테두리나 밝은 면이 있어야 검정 바탕에서 산다. 테두리 단추로 비교
- 수채는 종이 조각을 깔아 가장자리를 살렸다. 셀 애니는 40px 에서 플래시 카툰과 비슷해진다. 밀리터리 곡사포는 40px 에서 어둡다
- 주문(HD-2D)은 효과로만 싸워서 판 위에 그림이 안 나온다. 받침 · 카드에서만 보인다
