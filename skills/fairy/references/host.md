# Host protocol

Use one approved persistent home. The conversation host reasons and obtains real user decisions; the
runner owns the typed task facts and checks admission. Users do not maintain references or epochs.
This checkout uses protocol 13, stage packet 3, receipt projection 3 and store 11. Old stores and command
shapes are refused without aliases or migrations. Use a fresh approved home; an invalid derived delivery
can be rebuilt explicitly, preserving its predecessor, with `deliver --repair`.

`schema` is the command-field authority. A RecordRef is the closed object `{store,commit,key}` naming an
exact immutable occurrence. A content/package hash identifies a value, not a Call, Review or agreement.
`expected_seq` is an optional task-stream sequence check; it never replaces an exact semantic Ref.
`next` and `inspect` read a verified fixed graph cut without initializing a missing store, preparing a
model or recording a call. `cut` binds selected task head and internal proof; hidden dependency histories
are not disclosed. Lost history, corrupt indices and exceeded proof budgets fail explicitly.

Read `action`, `payload`, full agreement/plan, `expected_context`, `confirmation`, `acceptance`, `delivery`
and `recovery`. Payloads are templates, not evidence or permission. Current checker assessment is separate
from frozen historical judgments. A missing current checker cannot silently validate a historical tool
review. `delivery` cheaply observes `not_closed`, `absent`, `unverified` or `unsafe`; only an actual
successful `deliver`/export operation returns a fully validated bag. Conflicts take precedence over
closed-task delivery actions. Capability summaries are bounded; inspect full registered definitions
only when needed.

## Current format authorities

| Surface | Current value | Source |
|---|---|---|
| Protocol / stage packet / receipt projection | 13 / 3 / 3 | `_contracts.py` |
| Store | 11 | `_store.py` |
| Backup manifest | 2 | `_maintenance.py` |
| Asset package / portable bundle / profile content | 2 / 2 / 1 | `_package_codec.py` |
| Authenticated document archive / snapshot value | 1 / 1 | `_documents.py` / `_contracts.py` |

Package version is read from `_version.py`; plugin metadata is generated from that literal.
The published Alpha 4 notes describe their own frozen source and formats. This architecture series refuses old
stores, commands and backups rather than migrating or adding compatibility paths. A successful parse
or a historical receipt does not certify current checker applicability, source permission or export.

## Bounded responses and free context reads

Every CLI JSON response fits 24 KiB of UTF-8 including its newline and escaping. Small responses are
complete inline values. A response with `deferred: true` instead supplies a complete immutable
`document` handle, `task` scope, byte count, `control` fields, collection counts and available blocker,
snapshot or output refs. Treat it as a locator, not a truncated complete result. Check the original exit status;
deferral does not turn a failed invocation or mechanical check into success.

Use `read DOCUMENT --task TASK --pointer /goal` for a task response, or omit `--task` for global documents.
Pointers follow RFC 6901 string syntax: `/criteria/0`, `/pending/0`, `/user_updates/0/text`,
`/calls/0/result`, `/spec/goal`; escape `~` as `~0` and `/` as `~1`. The default empty pointer selects the
whole original response. Missing values are errors, not defaults. Huge keys can be inspected through
root fragments without putting the key on a command line.

`read` returns canonical JSON text fragments, not necessarily complete JSON values. Preserve `document`,
`selection`, pointer and `next_offset` together; repeat the same pointer with `--offset NEXT_OFFSET` until null.
Concatenate `text` fragments to recover the selected JSON, then interpret it. Offset/limit count Unicode
characters in that canonical text; the server can return fewer characters to fit the final byte cap.
`--limit` is 1–24576, default 24576. Do not assume a fixed fragment size. Reads are free: no capability,
invocation charge, fact commit, revision or closed-task restriction. They cannot be used as tool evidence.

