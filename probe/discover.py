"""TEMP: find career pages / job boards for a shard of employers."""
import asyncio, aiohttp, json, re, sys, html, time, socket
from urllib.parse import urljoin, urlparse, unquote
from collections import Counter
src, shard, nsh, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
rows = json.load(open(src))[shard::nsh]
T0 = time.time(); BUDGET = float(sys.argv[5]) if len(sys.argv) > 5 else 5400
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8', 'Accept-Language': 'en-US,en;q=0.5'}
GEN = set('TECHNOLOGIES TECHNOLOGY SYSTEMS SOLUTIONS INDUSTRIES MANUFACTURING ENGINEERING CORPORATE LABS LABORATORIES LABORATORY ENTERPRISES ENTERPRISE PRODUCTS AUTOMOTIVE PHARMACEUTICALS PHARMA ENGINEERS CONSULTING CONSULTANTS ASSOCIATES CONSTRUCTION AND ELECTRONICS SEMICONDUCTOR'.split())
CC = 'embed|js|v1|www|api|jobs|careers|static|assets|images|css|widget|en|en-us|support|help|cdn|app|public|scripts|hc|apply|login'
P = {
 'workday': r'([\w-]+)\.(wd\d+)\.myworkdayjobs(?:-impl)?\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)',
 'workdaysite': r'(wd\d+)\.myworkdaysite\.com/(?:[a-z]{2}-[A-Z]{2}/)?recruiting/([\w-]+)/([\w-]+)',
 'greenhouse': r'(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board(?:/js)?\?(?:[^"\'<> ]*&)?for=)?(\w+)',
 'greenhouse2': r'boards-api\.greenhouse\.io/v1/boards/(\w+)',
 'lever': r'jobs\.lever\.co/([\w.-]+)', 'lever2': r'api\.lever\.co/v0/postings/([\w.-]+)',
 'ashby': r'jobs\.ashbyhq\.com/([\w.%-]+)',
 'smartrecruiters': r'(?:careers|jobs)\.smartrecruiters\.com/(?:oneclick-ui/company/)?([\w-]+)',
 'workable': r'apply\.workable\.com/(?!api)([\w-]+)', 'workable2': r'//([\w-]+)\.workable\.com',
 'bamboohr': r'//([\w-]+)\.bamboohr\.com',
 'paylocity': r'recruiting\.paylocity\.com/(?:recruiting/jobs/All|Recruiting/Jobs/All|recruiting/v2/api/feed/jobs)/([0-9a-fA-F-]{36})',
 'ukgpro': r'(recruiting2?)\.ultipro\.(com|ca)/(\w+)/JobBoard/([0-9a-fA-F-]{36})',
 'dayforce': r'(?:jobs|www)\.dayforcehcm\.com/(?:CandidatePortal/)?(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)/([\w-]+)',
 'paycom': r'paycomonline\.net/v4/ats/web\.php/(?:jobs|portal)[^"\'<> ]*?(?:clientkey=|portal/)([0-9A-Fa-f]{20,})',
 'adpwfn': r'workforcenow\.adp\.com/[^"\'<> ]*?cid=([0-9a-f-]{36})(?:[^"\'<> ]*?ccId=(\w+))?',
 'adpmy': r'myjobs\.adp\.com/([\w-]+)',
 'icims': r'//([\w-]+)\.icims\.com', 'jazz': r'//([\w-]+)\.applytojob\.com', 'breezy': r'//([\w-]+)\.breezy\.hr',
 'rippling': r'ats\.rippling\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)', 'jobvite': r'jobs\.jobvite\.com/(?:careers/)?([\w-]+)',
 'oracle': r'([\w.-]+\.oraclecloud\.com)/hcmUI/CandidateExperience/[\w-]+/sites/([\w-]+)',
 'taleo': r'//([\w.-]+)\.taleo\.net', 'successfactors': r'((?:rmkcdn|career\w*|jobs2web|performancemanager\w*)\.successfactors\.(?:com|eu))',
 'phenom': r'(phenompeople|phenom\.com|phApp)', 'eightfold': r'//([\w-]+)\.eightfold\.ai', 'avature': r'//([\w-]+)\.avature\.net',
 'paycor': r'recruitingbypaycor\.com/career/\w+\.action\?clientId=(\w+)', 'ukgready': r'//([\w.]*entertimeonline\.com/ta/\w+)\.careers',
 'isolved': r'//([\w-]+)\.isolvedhire\.com', 'applicantpro': r'//([\w-]+)\.applicantpro\.com', 'teamtailor': r'//([\w-]+)\.teamtailor\.com',
 'recruitee': r'//([\w-]+)\.recruitee\.com', 'pinpoint': r'//([\w-]+)\.pinpointhq\.com', 'gusto': r'jobs\.gusto\.com/boards/([\w-]+)',
 'trinet': r'app\.trinethire\.com/companies/([\w-]+)', 'clearco': r'//([\w-]+)\.clearcompany\.com', 'jobsdot': r'//([\w-]+)\.jobs/',
 'hrmdirect': r'//([\w-]+)\.hrmdirect\.com', 'silkroad': r'jobs\.silkroad\.com/(\w+)/(\w+)', 'applicantstack': r'//([\w-]+)\.applicantstack\.com',
 'dover': r'app\.dover\.(?:com|io)/(?:jobs|apply|dover/careers)/([\w-]+)', 'kula': r'careers\.kula\.ai/([\w-]+)', 'gem': r'jobs\.gem\.com/([\w-]+)', 'polymer': r'jobs\.polymer\.co/([\w-]+)',
}
P = {k: re.compile(v, re.I if k not in ('workday',) else 0) for k, v in P.items()}
BAD = re.compile(rf'^({CC})$', re.I)
JOBW = re.compile(r'career|\bjobs?\b|join[-_ ]?(us|our|the)|employment|opportunit|work[-_ ]?(with|at|for)|hiring|open[-_ ]?(position|role)|opening|vacanc|we-?re-hiring', re.I)
def ats(text):
    text = html.unescape(text).replace('\\/', '/')
    f = {}
    for k, rx in P.items():
        c = Counter(m.groups('') for m in rx.finditer(text))
        c = [list(g) for g, _ in c.most_common(6) if not BAD.match(g[0])]
        if c: f[re.sub(r'2$', '', k)] = f.get(re.sub(r'2$', '', k), []) + c
    return f
