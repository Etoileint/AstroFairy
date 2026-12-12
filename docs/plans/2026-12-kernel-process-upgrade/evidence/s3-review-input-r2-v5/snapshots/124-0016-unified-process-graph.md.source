# ADR-0016: A unified typed process graph as the kernel's common language

Date: 2026-12-08. Status: proposed final design; revised P3 and P4 approved, P5 acceptance pending. Not implemented.
Scope: AstroFairy's next kernel upgrade, including task, plan, execution, interaction, learning and asset consumers.

## Problem

The [previous proposal](0015-kernel-process-and-derived-views.md) kept domain events authoritative and derived
a shared process graph for readers. The maintainer clarified that a unified object and relation language
should reach the kernel's write and domain-consumption layers, with extensions localized through definitions
where appropriate. A graph viewer alone would not meet that objective.

## Decision proposal

Use immutable typed records and relations as the common fact language. Domain commands construct changes;
one atomic Commit seals their facts, read/write scope footprints and conditional semantic-head changes.
Record identity binds store, Commit digest and local key. Relations are sealed with their newborn anchor.
Only write footprints advance owner streams; current-state premises are checked in the admission transaction.
Each owner/slot changes at most once per Commit, with all expected values checked against one pre-state.

GraphRead verifies dependency-closed historical cuts and supplies authorized facts and pure domain views.
Internal proof closure does not grant disclosure, and immutable historical references do not imply a
comparison against their target owner's latest head. SQLite and immutable content remain the physical store;
record, relation and head indexes are rebuildable and do not become a second authority.

Plans compose independently versioned task-local intentions with Plan-anchored dependency DAGs. Partial
re-execution and partial method changes preserve precise histories. Plans remain declarations, without an
automatic scheduler or a universal step-completion state. Different relation kinds retain different meanings.
Graph reachability does not grant authority or prove causation, completion or evidence applicability.

Domain rules still decide confirmation, readiness, review applicability, asset quality and explicit user
activation. Text, visualization, diagnosis and learning share the same authorized read model. Default display
and descriptive extension definitions cannot create approval, calls, reviews or business-head changes.

Detailed semantics belong to the [P3 structure](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/architecture.md),
[definitions](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/definitions.md) and
[consumer adoption map](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/consumers-and-verification.md).
This ADR records the decision and consequences, rather than another field-level specification.

## Alternatives and consequences

The [same-boundary comparison](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/comparison.md)
covers domain events with shared graph reading, the selected common graph language, and a dedicated graph store.
The selected route reduces the need to maintain an independent domain-object-to-graph mapping convention.
It entails deeper initial replacement of fact payloads, replay and consumers, including anchor and local-reference
mechanisms. It is not proven cheaper, faster or universally extensible without further kernel changes.
New behavior needs domain rules; new authority or consistency requirements can require redesign.
No graph database, universal rules DSL, separate memory system or workflow scheduler is introduced.

All affected interfaces and formats must change together in the
[implementation plan](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p5/implementation-plan.md).
Development uses an authorized fresh home, rejects obsolete formats, and adds no migration or dual parser.
Released artifacts, historical evidence and content value identities remain governed by their own contracts.

## Verification and adoption

The [new P4 inspection](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/review.md)
identified read-footprint/historical-cut and per-Commit-head ambiguities. Their approved revisions and
[impact recheck](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/report.md)
are preserved; the maintainer has now approved the P4 exit. Finite models and SQLite fixtures do not certify
the production implementation, permissions, performance or real user benefit.

Final acceptance and remaining implementation, verification and evaluation obligations are specified in
[closure](../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p5/closure.md).
If accepted, this proposal replaces ADR-0015's unimplemented design route; that candidate is preserved as history.
Acceptance must be recorded separately against the frozen candidate. No present runtime or release contract
changes through this document, and implementation, dependency installation and publication need their applicable authorization.
