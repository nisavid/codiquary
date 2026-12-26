# ADR 0003: Use bounded overlay stores for the disposable Tough proof

## Status

Accepted by the maintainer on 2026-12-26 (UTC). Acceptance does not authorize
proof execution: that still requires a fresh harmless runtime admission. The
text below is the proposal as accepted.

## Context

The disposable Tough proof needs rootless Podman stores for source acquisition,
offline image construction, and executor use. A retained comparison used a
home-backed VFS store. That record remains historical evidence, but it does not
authorize a current run. This repository records no host observation that
establishes native rootless overlay compatibility. Successful rootless overlay
operation has not been observed for this proposal.

An operator direction of 2026-10-05 for this proof's disposable stores asks
for overlay (native or `fuse-overlayfs`) rather than VFS, with the store root
and runroot under `/var/tmp` rather than `/home`. This proposal follows that
direction and is narrower than it: it admits native overlay only.

The proof already binds Podman, crun, conmon, pasta, its empty configuration,
seccomp profile, phase inputs, namespace observations, controller receipts,
cleanup, and completion evidence. Storage selection and retirement must join
that boundary without weakening those controls.

## Decision

Use the native `overlay` graph driver. Each task receives a receipt-safe owner
name and three sequential store names: `acquisition`, `construction`, and
`executor`. Their state directories are exactly
`/var/tmp/codiquary-exact-target-tough/<owner>/<store>`, with `root` and
`runroot` beneath that directory. The controller passes the driver, root,
runroot, runtime, conmon, event backend, and closed empty configuration on
every engine call, and a controller call verifies the pinned network helper's
digest before its first engine call.

The fixed storage parent is a canonical nonsymlink directory owned by the
invoking rootless UID with mode 0700. An existing owner directory must meet the
same authority checks before any child is created. Every store carries a
read-only version-2 ownership record that binds its schema, owner,
store, state, root, runroot, driver, rootless UID, and immediate predecessor
retirement path and digest. Acquisition alone carries null predecessor fields. Canonical-path,
symlink, mode, and UID checks run before an engine call. OCI configuration,
shared-memory, and conmon paths must remain inside the same owned overlay
state.

The stores are sequential. Acquisition has no predecessor and is the only
store that accepts the no-predecessor marker. Construction starts only after
authenticating and consuming acquisition retirement, and retires only after
build evidence is frozen. The executor starts only after authenticating and
consuming construction retirement. Arbitrary names, bypassed predecessors,
wrong successors, and reused transitions reject. Construction and executor
remain unready while their ownership record is private and the predecessor
successor marker is written, moded, and authenticated. All fallible transition
validation finishes against that private ownership and the authenticated
unready record. The transition then publishes ownership and removes the
unready record as its final commit step. A writer, mode, or authentication
failure leaves a durable authenticated unready record, publishes no usable
successor, and blocks validation, controller use, retirement, and later
allocation before any engine action. The executor may remain for the admitted
phase sequence, then retires after all phase snapshots and final evidence are
frozen. The public `cq_oci_controller` entry admits only a ready store and does
not derive retirement authority from ambient variables. Retirement reaches
reset through the private `cq_retirement_reset_controller` entry. That entry
receives the authenticated retirement blocker as an explicit argument and
admits only `system reset --force` against the exactly bound store. Its blocker
record has a closed evidence object containing only an absolute `path` and a
lowercase `expected_sha256` digest; the record and marker must authenticate
before the controller runs.

Retirement uses these guard states. `retiring` is derived from the state-local
blocker; it is not a new field in the ownership record.

