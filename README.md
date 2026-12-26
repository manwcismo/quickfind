# ⚡ QuickFind — 本地文件秒搜

Index a folder once, then search file names and text content in
milliseconds. Pure Python 3.10+ standard library, zero dependencies,
everything stays on your machine.

把文件夹建一次索引，之后按文件名和文本内容毫秒级搜索。
纯 Python 标准库，零依赖，数据不出本机。

## Usage / 用法

```bash
python -m quickfind index ~/Documents        # build index / 建索引
python -m quickfind search report            # search names / 搜文件名
python -m quickfind search revenue --content # search content / 搜内容（带预览片段）
python -m quickfind search 'report-\d{4}' --regex --content
python -m quickfind stats
python -m quickfind --db my.db search todo --json
```

## Features / 功能

- SQLite index of names + text content (1 MB per file by default)
- Name search, content search with preview snippets, regex, case-insensitive
- Timing shown for every search; `--json` output for scripting
- Skips `.git`, `node_modules`, virtualenvs and other noise
- Browser demo in `docs/`: drop files, index and search entirely client-side

## Limits / 限制

- Text content is indexed for common text/code extensions only; binary
  files are searchable by name. No OCR, no PDF text extraction.
- Index is a snapshot: re-run `index` after big changes (no live watcher yet).

## Tests

```bash
python -m unittest discover -s tests
```

MIT License © manwcismo
