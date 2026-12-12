# Architecture

AstroFairy organizes delegated work into inspectable, checked delivery. The host owns semantic reasoning
and its external permissions. The kernel owns typed facts, exact references and admission; it cannot
prove that a user actually read a brief, that a model's prose is correct, or that a host has permission
to perform an external action.

## One fact model

Agreements, criteria, plans, intentions, Calls, Observations, outputs, publications, Reviews and user
inputs are immutable records with typed relations. The relation anchor is a newly born record whose
complete declaration is sealed with its edges. Cross-record references name store/commit/local-key,
not a mutable current head, a display label or an event number.

A Commit is the single atomic fact unit. It seals model identity, occurrence nonce, actual read/write
owner footprints, records, relations and conditional semantic-head changes. Every participating owner
has one fixed prestate. Only write owners advance; a Library used read-only does not receive a fake write.
Every head comparison uses that same prestate. SQLite BEGIN IMMEDIATE provides the admission transaction;
external effects are never included inside it.

`graph_commits` holds canonical sealed bytes. Owner/record/relation/head tables are derived indices with
no independent write authority. Missing, omitted or damaged indices cannot prove that a fact is absent.
Explicit rebuild verifies the original facts and roots; it does not repair or reinterpret corrupt facts.
There is no second event chain, mutable State table or compatibility replay engine.

Content remains SHA256-addressed bytes. A member remains `{ref,path,bytes,media_type,role}` with an exact
canonical portable path. Snapshot value identity still hashes the format-1 sorted member list. These
value identities are separate from their record occurrences: equal bytes can have different producers,
and publishing the same snapshot again creates a new occurrence without inventing a new value hash.

## Responsibilities

| Boundary | Responsibility |
|---|---|
| `_contracts`, `_process_model`, `_limits` | Closed command/value definitions, frozen trusted model and explicit budget units |
| `_graph`, `_store` | Sealing, typed reference/role/owner checks, atomic admission, history closure and index/root verification |
| `_task_graph` | Verified task-fact lookup and private batch construction used by domain commands |
| `_kernel` | Pure TaskView and original exact-target, grounded-review, failure and completion predicates |
| `_task_input`, `_task_commands` | Canonical user-input codec, agreements, plans, questions, confirmation and closure commands |
| `_task_work` | Shared work admission, frozen Calls, actual callbacks, Observations and grounded checking |
| `_task_delivery`, `_delivery` | Resumable member capture/publication, then separate reproducible BagIt export |
| `_task_presentation`, `_presentation`, `_documents` | Same-cut packets/inspection and bounded, lossless authenticated presentation |
| `_runtime`, `_cli` | Public composition and adapters; no alternative state inference |
| `_viewer`, `_viewer_runtime` | Granted read sessions/HTTP projection and protected native instance/opener lifecycle |
| `_library`, `_package_codec`, `_sharing`, `_share_files` | Unified asset/disclosure facts, exact portable conversion, separate trusted host context and protected file effects |

All control modules are counted in governance core_files; splitting physical files does not remove
responsibility or review surface. Typed definitions are trusted project code/data, never a schema,
policy expression or executable extension loaded from task/asset text. New descriptive records can reuse
mechanism and definitions; genuinely new behavior still needs a local domain rule. There is no arbitrary
public graph writer or promise that every future permission/consistency change requires zero code.

## Local process projection

The viewer consumes GraphRead and the same pure TaskView as text. Its HTTP layer does not interpret
parallel business state, write graph facts or infer approval from reachability. Ephemeral client leases,
reader cursors and authenticated derived documents are adapter resources, not another task database.
A serialized reader worker owns SQLite contexts; bounded HTTP workers and an independent monotonic
monitor keep connection handling, source reads and lifetime decisions separate.

