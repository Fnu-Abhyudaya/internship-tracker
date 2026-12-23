"""TEMPORARY."""
import asyncio,re,json,time
from . import main as M
from .scrapers import oracle_scraper as o, workday_scraper as w
o._is_recent=lambda *_:True; w.is_within_last_24_hours=lambda *_:True; o.MAX_PAGES=1; w.MAX_PAGES=2
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import get_browser, shutdown_browser
N='ASML|Bendix (Knorr-Bremse)'.split('|')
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
    p=await g('HAR','https://jobsearch.harman.com/en_US/careers/SearchJobs/?2039=%5B60006%5D&2039_format=2669&listFilterMode=1&jobRecordsPerPage=20&jobOffset=0','',7000)
    print(cut(await p.locator('a[href*="/JobDetail/"]').first.evaluate('e=>(e.closest("article,li,tr")||e.parentElement.parentElement.parentElement).outerHTML'),1800))
    print(await p.evaluate("()=>[...document.querySelectorAll('select')].map(s=>[s.name,s.id,[...s.options].filter(o=>o.selected||/united states|usa/i.test(o.text)).map(o=>o.value+'='+o.text)])"))
    print(await p.evaluate("()=>[...document.querySelectorAll('[class*=ilter] a, [class*=ilter] span, [class*=ilter] label')].map(e=>e.innerText.trim().slice(0,60)).filter(Boolean).slice(0,40)"))
    print(await p.evaluate("()=>[...document.querySelectorAll('input[type=checkbox],input[type=hidden]')].map(e=>[e.name,e.value,(e.labels&&e.labels[0]||{}).innerText||'']).filter(x=>/united states|2039/i.test(x.join())).slice(0,12)"))
    print(await p.evaluate("()=>[...document.querySelectorAll('[aria-label*=\"ort\"]')].map(e=>e.outerHTML.slice(0,200)).slice(0,4)"))
    await shutdown_browser()
asyncio.run(main())