| Step | Required behavior |
| --- | --- |
| Ready preflight | Authenticate the ready store and safe receipt parent, and check the evidence path and digest shape before beginning retirement. |
| Blocker publication | Publish and authenticate the mode-0400 `store-retirement-reconciliation.json` marker and its bound reconciliation record before creating the retirement directory, retaining evidence, or invoking reset. |
| Retiring | Keep ordinary validation, public controller calls, repeated retirement, and successor allocation blocked. Only the private fixed reset entry may admit the authenticated retiring store. |
| Failure while retiring | Keep the published blocker and retained state when publication, retention, reset, inventory, or authentication fails before validated completion. A failure grants no retirement or successor authority. |
| Validated completion | Authenticate the retirement record, retired marker, and retained evidence, and validate retirement before removing the state-local blocker. Validate the completed retirement again after removal; successor preparation independently authenticates that completed retirement before use. |

On initial publication, the marker is published before its reconciliation record. An interrupted or
malformed publication grants no reset exception: ordinary use rejects the
marker, and the private reset path requires the complete authenticated pair.
The final retirement record distinguishes the in-progress blocker from a
completed retirement; the blocker is never itself completion evidence.

After publishing the early blocker, retirement authenticates a retained-copy
destination outside root and runroot, then retains and verifies the canonical
evidence. The record distinguishes controller preflight, version, and reset
stages from an actual reset attempt and engine status, using current-call state
rather than a planned argv or an earlier receipt. A successful controller or
engine status is the integer `0`;
booleans and floating-point zero are not status values. Both inventory
traversals have decisive status checks, and their
conversion must succeed. After reset, the retained copy, retirement record,
and matching marker must still authenticate. Successor preparation
authenticates its complete marker and the retirement-record digest before
returning; terminal retirement authenticates without naming a successor.
Missing, changed, unreadable, unsafe, or inside-store evidence; a validated
receipt parent inside a reset target; an unsafe storage-retirement child;
failed evidence retention or reset; incomplete inventory traversal or
conversion; remaining resources; or failed post-reset authentication records
`reconciliation-required` without inventing an engine or evidence observation
and leaves the state available for review. Each of those stops is recorded
only after retirement has validated the ready store, the receipt parent (an
existing canonical directory owned by the invoking UID with mode 0700), and
the shape of the evidence path and digest; a failure of any of those checks
returns before retirement writes any record. A receipt parent that passes them
but lies inside a reset target records the stop in the authenticated state. An
unsafe storage-retirement child under a safe owned receipt parent records the
stop in that parent without writing the rejected child.

## Authority effect

This ADR and its source changes grant no runtime, review, publication, proof,
or cleanup authority. The historical VFS executor and its receipts grant none
either.

## Alternatives

- Keep the home-backed VFS store: rejected because it departs from the
  operator direction of 2026-10-05 described in the context, and its record is
  already superseded evidence.
- Use `fuse-overlayfs`: rejected on scope. This proposal admits native overlay
  only, the equipment the proof binds includes no FUSE helper, and qualifying
  one as new equipment is outside this proposal.
- Let Podman choose its default store: rejected because it can reach unrelated
  state and cannot prove task ownership or bounded retirement.
- Delete storage paths directly: rejected because path deletion bypasses the
  engine receipt and can cross an ownership boundary.

## Compatibility and migration

Old VFS receipts, completion records, source bindings, and disposable
version-1 ownership records remain immutable historical evidence. They are not
upgraded, rebound, or rewritten as overlay evidence. Adoption requires a
fresh overlay observation and factual rebinding of the current executor's
status, driver, state, root, runroot, source and guide identities, controller
and lifecycle identities, invocation, completion, review, and publication
records. Any changed dependency invalidates later evidence and requires its
gate to run again.

The early blocker and derived `retiring` guard state are part of the current
retirement protocol. Historical records without this ordering are not rewritten
or treated as evidence that the blocker protected a retirement. Current source
review, conformance, and later runtime admission must establish the
protocol before dependent use.

This correction retains the public Rust proof test at SHA-256
`b091a58e3b790c0d88a8cbf2663551a8a15cc643a70009cdd3fd40f4087e9e43`,
and fixes the phase command at SHA-256
`b0294386ccb284fa351bc12c58cb4fcff5b997cb97f709b75aeea5087e819de1`.
The dependency checkpoint renewal of 2026-12-10 changed one line of that
block, the workspace lock digest it checks; the rest of the block is
unchanged.
Relative to its parent, the Rust error helper changes from full-chain traversal
to one immediate `source()` step. This source correction performs no Rust
execution and therefore establishes no emitted diagnostic. The proposal also
changes the controller, its completion validation, and the maintained
preparation procedure in the lifecycle guide, and the lifecycle checker.

