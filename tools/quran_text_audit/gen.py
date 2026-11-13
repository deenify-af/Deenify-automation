import json,re,collections
exec(open('align.py').read().split('d=json.load')[0])
exec(open('manual_dict.py').read())
exec(open('vowelrule.py').read())
A=json.load(open('align.json')); D=json.load(open('dict2.json'))
CAN=dict(D['canon']); CAN.update(M)
for t,w in list(CAN.items()):
    ws=w.split(' ')
    if len(ws)>1:
        ws=[x for x in ws if x not in ('a','an','the','of')] or ws[:1]
        CAN[t]=' '.join(ws)
PROPER=set(D['proper'])|{"سینا","سیناء","یعقوب","یحیی","اسحاق","اسحاق","الیسع","میکائیل","یثرب","کہف","الایکہ","حی","یس","دارالاسلام","بحیرہ","حام","ل","ص","ع","ق","ک"}
HOMO=set(D['homo'])|{'تو','ہوں','بھلا','قسمیں','گن','عالم','رو','بیچ','بہ','کہیں','گھر'}
OBL={'معاملہ','ذریعہ','طریقہ','مقابلہ','موقع','واقعہ','ذمہ','فتنہ','زمانہ','فدیہ','دھوکہ'}
HOMO|=OBL
POSTP={'کے','کی','کا','میں','سے','پر','کو','تک','والے','والوں','ہی','بھی'}
# canonical spelling inside each reading of a homograph, e.g. اس -> {'is':'is','us':'us'}
def variants(t):
    c=collections.Counter()
    for src in (A['cands'].get(t,{}),A['split'].get(t,{})):
        for w,n in src.items(): c[w.lower().strip(" -'")]+=n
    return c
PUN={'،':',','۔':'.','؟':'?','؛':';','٪':'%','٫':'.','٬':','}
DIG=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')
d=json.load(open('urdu_fixed.json'))
review=[]; pairs={}
CLAUSE_START={'اور','کہ','تو','مگر','بلکہ','اب','پس','لہذا','اگر','جب','پھر','یا','کیونکہ','حالانکہ','چنانچہ','لیکن','اے','بے','شک','ہاں','نہیں'}
I_NEXT={'نے','تو','بھی','ہی','ہوں','تھا','تھی','خود','کہتا','کہتی','جانتا','دیکھ','ڈرتا','چاہتا','اپنے','اپنی','تمہیں','تم','تجھے','آپ','کوئی','پناہ','نہیں','نہ','ضرور','یقینا','اس','ان','تیرے','تیری','اللہ','عنقریب','ابھی','کہہ','کیا','تمہارے'}
SPEECH={'کہا','کہو','فرمایا','بولا','بولے','کہتا','کہتے','کہنے','عرض','پکارا'}
NUM={'دو','تین','چار','پانچ','چھ','سات','آٹھ','نو','ایک'}
# (ayah, word, previous word, next word) -> reading, from reading each case in context
OVERRIDE={('3:195','میں','قصور','معاف'):'main',('11:54','میں','سے','بیزار'):'main',('26:82','میں','سے','امید'):'main',
 ('26:216','میں','سے','بری'):'main',('28:24','میں','دے','اس'):'main',('60:1','میں','کو','خوب'):'main',('109:3','میں','عبادت','کرتا'):'main',
 ('51:56','جن','نے','اور'):'jinn',('55:18','جن','اے','و'):'jinn',('10:68','کیا','آخر','دلیل'):'kya',('56:9','کیا','کا','ٹھکانا'):'kya',
 ('14:23','اس','بخلاف','کے'):'is',('48:28','اس','اور','حقیقت'):'is',('11:47','اس','ہوں','سے'):'is',('44:20','اس','ہوں','سے'):'is',
 ('58:3','اس','ہوگا','سے'):'is',('3:164','اس','حالانکہ','سے'):'is',('10:91','اس','حالانکہ','سے'):'is',('46:12','اس','حالانکہ','سے'):'is',
 ('62:2','اس','حالانکہ','سے'):'is',('12:83','کیا','گا','بعید'):'kya',('13:31','کیا','اور','ہو'):'kya',('9:24','کیا','نہیں','کرتا'):'kiya',
 ('7:179','جن','سے','اور'):'jinn',('24:61','تو','کرو','اپنے'):'to',('9:85','اسی','کو','دنیا'):'isi',('24:61','اس','پاکیزہ','طرح'):'is',
 ('13:31','اس','لگتے','طرح'):'is',('7:123','اس','نے','دارالسلطنت'):'is',('5:82','اس','یہ','وجہ'):'is',('12:83','اس','اچھا','پر'):'is',('12:111','اس','کتابیں','سے'):'is',('11:76','اس','ابراہیم','سے'):'is'}
