"""
wikiconvert - Convert a MediaWiki XML dump to a static HTML site.

Modules:
    slugify  - Filename slug generation
    wikitext - Wikitext -> HTML conversion
    htmlgen  - Page HTML generation
    parser   - XML dump parsing
"""

from .slugify import slugify
from .wikitext import convert_wikitext
from .htmlgen import (LETTER_ORDER, STYLE_CSS, index_html, letter_index_html,
                      letter_label, letter_nav, page_html, redirect_html)
from .parser import parse_dump

__all__ = ['slugify', 'convert_wikitext', 'page_html', 'index_html',
           'letter_index_html', 'letter_nav', 'letter_label', 'LETTER_ORDER',
           'redirect_html', 'STYLE_CSS', 'parse_dump']