`document` commits an owner-bound typed root; `selection` commits its typed subtree. Neither is the
SHA256 of the returned text or a task snapshot ref. Fragments authenticate the consumed blocks and
navigation, reported as `integrity: "selected"`. Unread sibling damage may remain undetected.
Use free `audit-document DOCUMENT --task TASK` (omit task for global documents) to check all reachable
blocks, spans, scalar encoding and key ordering. It returns `integrity: "full"`, `verified_nodes` and
`canonical_sha256`: compare the latter with SHA256 of a complete canonical-text reconstruction.
Full audit traverses the graph/content and may materialize a large scalar; use it for whole-document integrity,
not automatically on every fragment. Both commands fail safely for damaged consumed data or wrong scope.

Read the relevant goal, criteria and assumptions before acting. Compare seq/revision and collection
counts when refreshing `next`; consume every unprocessed forwarded answer in order, preserving its
exact contextual Input RecordRef for `user_basis`. Counts do not assert that all details were shown or read. Inspect the
identified pending/conflicting call and its pinned definition. Reuse immutable context already read;
after context loss, recover the necessary earlier records rather than assume they were processed.
The `/workspace` field remains reachable when deferred. A new task state never changes old documents.
For deferred delivery, read `/files`, `/bag_path`, `/receipt_path` and `/instructions_path` before giving
the user those links. A single-file delivery also exposes `/artifact_path`; multi-member delivery always
uses `/files`. The bag root is a standard BagIt directory; its `data/` contains the formal members.

`projection_failed` means work may already be committed. It retains authoritative task/call and newly
created learning/validation task ids when available. Inspect those identities before any retry; for a
failed start response, resume the returned task rather than create another. Nested tool fields do not
become recovery identities. Recovery controls come separately from the core boundary that established them;
public diagnostic details cannot supply them. Missing/corrupt documents fail explicitly; keep the approved home intact.
Native Python Workshop methods and on-disk receipts remain full values. This CLI limit is not a token,
replay-time, disk or whole-conversation limit. Documents share unchanged values and collection subtrees;
append histories reuse completed prefixes. Early insertion can shift metadata groups; creating snapshots
still traverses native input. History verification and retention remain separate work, without automatic pruning.

## Agreement, plan and work context

`start --request TEXT [--spec FILE] [--input FILE]` retains the original request and captures supplied
bytes. A spec supplies goal, criteria, assumptions, required roles and optional governance requirements.
Resource policy and effect classes (`reason`, `read`, `write`) are fixed at creation; neither a revision
nor a startup-file edit expands them. Default criteria are provisional; use the `revise` payload with
`expected_agreement`, concrete criteria and reason. Every new agreement has its own exact Ref and positive
revision ordinal; changing explicit user criteria also needs current user context as `user_basis`.

`plan` requires `expected_agreement`, current `base_plan` (explicit null initially), `intents`, `order`,
`dependencies` and `reason`. Intent entries are exact same-task IntentRefs or `{key,intention,reason?,revises?}`.
Order covers each logical key once. Dependencies are `{after,before}`, have only this plan's members and
form an AND DAG. No dependency means no declared ordering, regardless of display order. This graph does
not execute steps or assign a universal done status.

`plan.patch` uses the same guards and reason plus `remove`/`upsert`, optional complete dependencies/order,
and optional precise basis refs. It materializes a full new plan. Reuse unchanged IntentRefs; explicitly
map replacements with `revises`. Omitted topology is inherited through unambiguous replacements, dropping
removed members' incident edges. Calls from an older plan are never transferred to the new one.

Before work, present the full agreement and plan text, roles, criteria and dependencies. Forward the
actual user decision; never infer agreement from silence, similarity or a model report. All new work
requires the packet's exact `expected_context={agreement,plan,confirmation_epoch}`. It is checked with
open/refined/applicable-plan/confirmation/no-pending-question and command-specific permission/budget in
the same admission transaction. `request`, work `invoke`, `check`, `publish`, `review`, `prepare-delivery`
and complete closure use this boundary. Runtime refusal is authoritative; layout or a model's progress
report cannot make work ready.

## User input and question controls

`answer` requires `kind`, `message_id` and verbatim `text`; optional `reply_to` is an exact QuestionRef.
`kind=context` records corrections even without a pending question, creates a revised agreement, and
makes the old plan inapplicable. It clears only the exact current question it answers; historical late
answers do not dismiss a replacement. `ask` explicitly opens, replaces or withdraws the current question.
Replace/withdraw require exact target and reason; withdrawing a question does not approve anything.

