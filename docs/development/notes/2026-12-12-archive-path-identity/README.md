+++
id = "2026-12-12-archive-path-identity"
title = "Archive spelling and Windows release workspace identity"
recorded_at = "2026-12-12T11:19:42+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["release", "windows"]
baseline_commit = "d9d8c5d5e6a21a3c12e92a06c2aa9c3f24866950"
state_sha256 = "9ca53c4b085f5c2c8e2eedfdd7f4ab44970f75f4c0927a3412b533d3a8681d0b"
+++

# Archive spelling and Windows release workspace identity

## Context and scope

Two release verifier checks failed on Windows after the runtime suite passed at d9d8c5d.

## Work and observations

Preserved the raw backslash member in the ZIP fixture, tested name normalization separately and checked workspace round trips.

## Decisions and reasons

Reject changes between the original and decoded ZIP names. Compare native paths on both sides of the directory boundary while retaining ancestor checks.

## Uncertainty and remaining work

All 31 release and continuity tests passed locally and the Windows mypy target passed. Native verification requires another Windows run.

## Continuation

Rebuild and verify the new commit. Use the tag only after both main checks pass. Keep d9d8c5d receipts for comparison.

## References

[CI](https://github.com/Etoileint/AstroFairy/actions/runs/48966630749) · [Audit](../../../audit/changes/2026-12-12_architecture-release-preparation.md) · [Procedure](../../../guides/releasing.md)
