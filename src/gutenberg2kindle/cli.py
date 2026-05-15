"""Click-based command line interface."""
from __future__ import annotations

import getpass
import logging
import sys
from pathlib import Path

import click

from gutenberg2kindle import config as config_mod
from gutenberg2kindle import download, filename, gutenberg, mailer, metadata

log = logging.getLogger("gutenberg2kindle")


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def _die(msg: str, code: int = 1) -> None:
    click.echo(f"Error: {msg}", err=True)
    sys.exit(code)


@click.group()
@click.option("--verbose", is_flag=True, help="Enable debug logging.")
@click.version_option()
def main(verbose: bool) -> None:
    """Send Project Gutenberg books to your Kindle."""
    _configure_logging(verbose)


@main.command()
@click.argument("book")
@click.option("--dry-run", is_flag=True, help="Download and rename only; skip the email.")
@click.option("--keep", is_flag=True, help="Keep a copy of the EPUB in the current directory.")
def send(book: str, dry_run: bool, keep: bool) -> None:
    """Download a Gutenberg EPUB and email it to your Kindle.

    BOOK may be a numeric ID, a landing page URL, or a direct EPUB URL.
    """
    try:
        cfg = config_mod.load()
    except FileNotFoundError as e:
        _die(str(e))
    try:
        book_id = gutenberg.parse_book_id(book)
    except gutenberg.InvalidGutenbergInput as e:
        _die(str(e), code=2)

    log.info("Resolving book %d", book_id)
    try:
        epub_bytes = download.download_epub(book_id)
    except download.FileTooLarge as e:
        _die(str(e), code=4)
    except download.DownloadError as e:
        _die(str(e), code=3)

    meta = metadata.parse_epub_metadata(epub_bytes)
    log.info(
        "Title: %s | Author: %s",
        meta.title or "(unknown)",
        meta.author or "(unknown)",
    )

    fname = filename.epub_filename(meta.title, meta.author, book_id)

    if keep:
        out = Path.cwd() / fname
        out.write_bytes(epub_bytes)
        click.echo(f"Saved EPUB to {out}")

    if dry_run:
        click.echo(
            f"[dry-run] Would email {fname} ({len(epub_bytes)/1024:.0f} KB) "
            f"to {cfg.kindle_email}"
        )
        return

    try:
        mailer.send_with_attachment(
            cfg,
            to=cfg.kindle_email,
            subject="",
            body="",
            attachment_bytes=epub_bytes,
            attachment_filename=fname,
        )
    except mailer.MailerError as e:
        _die(str(e), code=5)
    click.echo(f"Sent {fname} to {cfg.kindle_email}")


@main.command(name="config")
def config_cmd() -> None:
    """Interactive setup. Writes ~/.config/gutenberg2kindle/config.toml (mode 0600)."""
    try:
        cfg = config_mod.load()
    except FileNotFoundError:
        cfg = config_mod.Config()

    cfg.kindle_email = click.prompt(
        "Kindle email (e.g. yourname_xxxx@kindle.com)",
        default=cfg.kindle_email or None,
    )
    cfg.sender_email = click.prompt(
        "Sender email (must be on Amazon's approved list)",
        default=cfg.sender_email or None,
    )
    cfg.smtp_host = click.prompt("SMTP host", default=cfg.smtp_host or "smtp.gmail.com")
    cfg.smtp_port = click.prompt("SMTP port", default=cfg.smtp_port or 587, type=int)
    cfg.smtp_user = click.prompt(
        "SMTP user",
        default=cfg.smtp_user or cfg.sender_email or None,
    )
    pw = getpass.getpass("SMTP password (app password for Gmail; input hidden): ").strip()
    if pw:
        cfg.smtp_password = pw
    elif not cfg.smtp_password:
        _die("SMTP password cannot be empty.")

    path = config_mod.save(cfg)
    click.echo(f"Saved config to {path}")


@main.command()
def test() -> None:
    """Send a tiny test email (no attachment) to verify SMTP works."""
    try:
        cfg = config_mod.load()
    except FileNotFoundError as e:
        _die(str(e))
    try:
        mailer.send_with_attachment(
            cfg,
            to=cfg.kindle_email,
            subject="gutenberg2kindle test",
            body="This is a test message from gutenberg2kindle. SMTP is working.",
            attachment_bytes=None,
            attachment_filename=None,
        )
    except mailer.MailerError as e:
        _die(str(e), code=5)
    click.echo(f"Test email sent to {cfg.kindle_email}")


@main.command()
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=8765, type=int, show_default=True)
def serve(host: str, port: int) -> None:
    """Run the local HTTP listener for the bookmarklet."""
    from gutenberg2kindle.server import run_server

    try:
        run_server(host, port)
    except ValueError as e:
        _die(str(e), code=2)


if __name__ == "__main__":
    main()
