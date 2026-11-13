import json,collections,re
from wordfreq import zipf_frequency
exec(open('align.py').read().split('d=json.load')[0])
exec(open('vowelrule.py').read())
def covers(t,w):
    # every word of a multi-word spelling must come from the Urdu word's own letters
    a=skw(t); b=skr(w.replace(' ',''))
    return abs(len(a)-len(b))<=1 and score(a,b)>=0.85
def ok_multi(t,w):
    ws=w.split(' ')
    if len(ws)==1: return ok_shape(t,w)
    if not covers(t,w): return False
    a=ok_shape(t[:1]+'ب',ws[0]+'b') if not u_start_vowel(t) else ws[0][:1].lower() in VOW
    b=(ws[-1][-1:].lower() in VOW+'nh') if u_end_vowel(t) else True
    return a and b
A=json.load(open('align.json')); D=json.load(open('dict.json'))
HING=set("to hai hain ho tha thi the thay main mein ki ka ke ko se par pe aur ya na nahin nahi jo woh wo yeh ye is us un in kya koi kuch sab hum tum aap use me bad dar bar mar sar pas man ban an or toh do de le lo ek bhi hi jab tab ab kab sun dil din pal hal haal bas kam".split())
def has_en(w):
    return any(x not in HING and len(x)>2 and zipf_frequency(x,'en')>=3.0 and zipf_frequency(x,'en')>zipf_frequency(x,'hi')+1 for x in re.findall(r"[a-z']+",w.lower()))
PARTICLES={'e','ae','ul','ush','us','ur','un','ud','ut','al','az','ul','o','wa','va'}
types=collections.Counter(A['types'])
CAN={}; caps={}; weak=[]
for t in set(A['cands'])|set(A['split']):
    c=collections.Counter(); capn=0; tot=0
    for src in (A['cands'].get(t,{}),A['split'].get(t,{})):
        for w,n in src.items():
            w2=re.sub(r"^(e|-)\s+","",w).strip(" -'")
            parts=w2.split()
            while len(parts)>1 and parts[-1].lower() in PARTICLES: parts=parts[:-1]
            while len(parts)>1 and parts[0].lower() in PARTICLES: parts=parts[1:]
            if len(parts)>1:   # drop English gloss words glued on by the alignment ("boseeda rotten")
                parts=[p for p in parts if not has_en(p)] or parts[:1]
                w2=' '.join(parts)
            if not w2: continue
            tot+=n; capn+= n if w2[:1].isupper() else 0
            c[w2.lower()]+=n
    ok=[(n,w) for w,n in c.items() if (len(w)>1 or len(t)==1) and score(skw(t),skr(w))>=0.8 and ok_multi(t,w)]
    if ok:
        CAN[t]=max(ok)[1]
    else:
        weak.append(t)
    caps[t]=capn/max(tot,1)
NOT_PROPER=set("rasool nabi insaan rasoolon insano suraj jinno chunanchey ba-khilaf musalmaano taaham faristaade chunke mazmoon bolo hashash ghatana chamakti phiriyo nasi murassasa laghviyat fauri taaney sher sochta sarkari zindon thakey toans tuff tajassus taar-kol badh-amani unnis insaano injir azwaj malika rabbani zabardast".split())
PROPER={t for t in CAN if caps[t]>=0.8 and CAN[t] not in NOT_PROPER}
json.dump({'canon':CAN,'proper':sorted(PROPER),'homo':D['homo'],'weak':weak},open('dict2.json','w'),ensure_ascii=False)
miss=[t for t,c in types.most_common() if t not in CAN]
print('dictionary entries',len(CAN),'need manual spelling',len(miss),'tokens',sum(types[t] for t in miss))
