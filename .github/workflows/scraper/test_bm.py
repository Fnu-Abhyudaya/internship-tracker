"""TEMPORARY probe 2."""
import asyncio, re, json
from .scrapers.playwright_scraper import get_browser, shutdown_browser
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
def cut(x,n=1500): return re.sub(r'\s+',' ',str(x))[:n]
async def main():
    b=await get_browser(); c=await b.new_context(user_agent=UA)
    async def openp(u,w=9000,post=None):
        p=await c.new_page(); R=[]
        async def rq(q):
            if q.resource_type in('xhr','fetch') : R.append((q.method,q.url,q.post_data if q.method=='POST' else None))
        p.on('request',lambda q:asyncio.ensure_future(rq(q)))
        try:
            r=await p.goto(u,wait_until='domcontentloaded',timeout=45000); await p.wait_for_timeout(w)
            print('\n########',u,r.status,p.url[:120],await p.title())
        except Exception as e: print('\n########',u,'EXC',repr(e)[:200])
        return p,R
    async def links(p,pat,n=12):
        h=await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().replace(/\\s+/g," ").slice(0,70)+" => "+a.href)')
        m=[x for x in dict.fromkeys(h) if re.search(pat,x,re.I)]; print('LINKS',len(m)); print('\n'.join('  '+x[:230] for x in m[:n]))
    async def s0():
        # paycor
        for u in ['https://davieseg.com/careers/','https://banditchippers.com/careers/']:
            p,R=await openp(u,25000)
            for f in p.frames[1:]:
                if 'paycor' in f.url:
                    print('FRAME',f.url[:160]); 
                    try:
                        print(cut(await f.locator('body').inner_html(timeout=20000),3500))
                        print(await f.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim()+" => "+a.href).slice(0,30)'))
                    except Exception as e: print(repr(e)[:200])
        for cid in ['8a7883d09f8b93be019fa434e4390702','8a7883d06ad77017016ae5d5c083191d']:
            try:
                r=await c.request.get('https://recruitingbypaycor.com/career/CareerHome.action?clientId='+cid,timeout=40000); print('REQ',r.status,cut(await r.text(),300))
            except Exception as e: print('REQ EXC',repr(e)[:200])
    try: await asyncio.wait_for(s0(),240)
    except BaseException as e: print('SECTION EXC',0,repr(e)[:300])
    async def s1():
        # Omterra
        base='https://jobs.omterra.com/en_US/jobs/Jobs/?29454=1899100&29454_format=11381&29457=102156&29457_format=11384&listFilterMode=1&folderRecordsPerPage=20&folderOffset='
        for o in (0,20,180):
            p,R=await openp(base+str(o),4000); await links(p,'FolderDetail',4)
            t=await p.inner_text('body'); print(re.findall(r'.{0,60}\bof \d+.{0,20}|\d+ results.{0,30}',t)[:5])
            if o==0:
                print(cut(await p.locator('a[href*="FolderDetail"]').first.evaluate('e=>e.closest("article,li,tr")?.outerHTML||e.parentElement.parentElement.outerHTML'),1800))
    try: await asyncio.wait_for(s1(),240)
    except BaseException as e: print('SECTION EXC',1,repr(e)[:300])
    async def s2():
        # Karma
        u='https://secure3.entertimeonline.com/ta/rest/ui/recruitment/companies/%7C6119018/job-requisitions?offset=1&size=100&sort=desc&ein_id=&lang=en-US'
        r=await c.request.get(u); print('\nKARMA',r.status); 
        try:
            d=await r.json(); print(list(d)); k=[x for x in d if isinstance(d[x],list)][0]; print(len(d[k]),{x:d[x] for x in d if x!=k}); print(cut(json.dumps(d[k][0]),2500)); print([(j.get('id'),j.get('job_title')) for j in d[k]][:30])
        except Exception as e: print(repr(e),cut(await r.text()))
        p,R=await openp('https://secure3.entertimeonline.com/ta/6119018.careers?lang=en-US')
        try:
            await p.get_by_text('Metrology & Quality Technician').first.click(); await p.wait_for_timeout(5000); print('after click',p.url)
        except Exception as e: print(repr(e)[:200])
    try: await asyncio.wait_for(s2(),240)
    except BaseException as e: print('SECTION EXC',2,repr(e)[:300])
    async def s3():
        # PFC
        p,R=await openp('https://pfcbrakes.com/careers/'); h=await p.content(); i=h.upper().find('CMX MACHINIST'); print(cut(h[max(0,i-900):i+3500],4000))
    try: await asyncio.wait_for(s3(),240)
    except BaseException as e: print('SECTION EXC',3,repr(e)[:300])
    async def s4():
        # Cisco
        p,R=await openp('https://careers.cisco.com/global/en/search-results?keywords=mechanical',12000)
        for m,uu,d in R:
            if d and 'refineSearch' in d: print('WIDGET',uu,d[:1500])
        await links(p,'/job/\\d+',12)
        p,R=await openp('https://careers.cisco.com/global/en/search-results?keywords=mechanical&from=10&s=1',12000); await links(p,'/job/\\d+',12)
        pl={"lang":"en_global","deviceType":"desktop","country":"global","pageName":"search-results","ddoKey":"refineSearch","sortBy":"Most recent","from":0,"jobs":True,"counts":True,"all_fields":["category","country"],"size":50,"clearAll":False,"jdsource":"facets","isSliderEnable":False,"pageId":"page11","siteType":"external","keywords":"mechanical","global":True,"selected_fields":{"country":["United States of America"]},"locationData":{}}
        r=await c.request.post('https://careers.cisco.com/widgets',data=json.dumps(pl),headers={'content-type':'application/json'}); print('CISCO API',r.status)
        try:
            d=(await r.json())['refineSearch']; print(d.get('totalHits'),len(d['data']['jobs'])); print(cut(json.dumps(d['data']['jobs'][0]),1500)); print([(j['title'],j.get('postedDate'),j.get('cityStateCountry')) for j in d['data']['jobs'][:12]])
        except Exception as e: print(repr(e),cut(await r.text(),600))
    try: await asyncio.wait_for(s4(),240)
    except BaseException as e: print('SECTION EXC',4,repr(e)[:300])
    async def s5():
        # Amazon bookmark w/ US filter
        p,R=await openp('https://atoz.amazon/en-us/jobs/search?q=mechanical&sort=RECENT&filters=%5B%7B%22filterName%22%3A%22country%22%2C%22filterValues%22%3A%5B%22USA%22%5D%7D%5D&page=2'); await links(p,'/job/\\d+',10)
        print(cut(await p.locator('a[href*="/jobs/job/"]').first.evaluate('e=>e.parentElement.parentElement.outerHTML'),1800))
    try: await asyncio.wait_for(s5(),240)
    except BaseException as e: print('SECTION EXC',5,repr(e)[:300])
    await shutdown_browser()
asyncio.run(main())
