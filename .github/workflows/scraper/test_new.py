import asyncio, json, re, aiohttp
from bs4 import BeautifulSoup
from .scrapers.playwright_scraper import get_browser, shutdown_browser
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
GH='https://boards-api.greenhouse.io/v1/boards/%s/jobs'
GET=[GH%t for t in ('anthropic','xai','slate','jobyaviation','rivian')]+['https://careers.amd.com/api/jobs?page=1','https://careers.rivian.com/api/jobs?page=1','https://careers.garmin.com/api/jobs?page=1','https://jobs.keysight.com/api/jobs?page=1','https://careers-jobyaviation.icims.com/jobs/search','https://globalcareers-lennox.icims.com/jobs/search','https://nxp.myworkdayjobs.com/careers','https://careers.se.com/','https://jobs.whirlpool.com/','https://www.amd.com/en/corporate/careers.html']
WD=['https://recar.wd108.myworkdayjobs.com/SLATEcareers','https://nxp.wd3.myworkdayjobs.com/careers','https://nxp.wd1.myworkdayjobs.com/careers','https://nxp.wd5.myworkdayjobs.com/careers','https://nxp.wd103.myworkdayjobs.com/careers','https://lilly.wd115.myworkdayjobs.com/LLY','https://equinix.wd1.myworkdayjobs.com/External']
def show(t,n): return re.sub(r'\s+',' ',t)[:n]
async def main():
    async with aiohttp.ClientSession(headers=UA,timeout=aiohttp.ClientTimeout(total=30)) as s:
        for u in GET:
            try:
                async with s.get(u) as r:
                    t=await r.text(); print('GET',r.status,u,'->',r.url,len(t),show(t,250))
            except Exception as e: print('GET ERR',u,repr(e)[:100])
        for u in WD:
            p=u.split('/'); api=f"{p[0]}//{p[2]}/wday/cxs/{p[2].split('.')[0]}/{p[3]}/jobs"
            try:
                async with s.post(api,json={'appliedFacets':{},'limit':20,'offset':0,'searchText':''}) as r:
                    t=await r.text(); print('WD',r.status,u)
                    if r.status==200:
                        d=json.loads(t); print('  total',d['total'],[(j.get('title'),j.get('locationsText'),j.get('postedOn')) for j in d['jobPostings']][:20])
            except Exception as e: print('WD ERR',u,repr(e)[:100])
    b=await get_browser()
    async def pg(u,wait=9000):
        c=await b.new_context(user_agent=UA['User-Agent'],locale='en-US',viewport={'width':1600,'height':1000}); p=await c.new_page()
        r=await p.goto(u,wait_until='domcontentloaded',timeout=60000); await p.wait_for_timeout(wait); return c,p,r
    async def step(name,f):
        print('=====',name)
        try: await f()
        except Exception as e: print('ERR',repr(e)[:300])
    async def goog():
        for q in ('?location=United%20States&sort_by=date&q=mechanical','?location=United%20States&sort_by=date&q=mechanical&page=2'):
            c,p,r=await pg('https://www.google.com/about/careers/applications/jobs/results/'+q)
            S=BeautifulSoup(await p.content(),'lxml'); L=S.select('a[href*="jobs/results/"]'); print(r.status,len(L),show(S.get_text(' '),500))
            for a in L[:4]:print('  A',a['href'][:200],a.get('aria-label'))
            h=S.select('h3')[:3]
            for x in h: print('  CARD',show(str(x.find_parent('li') or x.parent),1500))
            await c.close()
    async def meta():
        c,p,r=await pg('https://www.metacareers.com/jobsearch/?q=mechanical%20engineer&sort_by_new=true'); S=BeautifulSoup(await p.content(),'lxml'); L=S.select('a[href*="job_details"]'); print(r.status,p.url,len(L))
        for a in L[:40]: print('  ',a['href'][-60:],list(a.stripped_strings)[:14])
        for a in L[:1]: print(show(str(a),1200))
        print(show(S.get_text(' '),700)); await c.close()
    async def lenovo():
        c,p,r=await pg('https://jobs.lenovo.com/en_US/careers/SearchJobs/engineer?listFilterMode=1',4000); S=BeautifulSoup(await p.content(),'lxml'); A=S.select('article'); print(r.status,len(A),p.url)
        for a in A[:4]: print('  ',show(str(a),1300))
        print([a['href'] for a in S.select('a[href*="Offset"],a[href*="offset"]')][:6]); print([ (x.get('name'),x.get('id')) for x in S.select('select,input')][:40]); await c.close()
    async def slb():
        c=await b.new_context(user_agent=UA['User-Agent']); p=await c.new_page(); got=[]
        async def on(r):
            if '/rest/search/v2' in r.url and r.request.method=='POST':
                try: got.append((r.request.post_data,await r.json(),{k:v[:40] for k,v in r.request.headers.items()}))
                except Exception as e: print(e)
        p.on('response',lambda r:asyncio.ensure_future(on(r))); await p.goto('https://careers.slb.com/job-listing',wait_until='domcontentloaded',timeout=60000); await p.wait_for_timeout(12000)
        print(len(got))
        if got: print(got[0][0][:2500]); print(got[0][2]); print(json.dumps(got[0][1]['results'][0])[:3500]); print([(f['field'],[(v['value'],v['numberOfResults']) for v in f['values']][:12]) for f in got[0][1].get('facets',[])])
        await c.close()
    async def plain(u):
        c,p,r=await pg(u); print(r.status,p.url,await p.title()); S=BeautifulSoup(await p.content(),'lxml'); print(show(S.get_text(' '),900)); print([(a['href'][:140],show(a.get_text(' '),50)) for a in S.select('a[href]') if re.search('job|career|opening|position|apply',a['href']+a.get_text(),re.I)][:25]); await c.close()
    await step('google',goog); await step('meta',meta); await step('lenovo',lenovo); await step('slb',slb)
    for u in ('https://events.riviancareers.com/riviancareersinterim','https://www.garmin.com/en-US/careers/job-listings/','https://jobs.whirlpool.com/','https://careers-jobyaviation.icims.com/jobs','https://globalcareers-lennox.icims.com/','https://nxp.myworkdayjobs.com/careers'):
        await step(u,lambda:plain(u))
    await shutdown_browser()
asyncio.run(main())
