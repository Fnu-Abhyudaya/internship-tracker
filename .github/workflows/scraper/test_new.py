import asyncio, aiohttp, json, re, html
from collections import Counter
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import shutdown_browser
from .scrapers import greenhouse_scraper
greenhouse_scraper.is_within_last_24_hours=lambda *a,**k:True
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
async def main():
    async with aiohttp.ClientSession(headers=UA) as h:
        async with h.get('https://boards-api.greenhouse.io/v1/boards/spacex/jobs?content=true') as r: J=(await r.json())['jobs']
        X=[j for j in J if re.search(r'SpaceXAI|SpaceXSI|\bxAI\b',html.unescape(j['content']))]
        itar=[j for j in X if re.search(r'ITAR|U\.S\. citizen|export',html.unescape(j['content']))]
        print('spacex',len(J),'mention xAI',len(X),'of those ITAR/export',len(itar)); mech=[j for j in X if re.search('mechanical|manufactur|hardware|thermal|data ?center',j['title'],re.I)]
        print('mech-like',len(mech),'itar',sum(j in itar for j in mech)); 
        for j in mech[:8]:
            t=re.sub('<[^>]+>',' ',html.unescape(j['content'])); m=re.search(r'.{150}(ITAR|U\.S\. citizen).{250}',t,re.S); print(' -',j['title'],'|',j['location']['name'],'|',re.sub(r'\s+',' ',m.group(0)) if m else 'none')
        for f in ({}, {'country':['United States']},{'country':['United States of America']}):
            p={'lang':'en_us','country':'us','deviceType':'desktop','siteType':'external','pageName':'search-results','ddoKey':'refineSearch','jobs':True,'counts':True,'global':True,'all_fields':['country','state','category'],'keywords':'','sortBy':'Most recent','from':0,'size':5,'selected_fields':f}
            async with h.post('https://careers.honda.com/widgets',json=p) as r: d=(await r.json(content_type=None)).get('refineSearch') or {}
            D=d.get('data') or {}; print('HONDA',f,d.get('totalHits'),[(a.get('field'),dict(list(a.get('value',{}).items())[:4])) for a in D.get('aggregations',[])][:4],json.dumps((D.get('jobs') or [{}])[0])[:900])
    for s in get_all_scrapers():
        if s.company_name in ('Anthropic','SLB'):
            r=await s.run(); print('#####',s.company_name,len(r),s.errors); [print('  -',p.title,'|',p.location,'|',p.date_posted,p.url) for p in r[:30]]
    await shutdown_browser()
asyncio.run(main())
