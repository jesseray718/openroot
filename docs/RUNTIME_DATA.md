# Runtime data (not in git — payload doctrine)

data/fts_index.db is a runtime SQLite/FTS5 index, ~22 MB.
A fresh clone rebuilds it:  python3 bin/init_knowledge_db.py
The root manifest.json is a tooling output, likewise rebuilt.
Large payloads move by sync/bundles, never by git.

Note: the .gitignore carries a bare 'data/' rule, so files under data/
cannot be tracked even intentionally. Runtime tools rebuild what they need.
