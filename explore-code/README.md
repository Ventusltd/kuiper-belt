> **Superseded.** The full, current Explore Code is built by GitHub Actions in [Ventusltd/cosmic](https://github.com/Ventusltd/cosmic/tree/main/tools/explore) and published at https://ventusltd.github.io/cosmic/explore-code/. This link-only edition (5 December 2026) is kept as history; `tools/explore_code.py` here is not run by any workflow.

# Explore Code

Explore Code is the unique code of the public Ventusltd repositories, with each git blob counted once
and only the newest of each family of timestamped versions kept. It is sorted by repository, then
path, into 659 static sections of 1,000 to 2,000 lines. Each section page holds no code and no script.
It lists its files under headers giving repo, commit, path, blob SHA and line range, and links each
file to the pinned raw file on `raw.githubusercontent.com` and to GitHub at those lines. The source is
the repository at the stated commit and nothing else. The purpose is to cut out bloat and to make the
estate crawlable by browser agents (Gemini, Claude, ChatGPT and others) and by the Spider.

The first law applies here too: every entry carries a key (commit SHA and blob SHA), every time
carries its offset, and anything here that a key cannot confirm is a candidate.

## Method

From the module docstring of [`tools/explore_code.py`](../tools/explore_code.py), which is the method:

1. Every public Ventusltd repository is read at its HEAD commit, and that commit SHA is recorded.
2. Only code files count (by extension). Vendored files (`node_modules`, `vendor`, `dist`, `build`, ...),
   `*.min.js`/`*.min.css`, binary files, files over 1 MB, and files averaging over 400 bytes per line
   (minified or one-line) are skipped.
3. Each blob SHA is kept once, wherever it appears. Within a repository, paths that are the same once
   their `20YYMMDD[hhmm]` stamps are masked form a family, and only the newest of the family is kept.
   The older versions stay in their repositories.
4. Any path matching a non-public repository digest (`check_proof.leaks`) is left out and counted, so
   that the pages pass CI check K1.
5. Files are sorted by repository then path and cut into sections of at most 2,000 lines (`--max`),
   and at least 1,000 (`--min`) where a file boundary allows. A file longer than a section is split by
   line range.
6. Each section is one static HTML page with a header per file and two pinned links per file: raw and GitHub.
7. Translation follows the VEDIC dictionary process. Each section gets a plain-English summary
   computed from its languages, repositories and definitions. Every defined function, class and
   workflow becomes an entry in an A-Z dictionary (`words/`) that points to its section and file.
8. The same data is written as Parquet (`data/`), queryable by DuckDB, which is how data-grid-gb keeps its tables.

## Current figures

These figures come from `index.html`, `llms.txt`, `words/index.html`, `sitemap.xml` and `data/*.parquet` as generated:

| measure | value |
|---|---|
| cut | `2026-12-05T00:04:25+00:00` |
| repositories | 69 public, one HEAD commit each |
| lines | 1,201,305 |
| files (distinct blobs) | 5,430, in 5,562 file blocks (long files span sections) |
| sections | 659; 1,000-2,000 lines each, except the last (section 659, 653 lines) |
| words | 52,027 definitions: 50,729 functions, 675 classes, 623 workflows; 35 word pages |
| sitemap | 696 URLs (index, words index, 659 sections, 35 word pages) |
| left out | 1 path matching a non-public digest; 221 minified or one-line; 1,375 older timestamped versions |

Re-derive any of these from the Parquet tables (see below). If a figure disagrees, the tables are right and this file is wrong.

## How an agent should use it

1. Start at [`llms.txt`](https://ventusltd.github.io/kuiper-belt/explore-code/llms.txt), which lists
   one line per section with its summary, or at
   [`index.html`](https://ventusltd.github.io/kuiper-belt/explore-code/index.html), which has the same
   content as a table. To look up a name, use
   [`words/index.html`](https://ventusltd.github.io/kuiper-belt/explore-code/words/index.html).
2. Open a section (`s/0001.html` ... `s/0659.html`). Each `<li id="fN">` is one file block, and each word link opens at its block.
3. Fetch the block's pinned raw URL. It is plain text at a fixed commit, so it does not change.
4. Verify it: the git blob hash of the fetched bytes must equal the stated blob SHA. For example,
   section 1, block 1:

   ```sh
   curl -s https://raw.githubusercontent.com/Ventusltd/132kV/84a9286ddd9d4fd84f330a12d9af1133c70123d1/.github/workflows/watch.yml \
     | git hash-object --stdin
   # 9ab32245d752433c6ffad321cd907a87629b6485  (matches the page)
   ```

5. Read only the stated line range. Quote it as `repo@commit path:from-to`, and treat any summary as a candidate until you have read the file.

## DuckDB

The tables are `sections(section, url, lines, repos, summary, cut)`,
`files(section, block, repo, commit_sha, path, blob_sha, line_from, line_to, raw_url, github_url)` and
`words(word, kind, repo, path, line, section, block)`.

```sql
-- Where is a function defined? (24 rows for 'haversine' at this cut)
SELECT w.word, w.kind, w.repo, w.path, w.line, s.url
FROM 'https://ventusltd.github.io/kuiper-belt/explore-code/data/words.parquet' w
JOIN 'https://ventusltd.github.io/kuiper-belt/explore-code/data/sections.parquet' s USING (section)
WHERE w.word = 'haversine' ORDER BY w.repo, w.path;

-- Unique code per repository (top: globalgrid2050, 2,447 files, 572,510 lines)
SELECT repo, count(DISTINCT blob_sha) AS files, sum(line_to - line_from + 1) AS lines
FROM 'https://ventusltd.github.io/kuiper-belt/explore-code/data/files.parquet'
GROUP BY repo ORDER BY lines DESC LIMIT 10;

-- Every file block in one section, with its keys
SELECT block, repo, commit_sha, path, line_from, line_to, blob_sha, raw_url
FROM 'https://ventusltd.github.io/kuiper-belt/explore-code/data/files.parquet'
WHERE section = 1 ORDER BY block;
```

These queries were run against the local files in `data/` at the cut, and the results in the comments
come from that run. Over HTTPS, DuckDB needs its `httpfs` extension, which it normally loads automatically. The HTTPS
form is a candidate until the pages are live.

## Rebuild

```sh
mkdir clones && cd clones
gh repo list Ventusltd --visibility public --limit 500 --json url -q '.[].url' | xargs -n1 git clone
cd .. && python tools/explore_code.py --src clones        # --out explore-code --min 1000 --max 2000
python tools/ci_check.py                                   # K1 must pass
```

The generator deletes `explore-code/` and rewrites it, keeping only this README. It reads only clones
whose `origin` is `https://github.com/Ventusltd/...`. It needs `duckdb` (`pip install duckdb`) for the
Parquet tables and skips them without it. With the same HEAD commits it produces the same pages; only
the cut timestamp changes.

## Limits

- This is a snapshot of each repository's HEAD at the cut. Later commits are not included until the next rebuild.
- Line ranges refer to the pinned commit. On a branch head they may already point elsewhere.
- "Unique" is per blob and per timestamp family. Near-duplicates with different bytes, such as many
  copies of `haversine`, are all kept.
- Symbol extraction uses line-by-line regular expressions (Python, JS/TS/HTML, shell, YAML `name:`),
  so it is approximate. It misses some definitions (methods in object literals, multi-line
  signatures, other languages), and YAML `name:` catches some lines that are not workflows.
- Minified, one-line, binary, vendored and over-1 MB files are excluded, so some code is absent by design.
- Non-public repositories, and paths matching their digests, are absent by design.
