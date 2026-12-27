# ⚡ QuickFind — 本地文件秒搜

Index a folder once, then search file names and text content in
milliseconds. Pure Python 3.10+ standard library, zero dependencies,
everything stays on your machine.

把文件夹建一次索引，之后按文件名和文本内容毫秒级搜索。
纯 Python 标准库，零依赖，数据不出本机。

## Install / 安装

No third-party packages needed — clone and run, or install the command:

```bash
git clone https://github.com/manwcismo/quickfind.git
cd quickfind
python -m quickfind --help        # run from the clone / 克隆后直接用
pip install .                     # optional: provides the `quickfind` command
```

Requires Python 3.10+. 需要 Python 3.10 或更新。

## Usage / 用法

```bash
python -m quickfind index ~/Documents        # build index / 建索引
python -m quickfind search report            # search names / 搜文件名
python -m quickfind search revenue --content # search content / 搜内容（带预览片段）
python -m quickfind search 'report-\d{4}' --regex --content
python -m quickfind search report --limit 10 # cap printed hits (total still shown)
python -m quickfind stats
python -m quickfind --db my.db search revenue --content --json
```

- The index lives in `~/.quickfind.db` by default. `--db <path>` picks
  another one and must come **before** the subcommand
  (`quickfind --db my.db search …`, not after `search`).
  索引默认存在 `~/.quickfind.db`；`--db` 要写在子命令前面。
- `index` **replaces** the previous index in that database — indexing a
  second folder wipes the first folder's entries. Use a separate `--db`
  per folder if you want to keep several. 重新建索引会替换旧索引。
- `index --max-bytes N` changes the per-file text size cap (default
  1,000,000 bytes; larger files are still searchable by name).
- Searching before any index exists is an error (exit code 1, message on
  stderr) rather than a silent "0 hits"; bad regexes and missing folders
  behave the same way. 没建索引就搜会明确报错，不会假装 0 结果。
- Try the bundled sample: `python -m quickfind index examples/sample-docs`
  then `python -m quickfind search revenue --content`.

## Features / 功能

- SQLite index of names + text content (1 MB per file by default)
- Name search, content search with preview snippets, regex, case-insensitive
- Timing shown for every search; `--json` output for scripting
- Skips `.git`, `__pycache__`, `node_modules`, `.venv`, `venv`, `.idea`
  (other hidden folders are indexed; symlinked folders are not followed)
- Extensionless text files (`Makefile`, `Dockerfile`, `LICENSE`, `README`,
  `.gitignore`, …) are content-indexed too
- Browser demo in `docs/`: drop files, index and search entirely client-side

## Limits / 限制

- Text content is indexed for common text/code extensions only (see
  `TEXT_EXTS` / `TEXT_NAMES` in `quickfind/core.py`); binary files are
  searchable by name. No OCR, no PDF text extraction. Files are decoded
  as UTF-8 with undecodable bytes dropped.
- Index is a snapshot: re-run `index` after big changes (no live watcher yet).
- The index database contains the indexed text in plain form — treat
  `~/.quickfind.db` like the documents it came from.
  索引库里存的是原文，别把敏感文档的索引随手外传。

## Tests

```bash
python -m unittest discover -s tests
```

MIT License © manwcismo
