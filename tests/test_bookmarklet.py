from gutenberg2kindle.bookmarklet import bookmarklet_code


def test_starts_with_javascript_scheme():
    code = bookmarklet_code(8765)
    assert code.startswith("javascript:")


def test_includes_port_in_fetch_url():
    code = bookmarklet_code(9999)
    assert "http://localhost:9999/send" in code


def test_includes_gutenberg_url_guard():
    code = bookmarklet_code()
    assert "gutenberg" in code.lower()


def test_single_line():
    code = bookmarklet_code()
    assert "\n" not in code
