"""Career pages that list openings as plain headings, with no job links."""

import re

from .base_scraper import BaseScraper, JobPosting
from .playwright_scraper import get_browser
from ..utils.helpers import clean_text
from ..utils.keywords import matches_role_keywords

# Where such pages put a job title: headings, accordion bars, bold lines.
TITLE_ELEMENTS = (
    'h1, h2, h3, h4, h5, h6, summary, button, strong, b, dt, '
    '[role="button"], [class*="title" i], [class*="accordion" i], '
    '[class*="toggle" i]'
)

ROLE_WORDS = re.compile(
    r'\b(engineer|technician|machinist|operator|analyst|designer|'
    r'supervisor|coordinator|assembler|welder|scientist|estimator|'
    r'superintendent|electrician|mechanic|inspector|drafter|installer|'
    r'manager|intern|internship|co-?op|specialist|buyer|planner|developer|'
    r'architect|chemist|fabricator|programmer|director|surveyor|geologist|'
    r'associate|foreman|administrator|accountant|assistant|driver|laborer|'
    r'representative|lead)s?\b', re.IGNORECASE)

# Sentences, slogans and buttons that merely mention a role word.
NOT_A_TITLE = re.compile(
    r"[?!]|\b(we|we're|our|you|your|us|why|how|what|who|meet|join|apply|"
    r"applying|hiring|looking|cookies?|about|contact|learn|read|view|"
    r"submit|download|reports? to|must|will)\b", re.IGNORECASE)

# A section heading rather than one opening.
SECTION_HEADING = re.compile(
    r'^((corporate|college|construction|summer|jag|our) )?(internships?|co-?ops?)'
    r'( ?[&/+] ?(internships?|co-?ops?))?( programs?| opportunities)?$|'
    r'^\w+s \d+$|\w{4,}\.$|\b(spotlight|jobs|responsibilities|'
    r'qualifications|job description)\b', re.IGNORECASE)


class PageListScraper(BaseScraper):
    """Reads job titles straight off a page that has no page per job."""

    def __init__(self, company_name, base_url,
                 filter_internships=True, wait_seconds=4):
        super().__init__(company_name, base_url)
        self.filter_internships = filter_internships
        self.wait_seconds = wait_seconds

    async def scrape(self):
        browser = await get_browser()
        context = await browser.new_context(user_agent=(
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36'))
        try:
            page = await context.new_page()
            response = await page.goto(
                self.base_url, wait_until='domcontentloaded', timeout=45000)
            if response is not None and response.status >= 400:
                self.record_error(
                    f'HTTP {response.status} when loading {self.base_url}')
                return []
            await page.wait_for_timeout(self.wait_seconds * 1000)
            texts = await page.eval_on_selector_all(
                TITLE_ELEMENTS,
                "els => els.filter(e => !e.closest('nav, footer, header'))"
                ".map(e => e.textContent)")
            self.record_success()
        except Exception as e:
            self.record_error(f'Page failed to load ({self.base_url}): '
                              f'{self.describe_exception(e)}')
            return []
        finally:
            await context.close()

        jobs = {}
        for text in texts:
            title = re.sub(r'^(job )?(title|position)\s*:\s*', '',
                           clean_text(text or ''), flags=re.IGNORECASE)
            title = title.strip(' :+-–—•')
            if not 5 <= len(title) <= 90 or not ROLE_WORDS.search(title) \
                    or NOT_A_TITLE.search(title) \
                    or SECTION_HEADING.search(title):
                continue
            if self.filter_internships and not matches_role_keywords(title):
                continue
            slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
            # The page has no address per job, so add the title to the
            # page address to tell the openings apart.
            jobs.setdefault(slug, JobPosting(
                title=title, company=self.company_name,
                url=f"{self.base_url.split('#')[0]}#{slug}", location='N/A'))
        return list(jobs.values())
