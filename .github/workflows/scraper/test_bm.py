"""TEMPORARY."""
import asyncio
from . import main as M
from .scrapers.company_configs import get_all_scrapers
from .scrapers.oracle_scraper import OracleHCMScraper
async def a():
    async def r(s):
        x=await asyncio.wait_for(s.run(),180); k=M.final_filter(x)
        print(f'\n## {s.company_name} {len(k)} ok={s.pages_ok} err={s.errors[:2]}')
        for j in k: print('  ',j.title,'|',j.location,'|',j.date_posted)
    await asyncio.gather(*[r(s) for s in get_all_scrapers() if isinstance(s,OracleHCMScraper)],return_exceptions=True)
asyncio.run(a())
