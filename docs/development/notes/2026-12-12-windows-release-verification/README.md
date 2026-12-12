+++
id = "2026-12-12-windows-release-verification"
title = "Windows path identity and file attribute checks"
recorded_at = "2026-12-12T10:29:49+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["release", "windows"]
baseline_commit = "4f5cf16a0265669027c20d3a6817e7bac25c2d7f"
state_sha256 = "71518ab9d5067be18d23b082cf808d0eac271230b03e8658b270883df6c62f01"
+++

# Windows path identity and file attribute checks

## Context and scope

During the authorized 0.2.0a1 release, Windows failed five runtime methods on 4f5cf16 after the corrected links passed.

## Work and observations

The Windows temporary path had a short user directory name. The product resolves that name. The failure injection and expected delivery paths did not, so the intended interruptions were never triggered. The schema test also assumed POSIX mode bits on Windows.

## Decisions and reasons

Resolve the temporary parent once. Keep every recovery and task assertion. Check that the database is a regular file, writable by attribute on Windows and mode 0600 on POSIX. Use the same repository separators as the interface diagnostic for two additional path assertions.

## Uncertainty and remaining work

The five affected methods and both interface documentation methods passed locally. Windows confirmation requires a fresh remote run. No native ACL or model-quality claim is made.

## Continuation

Run complete hooks, check the updated main and tag on both platforms, rebuild all attachments and verify the final downloads against this new source. Retain earlier attempts.

## References

[Windows failure](https://github.com/Etoileint/AstroFairy/actions/runs/48961810442) · [Audit](../../../audit/changes/2026-12-12_architecture-release-preparation.md) · [Procedure](../../../guides/releasing.md)
