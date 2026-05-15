"""Cross-platform filename sanitization."""
from __future__ import annotations

import re
import unicodedata

_ILLEGAL = re.compile(r'[\x00-\x1f<>:"/\\|?*]')
_WHITESPACE = re.compile(r"\s+")
_WIN_RESERVED = (
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)


def sanitize(name: str, max_length: int = 120) -> str:
    name = unicodedata.normalize("NFC", name or "")
    name = _ILLEGAL.sub("", name)
    name = _WHITESPACE.sub(" ", name).strip().rstrip(". ")
    if not name:
        return "untitled"
    stem = name.split(".")[0].upper()
    if stem in _WIN_RESERVED:
        name = "_" + name
    if len(name) > max_length:
        name = name[:max_length].rstrip(". ")
    return name or "untitled"


def epub_filename(title: str | None, author: str | None, book_id: int | str) -> str:
    if title and author:
        base = f"{title} - {author}"
    elif title:
        base = title
    else:
        base = f"pg{book_id}"
    return f"{sanitize(base)}.epub"
