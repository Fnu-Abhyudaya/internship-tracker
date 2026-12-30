"""Main entry point for the internship scraper."""

import os
import sys
import asyncio
import logging
import traceback
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List

import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side
)
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.utils import get_column_letter

from .scrapers.base_scraper import JobPosting
from .scrapers.company_configs import get_all_scrapers
from .scrapers.playwright_scraper import shutdown_browser
from .posting_checker import check_postings
from .email_sender import send_email, send_no_results_email
from .utils.keywords import matches_role_keywords, is_us_location
from .utils.role_filter import classify, MAIN, BORDERLINE
from .utils.seen_tracker import (
    load_history, filter_new_postings,
    add_to_history, save_history
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('scraper.log', mode='w'),
    ]
)
logger = logging.getLogger(__name__)

RECIPIENT_EMAIL = os.environ.get(
    'RECIPIENT_EMAIL', 'abhyudaya.manipal@gmail.com'
)
OUTPUT_DIR = Path('output')
MAX_CONCURRENT = 12
SCRAPER_TIMEOUT_SECONDS = 600
MAX_DETAILS_PER_SITE = 3


@dataclass
class ScanIssue:
    """A website that could not be scanned cleanly."""
    company: str
    website: str
    status: str      # 'Failed', 'Partial' or 'Timed out'
    details: str


def summarize_errors(errors: List[str]) -> str:
    """Collapse repeated error messages into a short readable string."""
    counts = Counter(errors)
    parts = []
    for msg, n in counts.most_common(MAX_DETAILS_PER_SITE):
        parts.append(f"{msg} (x{n})" if n > 1 else msg)
    extra = len(counts) - len(parts)
    if extra > 0:
        parts.append(f"...and {extra} other error type(s) - see scraper.log")
    return '\n'.join(parts)


def build_scan_issue(scraper, timed_out=False, crash=None):
    """Return a ScanIssue for this scraper, or None if it ran cleanly."""
    errors = list(getattr(scraper, 'errors', []) or [])
    pages_ok = getattr(scraper, 'pages_ok', 0)
    if crash is not None:
        errors.append(f"Unexpected crash: {crash}")

    if timed_out:
        details = (
            f"Did not finish within {SCRAPER_TIMEOUT_SECONDS} seconds; "
            f"jobs from this site may be missing."
        )
        if errors:
            details += '\n' + summarize_errors(errors)
        return ScanIssue(scraper.company_name, scraper.base_url,
                         'Timed out', details)
    if not errors:
        return None
    status = 'Partial' if pages_ok > 0 else 'Failed'
    return ScanIssue(scraper.company_name, scraper.base_url,
                     status, summarize_errors(errors))


async def run_scraper_with_semaphore(scraper, semaphore, stats,
                                    scan_issues):
    async with semaphore:
        try:
            results = await asyncio.wait_for(
                scraper.run(), timeout=SCRAPER_TIMEOUT_SECONDS
            )
            stats[scraper.company_name] = len(results)
            issue = build_scan_issue(scraper)
            if issue:
                scan_issues.append(issue)
            return results
        except asyncio.TimeoutError:
            logger.warning(f"[{scraper.company_name}] Timed out")
            stats[scraper.company_name] = 'TIMEOUT'
            scan_issues.append(build_scan_issue(scraper, timed_out=True))
            return []
        except Exception as e:
            logger.error(f"[{scraper.company_name}] Error: {e}")
            stats[scraper.company_name] = f'ERROR: {e}'
            scan_issues.append(build_scan_issue(scraper, crash=e))
            return []


