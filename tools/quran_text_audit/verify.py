import json,re,collections,random
from wordfreq import zipf_frequency
exec(open('align.py').read().split('d=json.load')[0]); exec(open('vowelrule.py').read())
H=json.load(open('hinglish_new.json')); P=json.load(open('pairs.json')); d=json.load(open('urdu_fixed.json'))
orig={f"{s['surah']}:{a['ayah']}":a['roman_urdu'] for s in json.load(open('/home/claude/audit/orig_qurancom.json')) for a in s['ayat']}
U={f"{s['surah']}:{a['ayah']}":a['urdu'] for s in d for a in s['ayat']}
HOMO=set(json.load(open('dict2.json'))['homo'])|{'تو','ہوں','بھلا','قسمیں','گن','عالم','رو','بیچ','بہ','کہیں','گھر','طور','معاملہ','ذریعہ','طریقہ','مقابلہ','موقع','واقعہ','ذمہ','فتنہ','زمانہ','فدیہ','دھوکہ'}
R={}
def rep(name,bad,total): R[name]=(len(bad),total,bad[:12]); print(f"{'PASS' if not bad else 'FAIL'}  {name}: {len(bad)} problem(s) in {total}")
# 1 complete
rep('1 every ayah has Hinglish',[k for k in U if not H.get(k,'').strip()],len(U))
# 2 one Hinglish word for every Urdu word
bad=[k for k in U if len(P.get(k,[]))!=len([t for t in utoks(U[k]) if is_word(t)])]
rep('2 one Hinglish word per Urdu word',bad,len(U))
# 3 letters match, word by word
REVIEWED3={'اسحاق','اصحاب','انبیا','انبیاء','مسحور','چاہییں'}   # read by hand: ح/ص silent or assimilated (انبیا = ambiya)
bad=[(k,t,w,round(score(skw(t),skr(w)),2)) for k,v in P.items() for t,w in v if len(skw(t))>=2 and score(skw(t),skr(w))<0.6 and t not in REVIEWED3]
rep('3 consonants match the Urdu word',bad,sum(len(v) for v in P.values()))
# 4 vowel shape
REVIEWED4={'فی','محو'}   # fil-waqe, mehv: read by hand
bad=[(k,t,w) for k,v in P.items() for t,w in v if ' ' not in w and '-' not in w and len(t)>1 and not ok_shape(t,w) and t not in REVIEWED4]
rep('4 word starts/ends with a vowel where the Urdu does',bad,sum(len(v) for v in P.values()))
# 5 negation, word by word
NEG={'نہ':{'na'},'نہیں':{'nahin','nahi'},'مت':{'mat'},'نا':{'na'}}   # نا = the prefix na- (na-farmani)
bad=[(k,t,w) for k,v in P.items() for t,w in v if t in NEG and w.lower() not in NEG[t]]
bad+=[(k,'(extra negation)',w) for k,v in P.items() for t,w in v if t not in NEG and not t.startswith('نا') and any(x in ('na','nahin','nahi','mat') for x in re.split(r'[\s-]',w.lower()))]
rep('5 every negation kept, none added',bad,sum(1 for v in P.values() for t,w in v if t in NEG))
# 6 names
NAMES={'اللہ':'Allah','موسی':'Moosa','عیسی':'Isa','ابراہیم':'Ibrahim','نوح':'Nooh','مریم':'Maryam','فرعون':'Firoun','یوسف':'Yusuf','آدم':'Adam','محمد':'Muhammad','داؤد':'Dawood','سلیمان':'Sulaiman','ہارون':'Haroon','لوط':'Lut','اسماعیل':'Ismail','یعقوب':'Yaqoob','یونس':'Yunus','ابلیس':'Iblis','جبریل':'Jibrael'}
seen=collections.defaultdict(collections.Counter)
for v in P.values():
    for t,w in v:
        if t in NAMES: seen[t][w]+=1
