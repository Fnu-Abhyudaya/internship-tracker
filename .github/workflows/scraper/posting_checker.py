"""Opens every job link before the Excel is sent and reads the posting.

Workday pages are read from the feed behind the page (same text, far
faster); every other link is opened in a real browser. A page that can't
be read keeps its job, marked "Not checked".
"""

import asyncio
import json
import logging
import re
import time
from collections import Counter
from dataclasses import dataclass
from html import unescape
from urllib.parse import urlparse

import aiohttp
from bs4 import BeautifulSoup

from .utils.requirement_rules import judge

logger = logging.getLogger(__name__)

MAX_PAGES_AT_ONCE = 10
MAX_PER_SITE = 2
# Boards that refuse quick visits: seconds between two pages
SITE_GAP = {
    'recruiting.paylocity.com': 1.5,
    'workforcenow.adp.com': 1.2,
    'apply.workable.com': 2.0,
}
PAGE_TIMEOUT_MS = 30000
SETTLE_SECONDS = 14         # longest wait for the text to appear
JOB_TIMEOUT_SECONDS = 90
# Whatever isn't read by then is sent as "Not checked"
TOTAL_LIMIT_SECONDS = 70 * 60
MIN_TEXT = 500

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
)


@dataclass
class PageCheck:
    checked: bool = False
    remove: str = ''    # why the job is removed ('' = keep)
    quote: str = ''
    note: str = ''      # shown in the "Page check" column
    text: str = ''


# Everything on the page, including parts kept in shadow roots
_READ_PAGE = """() => {
  const out = [document.documentElement ? document.documentElement.outerHTML : ''];
  const walk = (root) => {
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) { out.push(el.shadowRoot.innerHTML); walk(el.shadowRoot); }
    }
  };
  walk(document);
  return out.join('\\n');
}"""

_BLOCKS = [
    'p', 'div', 'li', 'ul', 'ol', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'tr',
    'td', 'th', 'dt', 'dd', 'section', 'article', 'header', 'footer',
    'table', 'nav', 'button', 'label', 'option', 'blockquote', 'pre',
]
_DESCRIPTION_WORDS = re.compile(
    r'\b(responsibilit|qualificat|requirement|experience|dut(y|ies)\b|'
    r'skills\b|education\b|you will\b|degree\b)', re.I)
_GONE = re.compile(
    r"(no longer (available|accepting|open|active|posted)|"
    r"(job|position|posting|requisition|page)( you \w+( \w+){0,3})? "
    r"(has been|was|is|could not be|can't be|cannot be|not) "
    r"(filled|closed|removed|expired|found|not found)|"
    r"page not found|job not found|404 error)", re.I)
_BLOCKED = re.compile(
    r'(verify you are (a )?human|captcha|access denied|'
    r'checking your browser|unusual traffic|are you a robot|'
    r'request blocked|security check)', re.I)
_OTHER_JOBS = re.compile(
    r'^(similar|related|recommended|other|more|suggested|featured|recent) '
    r'(jobs?|positions?|openings?|opportunities|roles?|careers)\b'
    r'|^jobs? (you (may|might)|like this|for you)|^you (may|might) also',
    re.I)


def html_to_text(markup):
    soup = BeautifulSoup(markup, 'lxml')
    ads = []
    for tag in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(tag.string or '', strict=False)
        except ValueError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                if item.get('@type') == 'JobPosting':
                    ads.append(' <br> '.join(
                        str(item[k]) for k in (
                            'description', 'qualifications',
                            'experienceRequirements', 'responsibilities')
                        if isinstance(item.get(k), str)))
                stack.extend(v for v in item.values()
                             if isinstance(v, (list, dict)))
    for tag in soup(['script', 'style', 'noscript', 'svg', 'template',
                     'select']):
        tag.decompose()
    for tag in soup.find_all('br'):
        tag.replace_with('\n')
    for tag in soup.find_all(_BLOCKS):
        tag.insert_before('\n')
        tag.insert_after('\n')
    lines = [re.sub(r'\s+', ' ', x).strip()
             for x in soup.get_text().split('\n')]
    text = '\n'.join(x for x in lines if x)
    # The page's own data about this one job (not a list of jobs)
    if len(ads) == 1 and '<' in unescape(ads[0]):
        text += '\n' + html_to_text(unescape(ads[0]))
    elif len(ads) == 1:
        text += '\n' + ads[0]
    return text


