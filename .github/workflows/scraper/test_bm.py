"""TEMPORARY."""
import asyncio,re,json,time
from . import main as M
from .scrapers import oracle_scraper as o, workday_scraper as w
o._is_recent=lambda *_:True; w.is_within_last_24_hours=lambda *_:True; o.MAX_PAGES=1; w.MAX_PAGES=2
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import get_browser, shutdown_browser
N='Apple|ASML|HARMAN|Fresenius Medical Care|Fellow Products|Nokia|Dyno Nobel|Landis+Gyr|ZF Group|Hyundai|ITW|Applied Materials|Fortive|AECOM|Cummins|Modine|Atlas Copco|Bendix (Knorr-Bremse)'.split('|')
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
    try: print(cut(await p.locator('a[href*="-j0"]').first.evaluate('e=>e.outerHTML'),1500))
    except Exception as e: print(repr(e)[:200])
    for u in ('https://www.promachbuilt.com/careers/','https://recruiting.ultipro.com/PRO1027PROMA/JobBoard/4f2e6cdb-74ae-4dd0-a40e-ad85f30f189c/'):
        p=await g('PM',u,'',9000); print(p.url,cut(await p.inner_text('body'),500)); print([h[:200] for h in await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().slice(0,50)+" => "+a.href)') if re.search('ultipro|ukg|job|career|workday|icims',h,re.I)][:20])
    p=await c.new_page(); R=[]; p.on('request',lambda q:R.append(q.post_data) if '/v1/jobs' in q.url else None); await p.goto('https://jobs.danfoss.com/search/?searchResultView=LIST&facetFilters=%7B%22jobLocationCountry%22%3A%5B%22United+States%22%5D%7D&pageNumber=0&sortBy=date'); await p.wait_for_timeout(9000); print('DANFOSS',R,cut(await p.inner_text('body'),400))
    await shutdown_browser()
asyncio.run(main())
