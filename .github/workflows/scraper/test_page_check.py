"""TEMP: check today's emailed jobs. No email, no history."""
import gzip, pathlib, json, os, time
import openpyxl
from .scrapers.base_scraper import JobPosting
from . import posting_checker as pc, main
wb = openpyxl.load_workbook(next(pathlib.Path('/tmp/art').rglob('*.xlsx')))
def rows(name):
    return [r for r in wb[name].iter_rows(min_row=2, values_only=True) if r[3]]
mk = lambda r: JobPosting(r[1], r[2], r[3], r[4], r[5])
jobs = [mk(r) for r in rows('Internship Postings')]
bord = [(mk(r), r[6]) for r in rows('Borderline')]
n, k = map(int, os.environ['SHARD'].split('/'))
jobs, bord = jobs[n::k], bord[n::k]
t = time.time()
checks = pc.check_postings(jobs + [p for p, _ in bord])
mins = (time.time() - t) / 60
j, b, rem = main.split_by_page(jobs, bord, checks)
path = main.create_excel(j, [], b, rem, checks)
out = '../../test_out/' + os.environ['OUT']
os.makedirs(out, exist_ok=True)
os.replace(path, out + '/result.xlsx')
data = [dict(title=p.title, company=p.company, url=p.url, checked=c.checked, remove=c.remove,
             quote=c.quote, note=c.note, text=c.text[:30000])
        for p in jobs + [p for p, _ in bord] for c in [checks[p.url]]]
with gzip.open(out + '/pages.json.gz', 'wt') as f:
    json.dump(data, f)
open(out + '/log.txt', 'w').write(f'{len(jobs)} {len(bord)} {len(rem)} {mins:.1f} min\n' + open('scraper.log').read()[-20000:])
