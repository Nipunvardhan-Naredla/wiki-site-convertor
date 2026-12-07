"""
wikitext.py - Convert MediaWiki wikitext to HTML body content.
"""

import html
import re

from .slugify import slugify


BOLD_RE = re.compile(r"'''(.*?)'''", re.DOTALL)
ITALIC_RE = re.compile(r"''(.*?)''", re.DOTALL)
INTERNAL_LINK_RE = re.compile(r'\[\[([^\[\]|]+)(?:\|([^\[\]]+))?\]\]')
EXTERNAL_LINK_RE = re.compile(r'\[(https?://[^\s\[\]]+)(?:\s+([^\[\]]+))?\]')
TEMPLATE_RE = re.compile(r'\{\{[^{}]*\}\}', re.DOTALL)
REF_RE = re.compile(r'<ref[^>]*>.*?</ref>', re.DOTALL)
REF_SELF_RE = re.compile(r'<ref[^/>]*/>')
HTML_TAG_RE = re.compile(r'<[^>]+>')
FILE_LINK_START_RE = re.compile(r'\[\[(?:File|Image|Category|Media):', re.IGNORECASE)


def strip_templates(text):
    """Remove {{...}} templates, including nested ones."""
    prev = None
    while prev != text:
        prev = text
        text = TEMPLATE_RE.sub('', text)
    return text


def strip_file_links(text):
    """Remove [[File:...]], [[Image:...]], [[Category:...]], [[Media:...]] links,
    including those with nested [[...]] links inside them."""
    result = []
    i = 0
    while i < len(text):
        m = FILE_LINK_START_RE.search(text, i)
        if not m:
            result.append(text[i:])
            break
        result.append(text[i:m.start()])
        # Find matching closing ]] accounting for nested [[ ]]
        depth = 1
        j = m.end()
        while j < len(text) and depth > 0:
            if text.startswith('[[', j):
                depth += 1
                j += 2
            elif text.startswith(']]', j):
                depth -= 1
                j += 2
            else:
                j += 1
        i = j
    return ''.join(result)


def convert_inline(text, page_slug, slug_map):
    """Convert inline wikitext constructs to HTML."""
    text = REF_RE.sub('', text)
    text = REF_SELF_RE.sub('', text)
    text = strip_templates(text)
    text = HTML_TAG_RE.sub('', text)
    text = strip_file_links(text)

    def internal_link(m):
        target = m.group(1).strip()
        display = m.group(2).strip() if m.group(2) else target
        if re.match(r'^(File|Image|Category|Media|Template|Special|User|Talk):',
                    target, re.IGNORECASE):
            return ''
        target_slug = slugify(target)
        # Resolve redirects: if the target is a redirect page, link directly
        # to its final destination.
        if slug_map:
            target_slug = slug_map.get(target_slug, target_slug)
        href = '%s.html' % target_slug
        return '<a href="%s">%s</a>' % (href, html.escape(display))
    text = INTERNAL_LINK_RE.sub(internal_link, text)

    def external_link(m):
        url = m.group(1)
        display = m.group(2).strip() if m.group(2) else url
        return '<a href="%s">%s</a>' % (html.escape(url, quote=True), html.escape(display))
    text = EXTERNAL_LINK_RE.sub(external_link, text)

    text = BOLD_RE.sub(r'<b>\1</b>', text)
    text = ITALIC_RE.sub(r'<i>\1</i>', text)
    return text


def render_table(rows):
    """Render collected table rows to HTML."""
    html_rows = []
    for row in rows:
        stripped = row.strip()
        if stripped.startswith('!'):
            cells = re.split(r'\s*!!\s*', stripped[1:])
            cells = [c for c in cells if c]
            html_rows.append('<tr>' + ''.join('<th>%s</th>' % c for c in cells) + '</tr>')
        elif stripped.startswith('|'):
            cells = re.split(r'\|\|', stripped[1:])
            cells = [c for c in cells if c]
            html_rows.append('<tr>' + ''.join('<td>%s</td>' % c for c in cells) + '</tr>')
    return '<table>\n' + '\n'.join(html_rows) + '\n</table>'


