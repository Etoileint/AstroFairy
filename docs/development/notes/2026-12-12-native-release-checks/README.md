+++
id = "2026-12-12-native-release-checks"
title = "Portable packaging and platform capability checks"
recorded_at = "2026-12-12T10:47:43+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["release", "windows"]
baseline_commit = "510d6d1174d616795ca2f9fc874aba5716ecf8b1"
state_sha256 = "855a76eefa392fac66e46203c10eea38b061be3f40ad4cdd9d605da42a3ca436"
+++

# Portable packaging and platform capability checks

## Context and scope

The Ubuntu workflow failed after a successful build. The packager requires an output file. Windows also lacks the resource module and several protected file operations.

## Work and observations

Checked the workflow with actionlint and built the portable ZIP. Checked Linux and Windows mypy targets, ten focused tests and a real Chromium viewer on Linux using an isolated copy.

## Decisions and reasons

Give the packager an explicit output. Report unavailable memory measurements as null. Keep the viewer and sharing checks strict when protected native handles are missing.

## Uncertainty and remaining work

Windows lacks the native protected file backend. The local browser run used a synthetic task and provides no native application or model-quality guarantee.

## Continuation

Rebuild from the new commit. Verify main and tag CI, installation from the remote tag and the actual downloads before closing publication.

## References

[CI](https://github.com/Etoileint/AstroFairy/actions/runs/48961810442) · [Audit](../../../audit/changes/2026-12-12_architecture-release-preparation.md) · [Release procedure](../../../guides/releasing.md)
