"""TEMPORARY full dry run (no email, no history update)."""
import asyncio,time
from collections import Counter
from . import main as M
from .scrapers import playwright_scraper as ps
from .scrapers.company_configs import get_all_scrapers
from .utils.seen_tracker import load_history, filter_new_postings
orig=M.run_scraper_with_semaphore; T={}; TY={}
async def timed(s,sem,st,iss):
    async with sem:
        t=time.time(); r=await orig(s,asyncio.Semaphore(1),st,iss); T[s.company_name]=time.time()-t; TY[s.company_name]=(type(s).__name__,s.pages_ok); return r
M.run_scraper_with_semaphore=timed
t=time.time(); posts,stats,issues=asyncio.run(M.run_all_scrapers()); print('SECS',time.time()-t)
kept=M.deduplicate_within_run(M.final_filter(posts)); new=filter_new_postings(kept,load_history())
M.create_excel(new,issues)
print('SITES',len(stats),'KEPT',len(kept),'NEW',len(new)); print(sorted(Counter(p.company for p in new).items(),key=lambda x:-x[1]))
print('ZERO',[(k,)+TY[k] for k,v in stats.items() if v==0]); print('SLOW',sorted(((round(v),k) for k,v in T.items()),reverse=True)[:14])
for i in issues: print('ISSUE',i.status,'|',i.company,'|',i.details[:200].replace('\n',' '))
for c in ('HARMAN','ASML','Amazon'):
    for p in [p for p in new if p.company==c][:5]: print(c,p.title,'|',p.location,'|',p.date_posted)
print('SENIORITY-FREE/NEWGRAD', [ (p.company,p.title) for p in new if any(w in p.title.lower() for w in ('new grad','college grad','graduate','entry','early career','engineer i ','rotation'))][:25])
