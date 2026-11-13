import json,re,collections,difflib
exec(open('/home/claude/audit/vowelrule.py').read())
exec(open('checks2.py').read().split("U=[sk_u")[0])   # sk_u / sk_r / nu helpers
PUNCT='،۔؟!:؛"“”‘’\'(),.?;[]'
def utoks(u):
    u=nu(u)
    toks=re.findall(r'[\u0621-\u063a\u0641-\u064a\u066e-\u06d3\u06d5\u06fa-\u06ff\u0610-\u061a\u064b-\u065f\u0670\u200c]+|[^\s]',u)
    return toks
def is_word(t): return bool(re.match(r'[\u0621-\u063a\u0641-\u064a\u066e-\u06d3\u06d5]',t))
def canon(x): return re.sub(r'(.)\1+',r'\1',x.replace('d','r').replace('f','p'))
def skw(t): return canon(''.join(sk_u(t)))
def skr(t): return canon(''.join(sk_r(t)))
def score(a,b):
    if not a and not b: return 0.9
    if not a or not b: return 0.3 if (len(a)+len(b))<=1 else 0.0
    return difflib.SequenceMatcher(None,a,b,autojunk=False).ratio()
def align(uw,rw):
    """DP: 1:1, 2(urdu):1(roman), 1:2, skips. returns list of (i_urdu_list, j_roman_list, score)"""
    n,m=len(uw),len(rw); U=[skw(x) for x in uw]; R=[skr(x) for x in rw]
    NEG=-1e9; dp=[[NEG]*(m+1) for _ in range(n+1)]; bp=[[None]*(m+1) for _ in range(n+1)]; dp[0][0]=0
    G=-0.45
    for i in range(n+1):
        for j in range(m+1):
            v=dp[i][j]
            if v==NEG: continue
            cand=[]
            if i<n and j<m: cand.append((i+1,j+1,score(U[i],R[j])-0.5,'11'))
            if i+1<n and j<m: cand.append((i+2,j+1,score(U[i]+U[i+1],R[j])-0.55,'21'))
            if i<n and j+1<m: cand.append((i+1,j+2,score(U[i],R[j]+R[j+1])-0.55,'12'))
            if i<n: cand.append((i+1,j,G,'u'))
            if j<m: cand.append((i,j+1,G,'r'))
            for a,b,s,t in cand:
                if v+s>dp[a][b]: dp[a][b]=v+s; bp[a][b]=(i,j,t)
    out=[];i,j=n,m
    while (i,j)!=(0,0):
        pi,pj,t=bp[i][j]; out.append((list(range(pi,i)),list(range(pj,j)),t)); i,j=pi,pj
    return out[::-1]
d=json.load(open('/home/claude/audit/urdu_fixed.json'))
cands=collections.defaultdict(collections.Counter); per_token={}; split_c=collections.defaultdict(collections.Counter); merged=collections.defaultdict(list); izafa=collections.defaultdict(list)
types=collections.Counter()
for s in d:
    for a in s['ayat']:
        k=f"{s['surah']}:{a['ayah']}"
        ut=[t for t in utoks(a['urdu']) if is_word(t)]
        for t in ut: types[t]+=1
        rw=re.findall(r"[A-Za-z][A-Za-z']*",a['roman_urdu'])
        rw=[w.strip("'") for w in rw if w.strip("'")]
        res=align(ut,rw); tok=[None]*len(ut)
        last_u=-1
        for ui,rj,t in res:
            if t=='r' and rw[rj[0]].lower() in ('e','ae','ul','ush','us','ur','un','ud','ut','an','az','al') and last_u>=0:
                izafa[k].append([last_u,rw[rj[0]].lower()])
            if ui: last_u=ui[-1]
            if t=='11':
                sc=score(skw(ut[ui[0]]),skr(rw[rj[0]]))
                if sc>=0.7:
                    cands[ut[ui[0]]][rw[rj[0]]]+=1; tok[ui[0]]=rw[rj[0]]
            elif t=='21':
                r=rw[rj[0]]; u1,u2=ut[ui[0]],ut[ui[1]]; best=None
                for p in range(1,len(r)):
                    sc1=score(skw(u1),skr(r[:p])); sc2=score(skw(u2),skr(r[p:]))
                    tot=sc1+sc2+(0.5 if ok_shape(u1,r[:p]) else 0)+(0.5 if ok_shape(u2,r[p:]) else 0)
                    if best is None or tot>best[0]: best=(tot,p,sc1,sc2)
                if best and best[2]>=0.75 and best[3]>=0.75:
                    a1,a2=r[:best[1]],r[best[1]:]
                    split_c[u1][a1.lower()]+=1; split_c[u2][a2.lower()]+=1
                    tok[ui[0]]=a1; tok[ui[1]]=a2; merged[k].append(ui[0])
            elif t=='12':
                r=rw[rj[0]]+' '+rw[rj[1]]
                if score(skw(ut[ui[0]]),skr(r))>=0.75:
                    cands[ut[ui[0]]][r]+=1; tok[ui[0]]=r
        per_token[k]=tok
json.dump({'cands':{k:dict(v) for k,v in cands.items()},'split':{k:dict(v) for k,v in split_c.items()},'merged':merged,'izafa':izafa,'per_token':per_token,'types':types},open('align.json','w'),ensure_ascii=False)
cov=sum(c for t,c in types.items() if t in cands or t in split_c)/sum(types.values())
print('urdu word types',len(types),'tokens',sum(types.values()),'types with romanization',len(cands),'token coverage',round(cov,4))
miss=[(t,c) for t,c in types.most_common() if t not in cands and t not in split_c]
print('missing types',len(miss),miss[:40])
tokcov=sum(1 for v in per_token.values() for x in v if x)/sum(len(v) for v in per_token.values()); print('per-token aligned',round(tokcov,4))
