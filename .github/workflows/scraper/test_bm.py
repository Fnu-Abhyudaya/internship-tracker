"""TEMPORARY probe."""
import asyncio,re,json
from .scrapers.playwright_scraper import get_browser, shutdown_browser
from .scrapers.workday_scraper import WorkdayScraper
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
cut=lambda x,n=900: re.sub(r'\s+',' ',str(x))[:n]
async def main():
    b=await get_browser(); c=await b.new_context(user_agent=UA)
    async def post(n,u,d,hd={}):
        r=await c.request.post(u,data=json.dumps(d),headers={'content-type':'application/json',**hd}); print('\n==',n,r.status)
        try: return await r.json()
        except Exception as e: print(repr(e)[:100],cut(await r.text(),300)); return {}
    for d in ('aecom.jobs','cummins.jobs'):
        j=await (await c.request.get(f'https://{d}/api/v1/solr/search?page=1&sort=date&location=usa&num_items=100')).json(); print('\nDE',d,list(j),j.get('pagination')); x=j['jobs']; print(len(x),cut(json.dumps({k:(v if len(str(v))<200 else '..') for k,v in x[0].items()}),1800))
        p=await c.new_page(); await p.goto(f'https://{d}/locations/usa/jobs/?sort=date'); await p.wait_for_timeout(8000); print([h for h in await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.href)') if x[0].get('guid','zz') in h or re.search('[0-9A-F]{32}',h)][:3])
    for d,f in (('careers.modine.com',{}),('www.jobs.atlascopcogroup.com',{"mfield3":["United States"]}),('www.jobs.atlascopcogroup.com',{}),('jobs.danfoss.com',{"jobLocationCountry":["United States"]})):
        for s in ('','date'):
            j=await post('SF '+d+' '+s,f'https://{d}/services/recruiting/v1/jobs',{"locale":"en_US","pageNumber":0,"sortBy":s,"keywords":"","location":"","facetFilters":f,"brand":"","skills":[],"categoryId":0,"alertId":"","rcmCandidateId":""}); print({k:(v if len(str(v))<100 else '..') for k,v in j.items()}); L=j.get('jobSearchResult') or []
            if L: print(len(L),cut(json.dumps(L[0]),1300)); print([(z.get('response',z).get('unifiedStandardTitle'),z.get('response',z).get('unifiedStandardStart'),z.get('response',z).get('jobLocationShort')) for z in L][:10])
    j=await post('ULTI','https://recruiting.ultipro.com/PRO1027PROMA/JobBoard/4f2e6cdb-74ae-4dd0-a40e-ad85f30f189c/JobBoardView/LoadSearchResults',{"opportunitySearch":{"Top":50,"Skip":0,"QueryString":"","OrderBy":[{"Value":"postedDateDesc","PropertyName":"PostedDate","Ascending":False}],"Filters":[]},"matchCriteria":{"PreferredJobs":[],"Educations":[],"LicenseAndCertifications":[],"Skills":[],"hasNoLicenses":False,"SkippedSkills":[]}}); print({k:(v if len(str(v))<100 else '..') for k,v in j.items()}); print(cut(json.dumps((j.get('opportunities') or [0])[0]),1800))
    for u,s in (('https://careers.knorr-bremse.com/Bendix/content/search/?locale=en_US&keyword=engineer','a[href*="job-invite"]'),('https://jobsearch.harman.com/en_US/careers/SearchJobs/?2039=%5B60006%5D&2039_format=2669&listFilterMode=1&jobRecordsPerPage=20&jobOffset=0','a[href*="JobDetail"]'),('https://jobs.apple.com/en-us/search?search=mechanical%20engineer&sort=newest&location=united-states-USA','a[href*="/details/"]')):
        p=await c.new_page(); R=[]
        p.on('request',lambda q:R.append((q.url,{k:v for k,v in q.headers.items() if 'key' in k.lower()},q.post_data)) if 'recruiting-solutions' in q.url and q.method=='POST' else None)
        await p.goto(u,wait_until='domcontentloaded'); await p.wait_for_timeout(9000); l=p.locator(s); print('\nCARD',u,await l.count())
        if await l.count(): print(cut(await l.first.evaluate('e=>{let x=e;for(let i=0;i<3;i++)x=x.parentElement;return x.outerHTML}'),2200)); print([cut(x,60) for x in await l.all_inner_texts()][:12])
        t=await p.inner_text('body'); print(re.findall(r'.{0,30}\d+ .{0,12}(?:results|jobs|Jobs).{0,20}',t)[:4])
        print([h for h in await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim()+" => "+a.href)') if re.search('page=|offset',h,re.I)][:4]); 
    w=WorkdayScraper('Fresenius','https://freseniusmedicalcare.wd3.myworkdayjobs.com/fme'); w.filter_internships=False
    r=await asyncio.wait_for(w.run(),170); print('\nFMC',len(r),w.pages_ok,w.errors[:3],[(x.title,x.location) for x in r[:6]])
    p=await c.new_page(); q=await p.goto('https://jobs.freseniusmedicalcare.com/jobs?keyword=engineer&location_name=United%20States&location_type=4&sort_by=update_date'); await p.wait_for_timeout(9000); print('FMC2',q.status,p.url,cut(await p.inner_text('body'),700)); print([h for h in await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().slice(0,60)+" => "+a.href)') if re.search(r'\d{4,}|page',h)][:12])
    await shutdown_browser()
asyncio.run(main())
