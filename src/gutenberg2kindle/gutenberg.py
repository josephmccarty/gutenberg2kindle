"""Project Gutenberg URL/ID parsing and canonical EPUB URL construction."""
from __future__ import annotations

import re
from urllib.parse import urlparse

_ID_PATTERN = re.compile(r"^\d+$")
_PG_HOSTS = {"www.gutenberg.org", "gutenberg.org"}
_PATH_PATTERNS = (
    re.compile(r"^/ebooks/(\d+)"),
    re.compile(r"^/cache/epub/(\d+)/"),
    re.compile(r"^/files/(\d+)/"),
)


class InvalidGutenbergInput(ValueError):
    """Raised when the input cannot be resolved to a Gutenberg book ID."""


def parse_book_id(value: str) -> int:
    """Accept a bare ID, landing page URL, or direct EPUB URL; return the book ID."""
    value = (value or "").strip()
    if not value:
        raise InvalidGutenbergInput("Empty input")
    if _ID_PATTERN.match(value):
        return int(value)
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or parsed.netloc not in _PG_HOSTS:
        raise InvalidGutenbergInput(f"Not a Project Gutenberg URL: {value!r}")
    for pat in _PATH_PATTERNS:
        m = pat.match(parsed.path)
        if m:
            return int(m.group(1))
    raise InvalidGutenbergInput(f"Could not extract book ID from {value!r}")


def primary_epub_url(book_id: int) -> str:
    """The canonical EPUB3 URL Amazon's Send-to-Kindle accepts."""
    return f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}-images-3.epub"


def fallback_epub_url(book_id: int) -> str:
    """Redirect endpoint, used if the primary 404s."""
    return f"https://www.gutenberg.org/ebooks/{book_id}.epub3.images"


def landing_page_url(book_id: int) -> str:
    return f"https://www.gutenberg.org/ebooks/{book_id}"
