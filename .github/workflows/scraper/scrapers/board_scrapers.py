"""Scrapers for the job boards that small and mid-size employers use.

  * BambooHRScraper   - <company>.bamboohr.com
  * PaylocityScraper  - recruiting.paylocity.com
  * UKGProScraper     - recruiting.ultipro.com / recruiting2.ultipro.com
  * RipplingScraper   - ats.rippling.com
  * JazzHRScraper     - <company>.applytojob.com
  * BreezyScraper     - <company>.breezy.hr
  * WorkableScraper   - apply.workable.com
  * JobviteScraper    - jobs.jobvite.com
  * RecruiteeScraper  - <company>.recruitee.com
  * PinpointScraper   - <company>.pinpointhq.com
  * ADPFeedScraper    - workforcenow.adp.com
  * DayforceScraper   - jobs.dayforcehcm.com
  * PaycomScraper     - paycomonline.net

Each one reads the board's own job feed, so no browser is needed.
"""

import json
import re
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from .base_scraper import JobPosting
from .feed_scrapers import _FilteredScraper
from ..utils.helpers import clean_text, normalize_url

US_NAMES = {'us', 'usa', 'united states', 'united states of america'}


def _place(city, state, country):
    """Join the parts of an address, always naming the US when it is one,
    because "Pune, IN" (India) would otherwise pass for Indiana."""
    country = clean_text(str(country or ''))
    if country.lower() in US_NAMES:
        country = 'United States'
    parts = [clean_text(str(x)) for x in (city, state, country) if x]
    return ', '.join(parts) or 'N/A'


def _is_foreign(country):
    country = clean_text(str(country or '')).lower()
    return bool(country) and country not in US_NAMES


class _BoardScraper(_FilteredScraper):
    @property
    def host(self):
        p = urlparse(self.base_url)
        return f'{p.scheme}://{p.netloc}'

    @property
    def slug(self):
        """First part of the address after the host name."""
        return urlparse(self.base_url).path.strip('/').split('/')[0]

    def job(self, title, url, location=None, date=None):
        return JobPosting(
            title=clean_text(title or ''), company=self.company_name,
            url=url, date_posted=(str(date)[:10] if date else None),
            location=location or 'N/A')


class BambooHRScraper(_BoardScraper):
    """base_url is https://<company>.bamboohr.com/careers"""

    async def collect(self):
        data = await self.fetch_json(f'{self.host}/careers/list')
        jobs = []
        for j in (data or {}).get('result') or []:
            ats = j.get('atsLocation') or {}
            loc = j.get('location') or {}
            country = ats.get('country')
            if _is_foreign(country):
                continue
            jobs.append(self.job(
                j.get('jobOpeningName'), f"{self.host}/careers/{j.get('id')}",
                _place(loc.get('city') or ats.get('city'),
                       loc.get('state') or ats.get('state'), country)))
        return jobs


class PaylocityScraper(_BoardScraper):
    """base_url is https://recruiting.paylocity.com/recruiting/jobs/All/<id>"""

    async def collect(self):
        text = await self.fetch(self.base_url)
        if not text:
            return []
        m = re.search(r'window\.pageData\s*=\s*', text)
        if not m:
            self.record_error('Job list not found on the page '
                              '(site layout may have changed)')
            return []
        data, _ = json.JSONDecoder().raw_decode(text[m.end():])
        jobs = []
        for j in data.get('Jobs') or []:
            loc = j.get('JobLocation') or {}
            if _is_foreign(loc.get('Country')):
                continue
            place = _place(loc.get('City'), loc.get('State'),
                           loc.get('Country'))
            if place in ('N/A', 'United States'):
                place = clean_text(j.get('LocationName') or '') or place
            jobs.append(self.job(
                j.get('JobTitle'),
                'https://recruiting.paylocity.com/Recruiting/Jobs/Details/'
                f"{j.get('JobId')}", place, j.get('PublishedDate')))
        return jobs


class UKGProScraper(_BoardScraper):
    """base_url is https://recruiting.ultipro.com/<code>/JobBoard/<id>"""

    TOP = 50
    MAX_PAGES = 10

    async def collect(self):
        base = self.base_url.rstrip('/')
        await self.create_session()
        jobs, total = [], None
        for page_num in range(self.MAX_PAGES):
            payload = {
                'opportunitySearch': {
                    'Top': self.TOP, 'Skip': page_num * self.TOP,
                    'QueryString': '', 'Filters': [],
                    'OrderBy': [{'Value': 'postedDateDesc',
                                 'PropertyName': 'PostedDate',
                                 'Ascending': False}]},
                'matchCriteria': {
                    'PreferredJobs': [], 'Educations': [],
                    'LicenseAndCertifications': [], 'Skills': [],
                    'hasNoLicenses': False, 'SkippedSkills': []}}
            async with self.session.post(
                    f'{base}/JobBoardView/LoadSearchResults',
                    json=payload) as resp:
                if resp.status != 200:
                    self.record_error(f'HTTP {resp.status} from job search')
                    break
                data = await resp.json(content_type=None)
            self.record_success()
            batch = data.get('opportunities') or []
            total = data.get('totalCount') or 0
            for j in batch:
                addrs = [(x or {}).get('Address') or {}
                         for x in j.get('Locations') or []]
                us = [a for a in addrs if not _is_foreign(
                    (a.get('Country') or {}).get('Code', '')
                    .replace('USA', 'US'))]
                if addrs and not us:
                    continue
                a = us[0] if us else {}
                jobs.append(self.job(
                    j.get('Title'),
                    f"{base}/OpportunityDetail?opportunityId={j.get('Id')}",
                    _place(a.get('City'), (a.get('State') or {}).get('Code'),
                           (a.get('Country') or {}).get('Code')),
                    j.get('PostedDate')))
            if not batch or (page_num + 1) * self.TOP >= total:
                break
        return jobs


