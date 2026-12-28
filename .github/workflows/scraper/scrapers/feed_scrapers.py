"""Scrapers for smaller career-site platforms.

  * PhenomScraper   - Phenom career sites (e.g. careers.cisco.com)
  * UKGReadyScraper - UKG Ready boards (secure3.entertimeonline.com)
  * PaycorScraper   - Paycor boards (recruitingbypaycor.com)
  * EightfoldScraper - Eightfold sites (Applied Materials, Fortive)
  * DirectEmployersScraper - *.jobs sites (aecom.jobs, cummins.jobs)
  * SuccessFactorsApiScraper - newer SuccessFactors sites that load jobs
    after the page opens (Modine, Atlas Copco)
  * KnorrBremseScraper - careers.knorr-bremse.com (Bendix)
  * LeverScraper    - Lever boards (jobs.lever.co)
  * SmartRecruitersScraper - SmartRecruiters boards (Western Digital)
  * StellantisScraper - careers.stellantis.com
  * KochScraper     - koch.avature.net, for one Koch company (Molex)
  * HeadingListScraper - simple pages that list openings as plain
    headings with an "Apply" link instead of a link per job
"""

import asyncio
import html
import json
import logging
import re
from datetime import datetime, timezone
from typing import List
from urllib.parse import quote, urlparse

from bs4 import BeautifulSoup