class Rate:
    def __init__(s, rps): s.gap = 1/rps; s.t = 0; s.l = asyncio.Lock()
    async def __call__(s):
        async with s.l:
            w = s.t + s.gap - time.time()
            if w > 0: await asyncio.sleep(w)
            s.t = time.time()
R = {k: Rate(v) for k, v in dict(gh=3, lever=2.5, ashby=2.5, sr=2, wd=5).items()}
async def get(s, url, js=False, limit=900000, **kw):
    try:
        async with s.get(url, allow_redirects=True, max_redirects=8, **kw) as r:
            if js: return r.status, (await r.json(content_type=None)) if r.status == 200 else None, str(r.url)
            ct = r.headers.get('content-type', '')
            if ct and not re.search(r'html|text|xml|json', ct): return r.status, '', str(r.url)
            b = await r.content.read(1)
            chunks = [b]; n = 1
            async for c in r.content.iter_chunked(65536):
                chunks.append(c); n += len(c)
                if n > limit: break
            return r.status, b''.join(chunks).decode(r.get_encoding() if r.charset else 'utf-8', 'replace'), str(r.url)
    except Exception as e:
        return 0, None, type(e).__name__
def slugs(r):
    o = []
    for n in [r['core']] + r['names']:
        w = n.split()
        v = [w]
        x = list(w)
        while len(x) > 1 and x[-1] in GEN: x = x[:-1]
        if x != w: v.append(x)
        y = [a for a in w if a != 'AND']
        if y != w: v.append(y)
        for a in v:
            j = ''.join(a).lower()
            if len(j) > 1 and j not in o: o.append(j)
            h = '-'.join(a).lower()
            if len(a) > 1 and h not in o: o.append(h)
    return o[:8]
def links(base, t):
    o = []
    for m in re.finditer(r'<a\b[^>]*?href\s*=\s*["\']([^"\'#]+)[^>]*>(.*?)</a>', t, re.I | re.S):
        h, x = html.unescape(m.group(1).strip()), re.sub(r'<[^>]+>', ' ', m.group(2))[:120]
        if h.startswith(('mailto', 'tel', 'javascript')): continue
        if JOBW.search(x) or JOBW.search(urlparse(h).path):
            u = urljoin(base, h)
            if u.startswith('http') and u not in o and not re.search(r'\.(pdf|jpg|png|docx?)$|linkedin|facebook|indeed|glassdoor|twitter|instagram', u, re.I): o.append(u)
    o.sort(key=lambda u: (not re.search('career|jobs', u, re.I), len(u)))
    return o
