"""
htmlgen.py - Generate full HTML pages and the index page.
"""

import html

from .slugify import slugify


def page_html(site_name, title, body):
    """Wrap body content in a full HTML page."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s - %s</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header>
  <div class="container">
    <a class="home" href="../index.html">%s</a>
    <nav>
      <a href="../index.html">Index</a>
    </nav>
  </div>
</header>
<main class="container">
<article>
<h1>%s</h1>
%s
</article>
</main>
<footer>
  <div class="container">
    <a href="../index.html">Back to index</a>
  </div>
</footer>
</body>
</html>
""" % (html.escape(title), html.escape(site_name), html.escape(site_name),
       html.escape(title), body)


def redirect_html(site_name, title, target_title, target_slug):
    """Generate a minimal auto-redirecting page for a redirect article."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s - %s</title>
<meta http-equiv="refresh" content="0; url=%s.html">
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header>
  <div class="container">
    <a class="home" href="../index.html">%s</a>
    <nav>
      <a href="../index.html">Index</a>
    </nav>
  </div>
</header>
<main class="container">
<article>
<h1>%s</h1>
<p class="redirect">This page has moved to <a href="%s.html">%s</a>.</p>
</article>
</main>
<footer>
  <div class="container">
    <a href="../index.html">Back to index</a>
  </div>
</footer>
</body>
</html>
""" % (html.escape(title), html.escape(site_name), target_slug,
       html.escape(site_name), html.escape(title), target_slug,
       html.escape(target_title))


# Letter groups for the index. '0-9' covers titles starting with a digit,
# 'other' covers everything else (symbols, non-Latin scripts, etc.).
LETTER_ORDER = ['0-9', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k',
                'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w',
                'x', 'y', 'z', 'other']


def letter_label(key):
    """Return the display label for a letter-group key."""
    if key == '0-9':
        return '0-9'
    if key == 'other':
        return 'Other'
    return key.upper()


def letter_nav(counts, active=None, prefix=''):
    """Generate the letter navigation bar.

    counts maps a letter-group key to its article count. The active group is
    highlighted. Empty groups are shown but disabled. prefix is prepended to
    each link href (e.g. 'letters/' when the nav is rendered on the hub page
    at the output root).
    """
    items = []
    for key in LETTER_ORDER:
        count = counts.get(key, 0)
        label = letter_label(key)
        if count == 0:
            items.append('<span class="letter-nav-item disabled">%s</span>'
                         % label)
        else:
            cls = 'letter-nav-item'
            if key == active:
                cls += ' active'
            items.append('<a class="%s" href="%s%s.html">%s '
                         '<span class="count">%d</span></a>'
                         % (cls, prefix, key, label, count))
    return '<nav class="letter-nav">%s</nav>' % '\n'.join(items)


def index_html(site_name, counts, total):
    """Generate the hub index page: letter navigation only, no article list.

    Keeping this page tiny means it loads instantly even for wikis with tens
    of thousands of articles; the article lists live on per-letter pages.
    """
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s - Index</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header>
  <div class="container">
    <span class="home">%s</span>
    <nav>
      <span class="nav-current">Index</span>
    </nav>
  </div>
</header>
<main class="container">
<h1>Index</h1>
<p class="count">%d articles</p>
%s
</main>
<footer>
  <div class="container">
    <span>Generated from a MediaWiki dump</span>
  </div>