from .base_scraper import BaseScraper, JobPosting
from .playwright_scraper import get_browser
from ..utils.helpers import clean_text, normalize_url
from ..utils.keywords import (
    matches_role_keywords, is_us_location, US_STATES
)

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
        page_html = await self.fetch(self.base_url)
        if not page_html:
            return []
        jobs, seen = [], set()
        for link in BeautifulSoup(page_html, 'lxml').select(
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
        page_html = await self.fetch(self.base_url)
        if not page_html:
            return []
        jobs = []
        for link in BeautifulSoup(page_html, 'lxml').select('a[href$="#apply"]'):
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


class EightfoldScraper(_FilteredScraper):
    """Eightfold career sites; domain is the company's own web domain."""

    MAX_PAGES = 25      # 10 jobs per page, newest first

    def __init__(self, company_name, base_url, domain, **kw):
        super().__init__(company_name, base_url, **kw)
        self.domain = domain

    async def collect(self):
        parsed = urlparse(self.base_url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        jobs, seen = [], set()
        for _ in range(self.MAX_PAGES):
            params = {'domain': self.domain, 'query': '',
                      'location': 'United States',
                      'start': len(seen), 'sort_by': 'timestamp'}
            data = None
            for wait in (20, 40, 0):
                data = await self.fetch_json(
                    f'{host}/api/pcsx/search', params=params)
                # 429 = "too many requests": wait a little and try again
                if data or not wait or not self.errors or \
                        'HTTP 429' not in self.errors[-1]:
                    break
                self.errors.pop()
                await asyncio.sleep(wait)
            if not data:
                break
            batch = (data.get('data') or {}).get('positions') or []
            fresh = [j for j in batch if j.get('id') not in seen]
            if not fresh:
                break
            for j in fresh:
                seen.add(j.get('id'))
                locs = (j.get('standardizedLocations')
                        or j.get('locations') or [])
                # Keep a US location if any of several is in the US
                loc = next((x for x in locs if is_us_location(x)),
                           locs[0] if locs else 'N/A')
                ts = j.get('postedTs')
                jobs.append(JobPosting(
                    title=clean_text(j.get('name', '')),
                    company=self.company_name,
                    url=f"{host}{j.get('positionUrl')}",
                    date_posted=datetime.fromtimestamp(
                        ts, timezone.utc).strftime('%Y-%m-%d') if ts else None,
                    location=loc,
                ))
        return jobs


class DirectEmployersScraper(_FilteredScraper):
    """base_url is the site's home page, e.g. https://aecom.jobs/"""

    MAX_PAGES = 25      # 10 jobs per page, newest first

    async def collect(self):
        host = self.base_url.rstrip('/')
        jobs = []
        for page_num in range(1, self.MAX_PAGES + 1):
            data = await self.fetch_json(
                f'{host}/api/v1/solr/search',
                params={'page': page_num, 'sort': 'date',
                        'location': 'usa', 'num_items': 10},
            )
            batch = (data or {}).get('jobs') or []
            for j in batch:
                place = j.get('location_exact') or ''
                place_slug = re.sub(
                    r'[^a-z0-9]+', '-', place.lower()).strip('-') or 'usa'
                jobs.append(JobPosting(
                    title=clean_text(j.get('title_exact', '')),
                    company=self.company_name,
                    url=(f"{host}/{place_slug}/{j.get('title_slug')}/"
                         f"{j.get('guid')}/job/"),
                    date_posted=(j.get('date_new') or '')[:10] or None,
                    location=f'{place}, US' if place else 'United States',
                ))
            if not batch or not (data.get('pagination') or {}).get(
                    'has_more_pages'):
                break
        return jobs


class SuccessFactorsApiScraper(_FilteredScraper):
    """base_url is the site's home page. us_filter narrows the search to
    US jobs on sites that offer such a filter."""

    MAX_PAGES = 25      # 10 jobs per page, newest first

    def __init__(self, company_name, base_url, us_filter=None,
                 locale='en_US', **kw):
        super().__init__(company_name, base_url, **kw)
        self.locale = locale
        self.us_filter = us_filter or {}

    async def collect(self):
        host = self.base_url.rstrip('/')
        await self.create_session()
        jobs, seen = [], set()
        for page_num in range(self.MAX_PAGES):
            await asyncio.sleep(self.rate_limit)
            async with self.session.post(
                f'{host}/services/recruiting/v1/jobs',
                json={'locale': self.locale, 'pageNumber': page_num,
                      'sortBy': 'date', 'keywords': '', 'location': '',
                      'facetFilters': self.us_filter, 'brand': '',
                      'skills': [], 'categoryId': 0, 'alertId': '',
                      'rcmCandidateId': ''},
            ) as resp:
                if resp.status != 200:
                    self.record_error(
                        f'HTTP {resp.status} from {host} job search')
                    break
                data = await resp.json(content_type=None)
            self.record_success()
            batch = [r.get('response') or {}
                     for r in data.get('jobSearchResult') or []]
            if page_num == 0 and not batch:
                self.record_error('The job search returned no jobs at all '
                                  '(site layout may have changed)')
            fresh = [j for j in batch if j.get('id') not in seen]
            if not fresh:
                break
            for j in fresh:
                seen.add(j.get('id'))
                locs = [clean_text(re.sub(r'<[^>]+>', ' ', x))
                        for x in j.get('jobLocationShort') or []]
                try:
                    posted = datetime.strptime(
                        j.get('unifiedStandardStart') or '', '%m/%d/%y'
                    ).strftime('%Y-%m-%d')
                except ValueError:
                    posted = None
                slug = quote(html.unescape(
                    j.get('unifiedUrlTitle') or j.get('urlTitle') or 'job'
                ), safe='-_%')
                jobs.append(JobPosting(
                    title=clean_text(j.get('unifiedStandardTitle', '')),
                    company=self.company_name,
                    url=f"{host}/job/{slug}/{j.get('id')}-{self.locale}",
                    date_posted=posted,
                    location=next((x for x in locs if is_us_location(x)),
                                  locs[0] if locs else
                                  ('United States' if self.us_filter
                                   else 'N/A')),
                ))
            if len(seen) >= int(data.get('totalJobs') or 0):
                break
        return jobs


class KnorrBremseScraper(_FilteredScraper):
    """Bendix jobs. The page keeps its job cards where a plain page read
    can't see them, so let a browser open it and reuse its own job feed."""

    FEED = 'recruiting-solutions.org/search'

    async def collect(self):
        browser = await get_browser()
        context = await browser.new_context(
            user_agent=self.headers['User-Agent'])
        try:
            page = await context.new_page()
            feed = {}

            def on_request(req):
                if not feed and self.FEED in req.url \
                        and req.method == 'POST':
                    feed.update(url=req.url, headers={
                        k: v for k, v in req.headers.items()
                        if k.lower() not in ('host', 'content-length')
                        and not k.startswith(':')})

            page.on('request', on_request)
            await page.goto(self.base_url, wait_until='domcontentloaded',
                            timeout=45000)
            for _ in range(30):
                if feed:
                    break
                await page.wait_for_timeout(1000)
            if not feed:
                self.record_error('Page loaded but its job list never '
                                  'appeared (site layout may have changed)')
                return []
            resp = await context.request.post(
                feed['url'], headers=feed['headers'],
                data=json.dumps({
                    'count': True, 'search': '*', 'skip': 0, 'top': 500,
                    'filter': "language eq 'en_US' and brand eq 'Bendix'",
                    'orderby': 'datePosted desc'}))
            if resp.status != 200:
                self.record_error(f'HTTP {resp.status} from job feed: '
                                  f'{(await resp.text())[:150]}')
                return []
            self.record_success()
            jobs = []
            for j in (await resp.json()).get('value') or []:
                addr = (j.get('addresses') or [{}])[0]
                jobs.append(JobPosting(
                    title=clean_text(j.get('title', '')),
                    company=self.company_name,
                    url=j.get('link') or self.base_url,
                    # Sent as milliseconds since 1970
                    date_posted=datetime.fromtimestamp(
                        j['datePosted'] / 1000, timezone.utc
                    ).strftime('%Y-%m-%d') if j.get('datePosted') else None,
                    location=', '.join(
                        x for x in (addr.get('city'), addr.get('country'))
                        if x) or 'N/A',
                ))
            return jobs
        finally:
            await context.close()


class LeverScraper(_FilteredScraper):
    """base_url is https://jobs.lever.co/<company>"""

    async def collect(self):
        slug = urlparse(self.base_url).path.strip('/').split('/')[0]
        data = await self.fetch_json(
            f'https://api.lever.co/v0/postings/{slug}',
            params={'mode': 'json'})
        jobs = []
        for j in data or []:
            loc = (j.get('categories') or {}).get('location') or ''
            if j.get('country') == 'US' and not is_us_location(loc or 'x'):
                loc = f'{loc}, United States'.strip(', ')
            ts = j.get('createdAt')
            jobs.append(JobPosting(
                title=clean_text(j.get('text', '')),
                company=self.company_name,
                url=j.get('hostedUrl') or self.base_url,
                date_posted=datetime.fromtimestamp(
                    ts / 1000, timezone.utc
                ).strftime('%Y-%m-%d') if ts else None,
                location=loc or 'N/A',
            ))
        return jobs


class SmartRecruitersScraper(_FilteredScraper):
    """base_url is https://careers.smartrecruiters.com/<company>"""

    async def collect(self):
        slug = urlparse(self.base_url).path.strip('/').split('/')[0]
        jobs = []
        for page_num in range(MAX_PAGES):
            data = await self.fetch_json(
                f'https://api.smartrecruiters.com/v1/companies/{slug}/postings',
                params={'country': 'us', 'limit': PAGE_SIZE,
                        'offset': page_num * PAGE_SIZE})
            batch = (data or {}).get('content') or []
            for j in batch:
                loc = j.get('location') or {}
                jobs.append(JobPosting(
                    title=clean_text(j.get('name', '')),
                    company=self.company_name,
                    url=f"https://jobs.smartrecruiters.com/{slug}/{j.get('id')}",
                    date_posted=(j.get('releasedDate') or '')[:10] or None,
                    location=loc.get('fullLocation') or 'United States',
                ))
            if not batch or len(jobs) >= int(data.get('totalFound') or 0):
                break
        return jobs


class StellantisScraper(_FilteredScraper):
    """Uses the US job feed behind careers.stellantis.com."""

    FEED = 'https://jobsapi-google.m-cloud.io/api/job/search'
    COMPANY = 'companies/16115603-6c1b-4c45-b544-238a4e6c51b3'

    async def collect(self):
        jobs = []
        for page_num in range(MAX_PAGES):
            text = await self.fetch(self.FEED, params={
                'callback': 'cb', 'pageSize': PAGE_SIZE,
                'offset': page_num * PAGE_SIZE,
                'companyName': self.COMPANY,
                'orderBy': 'posting_publish_time desc',
                'queryLanguageCode': 'en-US',
                'customAttributeFilter': 'primary_country="US"'})
            if not text:
                break
            # The reply is wrapped as cb({...})
            data = json.loads(text[text.index('{'):text.rindex('}') + 1])
            batch = [r.get('job') or {}
                     for r in data.get('searchResults') or []]
            for j in batch:
                title = clean_text(j.get('title', ''))
                slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
                place = ', '.join(x for x in (
                    j.get('primary_city'), j.get('primary_state')) if x)
                jobs.append(JobPosting(
                    title=title, company=self.company_name,
                    url=f"https://careers.stellantis.com/job/{j.get('id')}/{slug}/",
                    date_posted=(j.get('open_date') or '')[:10] or None,
                    location=f'{place}, US' if place else 'United States',
                ))
            if not batch or len(jobs) >= int(data.get('totalHits') or 0):
                break
        return jobs


class KochScraper(_FilteredScraper):
    """base_url already filters the site to one Koch company."""

    PAGE = 20

    async def collect(self):
        jobs, seen = [], set()
        for page_num in range(MAX_PAGES):
            page_html = await self.fetch(
                f'{self.base_url}&jobOffset={page_num * self.PAGE}')
            if not page_html:
                break
            new = 0
            for card in BeautifulSoup(page_html, 'lxml').select(
                    'article.article--result'):
                link = card.select_one('h3 a[href*="/JobDetail/"]')
                if not link or link['href'] in seen:
                    continue
                seen.add(link['href'])
                new += 1
                brand = card.select_one('.article__header__text__subtitle')
                if not brand or self.company_name.lower() not in \
                        brand.get_text().lower():
                    continue
                loc = card.select_one('.article__content__field__value')
                place = clean_text(loc.get_text()) if loc else ''
                # Written "City, State", so anything without a US state
                # name is abroad
                if place and not any(
                        part.split(',')[-1].strip().lower() in US_STATES
                        for part in place.split('|')):
                    continue
                jobs.append(JobPosting(
                    title=clean_text(link.get_text()),
                    company=self.company_name, url=link['href'],
                    location=place or 'N/A',
                ))
            if not new:
                break
        return jobs
