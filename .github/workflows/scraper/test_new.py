import asyncio
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import shutdown_browser
async def main():
    for s in get_all_scrapers():
        if s.company_name=='SLB':
            r=await s.run(); print('#####',len(r),s.errors); [print(' -',p.title,'|',p.location,'|',p.date_posted) for p in r[:8]]
    await shutdown_browser()
asyncio.run(main())