## Conformance changes

The lifecycle checker maps the explicit `/var/tmp` parent into its synthetic
case tree. Its cases assert fixed-parent and owner authority, exact
acquisition-to-construction-to-executor transitions, overlay argv and ownership
records, foreign-target and unsafe receipt-destination rejection before engine
action, truthful current-call controller-stage and reset-attempt accounting,
durable unsafe-destination, evidence-read, reset, causal first-traversal,
conversion, and post-reset retention stops,
authenticated successor and terminal markers, and an exact completed
retirement. For interrupted successor-marker writing, mode setting,
authentication, and final transition validation, its cases assert that each
retains an unready successor that rejects validation, controller use,
retirement, and later allocation without a call to the checker's synthetic
Podman adapter. The mutation
controls for wrong status, incorrect attempt, missing stop or successor
markers, a removed first-traversal guard, removal of the transition-commit
boundary, and publication ahead of final-transition validation each expect
their own failure status.
The checker fails if a production engine or helper path survives adaptation.

The lifecycle checker's output includes a retirement correspondence list. It
is a hand-kept, non-exhaustive map from each retirement step to some of the
lifecycle cases and mutation controls that exercise it; a row does not list
every such case. No check reads or compares the retirement table, the guide's
prose, or the order of the list's rows. The protocol's order is exercised by
cases and controls instead:

- Each early blocker-publication failure runs under a fresh receipt root and
  must leave the synthetic Podman adapter's call count unchanged, with no
  retirement directory and
  no evidence copy. A mutation control that moves blocker publication after the
  evidence copy expects its own failure status.
- Direct calls to the private reset entry must be rejected with status 125 and
  no added call to the synthetic Podman adapter for a non-reset action, an
  unsafe blocker path, a
  retired state, a fabricated blocker, a blocker with the wrong reason, and the
  state an early publication failure leaves. A removal control for each of the
  entry's four admission predicates expects its own failure status.
- A causal control removes the blocker before the first protected operation.

The checker states these assertions in its source. It has not been run
against this proposal.

## Threat-model impact

Native overlay adds mount-backed graph state and makes cleanup correctness part
of the proof boundary. The relevant failure modes and controls are:

- Partial retirement publication: the state-local blocker closes ordinary use
  before later fallible retirement work. The private exception requires the
  authenticated marker/record pair and one fixed reset action; a failure while
  retiring preserves the blocker, and removal follows validated completion.

- Accidental or foreign deletion: exact canonical owner/store/state bindings,
  a read-only ownership record, and rejection of symlinks or default stores
  keep retirement within the task directory.
- Stale path or receipt reuse: a store must be absent before preparation; each
  construction or executor ownership record binds the immediate predecessor's
  retirement path and digest, and the predecessor's completed successor marker
  binds that record and exact replacement path before the new ownership record
  becomes usable.
- Overlay mount or path substitution: every engine call fixes `overlay`, root,
  runroot, runtime, conmon, and configuration paths, and a controller call
  verifies the pinned network helper's digest before its first engine call;
  admission must observe OCI config, shared-memory, and conmon paths inside the
  owned state.
- Cleanup failure: the controller records whether reset ran and whether
  inventory completed, emits `reconciliation-required`, and preserves the
  state rather than claiming retirement or an empty inventory.
- Premature cleanup or excessive retention: retirement requires a retained
  evidence digest, so snapshots precede cleanup; acquisition and construction
  cannot outlive their successor transition, while the executor remains only
  through the admitted phase sequence and final evidence capture.

Residual risk remains until a real rootless overlay admission demonstrates the
host behavior and an independent review accepts the rebound facts. This
proposal does not claim that observation.
