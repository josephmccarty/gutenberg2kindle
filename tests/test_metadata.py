import io
import zipfile
from pathlib import Path

from gutenberg2kindle.metadata import parse_epub_metadata, parse_metadata

FIXTURE = Path(__file__).parent / "fixtures" / "pg1342.html"


def _make_epub(title: str | None, creator: str | None) -> bytes:
    """Build a minimal valid EPUB in memory with the given title/creator."""
    title_el = f"<dc:title>{title}</dc:title>" if title is not None else ""
    creator_el = (
        f"<dc:creator>{creator}</dc:creator>" if creator is not None else ""
    )
    opf = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f"{title_el}{creator_el}"
        '<dc:identifier id="id">test</dc:identifier>'
        '<dc:language>en</dc:language>'
        '</metadata>'
        '<manifest/><spine/>'
        '</package>'
    )
    container = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<container version="1.0" '
        'xmlns="urn:oasis:names:tc:opendoc:xmlns:container">'
        '<rootfiles>'
        '<rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles>'
        '</container>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", "application/epub+zip")
        zf.writestr("META-INF/container.xml", container)
        zf.writestr("content.opf", opf)
    return buf.getvalue()


def test_extracts_from_meta_tags():
    html = FIXTURE.read_text(encoding="utf-8")
    meta = parse_metadata(html)
    assert meta.title == "Pride and Prejudice"
    assert meta.author == "Jane Austen"


def test_h1_fallback_when_meta_missing():
    html = "<html><body><h1>Some Title</h1></body></html>"
    meta = parse_metadata(html)
    assert meta.title == "Some Title"
    assert meta.author is None


def test_marcrel_aut_fallback_for_author():
    html = (
        '<html><body><a rel="marcrel:aut" href="/x">Doe, John</a></body></html>'
    )
    meta = parse_metadata(html)
    assert meta.author == "Doe, John"


def test_html_entities_unescaped_in_author_fallback():
    html = (
        '<html><body><a rel="marcrel:aut" href="/x">Smith &amp; Jones</a></body></html>'
    )
    meta = parse_metadata(html)
    assert meta.author == "Smith & Jones"


def test_empty_html():
    meta = parse_metadata("")
    assert meta.title is None
    assert meta.author is None


# EPUB metadata extraction (the path used by the live send flow)


def test_epub_metadata_happy_path():
    epub = _make_epub("Pride and Prejudice", "Jane Austen")
    meta = parse_epub_metadata(epub)
    assert meta.title == "Pride and Prejudice"
    assert meta.author == "Jane Austen"


def test_epub_metadata_missing_creator():
    epub = _make_epub("Some Title", None)
    meta = parse_epub_metadata(epub)
    assert meta.title == "Some Title"
    assert meta.author is None


def test_epub_metadata_missing_title():
    epub = _make_epub(None, "Doe, Jane")
    meta = parse_epub_metadata(epub)
    assert meta.title is None
    assert meta.author == "Doe, Jane"


def test_epub_metadata_garbage_bytes_returns_empty():
    meta = parse_epub_metadata(b"not a zip")
    assert meta.title is None
    assert meta.author is None


def test_epub_metadata_strips_whitespace():
    epub = _make_epub("  Spaced Title  ", "  Spaced Author  ")
    meta = parse_epub_metadata(epub)
    assert meta.title == "Spaced Title"
    assert meta.author == "Spaced Author"
