import json,re,collections
d=json.load(open('/home/claude/deenify-automation/data/quran/quran_maududi.json'))
rows=[(s['surah'],a['ayah'],a['urdu'],a['roman_urdu']) for s in d for a in s['ayat']]
def nu(u): return re.sub('[ً-ٰٟؐ-ؚ۪ۡ-ۭ]','',u).replace('ي','ی').replace('ى','ی').replace('ك','ک').replace('ۃ','ہ').replace('ة','ہ')
# --- consonant skeletons
UM={'ب':'b','پ':'p','ت':'t','ٹ':'t','ث':'s','ج':'j','چ':'c','ح':'h','خ':'k','د':'d','ڈ':'d','ذ':'z','ر':'r','ڑ':'r','ز':'z','ژ':'z','س':'s','ش':'S','ص':'s','ض':'z','ط':'t','ظ':'z','ع':'','غ':'g','ف':'f','ق':'k','ک':'k','گ':'g','ل':'l','م':'m','ن':'n','ں':'n','و':'','ہ':'h','ھ':'','ء':'','ی':'','ے':'','ا':'','آ':'','أ':'','إ':'','ئ':'','ؤ':''}
def sk_u(u):
    out=[]
    for w in nu(u).split():
        s=''.join(UM.get(c,'') for c in w)
        s=re.sub(r'h$','',s)
        if s: out.append(s)
    return out
def sk_r(r):
    out=[]
    for w in re.findall(r"[a-zA-Z]+",r.lower()):
        w=w.replace('sh','S').replace('ch','c').replace('kh','k').replace('gh','g').replace('ph','f').replace('th','t').replace('dh','d').replace('bh','b').replace('jh','j').replace('q','k').replace('x','ks').replace('v','').replace('w','').replace('y','')
        w=re.sub('[aeiou]','',w); w=re.sub(r'(.)\1+',r'\1',w); w=re.sub(r'h$','',w)
        if w: out.append(w)
    return out
def sim(a,b):
    A=''.join(a);B=''.join(b)
    if not A or not B: return 0
    import difflib
    return difflib.SequenceMatcher(None,A,B,autojunk=False).ratio()
U=[sk_u(r[2]) for r in rows]; R=[sk_r(r[3]) for r in rows]
flags=[]
for i,(s,a,u,r) in enumerate(rows):
    x=sim(U[i],R[i])
    nb=max([sim(U[i],R[j]) for j in (i-1,i+1) if 0<=j<len(rows) and rows[j][0]==s]+[0])
    flags.append((x,nb,f"{s}:{a}"))
import statistics
xs=[f[0] for f in flags]; print('median sim',round(statistics.median(xs),3),'p5',round(sorted(xs)[len(xs)//20],3))
low=[f for f in flags if f[0]<0.5]; shift=[f for f in flags if f[1]>f[0]+0.05]
print('low sim <0.5',len(low),' neighbour matches better',len(shift))
json.dump({'low':low,'shift':shift},open('sim.json','w'))
print(sorted(low)[:30]); print(shift[:40])