bad=[(t,dict(c)) for t,c in seen.items() if len(c)>1 or not list(c)[0][:1].isupper()]
rep('6 names spelled one way and capitalised',bad,len(seen))
print('   names:',{t:list(c)[0] for t,c in seen.items()})
# 7 numbers
bad=[k for k in U if re.findall(r'\d+',U[k].translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹','0123456789')))!=re.findall(r'\d+',H[k])]
rep('7 numbers identical',bad,len(U))
# 8 no English
HING=set("to hai hain ho tha thi the thay main mein ki ka ke ko se par pe aur ya na nahin nahi jo woh wo yeh ye is us un in kya koi kuch sab hum tum aap use me bad dar bar mar sar pas man ban an or toh do de le lo ek bhi hi jab tab ab kab sun dil din pal hal haal bas kam rang jaan dam sang tan war pal chal mat sat nek bura bure same fan hum log ilm amal tab rah raah hans karo deen aam saal sabr asal hal man dum saaf kaam gaya gayi khud".split())
def en(w): 
    w=w.lower().strip("'")
    return len(w)>2 and w not in HING and zipf_frequency(w,'en')>=3.5 and zipf_frequency(w,'en')>zipf_frequency(w,'hi')+1.5
bad=[(k,t,w) for k,v in P.items() for t,w in v for x in w.split() if en(x)]
REVIEWED8={'tang','jun','gun','milk','hon','jin','muhammad','ibrahim','quran','kin','door','israel','thin','mil','ada','dana','mile','jung','tar','isa','adam','teen','tai','bach','gin','lena','ins','lag','kai','pee','kara','lana','danish','tel','para','josh','pas-e','tara','been','pat','por','banana','past','haul','gal','pardon','arab','mast','chain','umm','atlas','imam','soon','mad','rag-e','mas','sake','bees','jamal','tar-o','ala','gosh','ya-seen','quran-e','zach','tip','ahmed','noon','reg'}  # Hinglish words / names that are also English words, read by hand
bad=[(k,t,w) for k,t,w in bad if any(en(x) and x.lower() not in REVIEWED8 for x in w.split())]
cnt=collections.Counter((t,w) for k,t,w in bad)
rep('8 no English words',[f"{t}={w} x{n}" for (t,w),n in cnt.most_common()],sum(len(v) for v in P.values()))
# 9 consistency
sp=collections.defaultdict(collections.Counter)
for v in P.values():
    for t,w in v:
        if t not in HOMO: sp[t][w.lower().split('-')[0]]+=1
bad=[(t,dict(c)) for t,c in sp.items() if len(c)>1]
rep('9 same Urdu word, same spelling (except context words like is/us)',bad,len(sp))
# 10 brackets and quotes
bad=[k for k in U if U[k].count('(')!=H[k].count('(') or U[k].count(')')!=H[k].count(')')]
rep('10 brackets match the Urdu',bad,len(U))
# 11 no extra words hidden inside a spelling
bad=[(k,t,w) for k,v in P.items() for t,w in v if ' ' in w and t!='الم' and not (abs(len(skw(t))-len(skr(w.replace(' ',''))))<=1 and score(skw(t),skr(w.replace(' ','')))>=0.85)]
cnt=collections.Counter((t,w) for k,t,w in bad)
rep('11 no extra words inside multi-word spellings',[f"{t}={w} x{n}" for (t,w),n in cnt.most_common()],sum(1 for v in P.values() for t,w in v if ' ' in w))
# 12 independent cross-check with the quran.com Hinglish (letters only, so spelling style does not matter)
sims=[]
for k in U:
    a=''.join(skr(w) for w in re.findall(r"[A-Za-z]+",H[k])); b=''.join(skr(w) for w in re.findall(r"[A-Za-z]+",orig[k]))
    import difflib; sims.append((difflib.SequenceMatcher(None,a,b,autojunk=False).ratio(),k))
sims.sort(); import statistics
print(f"INFO  12 agreement with quran.com Hinglish: median {statistics.median(x for x,_ in sims):.3f}, lowest: {[ (k,round(x,2)) for x,k in sims[:15]]}")
json.dump({'report':R,'lowest_vs_qurancom':sims[:120]},open('verify_report.json','w'),ensure_ascii=False,indent=0)