A decision is `{action,scope,target,expected_confirmation_epoch}`. For `scope=brief`, action is accept or
skip and target is `{agreement,plan}` for the currently applicable plan. For `scope=task`, action is skip
or require and target is `{task,agreement,plan}`, with exact TaskCreatedRef and explicit null plan only
when none is currently applicable. Both match the original epoch and all target parts in one prestate.
Task skip/require establishes a new epoch at this input; require revokes earlier skip/confirmation.
Brief acceptance does not advance the epoch. Context may atomically carry only task control, still checked
against the prestate before creating its new agreement. It cannot masquerade as pure approval.

Full canonical input, submitted guards and typed role relations are bound to message_id. Same id/same
input returns the original fact and separately reports current effectiveness, even if old sequence
checks are now stale. Same id/different words, target, epoch or guards conflicts. A new user message gets
a new id; retrying an old decision never refreshes its target/epoch automatically.

## Calls, results and exact recovery

Use generated work payloads, preserving `expected_context`. `request` records a model Call; `report`
requires its exact CallRef, actual text and optional relative path/media type. It returns the committed
Observation and output descriptors. A model report cannot become a tool observation. Late reports retain
the original Call's agreement/plan/intent/epoch, including after closure.

Registered capabilities freeze their canonical definition and admission (`context` or `work`, default
work). Context admission is read-only with no formal outputs; read names alone do not grant this bypass.
All Calls still require an open task and fixed effect permissions. `invoke` commits a Call before running
the handler outside the transaction, then commits an Observation separately. An unknown write or lost
acknowledgment must be inspected, never blindly repeated. Captured inputs/outputs use immutable content
and exact canonical member descriptors; host permissions are still independent.

A writer may freeze a separately registered read reconciler's full definition. Its input schema must
accept `{call: ACTUAL_WRITER_RECORD_REF}` computed from the sealed candidate before any effect. Recovery
uses exactly this input, the same task and pinned name/contract. It retains original provenance and can
run before a new plan is confirmed; it cannot create new work or run after closure. An already-started
recovery may record a legal late result. Different replacement provenance, contract drift, foreign targets
and model proof are refused. Nonfinal evidence leaves unknown intact.

Final genuine tool evidence is `{target:{call,operation,contract_ref},final:true,result,basis}` under
`reconciliation`. The three target values match the original writer. The result satisfies its original
frozen output schema, and its complete output multiset is captured by the read result. All positive and
conflicting observations remain; later agreement changes never rewrite them. See [recovery](review.md).

## Publish, check and deliver

Publish the complete `members` list through its current-context payload. Each member has ref, canonical
NFC relative path, byte length, media type and role; it must be an exact observed output or existing
member. Same bytes at different paths or with different roles remain different member values. A snapshot
has an unchanged canonical value hash and a separate publication occurrence Ref.

`check` invokes actual registered mechanical checkers; semantic `review` needs a concrete comparison,
current criterion and exact target. Reviews retain exact agreement/criterion/producer, snapshot value
and publication occurrence. Tool reviews require the recorded successful checker Call, pinned contract,
parameters, checked result, verdict and basis. Explicit failure replacement uses ReviewRefs; publishing
the same bytes again never silently erases a failed review.

`prepare-delivery TASK --members plan.json --expected-context context.json` records a complete immutable
member plan, captures/reuses exact members, publishes and checks as separate operations. Both files are
JSON; context.json is the exact object from the packet. Interrupted retries may supply remaining members
but resume the full recorded plan; this never auto-passes semantic checks or closes the task.

Complete closure needs its exact context and all original content/role/governance/check/failure/execution
conditions. Partial/failed/cancelled records an honest outcome without manufacturing a plan approval.
Closing commits the outcome before export. Export failure keeps that fact and typed committed/selection
metadata; use `deliver TASK` rather than repeat close, report, feedback or any external effect. Unknown
commit certainty stays unknown. Capability-callback failures disclose sanitized diagnostics.

