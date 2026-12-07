"""
parser.py - Stream-parse a MediaWiki XML dump and generate the static site.
"""

import os
import re
import xml.etree.ElementTree as ET

from .htmlgen import STYLE_CSS, index_html, page_html, redirect_html
from .slugify import slugify
from .wikitext import convert_wikitext


def _iter_pages(dump_path, ns):
    """Yield (title, page_ns, wikitext, is_redirect, redirect_target) for each page.

    Also yields the site name via a special ('__sitename__', ...) tuple.
    """
    context = ET.iterparse(dump_path, events=('start', 'end'))
    for event, elem in context:
        if event == 'start' and elem.tag.endswith('mediawiki'):
            m = re.match(r'\{([^}]+)\}', elem.tag)
            if m:
                ns = m.group(1)
            continue

        if event == 'end' and elem.tag.endswith('sitename'):
            yield ('__sitename__', elem.text or 'Wiki', None, None, None)
            continue

        if event == 'end' and elem.tag.endswith('page'):
            title_el = elem.find('{%s}title' % ns) if ns else elem.find('title')
            ns_el = elem.find('{%s}ns' % ns) if ns else elem.find('ns')
            redirect_el = elem.find('{%s}redirect' % ns) if ns else elem.find('redirect')
            text_el = elem.find('{%s}revision/{%s}text' % (ns, ns)) if ns else elem.find('revision/text')

            title = title_el.text if title_el is not None else ''
            page_ns = ns_el.text if ns_el is not None else '0'
            wikitext = text_el.text if text_el is not None else ''
            is_redirect = redirect_el is not None

            redirect_target = None
            if is_redirect and redirect_el is not None:
                redirect_target = redirect_el.get('title')

            yield (title, page_ns, wikitext, is_redirect, redirect_target)
            elem.clear()


def _build_redirect_map(dump_path, namespaces):
    """Build a map of {slug: final_target_slug} resolving redirect chains.

    Returns (redirect_map, redirect_titles, real_slugs) where:
      - redirect_titles maps slug -> (title, target_title) for redirect pages
      - real_slugs is the set of slugs owned by non-redirect (real) articles
    """
    # First pass: collect direct redirects and real-article slugs
    direct = {}  # slug -> target_slug
    redirect_titles = {}  # slug -> (title, target_title)
    real_slugs = set()  # slugs owned by real (non-redirect) articles
    all_slugs = set()  # every page slug (real + redirect) in the namespaces
    ns = None

    for title, page_ns, wikitext, is_redirect, redirect_target in _iter_pages(dump_path, ns):
        if title == '__sitename__':
            continue
        if page_ns not in namespaces:
            continue
        slug = slugify(title)
        all_slugs.add(slug)
        if is_redirect and redirect_target:
            target_slug = slugify(redirect_target)
            direct[slug] = target_slug
            redirect_titles[slug] = (title, redirect_target)
        else:
            real_slugs.add(slug)

    # Resolve chains and detect loops
    redirect_map = {}
    for slug, target_slug in direct.items():
        seen = {slug}
        current = target_slug
        while current in direct and current not in seen:
            seen.add(current)
            current = direct[current]
        # If we hit a loop, keep the original target (don't resolve further)
        if current in seen and current != slug:
            current = target_slug
        # Skip self-referencing redirects (target slug == source slug),
        # e.g. "Planetary governor" -> "Planetary Governor" which both
        # slugify to the same value. These would loop forever.
        if current == slug:
            continue
        # Skip dangling redirects whose final target doesn't exist in the
        # dump at all (e.g. "Pus cannon" -> "Pus Cannon" where the target
        # page is missing). Auto-redirecting would point to a broken link.
        if current not in all_slugs:
            continue
        redirect_map[slug] = current

    return redirect_map, redirect_titles, real_slugs


def parse_dump(dump_path, output_dir, namespaces, verbose=False):
    """Parse a MediaWiki XML dump and write the static site to output_dir.

    Returns a dict with summary statistics.
    """
    # Create output directories
    articles_dir = os.path.join(output_dir, 'articles')
    os.makedirs(articles_dir, exist_ok=True)

    # Write stylesheet
    with open(os.path.join(output_dir, 'style.css'), 'w', encoding='utf-8') as f:
        f.write(STYLE_CSS)

    if verbose:
        print('Parsing %s...' % dump_path)

    # Pass 1: build redirect map
    redirect_map, redirect_titles, real_slugs = _build_redirect_map(dump_path, namespaces)

    # Full slug map for wikitext conversion: real slugs map to themselves,
    # redirect slugs map to their final target. Used to resolve links and to
    # check whether a #REDIRECT target actually exists in the dump.
    full_slug_map = dict(redirect_map)
    for s in real_slugs:
        full_slug_map.setdefault(s, s)

    site_name = 'Wiki'
    titles = []
    count = 0
    redirect_count = 0
    error_count = 0
    ns = None

    # Pass 2: generate the site
    for title, page_ns, wikitext, is_redirect, redirect_target in _iter_pages(dump_path, ns):
        if title == '__sitename__':
            site_name = page_ns
            continue
        if page_ns not in namespaces:
            continue
        count += 1
        if is_redirect:
            redirect_count += 1
        titles.append(title)

        slug = slugify(title)
        # Skip redundant redirects whose slug is already owned by a real
        # article (e.g. "Milky Way Galaxy" -> "Milky Way galaxy" both slugify
        # to the same value). The real article must not be overwritten.
        if is_redirect and slug in real_slugs:
            continue
        try:
            if is_redirect and slug in redirect_map:
                final_slug = redirect_map[slug]
                # Find the target title for display
                target_title = redirect_target or title
                page = redirect_html(site_name, title, target_title, final_slug)
            else:
                body = convert_wikitext(wikitext, slug, full_slug_map)
                page = page_html(site_name, title, body)
            with open(os.path.join(articles_dir, slug + '.html'),
                      'w', encoding='utf-8') as f:
                f.write(page)
            if verbose and count % 500 == 0:
                print('  %d pages...' % count)
        except Exception as e:
            error_count += 1
            if verbose:
                print('  Error on "%s": %s' % (title, e))

    # Write index
    titles.sort(key=lambda t: t.lower())
    with open(os.path.join(output_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(index_html(site_name, titles))

    return {
        'site_name': site_name,
        'pages': count,
        'redirects': redirect_count,
        'errors': error_count,
        'output': os.path.abspath(output_dir),
    }