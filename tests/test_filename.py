from gutenberg2kindle.filename import epub_filename, sanitize


def test_strips_illegal_characters():
    assert sanitize('Foo/Bar:Baz?<>"|*\\') == "FooBarBaz"


def test_collapses_whitespace():
    assert sanitize("  Foo  \t bar  ") == "Foo bar"


def test_truncates_to_max_length():
    out = sanitize("A" * 200, max_length=50)
    assert len(out) <= 50


def test_empty_becomes_untitled():
    assert sanitize("   ") == "untitled"
    assert sanitize("") == "untitled"


def test_windows_reserved_name_prefixed():
    assert sanitize("CON") == "_CON"
    assert sanitize("com1") == "_com1"


def test_trailing_dots_stripped():
    assert sanitize("title...") == "title"


def test_epub_filename_with_both():
    assert (
        epub_filename("Pride and Prejudice", "Jane Austen", 1342)
        == "Pride and Prejudice - Jane Austen.epub"
    )


def test_epub_filename_title_only():
    assert epub_filename("Title", None, 7) == "Title.epub"


def test_epub_filename_no_metadata():
    assert epub_filename(None, None, 42) == "pg42.epub"


def test_epub_filename_sanitizes_slashes():
    assert (
        epub_filename("A/B", "X/Y", 1)
        == "AB - XY.epub"
    )
