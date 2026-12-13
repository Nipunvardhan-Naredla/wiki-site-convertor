"""
parser.py - Stream-parse a MediaWiki XML dump and generate the static site.
"""

import html
import os
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Dict, Optional, Set, cast

from .htmlgen import (STYLE_CSS, LETTER_ORDER, index_html, letter_index_html,
                      letter_label, page_html, redirect_html)
from .slugify import slugify
from .wikitext import convert_wikitext


# Maximum number of articles per index page. Letters with more articles than
# this are split across multiple pages so no single page gets too large.
INDEX_PAGE_SIZE = 2000


def _letter_key(title):
    """Return the index letter-group key for a title.

    A-Z (case-insensitive) map to their lowercase letter, digits map to
    '0-9', and everything else (symbols, non-Latin scripts) maps to 'other'.
    """
    first = title[0] if title else ''
    if first.isalpha() and first.isascii():
        return first.lower()
    if first.isdigit():
        return '0-9'
    return 'other'


def _prev_letter(letter):
    """Return the previous non-empty letter key in LETTER_ORDER, or None."""
    idx = LETTER_ORDER.index(letter)
    for key in reversed(LETTER_ORDER[:idx]):
        return key
    return None


def _next_letter(letter):
    """Return the next non-empty letter key in LETTER_ORDER, or None."""
    idx = LETTER_ORDER.index(letter)
    for key in LETTER_ORDER[idx + 1:]:
        return key
    return None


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


def _read_site_name(dump_path):
    """Read the site name from the XML header without a full parse.

    <sitename> always appears in the <mediawiki> header at the top of the
    dump, before any <page> elements, so reading the first chunk is enough.
    """
    with open(dump_path, 'r', encoding='utf-8', errors='replace') as f:
        head = f.read(65536)
    m = re.search(r'<sitename>(.*?)</sitename>', head, re.DOTALL)
    return html.unescape(m.group(1)) if m else 'Wiki'


def _print_progress(done, total):
    """Print an in-place progress line like '  500/10000 pages...'.

    Uses a carriage return so each update overwrites the previous line.
    """
    sys.stdout.write('\r  %d/%d pages...' % (done, total))
    sys.stdout.flush()


def _clear_progress():
    """Clear the current progress line (before printing an error)."""
    sys.stdout.write('\r' + ' ' * 60 + '\r')
    sys.stdout.flush()


def _build_redirect_map(dump_path, namespaces):
    """Build a map of {slug: final_target_slug} resolving redirect chains.

    Returns (redirect_map, redirect_titles, real_slugs, total_pages) where:
      - redirect_titles maps slug -> (title, target_title) for redirect pages
      - real_slugs is the set of slugs owned by non-redirect (real) articles
      - total_pages is the number of pages in the selected namespaces
    """
    # First pass: collect direct redirects and real-article slugs
    direct = {}  # slug -> target_slug
    redirect_titles = {}  # slug -> (title, target_title)
    real_slugs = set()  # slugs owned by real (non-redirect) articles
    all_slugs = set()  # every page slug (real + redirect) in the namespaces
    total_pages = 0
    ns = None

    for title, page_ns, wikitext, is_redirect, redirect_target in _iter_pages(dump_path, ns):
        if title == '__sitename__':
            continue
        if page_ns not in namespaces:
            continue
        total_pages += 1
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

    return redirect_map, redirect_titles, real_slugs, total_pages


# Worker-process globals, set once per process by _init_worker.
_WORKER_FULL_SLUG_MAP: Optional[Dict] = None
_WORKER_REDIRECT_MAP: Optional[Dict] = None
_WORKER_REAL_SLUGS: Optional[Set] = None
_WORKER_ARTICLES_DIR: Optional[str] = None
_WORKER_SITE_NAME: Optional[str] = None


def _init_worker(full_slug_map, redirect_map, real_slugs, articles_dir,
                 site_name):
    """Initialize module-level state in each worker process."""
    global _WORKER_FULL_SLUG_MAP, _WORKER_REDIRECT_MAP, _WORKER_REAL_SLUGS
    global _WORKER_ARTICLES_DIR, _WORKER_SITE_NAME
    _WORKER_FULL_SLUG_MAP = full_slug_map
    _WORKER_REDIRECT_MAP = redirect_map
    _WORKER_REAL_SLUGS = real_slugs
    _WORKER_ARTICLES_DIR = articles_dir
    _WORKER_SITE_NAME = site_name


def _convert_article(task):
    """Convert one article and write its HTML file.

    task is (title, wikitext, is_redirect, redirect_target). Returns None on
    success, or the exception on failure. Runs in worker processes (or the
    main process when jobs == 1).
    """
    title, wikitext, is_redirect, redirect_target = task
    slug = slugify(title)
    # _init_worker always runs before _convert_article, so the globals are
    # guaranteed to be set here.
    real_slugs = cast(Set, _WORKER_REAL_SLUGS)
    redirect_map = cast(Dict, _WORKER_REDIRECT_MAP)
    full_slug_map = cast(Dict, _WORKER_FULL_SLUG_MAP)
    articles_dir = cast(str, _WORKER_ARTICLES_DIR)
    site_name = cast(str, _WORKER_SITE_NAME)
    # Skip redundant redirects whose slug is already owned by a real
    # article (e.g. "Milky Way Galaxy" -> "Milky Way galaxy" both slugify
    # to the same value). The real article must not be overwritten.
    if is_redirect and slug in real_slugs:
        return None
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
        return None
    except Exception as e:
        return e


