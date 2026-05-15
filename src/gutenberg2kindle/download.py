"""HTTP fetching helpers for Project Gutenberg."""
from __future__ import annotations

import logging

import requests

from gutenberg2kindle import gutenberg

log = logging.getLogger(__name__)

USER_AGENT = "gutenberg2kindle/0.1 (+https://github.com/)"
MAX_BYTES = 50 * 1024 * 1024  # Amazon Send-to-Kindle attachment cap
DEFAULT_TIMEOUT = 60  # gutenberg.org's cache server can be sluggish on cold hits


class DownloadError(Exception):
    """Generic network or HTTP failure."""


class FileTooLarge(DownloadError):
    """EPUB exceeds Amazon's attachment size limit."""


def _get(url: str, *, timeout: int = DEFAULT_TIMEOUT) -> requests.Response:
    log.debug("GET %s", url)
    try:
        return requests.get(
            url,
            allow_redirects=True,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
        )
    except requests.RequestException as e:
        raise DownloadError(f"Network error fetching {url}: {e}") from e


def fetch_landing_page(book_id: int) -> str:
    r = _get(gutenberg.landing_page_url(book_id))
    if r.status_code == 404:
        raise DownloadError(f"No book on Project Gutenberg with ID {book_id}")
    if r.status_code != 200:
        raise DownloadError(
            f"Could not fetch landing page for book {book_id}: HTTP {r.status_code}"
        )
    return r.text


def download_epub(book_id: int) -> bytes:
    import time

    primary = gutenberg.primary_epub_url(book_id)
    t0 = time.monotonic()
    r = _get(primary)
    if r.status_code == 404:
        log.info("Primary EPUB URL returned 404, trying fallback")
        r = _get(gutenberg.fallback_epub_url(book_id))
    if r.status_code != 200:
        raise DownloadError(
            f"Could not download EPUB for book {book_id}: HTTP {r.status_code}"
        )
    content = r.content
    size_mb = len(content) / 1024 / 1024
    elapsed = time.monotonic() - t0
    if len(content) > MAX_BYTES:
        raise FileTooLarge(
            f"EPUB is {size_mb:.1f} MB, exceeds Amazon's 50 MB attachment limit"
        )
    log.info("Downloaded EPUB: %.1f MB in %.1fs", size_mb, elapsed)
    return content
