# ADR-0013: Verified model files and native delivery I/O

Date: 2026-12-02. Status: implementation authorized by the maintainer; technical verification in progress.
Scope: F-DL04-01 and F-INSTALL-01, based on the [root-cause record](../repairs/2026-12-cache-delivery/README.md)
and [native Windows evidence](../audit/changes/2026-12-02_windows-root-cause-intake.md).
This replaces the affected preparation and bag-generation choices of ADR-0012, without rewriting its evidence.

## Requirements and source boundary

Preparation must repair the files actually consumed, reuse verified members, reject unverified replacements,
serialize preparations, and keep network work outside SQLite transactions. A download cache pointer is not a
product publication contract. The fixed six-file model declaration and consumer audit remain authoritative.

Delivery must preserve the accepted relative-member domain, home/redirect checks, immutable task facts,
snapshot/receipt binding, independent full validation, repair quarantine, and recoverable publication failures.
Internal temporary names must not make an otherwise usable delivery fail at the legacy Windows path boundary.
No registry change, elevation, shorter UUID, silent path relocation or relaxed integrity check is a repair.

Authorities: the locked Hugging Face SDK's official local_dir and cache contracts, Microsoft native path
documentation, and [RFC8493](https://www.rfc-editor.org/rfc/rfc8493), especially sections 2.1–2.4.
Actual source identities and the additional RFC snapshot enter the [source catalog](../repairs/2026-12-cache-delivery/sources.json).
The independent design check identified both global-cwd coupling and a percent-codec defect in BagIt1.9.0;
neither is accepted as an exemption from the standard.

## Model acquisition and publication

The product owns a model directory keyed by source, immutable revision and consumed-file identities.
It is separate from the SDK's shared blobs/snapshots. There is one active layout, with no old-layout reader,
migration or fallback. Existing unrelated caches are left untouched.

Under the existing native preparation lock, verify each consumed member. Keep valid members. Fetch a missing
or corrupt member through the official hf_hub_download into an exclusive temporary local_dir with
force_download=True: an empty local_dir alone can copy an already-corrupt shared cache entry.
Validate the returned location, ordinary-file identity, byte count and streamed SHA256 before replacing the
product-owned member on the same filesystem. SDK metadata is not published as model input.
Reverify the complete model before reporting ready; ordinary queries and doctor do not acquire files.

Each member has one permitted byte value. Per-member atomic replacement therefore cannot create a mixed
revision that becomes valid; incomplete or damaged sets remain unusable. This is not a multi-file transaction
or a guarantee against a hostile writer in the approved directory. Readers verify before a first load; an
already-loaded model and the current disk cache are separate observations. Failed acquisition/replacement
does not erase a usable member, invalidate task history, or report readiness. Cleanup concerns only the
current preparation's private temporary directory; unsafe redirects are refused.

## Native paths and BagIt generation

Logical paths remain ordinary absolute paths at the public boundary. Windows filesystem operations use the
documented extended drive/UNC representation through a small path adapter. It rejects ambiguous/device
namespaces and does not resolve or follow a leaf to bypass redirect checks. POSIX paths keep their native
representation. The entire delivery tree—not just its initial directory—uses this boundary: observation,
locking, temporary copies, tag writes, traversal, verification, publication, quarantine and cleanup.
Shared atomic-write/copy operations adapt their own targets too. Store.home is not globally rewritten.
This does not certify arbitrary-long paths in SQLite, LanceDB, ONNX or Explorer.

Remove the cwd-dependent upstream make_bag/save production path. Generate the product's limited complete-bag
profile directly from the verified snapshot: data/ (also for empty payload), two-line UTF-8 bagit.txt without
BOM, deterministic POSIX manifest paths, bag-info, receipt and instructions. Generate SHA256 and SHA512
payload and tag manifests; tag manifests cover all non-payload tags and exclude every tagmanifest.
Hashing remains streamed. Percent, CR and LF are encoded exactly once as RFC8493 requires; accepted product
member names still exclude control characters, traversal and nonportable segments.

Keep upstream Bag.validate as the independent full byte/completeness checker, before and after publication,
in addition to the product's snapshot/receipt equality checks. Its generated absolute tagmanifest paths are
strictly relativized to the approved bag root; manifest content itself must remain relative and cannot
authorize an absolute/UNC/device escape. Generation and validation must not change process cwd.

The official BagIt1.9.0 codec omits percent handling and misinterprets literal %0A filenames. Correct that
specific standards defect in the controlled vendor build, with a distinct PEP440 local version, a checked
patch, upstream-source and patched-source hashes, deterministic wheel provenance and a hash-locked install.
Decode only the RFC-defined escapes in one pass, including mixed-case hex; do not apply general URL decoding
or a runtime monkeypatch. Do not silently forbid currently valid percent-containing members.

## Alternatives and reason

Repeated force_download cannot repair an existing ordinary snapshot. Editing the shared SDK cache introduces
ownership and locking conflicts. A custom HTTP downloader duplicates mature transport. The selected local_dir
boundary retains the SDK transport and makes product correctness independent of private cache layout.

Adding a native prefix only to the old bag root retains relative cwd I/O; shortening staging retains the
same failure at another length. Global filesystem monkeypatching, a new Path subclass or system-setting
changes add hidden behavior. Replacing the validator with an unchecked private checker loses independence.
The selected narrow standards serializer, corrected controlled validator and explicit native boundary remove
those couplings without a new workflow service, general archive framework or kernel responsibility.

## Verification and acceptance

First demonstrate regression failure, then cover corrupt/missing members, no redownload of valid files,
failed/bad downloads, replacement/cleanup failure and competing preparations. Confirm the locked SDK's real
small-file local_dir behavior. Reuse fixed real model bytes only as an explicitly identified validation
fixture; do not claim that proves a new full cold download.

Delivery coverage includes zero cwd changes, independent upstream validation, both digest algorithms,
percent/percent-escape-looking names, Unicode/spaces/nesting/empty payload, malformed paths, corruption,
late facts, repeated delivery, repair/quarantine failure and redirect refusal. Test native path syntax and
identity conversion on every platform, plus real Windows LongPathsEnabled=0 deep-path execution after repair.
UTF16/component/extended-path limits remain operating-system constraints, not unlimited-path promises.
Windows raw logs and exact source/copy identities are required for native acceptance; Linux cannot replace it.

Protocol11, store10 and receipt projection2 retain their semantics; no authority event or database migration
is introduced. Release identity and publication are a later decision. The implementation executor and
independent verifier are distinct; user acceptance remains separate from local checks and platform evidence.
