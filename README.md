# gutenberg2kindle

Send any Project Gutenberg book to your Kindle in a single step — from the
command line, or by clicking a bookmarklet while you're on the book's page.

The tool downloads the correct **EPUB3** file from Project Gutenberg (Amazon
dropped MOBI support in November 2023, so the file labeled "Kindle" on PG is no
longer accepted), renames it to `Title - Author.epub`, and emails it to your
Kindle's personal-documents address via SMTP. The book shows up in your Kindle
library within a few minutes.

---

## Install

Requires Python 3.10 or newer.

### Recommended: `pipx` (isolated install, works everywhere)

[`pipx`](https://pipx.pypa.io/) installs each CLI tool into its own virtualenv
and links the executable onto your `PATH` — no system-Python pollution, no
PEP 668 "externally-managed-environment" errors:

```bash
# One-time pipx setup if you don't have it yet
brew install pipx          # macOS
# or: python3 -m pip install --user pipx
pipx ensurepath

# Install gutenberg2kindle
pipx install git+https://github.com/josephmccarty/gutenberg2kindle.git
```

That puts the `gutenberg2kindle` command on your `PATH`. Upgrade later with:

```bash
pipx upgrade gutenberg2kindle
```

### Alternative: `uv tool` (newer, faster)

If you use [`uv`](https://docs.astral.sh/uv/):

```bash
uv tool install git+https://github.com/josephmccarty/gutenberg2kindle.git
```

### For development (editable install + tests)

```bash
git clone https://github.com/josephmccarty/gutenberg2kindle.git
cd gutenberg2kindle
make install        # python3 -m pip install -e ".[dev]"
make test
```

---

## One-time Amazon setup

1. **Find your Kindle email.**
   Sign in to Amazon → *Account & Lists* → *Manage Your Content and Devices* →
   *Devices* → pick your Scribe. The address looks like
   `yourname_xxxx@kindle.com`.

2. **Approve your sender address.**
   On the same page, open *Preferences* → *Personal Document Settings* →
   *Approved Personal Document E-mail List* → *Add a new approved e-mail
   address*. Add the email address you'll send *from* (e.g. your Gmail). Amazon
   will silently drop anything from an unapproved sender.

3. **Generate a Gmail app password** (if you use Gmail with 2FA, which you
   should). Visit <https://myaccount.google.com/apppasswords>, create one named
   "gutenberg2kindle", and copy the 16-character string. **Do not use your
   regular Google password** — Google will reject it.

---

## Configure

Run the interactive setup once:

```bash
gutenberg2kindle config
```

You'll be prompted for:

| Field           | Example                          |
| --------------- | -------------------------------- |
| `kindle_email`  | `yourname_xxxx@kindle.com`       |
| `sender_email`  | `you@gmail.com` (approved above) |
| `smtp_host`     | `smtp.gmail.com`                 |
| `smtp_port`     | `587`                            |
| `smtp_user`     | `you@gmail.com`                  |
| `smtp_password` | the Gmail app password           |

The file is written to `~/.config/gutenberg2kindle/config.toml`
(or the platform equivalent on macOS / Windows) with mode `0600`.

Verify SMTP works before sending a book:

```bash
gutenberg2kindle test
```

---

## CLI usage

```bash
# Bare ID
gutenberg2kindle send 1342

# Landing-page URL
gutenberg2kindle send https://www.gutenberg.org/ebooks/1342

# Direct EPUB URL (also accepted)
gutenberg2kindle send https://www.gutenberg.org/cache/epub/1342/pg1342-images-3.epub

# Verify the resolved file before sending
gutenberg2kindle send 1342 --dry-run

# Keep a local copy alongside sending
gutenberg2kindle send 1342 --keep

# More verbose logs
gutenberg2kindle --verbose send 1342
```

---

## Bookmarklet (one-click from your browser)

> **Use Chrome, Edge, Brave, or Arc.** Safari and Firefox block this kind of
> fetch as mixed content; Chromium-based browsers treat `http://localhost` as
> trustworthy and let it through. The CLI works in any terminal regardless.

1. **Start the local listener in a terminal you can leave running:**

   ```bash
   gutenberg2kindle serve
   ```

   You'll see:

   ```
   Listening on http://127.0.0.1:8765

   To install the bookmarklet, open this URL in Chrome/Edge/Brave/Arc
   and drag the blue button onto your bookmarks bar:

       http://127.0.0.1:8765/
   ```

2. **Open `http://localhost:8765/` in Chrome** (or Edge / Brave / Arc).
   You'll see a page with a blue **Send to Kindle** button.

3. **Make sure the bookmarks bar is visible** (`⇧⌘B` in Chrome).

4. **Drag the blue button onto the bookmarks bar.** That's the install step —
   Chrome's *Add Bookmark* dialog refuses to accept `javascript:` URLs by
   typing or paste, but drag-and-drop from a real `<a>` element works.

5. **Click the bookmark from any Gutenberg book page.** A toast appears
   instantly confirming the book has been queued — the bookmarklet does not
   wait for the upload to finish. The actual EPUB download and SMTP send run
   in a background thread, and progress / errors are logged to the terminal
   running `gutenberg2kindle serve`. Watch that window for the final
   "Delivered ... to ..." confirmation (usually within a minute or two).

The server only binds to `127.0.0.1` and only accepts CORS preflights from
`https://www.gutenberg.org` and `https://gutenberg.org`.

---

## Troubleshooting

**Amazon doesn't deliver the book.**
The most common cause is that the sender address isn't on Amazon's *Approved
Personal Document E-mail List*. Re-check it; the match must be exact.

**SMTP authentication failed.**
For Gmail, you must use a 16-character **app password**, not your regular
password. Generate one at <https://myaccount.google.com/apppasswords>. If 2FA
isn't enabled on your Google account, you'll need to enable it first.

**"EPUB is XX.X MB, exceeds Amazon's 50 MB attachment limit".**
A handful of huge Gutenberg files (giant scanned collections) bust the cap.
There's no workaround inside the email pipeline; use Amazon's web Send-to-Kindle
uploader for those.

**The send takes a long time, or used to time out at 30s.**
Project Gutenberg's `*-images-3.epub` files are often surprisingly large
(*Pride and Prejudice* with its original 1894 engravings is **24.8 MB**, and
base64-encoded email inflates that another ~33%). Uploading 30+ MB through
Gmail's SMTP server can easily take a minute on residential upstream.

Two things mitigate this:
* The CLI's SMTP timeout is **120 seconds** and the EPUB download timeout is
  **60 seconds** — plenty of headroom for typical home connections.
* The `serve` flow runs the slow work (EPUB download + SMTP upload) in a
  background thread, so the bookmarklet click returns in ~10 ms regardless of
  how long the actual send takes. Watch the terminal for "Delivered ..."
  confirmation.

If you want to time a send yourself, use `gutenberg2kindle --verbose send <id>`
to see per-step durations.

**The bookmarklet shows "Could not reach local server".**
First check `gutenberg2kindle serve` is running on `127.0.0.1:8765`. If it is,
the most common cause is that you're clicking the bookmarklet in **Safari** or
**Firefox**, which block HTTP requests from HTTPS pages even when the target is
`localhost`. Open the same Gutenberg page in **Chrome, Edge, or another
Chromium browser** and click the bookmarklet there.

**Title or author missing from the filename.**
The tool falls back to `pg<ID>.epub` if it can't parse the landing page.
Re-run with `--verbose` to see what happened.

---

## Development

```bash
make test           # pytest
make lint           # ruff check
```

Tests do not hit the network — HTTP and SMTP are both mocked.

---

## What this tool doesn't do

* DRM removal of any kind.
* Scraping anything outside `gutenberg.org`.
* Modifying or "improving" the EPUB content. Amazon converts EPUB → KFX on
  their end; let them.
* GUI app, browser extension, or anything beyond the bookmarklet.

---

## License

MIT.
