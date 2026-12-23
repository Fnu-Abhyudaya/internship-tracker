"""TEMPORARY probe."""
import asyncio,re,json
from .scrapers.playwright_scraper import get_browser, shutdown_browser
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
cut=lambda x,n=900: re.sub(r'\s+',' ',str(x))[:n]
P='''https://jobs.apple.com/en-us/search?search=mechanical&sort=newest&location=united-states-USA
https://careers.appliedmaterials.com/careers?query=mechanical&location=United+States&sort_by=timestamp
https://fortive.eightfold.ai/careers?query=engineer&location=United+States&sort_by=timestamp
https://www.asml.com/en/careers/find-your-job?job_country=US
https://www.atlascopco.com/en-in/jobs/job-overview?country=United%20States&keyword=engineer
https://careers.knorr-bremse.com/Bendix/content/search/?locale=en_US&keyword=engineer
https://cummins.jobs/jobs/?location=united+states&q=engineer&sort=date
https://jobsearch.harman.com/en_US/careers/SearchJobs/?2039=%5B60006%5D&2039_format=2669&listFilterMode=1&jobRecordsPerPage=20&jobOffset=0
https://careers-americas.hyundai.com/hatci/search/?q=&sortColumn=referencedate&sortDirection=desc
https://careers.itw.com/us/en/search-results
https://careers.landisgyr.com/search/?q=&optionsFacetsDD_country=US&sortColumn=referencedate&sortDirection=desc
https://careers.modine.com/search/?q=&sortColumn=referencedate&sortDirection=desc
https://recruiting.ultipro.com/PRO1027PROMA/JobBoard/4f2e6cdb-74ae-4dd0-a40e-ad85f30f189c/?q=engineer&o=postedDateDesc
https://jobs.zf.com/search/?q=&optionsFacetsDD_country=US&sortColumn=referencedate&sortDirection=desc'''.split()
async def main():
    b=await get_browser(); sem=asyncio.Semaphore(3)
    async def one(u):
        async with sem:
            c=await b.new_context(user_agent=UA,viewport={'width':1920,'height':1080}); p=await c.new_page(); R=[]; o=['\n#### '+u]
            p.on('request',lambda q:R.append((q.method,q.url[:260],(q.post_data_buffer or b'')[:500].decode('utf8','replace') if q.method=='POST' else '')) if q.resource_type in('xhr','fetch') else None)
            try:
                q=await p.goto(u,wait_until='domcontentloaded',timeout=60000); await p.wait_for_timeout(11000)
                t=' '.join((await p.inner_text('body')).split())
                o.append(f'{q.status} {p.url[:200]}'); o.append('COUNT '+str(re.findall(r'.{0,40}\b\d[\d,]* (?:jobs|results|open|positions|opportunities|vacancies).{0,30}',t,re.I)[:4]))
                h=await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().replace(/\\s+/g," ").slice(0,60)+" => "+a.href)')
                j=[x for x in dict.fromkeys(h) if re.search(r'\d{4,}|JobDetail|/job',x.split(' => ')[-1],re.I)]
                o.append(f'JOBLINKS {len(j)}'); o+=['  '+x[:220] for x in j[:9]]
                pg=[x for x in dict.fromkeys(h) if re.search(r'page|offset|startrow',x.split(' => ')[-1],re.I)]; o+=['  PG '+x[:260] for x in pg[:4]]
                o.append('XHR '+'\n   '.join(str(x) for x in dict.fromkeys(R) if re.search('job|search|position|algolia|coveo|solr|graphql',x[1],re.I))[:2200])
            except Exception as e: o.append('EXC '+repr(e)[:250])
            print('\n'.join(o),flush=True); await c.close()
    await asyncio.gather(*[one(u) for u in P])
    c=await b.new_context(user_agent=UA)
    async def get(n,u,data=None,hd=None):
        try:
            r=await (c.request.post(u,data=json.dumps(data),headers={'content-type':'application/json'}) if data is not None else c.request.get(u,headers=hd or {})); t=await r.text(); print('\n== ',n,r.status,len(t),cut(t,1500))
        except Exception as e: print('\n==',n,repr(e)[:200])
    for d,x in [('careers.appliedmaterials.com','appliedmaterials.com'),('fortive.eightfold.ai','fortive.com')]:
        await get('EF2 '+x,f'https://{d}/api/apply/v2/jobs?domain={x}&start=0&num=10&query=mechanical&location=United%20States&sort_by=timestamp')
        await get('PCSX '+x,f'https://{d}/api/pcsx/search?domain={x}&start=0&query=mechanical&location=United%20States&sort_by=timestamp')
    for d in ('aecom.jobs','cummins.jobs'):
        await get('DE '+d,f'https://{d}/api/v1/solr/search?page=1&sort=date&location=usa&num_items=50')
        await get('DEq '+d,f'https://{d}/api/v1/solr/search?page=1&sort=date&location=usa&num_items=50&q=mechanical')
    await get('FELLOW','https://api.ashbyhq.com/posting-api/job-board/fellowproducts')
    await get('NOKIA','https://fa-evmr-saasfaprod1.fa.ocs.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList&finder=findReqs;siteNumber=CX_1,keyword=engineer,sortBy=POSTING_DATES_DESC,limit=5,offset=0')
    await get('FMC','https://freseniusmedicalcare.wd3.myworkdayjobs.com/wday/cxs/freseniusmedicalcare/fme/jobs',{"appliedFacets":{},"limit":20,"offset":0,"searchText":"engineer"})
    p=await c.new_page(); await p.goto('https://phh.tbe.taleo.net/phh02/ats/careers/v2/searchResults?org=DYNONOBEL&cws=43'); await p.wait_for_timeout(4000)
    print('\nDYNO',cut(await p.locator('a[href*="viewRequisition"]').first.evaluate('e=>{let x=e;for(let i=0;i<4;i++)x=x.parentElement;return x.outerHTML}'),2500))
    n=await p.locator('a[href*="viewRequisition"]').count(); await p.mouse.wheel(0,50000); await p.wait_for_timeout(4000); print('DYNO links',n,await p.locator('a[href*="viewRequisition"]').count())
    print(await p.evaluate('()=>[...document.querySelectorAll("a[href*=next],[class*=next],.jscroll-next,a[href*=rowFrom]")].map(e=>e.outerHTML.slice(0,300)).slice(0,5)'))
    await shutdown_browser()
asyncio.run(main())
