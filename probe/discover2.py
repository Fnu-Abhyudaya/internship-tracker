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

SFX = GEN | set('GROUP GLOBAL INTERNATIONAL SERVICES SERVICE COMPANIES COMPANY AMERICA AMERICAS US USA NORTH HOLDINGS HOLDING PARTNERS DESIGN TECH ENERGY POWER MEDICAL MOTORS TOOL TOOLS MACHINE WORKS AEROSPACE AVIATION ROBOTICS AUTOMATION ELECTRIC PLASTICS METALS STEEL FOODS'.split())
def comp(s): return re.sub(r'[^a-z0-9]', '', s.lower())
def cands(r):
    o = []
    def add(x):
        if x and x not in o: o.append(x)
    for d in r.get('seed', []): add(d)
    N = list(dict.fromkeys([r['core']] + r['names']))[:4]
    for n in N:
        w = n.split(); v = [w]; y = [a for a in w if a != 'AND']
        if y != w: v.append(y)
        for a in v: add(comp(''.join(a)) + '.com')
    w = N[0].split(); j = comp(N[0]); y = [a for a in w if a not in ('AND', 'OF', 'THE')]
    if len(w) > 1: add('-'.join(y).lower() + '.com')
    for t in ('usa.com', 'us.com', 'inc.com', '.net', '.us', '.ai', '.io', 'corp.com', '.co', 'group.com', '.tech', '.org'):
        if len(j) <= 22: add(j + t)
    x = list(y)
    while len(x) > 1 and x[-1] in SFX:
        x = x[:-1]; k = comp(''.join(x))
        if len(k) >= 3:
            add(k + '.com')
            tail = comp(y[len(x)])
            for ab in {'technologies': 'tech', 'technology': 'tech', 'engineering': 'eng', 'engineers': 'eng', 'manufacturing': 'mfg', 'industries': 'ind', 'international': 'intl', 'laboratories': 'labs', 'systems': 'sys', 'associates': 'assoc', 'construction': 'const', 'electronics': 'elec', 'pharmaceuticals': 'pharma'}.get(tail, '').split(): add(k + ab + '.com')
            add(k + '.net'); add(k + 'usa.com'); add(k + '-usa.com'); add(k + 'inc.com')
    ini = ''.join(a[0] for a in y).lower()
    if len(ini) >= 3: add(ini + '.com'); add(ini + 'inc.com')
    if len(ini) >= 3 and y[-1] in ('ENGINEERING', 'ENGINEERS'): add(ini[:-1] + 'eng.com'); add(ini[:-1] + 'engineers.com')
    if len(y) > 2: add(comp(y[0] + y[1]) + '.com')
    return [d for d in o if len(d.split('.')[0]) > 1]
KW = {k: re.compile(v, re.I) for k, v in dict(
  mech=r'mechanical (engineer|design|system|component|assembl)\w*|\bcad\b|solidworks|autocad|finite element|\bcnc\b|machining|machine shop|\bhvac\b|thermal|hydraulic|pneumatic|robotic\w*|automation|turbine|propulsion|injection mold\w*|stamping|sheet metal|welding|fabricat\w*|tooling|prototyp\w*|bearings?|gearbox\w*|powertrain|actuator\w*',
  mfg=r'manufactur\w*|factory|production (facility|line|plant)|assembly line|iso 9001|as9100|iso 13485|iatf|\boem\b|supply chain',
  eng=r'engineering (services|firm|company|solutions|consult\w*|design)|product (design|development)|civil engineer\w*|structural engineer\w*|\bmep\b|aerospace|automotive|semiconductor\w*|medical device\w*|hardware|drone\w*|battery|batteries|energy storage|satellite\w*|vehicle\w*|consumer electronics|sensors?',
  it=r'software|\bIT (services|staffing|consulting|solutions)|staffing|cloud|cyber ?security|salesforce|\bsap\b|devops|web development|digital transformation|data analytics|\berp\b|recruit(ing|ment)|big data|app development|java\b|\.net\b',
  other=r'\blaw firm|attorney\w*|accounting|\bcpa\b|patient\w*|clinic\w*|dental|veterinar\w*|real estate|insurance|investment\w*|marketing agency|advertising|restaurant\w*|church|school|students|interior design|landscape architect\w*|fashion|apparel|jewelry').items()}
