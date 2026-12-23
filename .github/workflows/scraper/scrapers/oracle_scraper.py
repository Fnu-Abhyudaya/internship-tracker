"""Scraper for Oracle Cloud HCM career pages."""

import logging
from datetime import datetime
from typing import List
from urllib.parse import urlparse

from .base_scraper import BaseScraper, JobPosting
from ..utils.helpers import is_within_last_24_hours
from ..utils.keywords import (
    matches_role_keywords, is_us_location, SEARCH_KEYWORDS
)

logger = logging.getLogger(__name__)

MAX_PAGES = 10
PAGE_SIZE = 25


def _is_recent(posted: str) -> bool:
    """Oracle gives only the day a job was posted, not the time, so jobs
    dated yesterday must count too or anything posted after the daily
    run would never be reported. Repeats are removed by the job history.
    """
    try:
        day = datetime.strptime(str(posted)[:10], '%Y-%m-%d').date()
    except ValueError:
        return is_within_last_24_hours(posted)
    return (datetime.now().date() - day).days <= 1


class OracleHCMScraper(BaseScraper):
    def __init__(self, company_name, base_url,
                 filter_internships=True, keyword=None):
        super().__init__(company_name, base_url)
        self.filter_internships = filter_internships

    async def _fetch_keyword(self, api_url, site_name,
                             base_host, keyword):
        results = []
        seen_ids = set()

        # Oracle sortBy=POSTING_DATES_DESC = newest first
        # ALWAYS start at offset 0 (page 1)
        for page_num in range(1, MAX_PAGES + 1):
            offset = (page_num - 1) * PAGE_SIZE

            finder = (
                f'findReqs;siteNumber={site_name},'
                f'keyword={keyword},'
                f'sortBy=POSTING_DATES_DESC,'
                f'limit={PAGE_SIZE},offset={offset}'
            )
            params = {
                'onlyData': 'true',
                'expand': 'requisitionList',
                'finder': finder,
            }

            data = await self.fetch_json(api_url, params=params)
            if not data:
                break

            items = data.get('items', [])
            if items and isinstance(items[0], dict) and \
                    'requisitionList' in items[0]:
                items = items[0].get('requisitionList') or []
            elif items and isinstance(items[0], dict) and \
                    'SearchId' in items[0]:
                # Search summary without the job list - treat as a failure
                self.record_error(
                    "Oracle returned a search summary but no job list"
                )
                break

            if not items:
                break

            # Stop if the site keeps sending the same page back
            ids = {i.get('Id') or i.get('id') for i in items}
            if ids <= seen_ids:
                break
            seen_ids |= ids

            page_added = 0
            page_recent = 0
            for item in items:
                title = item.get('Title', '') or item.get('title', '')
                req_id = item.get('Id', '') or item.get('id', '')
                posted = (
                    item.get('PostedDate', '') or
                    item.get('postedDate', '')
                )
                loc = (
                    item.get('PrimaryLocation', '') or
                    item.get('primaryLocation', '')
                )

                if not _is_recent(posted):
                    continue
                page_recent += 1
                if self.filter_internships and \
                        not matches_role_keywords(title):
                    continue
                if not is_us_location(loc):
                    continue

                job_url = (
                    f"{base_host}/hcmUI/CandidateExperience/"
                    f"en/sites/{site_name}/job/{req_id}"
                )
                results.append(JobPosting(
                    title=title,
                    company=self.company_name,
                    url=job_url,
                    date_posted=posted,
                    location=loc or 'N/A',
                ))
                page_added += 1

            logger.debug(
                f"[{self.company_name}] '{keyword}' "
                f"page {page_num}: {len(items)} fetched, "
                f"{page_added} kept"
            )

            # Stop early if page wasn't full, or if nothing on this
            # page was recent (results are sorted newest first)
            if len(items) < PAGE_SIZE or page_recent == 0:
                break

        return results

    async def scrape(self) -> List[JobPosting]:
        all_results = []
        try:
            parsed = urlparse(self.base_url)
            base_host = f"{parsed.scheme}://{parsed.hostname}"
            path_parts = [p for p in parsed.path.split('/') if p]
            site_name = ''
            for i, part in enumerate(path_parts):
                if part == 'sites' and i + 1 < len(path_parts):
                    site_name = path_parts[i + 1]
                    break

            api_url = (
                f"{base_host}/hcmRestApi/resources/latest/"
                f"recruitingCEJobRequisitions"
            )

            for keyword in SEARCH_KEYWORDS:
                kw_results = await self._fetch_keyword(
                    api_url, site_name, base_host, keyword
                )
                all_results.extend(kw_results)

        except Exception as e:
            logger.error(
                f"[{self.company_name}] Oracle HCM error: {e}"
            )
            self.record_error(
                f"Oracle HCM scraper error: "
                f"{self.describe_exception(e)}"
            )

        # Dedupe
        seen = set()
        unique = []
        for r in all_results:
            if r.url not in seen:
                seen.add(r.url)
                unique.append(r)

        unique.sort(
            key=lambda p: p.date_posted or '',
            reverse=True
        )
        return unique
