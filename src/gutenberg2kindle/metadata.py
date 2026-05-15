"""Parse title and author from a Project Gutenberg landing page or EPUB."""
from __future__ import annotations

import io
import logging
import re
import zipfile
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

log = logging.getLogger(__name__)


@dataclass
class BookMetadata:
    title: str | None
    author: str | None


class _MetaCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metas: dict[str, str] = {}
        self.h1_text: str | None = None
        self._in_h1 = False
        self._h1_buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs_d = dict(attrs)
        if tag == "meta":
            name = (attrs_d.get("name") or attrs_d.get("property") or "").lower()
            content = attrs_d.get("content")
            if name and content and name not in self.metas:
                self.metas[name] = content
        elif tag == "h1" and self.h1_text is None and not self._in_h1:
            self._in_h1 = True
            self._h1_buf = []

    def handle_endtag(self, tag):
        if tag == "h1" and self._in_h1:
            self._in_h1 = False
            text = "".join(self._h1_buf).strip()
            self.h1_text = text or None

    def handle_data(self, data):
        if self._in_h1:
            self._h1_buf.append(data)


_MARCREL_AUT = re.compile(
    r"<a[^>]*\brel\s*=\s*[\"']?marcrel:aut[\"']?[^>]*>([^<]+)</a>",
    re.IGNORECASE,
)


def parse_metadata(html: str) -> BookMetadata:
    parser = _MetaCollector()
    parser.feed(html)
    title = parser.metas.get("title") or parser.metas.get("og:title")
    author = parser.metas.get("author")
    if not title and parser.h1_text:
        title = parser.h1_text
    if not author:
        m = _MARCREL_AUT.search(html)
        if m:
            author = unescape(m.group(1))
    if title:
        title = title.strip() or None
    if author:
        author = author.strip() or None
    return BookMetadata(title=title, author=author)


# EPUB metadata: read Dublin Core title/creator straight out of the OPF file
# inside the EPUB zip. Saves a separate HTTP request to gutenberg.org.

_DC_NS = "{http://purl.org/dc/elements/1.1/}"
_OPF_NS = "{http://www.idpf.org/2007/opf}"
_CONTAINER_NS = "{urn:oasis:names:tc:opendoc:xmlns:container}"


def parse_epub_metadata(epub_bytes: bytes) -> BookMetadata:
    """Read title and author from an EPUB's content.opf. Never raises."""
    try:
        with zipfile.ZipFile(io.BytesIO(epub_bytes)) as zf:
            try:
                with zf.open("META-INF/container.xml") as f:
                    container = ET.parse(f).getroot()
            except KeyError:
                log.debug("EPUB has no META-INF/container.xml")
                return BookMetadata(title=None, author=None)
            rootfile = container.find(
                f"{_CONTAINER_NS}rootfiles/{_CONTAINER_NS}rootfile"
            )
            opf_path = rootfile.get("full-path") if rootfile is not None else None
            if not opf_path:
                return BookMetadata(title=None, author=None)
            try:
                with zf.open(opf_path) as f:
                    opf = ET.parse(f).getroot()
            except KeyError:
                log.debug("EPUB OPF file %s not present in zip", opf_path)
                return BookMetadata(title=None, author=None)
    except (zipfile.BadZipFile, ET.ParseError) as e:
        log.debug("Could not parse EPUB metadata: %s", e)
        return BookMetadata(title=None, author=None)

    metadata = opf.find(f"{_OPF_NS}metadata")
    if metadata is None:
        metadata = opf.find("metadata")
    if metadata is None:
        return BookMetadata(title=None, author=None)

    title_el = metadata.find(f"{_DC_NS}title")
    creator_el = metadata.find(f"{_DC_NS}creator")
    title = (title_el.text or "").strip() if title_el is not None else ""
    author = (creator_el.text or "").strip() if creator_el is not None else ""
    return BookMetadata(title=title or None, author=author or None)
