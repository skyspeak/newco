"""Embed JSON in a static page without letting it become markup.

A `<script>` body is HTML until the closing tag. json.dumps does not escape
`<`, so a name containing `</script>` would end the script. The same page
also refuses javascript: links and pins its own script and stylesheet with
hashes, so a later edit cannot add a second script by accident.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re

_CSP = (
    "default-src 'none'; "
    "base-uri 'none'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'none'; "
    "connect-src 'none'; "
    "img-src 'self' data:; "
    "script-src '__SCRIPT_HASH__'; "
    "style-src 'unsafe-inline'; "
    "style-src-elem '__STYLE_HASH__'; "
    "style-src-attr 'unsafe-inline'"
)


def script_json(obj) -> str:
    """JSON that is safe to place inside a <script> element."""
    raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=True)
    return raw.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def _hash(content: str) -> str:
    digest = hashlib.sha256(content.encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def apply_csp(html: str) -> str:
    """Fill the CSP hash placeholders from the single style and script blocks."""
    if html.count("<style>") != 1 or html.count("<script>") != 1:
        raise SystemExit("page must have exactly one style block and one script block")
    style = re.search(r"<style>(.*)</style>", html, re.S)
    script = re.search(r"<script>(.*)</script>", html, re.S)
    if not style or not script:
        raise SystemExit("page is missing a style or script block")
    body = script.group(1)
    if "</script" in body.lower() or "</style" in style.group(1).lower():
        raise SystemExit("a style or script block contains a closing tag")
    if "__SCRIPT_HASH__" in body or "__STYLE_HASH__" in body:
        raise SystemExit("CSP placeholder landed inside a hashed block")
    html = html.replace("__STYLE_HASH__", _hash(style.group(1)), 1)
    html = html.replace("__SCRIPT_HASH__", _hash(body), 1)
    if "__STYLE_HASH__" in html or "__SCRIPT_HASH__" in html:
        raise SystemExit("CSP hash placeholder left in the page")
    return html


def finish_page(template: str, payload) -> str:
    if template.count("/*__DATA__*/") != 1:
        raise SystemExit("template must contain /*__DATA__*/ exactly once")
    data = script_json(payload)
    if "/*__DATA__*/" in data:
        raise SystemExit("payload contains the template marker")
    html = template.replace("/*__DATA__*/", data, 1)
    if 'http-equiv="Content-Security-Policy"' not in html:
        raise SystemExit("template is missing a Content-Security-Policy meta tag")
    return apply_csp(html)


CSP_META = f'<meta http-equiv="Content-Security-Policy" content="{_CSP}">\n'
