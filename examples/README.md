Try it (uses a throwaway index file, your real `~/.quickfind.db` is untouched):

```bash
python -m quickfind --db /tmp/quickfind-sample.db index examples/sample-docs
python -m quickfind --db /tmp/quickfind-sample.db search revenue --content
python -m quickfind --db /tmp/quickfind-sample.db stats
```
