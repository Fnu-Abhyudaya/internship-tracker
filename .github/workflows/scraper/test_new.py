import asyncio, json, re, aiohttp
from .scrapers.playwright_scraper import get_browser, shutdown_browser
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
GH='https://boards-api.greenhouse.io/v1/boards/%s/jobs'
GET=[GH%t for t in ('anthropic','xai','slate','slateauto','slateautomotive','jobyaviation','joby','rivian','garmin')]
GET+=['https://careers.amd.com/api/jobs?page=1&country=United%20States','https://careers.rivian.com/api/jobs?page=1','https://careers.garmin.com/api/jobs?page=1','https://jobs.keysight.com/api/jobs?page=1','https://careers.se.com/api/jobs?page=1','https://careers.lennox.com/api/jobs?page=1','https://api.lever.co/v0/postings/slate?mode=json&limit=2','https://api.lever.co/v0/postings/slateauto?mode=json&limit=2','https://api.ashbyhq.com/posting-api/job-board/slate','https://api.ashbyhq.com/posting-api/job-board/slateauto']
WD=['https://lilly.wd5.myworkdayjobs.com/LLY','https://equinix.wd1.myworkdayjobs.com/External','https://nxp.wd3.myworkdayjobs.com/careers','https://parker.wd1.myworkdayjobs.com/parkercareers','https://lennoxinternational.wd1.myworkdayjobs.com/Lennox','https://slb.wd3.myworkdayjobs.com/External']
B={'Schneider':['https://careers.se.com/global/en/search-results','https://careers.se.com/jobs'],
'AMD':['https://careers.amd.com/careers-home/jobs?country=United%20States'],
'Rivian':['https://careers.rivian.com/careers-home/jobs'],
'Honda':['https://careers.honda.com/us/en/search-results','https://careers.honda.com/'],
'Lilly':['https://careers.lilly.com/us/en/search-results'],
'Lennox':['https://careers.lennox.com/','https://www.lennox.com/careers'],
'Whirlpool':['https://careers.whirlpool.com/search/','https://www.whirlpoolcareers.com/'],
'Garmin':['https://careers.garmin.com/careers-home/jobs'],
'Parker':['https://parkercareers.ttcportals.com/jobs','https://careers.parker.com/'],
'Joby':['https://www.jobyaviation.com/careers/'],
'Equinix':['https://careers.equinix.com/jobs'],
'Meta':['https://www.metacareers.com/jobs?teams[0]=Data%20Center','https://www.metacareers.com/jobsearch?q=mechanical'],
'Google':['https://www.google.com/about/careers/applications/jobs/results/?q=mechanical&location=United%20States&sort_by=date'],
'xAI':['https://x.ai/careers/open-roles'],
'Lenovo':['https://jobs.lenovo.com/en_US/careers/SearchJobs/?13036=%5B12016783%5D','https://jobs.lenovo.com/en_US/careers/SearchJobs/mechanical'],
'Slate':['https://www.slate.auto/en/careers','https://www.slate.auto/careers'],
'TSMC':['https://careers.tsmc.com/en_US/careers/SearchJobs','https://tsmc-careers.com/'],
'NXP':['https://www.nxp.com/company/about-nxp/careers:CAREERS'],
'Keysight':['https://jobs.keysight.com/external/jobs','https://jobs.keysight.com/'],
'SLB':['https://careers.slb.com/job-listing','https://careers.slb.com/']}
ATS=re.compile(r'workdayjobs|greenhouse|lever\.co|ashbyhq|icims|smartrecruiters|successfactors|oraclecloud|taleo|avature|eightfold|phenom|jobvite|ultipro|ttcportals|jibe|jobs2web|dayforce|paylocity|gem\.com|rippling',re.I)
async def main():
    async with aiohttp.ClientSession(headers=UA,timeout=aiohttp.ClientTimeout(total=30)) as s:
        for u in GET:
            try:
                async with s.get(u) as r:
                    t=await r.text(); print('GET',r.status,u,len(t),re.sub(r'\s+',' ',t[:250]) if r.status==200 else '')
            except Exception as e: print('GET ERR',u,repr(e)[:100])
        for u in WD:
            p=u.split('/'); api=f"{p[0]}//{p[2]}/wday/cxs/{p[2].split('.')[0]}/{p[3]}/jobs"
            try:
                async with s.post(api,json={'appliedFacets':{},'limit':5,'offset':0,'searchText':''}) as r:
                    t=await r.text(); print('WD',r.status,u,re.sub(r'\s+',' ',t[:400]))
            except Exception as e: print('WD ERR',u,repr(e)[:100])
    b=await get_browser()
    async def one(name,urls):
        out=[]
        for u in urls:
            c=await b.new_context(user_agent=UA['User-Agent'],locale='en-US'); pg=await c.new_page(); calls=[]
            async def on(r):
                try:
                    if r.request.resource_type in('xhr','fetch') and 'json' in (r.headers.get('content-type') or '') :
                        x=await r.text()
                        if re.search(r'job|requisition|position',x[:20000],re.I): calls.append((r.request.method,r.status,r.url[:260],(r.request.post_data or '')[:400],len(x),re.sub(r'\s+',' ',x[:300])))
                except Exception: pass
            pg.on('response',lambda r:asyncio.ensure_future(on(r)))
            try:
                resp=await pg.goto(u,wait_until='domcontentloaded',timeout=45000); await pg.wait_for_timeout(9000)
                html=await pg.content(); links=await pg.eval_on_selector_all('a[href]','e=>e.map(a=>[a.href,a.innerText.trim().slice(0,70)])')
                out.append(f'== {name} {resp and resp.status} {u}\n   final {pg.url} | {(await pg.title())[:80]} | html {len(html)}')
                out.append('   ATS '+str(sorted({m for m in re.findall(r'https?://[^\s"\'<>\\]+',html) if ATS.search(m)},key=len)[:10])[:1200])
                out.append('   LINKS '+str([l for l in links if re.search(r'job|career|req|opening|position|search',l[0],re.I)][:16])[:2200])
                for k in calls[:7]: out.append('   XHR '+str(k)[:900])
            except Exception as e: out.append(f'== {name} ERR {u} {repr(e)[:200]}')
            await c.close()
        print('\n'.join(out),flush=True)
    sem=asyncio.Semaphore(5)
    async def g(n,u):
        async with sem: await one(n,u)
    await asyncio.gather(*(g(n,u) for n,u in B.items()))
    await shutdown_browser()
asyncio.run(main())
