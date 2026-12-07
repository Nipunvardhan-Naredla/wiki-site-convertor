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


def index_html(site_name, titles):
    """Generate the index page listing all articles alphabetically."""
    items = []
    for title in titles:
        slug = slugify(title)
        items.append('<li><a href="articles/%s.html">%s</a></li>'
                     % (slug, html.escape(title)))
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
<ul class="index">
%s
</ul>
</main>
<footer>
  <div class="container">
    <span>Generated from a MediaWiki dump</span>
  </div>
</footer>
</body>
</html>
""" % (html.escape(site_name), html.escape(site_name), len(items), '\n'.join(items))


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