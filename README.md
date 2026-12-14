# Open Task Search — a Yanxu Story plugin

Type `@task` or `@tasks` in Yanxu Story's search box to replace the results with every
note that still has an unchecked checkbox. Headless: **no page, no HTTP route**, only the
search hook.

- One result per note; the first open task is shown in the sidebar and all matches are
  returned for API/MCP consumers.
- Bulleted and numbered checkboxes; `- [x]` is not an open task.
- YAML frontmatter and fenced code blocks are skipped.
- Every query scans the vault; large vaults pay a cold-scan cost.

Permissions: `notes:read`, `log`.

## Install

Download a released `.yxplugin`, then **Settings → Plugins → Install plugin**. Review
the fingerprint and permissions before trusting the publisher.

## Develop

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
pytest
ruff check .
```

## Build and sign

```bash
python scripts/pack_plugin.py keygen --out keys/publisher.json
python scripts/pack_plugin.py pack . --key keys/publisher.json \
  --out dist/search_open_tasks-1.0.0.yxplugin
python scripts/pack_plugin.py inspect dist/search_open_tasks-1.0.0.yxplugin
```

## Roadmap

Evolve into **Task Lens**: `due:`, `#tag`, `!high`, `@person` query grammar; due and
priority ordering; Agent tools for “what should I write this week?”. No page; writes
stay behind host proposals.

## License

MIT. The Yanxu Story application itself is separately licensed.