</footer>
</body>
</html>
""" % (html.escape(site_name), html.escape(site_name), total,
       letter_nav(counts, prefix='letters/'))


def letter_index_html(site_name, letter, label, titles, counts,
                      prev_letter=None, next_letter=None,
                      page_num=1, total_pages=1):
    """Generate a per-letter index page listing that letter's articles.

    Oversized letters are split across multiple pages (total_pages > 1);
    page 1 is '<letter>.html', later pages are '<letter>-<n>.html'.
    """
    items = []
    for title in titles:
        slug = slugify(title)
        items.append('<li><a href="../articles/%s.html">%s</a></li>'
                     % (slug, html.escape(title)))

    # Pagination for letters split across multiple pages
    pagination = ''
    if total_pages > 1:
        links = []
        for p in range(1, total_pages + 1):
            if p == page_num:
                links.append('<span class="page-current">%d</span>' % p)
            elif p == 1:
                links.append('<a href="%s.html">%d</a>' % (letter, p))
            else:
                links.append('<a href="%s-%d.html">%d</a>' % (letter, p, p))
        pagination = '<nav class="pagination">%s</nav>' % ' '.join(links)

    # Prev/next letter links
    prev_next = ''
    if prev_letter or next_letter:
        parts = []
        if prev_letter:
            parts.append('<a href="%s.html">&larr; %s</a>'
                         % (prev_letter, letter_label(prev_letter)))
        if next_letter:
            parts.append('<a href="%s.html">%s &rarr;</a>'
                         % (next_letter, letter_label(next_letter)))
        prev_next = '<nav class="prev-next">%s</nav>' % ' '.join(parts)

    heading = 'Articles starting with %s' % label
    if total_pages > 1:
        heading += ' (page %d of %d)' % (page_num, total_pages)

    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s - %s</title>
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header>
  <div class="container">
    <a class="home" href="../index.html">%s</a>
    <nav>
      <a href="../index.html">Index</a>
    </nav>
  </div>
</header>
<main class="container">
%s
<h1>%s</h1>
<p class="count">%d articles</p>
<ul class="index">
%s
</ul>
%s
%s
</main>
<footer>
  <div class="container">
    <a href="../index.html">Back to index</a>
  </div>
</footer>
</body>
</html>
""" % (html.escape(site_name), html.escape(heading),
       html.escape(site_name), letter_nav(counts, active=letter),
       html.escape(heading), len(titles), '\n'.join(items),
       pagination, prev_next)