A trusted SDK ViewerHost supplies background admission and the private opener. The native adapter
owns protected runtime files, native single-instance locks, a control challenge and directly spawned
read-only processes. Browser clients receive fixed Task grants, not control credentials or arbitrary
scope selectors. General relationships may cycle; only exact Plan-local dependencies have DAG semantics.
The fixed local renderer uses strict CSP and text/canvas data. Missing platform protection or a rendering
failure remains an explicit text/unavailable result. Whole-version/platform/real-host acceptance is separate.

## Task views and plans

GraphRead opens an existing Store read-only, fixes the selected task cut and verifies all required
prefixes, shared commits, read prestates, reference births and immutable roots. Internal proof closure
can include private participants; it does not grant their current or future history. Public cut heads
show the authorized selection and an opaque proof. Knowing a hash is not permission.

TaskView interprets this graph directly. It is an ephemeral projection, not a separately mutable fact
store. CLI next/inspect and Workshop use the same pure projection. Historical interpretation and current
checker-registry assessment remain separate; changing an installed checker cannot rewrite a historical
receipt. Deriving a view does not issue capabilities, create a missing store or prepare a search model.

A plan belongs to an exact agreement and contains uniquely keyed immutable intentions, explicit display
order and Plan-local AND dependencies. Several independent intentions need no artificial total order.
Dependencies describe declared prerequisites and possible impact; the kernel does not auto-schedule tools
or assign a universal step-completed percentage.

Partial edits create a complete new plan. Unchanged intentions retain their exact refs; replacements
explicitly reference predecessors and topology maps unambiguously. Calls keep their original plan even
when an intention is reused. A simple execution retry can retain the plan, creating a new Call linked to
its intention and earlier failure/feedback. Revising requirements creates a new agreement; it cannot be
hidden as a method-only plan edit.

## User control and admission

Default confirmation requires presenting the full agreement and applicable plan. The host forwards actual
user words and copies exact target/epoch fields; users do not manage those references. Context input can
be unsolicited, revises the agreement and makes the previous plan inapplicable. Only an exact reply clears
the current pending question. Replacing/withdrawing a question is explicit and never counts as approval.

Brief accept/skip fixes exact agreement/plan and the current epoch. Task skip/require also fixes the Task
creation and the applicable plan (or explicit null when none exists). Task control advances the epoch;
require revokes earlier skips and requires later confirmation. Mixed new context and task control checks
one prestate before creating the new agreement. Silence, a timeout and ordinary context imply no decision.

InputCodec retains the full canonical submitted input and guards, plus matching typed relations.
Message-id deduplication precedes freshness checks: exact replay returns the original fact and separately
states current effectiveness; different words or refreshed target/epoch under the same id conflicts.

All new work checks open/refined/applicable-plan/confirmation/no-pending-question plus the exact expected
agreement/plan/epoch in the same transaction, then applies effect permission, budget and target rules.
Completion assessment preserves the original role, exact value target, unresolved-failure and execution
conditions. Closed tasks reject new work while retaining the ability to assess their recorded completion
and receive legal late Observations/feedback.

## Calls, evidence and recovery

Capabilities are immutable definitions with `context` or `work` admission. Context is read-only and cannot
produce formal outputs; a read name alone grants no bypass. Calls freeze parameters, definition, effect,
counting, operation and exact provenance. A Call commits before its callback; an Observation commits
separately after it. Unknown writes stay unknown and block identical blind retries. A failed call commit
never starts the callback; lost acknowledgments preserve uncertainty and exact recovery identities.

A writer can pin a separately registered read reconciler and its complete canonical definition. Before
any effect, its schema is tested against the actual sealed writer RecordRef. Exact recovery retains the
writer's original context, intentions and epoch; it may run before new work is ready but cannot create
work, change provenance, cross tasks or start after closure. Only genuine final tool evidence, with the
exact writer target, original output contract and captured output multiset, establishes confirmation.
Nonfinal/invalid/model evidence never settles it. All positive conflicts remain sticky facts.