async def run_all_scrapers():
    try:
        scrapers = get_all_scrapers()
    except Exception as e:
        logger.error(f"Failed to load scrapers: {e}")
        logger.error(traceback.format_exc())
        return [], {}, [ScanIssue(
            'ALL WEBSITES', 'N/A', 'Failed',
            f"The list of websites could not be loaded, so nothing "
            f"was scanned: {e}"
        )]

    logger.info(f"Starting {len(scrapers)} scrapers...")
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)
    stats = {}
    scan_issues = []
    tasks = [
        run_scraper_with_semaphore(s, semaphore, stats, scan_issues)
        for s in scrapers
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_postings = []
    for i, result in enumerate(results):
        if isinstance(result, list):
            all_postings.extend(result)
        elif isinstance(result, Exception):
            logger.error(
                f"Scraper {scrapers[i].company_name} "
                f"failed: {result}"
            )
            scan_issues.append(
                build_scan_issue(scrapers[i], crash=result)
            )

    try:
        await shutdown_browser()
    except Exception as e:
        logger.warning(f"Browser shutdown error: {e}")

    logger.info(f"Total raw postings: {len(all_postings)}")
    logger.info(
        f"Websites with scan issues: {len(scan_issues)} "
        f"of {len(scrapers)}"
    )
    return all_postings, stats, scan_issues


def final_filter(postings):
    """Filter by role keywords and US location."""
    filtered = []
    rejected_kw = 0
    rejected_loc = 0
    for p in postings:
        if not matches_role_keywords(p.title):
            rejected_kw += 1
            continue
        if p.location and p.location != 'N/A':
            if not is_us_location(p.location):
                rejected_loc += 1
                continue
        filtered.append(p)
    logger.info(
        f"Filter results: kept {len(filtered)}, "
        f"rejected {rejected_kw} (keyword), "
        f"rejected {rejected_loc} (location)"
    )
    return filtered


def split_by_role(postings):
    """Split into mechanical engineering postings and borderline ones.

    Returns (main, borderline). borderline is a list of
    (posting, reason) pairs. Everything else is left out, including
    roles above senior level."""
    main_list, borderline = [], []
    for p in postings:
        sheet, reason = classify(p.title, p.company)
        if sheet == MAIN:
            main_list.append(p)
        elif sheet == BORDERLINE:
            borderline.append((p, reason))
    left_out = len(postings) - len(main_list) - len(borderline)
    logger.info(
        f"Role filter: {len(main_list)} mechanical, "
        f"{len(borderline)} borderline, {left_out} left out"
    )
    return main_list, borderline


def deduplicate_within_run(postings):
    """Remove duplicates within this single run (by URL)."""
    seen_urls = set()
    unique = []
    for p in postings:
        url_key = (p.url or '').lower().strip().rstrip('/')
        if url_key and url_key not in seen_urls:
            seen_urls.add(url_key)
            unique.append(p)
    logger.info(
        f"Within-run dedup: {len(postings)} -> {len(unique)}"
    )
    return unique


def log_company_stats(stats):
    """Print a per-company summary to the log."""
    logger.info("=" * 60)
    logger.info("PER-COMPANY RESULTS:")
    logger.info("=" * 60)
    for company in sorted(stats.keys()):
        count = stats[company]
        if isinstance(count, int):
            marker = "OK " if count > 0 else "-- "
            logger.info(f"  {marker} {company}: {count}")
        else:
            logger.info(f"  ERR {company}: {count}")
    logger.info("=" * 60)


def _parse_date(text):
    """Turn the different date formats sites use into a real date."""
    if not text:
        return None
    text = str(text).strip()
    for fmt, n in (('%Y-%m-%d', 10), ('%b %d, %Y', None),
                   ('%B %d, %Y', None), ('%m/%d/%Y', None),
                   ('%d %b %Y', None)):
        try:
            return datetime.strptime(text[:n] if n else text, fmt)
        except ValueError:
            continue
    return None


def sort_newest_first(postings):
    """Sort companies A-Z; within a company, newest first
    (undated entries at the bottom, then by title)."""
    def key(p):
        d = _parse_date(p.date_posted)
        return (p.company.lower(),
                0 if d else 1,
                -(d.timestamp()) if d else 0,
                p.title.lower())
    return sorted(postings, key=key)


def add_postings_sheet(ws, postings, border, reasons=None, extra=None):
    """Fill a sheet with job rows. reasons (one per posting) adds a
    "Why it is here" column. extra adds more columns: a list of
    (header, width, one value per posting)."""
    extra = extra or []
    header_fill = PatternFill(
        start_color='2563EB', end_color='2563EB',
        fill_type='solid'
    )
    headers = ['S.No', 'Role', 'Company', 'Link',
               'Date Posted', 'Location']
    widths = [8, 55, 25, 60, 18, 30]
    if reasons is not None:
        headers.append('Why it is here')
        widths.append(70)
    for header, width, _ in extra:
        headers.append(header)
        widths.append(width)

    for col, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, size=12, color='FFFFFF')
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal='center', vertical='center'
        )
        cell.border = border
        ws.column_dimensions[get_column_letter(col)].width = w

    ws.freeze_panes = 'A2'
    last_col = get_column_letter(len(headers))
    ws.auto_filter.ref = f'A1:{last_col}{max(len(postings) + 1, 2)}'

    alt_fill = PatternFill(
        start_color='EFF6FF', end_color='EFF6FF',
        fill_type='solid'
    )
    link_font = Font(
        color='2563EB', underline='single', size=11
    )
    data_align = Alignment(vertical='center', wrap_text=True)

    for row_num, posting in enumerate(postings, 2):
        row_data = [
            row_num - 1,
            posting.title,
            posting.company,
            posting.url,
            posting.date_posted or 'N/A',
            posting.location or 'N/A',
        ]
        if reasons is not None:
            row_data.append(reasons[row_num - 2])
        row_data += [values[row_num - 2] for _, _, values in extra]
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.alignment = data_align
            cell.border = border
            if row_num % 2 == 0:
                cell.fill = alt_fill
            if col == 4 and value and value != 'N/A':
                cell.font = link_font
                cell.hyperlink = value


