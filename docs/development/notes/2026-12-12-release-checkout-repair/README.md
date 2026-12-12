+++
id = "2026-12-12-release-checkout-repair"
title = "Recheck release links in clean checkouts"
recorded_at = "2026-12-12T09:54:17+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["development-continuity", "release"]
baseline_commit = "feccac8dd5263b20b093aad3b8a07ade29a2576c"
state_sha256 = "6bc4bbb67ac838bb09e3e2c0c045c7a77687db0b8da935028a73874adc2073fd"
+++

# Recheck release links in clean checkouts

## Context and scope

The maintainer authorized publication of 0.2.0a1. The first main push reached feccac8. Both platforms rejected eight links pointing into the ignored local evidence directory.

## Work and observations

GitHub's checkout had none of the corresponding raw files. The new guard reproduced the eight failures even with local files present and found seven more among later records. The owner fixture passed with identical private and public file bytes. The sole recorder preserved the earlier versions and replaced the affected link markup with literal locations and repository navigation.

## Decisions and reasons

Keep the evidence private and the report navigable on a clean checkout. The local check now consults Git's inventory of tracked and nonignored files, including their parent directories. It continues to require targets to exist inside the repository. The release number and runtime stay unchanged.

## Uncertainty and remaining work

The previous source and checksums identify only the first preparation. Publication depends on new frozen source, both CI jobs, the actual annotated tag, fresh packages, installation and acquisition checks. No release was created from the failed push.

## Continuation

Verify the staged source separately without ignored files. Rebuild the candidate from the corrected commit and use that commit and its own attachment hashes for the authorized release.

## References

[Preparation and repair](../../../audit/changes/2026-12-12_architecture-release-preparation.md) · [Initial CI](https://github.com/Etoileint/AstroFairy/actions/runs/48959838436) · [Release workflow](../../../guides/releasing.md)
