# c9 AI 샘플을 ChatGPT 에서 손으로 뽑기 위한 프롬프트 페이지 (API 대신)
#   python -I tools/art-refs/c9_prompts.py <출력 html>
import html, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from c9_ai import BASE, W

CATS = [
  ('총', [('arm_shotgun', '산탄총'), ('arm_sniper', '저격총'), ('arm_minigun', '미니건'), ('arm_rocket', '로켓 런처'), ('arm_crossbow', '석궁')]),
  ('공중', [('arm_a_bomber', '폭격기'), ('arm_satellite', '위성 레이저'), ('arm_volcano', '화산'), ('arm_eagle', '독수리'), ('arm_a_anchor', '닻 낙하')]),
  ('돌격', [('arm_knight', '기사단'), ('arm_rhino', '코뿔소'), ('arm_train', '폭주 기관차'), ('arm_c_bikers', '폭주족'), ('arm_c_dozer', '불도저')]),
  ('소환수', [('arm_robot', '전투 로봇'), ('arm_bear', '전투 곰'), ('arm_su_wolf', '늑대 무리'), ('arm_su_crab', '강철 게'), ('arm_su_kangaroo', '파쇄 골렘')]),
]
TAIL = ' Square 1:1 image, PNG with a fully transparent background.'

def main():
    data = []
    for cat, items in CATS:
        data.append({'cat': cat, 'items': [{'id': wid, 'name': name, 'flavor': W[wid][2],
                                             'prompt': BASE.format(what=W[wid][0], view=W[wid][1], flavor=W[wid][2]) + TAIL} for wid, name in items]})
    tpl = open(os.path.join(os.path.dirname(__file__), 'c9_prompts.tpl.html'), encoding='utf-8').read()
    open(sys.argv[1], 'w', encoding='utf-8').write(tpl.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False)))
    print('ok', sum(len(c['items']) for c in data))


if __name__ == '__main__':
    main()
