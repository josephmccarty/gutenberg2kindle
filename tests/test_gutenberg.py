import pytest

from gutenberg2kindle.gutenberg import (
    InvalidGutenbergInput,
    fallback_epub_url,
    landing_page_url,
    parse_book_id,
    primary_epub_url,
)


@pytest.mark.parametrize(
    "inp",
    [
        "1342",
        " 1342 ",
        "https://www.gutenberg.org/ebooks/1342",
        "http://gutenberg.org/ebooks/1342",
        "https://www.gutenberg.org/ebooks/1342.epub3.images",
        "https://www.gutenberg.org/cache/epub/1342/pg1342-images-3.epub",
        "https://www.gutenberg.org/files/1342/1342-h/1342-h.htm",
    ],
)
def test_parse_book_id_accepts(inp):
    assert parse_book_id(inp) == 1342


@pytest.mark.parametrize(
    "inp",
    [
        "",
        "   ",
        "abc",
        "https://example.com/foo",
        "ftp://www.gutenberg.org/ebooks/1342",
        "https://www.gutenberg.org/about/",
        "https://www.gutenberg.org/",
    ],
)
def test_parse_book_id_rejects(inp):
    with pytest.raises(InvalidGutenbergInput):
        parse_book_id(inp)


def test_primary_url():
    assert (
        primary_epub_url(1342)
        == "https://www.gutenberg.org/cache/epub/1342/pg1342-images-3.epub"
    )


def test_fallback_url():
    assert (
        fallback_epub_url(1342)
        == "https://www.gutenberg.org/ebooks/1342.epub3.images"
    )


def test_landing_url():
    assert landing_page_url(1342) == "https://www.gutenberg.org/ebooks/1342"