def strip(t): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|noscript|svg)\b.*?</\1>', ' ', t, flags=re.I | re.S))))
def words(s): return ' ' + re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', s.lower().replace('&', ' and '))).strip() + ' '
PARK = re.compile(r'domain (is|may be|name is) (available )?for sale|buy this domain|hugedomains|afternic|sedo(parking)?\.|parkingcrew|forsale|dan\.com|this domain|parked (free|domain)|domain.{0,20}expired|squadhelp|brandbucket|under construction|coming soon', re.I)
ABOUT = re.compile(r'about|contact|location|company|who[-_ ]we|facilit|office|imprint|legal|privacy', re.I)
async def site(s, r):
    res = {'tried': [], 'blocked': []}; best = -1; loop = asyncio.get_running_loop(); live = 0
    names = [words(n).strip() for n in dict.fromkeys([r['core']] + r['names'])][:4]; t0 = time.time()
    for i, d in enumerate(cands(r)):
        if live >= 6 or i >= 34 or time.time() - t0 > 240: break
        try: await asyncio.wait_for(loop.getaddrinfo(d.split('/')[0], 443), 6)
        except Exception: continue
        live += 1
        st, t, u = await get(s, 'https://' + d)
        if st == 0: st, t, u = await get(s, 'https://www.' + d)
        if st == 0: st, t, u = await get(s, 'http://' + d)
        res['tried'].append([d, st])
        if st in (401, 403, 405, 406, 429, 503) or (st == 200 and t is not None and len(t) < 700): res['blocked'].append(d)
        if st != 200 or not t or len(t) < 300: continue
        plain = strip(t)
        if PARK.search(plain[:3000] + u) and len(plain) < 5000: continue
        ti = re.search(r'<title[^>]*>(.*?)</title>', t, re.I | re.S); ti = strip(ti.group(1)) if ti else ''
        me = re.search(r'<meta[^>]+(?:name|property)=["\'](?:og:)?description["\'][^>]*content=["\'](.*?)["\']', t, re.I | re.S); me = strip(me.group(1))[:300] if me else ''
        sn = ' '.join(re.findall(r'property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)', t)[:1])
        txt = plain; pages = []; found = {}
        def add(x):
            for k, v in ats(x).items():
                cur = found.setdefault(k, [])
                for y in v:
                    if y not in cur and len(cur) < 6: cur.append(y)
        add(u + ' ' + t); L = links(u, t); host = urlparse(u).netloc.replace('www.', '')
        A = []
        for m in re.finditer(r'<a\b[^>]*?href\s*=\s*["\']([^"\'#]+)[^>]*>(.*?)</a>', t, re.I | re.S):
            h = urljoin(u, html.unescape(m.group(1).strip()))
            if host in h and h not in A and h not in L and ABOUT.search(urlparse(h).path + ' ' + re.sub(r'<[^>]+>', '', m.group(2))[:40]) and not re.search(r'\.(pdf|jpg|png)$', h): A.append(h)
        A.sort(key=lambda h: (not re.search('contact|location', h, re.I), not re.search('about|company', h, re.I), len(h)))
        for h in A[:4]:
            s2, t2, u2 = await get(s, h)
            if s2 == 200 and t2: txt += ' ' + strip(t2)
        if not L:
            for p in ('/careers', '/careers/', '/jobs', '/career', '/employment'): L.append(urljoin(u, p))
        l2 = []; ctx = ''
        for x in L[:5]:
            s2, t2, u2 = await get(s, x)
            if s2 == 200 and t2:
                q = strip(t2); txt += ' ' + q; ctx += ' ' + q[:4000]
                if u2 not in pages and (JOBW.search(u2) or JOBW.search(q[:1500])): pages.append(u2)
                add(u2 + ' ' + t2); l2 += [y for y in links(u2, t2) if y not in L and y not in l2]
            elif s2 in (401, 403, 429, 503) and x in links(u, t): pages.append(f'{x} !{s2}')
        l2.sort(key=lambda y: not re.search(r'open|search|current|position|jobs|view', y, re.I))
        for x in l2[:4]:
            s2, t2, u2 = await get(s, x)
            if s2 == 200 and t2: pages.append(u2); add(u2 + ' ' + t2)
        W = words(txt); T = words(ti + ' ' + sn + ' ' + me); low = txt.lower()
        cw = [w for w in words(r['core']).split() if w not in ('and', 'of', 'the')]
        ev = dict(phrase=[n for n in names if len(n) > 3 and f' {n} ' in W], legal=[n for n in names if re.search(rf' {re.escape(n)} (inc|llc|ltd|corp|corporation|incorporated|co|company|usa|us|america|north america|group|gmbh|plc|lp|holdings) ', W)],
            allw=all(f' {w} ' in W for w in cw), titlew=sum(f' {w} ' in T for w in cw) / max(1, len(cw)), titlec=any(comp(n) in comp(ti + sn) for n in names),
            dom=any(comp(n) == comp(d.rsplit('.', 1)[0]) or comp(n) == comp(host.rsplit('.', 1)[0]) for n in names),
            city=[c for c in r['cities'] if len(c) > 3 and c.lower() in low][:3], state=[x for x in r['states'] if STN.get(x, '~~').lower() in low or re.search(rf',? {x},? \d{{5}}\b', txt) or re.search(rf', {x}\b', txt)][:3])
        kw = {k: [len(set(m.group(0).lower() for m in v.finditer(txt))), len(v.findall(txt[:120000]))] for k, v in KW.items()}
        sc = 4*bool(ev['legal']) + 3*bool(ev['phrase']) + 3*bool(ev['city']) + bool(ev['state']) + 2*bool(ev['dom']) + 2*(ev['titlec'] or ev['titlew'] == 1) + ev['allw'] + (3 if d in r.get('seed', []) else 0) + .5*bool(found) + .5*bool(pages)
        cur = dict(d=d, u=u, title=ti[:120], desc=me[:200], ev=ev, kw=kw, pages=pages[:8], ats=found, sc=sc, text=plain[:500])
        res.setdefault('alts', []).append([d, round(sc, 1), ti[:60]])
        if sc > best: best = sc; res['site'] = cur
        if sc >= 11 or d in r.get('seed', []): break
    return res