Reviews bind exact agreement/criterion, positive revision ordinal, producer contract, target value,
snapshot value and publication occurrence. Content/member/collection precision and original failure
replacement rules remain. A mechanical pass needs its actual successful checker Call and matching
parameters/checked result/verdict/basis. Republish or rename does not erase a failed Review.

## Delivery, bounded reads and maintenance

Outcome commit and export are separate. BagIt 1.0 export streams formal members into a private staging
directory, builds payload/tag manifests and receipt projection 3, fully validates, then publishes under
the per-task lock. Same-seq bags are revalidated/reused. Legal late facts create a new seq directory without
rewriting old delivery. Export failure keeps committed facts and selected/unknown identity with a recovery
route. Repair validates first, quarantines the invalid derived directory and publishes; redirects and
unsafe descendants are refused rather than moved or followed. Hashes prove consistency, not human intent,
external authenticity or semantic quality.

CLI JSON remains bounded to 24KiB including newline. Oversized complete values become immutable owner-bound
document handles, with control fields and counts. Selected fragments authenticate consumed blocks, not
unread siblings; full document audit is separate. GraphRead itself never writes that cache; presentation
freezes derived values only after source verification. Layout/search/cursor descriptors are not facts.

Scopes, references, bytes, verification work and Python/SQLite deadlines are counted at consumption.
Structural-validation caches bind immutable canonical bytes and current Limits within the operation;
they do not skip current source/index/root/history checks or revive exhausted counters. Trusted disjoint
schema branches can be selected without testing impossible alternatives, while the chosen complete
upstream rules, strict integer typing and format checks remain enforced. Source corruption still fails.

Backup fixes a privileged management cut, copies main state before append-only document state and verifies
all participating facts, content and authenticated roots. Restore requires a fresh directory, preserves
store identity and retains restore.pending on failure. Workspaces, derived deliveries, credentials outside
captured data, environments and viewer runtime resources are excluded. Captured secrets are not redacted.
Without an external anchor, coherent whole-store rollback remains undetectable.

## Development integration boundary

The task-domain integration is being verified. One private GraphBatch constructs cross-owner batches;
Store.commit remains the sole fact writer. Source capture, the maintenance decision and a fresh child
are one atomic commit. The authenticated source document binds one historical cut and a separately
identified current assessment. Captured sources grant that document, without access to future source facts.
Text and graph issue views derive the same mechanical problem references from a fixed cut.

Candidate Library packages use one PackageCodec for canonical bytes and typed provenance. Validation
creates a normal task with a pinned candidate; confirmation and a plan are still required for new work.
Candidate-only streams do not invent effective governance. Quality, choice and exact profile-entry
activation have separate typed records and heads. Task birth fixes selected source occurrences; ordinary
asset reads pin their package on the Call before invoking a handler. Old pins remain readable after
selection changes. LibraryView supplies one selectable rule; retrieval and identity consume verified
GraphRead cuts. Imported bundles preserve external claims and atomically deduplicate transport identity;
local candidate version/base and quality remain local. Sharing prepares an exact whole Bundle and
authenticated review, then records the actual original user decision as an `asset.disclosure` with
three typed relations and one conditional Library head. The host supplies read grants, a current
whole-object privacy assessment and separate path permission. Export reproduces all bytes and admits
only the current clear allow. Its final SQLite admission refuses any write since verification;
revocation after that admission affects later admissions. File creation is a separate effect.
Controlled SDK/CLI evidence does not certify real people, rights or native hosts. Whole integration
acceptance remains pending.

Current formats are store11/protocol13/packet3/receipt3/model1/backup2. Unsupported existing stores and
old interfaces are refused; no migrations, aliases or dual authority paths are maintained during
this development phase. Frozen historical evidence keeps its own original source and format. Synthetic
fixtures do not establish whole-product readiness, native host/model effectiveness, all-platform behavior
or a hard performance guarantee; final integration and resource calibration remain separate obligations.
