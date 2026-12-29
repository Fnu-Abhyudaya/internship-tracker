"""TEMP: run each candidate site through its real scraper class and report."""
import asyncio, aiohttp, json, re, sys, time, os
sys.path.insert(0, '.github/workflows')
from scraper.scrapers import (workday_scraper, greenhouse_scraper, oracle_scraper, generic_scraper,
    icims_scraper, taleo_scraper, playwright_scraper, successfactors_scraper, adp_scraper, feed_scrapers, board_scrapers, page_list_scraper)
from scraper.utils.keywords import matches_role_keywords, is_us_location, US_STATES
from scraper.utils.helpers import is_within_last_24_hours as real24
C = {}
for m in (workday_scraper, greenhouse_scraper, oracle_scraper, generic_scraper, icims_scraper, taleo_scraper, playwright_scraper, successfactors_scraper, adp_scraper, feed_scrapers, board_scrapers, page_list_scraper):
    for k, v in vars(m).items():
        if isinstance(v, type) and k.endswith('Scraper') and v.__module__ == m.__name__: C[k] = v
for m in (greenhouse_scraper, generic_scraper):
    if hasattr(m, 'is_within_last_24_hours'): m.is_within_last_24_hours = lambda d: True
oracle_scraper._is_recent = lambda d: True
for m in (oracle_scraper, successfactors_scraper): m.SEARCH_KEYWORDS = ['engineer']; m.MAX_PAGES = 3
if hasattr(playwright_scraper, 'MAX_PAGES'): playwright_scraper.MAX_PAGES = 2
for k in ('EightfoldScraper', 'DirectEmployersScraper', 'SuccessFactorsApiScraper'): C[k].MAX_PAGES = 3
feed_scrapers.MAX_PAGES = 3
src, shard, nsh, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
rows = json.load(open(src))[shard::nsh]
def age(t):
    t = (t or '').lower()
    if 'today' in t: return 0
    if 'yesterday' in t: return 1
    m = re.search(r'(\d+)\+? day', t)
    return int(m.group(1)) if m else 99
async def wd(s, sc, res):
    from urllib.parse import urlparse
    p = urlparse(sc.base_url); host = f'{p.scheme}://{p.hostname}'; site = [x for x in p.path.split('/') if x and x != 'en-US'][0]
    api = f'{host}/wday/cxs/{p.hostname.split(".")[0]}/{site}'
    ages, locs, titles, path = [], [], [], None
    for off in (0, 20, 40, 60):
        d = await sc._post_search(api + '/jobs', {'appliedFacets': {}, 'limit': 20, 'offset': off, 'searchText': ''})
        if not d: break
        if off == 0: res['total'] = d.get('total')
        J = d.get('jobPostings') or []
        ages += [age(j.get('postedOn')) for j in J]; titles += [j.get('title') for j in J]
        for j in J:
            l = j.get('locationsText') or ''
            if re.match(r'\d+ Loc', l): l = ' '.join((j.get('externalPath') or '').split('/')[2:3])
            locs.append(l)
        path = path or (J and J[0].get('externalPath'))
        if len(J) < 20: break
    res['sorted'] = all(a <= b for a, b in zip(ages, ages[1:])); res['ages'] = ages[::10]
    res['n'] = res.get('total') or len(titles); res['us'] = sum(is_us_location(l) for l in locs); res['seen'] = len(titles)
    res['sample'] = [[t, l] for t, l in zip(titles, locs)][:4]; res['match'] = sum(matches_role_keywords(t) for t in titles)
    res['locs'] = list(dict.fromkeys(locs))[:60]; res['nus'] = len({l for l in locs if is_us_location(l)})
    if path:
        async with s.get(api + path, headers={'Accept': 'application/json'}) as r: res['link'] = r.status; res['linkurl'] = f'{host}/{site}{path}'