def split_by_page(new_jobs, new_borderline, checks):
    """Take out the jobs whose own page rules them out (US person,
    citizenship, clearance, or 5+ years of experience required).

    Returns (jobs, borderline, removed)."""
    def out(p):
        return bool(checks[p.url].remove)
    jobs = [p for p in new_jobs if not out(p)]
    borderline = [(p, why) for p, why in new_borderline if not out(p)]
    removed = [p for p in new_jobs + [p for p, _ in new_borderline]
               if out(p)]
    return jobs, borderline, removed


def _page_note(check):
    """Text for the "Page check" column."""
    if check is None:
        return 'Not checked'
    return clean_cell(check.note) or 'OK'


def clean_cell(text):
    """Drop control characters, which Excel files can't hold."""
    return ILLEGAL_CHARACTERS_RE.sub('', text or '')


def create_excel(postings, scan_issues=None, borderline=None,
                 removed=None, checks=None):
    """Build and save the styled Excel report.
    borderline is a list of (posting, reason) pairs, removed the postings
    ruled out by their own page, checks a {url: PageCheck} dict."""
    checks = checks or {}
    removed = sort_newest_first(removed or [])
    scan_issues = scan_issues or []
    borderline = borderline or []
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime('%Y-%m-%d')
    filepath = OUTPUT_DIR / f'internship_postings_{today}.xlsx'

    postings = sort_newest_first(postings)
    # Group by reason; companies stay A-Z inside each group
    reason_of = {id(p): reason for p, reason in borderline}
    borderline_postings = sorted(
        sort_newest_first([p for p, _ in borderline]),
        key=lambda p: (reason_of[id(p)].startswith('General'),
                       reason_of[id(p)])
    )

    thin = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'),
    )

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Internship Postings'
    def page_column(rows):
        return [('Page check', 60,
                 [_page_note(checks.get(p.url)) for p in rows])]

    add_postings_sheet(ws, postings, thin, extra=page_column(postings))
    add_postings_sheet(
        wb.create_sheet('Borderline'), borderline_postings, thin,
        reasons=[reason_of[id(p)] for p in borderline_postings],
        extra=page_column(borderline_postings)
    )
    add_postings_sheet(
        wb.create_sheet('Removed'), removed, thin, extra=[
            ('Why it was removed', 40,
             [checks[p.url].remove for p in removed]),
            ('What the page says', 90,
             # A leading "=" would be read as a formula
             [clean_cell(checks[p.url].quote).lstrip('=+')
              for p in removed]),
        ])

    add_scan_issues_sheet(wb, scan_issues, thin)

    # Summary sheet
    ws2 = wb.create_sheet('Summary')
    ws2['A1'] = 'Internship Tracker Summary'
    ws2['A1'].font = Font(bold=True, size=14)
    ws2['A3'] = f'Date: {today}'
    ws2['A4'] = (
        f'New Mechanical Engineering Postings Today: {len(postings)} '
        f'(plus {len(borderline)} on the "Borderline" sheet)'
    )
    companies = set(p.company for p in postings)
    ws2['A5'] = f'Companies: {len(companies)}'
    ws2['A6'] = f'Generated: {datetime.now().isoformat()}'
    ws2['A7'] = 'Sorted by: Most recent first'
    ws2['A8'] = (
        f'Websites with scan issues: {len(scan_issues)} '
        f'(see "Scan Issues" sheet)'
    )
    if scan_issues:
        ws2['A8'].font = Font(bold=True, color='B91C1C')
    not_checked = sum(
        1 for p in postings + borderline_postings
        if p.url not in checks or not checks[p.url].checked)
    ws2['A9'] = (
        f'Removed after reading the job page: {len(removed)} '
        f'(see "Removed" sheet). Pages that could not be read: '
        f'{not_checked} (see the "Page check" column)'
    )
    ws2['A10'] = 'By Company:'
    ws2['A10'].font = Font(bold=True)
    ws2['A11'] = 'Company'
    ws2['B11'] = 'Count'
    ws2['A11'].font = Font(bold=True)
    ws2['B11'].font = Font(bold=True)

    counts = {}
    for p in postings:
        counts[p.company] = counts.get(p.company, 0) + 1
    for i, (co, cnt) in enumerate(sorted(counts.items()), 12):
        ws2[f'A{i}'] = co
        ws2[f'B{i}'] = cnt

    ws2.column_dimensions['A'].width = 35
    ws2.column_dimensions['B'].width = 12

    wb.save(filepath)
    logger.info(f"Saved: {filepath}")
    return str(filepath)


