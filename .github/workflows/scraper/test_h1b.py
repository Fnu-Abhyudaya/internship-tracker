import asyncio, json, time, subprocess, re
import scraper.scrapers.greenhouse_scraper as g, scraper.scrapers.workday_scraper as w, scraper.scrapers.oracle_scraper as o, scraper.scrapers.generic_scraper as gn
for m in (g,w,gn): m.is_within_last_24_hours=lambda *_:True
o._is_recent=lambda *_:True
g.MAX_JOBS=2000
from scraper.scrapers.company_configs import get_all_scrapers
from scraper.scrapers.playwright_scraper import shutdown_browser
import os
names=set(json.load(open('scraper/test_names.json')))
only=os.environ.get('ONLY')
async def one(s,sem,out,jobs):
    async with sem:
        t=time.time()
        try: r=await asyncio.wait_for(s.run(),900)
        except asyncio.TimeoutError: r=[]; s.errors.append('TIMEOUT900')
        out.append(dict(name=s.company_name,n=len(r),sec=round(time.time()-t),ok=s.pages_ok,err=list(dict.fromkeys(s.errors))[:3],nerr=len(s.errors),sample=[(j.title,j.location,j.date_posted,j.url) for j in r[:3]]))
        jobs+= [dict(title=j.title,company=j.company,url=j.url,location=j.location,date=j.date_posted) for j in r]
        print(s.company_name,len(r),flush=True)
async def main():
    S=[s for s in get_all_scrapers() if s.company_name in names]
    from scraper.scrapers import company_configs as c
    X=[c.WorkdayScraper('X NXP','https://nxp.myworkdayjobs.com/careers'),c.WorkdayScraper('X Dematic','https://kiongroup.wd3.myworkdayjobs.com/KION_SCS'),c.WorkdayScraper('X Valeo','https://valeo.wd3.myworkdayjobs.com/valeo_jobs'),c.WorkdayScraper('X Bloom Energy','https://bloomenergy.wd1.myworkdayjobs.com/BloomEnergyCareers'),c.WorkdayScraper('X Samsung','https://sec.wd3.myworkdayjobs.com/Samsung_Careers'),
    c.OracleHCMScraper('X onsemi','https://hctz.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs'),c.OracleHCMScraper('X First Solar','https://fa-esbv-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'),
    c.PhenomScraper('X Zimmer Biomet','https://careers.zimmerbiomet.com/us/en/search-results'),c.PhenomScraper('X Honda','https://careers.honda.com/us/en/search-results'),
    c.EightfoldScraper('X Infineon','https://jobs.infineon.com/careers',domain='infineon.com'),c.DirectEmployersScraper('X Burns & McDonnell','https://burnsmcd.jobs/'),
    c.ICIMSScraper('X Joby','https://careers-jobyaviation.icims.com/jobs/search?ss=1'),c.ICIMSScraper('X Lennox','https://globalcareers-lennox.icims.com/jobs/search?ss=1'),
    c.PlaywrightScraper('X Molex','https://koch.avature.net/en_US/careers/SearchJobs/molex?jobRecordsPerPage=20&jobOffset=0',job_link_pattern=r'/JobDetail/',pattern_only=True),
    c.PlaywrightScraper('X Symbotic','https://www.symbotic.com/careers/jobs/'),c.PlaywrightScraper('X SLB','https://careers.slb.com/job-listing'),c.PlaywrightScraper('X Stellantis','https://careers.stellantis.com/job-search-results/'),c.PlaywrightScraper('X Western Digital','https://careers.smartrecruiters.com/WesternDigital',job_link_pattern=r'/WesternDigital/\d+')]
    for n,h in [('Kiewit','kiewitcareers.kiewit.com'),('PACCAR','jobs.paccar.com'),('Qorvo','careers.qorvo.com'),('Black & Veatch','careers.bv.com'),('CNH','join.cnh.com'),('Lear','jobs.lear.com'),('Teradyne','jobs.teradyne.com'),('Whirlpool','jobs.whirlpool.com')]:
        X+=[c.SuccessFactorsScraper('X '+n+' old',f'https://{h}/search/'),c.SuccessFactorsApiScraper('X '+n+' new',f'https://{h}/')]
    X=[]
    print(len(S)); out,jobs=[],[]
    t=time.time(); sem=asyncio.Semaphore(8)
    await asyncio.gather(*(one(s,sem,out,jobs) for s in S))
    await shutdown_browser()
    json.dump(dict(total=round(time.time()-t),res=out),open('/tmp/res.json','w'),indent=0)
    json.dump(jobs,open('/tmp/jobs.json','w'))
asyncio.run(main())