async def wdus(s, sc, res):
    from urllib.parse import urlparse
    p = urlparse(sc.base_url); site = [x for x in p.path.split('/') if x and x != 'en-US'][0]
    api = f'{p.scheme}://{p.hostname}/wday/cxs/{p.hostname.split(".")[0]}/{site}/jobs'
    f = await sc._find_us_facet(api); res['facet'] = f; res['n'] = 0; res['us'] = 0
    if not f: return
    J = []
    for off in (0, 20, 40):
        d = await sc._post_search(api, {'appliedFacets': f, 'limit': 20, 'offset': off, 'searchText': ''})
        if not d: break
        if off == 0: res['n'] = d.get('total') or 0
        J += d.get('jobPostings') or []
        if len(d.get('jobPostings') or []) < 20: break
    ages = [age(j.get('postedOn')) for j in J]; res['sorted'] = all(a <= b for a, b in zip(ages, ages[1:])); res['ages'] = ages[::10]
    def loc(j):
        l = j.get('locationsText') or ''
        return ' '.join((j.get('externalPath') or '').split('/')[2:3]).replace('-', ' ') if re.match(r'\d+ Loc', l) else l
    L = [loc(j) for j in J]; res['seen'] = len(L); res['us'] = sum(is_us_location(l) for l in L); res['locs'] = [l for l in dict.fromkeys(L) if not is_us_location(l)][:15]
    res['sample'] = [[j.get('title'), l] for j, l in zip(J, L)][:4]
async def one(c, sem, s, o):
    async with sem:
        res = dict(c); t = time.time(); sc = None
        try:
            kw = dict(c['args']); sc = C[c['cls']](c['company'], **kw)
            if c['key'].endswith('|usf'):
                await asyncio.wait_for(wdus(s, sc, res), 300); await sc.close_session()
            elif c['cls'] == 'WorkdayScraper' and not c['key'].endswith('|real'):
                await asyncio.wait_for(wd(s, sc, res), 300); await sc.close_session()
            else:
                sc.filter_internships = False
                J = await asyncio.wait_for(sc.run(), 300)
                res['n'] = len(J); res['us'] = sum(is_us_location(j.location) and (j.location or 'N/A') != 'N/A' for j in J); res['noloc'] = sum((j.location or 'N/A') == 'N/A' for j in J)
                res['match'] = sum(matches_role_keywords(j.title) for j in J)
                res['locs'] = list(dict.fromkeys(j.location for j in J))[:60]; res['uscode'] = sum(bool(re.search(r'\bUSA?\b', j.location or '')) for j in J); res['urlplace'] = sum(bool(re.search(r'-[A-Z]{2}-\d{5}(-\d{4})?/\d+', j.url)) for j in J); res['urls'] = [j.url for j in J[:3]]
                res['sample'] = [[j.title, j.location, j.date_posted, j.url] for j in J[:14]]
                if J:
                    if c['cls'] == 'PlaywrightScraper': res['link'] = 'browser'
                    else:
                        try:
                            async with s.get(J[0].url) as r: res['link'] = r.status
                        except Exception as e: res['link'] = type(e).__name__
        except Exception as e: res['crash'] = f'{type(e).__name__}: {e}'[:200]
        if sc: res['ok'] = sc.pages_ok; res['errors'] = sc.errors[:3]
        res['secs'] = round(time.time() - t, 1); o.append(res)
        print(len(o), c['company'], c['cls'], res.get('n'), res.get('us'), res.get('link'), res['secs'], flush=True)
        json.dump(o, open(out, 'w'))
async def main():
    o = []; sem = asyncio.Semaphore(int(os.environ.get('CONC', '6')))
    async with aiohttp.ClientSession(headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}, timeout=aiohttp.ClientTimeout(total=30), connector=aiohttp.TCPConnector(ssl=False), max_line_size=32768, max_field_size=65536) as s:
        await asyncio.gather(*(one(c, sem, s, o) for c in rows))
    try: await playwright_scraper.shutdown_browser()
    except Exception: pass
asyncio.run(main())