def parse_dump(dump_path, output_dir, namespaces, verbose=False, jobs=1):
    """Parse a MediaWiki XML dump and write the static site to output_dir.

    jobs controls parallelism: 1 (default) runs sequentially in this process;
    values > 1 use that many worker processes for article conversion.

    Returns a dict with summary statistics.
    """
    # Create output directories
    articles_dir = os.path.join(output_dir, 'articles')
    letters_dir = os.path.join(output_dir, 'letters')
    os.makedirs(articles_dir, exist_ok=True)
    os.makedirs(letters_dir, exist_ok=True)

    # Write stylesheet
    with open(os.path.join(output_dir, 'style.css'), 'w', encoding='utf-8') as f:
        f.write(STYLE_CSS)

    if verbose:
        print('Parsing %s...' % dump_path)

    # Pass 1: build redirect map
    redirect_map, redirect_titles, real_slugs, total_pages = \
        _build_redirect_map(dump_path, namespaces)

    # Full slug map for wikitext conversion: real slugs map to themselves,
    # redirect slugs map to their final target. Used to resolve links and to
    # check whether a #REDIRECT target actually exists in the dump.
    full_slug_map = dict(redirect_map)
    for s in real_slugs:
        full_slug_map.setdefault(s, s)

    # The site name appears in the XML header before any pages; read it up
    # front so worker processes can be initialized with it.
    site_name = _read_site_name(dump_path)

    titles_by_letter = {}  # letter key -> list of titles
    count = 0
    redirect_count = 0
    error_count = 0
    done = 0
    ns = None

    def _drain_one(pending):
        """Wait for one in-flight task and record its result."""
        nonlocal done, error_count
        for future in as_completed(pending):
            title = pending.pop(future)
            done += 1
            error = future.result()
            if error is not None:
                error_count += 1
                if verbose:
                    _clear_progress()
                    print('  Error on "%s": %s' % (title, error))
            if verbose and done % 500 == 0:
                _print_progress(done, total_pages)
            return

    if jobs > 1:
        # Parallel path: stream the XML here but convert each article in a
        # worker process. The in-flight queue is bounded so we don't buffer
        # the whole dump's wikitext in memory.
        with ProcessPoolExecutor(max_workers=jobs, initializer=_init_worker,
                                 initargs=(full_slug_map, redirect_map,
                                           real_slugs, articles_dir,
                                           site_name)) as executor:
            pending = {}
            for title, page_ns, wikitext, is_redirect, redirect_target in _iter_pages(dump_path, ns):
                if title == '__sitename__':
                    continue
                if page_ns not in namespaces:
                    continue
                count += 1
                if is_redirect:
                    redirect_count += 1
                letter = _letter_key(title)
                titles_by_letter.setdefault(letter, []).append(title)
                pending[executor.submit(
                    _convert_article,
                    (title, wikitext, is_redirect, redirect_target))] = title
                if len(pending) >= jobs * 2:
                    _drain_one(pending)
            while pending:
                _drain_one(pending)
    else:
        # Sequential path: convert in this process using the same worker
        # function so both paths behave identically.
        _init_worker(full_slug_map, redirect_map, real_slugs, articles_dir,
                     site_name)
        for title, page_ns, wikitext, is_redirect, redirect_target in _iter_pages(dump_path, ns):
            if title == '__sitename__':
                continue
            if page_ns not in namespaces:
                continue
            count += 1
            if is_redirect:
                redirect_count += 1
            letter = _letter_key(title)
            titles_by_letter.setdefault(letter, []).append(title)
            error = _convert_article((title, wikitext, is_redirect,
                                      redirect_target))
            if error is not None:
                error_count += 1
                if verbose:
                    _clear_progress()
                    print('  Error on "%s": %s' % (title, error))
            if verbose and count % 500 == 0:
                _print_progress(count, total_pages)

    if verbose and total_pages:
        # Move past the progress line so the summary prints on a fresh line.
        print()

    # Write the index: a lightweight hub page plus one page per letter.
    # Letters with more than INDEX_PAGE_SIZE articles are split across
    # multiple pages so no single page gets too large to render quickly.
    counts = {key: len(titles_by_letter.get(key, [])) for key in LETTER_ORDER}
    index_pages = 1  # the hub page itself

    for letter in LETTER_ORDER:
        titles = titles_by_letter.get(letter, [])
        if not titles:
            continue
        titles.sort(key=lambda t: t.lower())
        label = letter_label(letter)
        prev_letter = _prev_letter(letter)
        next_letter = _next_letter(letter)

        total_pages = (len(titles) + INDEX_PAGE_SIZE - 1) // INDEX_PAGE_SIZE
        index_pages += total_pages
        for page_num in range(1, total_pages + 1):
            start = (page_num - 1) * INDEX_PAGE_SIZE
            chunk = titles[start:start + INDEX_PAGE_SIZE]
            filename = '%s.html' % letter if page_num == 1 else \
                '%s-%d.html' % (letter, page_num)
            with open(os.path.join(letters_dir, filename),
                      'w', encoding='utf-8') as f:
                f.write(letter_index_html(
                    site_name, letter, label, chunk, counts,
                    prev_letter=prev_letter, next_letter=next_letter,
                    page_num=page_num, total_pages=total_pages))

    with open(os.path.join(output_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(index_html(site_name, counts, count))

    return {
        'site_name': site_name,
        'pages': count,
        'redirects': redirect_count,
        'errors': error_count,
        'index_pages': index_pages,
        'output': os.path.abspath(output_dir),
    }
