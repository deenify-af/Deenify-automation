import json,re,collections
d=json.load(open('urdu_fixed.json'))
P=r'[،۔؟!:؛"“”()\[\]]'
def clean(t): return re.sub(P,'',t)
def V(): return collections.Counter(clean(t) for s in d for a in s['ayat'] for t in a['urdu'].split())
vocab=V()
HARAKAT=re.compile(r'[ً-ْ]')
log=[]
for s in d:
    for a in s['ayat']:
        k=f"{s['surah']}:{a['ayah']}"
        toks=a['urdu'].split(' ')
        if all(len(clean(t))<=1 for t in toks if clean(t)): continue
        i=0
        while i<len(toks)-1:
            x,y=toks[i],toks[i+1]; cx,cy=clean(x),clean(y)
            if not cx or not cy or re.search(P,x[-1:]) or re.search(P,y[:1]) or HARAKAT.search(x+y):
                i+=1; continue
            rare=min(vocab[cx],vocab[cy])<=2
            if not rare: i+=1; continue
            opts=[]
            j=cx+cy; opts.append(((vocab[j],),'join',[x+y]))
            if len(cy)>1: opts.append(((vocab[cx+cy[0]],vocab[cy[1:]]),'left',[x+y[0],y[1:]]))
            if len(cx)>1: opts.append(((vocab[cx[:-1]],vocab[cx[-1]+cy]),'right',[x[:-1],x[-1]+y]))
            good=[o for o in opts if min(o[0])>=5]
            if good:
                best=max(good,key=lambda o:min(o[0]))
                log.append((k,x+' '+y,' '.join(best[2]),best[1])); toks[i:i+2]=best[2]
            i+=1
        a['urdu']=' '.join(toks)
print('repairs',len(log))
for x in log: print(x)
json.dump(log,open('urdu_fixes_pass2.json','w'),ensure_ascii=False,indent=0)
json.dump(d,open('urdu_fixed2.json','w'),ensure_ascii=False,indent=1)
