import asyncio, time, aiohttp, json
from collections import Counter
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import shutdown_browser
from .scrapers import greenhouse_scraper, workday_scraper
from .utils.role_filter import classify
NEW={'Anthropic','Slate Auto','Equinix','NXP','Eli Lilly','Honda','Whirlpool','Lenovo','Google','Meta','SLB'}
async def main():
    async with aiohttp.ClientSession() as h:
        for t in ('xai','spacexai','spacex','spacexsi'):
            async with h.get(f'https://boards-api.greenhouse.io/v1/boards/{t}/jobs') as r:
                d=await r.json(); J=d.get('jobs',[]); print('BOARD',t,r.status,len(J),[(j['title'],j['location']['name'],j['absolute_url']) for j in J if 'emphis' in j['location']['name'] or 'outhaven' in j['location']['name']][:6])
    async def one(s,flt):
        s.filter_internships=flt; t=time.time()
        r=await asyncio.wait_for(s.run(),600)
        print(f'\n##### {s.company_name} filter={flt} jobs={len(r)} pages_ok={s.pages_ok} {time.time()-t:.0f}s errors={s.errors[:3]}')
        print('  dates',Counter((p.date_posted or 'none')[:12] for p in r).most_common(5),'dupes',len(r)-len({p.url for p in r}))
        for p in r[:(25 if flt else 12)]: print('  -',p.title,'|',p.location,'|',p.date_posted,'|',classify(p.title,p.company) if flt and False else '',p.url)
    for flt in (False,True):
        for s in get_all_scrapers():
            if s.company_name in NEW:
                try: await one(s,flt)
                except Exception as e: print('ERR',s.company_name,repr(e))
    await shutdown_browser()
asyncio.run(main())
