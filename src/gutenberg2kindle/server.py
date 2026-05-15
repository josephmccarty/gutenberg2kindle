"""Local HTTP listener invoked by the bookmarklet."""
from __future__ import annotations

import html
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gutenberg2kindle import config as config_mod
from gutenberg2kindle import download, filename, gutenberg, mailer, metadata
from gutenberg2kindle.bookmarklet import bookmarklet_code
from gutenberg2kindle.config import Config

log = logging.getLogger(__name__)

ALLOWED_ORIGINS = {"https://www.gutenberg.org", "https://gutenberg.org"}


def install_page_html(port: int) -> str:
    """A small page with a draggable bookmarklet link.

    Chrome (and most browsers) refuse to accept a typed/pasted `javascript:` URL
    in the Add Bookmark dialog, but they will accept a drag-and-drop of an
    `<a href="javascript:...">` element onto the bookmarks bar.
    """
    href = html.escape(bookmarklet_code(port), quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Install gutenberg2kindle bookmarklet</title>
<style>
  body {{ font: 16px/1.5 -apple-system, system-ui, sans-serif;
          max-width: 640px; margin: 3rem auto; padding: 0 1rem; color: #222; }}
  h1 {{ font-size: 1.4rem; }}
  .bookmarklet {{
    display: inline-block; padding: 0.6rem 1rem;
    background: #1f6feb; color: #fff; text-decoration: none;
    border-radius: 6px; font-weight: 600;
  }}
  .bookmarklet:hover {{ background: #1858c2; }}
  code {{ background: #f3f3f3; padding: 0.1rem 0.3rem; border-radius: 3px; }}
  ol li {{ margin-bottom: 0.5rem; }}
</style>
</head>
<body>
<h1>Install the gutenberg2kindle bookmarklet</h1>
<p>Drag the button below onto your bookmarks bar:</p>
<p><a class="bookmarklet" href="{href}">Send to Kindle</a></p>
<ol>
  <li>Make sure your bookmarks bar is visible
      (View → Show Bookmarks Bar, or <code>⇧⌘B</code>).</li>
  <li>Click and drag the blue <strong>Send to Kindle</strong> button above
      onto the bookmarks bar.</li>
  <li>Open any Project Gutenberg book page
      (e.g. <a href="https://www.gutenberg.org/ebooks/1342" target="_blank"
              rel="noreferrer">Pride and Prejudice</a>).</li>
  <li>Click the bookmark. A toast will tell you the book is on its way.</li>
</ol>
<p>The local server must stay running
   (<code>gutenberg2kindle serve</code>) for the bookmarklet to work.</p>
<p><strong>Browser support:</strong> Chrome, Edge, Brave, and Arc work out of
   the box. Safari and Firefox block this kind of fetch as mixed content —
   use a Chromium-based browser for the bookmarklet.</p>
</body>
</html>
"""


class _Handler(BaseHTTPRequestHandler):
    server_version = "gutenberg2kindle/0.1"

    def _origin_headers(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self) -> None:  # noqa: N802 (http.server convention)
        self.send_response(204)
        self._origin_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path not in ("/", "/install"):
            self._reply(404, {"status": "error", "message": "Not found"})
            return
        body = install_page_html(self.server.server_address[1]).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/send":
            self._reply(404, {"status": "error", "message": "Not found"})
            return
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
            url = body["url"]
        except (json.JSONDecodeError, KeyError, TypeError):
            self._reply(400, {
                "status": "error",
                "message": 'Expected JSON body {"url": "..."}',
            })
            return

        # Validate quickly (URL parsing + config load) before queuing.
        try:
            book_id = gutenberg.parse_book_id(url)
        except gutenberg.InvalidGutenbergInput as e:
            self._reply(400, {"status": "error", "message": str(e)})
            return
        try:
            cfg = config_mod.load()
        except FileNotFoundError as e:
            self._reply(500, {"status": "error", "message": str(e)})
            return

        # Slow work (EPUB download + SMTP upload) runs in the background so the
        # bookmarklet's fetch returns instantly. Progress and errors are logged
        # to the terminal; the user keeps an eye on `serve` for confirmation.
        threading.Thread(
            target=_run_send,
            args=(book_id, cfg),
            daemon=True,
            name=f"send-pg{book_id}",
        ).start()

        log.info("Queued book %d for delivery", book_id)
        self._reply(202, {"status": "queued", "book_id": book_id})

    def _reply(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._origin_headers()
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args) -> None:
        log.info("%s - %s", self.address_string(), fmt % args)


def _run_send(book_id: int, cfg: Config) -> None:
    """Background worker: download EPUB, parse metadata, send email."""
    try:
        epub_bytes = download.download_epub(book_id)
        meta = metadata.parse_epub_metadata(epub_bytes)
        log.info(
            "Book %d: %s by %s",
            book_id,
            meta.title or "(unknown title)",
            meta.author or "(unknown author)",
        )
        fname = filename.epub_filename(meta.title, meta.author, book_id)
        mailer.send_with_attachment(
            cfg,
            to=cfg.kindle_email,
            subject="",
            body="",
            attachment_bytes=epub_bytes,
            attachment_filename=fname,
        )
        log.info("Delivered %s to %s", fname, cfg.kindle_email)
    except download.FileTooLarge as e:
        log.error("Book %d too large: %s", book_id, e)
    except download.DownloadError as e:
        log.error("Book %d download failed: %s", book_id, e)
    except mailer.MailerError as e:
        log.error("Book %d email failed: %s", book_id, e)
    except Exception:
        log.exception("Book %d unexpected failure", book_id)


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError(
            "Refusing to bind to non-loopback host; this server has no authentication."
        )
    httpd = ThreadingHTTPServer((host, port), _Handler)
    print(f"Listening on http://{host}:{port}")
    print()
    print("To install the bookmarklet, open this URL in Chrome/Edge/Brave/Arc")
    print("and drag the blue button onto your bookmarks bar:")
    print()
    print(f"    http://{host}:{port}/")
    print()
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        httpd.shutdown()
