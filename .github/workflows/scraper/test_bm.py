"""TEMPORARY probe."""
import asyncio, re
from .scrapers import oracle_scraper, greenhouse_scraper
oracle_scraper.is_within_last_24_hours = lambda *_: True
greenhouse_scraper.is_within_last_24_hours = lambda *_: True
from .scrapers.oracle_scraper import OracleHCMScraper as O
from .scrapers.adp_scraper import ADPScraper as A
from .scrapers.icims_scraper import ICIMSScraper as I
from .scrapers.playwright_scraper import PlaywrightScraper as P, get_browser, shutdown_browser
orc='.oraclecloud.com/hcmUI/CandidateExperience/en/sites/'
S=[O('Ford(efds)','https://efds.fa.em5'+orc+'CX_1/jobs'),
O('Vertiv','https://egup.fa.us2'+orc+'CX/jobs'),
O('Amneal','https://hcfa.fa.us2'+orc+'CX/jobs'),
O('Wells','https://hcsb.fa.us2'+orc+'CX_1/jobs'),
O('Mycronic','https://ehtv.fa.em2'+orc+'CX_1/jobs'),
A('UG2','https://myjobs.adp.com/ug2/cx/job-listing'),
A('Advics','https://myjobs.adp.com/advicscareers/cx/job-listing'),
A('Modineer','https://workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html?cid=582157cb-34cb-4bca-8237-ec7c1f3fd8d1&ccId=19000101_000001&lang=en_US'),
I('Titan','https://careers-usa-titanmaterials.icims.com/jobs/search?ss=1'),
P('Bristol Bay','https://jobs.dayforcehcm.com/bbch/BBCHCANDIDATEPORTAL'),
P('Cisco','https://careers.cisco.com/global/en/search-results?keywords=mechanical&from=0&s=1'),
P('Intuitive','https://careers.intuitive.com/en/jobs/?search=&country=United+States&pagesize=100'),
P('Omterra','https://jobs.omterra.com/en_US/jobs/Jobs/?29454=1899100&29454_format=11381&29457=102156&29457_format=11384&listFilterMode=1&folderRecordsPerPage=20&folderOffset=0'),
P('Zipline','https://www.zipline.com/careers'),
P('BlackSea','https://www.blacksea.tech/open-roles'),
P('Davies','https://davieseg.com/careers/'),
P('PFC','https://pfcbrakes.com/careers/'),
P('Bandit','https://banditchippers.com/careers/'),
P('Karma','https://secure3.entertimeonline.com/ta/6119018.careers?CareersSearch=&lang=en-US'),
P('AmazonAtoZ','https://atoz.amazon/en-us/jobs/search?q=mechanical&sort=RECENT'),
P('AmazonJobs','https://www.amazon.jobs/en/search?base_query=mechanical&loc_query=United+States&sort=recent'),
]
async def run(s,sem):
    async with sem:
        s.filter_internships=False
        out=[f'\n#### {s.company_name} {s.base_url}']
        try: r=await asyncio.wait_for(s.run(),170)
        except Exception as e: r=[]; out.append('EXC '+repr(e))
        out.append(f'jobs={len(r)} ok={s.pages_ok} err={s.errors[:3]}')
        out+= [f'  {j.title[:70]} | {j.location} | {str(j.date_posted)[:25]} | {j.url[:140]}' for j in r[:7]]
        if isinstance(s,(P,A)):
            try:
                b=await get_browser(); c=await b.new_context(user_agent=s.headers['User-Agent']); p=await c.new_page()
                reqs=[]
                p.on('request',lambda q:reqs.append(q.url) if q.resource_type in('xhr','fetch','document') else None)
                q=await p.goto(s.base_url,wait_until='domcontentloaded',timeout=45000); await p.wait_for_timeout(9000)
                out.append(f'PROBE status={q.status} final={p.url[:150]} title={await p.title()}')
                out.append('TEXT '+re.sub(r'\s+',' ',await p.inner_text('body'))[:900])
                out.append('FRAMES '+str([f.url[:160] for f in p.frames[1:8]]))
                out.append('REQ '+'\n   '.join(u[:200] for u in reqs if not re.search('google|facebook|cookie|onetrust|linkedin|doubleclick|clarity',u))[:3500])
                h=await p.eval_on_selector_all('a[href]','e=>e.map(a=>a.innerText.trim().slice(0,50)+" => "+a.href)')
                h=[x for x in h if re.search('job|career|position|opening|apply|role|recruit|\\d{4}',x,re.I)]
                out.append('LINKS '+'\n   '.join(x[:200] for x in h[:35]))
                await c.close()
            except Exception as e: out.append('PROBE EXC '+repr(e)[:300])
        print('\n'.join(out),flush=True)
async def main():
    sem=asyncio.Semaphore(5)
    await asyncio.gather(*[run(s,sem) for s in S]); await shutdown_browser()
asyncio.run(main())
