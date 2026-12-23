"""Scrapers for smaller career-site platforms.

  * PhenomScraper   - Phenom career sites (e.g. careers.cisco.com)
  * UKGReadyScraper - UKG Ready boards (secure3.entertimeonline.com)
  * PaycorScraper   - Paycor boards (recruitingbypaycor.com)
  * HeadingListScraper - simple pages that list openings as plain
    headings with an "Apply" link instead of a link per job
"""

import asyncio
import logging
import re
from typing import List
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper, JobPosting
from ..utils.helpers import clean_text, normalize_url
from ..utils.keywords import matches_role_keywords, is_us_location

logger = logging.getLogger(__name__)

PAGE_SIZE = 100
MAX_PAGES = 10


class _FilteredScraper(BaseScraper):
    """Shared filtering and error handling."""

    def __init__(self, company_name, base_url, filter_internships=True):
        super().__init__(company_name, base_url)
        self.filter_internships = filter_internships

    async def collect(self) -> List[JobPosting]:
        raise NotImplementedError

    async def scrape(self) -> List[JobPosting]:
        try:
            jobs = await self.collect()
        except Exception as e:
            logger.error(f"[{self.company_name}] error: {e}")
            self.record_error(
                f"{type(self).__name__} error: {self.describe_exception(e)}"
            )
            return []
        results = [
            j for j in jobs
            if (not self.filter_internships
                or matches_role_keywords(j.title))
            and is_us_location(j.location)
        ]
        results.sort(key=lambda p: p.date_posted or '', reverse=True)
        return results


class PhenomScraper(_FilteredScraper):
    """base_url is the site's search page, .../<country>/<lang>/search-results"""

    async def collect(self):
        parsed = urlparse(self.base_url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        country, lang = [p for p in parsed.path.split('/') if p][:2]
        await self.create_session()
        jobs, seen = [], set()
        for page_num in range(MAX_PAGES):
            payload = {
                'lang': f'{lang}_{country}', 'country': country,
                'deviceType': 'desktop', 'siteType': 'external',
                'pageName': 'search-results', 'ddoKey': 'refineSearch',
                'jobs': True, 'counts': True, 'global': True,
                'all_fields': ['country'], 'keywords': '',
                'sortBy': 'Most recent',
                'from': page_num * PAGE_SIZE, 'size': PAGE_SIZE,
                'selected_fields': {'country': ['United States of America']},
            }
            await asyncio.sleep(self.rate_limit)
            async with self.session.post(
                f'{host}/widgets', json=payload
            ) as resp:
                if resp.status != 200:
                    self.record_error(
                        f"HTTP {resp.status} from {host}/widgets")
                    break
                data = await resp.json(content_type=None)
            search = data.get('refineSearch') or {}
            batch = (search.get('data') or {}).get('jobs')
            if batch is None:
                self.record_error("Job search reply had no job list")
                break
            self.record_success()
            new = 0
            for j in batch:
                req = j.get('reqId') or j.get('jobId')
                if not req or req in seen:
                    continue
                seen.add(req)
                new += 1
                jobs.append(JobPosting(
                    title=clean_text(j.get('title', '')),
                    company=self.company_name,
                    url=f'{host}/{country}/{lang}/job/{req}',
                    date_posted=(j.get('postedDate') or '')[:10] or None,
                    location=j.get('cityStateCountry')
                    or j.get('location') or 'N/A',
                ))
            if not new or len(jobs) >= int(search.get('totalHits') or 0):
                break
        return jobs


class UKGReadyScraper(_FilteredScraper):
    """base_url looks like https://<host>/ta/<company id>.careers"""

    async def collect(self):
        parsed = urlparse(self.base_url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        cid = re.search(r'/ta/([^/.]+)\.careers', parsed.path).group(1)
        jobs, offset = [], 1
        for _ in range(MAX_PAGES):
            # The company id must be sent as "%7C<id>", so the address is
            # built by hand rather than with params=
            data = await self.fetch_json(
                f'{host}/ta/rest/ui/recruitment/companies/%7C{cid}'
                f'/job-requisitions?offset={offset}&size={PAGE_SIZE}'
                f'&sort=desc&ein_id=&lang=en-US'
            )
            batch = (data or {}).get('job_requisitions') or []
            for j in batch:
                loc = j.get('location') or {}
                jobs.append(JobPosting(
                    title=clean_text(j.get('job_title', '')),
                    company=self.company_name,
                    url=f"{host}/ta/{cid}.careers?ShowJob={j.get('id')}",
                    location=', '.join(
                        loc[k] for k in ('city', 'state', 'country')
                        if loc.get(k)) or 'N/A',
                ))
            offset += len(batch)
            total = ((data or {}).get('_paging') or {}).get('total') or 0
            if not batch or offset > total:
                break
        return jobs


class PaycorScraper(_FilteredScraper):
    """base_url is .../career/CareerHome.action?clientId=<id>"""

    async def collect(self):
        html = await self.fetch(self.base_url)
        if not html:
            return []
        jobs, seen = [], set()
        for link in BeautifulSoup(html, 'lxml').select(
                'a[href*="JobIntroduction.action"]'):
            url = normalize_url(self.base_url, link['href'])
            title = clean_text(link.get_text())
            if not title or url in seen:
                continue
            seen.add(url)
            jobs.append(JobPosting(
                title=title, company=self.company_name,
                url=url, location='N/A',
            ))
        return jobs


class HeadingListScraper(_FilteredScraper):
    """Reads headings that sit next to an "#apply" link."""

    async def collect(self):
        html = await self.fetch(self.base_url)
        if not html:
            return []
        jobs = []
        for link in BeautifulSoup(html, 'lxml').select('a[href$="#apply"]'):
            heading = link.parent.find(['h2', 'h3', 'h4'])
            if not heading:
                continue
            title = clean_text(heading.get_text())
            slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
            # The page has no address per job, so add the title to the
            # page address to tell the openings apart.
            jobs.append(JobPosting(
                title=title, company=self.company_name,
                url=f'{self.base_url}#{slug}', location='N/A',
            ))
        return jobs