async def one(r, sem, s, o):
    async with sem:
        if time.time() - T0 > BUDGET: o.append(dict(core=r['core'], skipped=1)); return
        try: a = await asyncio.wait_for(site(s, r), 420)
        except Exception as e: a = {'err': type(e).__name__}
        o.append(dict(core=r['core'], **a))
        if len(o) % 50 == 0: print(len(o), '/', len(rows), int(time.time()-T0), flush=True)
import signal
HB = [time.time()]
def alarm(*a):
    if time.time() - HB[0] > 15: HB[0] = time.time(); raise TimeoutError('stuck')
async def beat():
    while True: HB[0] = time.time(); await asyncio.sleep(1)
async def main():
    signal.signal(signal.SIGALRM, alarm); signal.setitimer(signal.ITIMER_REAL, 5, 5); bt = asyncio.create_task(beat())
    o = []; sem = asyncio.Semaphore(80)
    async with aiohttp.ClientSession(headers=UA, timeout=aiohttp.ClientTimeout(total=20, sock_connect=8), connector=aiohttp.TCPConnector(limit=200, ssl=False, ttl_dns_cache=600), max_line_size=32768, max_field_size=65536) as s:
        await asyncio.gather(*(one(r, sem, s, o) for r in rows))
    json.dump(o, open(out, 'w')); print('done', len(o), int(time.time()-T0))
asyncio.run(main())
