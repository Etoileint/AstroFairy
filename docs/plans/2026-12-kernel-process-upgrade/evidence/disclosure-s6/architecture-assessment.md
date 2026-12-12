# S6 architecture and deletion assessment (executor proposal)

This is a responsibility review, not an independent acceptance or a test score. The current frozen candidate is `stage2`; ordinary runtime bytes match the S5 freeze except `_version.py`. The S6 changes add development verification and build isolation, rather than a second runtime mechanism.

| Responsibility | Current owner | Removing it would move responsibility to |
|---|---|---|
| Atomic sealed fact, exact model/reference/footprints, head admission | `_graph`, `Store.commit` | Every task/library writer, creating competing validation and transaction paths |
| Private construction | `GraphBatch`; `TaskBatch` adapts the task owner | Domain writers duplicating exact footprints, local refs and canonical sealing |
| Task admission, original call context and completion | Pure `TaskView`/kernel plus task commands/work | CLI, SDK and viewer each interpreting business rules |
| Canonical rooted values and portable conversion | Record codecs, PackageCodec | Local reads, sharing, learning and restore maintaining different validators |
| Authorized fixed-cut observation | `GraphRead` | Text/viewer/library consumers choosing incompatible grants, closure and cursor rules |
| Presentation and native viewer lifecycle | Documents/viewer adapters | Runtime facts acquiring transport, DOM, credentials and process-lifetime policy |
| Development source copy and explicit archive destination | `dev._build_source`, package_skill | Each build/installer test independently deciding writable source and output ownership |

The graph is general typed history, not one executable dependency DAG. Only Plan-local AND dependencies are acyclic. Agreement changes, plans, original Calls, late observations and disclosures have different meanings in the same committed representation; no graph reachability grants approval, causal truth or rights. Index tables and TaskView remain derivations. Ephemeral HTTP/document resources have no independent task-state authority.

X01 is measured by an actual isolated trusted descriptive kind experiment: one definition row, zero Python mechanism changes, real commit/read/audit/backup/restore. Its limit is intentional: an existing descriptive writer can carry the new kind; new business effects or permissions still need reviewed local rules. X02–X06 use the same compound task/plan/input/learning/sharing/unknown/recovery interfaces, not custom SQL, a second ready flag, a new State table or a generic untrusted writer.

The integration coverage file names each R/T/X/K/F/G correspondence and native counterexample. Counts and this deletion analysis do not prove semantic sufficiency. R08 user burden, R14 production cost, real-host rights and long-term learning effectiveness require separate observations; no synthetic fixture can supply them. Independent review must judge the actual assertions and inherited component limits.

The large graph module remains a concentrated verification surface; moving its functions to new files alone would not reduce that surface. This S6 assessment does not assert minimum possible complexity or universal zero-code extension.
