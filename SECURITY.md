# Security

## Reporting

Open a private security advisory on the repository, or contact the maintainers listed in
the marketplace entry. Do not open a public issue for a vulnerability.

## Plugin model

Yanxu Story verifies the package signature, installs dependencies offline, and runs each
plugin in a sandboxed subprocess. Plugins declare permissions in `manifest.json`; the
host enforces them.

These two plugins:

- make no network requests;
- do not write notes or story data (`notes:read` only; `story:read` for the overview);
- do not register pages or iframes;
- keep all processing local.

A package signing key leak requires revoking the fingerprint in the host trust store and
shipping a new release. Never commit a private key.