def convert_wikitext(wikitext, page_slug, slug_map):
    """Convert full wikitext to HTML body content."""
    if not wikitext:
        return ''
    # Strip templates from the whole text first (handles multi-line templates)
    wikitext = strip_templates(wikitext)
    lines = wikitext.split('\n')
    out = []
    in_table = False
    table_rows = []
    list_stack = []

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # Table handling
        if line.strip().startswith('{|'):
            in_table = True
            table_rows = []
            i += 1
            continue
        if in_table:
            stripped = line.strip()
            if stripped.startswith('|}'):
                out.append(render_table(table_rows))
                in_table = False
                table_rows = []
                i += 1
                continue
            if stripped.startswith('|') or stripped.startswith('!'):
                table_rows.append(stripped)
            i += 1
            continue

        # Redirect
        if re.match(r'^#REDIRECT\s*\[\[', line, re.IGNORECASE):
            m = re.match(r'^#REDIRECT\s*\[\[([^\[\]|]+)(?:\|[^\[\]]+)?\]\]',
                         line, re.IGNORECASE)
            if m:
                target = m.group(1).strip()
                target_slug = slugify(target)
                # Only emit the notice when the target actually exists in the
                # dump and isn't the page itself. Skip self-referencing
                # redirects (target slug == page slug), e.g. "Pus cannon" ->
                # "Pus Cannon" where the target only differs by case, and
                # dangling redirects whose target page is missing entirely.
                if (target_slug != page_slug
                        and (not slug_map or target_slug in slug_map)):
                    out.append('<div class="redirect">Redirected from '
                               '<a href="%s.html">%s</a></div>'
                               % (target_slug, html.escape(target)))
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^-{4,}', line):
            out.append('<hr>')
            i += 1
            continue

        # Headings
        m = re.match(r'^(={1,6})\s*(.*?)\s*\1\s*$', line)
        if m:
            level = len(m.group(1))
            title = convert_inline(m.group(2), page_slug, slug_map)
            out.append('<h%d>%s</h%d>' % (level, title, level))
            i += 1
            continue

        # Definition list
        if line.startswith(';'):
            term = convert_inline(line[1:].strip(), page_slug, slug_map)
            out.append('<dl><dt>%s</dt></dl>' % term)
            i += 1
            continue
        if line.startswith(':'):
            content = convert_inline(line[1:].strip(), page_slug, slug_map)
            out.append('<blockquote>%s</blockquote>' % content)
            i += 1
            continue

        # Lists
        m = re.match(r'^(\*+|#+)\s*(.*)$', line)
        if m:
            markers = m.group(1)
            content = m.group(2)
            types = ['ul' if c == '*' else 'ol' for c in markers]
            depth = len(markers)

            while list_stack and list_stack[-1][1] >= depth:
                tag, _ = list_stack.pop()
                out.append('</%s>' % tag)

            for d in range(len(list_stack), depth):
                tag = types[d]
                list_stack.append((tag, d + 1))
                out.append('<%s>' % tag)

            item_html = convert_inline(content, page_slug, slug_map)
            out.append('<li>%s</li>' % item_html)
            i += 1
            continue

        # Close open lists on non-list line
        while list_stack:
            tag, _ = list_stack.pop()
            out.append('</%s>' % tag)

        # Blank line
        if not line.strip():
            out.append('')
            i += 1
            continue

        # Regular paragraph
        content = convert_inline(line, page_slug, slug_map)
        if content.strip():
            out.append('<p>%s</p>' % content)
        i += 1

    while list_stack:
        tag, _ = list_stack.pop()
        out.append('</%s>' % tag)

    if in_table:
        out.append(render_table(table_rows))

    return '\n'.join(out)