The BagIt 1.0 directory is `deliveries/<task>/<seq>/`, with data, payload/tag manifests, receipt projection
3 and README. Values and BagIt/node algorithms are unchanged. Full byte validation and publication are
atomic; same-seq exports are revalidated/reused, and legal late facts create a new directory without
rewriting the earlier one. `deliver --repair --expected-seq S` validates a replacement, quarantines the
invalid derived directory and publishes it. Symlinks/junctions/reparse redirects are refused, not moved
or followed. Native rename/post-publication/lock-release failures preserve completed and quarantined
identities with a recovery route. `inspect TASK --history` shows typed records and relations, not events.

## Resources and administration

Resource policy defaults remain warning 128/work limit 1024; context reads may be uncounted while work
calls are counted according to frozen capability definitions. Existing reports and feedback remain
recordable without inventing new work. Read-only GraphRead and document/capability reads do not consume
invocation budget. Proof scopes, references, verified bytes, work and deadlines have their own explicit
budgets; exhausting one never turns an incomplete result into complete history.

The current task-loop snapshot verifies real Library streams. Candidate-only streams retain explicit
plan confirmation and supply no adopted governance. Learning captures fixed sources atomically with its
decision and a new child; validation pins the exact candidate. Both children require their own plan and
confirmation. Adopted quality, user selection and exact local profile-entry activation are now separate
graph facts. Ordinary task birth fixes its actual sources without advancing the Library. Sharing needs
the separately supplied trusted adapter described below. See
[learning](learning.md) for evidence boundaries, not an authorization to auto-promote knowledge.

## Read-only process viewer

The development CLI exposes `graph TASK --query FILE [--cut FILE] [--cursor VALUE]`,
`view TASK [--no-open | --stop]`, and `start --viewer auto|text|browser` (default `auto`).
Graph queries use the existing closed Query/CutRequest contracts and a trusted fixed Task reader.
The Python `Workshop` API does not start background processes or windows.

An embedding application can inject `ViewerHost(permission=host.viewer_permission,
opener=host.open_private_url)` through the SDK keyword `astrofairy._cli.main(..., viewer_host=...)`.
Those callbacks belong to an independently authorized application. The permission context binds the
home and requested action; keep that authority valid through admission. A mode flag, JSON principal,
old disclosure allow or known hash supplies no permission. Without the host capability or a protected
native backend the CLI returns text with a reason. `--no-open` can start/reuse an authorized instance
without handing a URL to an opener; stdout never contains client/control tokens.

The private opener receives a fragment-bearing URL. Treat it as a credential: do not print it, place it
in argv, record HAR/trace or send it to untrusted handlers. The fixed page clears the fragment before
loading data and uses an in-memory bearer header. The host callback returning confirms the handoff,
not that a human saw the page. Control registration remains internal and generates a Task grant from
its verified source; the page receives no control secret, arbitrary home or management grant.

Only fixed local assets and four read routes are exposed: `/v1/frame`, `/v1/record`, `/v1/document`
and `/v1/assessment`. GET/HEAD/conditional requests authenticate and recheck the source even on cache
hits. Selected record details use the existing authenticated document archive after source verification;
HEAD creates no archive. A cold record HEAD may omit generation-dependent headers; a warm one matches
the GET representation. Captured source documents grant their fixed root, not the source Task's future
history. Ordinary pages cannot read Library disclosure history or Offer reviews, approve anything or
write task facts. Assessment explicitly reports partial inputs when no current checker registry or
external observations were supplied; it is separate from historical frame indications.

Cursors bind their reader/session, query, grant and fixed cut. Restart, another client or descriptor
eviction makes them stale. Separate CLI invocations create separate read contexts; use a persistent
GraphRead SDK context or the browser session for cursor pagination. Passing an explicit valid cut
selects that historical state; it does not acquire permissions.

Runtime files are private, protected local derivatives under `viewer_runtime`, excluded from backup and
sharing. The current native backend requires Linux/POSIX protected handles and `/proc/self/fd`; it does
not claim Windows ACL support. Instance reuse requires the private control challenge, never a saved PID
or an occupied port. Only authenticated client lease renewal extends the monotonic lifetime. The monitor
is independent of the HTTP/read worker; graceful cleanup consumes the same total idle deadline.
Stopping the viewer does not close or cancel its Task. A lost stop acknowledgment remains unknown and
is not automatically replayed. Current timing/connection/page limits come from the runtime Limits source.

