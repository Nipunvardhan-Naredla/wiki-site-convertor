"""
slugify.py - Turn a page title into a safe filename slug.
"""

import re
import unicodedata


def slugify(title):
    """Turn a page title into a safe filename slug."""
    title = unicodedata.normalize('NFKD', title)
    title = ''.join(c for c in title if not unicodedata.combining(c))
    title = title.lower()
    title = re.sub(r'[^a-z0-9]+', '-', title)
    title = title.strip('-')
    return title or 'page'