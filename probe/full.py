"""TEMP: full rehearsal - no email, history not changed."""
import sys, asyncio, json, time, os
os.chdir('.github/workflows'); sys.path.insert(0, '.')
from scraper import main as M
from scraper.utils.seen_tracker import load_history, filter_new_postings
from collections import Counter
t = time.time(); T = {}
orig = M.run_scraper_with_semaphore
async def timed(s, sem, st, si):
    r = await orig(s, sem, st, si); T[s.company_name + '|' + type(s).__name__] = round(time.time() - t); return r
M.run_scraper_with_semaphore = timed
post, stats, issues = asyncio.run(M.run_all_scrapers()); mins = (time.time() - t) / 60
u = M.deduplicate_within_run(M.final_filter(post)); new = filter_new_postings(u, load_history())
f = M.create_excel(new, issues); size = os.path.getsize(f)
c = Counter(p.company for p in new)
out = '../../res/'; os.makedirs(out, exist_ok=True)
json.dump(dict(minutes=mins, raw=len(post), unique=len(u), new=len(new), size=size, stats=stats, issues=[vars(i) for i in issues], top=c.most_common(80), finish=T,
  jobs=[[p.title, p.company, p.url, p.location, p.date_posted] for p in new]), open(out + 'full.json', 'w'))
print('minutes', mins, 'raw', len(post), 'new', len(new), 'issues', len(issues), 'xlsx bytes', size)
