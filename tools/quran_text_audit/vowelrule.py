import re
VOW='aeiouy'
def _c(t): return re.sub('[ً-ٰٟؐ-ؚ]','',t)
def u_start_vowel(t):
    t=_c(t)
    return t[:1] in 'اآأإع' or t.startswith('ای') or t.startswith('او')
def u_end_vowel(t):
    t=_c(t); return t[-1:] in 'اوىیےؤئ'
END={'ا':('a','ah','aa','an','en'),'ی':('i','ee','y','ii','iy','a','aa','ah'),'ے':('e','ey','ay','ai','ae','ye'),'و':('o','u','w','oo','ow','oh','aw','au'),'ؤ':('o','u','w','oo','ow','aw','au')}
def ok_shape(t,w):
    w0=w.lower().replace("'",'').replace('-','')
    if not w0: return False
    if u_start_vowel(t)!=(w0[0] in VOW):
        if not (_c(t)[:1]=='ی' and w0[0]=='y'): return False
    e=_c(t)[-1:]
    if e in END and len(_c(t))>1 and not w0.endswith(END[e]): return False
    return True
