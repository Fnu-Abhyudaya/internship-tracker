import asyncio, json, time, subprocess, re
import scraper.scrapers.greenhouse_scraper as g, scraper.scrapers.workday_scraper as w, scraper.scrapers.oracle_scraper as o, scraper.scrapers.generic_scraper as gn
for m in (g,w,gn): m.is_within_last_24_hours=lambda *_:True
o._is_recent=lambda *_:True
g.MAX_JOBS=2000
from scraper.scrapers.company_configs import get_all_scrapers
from scraper.scrapers.playwright_scraper import shutdown_browser
import os
names=set(json.load(open('scraper/test_names.json')))
only=os.environ.get('ONLY')
async def one(s,sem,out,jobs):
    async with sem:
        t=time.time()
        try: r=await asyncio.wait_for(s.run(),900)
        except asyncio.TimeoutError: r=[]; s.errors.append('TIMEOUT900')
        out.append(dict(name=s.company_name,n=len(r),sec=round(time.time()-t),ok=s.pages_ok,err=list(dict.fromkeys(s.errors))[:3],nerr=len(s.errors),sample=[(j.title,j.location,j.date_posted,j.url) for j in r[:6]]))
        jobs+= [dict(title=j.title,company=j.company,url=j.url,location=j.location,date=j.date_posted) for j in r]
        print(s.company_name,len(r),flush=True)
async def main():
    S=[s for s in get_all_scrapers() if s.company_name in names]
    print(len(S)); out,jobs=[],[]
    t=time.time(); sem=asyncio.Semaphore(8)
    await asyncio.gather(*(one(s,sem,out,jobs) for s in S))
    await shutdown_browser()
    json.dump(dict(total=round(time.time()-t),res=out),open('/tmp/res.json','w'),indent=0)
    json.dump(jobs,open('/tmp/jobs.json','w'))
asyncio.run(main())