STN = dict(AL='Alabama',AK='Alaska',AZ='Arizona',AR='Arkansas',CA='California',CO='Colorado',CT='Connecticut',DE='Delaware',FL='Florida',GA='Georgia',HI='Hawaii',ID='Idaho',IL='Illinois',IN='Indiana',IA='Iowa',KS='Kansas',KY='Kentucky',LA='Louisiana',ME='Maine',MD='Maryland',MA='Massachusetts',MI='Michigan',MN='Minnesota',MS='Mississippi',MO='Missouri',MT='Montana',NE='Nebraska',NV='Nevada',NH='New Hampshire',NJ='New Jersey',NM='New Mexico',NY='New York',NC='North Carolina',ND='North Dakota',OH='Ohio',OK='Oklahoma',OR='Oregon',PA='Pennsylvania',RI='Rhode Island',SC='South Carolina',SD='South Dakota',TN='Tennessee',TX='Texas',UT='Utah',VT='Vermont',VA='Virginia',WA='Washington',WV='West Virginia',WI='Wisconsin',WY='Wyoming')
def place_ev(r, text):
    low = text.lower()
    c = [x for x in r['cities'] if len(x) > 3 and x.lower() in low]
    s = [x for x in r['states'] if STN.get(x, '~~').lower() in low or re.search(rf'\b{x}\b', text)]
    return [bool(c), bool(s)]
async def site(s, r, sl):
    res = {}
    pre = r.get('dom', [])
    cand = [x + '.com' for x in sl if '-' not in x][:3] + [x + '.com' for x in sl if '-' in x][:1]
    j = sl[0]; cand += [j + t for t in ('.ai', '.io', 'usa.com', 'inc.com', '.net')]
    if len(r['core'].split()) > 1: cand.append(r['core'].split()[0].lower() + '.com')
    loop = asyncio.get_running_loop(); tried = 0
    for d in dict.fromkeys(pre + cand):
        if tried >= 3 + len(pre): break
        try: await asyncio.wait_for(loop.getaddrinfo(d.split('/')[0], 443), 6)
        except Exception: continue
        tried += 1
        st, t, u = await get(s, 'https://' + d)
        if st == 0: st, t, u = await get(s, 'https://www.' + d)
        if st in (401, 403, 405, 406, 429, 503) or (st == 200 and t and len(t) < 600):
            res.setdefault('blocked', []).append([d, st]); 
        if st != 200 or not t or len(t) < 300: continue
        if re.search(r'domain (is|may be) for sale|buy this domain|hugedomains|afternic|sedoparking|parkingcrew|godaddy\.com/forsale|dan\.com', t[:60000] + u, re.I): continue
        ti = re.search(r'<title[^>]*>(.*?)</title>', t, re.I | re.S)
        plain = re.sub(r'<(script|style)\b.*?</\1>', ' ', t, flags=re.I | re.S)
        plain = html.unescape(re.sub(r'<[^>]+>', ' ', plain))
        ev = place_ev(r, plain); found = {}; pages = []
        def add(t, u):
            for k, v in ats(u + ' ' + t).items():
                cur = found.setdefault(k, [])
                for x in v:
                    if x not in cur and len(cur) < 6: cur.append(x)
        add(t, u); L = links(u, t)
        if not L:
            for p in ('/careers', '/careers/', '/jobs'): L.append(urljoin(u, p))
        l2 = []
        for x in L[:4]:
            st2, t2, u2 = await get(s, x)
            if st2 == 200 and t2:
                pages.append(u2); add(t2, u2); l2 += [y for y in links(u2, t2) if y not in L and y not in l2]
                a = place_ev(r, re.sub(r'<[^>]+>', ' ', t2)); ev = [ev[0] or a[0], ev[1] or a[1]]
            elif x.startswith('http'): pages.append(f'{x} !{st2}')
        l2.sort(key=lambda y: not re.search(r'open|search|current|position|jobs|view', y, re.I))
        for x in l2[:4]:
            st2, t2, u2 = await get(s, x)
            if st2 == 200 and t2: pages.append(u2); add(t2, u2)
        ev2 = ev
        new = dict(domain=urlparse(u).netloc, guess=d, title=re.sub(r'\s+', ' ', html.unescape(ti.group(1)))[:120] if ti else '', ev=ev2, pages=pages[:8], ats=found, plain_has=[w for w in r['core'].split()[:3] if w.lower() in plain.lower()])
        sc = 3*bool(found) + 2*ev2[0] + ev2[1] + bool([p for p in pages if '!' not in p])
        if sc > res.get('sc', -1): res.update(new, sc=sc)
        if found or ev[0]: break
    return res