def add_scan_issues_sheet(wb, scan_issues, border):
    """Add a sheet listing websites that failed or partly failed."""
    ws = wb.create_sheet('Scan Issues')
    status_order = {'Failed': 0, 'Timed out': 1, 'Partial': 2}
    issues = sorted(
        scan_issues,
        key=lambda i: (status_order.get(i.status, 9), i.company.lower())
    )

    headers = ['S.No', 'Company', 'Website', 'Status', 'What went wrong']
    widths = [8, 25, 60, 12, 90]
    header_fill = PatternFill(
        start_color='B91C1C', end_color='B91C1C', fill_type='solid'
    )
    for col, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, size=12, color='FFFFFF')
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.freeze_panes = 'A2'

    if not issues:
        ws.sheet_properties.tabColor = '16A34A'
        cell = ws.cell(row=2, column=1,
                       value='All websites were scanned without errors.')
        cell.font = Font(bold=True, color='16A34A')
        ws.merge_cells('A2:E2')
        return

    ws.sheet_properties.tabColor = 'B91C1C'
    ws.auto_filter.ref = f'A1:E{len(issues) + 1}'
    status_fills = {
        'Failed': 'FEE2E2', 'Timed out': 'FFEDD5', 'Partial': 'FEF9C3',
    }
    link_font = Font(color='2563EB', underline='single', size=11)
    data_align = Alignment(vertical='top', wrap_text=True)

    for row_num, issue in enumerate(issues, 2):
        values = [row_num - 1, issue.company, issue.website,
                  issue.status, issue.details]
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.alignment = data_align
            cell.border = border
            if col == 3 and str(value).startswith('http'):
                cell.font = link_font
                cell.hyperlink = value
            if col == 4:
                cell.font = Font(bold=True)
                color = status_fills.get(issue.status)
                if color:
                    cell.fill = PatternFill(
                        start_color=color, end_color=color,
                        fill_type='solid'
                    )

    note_row = len(issues) + 3
    ws.cell(row=note_row, column=1, value=(
        'Failed = nothing could be read from the site. '
        'Partial = some pages/searches failed, so some jobs may be missing. '
        'Timed out = the site took too long and was skipped.'
    )).font = Font(italic=True, color='6B7280')
    ws.merge_cells(f'A{note_row}:E{note_row}')


