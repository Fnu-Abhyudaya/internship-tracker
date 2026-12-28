import logging
import asyncio
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
from urllib.parse import urlparse

import aiohttp

logger = logging.getLogger(__name__)

# Job boards shared by hundreds of companies, with the seconds to leave
# between two requests to them. Going faster gets refused: most answer
# HTTP 429 (too many requests), ADP answers HTTP 500.
SHARED_HOST_GAP = {
    'boards-api.greenhouse.io': 0.7,
    'recruiting.paylocity.com': 1.5,
    'workforcenow.adp.com': 1.2,
    'apply.workable.com': 1.5,
}
# A refused request to one of them is tried again after these waits (seconds)
SHARED_HOST_RETRY_WAITS = (20, 60)
_next_slot = {}


@dataclass
class JobPosting:
    title: str
    company: str
    url: str
    date_posted: Optional[str] = None
    location: Optional[str] = None
    scraped_at: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    def to_dict(self) -> dict:
        return {
            'Role': self.title,
            'Company': self.company,
            'Link': self.url,
            'Date Posted': self.date_posted or 'N/A',
            'Location': self.location or 'N/A',
        }


class BaseScraper(ABC):
    def __init__(self, company_name: str, base_url: str,
                 rate_limit: float = 1.0):
        self.company_name = company_name
        self.base_url = base_url
        self.rate_limit = rate_limit
        self.session: Optional[aiohttp.ClientSession] = None
        # Scan-health tracking (reported in the Excel "Scan Issues" sheet)
        self.errors: List[str] = []
        self.pages_ok: int = 0
        self.headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            'Accept': (
                'text/html,application/xhtml+xml,application/xml;'
                'q=0.9,*/*;q=0.8'
            ),
            'Accept-Language': 'en-US,en;q=0.5',
        }

    def record_error(self, message: str):
        """Remember a problem hit while scanning this site."""
        message = ' '.join(str(message).split())
        if len(message) > 300:
            message = message[:297] + '...'
        self.errors.append(message)

    def record_success(self):
        """Note that a page/API request for this site loaded fine."""
        self.pages_ok += 1

    @staticmethod
    def describe_exception(e: Exception) -> str:
        text = str(e).strip()
        name = type(e).__name__
        return f"{name}: {text}" if text else name

    async def create_session(self):
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=30)
            connector = aiohttp.TCPConnector(limit=5, ssl=False)
            self.session = aiohttp.ClientSession(
                headers=self.headers,
                timeout=timeout,
                connector=connector
            )

    async def close_session(self):
        if self.session:
            await self.session.close()
            self.session = None

    async def _paced(self, load, url, params):
        """Load an address. On shared job boards, wait for a free slot
        first, and try again when the board refuses the request."""
        host = urlparse(url).netloc
        gap = SHARED_HOST_GAP.get(host)
        if not gap:
            return await load(url, params)
        for wait in (*SHARED_HOST_RETRY_WAITS, None):
            now = time.monotonic()
            slot = max(now, _next_slot.get(host, 0))
            _next_slot[host] = slot + gap
            await asyncio.sleep(slot - now)
            data = await load(url, params)
            if data is not None or wait is None or not self.errors or \
                    not re.search(r'HTTP (429|500)', self.errors[-1]):
                return data
            self.errors.pop()
            await asyncio.sleep(wait)

    async def fetch(self, url: str,
                    params: dict = None) -> Optional[str]:
        return await self._paced(self._fetch_text, url, params)

    async def fetch_json(self, url: str,
                         params: dict = None) -> Optional[dict]:
        return await self._paced(self._fetch_json, url, params)

    async def _fetch_text(self, url: str,
                          params: dict = None) -> Optional[str]:
        try:
            await self.create_session()
            await asyncio.sleep(self.rate_limit)
            async with self.session.get(
                url, params=params, allow_redirects=True
            ) as response:
                if response.status == 200:
                    self.record_success()
                    return await response.text()
                else:
                    logger.warning(
                        f"[{self.company_name}] "
                        f"HTTP {response.status} for {url}"
                    )
                    self.record_error(
                        f"HTTP {response.status} when loading {url}"
                    )
                    return None
        except Exception as e:
            logger.error(
                f"[{self.company_name}] Error fetching {url}: {e}"
            )
            self.record_error(
                f"Could not load {url} "
                f"({self.describe_exception(e)})"
            )
            return None

    async def _fetch_json(self, url: str,
                          params: dict = None) -> Optional[dict]:
        try:
            await self.create_session()
            await asyncio.sleep(self.rate_limit)
            async with self.session.get(
                url, params=params, allow_redirects=True
            ) as response:
                if response.status == 200:
                    data = await response.json(content_type=None)
                    self.record_success()
                    return data
                else:
                    logger.warning(
                        f"[{self.company_name}] "
                        f"HTTP {response.status}"
                    )
                    self.record_error(
                        f"HTTP {response.status} from {url}"
                    )
                    return None
        except Exception as e:
            logger.error(
                f"[{self.company_name}] JSON error: {e}"
            )
            self.record_error(
                f"Bad/unreadable response from {url} "
                f"({self.describe_exception(e)})"
            )
            return None

    @abstractmethod
    async def scrape(self) -> List[JobPosting]:
        pass

    async def run(self) -> List[JobPosting]:
        try:
            logger.info(f"Scraping {self.company_name}...")
            results = await self.scrape()
            logger.info(
                f"[{self.company_name}] "
                f"Found {len(results)} postings"
            )
            return results
        except Exception as e:
            logger.error(
                f"[{self.company_name}] Scraper failed: {e}"
            )
            self.record_error(
                f"Scraper crashed: {self.describe_exception(e)}"
            )
            return []
        finally:
            await self.close_session()