async def boards(s, r, sl):
    f = []
    locs = lambda L: [x for x, _ in Counter(x for x in L if x).most_common(12)]
    js = ([x for x in sl if '-' not in x] + r.get('wd', []))[:6]
    for x in js:
        await R['gh']()
        st, d, _ = await get(s, f'https://boards-api.greenhouse.io/v1/boards/{x}/jobs', js=True)
        if st == 200 and d and d.get('jobs'):
            J = d['jobs']; f.append(['greenhouse', x, len(J), J[0].get('company_name'), locs((j.get('location') or {}).get('name') for j in J), [j['title'] for j in J[:4]]])
    for x in sl[:3]:
        await R['ashby']()
        st, d, _ = await get(s, f'https://api.ashbyhq.com/posting-api/job-board/{x}', js=True)
        if st == 200 and d and d.get('jobs'):
            J = d['jobs']; f.append(['ashby', x, len(J), None, locs(j.get('location') for j in J), [j['title'] for j in J[:4]]])
        await R['lever']()
        st, d, _ = await get(s, f'https://api.lever.co/v0/postings/{x}?mode=json&limit=60', js=True)
        if st == 200 and isinstance(d, list) and d:
            f.append(['lever', x, len(d), None, locs((j.get('categories') or {}).get('location') for j in d), [j.get('text') for j in d[:4]]])
    for x in js[:2]:
        await R['sr']()
        st, d, _ = await get(s, f'https://api.smartrecruiters.com/v1/companies/{x}/postings?limit=20&country=us', js=True)
        if st == 200 and d and d.get('totalFound'):
            J = d['content']; f.append(['smartrecruiters', x, d['totalFound'], (J[0].get('company') or {}).get('name'), locs((j.get('location') or {}).get('fullLocation') for j in J), [j.get('name') for j in J[:4]]])
    if r['ap'] >= (5 if r['naics'] in ('31','23','22','21','48','42','55') else 20):
        for x in r.get('wd') or js[:2]:
            for wd in ('wd1','wd5','wd3','wd12','wd10','wd2','wd4','wd103','wd108','wd105','wd501','wd502','wd503','wd504','wd505') if r.get('wd') else ('wd1', 'wd5', 'wd3', 'wd12', 'wd501', 'wd503', 'wd108'):
                await R['wd']()
                st, d, u = await get(s, f'https://{x}.{wd}.myworkdayjobs.com/robots.txt')
                if st == 200 and d and 'itemap' in d:
                    f.append(['workday', x, wd, re.findall(r'myworkdayjobs\.com/([\w-]+)/siteMap', d)[:12]]); break
    return f
async def one(r, sem, s, o):
    async with sem:
        if time.time() - T0 > BUDGET: o.append(dict(core=r['core'], skipped=1)); return
        sl = slugs(r)
        try: a, b = await asyncio.wait_for(asyncio.gather(site(s, r, sl), boards(s, r, sl)), 400)
        except Exception as e: a, b = {'err': type(e).__name__}, []
        o.append(dict(core=r['core'], site=a, boards=b))
        if len(o) % 50 == 0: print(len(o), '/', len(rows), int(time.time()-T0), flush=True)
async def main():
    o = []; sem = asyncio.Semaphore(90)
    async with aiohttp.ClientSession(headers=UA, timeout=aiohttp.ClientTimeout(total=20, sock_connect=8), connector=aiohttp.TCPConnector(limit=200, ssl=False, ttl_dns_cache=600), max_line_size=32768, max_field_size=65536) as s:
        await asyncio.gather(*(one(r, sem, s, o) for r in rows))
    json.dump(o, open(out, 'w'))
    print('done', len(o), int(time.time()-T0))
asyncio.run(main())
