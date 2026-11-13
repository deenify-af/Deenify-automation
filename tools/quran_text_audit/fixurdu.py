import json,re,collections
d=json.load(open('/home/claude/deenify-automation/data/quran/quran_maududi.json'))
P=r'[،۔؟!:؛"“”()\[\]]'
def clean(t): return re.sub(P,'',t)
vocab=collections.Counter(clean(t) for s in d for a in s['ayat'] for t in a['urdu'].split())
HARAKAT=re.compile(r'[ً-ْ]')
def is_frag(t):
    c=clean(t)
    return len(c)==1 and c not in ('آ','و') and not HARAKAT.search(t)
def is_frag2(t):   # one letter + diacritic e.g. اُ / اِ
    c=clean(t); return len(c)==2 and c[1] in 'َُِ' and c[0] in 'ا'
log=[]
def fix(text,key):
    toks=text.split(' ')
    if all(len(clean(t))<=1 for t in toks if clean(t)):   # disjoint letters (Alif Lam Meem...) stay as written
        return text
    i=0
    while i<len(toks):
        t=toks[i]
        if not (is_frag(t) or is_frag2(t)):
            i+=1; continue
        opts=[]
        if i>0 and not re.search(P,toks[i-1][-1:]):
            p=toks[i-1]; opts.append((vocab[clean(p+t)],'prev',[p+t]))
            if len(clean(p))>1:   # "مگرا س" -> "مگر اس"
                opts.append((min(vocab[clean(p[:-1])],vocab[clean(p[-1]+t)]),'resplit',[p[:-1],p[-1]+t]))
        if i+1<len(toks) and not re.search(P,t[-1:]):
            n=toks[i+1]; opts.append((vocab[clean(t+n)],'next',[t+n]))
        opts=[o for o in opts if o[0]>=3]
        if not opts:
            log.append((key,t,'UNRESOLVED',' '.join(toks[max(0,i-2):i+3]))); i+=1; continue
        best=max(opts,key=lambda o:o[0])
        if best[1]=='next':
            log.append((key,t+' '+toks[i+1],' '.join(best[2]))); toks[i:i+2]=best[2]
        else:
            log.append((key,toks[i-1]+' '+t,' '.join(best[2]))); toks[i-1:i+1]=best[2]; i-=1
        i+=1
    return ' '.join(toks)
fixed=0
for s in d:
    for a in s['ayat']:
        k=f"{s['surah']}:{a['ayah']}"
        new=fix(a['urdu'],k)
        if new!=a['urdu']: fixed+=1; a['urdu']=new
print('ayat fixed',fixed,'repairs',sum(1 for x in log if x[2]!='UNRESOLVED'),'unresolved',sum(1 for x in log if x[2]=='UNRESOLVED'))
c=collections.Counter((x[1],x[2]) for x in log if x[2]!='UNRESOLVED')
for (o,n),v in c.most_common(): 
    if v<=2: print(v,o,'->',n)
print([x for x in log if x[2]=='UNRESOLVED'])
json.dump(log,open('urdu_space_fixes.json','w'),ensure_ascii=False,indent=0)
json.dump(d,open('urdu_fixed.json','w'),ensure_ascii=False,indent=1)
