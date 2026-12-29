"""Scraper for Workday-based career pages."""

import asyncio
import json
import logging
import re
from typing import List
from urllib.parse import urlparse, parse_qs

from .base_scraper import BaseScraper, JobPosting
from ..utils.helpers import is_within_last_24_hours
from ..utils.keywords import (
    matches_role_keywords, is_us_location, SEARCH_KEYWORDS
)

logger = logging.getLogger(__name__)

MAX_PAGES = 10
MAX_PAGES_NEWEST = 40
PAGE_SIZE = 20  # Workday's default

# All Workday sites share one limit, or Workday starts refusing requests
# (HTTP 429). Refused requests are tried again after these waits (seconds).
_workday_slots = asyncio.Semaphore(4)
RETRY_WAITS = (5, 15, 30)

US_COUNTRY_NAMES = {'united states', 'united states of america', 'usa', 'us'}


class WorkdayScraper(BaseScraper):
    def __init__(self, company_name, base_url,
                 search_params=None, filter_internships=True,
                 newest_first=False, read_all=False,
                 dash_states=False, us_facet=False,
                 all_us=False):
        super().__init__(company_name, base_url)
        # For sites that name places without a state ("Salt Lake City",
        # "JPL Campus"): use the site's own "United States" country filter
        # and keep everything it returns.
        self.us_facet = us_facet
        self._facets = {}
        # For employers whose every workplace is in the United States, but
        # whose site names only a building or city
        self.all_us = all_us
        # Without a search word Workday lists every job, newest first, so
        # one pass finds all new jobs with far fewer requests. Use it only
        # for sites checked to sort that way.
        self.newest_first = newest_first or read_all
        # For sites that pin some jobs on top or mix the order: don't stop
        # at the first page without new jobs.
        self.read_all = read_all
        # For sites that write places as "Milpitas-CA" or "FL-Tampa"
        self.dash_states = dash_states
        self.search_params = search_params or {}
        self.filter_internships = filter_internships

    async def _post_search(self, api_url, payload):
        await self.create_session()
        headers = dict(self.headers)
        headers['Content-Type'] = 'application/json'
        headers['Accept'] = 'application/json'
        try:
            for wait in (*RETRY_WAITS, None):
                async with _workday_slots:
                    async with self.session.post(
                        api_url, json=payload, headers=headers,
                        allow_redirects=True
                    ) as response:
                        status = response.status
                        if status == 200:
                            data = await response.json(content_type=None)
                            self.record_success()
                            return data
                if status != 429 or wait is None:
                    break
                await asyncio.sleep(wait)
            logger.warning(
                f"[{self.company_name}] "
                f"POST {api_url} returned {status}"
            )
            self.record_error(
                f"HTTP {status} from Workday search API "
                f"({api_url})"
            )
        except Exception as e:
            logger.error(
                f"[{self.company_name}] POST error: {e}"
            )
            self.record_error(
                f"Workday search request failed "
                f"({self.describe_exception(e)})"
            )
        return None

    async def _find_us_facet(self, api_url):
        """The site's filter for jobs in the United States, or None."""
        data = await self._post_search(api_url, {
            'appliedFacets': {}, 'limit': PAGE_SIZE,
            'offset': 0, 'searchText': ''})
        todo = [(f.get('facetParameter'), f)
                for f in (data or {}).get('facets') or []]
        while todo:
            param, node = todo.pop(0)
            name = (node.get('descriptor') or '').strip().lower()
            if node.get('id') and name in US_COUNTRY_NAMES:
                return {param: [node['id']]}
            for child in node.get('values') or []:
                todo.append((child.get('facetParameter') or param, child))
        return None

    async def _search_one_keyword(self, api_url, host,
                                  site_path, keyword):
        """Search 10 pages of results, always starting at page 1."""
        results = []
        total = 0

        # ALWAYS start at page 1 (offset = 0)
        max_pages = MAX_PAGES_NEWEST if self.newest_first else MAX_PAGES
        for page_num in range(1, max_pages + 1):
            offset = (page_num - 1) * PAGE_SIZE

            # Workday returns by posting date DESC by default
            # when no sort is specified
            payload = {
                'appliedFacets': self._facets,
                'limit': PAGE_SIZE,
                'offset': offset,
                'searchText': keyword,
            }

            data = await self._post_search(api_url, payload)
            if not data or 'jobPostings' not in data:
                logger.debug(
                    f"[{self.company_name}] '{keyword}' "
                    f"page {page_num}: no data"
                )
                break

            postings = data.get('jobPostings', [])
            if not postings:
                break

            page_added = 0
            page_recent = 0
            for posting in postings:
                title = posting.get('title', '')
                posted_on = posting.get('postedOn', '')
                external_path = posting.get('externalPath', '')
                locs = posting.get('locationsText', '')
                recent = is_within_last_24_hours(posted_on)
                page_recent += recent
                # Jobs in several places just say "3 Locations"; the main
                # one is in the link: /job/Warren-Michigan/<title>_<id>
                if re.match(r'\d+ Locations?$', locs or ''):
                    parts = external_path.split('/')
                    if len(parts) > 3 and parts[1] == 'job':
                        place = re.sub(r'-+', ' ', parts[2])
                        locs = f'{place} (+ others)'

                # "-IN" and "-DE" are left alone: on these sites they usually
                # mean India and Germany, not Indiana and Delaware.
                if self.dash_states and not re.search(r'-\s*(IN|DE)\s*$', locs or ''):
                    locs = re.sub(r'-+', ' ', locs or '')

                if self.filter_internships and \
                        not matches_role_keywords(title):
                    continue
                if not recent:
                    continue
                if not is_us_location(locs):
                    if not (self.us_facet or self.all_us):
                        continue
                    locs = f'{locs}, United States'

                job_url = (
                    f"{host}/{site_path}{external_path}"
                    if external_path else self.base_url
                )
                results.append(JobPosting(
                    title=title,
                    company=self.company_name,
                    url=job_url,
                    date_posted=posted_on,
                    location=locs or 'N/A',
                ))
                page_added += 1

            logger.debug(
                f"[{self.company_name}] '{keyword}' "
                f"page {page_num}: {len(postings)} fetched, "
                f"{page_added} kept"
            )

            # Stop if this page wasn't full (we've reached the end)
            # (many sites give the total on page 1 only, then send 0)
            total = max(total, data.get('total') or 0)
            if offset + len(postings) >= total:
                break
            if len(postings) < PAGE_SIZE:
                break
            if self.newest_first and not self.read_all \
                    and not page_recent:
                break

        return results

    async def scrape(self) -> List[JobPosting]:
        all_results = []
        try:
            parsed = urlparse(self.base_url)
            host = f"{parsed.scheme}://{parsed.hostname}"
            path_parts = [
                p for p in parsed.path.split('/')
                if p and p != 'en-US'
            ]
            site_path = path_parts[0] if path_parts else ''
            tenant = parsed.hostname.split('.')[0]

            api_url = (
                f"{host}/wday/cxs/{tenant}/{site_path}/jobs"
            )

            if self.us_facet:
                self._facets = await self._find_us_facet(api_url)
                if not self._facets:
                    self.record_error(
                        "The site's United States filter was not found")
                    return []

            for keyword in (
                    [''] if self.newest_first else SEARCH_KEYWORDS):
                kw_results = await self._search_one_keyword(
                    api_url, host, site_path, keyword
                )
                all_results.extend(kw_results)

        except Exception as e:
            logger.error(
                f"[{self.company_name}] Workday error: {e}"
            )
            self.record_error(
                f"Workday scraper error: "
                f"{self.describe_exception(e)}"
            )

        # Dedupe by URL
        seen = set()
        unique = []
        for r in all_results:
            if r.url not in seen:
                seen.add(r.url)
                unique.append(r)

        # Sort newest-first
        unique.sort(
            key=lambda p: p.date_posted or '',
            reverse=True
        )
        return unique
