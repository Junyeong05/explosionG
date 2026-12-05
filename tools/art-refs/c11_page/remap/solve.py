import json, sys, collections
MAP = json.load(open(r'C:/Users/user/Desktop/projects/explosion-design/tools/art-refs/c11_page/style-map.json', encoding='utf-8'))
STYLES = ['ukiyo','sumi','dancheong','oil','pen','greek','glass','pixel','gameicon','noir','poster','popart','blueprint','codex','egypt','nouveau','stencil','retrosf','palekh','natural','norse','deco','persian','papercut','tapestry']
MOVING = {'charge','swarm','summon'}
def parse():
    D = {}
    for line in open('data.txt', encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip(): continue
        wid, subj, act, cands = line.split('|', 3)
        cs = []
        for c in cands.split(';'):
            c = c.strip()
            if not c: continue
            st, sc, rest = c.split(':', 2)
            bang = sc.endswith('!'); sc = int(sc.rstrip('!'))
            reason, _, exp = rest.partition('>')
            assert st in STYLES, (wid, st)
            cs.append(dict(st=st, sc=sc, bang=bang, reason=reason.strip(), exp=exp.strip()))
        D[wid] = dict(subj=subj, act=act, cands=cs)
    return D
D = parse()
for line in open('extra.txt', encoding='utf-8'):
    line=line.rstrip(chr(10))
    if not line.strip(): continue
    wid, cands = line.split('|',1)
    for c in cands.split(';'):
        c=c.strip()
        st, sc, rest = c.split(':',2)
        bang=sc.endswith('!'); sc=int(sc.rstrip('!'))
        reason,_,exp=rest.partition('>')
        L=D[wid]['cands']
        L[:]=[x for x in L if x['st']!=st]
        L.append(dict(st=st,sc=sc,bang=bang,reason=reason.strip(),exp=exp.strip()))
cur = {m['id']: m for m in MAP}
assert set(D) == set(cur), (set(cur) - set(D), set(D) - set(cur))
# 기대 공격 기준: 박물학 도판(가만히 선 표본)은 달리고 떼 짓는 무기엔 2 까지
for m in MAP:
    for c in D[m['id']]['cands']:
        if c['st'] == 'natural' and m['cat'] in MOVING and c['sc'] > 2:
            c['sc'] = 2; c['bang'] = False; c['capped'] = True
    if not any(c['st'] == m['style'] for c in D[m['id']]['cands']):
        print('no current score', m['id'], m['style'])
STAY = int(sys.argv[1]) if len(sys.argv) > 1 else 12
BANG = int(sys.argv[2]) if len(sys.argv) > 2 else 10
S3 = int(sys.argv[5]) if len(sys.argv)>5 else 10
LOCK={}
import os
if os.path.exists('lock.txt'):
    for l in open('lock.txt',encoding='utf-8'):
        if l.strip(): k,v=l.split(); LOCK[k]=v
if os.environ.get('LOCK3'):
    for m in MAP:
        cs=D[m['id']]['cands']
        c0=[c for c in cs if c['st']==m['style']]
        if c0 and c0[0]['sc']==3 and not any(c['bang'] for c in cs) and m['id'] not in LOCK and m['id'] not in os.environ.get('FREE','').split(','):
            LOCK[m['id']]=m['style']
SHOW = int(os.environ.get('SHOW','0'))
LO, HI = int(sys.argv[3]) if len(sys.argv)>3 else 8, int(sys.argv[4]) if len(sys.argv)>4 else 16
def util(m, c):
    u = c['sc'] * 10
    if c['st'] == m['style'] and c['sc'] >= 2: u += STAY + (S3 if c['sc'] == 3 else 0) + (SHOW if m.get('showcase') else 0)
    if c['bang']: u += BANG
    if c['sc'] < 2: u -= 1000
    return u
GROUPS=[]
for line in open('groups.txt',encoding='utf-8'):
    if not line.strip(): continue
    h, ids = line.split(':'); name, cap = h.split(); GROUPS.append((name,int(cap),ids.split()))
GOF={}
for gi,(name,cap,ids) in enumerate(GROUPS):
    for i in ids:
        assert i not in GOF, i
        GOF[i]=gi
N_W=len(MAP); S=0; W0=1; T0=W0+N_W; NG=len(GROUPS)*len(STYLES); G0=T0+len(STYLES); SINK=G0+NG; NN=SINK+1
G=[[] for _ in range(NN)]
def add(u,v,cap,cost):
    G[u].append([v,cap,cost,len(G[v])]); G[v].append([u,0,-cost,len(G[u])-1])
for gi,(name,cap,ids) in enumerate(GROUPS):
    for k in range(len(STYLES)):
        add(G0+gi*len(STYLES)+k, T0+k, cap, 0)
for i,m in enumerate(MAP):
    add(S,W0+i,1,0)
    for c in D[m['id']]['cands']:
        if m['id'] in LOCK and c['st']!=LOCK[m['id']]: continue
        k=STYLES.index(c['st'])
        tgt = G0+GOF[m['id']]*len(STYLES)+k if m['id'] in GOF else T0+k
        add(W0+i,tgt,1,-util(m,c))
for k in range(len(STYLES)):
    add(T0+k,SINK,LO,-100000); add(T0+k,SINK,HI-LO,0)
flow=0
while True:
    dist=[float('inf')]*NN; inq=[False]*NN; prev=[None]*NN
    dist[S]=0; q=collections.deque([S])
    while q:
        u=q.popleft(); inq[u]=False
        for ei,e in enumerate(G[u]):
            if e[1]>0 and dist[u]+e[2]<dist[e[0]]:
                dist[e[0]]=dist[u]+e[2]; prev[e[0]]=(u,ei)
                if not inq[e[0]]: inq[e[0]]=True; q.append(e[0])
    if dist[SINK]==float('inf'): break
    v=SINK
    while v!=S:
        u,ei=prev[v]; e=G[u][ei]; e[1]-=1; G[v][e[3]][1]+=1; v=u
    flow+=1
assign={}
for i,m in enumerate(MAP):
    for e in G[W0+i]:
        if e[0]!=S and e[1]==0:
            t=e[0]
            k=(t-T0) if t<G0 else (t-G0)%len(STYLES)
            assign[m['id']]=STYLES[k]
print('flow', flow, len(assign))
cnt = collections.Counter(assign.values())
print({s: cnt[s] for s in STYLES})
moved = [m for m in MAP if assign[m['id']] != m['style']]
print('moved', len(moved))
fits = collections.Counter(next(c['sc'] for c in D[m['id']]['cands'] if c['st'] == assign[m['id']]) for m in MAP)
print('fits', fits)
json.dump(assign, open('assign.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for m in moved:
    c = next(c for c in D[m['id']]['cands'] if c['st'] == assign[m['id']])
    o = next(c for c in D[m['id']]['cands'] if c['st'] == m['style'])
    print(f"{m['name']}\t{m['style']}({o['sc']}) -> {assign[m['id']]}({c['sc']}{'!' if c['bang'] else ''})")
