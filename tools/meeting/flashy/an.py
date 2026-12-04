import json, statistics as st
CAT={'hand':'손','gun':'총','turret':'포탑','summon':'소환','magic':'마법','trap':'함정','air':'하늘','charge':'돌격','sound':'음파','spinner':'회전체','field':'장판','ray':'광선','throw':'투척','swarm':'떼','spirit':'정령'}
out=[]
def load(lv):
    d=json.load(open(f'res-{lv}.json',encoding='utf-8')); b=d['base']
    f=[x for x in json.load(open(f'fused-{lv}.json',encoding='utf-8')) if 'err' not in x and not x.get('named') and not x['three']]
    for x in d['res']+f:
        x['c']=x['cover']-b['cover']; x['br']=x['bright']-b['bright']; x['f']=x['flick']-b['flick']
    ref={k:st.median([x[k] for x in f]) for k in ('c','br','f')}
    for x in d['res']+f:
        x['s']=(max(0,x['c'])/ref['c']+max(0,x['br'])/ref['br']+max(0,x['f'])/ref['f'])/3
    return {x['id']:x for x in d['res']}, f, ref
b1,f1,r1=load(1); b5,f5,r5=load(5)
ids=[i for i in b1 if b1[i]['cat']!='hand']
rows=sorted(ids,key=lambda i:-(b1[i]['s']+b5[i]['s']))
out.append(f"ref fused1+1 median lv1 {r1} lv5 {r5}")
out.append("fused 1+1 score median lv1 %.2f lv5 %.2f"%(st.median([x['s'] for x in f1]),st.median([x['s'] for x in f5])))
out.append("base score median lv1 %.2f lv5 %.2f"%(st.median([b1[i]['s'] for i in ids]),st.median([b5[i]['s'] for i in ids])))
for th in (1.0,0.7,0.5):
    out.append(f"base lv1>= {th}: {sum(b1[i]['s']>=th for i in ids)}  lv5>= {th}: {sum(b5[i]['s']>=th for i in ids)}")
out.append("rank|name|cat|kind|s1|s5|cov1%|cov5%|br5%|fl5%|kills1|kills5")
for k,i in enumerate(rows):
    a,c=b1[i],b5[i]
    out.append(f"{k+1}|{a['emoji']} {a['name']}|{CAT[a['cat']]}|{a['kind']}|{a['s']:.2f}|{c['s']:.2f}|{a['c']*100:.2f}|{c['c']*100:.2f}|{c['br']*100:.2f}|{c['f']*100:.2f}|{a['kills']}|{c['kills']}")
out.append("cat avg s5")
for cat in CAT:
    v=[b5[i]['s'] for i in ids if b5[i]['cat']==cat]
    if v: out.append(f"{CAT[cat]} n{len(v)} avg {st.mean(v):.2f} max {max(v):.2f}")
open('rank.txt','w',encoding='utf-8').write('\n'.join(out))
