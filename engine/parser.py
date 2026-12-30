"""HTML helpers for xpath and regular expressions."""
import re

import lxml.html


def xpath(content, expression):
    if content is None:
        return []
    try:
        document = lxml.html.fromstring(content)
        return document.xpath(expression)
    except Exception:
        return []


def regex(content, pattern, flags=re.S):
    if content is None:
        return []
    if isinstance(content, bytes):
        content = content.decode("utf-8", errors="replace")
    try:
        return re.findall(pattern, content, flags=flags)
    except re.error:
        return []