STYLE_CSS = """/* Modern minimal stylesheet - no JS, no frameworks */
:root {
  --bg: #fafafa;
  --surface: #ffffff;
  --text: #1a1a1a;
  --text-muted: #666;
  --border: #e0e0e0;
  --accent: #2b6cb0;
  --accent-hover: #1a4f8a;
  --header-bg: #ffffff;
  --header-border: #e0e0e0;
  --code-bg: #f5f5f5;
  --table-header: #f0f4f8;
  --table-border: #d8dee4;
  --redirect-bg: #fffbe6;
  --redirect-border: #e6d88a;
}

* { box-sizing: border-box; }

html { -webkit-text-size-adjust: 100%; }

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
               'Helvetica Neue', Arial, sans-serif;
  line-height: 1.7;
  color: var(--text);
  background: var(--bg);
  margin: 0;
  padding: 0;
}

.container {
  max-width: 860px;
  margin: 0 auto;
  padding: 0 20px;
}

/* Header */
header {
  background: var(--header-bg);
  border-bottom: 1px solid var(--header-border);
  padding: 14px 0;
  position: sticky;
  top: 0;
  z-index: 10;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}

header .container {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

header .home {
  font-size: 1.15em;
  font-weight: 700;
  color: var(--text);
  text-decoration: none;
  letter-spacing: -0.01em;
}

header .home:hover { color: var(--accent); }

header nav a {
  color: var(--text-muted);
  text-decoration: none;
  font-size: 0.95em;
  padding: 6px 12px;
  border-radius: 6px;
  transition: background 0.15s, color 0.15s;
}

header nav a:hover {
  color: var(--accent);
  background: rgba(43, 108, 176, 0.08);
}

header nav .nav-current {
  color: var(--accent);
  font-size: 0.95em;
  font-weight: 600;
  padding: 6px 12px;
}

/* Main content */
main {
  padding: 28px 0 40px;
}

article {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 32px 36px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

h1 {
  font-size: 1.9em;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0 0 0.6em;
  padding-bottom: 0.4em;
  border-bottom: 2px solid var(--border);
}

h2 {
  font-size: 1.4em;
  font-weight: 600;
  margin: 1.6em 0 0.5em;
  padding-bottom: 0.3em;
  border-bottom: 1px solid var(--border);
}

h3 { font-size: 1.2em; font-weight: 600; margin: 1.4em 0 0.4em; }
h4, h5, h6 { font-size: 1.05em; font-weight: 600; margin: 1.2em 0 0.3em; }

a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

p { margin: 0.8em 0; }

ul, ol { margin: 0.8em 0; padding-left: 1.6em; }
li { margin: 0.25em 0; }

blockquote {
  margin: 1em 0;
  padding: 0.6em 1.2em;
  border-left: 4px solid var(--accent);
  background: rgba(43, 108, 176, 0.05);
  border-radius: 0 6px 6px 0;
  color: var(--text-muted);
}

code {
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.9em;
  background: var(--code-bg);
  padding: 0.15em 0.4em;
  border-radius: 4px;
}

pre {
  background: var(--code-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px 16px;
  overflow-x: auto;
  line-height: 1.5;
}

pre code { background: none; padding: 0; }

/* Tables */
table {
  border-collapse: collapse;
  margin: 1.2em 0;
  width: 100%;
  font-size: 0.95em;
}

th, td {
  border: 1px solid var(--table-border);
  padding: 8px 12px;
  text-align: left;
  vertical-align: top;
}

th {
  background: var(--table-header);
  font-weight: 600;
}

tr:nth-child(even) td { background: #fafbfc; }

hr { border: none; border-top: 1px solid var(--border); margin: 1.8em 0; }

/* Redirect notice */
.redirect {
  background: var(--redirect-bg);
  border: 1px solid var(--redirect-border);
  border-radius: 6px;
  padding: 10px 14px;
  margin-bottom: 1.2em;
  font-size: 0.95em;
}

/* Index page */
main > h1 {
  font-size: 2em;
  margin-bottom: 0.3em;
}

.count {
  color: var(--text-muted);
  font-size: 0.95em;
  margin: 0 0 1.4em;
}

/* Letter navigation */
.letter-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 1.8em;
}

.letter-nav-item {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  padding: 6px 10px;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 0.9em;
  font-weight: 600;
  color: var(--text);
  background: var(--surface);
  text-decoration: none;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}

.letter-nav-item .count {
  font-size: 0.8em;
  font-weight: 400;
  color: var(--text-muted);
  margin: 0;
}

.letter-nav-item:hover {
  background: rgba(43, 108, 176, 0.08);
  color: var(--accent);
  border-color: var(--accent);
  text-decoration: none;
}

.letter-nav-item.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}

.letter-nav-item.active .count {
  color: rgba(255, 255, 255, 0.85);
}

.letter-nav-item.disabled {
  color: var(--text-muted);
  opacity: 0.45;
  cursor: default;
  background: var(--surface);
}

/* Pagination for split letters */
.pagination {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 1.6em 0 0.4em;
}

.pagination a,
.pagination .page-current {
  display: inline-block;
  min-width: 2em;
  text-align: center;
  padding: 5px 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 0.9em;
  color: var(--text);
  text-decoration: none;
  background: var(--surface);
}

.pagination a:hover {
  background: rgba(43, 108, 176, 0.08);
  color: var(--accent);
  border-color: var(--accent);
}

.pagination .page-current {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
  font-weight: 600;
}

/* Prev/next letter links */
.prev-next {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 1.8em;
  padding-top: 1em;
  border-top: 1px solid var(--border);
}

.prev-next a {
  color: var(--accent);
  text-decoration: none;
  font-weight: 600;
}

.prev-next a:hover { text-decoration: underline; }

ul.index {
  columns: 3;
  column-gap: 2.5em;
  list-style: none;
  padding: 0;
  margin: 0;
}

ul.index li {
  margin: 0;
  padding: 0;
  break-inside: avoid;
}

ul.index a {
  display: block;
  padding: 6px 10px;
  border-radius: 6px;
  color: var(--text);
  transition: background 0.15s, color 0.15s;
}

ul.index a:hover {
  background: rgba(43, 108, 176, 0.08);
  color: var(--accent);
  text-decoration: none;
}

/* Footer */
footer {
  border-top: 1px solid var(--border);
  background: var(--surface);
  padding: 20px 0 30px;
  font-size: 0.9em;
  color: var(--text-muted);
}

footer a { color: var(--text-muted); }
footer a:hover { color: var(--accent); }

/* Responsive */
@media (max-width: 700px) {
  article { padding: 24px 20px; border-radius: 0; border-left: none; border-right: none; }
  main { padding: 0 0 30px; }
  ul.index { columns: 2; }
  h1 { font-size: 1.6em; }
}

@media (max-width: 480px) {
  ul.index { columns: 1; }
}
"""