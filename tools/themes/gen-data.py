# 떼어 낸 그림(.themes/*.png) → tools/showcase/pages/themes-data.ts (webp base64, 무기 id 로). 순서:
#   node tools/themes/extract.cjs hand gun arty summon spell trap air charge sonic spin zone beam throw swarm spirit
#   npx tsx tools/themes/arms-names.ts > .themes/arms.json
#   python3 tools/themes/gen-data.py && npm run showcase -- themes
# 떼어 낸 그림 → tools/showcase/pages/themes-data.ts (webp base64, 무기 id 로)
import json, re, base64, io
from PIL import Image
import os
S=os.path.join(os.getcwd(),'.themes')
m=json.load(open(S+'/manifest.json'))
arms=json.load(open(S+'/arms.json'))
THEMES={
 'hand':{'A':('사이버 의수','사이버펑크 망가'),'B':('무협 장법','수묵 무협 화보'),'C':('원소 주술','아르누보 장식화')},
 'gun':{'A':('택티컬 실총','세미 리얼 제품 렌더'),'B':('개척 시대 화기','동판화 에칭'),'C':('광선총','1950년대 펄프 SF')},
 'arty':{'A':('근대 야포','구성주의 포스터'),'B':('증기 포','스팀펑크 황동 렌더'),'C':('공성 병기','중세 채식 사본')},
 'summon':{'A':('동양 요괴','우키요에 목판'),'B':('서양 괴수','고딕 다크 판타지 잉크'),'C':('택티컬 애니','TV 애니 셀화')},
 'spell':{'A':('운명','타로 카드'),'B':('공간 연금술','천체도·연금술 도해'),'C':('환각','60년대 사이키델릭')},
 'trap':{'A':('군용 폭발물','야전 교범 도해'),'B':('유적의 덫','리뉴클레르 모험 만화'),'C':('가시 정원','래컴풍 동화 삽화')},
 'air':{'A':('2차대전 폭격','빈티지 항공 회화'),'B':('궤도 폭격','스페이스 에이지 그래픽'),'C':('뇌신','린파 금박 병풍')},
 'charge':{'A':('돌격 차량','세미 리얼 자동차 렌더'),'B':('짐승 떼','선사 동굴벽화'),'C':('서양 드래곤','판타지 유화')},
 'sonic':{'A':('록 스테이지','실크스크린 공연 포스터'),'B':('재즈 관악','재즈 레코드 커버'),'C':('범종·법고','단청')},
 'spin':{'A':('닌자 병기','흑칠 마키에'),'B':('신의 원반','인도 세밀화'),'C':('절삭 공구','16비트 픽셀 아트')},
 'zone':{'A':('화학 설비','산업 아이소메트릭'),'B':('성역과 저주','스테인드글라스'),'C':('땅의 장판','로우폴리')},
 'beam':{'A':('에너지 병기','블루프린트 설계도'),'B':('전기 실험실','표현주의 무성영화'),'C':('광학','보석 세공 렌더')},
 'throw':{'A':('수류탄','팝아트'),'B':('거리 투척','스텐실 그래피티'),'C':('북방 전사','바이킹 룬 목각')},
 'swarm':{'A':('곤충 표본','박물학 표본 도판'),'B':('밤의 날개','고딕 페이퍼컷'),'C':('물과 뱀','메소아메리카 코덱스')},
 'spirit':{'A':('기계 정령','제품 디자인 렌더'),'B':('석상 정령','고딕 성당 석조 조각'),'C':('원소 정령','수채 번짐')},
}
ALIAS={'지뢰':'지뢰밭','들소':'들소 떼','늑대':'늑대 무리','모기':'모기 떼','독나방':'독나방 떼','까마귀 떼':'까마귀 떼','박쥐':'박쥐 떼','칼새':'칼새 떼','피라냐':'피라냐 떼','해파리':'해파리 떼','뱀':'뱀 떼','수염 도끼':'도끼','룬 돌':'석상 투척'}
def norm(l):
    l=re.sub(r'\s*\(?(게임 크기|\d+px)\)?\s*$','',l).strip()
    return ALIAS.get(l,l)
# 오른쪽을 보는 그림 (나머지 옆모습은 왼쪽을 본다)
FACE_RIGHT={'폭격기','뱀 떼','천사','소악마'}
rows=[]; miss=[]
seen=set()
for f,v in sorted(m.items()):
    name=norm(v['label'])
    a=arms.get(name)
    if not a: miss.append((v['slug'],v['label'])); continue
    if a['id'] in seen: continue
    seen.add(a['id'])
    im=Image.open(S+'/'+f).convert('RGBA')
    bb=im.getbbox()
    if bb: im=im.crop(bb)
    im.thumbnail((128,128), Image.LANCZOS)
    buf=io.BytesIO(); im.save(buf,'WEBP',quality=88,method=6)
    rows.append(dict(id=a['id'],name=name,cat=a['cat'],slug=v['slug'],theme=v['theme'],w=im.width,h=im.height,face=(1 if name in FACE_RIGHT else -1),src='data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()))
out=['/** 12-01 갈래별 무기 테마 시안에서 떼어 낸 그림 (tools/themes/gen-data.py 가 만든다, 손으로 고치지 않는다) */',
 'export interface ThemeArt { id: string; name: string; cat: string; slug: string; theme: "A" | "B" | "C"; w: number; h: number; face: 1 | -1; src: string }',
 'export const THEME_NAMES: Record<string, Record<"A" | "B" | "C", [string, string]>> = '+json.dumps(THEMES,ensure_ascii=False)+';',
 'export const THEME_ART: ThemeArt[] = [']
for r in rows: out.append('  '+json.dumps(r,ensure_ascii=False)+',')
out.append('];')
open(os.path.join(os.getcwd(),'tools/showcase/pages/themes-data.ts'),'w').write('\n'.join(out)+'\n')
size=sum(len(r['src']) for r in rows)
print(len(rows),'sprites', round(size/1024),'KB', 'miss:',miss)
