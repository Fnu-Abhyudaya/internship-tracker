"""TEMP: open career pages in a real browser and report what job list they hold."""
import asyncio, json, re, sys, time, html
from urllib.parse import urlparse
from playwright.async_api import async_playwright
src, shard, nsh, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
CONC = int(sys.argv[5]) if len(sys.argv) > 5 else 8
rows = json.load(open(src))[shard::nsh]; T0 = time.time(); BUDGET = 4800
code = open('probe/discover.py').read()
from collections import Counter
exec(code[code.index("CC = 'embed"):code.index('class Rate')], globals())
JS = '''() => { const o=[]; for (const a of document.querySelectorAll('a[href]')) { if(o.length>700) break;
 let t=(a.innerText||a.textContent||'').trim().replace(/\\s+/g,' ').slice(0,140); const h=a.querySelector('h1,h2,h3,h4,h5'); if(h) t=h.textContent.trim().replace(/\\s+/g,' ').slice(0,140);
 const p=a.closest('li,tr,article')||a.parentElement; let ctx=p?(p.innerText||'').trim().replace(/\\s+/g,' ').slice(0,200):''; o.push([t,a.href,ctx]); } return o; }'''
JH = '''() => [...document.querySelectorAll('h1,h2,h3,h4,h5,h6,summary,button,strong,[class*=accordion] [class*=title],[class*=job][class*=title],[class*=position]')].slice(0,500).map(e=>[e.tagName,(e.textContent||'').trim().replace(/\\s+/g,' ').slice(0,110)]).filter(x=>x[1].length>4)'''
JT = re.compile(r"engineer|technician|manager|machinist|operator|analyst|designer|specialist|supervisor|coordinator|assembler|welder|director|driver|associate|assistant|scientist|developer|architect|\bintern\b|internship|estimator|superintendent|electrician|mechanic|representative|inspector|drafter|administrator|buyer|planner|accountant|foreman|laborer|surveyor|clerk|consultant|chemist|programmer|co-?op\b|painter|fabricator|installer|apprentice", re.I)
OPEN = re.compile(r'(open|current|available|job|career|employment|position|vacanc|opportunit|search|view|see|browse|explore|apply|join).{0,30}(position|opening|job|role|career|opportunit|vacanc|employment|team)|^(careers?|jobs?|openings|opportunities)$', re.I)
NO = re.compile(r'(no|not any|don.t have any|currently have no)( \w+){0,3} (open|current|available|job|vacan)[\w ]{0,20}(position|opening|opportunit|vacanc|role|jobs?)?', re.I)
WORK = re.compile(r'^(join (us|our team|the team)|work (with|at|for) |we.?re hiring|now hiring|hiring|careers?\b)', re.I)
HR = re.compile(r'^/(\w\w(-\w\w)?/)?(about(-us)?/|company/)?(careers?|jobs?|employment|join-us|join-our-team|work-with-us)(\.\w+)?/?$', re.I)
async def visit(pg, url, res, reqs):
    r = await pg.goto(url, wait_until='domcontentloaded', timeout=30000)
    await pg.wait_for_timeout(4500)
    st = r.status if r else 0; blob = [pg.url]; A = []; H = []; txt = ''
    for f in pg.frames[:8]:
        try:
            blob += [f.url, (await asyncio.wait_for(f.content(), 8))[:900000]]
            A += await asyncio.wait_for(f.evaluate(JS), 8)
            if f == pg.main_frame or re.search('job|career', f.url): H += await asyncio.wait_for(f.evaluate(JH), 8)
            txt += ' ' + (await asyncio.wait_for(f.evaluate('()=>document.body?document.body.innerText.slice(0,30000):""'), 8))
        except Exception: pass
    for k, v in ats(' '.join(blob) + ' ' + ' '.join(reqs)).items():
        cur = res['ats'].setdefault(k, [])
        for x in v:
            if x not in cur and len(cur) < 5: cur.append(x)
    J = []; seen = set()
    for t, h, c in A:
        if h in seen or not h.startswith('http'): continue
        if JT.search(t) or (JT.search(c[:110]) and re.search(r'apply|view|detail|more|learn', t, re.I)): seen.add(h); J.append([t, h, c])
    Hh = [x for x in H if JT.search(x[1]) and len(x[1]) < 90]
    res['pages'].append(dict(url=pg.url, text=txt[:900] + ' ~ ' + txt[-900:], hit=res['w'] in re.sub(r'[^a-z0-9]', '', (await pg.title() + txt).lower()), full=res['c'] in re.sub(r'[^a-z0-9]', '', (await pg.title() + txt).lower()), loc=[x for x in res['L'] if x.lower() in txt.lower()][:4], st=st, len=len(txt), title=(await pg.title())[:90], no=(NO.search(txt) or [''])[0][:80], jobs=J[:60], nj=len(J), heads=[list(x) for x in dict.fromkeys(map(tuple, Hh))][:40], frames=[f.url[:200] for f in pg.frames[1:6]]))
    return A
