from gutenberg2kindle.server import install_page_html


def test_install_page_contains_draggable_link():
    page = install_page_html(8765)
    assert "<a class=\"bookmarklet\"" in page
    # href value is HTML-escaped, so look for the escaped scheme
    assert 'href="javascript:' in page
    assert "localhost:8765" in page


def test_install_page_uses_provided_port():
    page = install_page_html(9001)
    assert "localhost:9001" in page


def test_install_page_html_escapes_bookmarklet():
    # The bookmarklet contains characters like ' and & that must be escaped
    page = install_page_html(8765)
    # The literal Content-Type header in the bookmarklet has '/' which is fine,
    # but the bookmarklet uses single quotes which become &#x27; inside href=""
    assert "&#x27;" in page or "&apos;" in page
