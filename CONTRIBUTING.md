# Contributing

Thanks for helping the first Yanxu Story plugins.

1. Open an issue for behavior changes; plugin IDs and manifest permissions are public
   contracts.
2. Add a focused failing test before changing a hook or tool.
3. Run `pytest` and `ruff check .`.
4. Keep packages headless unless a page is essential; the two first-party plugins
   deliberately do not register one.
5. Never commit a publisher private key. `scripts/pack_plugin.py keygen` writes one with
   0600 permissions; add it to `keys/` (ignored) and keep it out of Git.
6. A permission addition is a breaking change for reviewers: explain why the old
   permission set is insufficient in the PR.

Release tags are signed in CI through `PLUGIN_SIGNING_KEY`; maintainers publish the
resulting `.yxplugin` files and their SHA-256 checksums.