async def one(c, sem, ctx_f, o):
    async with sem:
        res = dict(core=c['core'], ats={}, pages=[], kind=c['kind'], w=re.sub(r'[^a-z0-9]', '', c['core'].lower().split()[0] if len(c['core'].split()[0]) > 3 else c['core'].lower()[:9]), c=re.sub(r'[^a-z0-9]', '', c['core'].lower()), L=c['loc'])
        if time.time() - T0 > BUDGET: res['skipped'] = 1; o.append(res); return
        ctx = None
        try:
            ctx = await ctx_f(); pg = await ctx.new_page(); reqs = []
            pg.on('request', lambda r: len(reqs) < 600 and r.resource_type in ('xhr', 'fetch', 'document', 'script') and reqs.append(r.url[:300]))
            pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            async def go():
                done = set(); q = []; n = 0; homes = list(c['urls'][:3]); got = 0
                while (q or homes) and n < 8:
                    if not q:
                        if got and c['kind'] != 'pages': break
                        u = homes.pop(0); home = 1
                    else: u = q.pop(0); home = 0
                    if u.rstrip('/') in done: continue
                    done.add(u.rstrip('/')); n += 1
                    try: A = await visit(pg, u, res, reqs)
                    except Exception as e: res['pages'].append(dict(url=u, err=type(e).__name__ + str(e)[:60])); continue
                    P = res['pages'][-1]; P['home'] = home; done.add(pg.url.rstrip('/'))
                    if home and c['kind'] == 'blocked' and not P['hit'] or P['st'] >= 400: continue
                    if home and P['len'] > 200: got = 1
                    if P['nj'] >= 3 and not (home and c['kind'] != 'pages'): continue
                    L = [h for t, h, _ in A if h.split('#')[0].rstrip('/') not in done and (OPEN.search(t) or WORK.search(t) or HR.search(urlparse(h).path)) and not re.search(r'linkedin|facebook|twitter|instagram|indeed|glassdoor|youtube|\.pdf|mailto|privacy|benefit|login|blog|news|javascript', h, re.I) and not JT.search(t)]
                    L.sort(key=lambda h: (not re.search(r'open|current|search|vacan|jobs|position|apply|career', h, re.I), len(h)))
                    L = [h for h in dict.fromkeys(L) if h not in q][:2]
                    if home and not L and c['kind'] != 'pages': L = [pg.url.split('?')[0].rstrip('/') + '/careers']
                    q += L
            await asyncio.wait_for(go(), 200)
        except Exception as e: res['err'] = type(e).__name__
        finally:
            if ctx:
                try: await asyncio.wait_for(ctx.close(), 10)
                except Exception: pass
        o.append(res)
        if len(o) % 40 == 0: print(len(o), '/', len(rows), int(time.time() - T0), flush=True)
async def main():
    global rows
    o = []; todo = rows; tries = Counter()
    async with async_playwright() as p:
        while todo:
            batch, todo = todo[:24], todo[24:]
            b = await p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'])
            async def f():
                c = await b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', viewport={'width': 1600, 'height': 1200}, ignore_https_errors=False)
                await c.route(re.compile(r'\.(png|jpe?g|gif|webp|mp4|woff2?|ttf|svg)(\?|$)', re.I), lambda r: r.abort())
                return c
            sem = asyncio.Semaphore(CONC); new = []
            await asyncio.gather(*(one(c, sem, f, new) for c in batch))
            try: await asyncio.wait_for(b.close(), 20)
            except Exception: pass
            byc = {c['core']: c for c in batch}
            for r in new:
                crash = r.get('err') == 'TargetClosedError' or any('TargetClosed' in (q.get('err') or '') for q in r['pages'])
                if crash and tries[r['core']] < 3: tries[r['core']] += 1; todo.append(byc[r['core']])
                else: o.append(r)
            json.dump(o, open(out, 'w')); print(len(o), len(todo), int(time.time() - T0), flush=True)
    print('done', len(o), int(time.time() - T0))
asyncio.run(main())
