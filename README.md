> [!NOTE]
> **AI Disclosure:** Parts of this codebase and documentation were generated or assisted by AI tools and reviewed by a human maintainer.


# wiki_site_convertor

Convert a **MediaWiki XML dump** (Wikipedia, Fandom, self-hosted wikis, etc.) into a **static HTML website**.

Pure Python standard library — no third-party dependencies, no build step, no JavaScript.

## Features

- **Zero dependencies** — uses only the Python standard library
- **Streaming parser** — handles large dumps without loading everything into memory
- **Wikitext → HTML conversion** — headings, lists, tables, links, bold/italic, blockquotes, and more
- **Redirect handling** — resolves redirect chains, detects loops, and skips dangling/self-referencing redirects
- **Namespace filtering** — include only the namespaces you want (e.g. main articles only)
- **Clean, responsive output** — a modern minimal stylesheet with no JS or frameworks
- **Alphabetical index** — lightweight hub page with per-letter article pages
- **Parallel conversion** — `--jobs N` converts articles across multiple processes for faster builds
- **In-place progress** — verbose mode shows a live `500/11860 pages...` counter that updates on one line

## Requirements

- Python 3.x
- No third-party packages

## Usage

```
python convert.py dump.xml [-o OUTPUT] [-n NAMESPACE] [-j JOBS] [-v]
```

### Options

| Option | Description |
| ------ | ----------- |
| `dump` | Path to the MediaWiki XML dump file (required) |
| `-o, --output` | Output directory (default: `./output`) |
| `-n, --namespace` | Namespace to include (default: `0` = main articles). Can be repeated, e.g. `-n 0 -n 14` |
| `-j, --jobs` | Number of parallel worker processes for article conversion (default: `1` = sequential) |
| `-v, --verbose` | Print progress details |

### Examples

Convert a dump with default settings (main articles only, output to `./output`):

```
python convert.py dump.xml
```

Convert to a custom output directory with progress output:

```
python convert.py dump.xml -o site -v
```

Include multiple namespaces (e.g. main articles and categories):

```
python convert.py dump.xml -n 0 -n 14
```

Convert using 4 parallel worker processes for faster builds:

```
python convert.py dump.xml -j 4
```

With verbose output, progress is shown as a single in-place counter that updates every 500 pages:

```
Parsing dump.xml...
  500/11860 pages...   ← updates in place
  1000/11860 pages...
  ...
  11500/11860 pages...
Done.
```

## Output Structure

The tool generates a static site with this layout:

```
output/
├── index.html          # hub page: letter navigation with per-letter counts
├── style.css           # shared stylesheet
├── letters/            # per-letter article index pages
│   ├── a.html          # (a.html, b.html, ..., z.html)
│   ├── b.html
│   ├── ...
│   ├── 0-9.html        # titles starting with a digit
│   └── other.html      # titles starting with symbols / non-Latin scripts
└── articles/
    ├── page-one.html   # one HTML file per article
    ├── page-two.html
    └── ...
```

The index is split into a lightweight hub page (`index.html`, letter navigation only) plus one page per letter group. Letters with more than 2,000 articles are split across multiple pages (`s.html`, `s-2.html`, `s-3.html`, ...) with pagination links.

Redirect pages are generated as minimal HTML files that auto-redirect to their final target via `<meta http-equiv="refresh">`.

## How It Works

The converter processes the dump in **two streaming passes**:

1. **Pass 1 — Build the redirect map.** Every page is scanned to collect real article slugs and redirect targets. Redirect chains are resolved (A → B → C), loops are detected, and self-referencing or dangling redirects (target page missing from the dump) are skipped.

2. **Pass 2 — Generate the site.** Each page's wikitext is converted to HTML, with internal links resolved against the full slug map (so links point to the final destination of any redirect). The stylesheet, article pages, redirect pages, and index are written to the output directory. With `--jobs N`, article conversion is distributed across N worker processes; the XML is still streamed in the main process with a bounded in-flight queue, so memory usage stays flat regardless of dump size.

## Supported Wikitext

The converter handles the most common wikitext constructs:

- Headings (`== Heading ==` through `====== Heading ======`)
- Bold (`'''text'''`) and italic (`''text''`)
- Internal links (`[[Target]]`, `[[Target|Display text]]`)
- External links (`[https://example.com label]`)
- Bulleted and numbered lists, including nesting
- Definition lists (`;term` / `:definition`)
- Blockquotes
- Basic tables (`{| ... |}`)
- Horizontal rules (`----`)

## Limitations

This is a lightweight converter, not a full MediaWiki renderer. Known limitations:

- **Templates are stripped** — `{{...}}` infoboxes and templates are removed, not rendered
- **No images or media** — `[[File:...]]`, `[[Image:...]]`, `[[Category:...]]`, and `[[Media:...]]` links are removed
- **No categories** — category links are stripped and no category pages are generated
- **No references** — `<ref>` tags are removed
- **Raw HTML is stripped** — inline HTML tags in wikitext are removed
- **Basic table support** — complex table syntax (rowspans, colspans, nested tables) may not render correctly