"""TEMPORARY."""
import asyncio,re,time
from . import main as M
from .utils.keywords_old import matches_role_keywords as old
from .utils.seen_tracker import load_history, filter_new_postings
from .scrapers import playwright_scraper as ps
t=time.time(); posts,stats,issues=asyncio.run(M.run_all_scrapers()); print('SECS',time.time()-t)
kept=M.deduplicate_within_run(M.final_filter(posts)); add=[p for p in kept if not old(p.title)]
print('KEPT',len(kept),'NEWLY MATCHED',len(add),'unseen total',len(filter_new_postings(kept,load_history())))
for p in add: print('  +',p.company,'|',p.title[:90],'|',p.location[:40])
for i in issues: print('ISSUE',i.status,'|',i.company,'|',i.details[:120].replace('\n',' '))
ps._browser_lock=asyncio.Lock()
U='''https://fellowproducts.com/pages/careers
https://jobs.nokia.com/en/sites/CX_1/jobs
https://jobs.freseniusmedicalcare.com/?location_name=United%20States&location_type=4&sort_by=update_date
https://aecom.jobs/locations/usa/jobs/?sort=date
https://careers.na.panasonic.com/
https://careers.na.panasonic.com/jobs
https://careers.aprilaire.com/jobs
https://careers.amd.com/careers-home/jobs?limit=100
https://careers-ssoe.icims.com/jobs/search?ss=1
https://www.ssoe.com/careers/
https://www.marvin.com/careers
https://emcorgroup.com/careers
https://www.dynonobel.com/careers/
https://phh.tbe.taleo.net/phh02/ats/careers/v2/searchResults?org=DYNONOBEL&cws=43'''.split()
async def pr():
    b=await ps.get_browser()
    async def one(u):
        c=await b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'); p=await c.new_page(); R=[]; p.on('request',lambda q:R.append(q.url)); o=['\n#### '+u]
        try:
            q=await p.goto(u,wait_until='commit',timeout=60000); await p.wait_for_timeout(12000)
            o.append(f'{q.status} {p.url[:140]} | {await p.title()}'); o.append(' '.join((await p.inner_text('body')).split())[:350])
            o.append('FR '+str([f.url[:150] for f in p.frames[1:5]]))
            h=await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().replace(/\\s+/g," ").slice(0,50)+" => "+a.href)')
            o+= ['  '+x[:190] for x in dict.fromkeys(h) if re.search('job|career|opening|icims|workday|greenhouse|ashby|lever|oraclecloud',x,re.I)][:14]
            o.append('REQ '+str(list(dict.fromkeys(x[:150] for x in R if re.search('oraclecloud|hcmRest|/api/|greenhouse|ashby|lever|workday|icims|graphql|search',x)))[:10]))
        except Exception as e: o.append('EXC '+repr(e)[:200])
        print('\n'.join(o)); await c.close()
    for u in U: await one(u)
    await ps.shutdown_browser()
asyncio.run(pr())