class RipplingScraper(_BoardScraper):
    """base_url is https://ats.rippling.com/<company>/jobs"""

    async def collect(self):
        data = await self.fetch_json(
            f'https://api.rippling.com/platform/api/ats/v1/board/'
            f'{self.slug}/jobs')
        found = {}
        for j in data if isinstance(data, list) else []:
            # A job in several places is listed once per place
            place = clean_text((j.get('workLocation') or {}).get('label'))
            found.setdefault(j.get('uuid'), (j, []))[1].append(place)
        jobs = []
        for j, places in found.values():
            jobs.append(self.job(j.get('name'), j.get('url'),
                                 '; '.join(p for p in places if p)))
        return jobs


class JazzHRScraper(_BoardScraper):
    """base_url is https://<company>.applytojob.com/apply"""

    async def collect(self):
        text = await self.fetch(f'{self.host}/apply')
        jobs = []
        for item in BeautifulSoup(text or '', 'lxml').select(
                'li.list-group-item'):
            link = item.select_one('a[href*="/apply/"]')
            if not link:
                continue
            place = item.select_one('ul li')
            jobs.append(self.job(
                link.get_text(),
                normalize_url(self.base_url, link['href']).split('?')[0],
                clean_text(place.get_text()) if place else None))
        return jobs


class BreezyScraper(_BoardScraper):
    """base_url is https://<company>.breezy.hr"""

    async def collect(self):
        data = await self.fetch_json(f'{self.host}/json')
        jobs = []
        for j in data or []:
            loc = j.get('location') or {}
            country = (loc.get('country') or {}).get('id')
            if _is_foreign(country):
                continue
            jobs.append(self.job(
                j.get('name'), j.get('url'),
                _place(loc.get('city'), (loc.get('state') or {}).get('id'),
                       country), j.get('published_date')))
        return jobs


class WorkableScraper(_BoardScraper):
    """base_url is https://apply.workable.com/<company>/"""

    async def collect(self):
        data = await self.fetch_json(
            f'https://apply.workable.com/api/v1/widget/accounts/{self.slug}')
        jobs = []
        for j in (data or {}).get('jobs') or []:
            if _is_foreign(j.get('country')):
                continue
            jobs.append(self.job(
                j.get('title'), j.get('url') or j.get('shortlink'),
                _place(j.get('city'), j.get('state'), j.get('country')),
                j.get('published_on') or j.get('created_at')))
        return jobs


class JobviteScraper(_BoardScraper):
    """base_url is https://jobs.jobvite.com/<company>/jobs"""

    async def collect(self):
        text = await self.fetch(self.base_url)
        jobs, seen = [], set()
        for link in BeautifulSoup(text or '', 'lxml').select(
                'a[href*="/job/"]'):
            url = normalize_url(self.base_url, link['href'])
            if url in seen:
                continue
            seen.add(url)
            row = link.find_parent(['tr', 'li']) or link
            place = row.select_one(
                '.jv-job-list-location, [class*="location"]')
            name = link.select_one('.jv-job-list-name') or link
            jobs.append(self.job(
                name.get_text(), url,
                clean_text(place.get_text()) if place else None))
        return jobs


class RecruiteeScraper(_BoardScraper):
    """base_url is https://<company>.recruitee.com"""

    async def collect(self):
        data = await self.fetch_json(f'{self.host}/api/offers/')
        return [
            self.job(j.get('title'), j.get('careers_url'),
                     _place(j.get('city'), j.get('state_code'),
                            j.get('country')), j.get('published_at'))
            for j in (data or {}).get('offers') or []
            if not _is_foreign(j.get('country'))]


class PinpointScraper(_BoardScraper):
    """base_url is https://<company>.pinpointhq.com"""

    async def collect(self):
        data = await self.fetch_json(f'{self.host}/postings.json')
        jobs = []
        for j in (data or {}).get('data') or []:
            loc = j.get('location') or {}
            jobs.append(self.job(
                j.get('title'), j.get('url'),
                _place(loc.get('city'), loc.get('province'),
                       loc.get('country'))))
        return jobs