def _cut_other_jobs(text):
    """Drop a "Similar jobs" list at the bottom of the page."""
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if len(line) < 60 and _OTHER_JOBS.search(line):
            head = '\n'.join(lines[:i])
            if len(head) > 1500 and \
                    len(_DESCRIPTION_WORDS.findall(head)) >= 4:
                return head
    return text


def _words(text):
    return set(re.findall(r'[a-z0-9]{3,}', text.lower()))


def _shows_job(text, title):
    """Is this really the page of that job (not a list or an error)?"""
    if len(text) < MIN_TEXT or \
            len(_DESCRIPTION_WORDS.findall(text)) < 3:
        return False
    wanted = _words(title)
    return not wanted or \
        len(wanted & _words(text)) >= 0.6 * len(wanted)


def _shared_page(posting):
    """Some companies list all openings on one page. The scraper then adds
    the title to the page address (…/careers#process-engineer), and the
    page's text can't be tied to one job."""
    fragment = urlparse(posting.url).fragment.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', posting.title.lower()).strip('-')
    return bool(fragment) and fragment[:25] == slug[:25]


class PostingChecker:
    def __init__(self, total_limit=TOTAL_LIMIT_SECONDS):
        self.deadline = time.monotonic() + total_limit
        self.pages = asyncio.Semaphore(MAX_PAGES_AT_ONCE)
        self.sites = {}
        self.next_visit = {}
        self.session = None
        self.done = 0
        self.playwright = None
        self.browser = None
        self.browser_lock = asyncio.Lock()

    async def check_all(self, postings):
        """Return {url: PageCheck} for the given postings."""
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(
            timeout=timeout, connector=aiohttp.TCPConnector(ssl=False),
            headers={'User-Agent': USER_AGENT, 'Accept': 'application/json',
                     'Accept-Language': 'en-US,en;q=0.9'})
        try:
            results = await asyncio.gather(
                *(self._check(p, len(postings)) for p in postings))
        finally:
            await self.session.close()
            try:
                if self.browser:
                    await self.browser.close()
                if self.playwright:
                    await self.playwright.stop()
            except Exception as e:
                logger.warning(f"Browser shutdown error: {e}")
        return {p.url: r for p, r in zip(postings, results)}

    async def _get_browser(self):
        """The shared browser, started again if it crashed."""
        async with self.browser_lock:
            if self.playwright is None:
                from playwright.async_api import async_playwright
                self.playwright = await async_playwright().start()
            if self.browser is None or not self.browser.is_connected():
                self.browser = await self.playwright.chromium.launch(
                    headless=True, args=['--no-sandbox',
                                         '--disable-dev-shm-usage',
                                         '--disable-gpu'])
        return self.browser

    async def _check(self, posting, total):
        if _shared_page(posting):
            return PageCheck(note='Not checked: the company lists all '
                                  'its jobs on one page')
        host = urlparse(posting.url).netloc.lower()
        # All Workday companies share one limit
        site = 'workday' if 'myworkdayjobs.com' in host else host
        limit = self.sites.setdefault(site, asyncio.Semaphore(
            4 if site == 'workday' else MAX_PER_SITE))
        async with limit:
            left = self.deadline - time.monotonic()
            if left <= 5:
                return PageCheck(note='Not checked: ran out of time')
            try:
                result = await self._read(posting, site, host)
            except asyncio.TimeoutError:
                result = PageCheck(note='Not checked: the page was too slow')
            except Exception as e:
                logger.warning(f"Page check failed for {posting.url}: {e}")
                result = PageCheck(
                    note='Not checked: the page could not be opened')
        self.done += 1
        if self.done % 100 == 0:
            logger.info(f"Read {self.done} of {total} job pages")
        return result

    async def _read(self, posting, site, host):
        text = ''
        if site == 'workday':
            text = await self._read_workday(posting.url)
        problem = ''
        if not text:
            async with self.pages:
                # The clock starts once it is this page's turn
                left = self.deadline - time.monotonic()
                if left <= 5:
                    return PageCheck(note='Not checked: ran out of time')
                text, problem = await asyncio.wait_for(
                    self._read_in_browser(posting, host),
                    timeout=min(JOB_TIMEOUT_SECONDS, left))
        if problem:
            return PageCheck(note=f'Not checked: {problem}', text=text)
        text = _cut_other_jobs(text)
        verdict = judge(text)
        return PageCheck(checked=True, remove=verdict.remove,
                         quote=verdict.quote, note=verdict.note, text=text)

    async def _read_workday(self, url):
        """Description from Workday's own feed, or '' to use the browser."""
        parsed = urlparse(url)
        parts = [p for p in parsed.path.split('/') if p]
        if parts and re.fullmatch(r'[a-z]{2}-[A-Za-z]{2}', parts[0]):
            parts = parts[1:]
        if len(parts) < 3:
            return ''
        tenant = parsed.netloc.split('.')[0]
        api = (f'https://{parsed.netloc}/wday/cxs/{tenant}/'
               + '/'.join(parts))
        for wait in (5, 15, 0):
            try:
                async with self.session.get(api) as resp:
                    status = resp.status
                    if status == 200:
                        info = (await resp.json(content_type=None)).get(
                            'jobPostingInfo') or {}
                        text = html_to_text(info.get('jobDescription') or '')
                        return text if len(text) >= 200 else ''
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                status = 0
            if status not in (0, 429, 503) or not wait:
                break
            await asyncio.sleep(wait)
        return ''

    async def _wait_turn(self, host):
        gap = SITE_GAP.get(host, 0.5)
        now = time.monotonic()
        slot = max(now, self.next_visit.get(host, 0))
        self.next_visit[host] = slot + gap
        await asyncio.sleep(slot - now)

    async def _read_in_browser(self, posting, host):
        """Return (text, problem)."""
        await self._wait_turn(host)
        browser = await self._get_browser()
        context = await browser.new_context(
            user_agent=USER_AGENT, locale='en-US',
            viewport={'width': 1366, 'height': 900})
        try:
            await context.route('**/*', self._skip_heavy)
            page = await context.new_page()
            response = await page.goto(
                posting.url, wait_until='domcontentloaded',
                timeout=PAGE_TIMEOUT_MS)
            status = response.status if response else 200
            text, last = '', -1
            end = time.monotonic() + SETTLE_SECONDS
            while True:
                await page.wait_for_timeout(1500)
                text = await self._page_text(page)
                ready = _shows_job(text, posting.title)
                # Done once the job is there and nothing more is loading
                if ready and len(text) == last:
                    return text, ''
                last = len(text)
                if time.monotonic() > end:
                    break
                if status in (404, 410) and not ready:
                    break
            if ready:
                return text, ''
            if status in (404, 410) or _GONE.search(text):
                return text, 'the page says the job is gone'
            if status in (401, 403, 405, 429) or _BLOCKED.search(text):
                return text, 'the site blocks automatic visits'
            return text, 'no job description found on the page'
        finally:
            await context.close()

    @staticmethod
    async def _skip_heavy(route):
        if route.request.resource_type in ('image', 'media', 'font'):
            await route.abort()
        else:
            await route.continue_()

    @staticmethod
    async def _page_text(page):
        parts = []
        for frame in page.frames:
            try:
                parts.append(html_to_text(await frame.evaluate(_READ_PAGE)))
            except Exception:
                continue        # frame closed or still loading
        return '\n'.join(p for p in parts if p)


def check_postings(postings):
    """Open every posting's page. Never raises: on a crash every job is
    kept and marked as not checked."""
    started = time.monotonic()
    try:
        async def run():
            return await PostingChecker().check_all(postings)
        checks = asyncio.run(run())
    except Exception as e:
        logger.error(f"Page check crashed: {e}")
        checks = {}
    for p in postings:
        checks.setdefault(p.url, PageCheck(
            note='Not checked: the page check stopped early'))
    kinds = Counter(
        'removed' if c.remove else 'kept' if c.checked else 'not checked'
        for c in checks.values())
    logger.info(
        f"Page check: {len(postings)} jobs in "
        f"{(time.monotonic() - started) / 60:.0f} min: "
        f"{kinds['kept']} kept, {kinds['removed']} removed, "
        f"{kinds['not checked']} not checked")
    for why, n in Counter(c.note for c in checks.values()
                          if not c.checked).most_common():
        logger.info(f"  {n} x {why}")
    return checks
