"""TEMPORARY."""
import asyncio, json
from collections import Counter
from . import main as M
from .scrapers import oracle_scraper as o, greenhouse_scraper as g
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import shutdown_browser, get_browser
from .utils.seen_tracker import load_history, filter_new_postings
NEW='Ford|Zipline|BlackSea Technologies (AEVEX)|Vertiv|Amneal|Wells Enterprises|Mycronic|Bristol Bay|Amazon|Omterra|UG2|Advics|Modineer|Pelican Energy Consultants|Cisco|Karma Automotive|Davies Engineering Group|Bandit Industries|PFC Brakes'.split('|')
real=o.is_within_last_24_hours
async def a():
    sem=asyncio.Semaphore(5); S=[s for s in get_all_scrapers() if s.company_name in NEW]
    print('found',len(S),'of',len(NEW))
    o.MAX_PAGES=1
    async def r(s):
        async with sem:
            s.filter_internships=False
            try: x=await asyncio.wait_for(s.run(),180)
            except Exception as e: x=[]; print(s.company_name,'EXC',repr(e))
            k=M.deduplicate_within_run(M.final_filter(x))
            print(f'\n## {s.company_name} all={len(x)} matching={len(k)} ok={s.pages_ok} err={s.errors[:3]}')
            for j in k[:6] or x[:4]: print('  ',j.title[:75],'|',j.location,'|',str(j.date_posted)[:10],'|',j.url[:150])
    await asyncio.gather(*[r(s) for s in S])
    c=await (await get_browser()).new_context()
    for u in ['https://careers.cisco.com/global/en/job/2031910','https://secure3.entertimeonline.com/ta/6119018.careers?ShowJob=855854657']:
        p=await c.new_page(); q=await p.goto(u); await p.wait_for_timeout(8000); print('LINKCHECK',q.status,p.url,await p.title(),' '.join((await p.inner_text('body')).split())[:500])
    await shutdown_browser()
o.is_within_last_24_hours=g.is_within_last_24_hours=lambda *_:True
asyncio.run(a())
o.is_within_last_24_hours=g.is_within_last_24_hours=real; o.MAX_PAGES=10
import datetime; print('DATECHECK yesterday counts as recent?', real(str(datetime.date.today()-datetime.timedelta(days=1))))
from .scrapers import playwright_scraper as ps; ps._browser_lock=asyncio.Lock()
posts,stats,issues=asyncio.run(M.run_all_scrapers())
kept=M.deduplicate_within_run(M.final_filter(posts)); new=filter_new_postings(kept,load_history())
M.create_excel(new,issues)
print('\nFULL sites',len(stats),'kept',len(kept),'new',len(new)); print(Counter(p.company for p in new))
for i in issues: print(i.status,'|',i.company,'|',i.details[:130].replace('\n',' '))
