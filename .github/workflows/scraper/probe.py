import asyncio, json, re
import aiohttp
from playwright.async_api import async_playwright
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
SITES={
'Tesla':['https://www.tesla.com/careers/search/'],'AMD':['https://careers.amd.com/careers-home/jobs'],'Rivian':['https://careers.rivian.com/','https://rivian.com/careers'],'WSP':['https://www.wsp.com/en-us/careers'],
'Intuitive Surgical':['https://careers.intuitive.com/en/','https://www.intuitive.com/en-us/about-us/careers'],'Stellantis':['https://careers.stellantis.com/'],'Samsung Austin Semiconductor':['https://semiconductor.samsung.com/us/sas/careers/','https://www.samsungaustinsemiconductor.com/careers'],'SLB':['https://careers.slb.com/','https://careers.slb.com/job-listing'],
'Zimmer Biomet':['https://www.zimmerbiomet.com/en/careers.html','https://careers.zimmerbiomet.com/'],'Kiewit':['https://kiewitcareers.kiewit.com/','https://www.kiewit.com/careers/'],'Schneider Electric':['https://careers.se.com/','https://careers.se.com/global/en/search-results'],'Burns & McDonnell':['https://www.burnsmcd.com/careers','https://burnsmcd.jobs/'],
'Microchip':['https://careers.microchip.com/','https://www.microchip.com/en-us/about/careers'],'TSMC Arizona':['https://careers.tsmc.com/','https://www.tsmc.com/static/abouttsmcaz/index.htm'],'Western Digital':['https://jobs.smartrecruiters.com/WesternDigital','https://www.westerndigital.com/company/careers'],'onsemi':['https://www.onsemi.com/careers','https://www.onsemi.com/company/careers'],
'Joby Aviation':['https://www.jobyaviation.com/careers/'],'NXP':['https://www.nxp.com/company/about-nxp/careers:CAREERS'],'Keysight':['https://jobs.keysight.com/','https://www.keysight.com/us/en/about/careers.html'],'Molex':['https://www.molex.com/en-us/about/careers','https://jobs.kochcareers.com/','https://careers.molex.com/'],
'Infineon':['https://www.infineon.com/careers','https://jobs.infineon.com/'],'Symbotic':['https://www.symbotic.com/careers/','https://www.symbotic.com/about/careers/'],'PACCAR':['https://www.paccar.com/careers/','https://jobs.paccar.com/'],'Fuyao Glass America':['https://www.fuyaousa.com/careers','https://fuyaousa.com/'],
'Honda':['https://careers.honda.com/','https://careers.honda.com/us/en/search-results'],'Dematic':['https://www.dematic.com/en-us/about/careers/','https://www.kiongroup.com/en/Career/'],'Valeo':['https://www.valeo.com/en/find-a-job-or-internship/','https://www.valeo.com/en/careers/'],'CNH Industrial':['https://www.cnh.com/en-US/Careers','https://careers.cnh.com/'],
'Gulfstream':['https://www.gulfstream.com/en/careers/','https://careers.gulfstream.com/'],'Black & Veatch':['https://www.bv.com/careers','https://www.bv.com/en-US/careers','https://careers.bv.com/'],'Qorvo':['https://www.qorvo.com/careers','https://careers.qorvo.com/'],'Garmin':['https://careers.garmin.com/','https://www.garmin.com/en-US/careers/'],
'Lennox':['https://www.lennox.com/careers','https://jobs.lennox.com/','https://careers.lennox.com/'],'Lear':['https://jobs.lear.com/','https://www.lear.com/careers'],'First Solar':['https://www.firstsolar.com/en/About-Us/Careers','https://careers.firstsolar.com/'],'Bloom Energy':['https://www.bloomenergy.com/careers/'],
'Whirlpool':['https://www.whirlpoolcareers.com/','https://careers.whirlpool.com/'],'Teradyne':['https://www.teradyne.com/careers/','https://jobs.teradyne.com/']}
PAT=re.compile(r'https?://[^\s"\'<>\\]*(?:myworkdayjobs\.com|myworkdaysite\.com|greenhouse\.io|lever\.co|ashbyhq\.com|smartrecruiters\.com|oraclecloud\.com|icims\.com|eightfold\.ai|successfactors\.(?:com|eu)|jobs2web\.com|taleo\.net|phenompeople\.com|avature\.net|dayforcehcm\.com|ultipro\.com|ukg\.net|paylocity\.com|jobvite\.com|paradox\.ai|bamboohr\.com|workable\.com|adp\.com|tal\.net|radancy|tbcdn\.talentbrew\.com)[^\s"\'<>\\]*',re.I)
async def main():
    out={}
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--no-sandbox'])
        sem=asyncio.Semaphore(6)
        async def go(n,us):
            async with sem:
                res=[]
                for u in us:
                    c=await b.new_context(user_agent=UA['User-Agent'],viewport={'width':1400,'height':900}); pg=await c.new_page(); net=set()
                    pg.on('request',lambda r:net.add(r.url) if PAT.match(r.url) or '/api/pcsx' in r.url or '/widgets' in r.url or 'services/recruiting' in r.url else None)
                    try:
                        r=await pg.goto(u,wait_until='domcontentloaded',timeout=40000); await pg.wait_for_timeout(6000)
                        h=await pg.content(); hr=await pg.evaluate("[...document.querySelectorAll('a')].map(a=>a.innerText.trim().slice(0,30)+' => '+a.href)")
                        res.append(dict(u=u,st=r.status if r else None,final=pg.url,title=(await pg.title())[:80],ats=sorted(set(PAT.findall(h)))[:12],net=sorted(x[:200] for x in net)[:8],links=[x[:200] for x in dict.fromkeys(hr) if re.search(r'search|job|opening|position|vacan|opportun|apply',x,re.I)][:15]))
                    except Exception as e: res.append(dict(u=u,err=str(e)[:150]))
                    await c.close()
                out[n]=res; print(n,flush=True)
        await asyncio.gather(*(go(n,u) for n,u in SITES.items()))
        await b.close()
    json.dump(out,open('/tmp/probe.json','w'),indent=0)
asyncio.run(main())