def main():
    logger.info("=" * 50)
    logger.info("INTERNSHIP TRACKER STARTING")
    logger.info(f"Time: {datetime.now().isoformat()}")
    logger.info("=" * 50)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # ===== Load permanent job-history =====
    history = load_history()
    history_size_before = len(history)

    # ===== Scrape all sites =====
    try:
        all_postings, stats, scan_issues = asyncio.run(
            run_all_scrapers()
        )
    except Exception as e:
        logger.error(f"Scraping crashed: {e}")
        logger.error(traceback.format_exc())
        all_postings, stats = [], {}
        scan_issues = [ScanIssue(
            'ALL WEBSITES', 'N/A', 'Failed',
            f"The scraping run crashed before finishing: {e}"
        )]

    log_company_stats(stats)

    # ===== Filter & dedupe within today's run =====
    filtered = final_filter(all_postings)
    unique = deduplicate_within_run(filtered)

    # ===== Keep mechanical roles up to senior level =====
    mechanical, borderline = split_by_role(unique)
    reported = mechanical + [p for p, _ in borderline]

    # ===== Compare URLs against permanent history =====
    new_urls = {p.url for p in filter_new_postings(reported, history)}
    new_jobs = [p for p in mechanical if p.url in new_urls]
    new_borderline = [(p, why) for p, why in borderline
                      if p.url in new_urls]

    # ===== Open every new job link and read the posting =====
    checks = check_postings(new_jobs + [p for p, _ in new_borderline])
    new_jobs, new_borderline, removed = split_by_page(
        new_jobs, new_borderline, checks)

    # ===== Update history with the URLs in the report =====
    # Jobs the role filter left out are NOT marked as seen, so they
    # still show up as new if the filter is loosened later.
    history = add_to_history(reported, history)
    save_history(history)

    logger.info(
        f"History grew from {history_size_before} "
        f"to {len(history)} URLs"
    )

    # ===== Email handling =====
    if not new_jobs and not new_borderline and not removed:
        logger.info("No NEW URLs since last run.")
        filepath = None
        try:
            filepath = create_excel([], scan_issues)
        except Exception as e:
            logger.error(f"Excel error: {e}")
        try:
            send_no_results_email(
                RECIPIENT_EMAIL,
                filepath=filepath,
                failed_sites=len(scan_issues),
            )
        except Exception as e:
            logger.error(f"Email error: {e}")
        return

    try:
        filepath = create_excel(new_jobs, scan_issues, new_borderline,
                                removed, checks)
    except Exception as e:
        logger.error(f"Failed to create Excel: {e}")
        return

    companies = set(p.company for p in new_jobs)
    try:
        send_email(
            filepath=filepath,
            recipient=RECIPIENT_EMAIL,
            total_jobs=len(new_jobs),
            total_companies=len(companies),
            failed_sites=len(scan_issues),
            borderline_jobs=len(new_borderline),
            removed_jobs=len(removed),
            unchecked_jobs=sum(
                1 for p in new_jobs + [p for p, _ in new_borderline]
                if not checks[p.url].checked),
        )
        logger.info(
            f"Report sent with {len(new_jobs)} NEW URLs "
            f"and {len(new_borderline)} borderline!"
        )
    except Exception as e:
        logger.error(f"Email failed: {e}")
        logger.error(traceback.format_exc())

    logger.info("DONE")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        logger.error(f"FATAL: {e}")
        logger.error(traceback.format_exc())
        sys.exit(0)
