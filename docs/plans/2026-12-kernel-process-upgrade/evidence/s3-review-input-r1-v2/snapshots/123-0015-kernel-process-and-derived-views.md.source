# ADR-0015: Kernel process records and derived views

Date: 2026-12-08. Status: proposed final design; P1–P4 approved, P5 acceptance pending. Not implemented.
Scope: AstroFairy's next kernel/process upgrade and its visualization, diagnosis, learning and profile consumers.

## Problem

The existing task events preserve execution and review evidence, but plans, user corrections, rework and
cross-consumer references need explicit identities and relationships. Adding a graph UI or a separate memory
system alone would leave these meanings fragmented and could create competing progress or approval states.
The maintainer requires a clear kernel architecture with visualization derived from its records.

## Decision proposal

Keep task events, immutable content and the Library's lifecycle as their respective authorities. Add shared
typed references and invocation context, a versioned subordinate plan declaration, explicit user-input
semantics and one readiness/admission rule. Plans describe intentions and do not schedule execution.
Rework and diagnosis reuse calls, outputs, reviews and explicit references rather than new parallel lifecycles.

A frozen process reader derives text and graph views from the same records. The first dynamic adapter is a
local read-only browser with text fallback; it has explicit disclosure, authentication, resource and lifecycle
boundaries. Learning and profile views consume precise sources through the existing Library. Knowledge
adoption cannot create a user's standing choice. Actual user activation and future selection remain explicit.

This ADR records the decision and its rationale. Detailed semantics have one owner in the
[design package](../optimization/2026-12-kernel-process-upgrade/README.md):
[kernel structure](../optimization/2026-12-kernel-process-upgrade/architecture.md) and
[consumer contracts](../optimization/2026-12-kernel-process-upgrade/consumers.md).
It does not replace those definitions with another normative field list.

## Alternatives and consequences

[Compared alternatives and deletion tests](../optimization/2026-12-kernel-process-upgrade/decisions.md)
cover a generic graph write model, complete immutable process documents, versioned object tables and the
selected domain-event approach. Rich relationships alone do not justify a second authority or graph engine.

This preserves the existing authority split, invocation-first behavior and exact evidence targets while
requiring explicit protocol/store/receipt/asset contract changes. Development uses an authorized fresh home;
no old-store migration, compatibility shim or dual parser is introduced. Released artifacts remain unchanged.
The local reader adds implementation and operational costs; dependency procurement, real security and
performance validation remain explicit prerequisites in the
[implementation plan](../optimization/2026-12-kernel-process-upgrade/implementation-plan.md).

## Verification and adoption

The [first P4 inspection](../optimization/2026-12-kernel-process-upgrade/p4-review.md) found seven design gaps.
Their approved corrections and bounded cross-rule recheck are preserved in the
[recheck report](../optimization/2026-12-kernel-process-upgrade/p4-recheck.md).
The maintainer approved P4; finite executor models do not certify a product implementation or real usability.

Final design acceptance, remaining obligations and the proposed end of this design run are specified in
[closure](../optimization/2026-12-kernel-process-upgrade/closure.md). Acceptance must be recorded separately
against the frozen candidate. Product implementation, present-tense guide updates and release require their
applicable authorization and evidence. This proposal changes no released version or current runtime contract.
