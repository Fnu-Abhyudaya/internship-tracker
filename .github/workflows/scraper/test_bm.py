"""TEMPORARY."""
import asyncio,re,json,time
from . import main as M
from .scrapers import oracle_scraper as o, workday_scraper as w
o._is_recent=lambda *_:True; w.is_within_last_24_hours=lambda *_:True; o.MAX_PAGES=1; w.MAX_PAGES=2
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import get_browser, shutdown_browser
N='ProMach|Danfoss|Bendix (Knorr-Bremse)|HARMAN'.split('|')
cut=lambda x,n=900: re.sub(r'\s+',' ',str(x))[:n]
async def main():
    S=[s for s in get_all_scrapers() if s.company_name in N]; print('found',len(S),'of',len(N)); sem=asyncio.Semaphore(4); U=[]
    async def r(s):
        async with sem:
            s.filter_internships=False; t=time.time()
            try: x=await asyncio.wait_for(s.run(),180)
            except Exception as e: x=[]; print(s.company_name,'EXC',repr(e))
            k=M.deduplicate_within_run(M.final_filter(x)); print(f'\n## {s.company_name} all={len(x)} matching={len(k)} secs={time.time()-t:.0f} ok={s.pages_ok} err={s.errors[:2]}')
            for j in k[:5] or x[:4]: print('  ',j.title[:95],'|',j.location,'|',str(j.date_posted)[:10],'|',j.url[:170])
            if x: U.append((s.company_name,(k or x)[0].url,(k or x)[0].title))
    await asyncio.gather(*[r(s) for s in S])
    b=await get_browser(); c=await b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    async def g(n,u,t,w=5000):
        p=await c.new_page()
        try: q=await p.goto(u,wait_until='domcontentloaded',timeout=40000); await p.wait_for_timeout(w); x=await p.inner_text('body'); print('LINK',n,q.status,'title on page:',t.lower()[:25] in x.lower() if t else '',await p.title()); 
        except Exception as e: print('LINK',n,repr(e)[:150])
        return p
    for n,u,t in U: await (await g(n,u,t)).close()
    p=await g('ASMLlist','https://www.asml.com/en/careers/find-your-job?job_country=US&job_type=Fix','',9000)
    J=lambda p:p.eval_on_selector_all('a[href*="-j0"]','e=>e.map(a=>a.href.split("/").pop().slice(0,40)).slice(0,3)')
    print(await J(p)); print(await p.evaluate("()=>[...document.querySelectorAll('[class*=pagin] a,[class*=pagin] button,button[aria-label*=age],a[aria-label*=age]')].map(e=>e.outerHTML.slice(0,250)).slice(0,8)"))
    for q in ('&page=2','&p=2','&job_page=2','&pageNumber=2'):
        x=await g('ASML'+q,'https://www.asml.com/en/careers/find-your-job?job_country=US&job_type=Fix'+q,'',7000); print(await J(x)); await x.close()
    try:
        await p.locator("button[aria-label*='ext'],a[aria-label*='ext']").last.click(timeout=8000); await p.wait_for_timeout(5000); print('CLICK',p.url,await J(p))
    except Exception as e: print(repr(e)[:300])
    p=await g('HAR','https://jobsearch.harman.com/en_US/careers/SearchJobs/?2039=%5B60006%5D&2039_format=2669&listFilterMode=1&jobRecordsPerPage=20&jobOffset=0','',7000)
    h=await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().slice(0,60)+" => "+a.href)'); print([x[:170] for x in h if re.search(r'/\d{4,}|Folder|Detail|obId',x)][:12]); print(cut(await p.inner_text('main') if await p.locator('main').count() else '',900))
    c2=await b.new_context(); p=await c2.new_page(); R=[]
    p.on('request',lambda q:R.append(q) if 'recruiting-solutions' in q.url and q.method=='POST' else None)
    await p.goto('https://careers.knorr-bremse.com/Bendix/content/search/?locale=en_US'); await p.wait_for_timeout(9000)
    hd={k:v for k,v in R[0].headers.items() if k not in('host','content-length')}
    for flt in ("language eq 'en_US' and brand eq 'Bendix'","language eq 'en_US'"):
        x=await c2.request.post(R[0].url,headers=hd,data=json.dumps({"count":True,"search":"*","skip":0,"top":2,"filter":flt,"orderby":"datePosted desc"})); print('KB',x.status,cut(re.sub(r'"description": ?".*?[^\\\\]"','""',await x.text()),1800))
    print([q.post_data[:300] for q in R][:4])
    await shutdown_browser()
asyncio.run(main())