class ADPFeedScraper(_BoardScraper):
    """ADP Workforce Now, read from its public job feed (no browser).
    base_url is .../recruitment/recruitment.html?cid=<id>&ccId=<id>"""

    MAX_JOBS = 400

    async def collect(self):
        query = parse_qs(urlparse(self.base_url).query)
        cid, cc_id = query['cid'][0], query['ccId'][0]
        site = 'https://workforcenow.adp.com/mascsr/default'
        jobs, seen = [], set()
        while len(seen) < self.MAX_JOBS:
            data = await self.fetch_json(
                f'{site}/careercenter/public/events/staffing/v1/'
                'job-requisitions',
                params={'cid': cid, 'ccId': cc_id, 'lang': 'en_US',
                        'locale': 'en_US', '$top': 20, '$skip': len(seen)})
            batch = [j for j in (data or {}).get('jobRequisitions') or []
                     if j.get('itemID') not in seen]
            if not batch:
                break
            for j in batch:
                seen.add(j.get('itemID'))
                addr = ((j.get('requisitionLocations') or [{}])[0]
                        or {}).get('address') or {}
                state = addr.get('countrySubdivisionLevel1') or {}
                country = (addr.get('country') or {}).get('codeValue')
                if _is_foreign(country):
                    continue
                jobs.append(self.job(
                    j.get('requisitionTitle'),
                    f'{site}/mdf/recruitment/recruitment.html?cid={cid}'
                    f"&ccId={cc_id}&jobId={j.get('itemID')}&lang=en_US",
                    _place(addr.get('cityName'), state.get('codeValue'),
                           country), j.get('postDate')))
            if len(seen) >= int((data.get('meta') or {}).get(
                    'totalNumber') or 0):
                break
        return jobs


class DayforceScraper(_BoardScraper):
    """base_url is https://jobs.dayforcehcm.com/<company>/<board>"""

    MAX_PAGES = 12

    async def collect(self):
        company, board = urlparse(
            self.base_url).path.strip('/').split('/')[:2]
        token = await self.fetch_json(f'{self.host}/api/auth/csrf')
        if not token:
            return []
        jobs, seen = [], set()
        for _ in range(self.MAX_PAGES):
            async with self.session.post(
                    f'{self.host}/api/geo/{company}/jobposting/search',
                    headers={'X-CSRF-TOKEN': token.get('csrfToken', '')},
                    json={'clientNamespace': company, 'jobBoardCode': board,
                          'cultureCode': 'en-US', 'distanceUnit': 0,
                          'paginationStart': len(seen)}) as resp:
                if resp.status != 200:
                    self.record_error(f'HTTP {resp.status} from job search')
                    break
                data = await resp.json(content_type=None)
            self.record_success()
            batch = [j for j in data.get('jobPostings') or []
                     if j.get('jobPostingId') not in seen]
            if not batch:
                break
            for j in batch:
                seen.add(j.get('jobPostingId'))
                locs = j.get('postingLocations') or []
                us = [x for x in locs
                      if not _is_foreign(x.get('isoCountryCode'))]
                if locs and not us:
                    continue
                a = us[0] if us else {}
                jobs.append(self.job(
                    j.get('jobTitle'),
                    f"{self.host}/en-US/{company}/{board}/jobs/"
                    f"{j.get('jobPostingId')}",
                    _place(a.get('cityName'), a.get('stateCode'),
                           a.get('isoCountryCode')),
                    j.get('postingStartTimestampUTC')))
            if len(seen) >= int(data.get('maxCount') or 0):
                break
        return jobs


class PaycomScraper(_BoardScraper):
    """base_url is https://www.paycomonline.net/v4/ats/web.php/portal/<id>/
    career-page"""

    async def collect(self):
        text = await self.fetch(self.base_url)
        token = re.search(r'"sessionJWT"\s*:\s*"([^"]+)"', text or '')
        host = re.search(
            r'https:(?:\\?/){2}portal-applicant-tracking[\w.-]+', text or '')
        if not token or not host:
            if text:
                self.record_error('Job list not found on the page '
                                  '(site layout may have changed)')
            return []
        api = host.group(0).replace('\\', '')
        portal = self.base_url.split('/portal/')[1].split('/')[0]
        jobs, skip = [], 0
        for _ in range(10):
            async with self.session.post(
                    f'{api}/api/ats/job-posting-previews/search',
                    headers={'Authorization': token.group(1)},
                    json={'skip': skip, 'take': 100, 'filtersForQuery': {
                        'distanceFrom': 0, 'workEnvironments': [],
                        'positionTypes': [], 'educationLevels': [],
                        'categories': [], 'travelTypes': [],
                        'shiftTypes': [], 'otherFilters': [],
                        'keywordSearchText': '', 'location': '',
                        'sortOption': ''}}) as resp:
                if resp.status != 200:
                    self.record_error(f'HTTP {resp.status} from job search')
                    break
                data = await resp.json(content_type=None)
            self.record_success()
            batch = data.get('jobPostingPreviews') or []
            for j in batch:
                jobs.append(self.job(
                    j.get('jobTitle'),
                    'https://www.paycomonline.net/v4/ats/web.php/portal/'
                    f"{portal}/jobs/{j.get('jobId')}",
                    clean_text(str(j.get('locations') or ''))))
            skip += len(batch)
            if not batch or skip >= int(
                    data.get('jobPostingPreviewsCount') or 0):
                break
        return jobs
