# Security

## Supported versions

Only the newest release gets fixes. The Toolbox's own update check (Help > Check for updates...) tells you when
there is a newer one.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's confidential report instead: on this repository's
page, **Security > Report a vulnerability**; only you and the maintainer see it. Say what you found, how to make it happen, and which release you tried it on.
The answer comes in the report, and a fix ships in a release.

## What counts

- The installer, the update check and what they download (a file that is not what the release's `SHA256SUMS` lists, or an
  update that is applied without being checked).
- The link helper that runs inside a game: anything that lets another program act through it beyond what the guides
  describe.
- A game file, a project or a mod that makes the Toolbox write outside the folders it was given, or run code.

A file that only crashes a reader, or a wrong picture, is a bug: use the [bug report](https://github.com/SunnyM00n/anno-toolbox/issues/new/choose).