def guess(t,words,i,toks,k=None):
    prev=words[i-1] if i>0 else None; nxt=words[i+1] if i+1<len(words) else None
    if (k,t,prev,nxt) in OVERRIDE: return OVERRIDE[(k,t,prev,nxt)]
    if t=='میں':
        if nxt=='نے' or prev is None or prev in CLAUSE_START or prev in SPEECH or prev in {'ہے','ہیں','تھا','تھے','کاش','نہ'}: return 'main'
        return 'mein'
    if t=='تو':
        return 'tu' if nxt in {'نے','ہی','ہمیں','مجھے','ہے','نہیں','کون','اپنے','بڑا'} else 'to'
    if t=='ان' and nxt and nxt.startswith('شاء'): return 'in'
    if t=='ہوں': return 'hoon' if prev and prev[-1]=='ا' else 'hon'
    if t in OBL:
        v=variants(t); want='e' if nxt in POSTP else 'a'
        c=[(n,x) for x,n in v.items() if ' ' not in x and x.endswith(want)]
        return max(c)[1] if c else CAN[t]
    if t=='کیا':
        if nxt in {'ہے','تھا','تھی','تھے','ہیں','گیا','گئی','گئے','جائے','جاتا','جا','ہو','ہوا','جائے','کرتے','کرو','جن','اور','،'}: return 'kiya'
        if prev is None or prev in CLAUSE_START or prev in SPEECH: return 'kya'
        return 'kiya'
    if t=='سو' and prev in NUM: return 'sau'
    return CAN[t]
def cls(w):
    w=w.lower().replace('-','').replace("'",'')
    for a,b in [('ee','i'),('oo','u'),('ey','e'),('ay','e'),('ai','e'),('ae','e'),('ou','o'),('au','o'),('aa','a'),('ii','i'),('uu','u'),('ia','ya'),('y','')]: w=w.replace(a,b)
    return ''.join(c for c in w if c in 'aeiou')
out={}
for s in d:
    for a in s['ayat']:
        k=f"{s['surah']}:{a['ayah']}"
        toks=utoks(a['urdu']); words=[t for t in toks if is_word(t)]
        pt=A['per_token'].get(k) or [None]*len(words)
        if len(pt)!=len(words): pt=[None]*len(words)
        parts=[]; wi=0
        for t in toks:
            if is_word(t):
                w=CAN[t]
                if t in HOMO:
                    r=pt[wi]
                    if t=='ان' and wi+1<len(words) and words[wi+1].startswith('شاء'): r='in'
                    if r:
                        cand=[x for x in r.lower().replace('-',' ').split() if ok_shape(t,x) and score(skw(t),skr(x))>=0.6]
                        r=max(cand,key=lambda x:score(skw(t),skr(x))) if cand else None
                    if r:
                        v=variants(t); same=[(n,x) for x,n in v.items() if cls(x)==cls(r) and ' ' not in x and ok_shape(t,x)]
                        w=max(same)[1] if same else r
                    else:
                        w=guess(t,words,wi,toks,k)
                        review.append((k,t,w,' '.join(words[max(0,wi-3):wi+4])))
                if ' ' in w and w.lower().startswith('na ') and t.startswith('نا'): w=w[:2]+'-'+w[3:]   # ناحق -> na-haqq
                if t=='سو' and w in ('saw','so') and wi+1<len(words) and words[wi+1] in ('آدمی','برس','سال','دانے','بالیں'): w='sau'
                if t=='بیچ' and w=='beach': w='beech'
                if t=='طور':   # Mount Toor, except the phrase "طور پر" (= taur par, "as / in the manner of")
                    nx=words[wi+1] if wi+1<len(words) else ''
                    w='taur' if nx=='پر' else ('Toor-e' if nx.startswith('سینا') else 'Toor')
                if t in PROPER: w=' '.join(x[:1].upper()+x[1:] for x in w.split(' '))
                raw=(pt[wi] or '').lower()
                m=re.search(r'^\S+\se$',raw)
                if m and ' ' not in w and wi+1<len(words) and is_word(toks[toks.index(t)+1] if toks.index(t)+1<len(toks) else ''): w=w+'-e'
                parts.append(('w',w)); pairs.setdefault(k,[]).append((t,w)); wi+=1
            else:
                parts.append(('p',PUN.get(t,t).translate(DIG)))
        # join: no space before closing punctuation, none after opening bracket
        txt=''
        for typ,v in parts:
            if typ=='p' and v.isdigit():
                txt=(txt.rstrip() if re.search(r'\d\s*$',txt) else txt)+v+' '
            elif typ=='p' and v in ',.?!;:)]”’' : txt=txt.rstrip()+v+' '
            elif typ=='p' and v in '([“‘': txt+=v
            elif typ=='p' and v=='"':
                txt+=v if txt.count('"')%2==0 else ''
                if txt.count('"')%2==0: txt=txt.rstrip()+'" '
            else: txt+=v+' '
        txt=re.sub(r'\s+',' ',txt).strip()
        txt=re.sub(r'-e (?=\w)','-e-',txt)
        # sentence case
        txt=re.sub(r'(^|[.?!]\s+|[.?!:,]\s*["“‘]\s*|^["“‘(]\s*)([a-z])',lambda m:m.group(1)+m.group(2).upper(),txt)
        out[k]=txt
json.dump(out,open('hinglish_new.json','w'),ensure_ascii=False,indent=0)
json.dump(review,open('homograph_review.json','w'),ensure_ascii=False,indent=0)
json.dump(pairs,open('pairs.json','w'),ensure_ascii=False)
print('ayat',len(out),'homograph tokens without a quran.com reading',len(review), collections.Counter(r[1] for r in review).most_common(20))
