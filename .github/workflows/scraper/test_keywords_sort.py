import asyncio, time, sys, json
from pathlib import Path
from .main import run_all_scrapers, final_filter, deduplicate_within_run, create_excel
from .utils.keywords import SEARCH_KEYWORDS

variant = sys.argv[1]
t0 = time.time()
postings, stats, issues = asyncio.run(run_all_scrapers())
elapsed = time.time() - t0
filtered = deduplicate_within_run(final_filter(postings))
path = create_excel(filtered, issues)
import openpyxl
ws = openpyxl.load_workbook(path).worksheets[0]
companies = [r[2] for r in ws.iter_rows(min_row=2, values_only=True)]
out = {
  'variant': variant, 'search_keywords': SEARCH_KEYWORDS,
  'minutes': round(elapsed/60, 1), 'raw': len(postings), 'final_rows': len(filtered),
  'timeouts': sorted(k for k, v in stats.items() if v == 'TIMEOUT'),
  'issues': sorted(f"{i.company}: {i.status}" for i in issues),
  'company_order_is_alphabetical': companies == sorted(companies, key=lambda c: c.lower()),
  'sample_rows': [list(map(str, r[:6])) for r in ws.iter_rows(min_row=2, max_row=40, values_only=True)],
}
Path(f'../../test_result_{variant}.json').write_text(json.dumps(out, indent=1))
