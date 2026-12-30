import asyncio, os
from collections import Counter
from . import main as M
NEW={'Anthropic','Slate Auto','Equinix','NXP','Eli Lilly','Honda','Whirlpool','Lenovo','Google','Meta','SLB'}
orig=M.get_all_scrapers
print('TOTAL scrapers',len(orig()))
M.get_all_scrapers=lambda:[s for s in orig() if s.company_name in NEW]
os.makedirs('output',exist_ok=True)
posts,stats,issues=asyncio.run(M.run_all_scrapers())
print('STATS',stats); print('ISSUES',issues)
f=M.deduplicate_within_run(M.final_filter(posts)); hist=M.load_history(); new=M.filter_new_postings(f,hist)
print('filtered',len(f),'new',len(new)); r=M.split_by_role(new); main,bord=r[0],r[1]
chk=M.check_postings(main+[b[0] if isinstance(b,tuple) else b for b in bord])
print('main',len(main),Counter(p.company for p in main)); print('borderline',len(bord))
print('checks',type(chk),len(chk))
import collections
D=collections.defaultdict(Counter)
for p in main+[b[0] if isinstance(b,tuple) else b for b in bord]:
    c=chk.get(p.url) if hasattr(chk,'get') else None
    D[p.company][str(getattr(c,'note','')or'')[:60]+'|'+str({k:v for k,v in vars(c).items() if k in('remove','reason','removed')} if c else None)[:110]]+=1
for k,v in D.items(): print(k,v.most_common(6))
for p in main: 
    if p.company in('Honda','SLB','Meta','Google'): print(' *',p.company,'|',p.title,'|',p.location,'|',p.date_posted)