The graph uses fixed local Cytoscape with full notices, canvas labels and text-only detail rendering.
Plan dependency mode selects only relations anchored to that exact Plan; the general graph is not
interpreted as a global execution DAG. Strict CSP remains enabled. The pinned renderer recognizes the
external stylesheet's identity rather than inserting its inline positioning rule. A blocked dynamic
Function fallback leaves the text representation available and does not relax the security policy.

## Sharing host adapter

The embedding application injects a `SharingHost` through `Workshop(..., sharing_host=host)` or the
explicit SDK keyword to `astrofairy._cli.main`. There is no argv/JSON principal or automatic default
allow. A privileged same-process Python caller is outside the kernel's sandbox boundary.

The host supplies three independent channels: `original_user(message_id)` returns the full actual
canonical input; `read_context(request)` supplies `SharingContext`; `output_permission(path, binding)`
holds current permission for that exact file effect. Event provenance does not imply source or path
permission. Controlled event fixtures test the adapter's code, not actual human identity/legal rights.

`SharingContext` binds logical store/model, an independently authorized exact-record resolver, a bounded
direct-blob reader receiving the shared Budget/deadline, and `admission(binding)` as a context manager.
Its admission receives the complete Offer/Bundle/action, yields `clear`, `restricted` or `unknown`, and
must keep that assessment and its read authority valid through the admission. If it cannot, refuse.
The resolver may use an already authorized fixed Task GraphRead or separately authorized management
readers; proof closure and a Package citation never grant source access. No traversal of related/future
records or hash-looking prose is permitted. The kernel checks only direct registered blob fields.

Native Library ports are `prepare_share(package_record_ref, purpose, context)`,
`disclosure(command, actual_user_relay, context=...)`, and `export(decision_record_ref, fresh_context)`.
The disclosure context may be supplied by a deferred trusted factory, invoked only after original-ID
replay/conflict identification; allow requires a current context, deny/revoke can use None. The same
owner's choice/activation/disclosure controls share the original message identity namespace.
`recover_disclosure(original_command)` is read-only: after COMMIT uncertainty, inspect it before any new
effect. An old fact being found does not prove current export readiness or file success.

Review documents are management-scoped and contain the entire unchanged knowledge/profile, every evidence
ID/note/source and the exact Offer, purpose and Bundle. Read them using the existing authenticated document
mechanism; a document handle does not assert that a person read it. Export rechecks source grants, whole
value, current privacy and the exact current clear allow before its final local admission. It cannot be
atomic with external reality or later OS/file operations. The file adapter reports actual observed
creation/verification/uncertainty; protection depends on the current Linux kernel/filesystem/host boundary.

`assets propose` retains a candidate before it creates the validation task. A later failure returns
`partial=true`, the retained `ref` and `committed=true` for that first phase. Read
`validation.committed` separately: `false` permits retrying `assets validate REF`; `true` or `unknown`
requires inspecting the reported `validation_task` before repairing or creating anything else.
Follow the bounded `recovery` command. Re-proposing creates another version and is not this recovery.
The candidate ref and child-phase controls also survive response-export failure.
If the proposal's own Commit acknowledgment is lost, its known `ref` is reported with `committed=unknown`;
that ref identifies a value to inspect and does not assert that the candidate was saved.

`audit-state`, `backup --out NEW_DIRECTORY`, `verify-backup DIRECTORY` and `restore DIRECTORY --out NEW_HOME`
verify the common fact history, participant cuts, content and authenticated document roots. Restore keeps
store identity and refuses incomplete/missing/forked facts. No handlers run or effects retry. Workspaces,
exports, environments/credentials and viewer runtime caches are excluded; captured secrets are not
redacted from facts or blobs. Without an external anchor, whole-store rollback cannot be detected.
Preserve backups with the same access controls as the original records. See [operations](operation.md).
