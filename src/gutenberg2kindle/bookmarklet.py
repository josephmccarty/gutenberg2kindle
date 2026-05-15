"""Generate the one-line bookmarklet JavaScript."""
from __future__ import annotations


def bookmarklet_code(port: int = 8765) -> str:
    return (
        "javascript:(function(){"
        "var u=location.href;"
        "if(!/gutenberg\\.org\\/(ebooks|cache\\/epub|files)/.test(u)){"
        "alert('Not a Project Gutenberg book page.');return;}"
        f"fetch('http://localhost:{port}/send',"
        "{method:'POST',headers:{'Content-Type':'application/json'},"
        "body:JSON.stringify({url:u})})"
        ".then(function(r){return r.json();})"
        ".then(function(d){"
        "alert(d.status==='queued'"
        "?('Queued book #'+d.book_id+'. "
        "Check the gutenberg2kindle terminal for confirmation.')"
        ":('Error: '+d.message));})"
        ".catch(function(){"
        "alert('Could not reach local server. Is `gutenberg2kindle serve` running?');"
        "});"
        "})();"
    )
