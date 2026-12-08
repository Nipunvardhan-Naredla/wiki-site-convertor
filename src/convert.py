#!/usr/bin/env python3
"""
convert.py - Convert a MediaWiki XML dump to a static HTML site.

Usage:
    python convert.py dump.xml [-o OUTPUT] [-n NAMESPACE] [-v]

Works with any standard MediaWiki XML export (Wikipedia, Fandom, self-hosted, etc.).
Pure Python standard library, no dependencies.
"""

import argparse
import os
import sys

from wikiconvert.parser import parse_dump


def main():
    parser = argparse.ArgumentParser(
        description='Convert a MediaWiki XML dump to a static HTML site.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''examples:
  python convert.py dump.xml
  python convert.py dump.xml -o site -v
  python convert.py dump.xml -n 0 -n 14
''')
    parser.add_argument('dump', help='Path to the MediaWiki XML dump file')
    parser.add_argument('-o', '--output', default='output',
                        help='Output directory (default: ./output)')
    parser.add_argument('-n', '--namespace', action='append', default=None,
                        help='Namespace to include (default: 0 = main articles). '
                             'Can be repeated, e.g. -n 0 -n 14')
    parser.add_argument('-j', '--jobs', type=int, default=1,
                        help='Number of parallel worker processes for article '
                             'conversion (default: 1 = sequential)')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Print progress details')
    args = parser.parse_args()

    if not os.path.isfile(args.dump):
        print('Error: file not found: %s' % args.dump, file=sys.stderr)
        sys.exit(1)

    if args.jobs < 1:
        print('Error: --jobs must be at least 1', file=sys.stderr)
        sys.exit(1)

    namespaces = set(args.namespace) if args.namespace else {'0'}

    stats = parse_dump(args.dump, args.output, namespaces,
                       verbose=args.verbose, jobs=args.jobs)

    # Summary
    print('Done.')
    print('  Site:        %s' % stats['site_name'])
    print('  Pages:       %d' % stats['pages'])
    print('  Redirects:   %d' % stats['redirects'])
    if stats['errors']:
        print('  Errors:      %d' % stats['errors'])
    print('  Index pages: %d' % stats['index_pages'])
    if args.jobs > 1:
        print('  Jobs:        %d' % args.jobs)
    print('  Output:      %s' % stats['output'])


if __name__ == '__main__':
    main()