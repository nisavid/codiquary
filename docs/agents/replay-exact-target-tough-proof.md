# Prepare and replay the disposable Tough exact-target proof

This is the single procedure for preparing and replaying the public,
synthetic Tough `exact-target-v1` proof. The proof workstream produces and
maintains it. Its immediate consumers are the final Linux x86_64 and
GitHub-hosted macOS arm64 evidence runs. A later genesis workstream may consume
only a reviewed proof revision and evidence bound to that revision.

This procedure does not adopt a production dependency, qualify a platform,
authorize a release, or grant installation or execution authority. It is
currently incomplete. [Open weaknesses](#open-weaknesses) names the steps that
must not run yet. Beyond those, stop after the dependency checkpoint until the
executor source/input bundle, built OCI identity, admission observations, and
all evidence they affect have a clean renewed review. The final replay commands are
recorded now so later evidence cannot silently choose a different method, but
they are not authorized to run against this foundation revision.

[ADR 0003](../adr/0003-use-bounded-overlay-stores-for-the-disposable-tough-proof.md)
selects native overlay with root and runroot under `/var/tmp`. The documented
host compatibility inputs do not establish that rootless overlay works on the
selected runtime. A maintainer-approved harmless admission must observe that
behavior before any proof phase or current-executor rebinding. There is no VFS
or fuse-overlayfs fallback.

The public Rust test is fixed at SHA-256
`b091a58e3b790c0d88a8cbf2663551a8a15cc643a70009cdd3fd40f4087e9e43`,
and the phase command (the fenced `sh` block whose first line is
`CQ_PHASE=exact-match-red`) is fixed at SHA-256
`b0294386ccb284fa351bc12c58cb4fcff5b997cb97f709b75aeea5087e819de1`.
Relative to its parent, the Rust error helper changes from traversing the full
error chain to reading one immediate `source()` step. No Rust execution in this
source correction establishes the emitted diagnostic.

## Open weaknesses

A security review confirmed the numbered weaknesses below. Each one listed here
is still open. Repair each before the step it is listed under, and all of them
before the proof's test is ever run. The numbers are fixed: they match the
[owed-work comment](https://github.com/nisavid/codiquary/issues/26#issuecomment-8091922785),
which gives the detail and lists the smaller repairs that are also owed, with
their own deadlines.

**Do not run any command block in the [Dependency checkpoint](#dependency-checkpoint)
section**, including a renewal and the hosted macOS confirmation, until a
security review confirms that all the repairs owed before that step are done.

**Do not call the container engine**, for any purpose, until these and every
other repair that the comment lists before an engine call are made:

- **(2)** Most Python helpers on the host run without isolated mode (`-I`). A
  helper started from a directory that a container wrote to could import a file
  planted there.
- **(3)** The executor's seccomp profile allows namespace, mount, and tracing
  calls. Replacing the profile needs its own ADR and the maintainer's answer
  first.
- **(4)** The acquisition and construction containers keep their default
  capabilities and name no seccomp profile, and construction does not forbid new
  privileges.
- **(5)** The executor has no memory, CPU, disk, or time bound, and file sizes
  are not checked before a step's output is hashed.
- **(6)** The executor mounts the live checkout, so code in the container can
  read ignored files and `.git`.
- **Retirement gap**, which is not one of the numbered weaknesses: when two
  retirement calls for one store overlap, the late call can create its marker
  just after the other has finished. While that marker exists, a check fails
  although the store is retired. A successor store whose preparation fails this
  way stays unready, and if the late call is killed, the marker stays until it
  is reconciled. All of this fails closed.

A change that repairs an item removes it from this section.

## Public inputs and prerequisites

Prepare one public-source directory with this relative layout:

```text
github-awslabs-tough/98d8eb8b2ce63515d9b4981c938ef6453c5b5771.tar.gz
crate-sequoia-openpgp/sequoia-openpgp-2.4.1.crate
```

`proofs/exact-target-tough/source-archives.sha256` binds both archives. The
Tough archive comes from
<https://codeload.github.com/awslabs/tough/tar.gz/98d8eb8b2ce63515d9b4981c938ef6453c5b5771>.
The Sequoia archive comes from
<https://crates.io/api/v1/crates/sequoia-openpgp/2.4.1/download>.
Acquisition is a separate coordinator-owned step. It may use the network;
source preparation and final replay may not.

Use Rust and Cargo 1.98.1, Python 3.11 or newer, `bash` 4.1 or newer, `git`,
`patch`, `tar`, `sha256sum`, and `sha512sum`. Before 4.1, bash does not apply
`set -e` to a false `[[ … ]]`, so a failed check would not stop a block. The
system bash on the GitHub-hosted macOS runner is 3.2.57, so run the hosted
block with a newer one. Each host step runs `prepare-sources.sh` with a cleared
environment, so the script finds `bash` and its other tools only on the `PATH`
that the step gives it: `/usr/bin:/bin` on Linux, and `CQ_PREPARE_PATH` on
macOS.
Execution also requires declared C and C++ compilers, linker,
archiver, indexer, CMake and its generator, make, Perl, libclang, and the
platform SDK. Use a fresh, task-owned Cargo home for each acquisition or
execution phase. Do not expose credential-bearing environment values in
evidence.

## Dependency checkpoint

Check [Open weaknesses](#open-weaknesses) before you run any block in this
section.

Only the coordinator runs this stage. It resolves and fetches public Cargo
inputs, but it must not build or run build scripts, proc macros, libraries,
fixture authors, or tests.

Start the checkpoint block, the hosted macOS block, and the block under
[Restore the Linux Cargo resolution home](#restore-the-linux-cargo-resolution-home)
each from a clean shell. A block's own commands, such as `git` and `sha256sum`,
use that shell's functions, `PATH`, and `GIT_*` variables, and no block checks
them.

Run the checkpoint block, a renewal, and the hosted macOS block only in a fresh
clone of the reviewed commit, and make a new clone for each run. `git status`
alone does not show that a checkout is fresh: index flags, exclude files, and
settings can hide a change from it, and it leaves out ignored files such as an
old `target/`, where Cargo keeps answers it had from rustc. So the block also
compares the checkout with the commit itself, and stops if a tracked file
differs or if Git lists any other file or directory, ignored or not. It does not
examine what is inside `.git`. Git also lists no other entry of that name, no
FIFO or socket, and nothing in a directory that it cannot read.

From the repository root, set fresh task-owned input, Cargo-cache, Cargo
working, and evidence directories, all outside the checkout, and set
`CQ_CHECKPOINT_BASE`. It names the clean reviewed commit this checkpoint
resolves from, by full commit ID, and the block records it in
`checkpoint-base.txt` in the evidence directory. The block also lists there, in
`prepare-tools.txt`, the main tools that `prepare-sources.sh` uses and the
version of bash. `CQ_REVISION` in later steps is a separate setting. In each of
those steps it names the revision the step runs at, which holds the locks this
checkpoint writes.

Set `CQ_CARGO_BIN` and `CQ_RUSTC_BIN` to the absolute paths of the direct Rust
1.98.1 binaries: the files `cargo` and `rustc` in the `bin` directory of the
installed 1.98.1 toolchain, not rustup's proxies of the same names. This step
installs no toolchain. The block tests that each path is a regular executable
file and not a symbolic link, which does not prove that it is a direct binary.

Give `CQ_CARGO_HOME` and `CQ_CARGO_WORK` as absolute paths. `CQ_CARGO_HOME`
must be new or empty, because Cargo reuses a source that an earlier run
unpacked there without hashing its files again. `CQ_CARGO_WORK` is an existing,
empty directory with no `.cargo/config`, `.cargo/config.toml`,
`rust-toolchain`, or `rust-toolchain.toml` in any directory above it. That
rules out the checkout, which has two of these files, and a home directory that
has a `.cargo/config.toml`.

The block runs every rustc and Cargo command through `cq_isolated`: from
`CQ_CARGO_WORK`, with a cleared environment. Each command receives only `HOME`
(that same directory), `CARGO_HOME`, `RUSTC`, a `PATH` made of the Cargo
binary's directory, `/usr/bin`, and `/bin`, and two fixed settings that restate
Cargo's defaults. No proxy, certificate, locale, or rustup variable of the
caller reaches them. That is true only of variables: when Cargo has no
`http.proxy` of its own it uses Git's, and `/etc/gitconfig` is still read.

Before each command, `cq_isolated` stops if one of those four files is in the
working directory or above it, if the Cargo home holds a configuration or
credentials file, or if any directory above the proof, other than the repository
root, holds a `Cargo.toml`, because Cargo looks for a workspace root upward from
the manifest.

Cargo looks for configuration from its working directory, so it does not read
the repository's `.cargo/config.toml`, which sets offline mode.
`--config net.offline=false` therefore only restates Cargo's default, and the
`--offline` flag alone makes the metadata and tree commands offline. Then run:

```sh
set -euo pipefail
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_INPUTS=${CQ_INPUTS:?set CQ_INPUTS to the public-source directory}
CQ_CARGO_HOME=${CQ_CARGO_HOME:?set CQ_CARGO_HOME to a fresh task-owned Cargo home}
CQ_CARGO_WORK=${CQ_CARGO_WORK:?set CQ_CARGO_WORK to a fresh task-owned Cargo working directory}
CQ_EVIDENCE=${CQ_EVIDENCE:?set CQ_EVIDENCE to a fresh task-owned output directory}
CQ_CHECKPOINT_BASE=${CQ_CHECKPOINT_BASE:?set the commit this checkpoint resolves from}
CQ_CARGO_BIN=${CQ_CARGO_BIN:?set the direct Cargo 1.98.1 executable}
CQ_RUSTC_BIN=${CQ_RUSTC_BIN:?set the direct rustc 1.98.1 executable}

[[ "$CQ_CARGO_HOME" = /* && "$CQ_CARGO_WORK" = /* && \
  "$CQ_CARGO_BIN" = /* && "$CQ_RUSTC_BIN" = /* ]]
test -f "$CQ_CARGO_BIN"
test ! -L "$CQ_CARGO_BIN"
test -x "$CQ_CARGO_BIN"
test -f "$CQ_RUSTC_BIN"
test ! -L "$CQ_RUSTC_BIN"
test -x "$CQ_RUSTC_BIN"
test -d "$CQ_CARGO_WORK"
mkdir -p "$CQ_CARGO_HOME"
for cq_directory in "$CQ_CARGO_HOME" "$CQ_CARGO_WORK"; do
  cq_listing=$(ls -A "$cq_directory/")
  if test -n "$cq_listing"; then
    echo "Not empty: $cq_directory" >&2
    exit 1
  fi
done

# Run one rustc or Cargo command from CQ_CARGO_WORK with a cleared
# environment. Cargo reads configuration from its working directory and from
# every directory above it, and looks for a workspace root above the manifest,
# so stop if either is there.
cq_isolated() (
  cd "$CQ_CARGO_WORK" || exit 1
  cq_directory=$(pwd -P) || exit 1
  while :; do
    for cq_name in .cargo/config .cargo/config.toml \
        rust-toolchain rust-toolchain.toml; do
      if test -e "$cq_directory/$cq_name" \
          || test -L "$cq_directory/$cq_name"; then
        echo "Cargo configuration or toolchain file: $cq_directory/$cq_name" >&2
        exit 1
      fi
    done
    test "$cq_directory" != / || break
    cq_directory=$(dirname "$cq_directory")
  done
  for cq_name in config config.toml credentials credentials.toml; do
    if test -e "$CQ_CARGO_HOME/$cq_name" \
        || test -L "$CQ_CARGO_HOME/$cq_name"; then
      echo "Cargo home holds $cq_name" >&2
      exit 1
    fi
  done
  cq_directory=$(dirname "$CQ_PROOF")
  while :; do
    if test "$cq_directory" != "$CQ_REPO" \
        && { test -e "$cq_directory/Cargo.toml" \
          || test -L "$cq_directory/Cargo.toml"; }; then
      echo "Cargo.toml above the proof: $cq_directory/Cargo.toml" >&2
      exit 1
    fi
    test "$cq_directory" != / || break
    cq_directory=$(dirname "$cq_directory")
  done
  exec /usr/bin/env -i \
    "HOME=$CQ_CARGO_WORK" \
    "CARGO_HOME=$CQ_CARGO_HOME" \
    CARGO_NET_GIT_FETCH_WITH_CLI=false \
    CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse \
    "RUSTC=$CQ_RUSTC_BIN" \
    "PATH=$(dirname "$CQ_CARGO_BIN"):/usr/bin:/bin" \
    "$@"
)
cq_cargo() { cq_isolated "$CQ_CARGO_BIN" "$@"; }
cq_rustc() { cq_isolated "$CQ_RUSTC_BIN" "$@"; }

case "$(cq_rustc --version)" in
  "rustc 1.98.1 "*) ;;
  *) echo "Rust 1.98.1 is required" >&2; exit 1 ;;
esac
case "$(cq_cargo --version)" in
  "cargo 1.98.1 "*) ;;
  *) echo "Cargo 1.98.1 is required" >&2; exit 1 ;;
esac

test "$(git rev-parse HEAD)" = "$CQ_CHECKPOINT_BASE"
cq_status=$(git status --porcelain=v1 --untracked-files=all)
test -z "$cq_status"
# Index flags, exclude files, attributes, and settings can hide a difference
# from git status, so compare again through an empty temporary repository that
# has none of them.
cq_extra=$(
  set -e
  cq_compare=$(mktemp -d)
  trap 'rm -rf -- "$cq_compare"' EXIT
  trap 'exit 129' HUP INT TERM
  cq_objects=$(git rev-parse --path-format=absolute --git-path objects)
  cq_git() {
    /usr/bin/env -i "PATH=$PATH" GIT_CONFIG_NOSYSTEM=1 GIT_ATTR_NOSYSTEM=1 \
      "GIT_DIR=$cq_compare" "GIT_WORK_TREE=$CQ_REPO" \
      "GIT_OBJECT_DIRECTORY=$cq_objects" git -C "$CQ_REPO" "$@"
  }
  cq_git init -q
  mkdir -p "$cq_compare/info"
  echo '* -text -ident !working-tree-encoding' >"$cq_compare/info/attributes"
  cq_git read-tree "$(git rev-parse HEAD)"
  cq_git ls-files --modified --others --directory
)
if test -n "$cq_extra"; then
  printf '%s\n' "Not a fresh clone of the commit:" "$cq_extra" >&2
  exit 1
fi
printf '%s\n' "$CQ_CHECKPOINT_BASE" >"$CQ_EVIDENCE/checkpoint-base.txt"
/usr/bin/env -i PATH=/usr/bin:/bin bash --norc -c 'type -P bash python3 tar patch \
  find sed grep sha256sum && echo "$BASH_VERSION"' >"$CQ_EVIDENCE/prepare-tools.txt"
(cd "$CQ_INPUTS" && sha256sum -c "$CQ_PROOF/source-archives.sha256")
/usr/bin/env -i PATH=/usr/bin:/bin \
  bash "$CQ_PROOF/scripts/prepare-sources.sh" \
  --dependency-checkpoint "$CQ_INPUTS" "$CQ_PROOF/.work/tough"

cq_rustc -Vv >"$CQ_EVIDENCE/rustc.txt"
cq_cargo -Vv >"$CQ_EVIDENCE/cargo.txt"
sha256sum "$CQ_PROOF/.work/tough/.codiquary-prepared-tree" \
  >"$CQ_EVIDENCE/dependency-tree.sha256"

mkdir -p "$CQ_PROOF/locks"
cq_cargo generate-lockfile \
  --manifest-path "$CQ_PROOF/Cargo.toml" \
  --config net.offline=false
cq_cargo generate-lockfile \
  --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --config net.offline=false
cp "$CQ_PROOF/.work/tough/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock"

cq_cargo fetch --manifest-path "$CQ_PROOF/Cargo.toml" --locked \
  --target x86_64-unknown-linux-gnu --config net.offline=false
cq_cargo fetch --manifest-path "$CQ_PROOF/Cargo.toml" --locked \
  --target aarch64-apple-darwin --config net.offline=false
cq_cargo fetch --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" --locked \
  --target x86_64-unknown-linux-gnu --config net.offline=false
cq_cargo fetch --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" --locked \
  --target aarch64-apple-darwin --config net.offline=false

for target in x86_64-unknown-linux-gnu aarch64-apple-darwin; do
  cq_cargo metadata --manifest-path "$CQ_PROOF/Cargo.toml" \
    --locked --offline --format-version 1 --filter-platform "$target" \
    >"$CQ_EVIDENCE/linux-generated-proof-metadata-$target.json"
  cq_cargo metadata --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
    --locked --offline --format-version 1 --filter-platform "$target" \
    >"$CQ_EVIDENCE/linux-generated-tough-workspace-metadata-$target.json"
  cq_cargo tree --manifest-path "$CQ_PROOF/Cargo.toml" \
    --locked --offline --target "$target" -e features \
    >"$CQ_EVIDENCE/linux-generated-proof-features-$target.txt"
  cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
    --locked --offline --target "$target" -e features \
    >"$CQ_EVIDENCE/linux-generated-tough-workspace-features-$target.txt"
  cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" -e features \
    >"$CQ_EVIDENCE/linux-generated-tough-package-features-$target.txt"
  cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" \
    -e normal,build,dev --no-dedupe --prefix depth \
    >"$CQ_EVIDENCE/linux-generated-tough-package-reachability-$target.txt"
  cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" \
    -e normal,build,dev --no-dedupe --prefix none --format '{p}' \
    | sed '/^\[/d' | LC_ALL=C sort -u \
    >"$CQ_EVIDENCE/linux-generated-tough-package-coordinates-$target.txt"
done

sha256sum "$CQ_PROOF/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  >"$CQ_EVIDENCE/locks.sha256"
```

Keep this clone until both locks are committed from it, because the evidence
holds only their digests. If either lock changed, the same commit also holds
this guide's pins, re-derived as described for a renewal below. For the hosted
macOS run, `CQ_REVISION` then names that commit, once it is reviewed.

A renewal replaces the checkpoint when one locked input must move, for
example to take a security fix. It voids the previous checkpoint and every
piece of evidence that depends on either lock. Run the block above with its
lock commands, from `mkdir -p "$CQ_PROOF/locks"` through the copy into
`locks/`, replaced by a targeted update of the one package in each root. For a
renewal, `CQ_CHECKPOINT_BASE` names the clean reviewed commit that holds the
locks the renewal starts from. Both renewal blocks below call `cq_cargo`, which
the block above defines before its lock commands, so run them in the shell that
ran that part of it. Install the committed workspace lock, update the workspace
root first, and copy the result back:

```sh
CQ_PACKAGE=${CQ_PACKAGE:?set CQ_PACKAGE to the one package to move}
cp "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  "$CQ_PROOF/.work/tough/Cargo.lock"
cq_cargo update --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  -p "$CQ_PACKAGE" --config net.offline=false
cp "$CQ_PROOF/.work/tough/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock"
```

Stop after this block. Cargo's output includes an `Updating` line that names
the package with its old and new versions, such as
`Updating rustls v0.23.45 -> v0.23.48`. Set `CQ_VERSION` to the new version
without its leading `v` (`0.23.48` in that example), then run this block in
the same shell. It gives the proof root that exact version, then fails unless
the package's entry at that version (its `name`, `version`, `source`, and
`checksum` lines) is identical in `$CQ_PROOF/Cargo.lock` and
`$CQ_PROOF/locks/tough-workspace.Cargo.lock`:

```sh
CQ_VERSION=${CQ_VERSION:?set CQ_VERSION to the new version without its v}
cq_cargo update --manifest-path "$CQ_PROOF/Cargo.toml" \
  -p "$CQ_PACKAGE" --precise "$CQ_VERSION" --config net.offline=false
cq_lock_entry() {
  awk -v name="name = \"$CQ_PACKAGE\"" \
    -v version="version = \"$CQ_VERSION\"" '
    BEGIN { RS = "" }
    { split($0, line, "\n") }
    line[2] == name && line[3] == version {
      for (i = 2; line[i] ~ /^(name|version|source|checksum) = /; i++)
        print line[i]
    }' "$1"
}
cq_entry=$(cq_lock_entry "$CQ_PROOF/Cargo.lock")
if test -z "$cq_entry" || test "$cq_entry" != \
  "$(cq_lock_entry "$CQ_PROOF/locks/tough-workspace.Cargo.lock")"; then
  echo "$CQ_PACKAGE $CQ_VERSION differs between the two locks" >&2; exit 1
fi
```

Everything after the lock commands runs unchanged in that block. A targeted
update moves the named package and whatever Cargo must move with it, and it
can re-resolve other entries or dependency edges. Diff each lock against the
previous checkpoint, account for every changed entry (version, checksum, or
dependency edge) before the freeze, and stop on any change that cannot be
explained. The update establishes yank status only for a version new to the
workspace lock, meaning a `name` and `version` pair present in the newly
committed `$CQ_PROOF/locks/tough-workspace.Cargo.lock` and absent from it as
previously committed; the proof root's `--precise` entry at that same version
shares that status. It does not re-establish the yank status of any other entry
in either lock, whether unchanged, changed only in a dependency edge, or an
already-locked version that another entry's edge now reaches; record that limit
with the renewal, in the pull request and the checkpoint freeze. A renewal also
re-derives this guide's pins. Each old lock digest is the SHA-256 of all the
bytes of one lock file, `$CQ_PROOF/Cargo.lock` or
`$CQ_PROOF/locks/tough-workspace.Cargo.lock`, as previously committed; replace
every literal of it in this guide with the SHA-256 of all the bytes of the same
file as newly committed. Then recompute the phase command's SHA-256 and update
it where this guide states it and in ADR 0003. The phase command is the fenced
`sh` block whose first line is `CQ_PHASE=exact-match-red`; it checks the
workspace lock digest. Its SHA-256 is taken over the lines between its opening
and closing fences, fences excluded, each line ending in a newline. Confirm
that the controller block did not change. It is the fenced `sh` block whose
first line begins with `CQ_PODMAN_SHA256`. Its SHA-256 is taken over the bytes
from the start of that first line up to, but not including, the newline that
ends the block's last line, and must still equal
`bcead61e91fbfc5ffd447b8d35befe39ce59b2019e62de4841f9ca43d26fe011`, the
reviewed final controller hash in
`proofs/exact-target-tough/scripts/check-replay-lifecycle.py`. That span
differs from the phase command's only by that final newline. Also confirm
that neither old lock digest nor the old phase-command hash occurs anywhere
in the tree. The renewal of 2026-12-10 moved rustls from 0.23.45 to 0.23.48 in
both locks, past four GitHub advisories against 0.23.45; rustls 0.23.48 was the
only version new to the workspace lock. In the workspace lock it also
re-pointed the getrandom dependency of tempfile 3.27.0 from 0.4.3 to 0.3.4;
tempfile kept its locked version, and both getrandom versions were already
locked, so the yank status of getrandom 0.3.4 and tempfile 3.27.0 was not
re-established. A worker ran it on the coordinator's commission. The
coordinator must review and freeze its outputs before any compilation, and the
security-boundary review over the renewed locks is owed before dependent
replay.

Resolve the locks only once per checkpoint. After the coordinator freezes
those exact files, confirm the actual hosted macOS arm64 graph without
regenerating either lock.
In a fresh clone of the frozen revision on the hosted macOS machine, set a fresh
public-source directory, Cargo home, Cargo working directory, and evidence
directory, all outside the checkout. `CQ_CARGO_BIN`, `CQ_RUSTC_BIN`,
`CQ_CARGO_HOME`, and `CQ_CARGO_WORK` follow the same rules as in the Linux
block above, and `cq_isolated` is the same function with the same limits. Set
`CQ_PREPARE_PATH` to the absolute directories, separated by colons, where
`prepare-sources.sh` is to find its tools; the first `bash` in them must also
be 4.1 or newer. Include the system directories, `/usr/bin` and `/bin`, because
the script also needs ordinary commands that the block does not check. The block
checks for the main tools, lists them and that bash's version in
`prepare-tools.txt`, and records `CQ_REVISION` in `checkpoint-revision.txt`,
both in the evidence directory. Then run:

```sh
set -euo pipefail
case "$BASH_VERSION" in
  [1-3].* | 4.0.*) echo "Run this block with bash 4.1 or newer" >&2; exit 1 ;;
esac
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_INPUTS=${CQ_INPUTS:?set CQ_INPUTS to the public-source directory}
CQ_CARGO_HOME=${CQ_CARGO_HOME:?set CQ_CARGO_HOME to a fresh task-owned Cargo home}
CQ_CARGO_WORK=${CQ_CARGO_WORK:?set CQ_CARGO_WORK to a fresh task-owned Cargo working directory}
CQ_EVIDENCE=${CQ_EVIDENCE:?set CQ_EVIDENCE to a fresh task-owned output directory}
CQ_REVISION=${CQ_REVISION:?set CQ_REVISION to the frozen dependency-checkpoint revision}
CQ_PREPARE_PATH=${CQ_PREPARE_PATH:?set the directories that hold the tools for prepare-sources.sh}
CQ_CARGO_BIN=${CQ_CARGO_BIN:?set the direct Cargo 1.98.1 executable}
CQ_RUSTC_BIN=${CQ_RUSTC_BIN:?set the direct rustc 1.98.1 executable}

[[ "$CQ_CARGO_HOME" = /* && "$CQ_CARGO_WORK" = /* && \
  "$CQ_CARGO_BIN" = /* && "$CQ_RUSTC_BIN" = /* ]]
[[ "$CQ_PREPARE_PATH" = /* && "$CQ_PREPARE_PATH" != *:[!/]* && \
  "$CQ_PREPARE_PATH" != *: ]]
test -f "$CQ_CARGO_BIN"
test ! -L "$CQ_CARGO_BIN"
test -x "$CQ_CARGO_BIN"
test -f "$CQ_RUSTC_BIN"
test ! -L "$CQ_RUSTC_BIN"
test -x "$CQ_RUSTC_BIN"
test -d "$CQ_CARGO_WORK"
mkdir -p "$CQ_CARGO_HOME"
for cq_directory in "$CQ_CARGO_HOME" "$CQ_CARGO_WORK"; do
  cq_listing=$(ls -A "$cq_directory/")
  if test -n "$cq_listing"; then
    echo "Not empty: $cq_directory" >&2
    exit 1
  fi
done

# Run one rustc or Cargo command from CQ_CARGO_WORK with a cleared
# environment. Cargo reads configuration from its working directory and from
# every directory above it, and looks for a workspace root above the manifest,
# so stop if either is there.
cq_isolated() (
  cd "$CQ_CARGO_WORK" || exit 1
  cq_directory=$(pwd -P) || exit 1
  while :; do
    for cq_name in .cargo/config .cargo/config.toml \
        rust-toolchain rust-toolchain.toml; do
      if test -e "$cq_directory/$cq_name" \
          || test -L "$cq_directory/$cq_name"; then
        echo "Cargo configuration or toolchain file: $cq_directory/$cq_name" >&2
        exit 1
      fi
    done
    test "$cq_directory" != / || break
    cq_directory=$(dirname "$cq_directory")
  done
  for cq_name in config config.toml credentials credentials.toml; do
    if test -e "$CQ_CARGO_HOME/$cq_name" \
        || test -L "$CQ_CARGO_HOME/$cq_name"; then
      echo "Cargo home holds $cq_name" >&2
      exit 1
    fi
  done
  cq_directory=$(dirname "$CQ_PROOF")
  while :; do
    if test "$cq_directory" != "$CQ_REPO" \
        && { test -e "$cq_directory/Cargo.toml" \
          || test -L "$cq_directory/Cargo.toml"; }; then
      echo "Cargo.toml above the proof: $cq_directory/Cargo.toml" >&2
      exit 1
    fi
    test "$cq_directory" != / || break
    cq_directory=$(dirname "$cq_directory")
  done
  exec /usr/bin/env -i \
    "HOME=$CQ_CARGO_WORK" \
    "CARGO_HOME=$CQ_CARGO_HOME" \
    CARGO_NET_GIT_FETCH_WITH_CLI=false \
    CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse \
    "RUSTC=$CQ_RUSTC_BIN" \
    "PATH=$(dirname "$CQ_CARGO_BIN"):/usr/bin:/bin" \
    "$@"
)
cq_cargo() { cq_isolated "$CQ_CARGO_BIN" "$@"; }
cq_rustc() { cq_isolated "$CQ_RUSTC_BIN" "$@"; }

case "$(cq_rustc --version)" in
  "rustc 1.98.1 "*) ;;
  *) echo "Rust 1.98.1 is required" >&2; exit 1 ;;
esac
case "$(cq_cargo --version)" in
  "cargo 1.98.1 "*) ;;
  *) echo "Cargo 1.98.1 is required" >&2; exit 1 ;;
esac

test "$(git rev-parse HEAD)" = "$CQ_REVISION"
cq_status=$(git status --porcelain=v1 --untracked-files=all)
test -z "$cq_status"
# Index flags, exclude files, attributes, and settings can hide a difference
# from git status, so compare again through an empty temporary repository that
# has none of them.
cq_extra=$(
  set -e
  cq_compare=$(mktemp -d)
  trap 'rm -rf -- "$cq_compare"' EXIT
  trap 'exit 129' HUP INT TERM
  cq_objects=$(git rev-parse --path-format=absolute --git-path objects)
  cq_git() {
    /usr/bin/env -i "PATH=$PATH" GIT_CONFIG_NOSYSTEM=1 GIT_ATTR_NOSYSTEM=1 \
      "GIT_DIR=$cq_compare" "GIT_WORK_TREE=$CQ_REPO" \
      "GIT_OBJECT_DIRECTORY=$cq_objects" git -C "$CQ_REPO" "$@"
  }
  cq_git init -q
  mkdir -p "$cq_compare/info"
  echo '* -text -ident !working-tree-encoding' >"$cq_compare/info/attributes"
  cq_git read-tree "$(git rev-parse HEAD)"
  cq_git ls-files --modified --others --directory
)
if test -n "$cq_extra"; then
  printf '%s\n' "Not a fresh clone of the commit:" "$cq_extra" >&2
  exit 1
fi
printf '%s\n' "$CQ_REVISION" >"$CQ_EVIDENCE/checkpoint-revision.txt"
/usr/bin/env -i "PATH=$CQ_PREPARE_PATH" bash --norc -c \
  'type -P bash python3 tar patch find sed grep sha256sum \
    && echo "$BASH_VERSION" \
    && [[ $BASH_VERSION != [1-3].* && $BASH_VERSION != 4.0.* ]]' \
  >"$CQ_EVIDENCE/prepare-tools.txt" \
  || { echo "CQ_PREPARE_PATH lacks bash 4.1 or another tool" >&2; exit 1; }
(cd "$CQ_INPUTS" && sha256sum -c "$CQ_PROOF/source-archives.sha256")
/usr/bin/env -i "PATH=$CQ_PREPARE_PATH" \
  bash "$CQ_PROOF/scripts/prepare-sources.sh" \
  --dependency-checkpoint "$CQ_INPUTS" "$CQ_PROOF/.work/tough"
cp "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  "$CQ_PROOF/.work/tough/Cargo.lock"

cq_rustc -Vv >"$CQ_EVIDENCE/rustc.txt"
cq_cargo -Vv >"$CQ_EVIDENCE/cargo.txt"

cq_cargo fetch --manifest-path "$CQ_PROOF/Cargo.toml" --locked \
  --target aarch64-apple-darwin --config net.offline=false
cq_cargo fetch --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" --locked \
  --target aarch64-apple-darwin --config net.offline=false
cq_cargo metadata --manifest-path "$CQ_PROOF/Cargo.toml" \
  --locked --offline --format-version 1 \
  --filter-platform aarch64-apple-darwin \
  >"$CQ_EVIDENCE/hosted-macos-proof-metadata-aarch64-apple-darwin.json"
cq_cargo metadata --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --locked --offline --format-version 1 \
  --filter-platform aarch64-apple-darwin \
  >"$CQ_EVIDENCE/hosted-macos-tough-workspace-metadata-aarch64-apple-darwin.json"
cq_cargo tree --manifest-path "$CQ_PROOF/Cargo.toml" \
  --locked --offline --target aarch64-apple-darwin -e features \
  >"$CQ_EVIDENCE/hosted-macos-proof-features-aarch64-apple-darwin.txt"
cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --locked --offline --target aarch64-apple-darwin -e features \
  >"$CQ_EVIDENCE/hosted-macos-tough-workspace-features-aarch64-apple-darwin.txt"
cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --locked --offline -p tough --target aarch64-apple-darwin -e features \
  >"$CQ_EVIDENCE/hosted-macos-tough-package-features-aarch64-apple-darwin.txt"
cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --locked --offline -p tough --target aarch64-apple-darwin \
  -e normal,build,dev --no-dedupe --prefix depth \
  >"$CQ_EVIDENCE/hosted-macos-tough-package-reachability-aarch64-apple-darwin.txt"
cq_cargo tree --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" \
  --locked --offline -p tough --target aarch64-apple-darwin \
  -e normal,build,dev --no-dedupe --prefix none --format '{p}' \
  | sed '/^\[/d' | LC_ALL=C sort -u \
  >"$CQ_EVIDENCE/hosted-macos-tough-package-coordinates-aarch64-apple-darwin.txt"
sha256sum "$CQ_PROOF/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  "$CQ_PROOF/.work/tough/.codiquary-prepared-tree" \
  >"$CQ_EVIDENCE/source-and-locks.sha256"
```

The Linux-generated macOS-target receipts are cross-target resolution evidence,
not a hosted-macOS observation. The hosted block consumes the frozen locks
without regenerating them and records the actual host separately.

For every `tough` package coordinate receipt above, derive its reachable
build-script and proc-macro inventory from the matching target-filtered metadata.
Set the three paths to one matching observer and target, then run exactly:

```sh
CQ_METADATA=${CQ_METADATA:?set CQ_METADATA to the matching Tough workspace metadata}
CQ_COORDINATES=${CQ_COORDINATES:?set CQ_COORDINATES to the matching Tough package coordinates}
CQ_INVENTORY=${CQ_INVENTORY:?set CQ_INVENTORY to a new JSON output path}
python3 -I - "$CQ_METADATA" "$CQ_COORDINATES" "$CQ_INVENTORY" <<'PY'
import json
from pathlib import Path
import re
import sys

metadata_path = Path(sys.argv[1])
coordinates_path = Path(sys.argv[2])
output_path = Path(sys.argv[3])

metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
coordinates = [
    line.strip()
    for line in coordinates_path.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

packages = []
build_scripts = []
proc_macros = []
for coordinate in coordinates:
    match = re.match(r"^([A-Za-z0-9_.+-]+) v([^ ]+)", coordinate)
    if match is None:
        raise SystemExit(f"unrecognized cargo tree coordinate: {coordinate}")
    name, version = match.groups()
    candidates = [
        package
        for package in metadata["packages"]
        if package["name"] == name and package["version"] == version
    ]
    if len(candidates) != 1:
        raise SystemExit(
            f"coordinate is not unique in metadata: {coordinate} ({len(candidates)} matches)"
        )
    package = candidates[0]
    identity = {
        "checksum": package.get("checksum"),
        "license": package.get("license"),
        "name": name,
        "source": package.get("source"),
        "version": version,
    }
    packages.append(identity)
    for target in package["targets"]:
        target_record = {
            "crate_types": target["crate_types"],
            "kind": target["kind"],
            "package": identity,
            "target": target["name"],
        }
        if "custom-build" in target["kind"]:
            build_scripts.append(target_record)
        if "proc-macro" in target["kind"]:
            proc_macros.append(target_record)

payload = {
    "build_scripts": sorted(
        build_scripts,
        key=lambda item: (item["package"]["name"], item["package"]["version"], item["target"]),
    ),
    "package_coordinates": sorted(
        packages,
        key=lambda item: (item["name"], item["version"], item["source"] or ""),
    ),
    "proc_macros": sorted(
        proc_macros,
        key=lambda item: (item["package"]["name"], item["package"]["version"], item["target"]),
    ),
}
output_path.write_text(
    json.dumps(payload, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
PY
```

The feature receipt is the exact `-p tough` feature graph. The reachability
receipt retains normal, build, and development edges without deduplication. The
coordinate and derived JSON receipts identify every package reachable from the
`-p tough` selection and every Cargo build-script or proc-macro target of
those packages. They do not cover a package that only the proof root reaches.
The proof root resolves against its own lock and has direct dependencies of
its own, and only the `proof-metadata` and `proof-features` receipts record
its graph. Workspace metadata and
workspace-wide feature trees remain separate resolution evidence and cannot
substitute for those selected-package receipts.

After every graph and derived inventory for one observer is complete, bind all
of its files with:

```sh
(
  cd "$CQ_EVIDENCE"
  find . -maxdepth 1 -type f ! -name dependency-evidence.sha256 -print \
    | LC_ALL=C sort \
    | while IFS= read -r path; do sha256sum "$path"; done \
    >dependency-evidence.sha256
)
```

Before any compilation or execution, review and freeze all of those outputs.
Require exactly Tough 0.24.0 from the prepared local path, Sequoia OpenPGP
2.4.1 with `crypto-openssl` and no other Sequoia crypto backend, one
`openssl-sys` path to one exact `openssl-src` version, no unexpected source or
platform-specific graph change, and a complete build-script/proc-macro and
license inventory. The derived inventory is complete only for the `-p tough`
selection. For each observer and target, the freeze review therefore compares
the `proof-metadata` and `proof-features` receipts with that inventory and
records every package reachable only from the proof root, with its license and
each of its build-script and proc-macro targets. The inventory requirement is
met only with that record. A missing, yanked, unavailable, unexpected, or
unreviewed input stops the work; do not substitute it.

The local OpenSSL executable and `pkg-config` result do not satisfy this gate.
The vendored Cargo graph must select OpenSSL 3.5 or newer, and later runtime
evidence must report and enforce that version.

## Linux executor source and admission

Linux execution uses a proof-only OCI image derived from
`docker.io/library/rust@sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d`,
the `linux/amd64` platform manifest observed for Rust `1.98.1-bookworm`.
The upstream image metadata proves the platform, Rust version, and its
`buildpack-deps:bookworm` ancestry. It does not prove that CMake, one usable
libclang, Python 3.11 or newer, route inspection, rustfmt, or Clippy is present,
so the upstream image is not itself an admitted executor.

The derivative is declared only by
`proofs/exact-target-tough/executor/Containerfile` and
`proofs/exact-target-tough/executor/inputs.sha256`. The input manifest must bind
the upstream platform manifest, config, fixed Dockerfile, every added Debian
package archive, and the Rust 1.98.1 rustfmt and Clippy component archives. The
recipe must install only those held bytes, expose one exact libclang file at
`/opt/codiquary/lib/libclang.so`, and perform no network access. A build from an
incomplete manifest is invalid.

The frozen Debian acquisition used `apt-get --download-only --assume-yes`
because its stdin was closed. Its Rust checksum inventory excluded
`inputs.sha256` itself and then verified the completed manifest. The build
rechecks those corrected nested manifests before installing anything. It uses
`--assume-yes --no-download` with all 19 local Debian archives and runs the
standard component installers from the two held Rust archives with
`--disable-ldconfig`.

The derivative records its sorted raw rust-installer ledger at
`/opt/codiquary/executor/rust-installer-components.txt`. This ledger supports
direct-toolchain execution; it is not a rustup-mediated component inventory.
The acquisition-time `base-rust-components.txt` remains the rustup observation
of the unmodified base image.

Every native OCI action crosses one controller interface. It verifies the
reviewed Podman, crun, conmon, and pasta bytes immediately before each action,
selects `/usr/bin/crun` and `/usr/bin/conmon` through Podman's shared global
option array, records their versions and the exact argv, and writes the result
to a new receipt directory under the absolute, existing receipt root its
caller names. Store retirement separately requires its receipt root to be
canonical, owned by the invoking UID, mode 0700, and outside the store's root
and runroot. Podman's [`--conmon` global
option](https://docs.podman.io/en/v6.1.0/markdown/podman.1.html)
selects the conmon binary instead of the configured default. Each fresh
controller state contains explicit empty `containers.conf` and `mounts.conf`
files under its read-only configuration root plus a task-owned empty hooks
directory. The controller requires rootless Podman, selects the empty
`containers.conf` through `CONTAINERS_CONF` in its scrubbed environment, passes
the empty directory through global `--hooks-dir`, and verifies both files and
hook-directory closure before and after every action. Rootless Podman 6.1.0
does not read the `mounts.conf` under that configuration root. It looks for its
user file at `.config/containers/mounts.conf` under `HOME`, which the
controller sets to the state's `home` directory, and the controller neither
creates nor checks a file at that path. Without that file, Podman uses the
first of `/etc/containers/mounts.conf` and
`/usr/share/containers/mounts.conf` that exists, so those two system files
remain ambient host inputs. Executor admission refuses a mount that either
file adds at any destination other than `/etc/hostname`, `/etc/resolv.conf`,
and `/run/.containerenv`. At those three runtime-state destinations it admits
a bind of any regular file under the task's Podman root or runroot. By reading
of the Podman 6.1.0 and container-libs `common/v0.69.1` sources, not by
observation, Podman binds a `mounts.conf` entry from a copy that it makes
under the container's run directory, which lies under the runroot, and such an
entry can arrive at the first two of those destinations. The acquisition and
construction containers have no check that refuses a mount either file adds.
`CONTAINERS_CONF` prevents ambient
container defaults from contributing another mount, and Podman never discovers
hooks from a built-in host directory. When an action consumes a reviewed
external input, the
controller also hashes that input before and after the call and records both
checks. Podman's version receipt uses the same scrubbed environment,
task-owned state, storage configuration, runtime selection, configuration
files, and hook directory as the action it precedes. The controller
never changes the caller's shell options. Each store uses native overlay with
an explicit root and runroot beneath
`/var/tmp/codiquary-exact-target-tough/<storage-owner>/<store>`. A mode-0400
version-2 ownership record binds that canonical path, root, runroot, driver,
task owner, store name, rootless UID, and, for construction or executor, the
immediate predecessor retirement path and digest before any engine call.
Acquisition has null predecessor fields. A home-backed path, VFS
driver, foreign owner or store, symlinked path, retired marker, or unresolved
retirement stops before the engine boundary. That directory is local review
evidence: it can contain host paths and must never be mounted into a container
or published. Public evidence uses the container-only mount projection emitted
by the admission preflight below. A controller action is complete only when
`receipt.sha256` has exactly the five declared entries, all five checksums pass,
and a private same-directory temporary manifest has been atomically renamed to
that final path. A partial receipt directory or temporary manifest grants no
completed controller result.

Storage retirement records the furthest observed controller stage separately
from reset attempt and engine status, using state set by the current controller
call rather than receipt-path presence. Preflight, version, action-argv, and
pre-existing-receipt failures cannot claim a reset attempt or engine result.
A reset result advances to inventory only when its complete current receipt
authenticates the same status. Each root and runroot traversal status is
decisive before conversion; both traversals and the conversion must succeed
before an empty inventory can be recorded.

The public `cq_oci_controller` entry admits only ready state. Retirement passes
its authenticated blocker record explicitly to the private
`cq_retirement_reset_controller`, which admits only `system reset --force`.
Ambient retirement variables grant no alternate path. The blocker evidence
object contains exactly an absolute `path` and a lowercase
`expected_sha256`. Controller and engine success statuses are integer zero;
`false` and `0.0` are malformed status values.

Define this controller once in the coordinator shell before construction,
loading, inspection, or execution:

```sh
CQ_PODMAN_SHA256=c5a3ffaddf20d9888e7c0dabf25a05dd46a594a62141736742fe966eab99ec21
CQ_CRUN_SHA256=7d1d2d3d93630c776151678c819a6a301d50f532b8d71196d032904a53c02c16
CQ_CONMON_SHA256=bb6dcb31b2a7c055a6fc5b5c4ddfd325ac12036e13e004dcf63eb812a68016d6
CQ_PASTA_SHA256=df9f5596ade83d28909c22c8487e422bece000c8253f00bd67bb7a96e0d63aa4
CQ_EMPTY_CONFIG_SHA256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
CQ_SECCOMP_SHA256=9b755202516aee4b45d9d411ab800c20fe4f7af97166a93b7f07d5b16c1a4ecd
CQ_PODMAN_STORAGE_PARENT=/var/tmp/codiquary-exact-target-tough
readonly CQ_PODMAN_SHA256 CQ_CRUN_SHA256 CQ_CONMON_SHA256 CQ_PASTA_SHA256
readonly CQ_EMPTY_CONFIG_SHA256 CQ_SECCOMP_SHA256
readonly CQ_PODMAN_STORAGE_PARENT

cq_validate_podman_storage_parent() {
  test "$#" -eq 0 || return 1
  test -d "$CQ_PODMAN_STORAGE_PARENT" \
    && test ! -L "$CQ_PODMAN_STORAGE_PARENT" \
    && test "$(cd "$CQ_PODMAN_STORAGE_PARENT" && pwd -P)" \
      = "$CQ_PODMAN_STORAGE_PARENT" || return 1
  test "$(/usr/bin/stat -c '%u' "$CQ_PODMAN_STORAGE_PARENT")" \
    -eq "$(/usr/bin/id -u)" || return 1
  test "$(/usr/bin/stat -c '%a' "$CQ_PODMAN_STORAGE_PARENT")" \
    = 700 || return 1
}

cq_validate_podman_state_record() {
  test "$#" -eq 5 || return 1
  local state=$1
  local owner=$2
  local store=$3
  local ownership=$4
  local transition=$5
  [[ "$owner" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]] || return 1
  [[ "$store" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]] || return 1
  test "$state" = "$CQ_PODMAN_STORAGE_PARENT/$owner/$store" || return 1
  [[ "$state" = /* && "$state" != *$'\n'* ]] || return 1
  cq_validate_podman_storage_parent || return 1
  test -d "$CQ_PODMAN_STORAGE_PARENT/$owner" \
    && test ! -L "$CQ_PODMAN_STORAGE_PARENT/$owner" || return 1
  test "$(cd "$CQ_PODMAN_STORAGE_PARENT/$owner" && pwd -P)" \
    = "$CQ_PODMAN_STORAGE_PARENT/$owner" || return 1
  test "$(/usr/bin/stat -c '%u' "$CQ_PODMAN_STORAGE_PARENT/$owner")" \
    -eq "$(/usr/bin/id -u)" || return 1
  test "$(/usr/bin/stat -c '%a' "$CQ_PODMAN_STORAGE_PARENT/$owner")" \
    = 700 || return 1
  test -d "$state" && test ! -L "$state" \
    && test "$(cd "$state" && pwd -P)" = "$state" || return 1
  test "$(/usr/bin/stat -c '%u' "$state")" \
    -eq "$(/usr/bin/id -u)" || return 1
  test "$(/usr/bin/stat -c '%a' "$state")" = 700 || return 1
  case "$transition" in
    retiring)
      test ! -e "$state/store-retired.json" \
        && test -e "$state/store-retirement-reconciliation.json" || return 1
      ;;
    *)
      test ! -e "$state/store-retired.json" \
        && test ! -e "$state/store-retirement-reconciliation.json" || return 1
      ;;
  esac
  case "$transition" in
    ready|retiring)
      test "$ownership" = "$state/store-ownership.json" \
        && test ! -e "$state/store-transition-unready.json" || return 1
      ;;
    unready)
      test "$ownership" = "$state/.store-ownership.json.unready" \
        && test ! -e "$state/store-ownership.json" \
        && test -f "$state/store-transition-unready.json" \
        && test ! -L "$state/store-transition-unready.json" \
        && test "$(/usr/bin/stat -c '%a' \
          "$state/store-transition-unready.json")" = 400 \
        && test "$(/usr/bin/stat -c '%u' \
          "$state/store-transition-unready.json")" \
          -eq "$(/usr/bin/id -u)" || return 1
      ;;
    *) return 1 ;;
  esac

  local directory
  for directory in home runtime root runroot; do
    test -d "$state/$directory" && test ! -L "$state/$directory" \
      || return 1
    test "$(/usr/bin/stat -c '%u' "$state/$directory")" \
      -eq "$(/usr/bin/id -u)" || return 1
    test "$(/usr/bin/stat -c '%a' "$state/$directory")" = 700 || return 1
  done
  for directory in config config/containers hooks; do
    test -d "$state/$directory" && test ! -L "$state/$directory" \
      || return 1
    test "$(/usr/bin/stat -c '%u' "$state/$directory")" \
      -eq "$(/usr/bin/id -u)" || return 1
    test "$(/usr/bin/stat -c '%a' "$state/$directory")" = 500 || return 1
  done
  test -f "$ownership" && test ! -L "$ownership" || return 1
  test "$(/usr/bin/stat -c '%a' "$ownership")" = 400 || return 1
  test "$(/usr/bin/stat -c '%u' "$ownership")" \
    -eq "$(/usr/bin/id -u)" || return 1
  local predecessor_retirement
  predecessor_retirement=$(/usr/bin/python3 - \
    "$ownership" "$state" "$owner" "$store" \
    "$(/usr/bin/id -u)" "$CQ_PODMAN_STORAGE_PARENT" "$transition" \
    "$state/store-transition-unready.json" \
    <<'PY_STORAGE_OWNERSHIP'
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

ownership, state, owner, store, uid, storage_parent, transition, unready = sys.argv[1:]
record = json.loads(Path(ownership).read_text(encoding="utf-8"))
expected = {
    "driver": "overlay",
    "owner": owner,
    "predecessor_retirement": None,
    "predecessor_retirement_sha256": None,
    "root": f"{state}/root",
    "runroot": f"{state}/runroot",
    "schema": "io.nisavid.codiquary.podman-store-ownership/v2",
    "state": state,
    "store": store,
    "uid": int(uid),
}
if store != "acquisition":
    predecessor = {"construction": "acquisition", "executor": "construction"}.get(store)
    predecessor_path = record.get("predecessor_retirement")
    predecessor_sha256 = record.get("predecessor_retirement_sha256")
    if (
        predecessor is None
        or not isinstance(predecessor_path, str)
        or "\n" in predecessor_path
        or not isinstance(predecessor_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", predecessor_sha256) is None
    ):
        raise SystemExit("Podman store predecessor binding changed")
    path = Path(predecessor_path)
    metadata = path.lstat()
    if (
        not path.is_absolute()
        or path.is_symlink()
        or path.resolve(strict=True) != path
        or not stat.S_ISREG(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) != 0o400
        or metadata.st_uid != os.getuid()
        or hashlib.sha256(path.read_bytes()).hexdigest() != predecessor_sha256
    ):
        raise SystemExit("Podman store predecessor binding changed")
    expected["predecessor_retirement"] = predecessor_path
    expected["predecessor_retirement_sha256"] = predecessor_sha256
if record != expected:
    raise SystemExit("Podman store ownership changed")
if transition == "unready":
    unready_path = Path(unready)
    unready_metadata = unready_path.lstat()
    expected_unready = {
        "outcome": "unready",
        "owner": owner,
        "predecessor_retirement": expected["predecessor_retirement"],
        "predecessor_retirement_sha256": expected[
            "predecessor_retirement_sha256"
        ],
        "schema": "io.nisavid.codiquary.podman-store-transition-unready/v1",
        "state": state,
        "store": store,
    }
    if (
        not stat.S_ISREG(unready_metadata.st_mode)
        or unready_path.is_symlink()
        or unready_path.resolve(strict=True) != unready_path
        or stat.S_IMODE(unready_metadata.st_mode) != 0o400
        or unready_metadata.st_uid != os.getuid()
        or json.loads(unready_path.read_text(encoding="utf-8"))
        != expected_unready
    ):
        raise SystemExit("Podman store transition-unready record changed")
print(expected["predecessor_retirement"] or "-")
PY_STORAGE_OWNERSHIP
  ) || return 1
  if test "$predecessor_retirement" != -; then
    cq_storage_retirement_record_status \
      "$predecessor_retirement" "$owner" "$state" committed absent - \
      || return 1
  fi
}

cq_validate_podman_state() {
  test "$#" -eq 3 || return 1
  cq_validate_podman_state_record \
    "$1" "$2" "$3" "$1/store-ownership.json" ready
}

cq_validate_podman_retirement_blocker() {
  test "$#" -eq 5 || return 1
  local state=$1 owner=$2 store=$3 record=$4 reason=$5
  local marker="$state/store-retirement-reconciliation.json"
  /usr/bin/python3 - "$marker" "$record" "$state" "$owner" "$store" \
    "$reason" \
    <<'PY_STORAGE_RETIREMENT_BLOCKER_STATUS' || return 1
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

marker_path, record_path, state, owner, store, reason = sys.argv[1:]
marker_path = Path(marker_path)
record_path = Path(record_path)
for path in (marker_path, record_path):
    metadata = path.lstat()
    if (
        not stat.S_ISREG(metadata.st_mode)
        or path.is_symlink()
        or path.resolve(strict=True) != path
        or stat.S_IMODE(metadata.st_mode) != 0o400
        or metadata.st_uid != os.getuid()
    ):
        raise SystemExit("Podman retirement blocker ownership changed")
record_bytes = record_path.read_bytes()
record = json.loads(record_bytes)
evidence = record.get("evidence")
if (
    not isinstance(evidence, dict)
    or set(evidence) != {"expected_sha256", "path"}
    or not isinstance(evidence["path"], str)
    or not evidence["path"].startswith("/")
    or "\n" in evidence["path"]
    or not isinstance(evidence["expected_sha256"], str)
    or re.fullmatch(r"[0-9a-f]{64}", evidence["expected_sha256"]) is None
):
    raise SystemExit("Podman retirement blocker evidence changed")
if record != {
    "controller_stage": "not-started",
    "controller_status": None,
    "engine_attempted": False,
    "engine_status": None,
    "evidence": evidence,
    "inventory_status": "not-attempted",
    "outcome": "reconciliation-required",
    "owner": owner,
    "reason": reason,
    "reconciliation_required": True,
    "reset_attempted": False,
    "schema": "io.nisavid.codiquary.podman-store-reconciliation-stop/v1",
    "state": state,
    "store": store,
}:
    raise SystemExit("Podman retirement blocker record changed")
marker = json.loads(marker_path.read_text(encoding="utf-8"))
if marker != {
    "outcome": "reconciliation-required",
    "record": str(record_path),
    "record_sha256": hashlib.sha256(record_bytes).hexdigest(),
    "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
}:
    raise SystemExit("Podman retirement blocker marker changed")
PY_STORAGE_RETIREMENT_BLOCKER_STATUS
}

cq_prepare_podman_state() {
  test "$#" -eq 4 || return 1
  local state=$1
  local owner=$2
  local store=$3
  local predecessor_retirement=$4
  local predecessor_retirement_sha256=-
  [[ "$owner" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]] || return 1
  [[ "$store" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]] || return 1
  test "$state" = "$CQ_PODMAN_STORAGE_PARENT/$owner/$store" || return 1
  case "$store" in
    acquisition)
      test "$predecessor_retirement" = - || return 1
      ;;
    construction|executor)
      test "$predecessor_retirement" != - || return 1
      cq_storage_retirement_status \
        "$predecessor_retirement" "$owner" "$state" || return 1
      predecessor_retirement_sha256=$(
        /usr/bin/sha256sum "$predecessor_retirement"
      ) || return 1
      predecessor_retirement_sha256=${predecessor_retirement_sha256%% *}
      [[ "$predecessor_retirement_sha256" =~ ^[0-9a-f]{64}$ ]] || return 1
      ;;
    *) return 1 ;;
  esac
  cq_validate_podman_storage_parent || return 1
  local owner_root="$CQ_PODMAN_STORAGE_PARENT/$owner"
  if test -e "$owner_root"; then
    test -d "$owner_root" && test ! -L "$owner_root" || return 1
    test "$(cd "$owner_root" && pwd -P)" = "$owner_root" || return 1
    test "$(/usr/bin/stat -c '%u' "$owner_root")" \
      -eq "$(/usr/bin/id -u)" || return 1
    test "$(/usr/bin/stat -c '%a' "$owner_root")" = 700 || return 1
  else
    mkdir "$owner_root" || return 1
    chmod 700 "$owner_root" || return 1
  fi
  test ! -e "$state" || return 1
  mkdir -p "$state/home" "$state/runtime" "$state/root" "$state/runroot" \
    "$state/config/containers" "$state/hooks" || return 1
  : > "$state/config/containers/containers.conf" || return 1
  : > "$state/config/containers/mounts.conf" || return 1
  chmod 700 "$state" "$state/home" "$state/runtime" \
    "$state/root" "$state/runroot" || return 1
  chmod 500 "$state/config" "$state/config/containers" "$state/hooks" || return 1
  chmod 400 "$state/config/containers/containers.conf" \
    "$state/config/containers/mounts.conf" || return 1
  local ownership_output="$state/store-ownership.json"
  local transition_unready="$state/store-transition-unready.json"
  if test "$predecessor_retirement" != -; then
    ownership_output="$state/.store-ownership.json.unready"
    /usr/bin/python3 - "$transition_unready" "$state" "$owner" "$store" \
      "$predecessor_retirement" "$predecessor_retirement_sha256" \
      <<'PY_STORAGE_TRANSITION_UNREADY' || return 1
import json
import os
from pathlib import Path
import stat
import sys

output, state, owner, store, predecessor, predecessor_sha256 = sys.argv[1:]
record = {
    "outcome": "unready",
    "owner": owner,
    "predecessor_retirement": predecessor,
    "predecessor_retirement_sha256": predecessor_sha256,
    "schema": "io.nisavid.codiquary.podman-store-transition-unready/v1",
    "state": state,
    "store": store,
}
with Path(output).open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
os.chmod(output, 0o400)
PY_STORAGE_TRANSITION_UNREADY
    test -f "$transition_unready" && test ! -L "$transition_unready" \
      && test "$((10#$(/usr/bin/stat -c '%a' "$transition_unready")))" -eq 400 \
      && test "$(/usr/bin/stat -c '%u' "$transition_unready")" \
        -eq "$(/usr/bin/id -u)" || return 1
    /usr/bin/python3 - "$transition_unready" "$state" "$owner" "$store" \
      "$predecessor_retirement" "$predecessor_retirement_sha256" \
      <<'PY_STORAGE_TRANSITION_UNREADY_STATUS' || return 1
import json
from pathlib import Path
import sys

path, state, owner, store, predecessor, predecessor_sha256 = sys.argv[1:]
expected = {
    "outcome": "unready",
    "owner": owner,
    "predecessor_retirement": predecessor,
    "predecessor_retirement_sha256": predecessor_sha256,
    "schema": "io.nisavid.codiquary.podman-store-transition-unready/v1",
    "state": state,
    "store": store,
}
if json.loads(Path(path).read_text(encoding="utf-8")) != expected:
    raise SystemExit("Podman store transition-unready record changed")
PY_STORAGE_TRANSITION_UNREADY_STATUS
  fi
  /usr/bin/python3 - "$ownership_output" "$state" \
    "$owner" "$store" "$(/usr/bin/id -u)" \
    "$predecessor_retirement" "$predecessor_retirement_sha256" \
    <<'PY_STORAGE_OWNERSHIP'
import json
from pathlib import Path
import sys

output, state, owner, store, uid, predecessor, predecessor_sha256 = sys.argv[1:]
record = {
    "driver": "overlay",
    "owner": owner,
    "predecessor_retirement": None if predecessor == "-" else predecessor,
    "predecessor_retirement_sha256": (
        None if predecessor_sha256 == "-" else predecessor_sha256
    ),
    "root": f"{state}/root",
    "runroot": f"{state}/runroot",
    "schema": "io.nisavid.codiquary.podman-store-ownership/v2",
    "state": state,
    "store": store,
    "uid": int(uid),
}
with Path(output).open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
PY_STORAGE_OWNERSHIP
  chmod 400 "$ownership_output" || return 1
  if test "$predecessor_retirement" = -; then
    cq_validate_podman_state "$state" "$owner" "$store" || return 1
    return 0
  fi
  if test "$predecessor_retirement" != -; then
    local successor_marker
    successor_marker=$(/usr/bin/python3 -c \
      'import json,sys; print(json.load(open(sys.argv[1]))["state"] + "/store-successor.json")' \
      "$predecessor_retirement") || return 1
    if /usr/bin/python3 - "$predecessor_retirement" "$state" \
      <<'PY_STORAGE_SUCCESSOR'
import hashlib
import json
from pathlib import Path
import sys

record_path = Path(sys.argv[1])
successor = sys.argv[2]
record = json.loads(record_path.read_text(encoding="utf-8"))
marker = Path(record["state"]) / "store-successor.json"
with marker.open("x", encoding="utf-8") as stream:
    stream.write(
        json.dumps(
            {
                "record": str(record_path),
                "record_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
                "schema": "io.nisavid.codiquary.podman-store-successor/v1",
                "successor": successor,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
PY_STORAGE_SUCCESSOR
    then
      :
    else
      return 1
    fi
    chmod 400 "$successor_marker" || return 1
    /usr/bin/python3 - "$predecessor_retirement" "$successor_marker" \
      "$state" <<'PY_STORAGE_SUCCESSOR_STATUS' || return 1
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

record_path = Path(sys.argv[1])
marker_path = Path(sys.argv[2])
successor = sys.argv[3]
metadata = marker_path.lstat()
expected = {
    "record": str(record_path),
    "record_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
    "schema": "io.nisavid.codiquary.podman-store-successor/v1",
    "successor": successor,
}
if (
    not stat.S_ISREG(metadata.st_mode)
    or marker_path.is_symlink()
    or marker_path.resolve() != marker_path
    or stat.S_IMODE(metadata.st_mode) != 0o400
    or metadata.st_uid != os.getuid()
    or json.loads(marker_path.read_text(encoding="utf-8")) != expected
):
    raise SystemExit("storage successor marker is incomplete")
PY_STORAGE_SUCCESSOR_STATUS
    cq_storage_retirement_record_status \
      "$predecessor_retirement" "$owner" "$state" committed absent - \
      || return 1
    /usr/bin/python3 - "$ownership_output" "$state" "$owner" "$store" \
      "$(/usr/bin/id -u)" "$predecessor_retirement" \
      "$predecessor_retirement_sha256" <<'PY_STORAGE_OWNERSHIP_STATUS' \
      || return 1
import json
import os
from pathlib import Path
import stat
import sys

path, state, owner, store, uid, predecessor, predecessor_sha256 = sys.argv[1:]
path = Path(path)
metadata = path.lstat()
expected = {
    "driver": "overlay",
    "owner": owner,
    "predecessor_retirement": predecessor,
    "predecessor_retirement_sha256": predecessor_sha256,
    "root": f"{state}/root",
    "runroot": f"{state}/runroot",
    "schema": "io.nisavid.codiquary.podman-store-ownership/v2",
    "state": state,
    "store": store,
    "uid": int(uid),
}
if (
    not stat.S_ISREG(metadata.st_mode)
    or path.is_symlink()
    or path.resolve(strict=True) != path
    or stat.S_IMODE(metadata.st_mode) != 0o400
    or metadata.st_uid != os.getuid()
    or json.loads(path.read_text(encoding="utf-8")) != expected
):
    raise SystemExit("Podman store ownership is not ready")
PY_STORAGE_OWNERSHIP_STATUS
    cq_validate_podman_state_record \
      "$state" "$owner" "$store" "$ownership_output" unready || return 1
    /usr/bin/mv --no-target-directory \
      "$ownership_output" "$state/store-ownership.json" || return 1
    /usr/bin/rm -- "$transition_unready" || return 1
  fi
}

cq_validate_sha256_manifest() {
  test "$#" -ge 3 || return 1
  local root=$1
  local manifest=$2
  shift 2 || return 1
  [[ "$root" = /* && -d "$root" && "$root" != *$'\n'* ]] || return 1
  [[ "$manifest" != /* && "$manifest" != *$'\n'* ]] || return 1
  case "/$manifest/" in
    */../*) return 1 ;;
  esac
  test -f "$root/$manifest" && test ! -L "$root/$manifest" || return 1

  local -a expected=("$@")
  local -a recorded=()
  local path line
  for path in "${expected[@]}"; do
    [[ "$path" != /* && "$path" != *$'\n'* ]] || return 1
    case "/$path/" in
      */../*) return 1 ;;
    esac
  done
  while IFS= read -r line; do
    [[ "$line" =~ ^([0-9a-f]{64})[[:space:]][[:space:]]([^[:space:]].*)$ ]] \
      || return 1
    recorded+=("${BASH_REMATCH[2]}")
  done < "$root/$manifest"
  test "${#recorded[@]}" -eq "${#expected[@]}" || return 1
  local index
  for ((index = 0; index < ${#expected[@]}; index++)); do
    test "${recorded[index]}" = "${expected[index]}" || return 1
  done
  (cd "$root" && /usr/bin/sha256sum --check --strict "$manifest" >/dev/null)
}

cq_controller_receipt_status() {
  test "$#" -eq 1 || return 1
  local receipt_dir=$1
  cq_validate_sha256_manifest "$receipt_dir" receipt.sha256 \
    controller.sha256 versions.txt version-argv.txt argv.txt status.txt \
    || return 1
  local -a status_lines=()
  mapfile -t status_lines < "$receipt_dir/status.txt" || return 1
  test "${#status_lines[@]}" -eq 1 || return 1
  local status=${status_lines[0]}
  [[ "$status" =~ ^(0|[1-9][0-9]{0,2})$ ]] || return 1
  test "$((10#$status))" -le 255 || return 1
  printf '%s\n' "$status"
}

cq_storage_retirement_record_status() {
  test "$#" -eq 6 || return 1
  local record=$1
  local owner=$2
  local replacement_state=$3
  local transition_status=$4
  local blocker_status=$5
  local expected_terminal_store=$6
  [[ "$transition_status" = unconsumed || "$transition_status" = committed ]] \
    || return 1
  [[ "$blocker_status" = absent || "$blocker_status" = present ]] \
    || return 1
  [[ "$owner" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]] || return 1
  [[ "$record" = /* ]] || return 1
  [[ "$replacement_state" = - || "$replacement_state" = /* ]] || return 1
  test -f "$record" && test ! -L "$record" || return 1
  test "$(/usr/bin/stat -c '%a' "$record")" = 400 || return 1
  /usr/bin/python3 - "$record" "$owner" "$replacement_state" \
    "$CQ_PODMAN_STORAGE_PARENT" "$transition_status" "$blocker_status" \
    "$expected_terminal_store" \
    <<'PY_STORAGE_RETIREMENT_STATUS'
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

record_path = Path(sys.argv[1])
owner = sys.argv[2]
replacement_state = Path(sys.argv[3])
storage_parent = Path(sys.argv[4])
transition_status = sys.argv[5]
blocker_status = sys.argv[6]
expected_terminal_store = sys.argv[7]
record_metadata = record_path.lstat()
if (
    not stat.S_ISREG(record_metadata.st_mode)
    or record_path.is_symlink()
    or record_path.resolve() != record_path
    or record_metadata.st_uid != os.getuid()
):
    raise SystemExit("storage retirement record ownership changed")
record = json.loads(record_path.read_text(encoding="utf-8"))
expected_keys = {
    "controller_stage", "controller_status", "driver", "engine_attempted",
    "engine_receipt", "engine_receipt_sha256", "engine_status",
    "inventory_status", "reason", "reset_attempted",
    "evidence", "outcome", "owner", "reconciliation_required",
    "remaining_owned_resources", "root", "runroot", "schema", "state", "store",
}
if set(record) != expected_keys:
    raise SystemExit("storage retirement record shape changed")
state = Path(record["state"])
store = record["store"]
terminal = str(replacement_state) == "-"
successor = None if terminal else replacement_state.name
predecessor = None if terminal else {
    "construction": "acquisition", "executor": "construction"
}.get(successor)
closed_stores = {"acquisition", "construction", "executor"}
if (
    record["schema"] != "io.nisavid.codiquary.podman-store-retirement/v1"
    or record["driver"] != "overlay"
    or record["owner"] != owner
    or not isinstance(store, str)
    or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", store) is None
    or (not terminal and predecessor is None)
    or (not terminal and store != predecessor)
    or (not terminal and state != storage_parent / owner / predecessor)
    or (not terminal and replacement_state != storage_parent / owner / successor)
    or (not terminal and expected_terminal_store != "-")
    or (terminal and state != storage_parent / owner / store)
    or (terminal and expected_terminal_store not in closed_stores)
    or (terminal and store != expected_terminal_store)
    or record["root"] != str(state / "root")
    or record["runroot"] != str(state / "runroot")
    or record["outcome"] != "retired"
    or record["reconciliation_required"] is not False
    or record["remaining_owned_resources"] != []
    or record["controller_stage"] != "reset"
    or type(record["controller_status"]) is not int
    or record["controller_status"] != 0
    or record["engine_attempted"] is not True
    or type(record["engine_status"]) is not int
    or record["engine_status"] != 0
    or record["inventory_status"] != "complete"
    or record["reason"] is not None
    or record["reset_attempted"] is not True
):
    raise SystemExit("storage retirement did not authorize replacement")
blocker = state / "store-retirement-reconciliation.json"
if blocker_status == "absent":
    if blocker.exists():
        raise SystemExit("storage retirement blocker remains")
else:
    blocker_metadata = blocker.lstat()
    if (
        not stat.S_ISREG(blocker_metadata.st_mode)
        or blocker.is_symlink()
        or blocker.resolve(strict=True) != blocker
        or stat.S_IMODE(blocker_metadata.st_mode) != 0o400
        or blocker_metadata.st_uid != os.getuid()
    ):
        raise SystemExit("storage retirement blocker changed")
receipt_relative = record["engine_receipt"]
if (
    not isinstance(receipt_relative, str)
    or receipt_relative.startswith("/")
    or ".." in Path(receipt_relative).parts
):
    raise SystemExit("storage retirement receipt path changed")
receipt = record_path.parent.parent / receipt_relative
evidence = record["evidence"]
if not isinstance(evidence, dict) or set(evidence) != {"path", "sha256"}:
    raise SystemExit("storage retirement evidence shape changed")
reset_roots = (state / "root", state / "runroot")
for path, expected, label in (
    (receipt, record["engine_receipt_sha256"], "engine receipt"),
    (Path(evidence["path"]), evidence["sha256"], "retained evidence"),
):
    metadata = path.lstat()
    if (
        not stat.S_ISREG(metadata.st_mode)
        or path.is_symlink()
        or path.resolve() != path
        or metadata.st_uid != os.getuid()
        or any(path == root or root in path.parents for root in reset_roots)
        or not isinstance(expected, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected) is None
        or hashlib.sha256(path.read_bytes()).hexdigest() != expected
    ):
        raise SystemExit(f"storage retirement {label} changed")
    if label == "retained evidence" and stat.S_IMODE(metadata.st_mode) != 0o400:
        raise SystemExit("storage retirement retained evidence mode changed")
marker = state / "store-retired.json"
marker_metadata = marker.lstat()
if (
    not stat.S_ISREG(marker_metadata.st_mode)
    or marker.is_symlink()
    or marker.resolve() != marker
    or stat.S_IMODE(marker_metadata.st_mode) != 0o400
    or marker_metadata.st_uid != os.getuid()
):
    raise SystemExit("storage retirement marker ownership changed")
marker_record = json.loads(marker.read_text(encoding="utf-8"))
expected_marker = {
    "outcome": "retired",
    "record": str(record_path),
    "record_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
    "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
}
if marker_record != expected_marker:
    raise SystemExit("storage retirement marker changed")
successor_marker = state / "store-successor.json"
if terminal or transition_status == "unconsumed":
    if successor_marker.exists():
        raise SystemExit("storage retirement successor was already consumed")
else:
    successor_metadata = successor_marker.lstat()
    expected_successor = {
        "record": str(record_path),
        "record_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
        "schema": "io.nisavid.codiquary.podman-store-successor/v1",
        "successor": str(replacement_state),
    }
    if (
        not stat.S_ISREG(successor_metadata.st_mode)
        or successor_marker.is_symlink()
        or successor_marker.resolve(strict=True) != successor_marker
        or stat.S_IMODE(successor_metadata.st_mode) != 0o400
        or successor_metadata.st_uid != os.getuid()
        or json.loads(successor_marker.read_text(encoding="utf-8"))
        != expected_successor
    ):
        raise SystemExit("storage successor marker is incomplete")
PY_STORAGE_RETIREMENT_STATUS
}

cq_storage_retirement_status() {
  test "$#" -eq 3 || return 1
  local expected_terminal_store=-
  test "$3" != - || expected_terminal_store=executor
  cq_storage_retirement_record_status \
    "$1" "$2" "$3" unconsumed absent "$expected_terminal_store"
}

cq_storage_retirement_pre_removal_status() {
  test "$#" -eq 5 || return 1
  cq_validate_podman_retirement_blocker "$3" "$2" "$4" "$5" \
    retirement-in-progress \
    || return 1
  cq_storage_retirement_record_status \
    "$1" "$2" - unconsumed present "$4"
}

cq_oci_controller_internal() {
  test "$#" -ge 8 || return 125
  local admission=$1
  local retirement_blocker=$2
  shift 2 || return 125
  CQ_CONTROLLER_CURRENT_STAGE=preflight
  CQ_CONTROLLER_CURRENT_ACTION_ATTEMPTED=false
  local state=$1
  local owner=$2
  local store=$3
  local receipt_root=$4
  local receipt_name=$5
  shift 5 || return 125
  case "$admission" in
    ready)
      test "$retirement_blocker" = - || return 125
      cq_validate_podman_state "$state" "$owner" "$store" || return 125
      ;;
    retirement-reset)
      test "$#" -eq 3 && test "$1" = system \
        && test "$2" = reset && test "$3" = --force || return 125
      [[ "$retirement_blocker" = /* \
        && "$retirement_blocker" != *$'\n'* ]] || return 125
      cq_validate_podman_state_record \
        "$state" "$owner" "$store" "$state/store-ownership.json" retiring \
        || return 125
      cq_validate_podman_retirement_blocker \
        "$state" "$owner" "$store" "$retirement_blocker" \
        retirement-in-progress || return 125
      ;;
    *) return 125 ;;
  esac
  [[ "$receipt_root" = /* && -d "$receipt_root" ]] || return 125
  [[ "$receipt_name" =~ ^[a-z0-9][a-z0-9-]*$ ]] || return 125
  local ownership="$state/store-ownership.json"
  local ownership_sha256
  ownership_sha256=$(/usr/bin/sha256sum "$ownership") || return 125
  ownership_sha256=${ownership_sha256%% *}
  [[ "$ownership_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125
  local containers_conf="$state/config/containers/containers.conf"
  local mounts_conf="$state/config/containers/mounts.conf"
  test -f "$containers_conf" && test ! -L "$containers_conf" || return 125
  test -f "$mounts_conf" && test ! -L "$mounts_conf" || return 125
  test ! -s "$containers_conf" && test ! -s "$mounts_conf" || return 125
  local hooks_dir="$state/hooks"
  test "$(/usr/bin/stat -c '%a' "$state/config")" = 500 || return 125
  test "$(/usr/bin/stat -c '%a' "$state/config/containers")" = 500 \
    || return 125
  test "$(/usr/bin/stat -c '%a' "$containers_conf")" = 400 || return 125
  test "$(/usr/bin/stat -c '%a' "$mounts_conf")" = 400 || return 125
  test "$(/usr/bin/stat -c '%a' "$hooks_dir")" = 500 || return 125
  local unexpected_hooks
  unexpected_hooks=$(/usr/bin/find "$hooks_dir" -mindepth 1 -print -quit) \
    || return 125
  test -z "$unexpected_hooks" || return 125
  local unexpected_config
  unexpected_config=$(/usr/bin/find "$state/config" -mindepth 1 \
    ! -path "$state/config/containers" \
    ! -path "$containers_conf" ! -path "$mounts_conf" -print -quit) \
    || return 125
  test -z "$unexpected_config" || return 125
  test "$(/usr/bin/id -u)" -ne 0 || return 125

  local receipt_dir="$receipt_root/controller/$receipt_name"
  test ! -e "$receipt_dir" || return 125
  mkdir -p "$receipt_dir" || return 125
  chmod 700 "$receipt_dir" || return 125

  local -a podman_environment=(
    /usr/bin/env -i
    "HOME=$state/home"
    "XDG_CONFIG_HOME=$state/config"
    "XDG_RUNTIME_DIR=$state/runtime"
    "CONTAINERS_CONF=$containers_conf"
    "PODMAN_NO_PAUSE_PROCESS=1"
    "PATH=/usr/bin:/bin"
  )
  local -a podman_command=(
    /usr/bin/podman
    --root "$state/root"
    --runroot "$state/runroot"
    --storage-driver overlay
    --runtime /usr/bin/crun
    --conmon /usr/bin/conmon
    --cgroup-manager cgroupfs
    --events-backend file
    --hooks-dir "$hooks_dir"
  )

  local controller_input=
  local controller_input_sha256=
  if [[ ${1:-} = --controller-input ]]; then
    test "$#" -ge 4 || return 125
    controller_input=$2
    controller_input_sha256=$3
    shift 3 || return 125
    [[ "$controller_input" = /* && "$controller_input" != *$'\n'* ]] \
      || return 125
    [[ "$controller_input_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125
    test -f "$controller_input" && test ! -L "$controller_input" \
      || return 125
  fi

  local controller_stdin=
  local controller_stdin_sha256=
  if [[ ${1:-} = --controller-stdin ]]; then
    test "$#" -ge 4 || return 125
    controller_stdin=$2
    controller_stdin_sha256=$3
    shift 3 || return 125
    [[ "$controller_stdin" = /* && "$controller_stdin" != *$'\n'* ]] \
      || return 125
    [[ "$controller_stdin_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125
    test -f "$controller_stdin" && test ! -L "$controller_stdin" \
      || return 125
  fi

  local controller_stdin_fifo=
  local controller_stdin_expected=
  local controller_stdin_expected_sha256=
  local controller_stdin_observed=
  local controller_stdin_ready=
  local controller_stdin_fifo_identity=
  local controller_stdin_validator=
  local controller_stdin_validator_sha256=
  if [[ ${1:-} = --controller-stdin-stream ]]; then
    test "$#" -ge 7 || return 125
    test -z "$controller_stdin" || return 125
    controller_stdin_fifo=$2
    controller_stdin_expected=$3
    controller_stdin_expected_sha256=$4
    controller_stdin_observed=$5
    controller_stdin_ready=$6
    shift 6 || return 125
    for stream_path in \
      "$controller_stdin_fifo" "$controller_stdin_expected" \
      "$controller_stdin_observed" "$controller_stdin_ready"; do
      [[ "$stream_path" = /* && "$stream_path" != *$'\n'* ]] || return 125
    done
    [[ "$controller_stdin_expected_sha256" =~ ^[0-9a-f]{64}$ ]] \
      || return 125
    test -p "$controller_stdin_fifo" && test ! -L "$controller_stdin_fifo" \
      || return 125
    test -f "$controller_stdin_expected" \
      && test ! -L "$controller_stdin_expected" || return 125
    test ! -e "$controller_stdin_observed" || return 125
    test ! -e "$controller_stdin_ready" || return 125
    test "$controller_stdin_observed" != "$controller_stdin_ready" \
      || return 125
    test "$(/usr/bin/stat -c '%a' "$controller_stdin_fifo")" = 600 \
      || return 125
    test "$(/usr/bin/stat -c '%u' "$controller_stdin_fifo")" \
      -eq "$(/usr/bin/id -u)" || return 125
    controller_stdin_fifo_identity=$(
      /usr/bin/stat -c '%d:%i' "$controller_stdin_fifo"
    ) || return 125
    controller_stdin_validator="$receipt_dir/.stdin-validator.py"
    test ! -e "$controller_stdin_validator" || return 125
    /usr/bin/tee "$controller_stdin_validator" >/dev/null \
      <<'PY_CONTROLLER_STDIN' || return 125
#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
import sys


if len(sys.argv) != 3:
    raise SystemExit("usage: stdin-validator.py EXPECTED OBSERVED")
expected_path = Path(sys.argv[1])
observed_path = Path(sys.argv[2])
expected = expected_path.read_bytes()
separator = expected.find(b"\n")
if separator < 0 or separator + 1 > 1024 * 1024:
    raise SystemExit("expected mount provenance record is malformed")
expected_prefix = expected[: separator + 1]
expected_tail = expected[separator + 1 :]
if (
    not expected_tail.startswith(b"CODIQUARY_RELEASE_V1\n")
    or len(expected_tail) > 4 * 1024 * 1024 + len(b"CODIQUARY_RELEASE_V1\n")
):
    raise SystemExit("expected release stream is malformed")


def read_prefix() -> bytes:
    record = bytearray()
    while True:
        byte = os.read(0, 1)
        if not byte:
            raise SystemExit("staged stream ended before mount provenance")
        record.extend(byte)
        if byte == b"\n":
            return bytes(record)
        if len(record) > len(expected_prefix):
            raise SystemExit("staged mount provenance differs from expectation")


def write_all(descriptor: int, value: bytes) -> None:
    remaining = memoryview(value)
    while remaining:
        written = os.write(descriptor, remaining)
        if written <= 0:
            raise SystemExit("staged stream forwarding failed")
        remaining = remaining[written:]


actual_prefix = read_prefix()
with observed_path.open("xb", buffering=0) as observed:
    observed.write(actual_prefix)
    if actual_prefix != expected_prefix:
        raise SystemExit("staged mount provenance differs from expectation")
    write_all(1, actual_prefix)
    actual_tail = sys.stdin.buffer.read(len(expected_tail) + 1)
    observed.write(actual_tail)
    if actual_tail != expected_tail:
        raise SystemExit("staged release stream differs from expectation")
    write_all(1, actual_tail)
PY_CONTROLLER_STDIN
    chmod 500 "$controller_stdin_validator" || return 125
    controller_stdin_validator_sha256=$(
      /usr/bin/sha256sum "$controller_stdin_validator"
    ) || return 125
    controller_stdin_validator_sha256=${controller_stdin_validator_sha256%% *}
    [[ "$controller_stdin_validator_sha256" =~ ^[0-9a-f]{64}$ ]] \
      || return 125
  fi

  printf '%q ' "${podman_environment[@]}" "${podman_command[@]}" version \
    > "$receipt_dir/version-argv.txt" || return 125
  printf '\n' >> "$receipt_dir/version-argv.txt" || return 125

  {
    printf '%s  %s\n' \
      "$CQ_PODMAN_SHA256" /usr/bin/podman \
      "$CQ_CRUN_SHA256" /usr/bin/crun \
      "$CQ_CONMON_SHA256" /usr/bin/conmon \
      "$CQ_PASTA_SHA256" /usr/bin/pasta \
      "$CQ_EMPTY_CONFIG_SHA256" "$containers_conf" \
      "$CQ_EMPTY_CONFIG_SHA256" "$mounts_conf" \
      "$ownership_sha256" "$ownership"
    if [[ -n "$controller_input" ]]; then
      printf '%s  %s\n' "$controller_input_sha256" "$controller_input"
    fi
    if [[ -n "$controller_stdin" ]]; then
      printf '%s  %s\n' "$controller_stdin_sha256" "$controller_stdin"
    fi
    if [[ -n "$controller_stdin_fifo" ]]; then
      printf '%s  %s\n' \
        "$controller_stdin_expected_sha256" "$controller_stdin_expected" \
        "$controller_stdin_validator_sha256" "$controller_stdin_validator"
    fi
  } \
    | /usr/bin/sha256sum -c - > "$receipt_dir/controller.sha256" \
    || return 125
  CQ_CONTROLLER_CURRENT_STAGE=version
  if {
    "${podman_environment[@]}" "${podman_command[@]}" version &&
      /usr/bin/id -u &&
      /usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/crun --version &&
      /usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/conmon --version &&
      /usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/pasta --version
  } > "$receipt_dir/versions.txt" 2>&1; then
    :
  else
    return 125
  fi
  CQ_CONTROLLER_CURRENT_STAGE=action-preflight
  printf '%q ' "${podman_environment[@]}" "${podman_command[@]}" "$@" \
    > "$receipt_dir/argv.txt" || return 125
  printf '\n' >> "$receipt_dir/argv.txt" || return 125

  if [[ -n "$controller_stdin_fifo" ]]; then
    test -d "$hooks_dir" && test ! -L "$hooks_dir" || return 125
    test "$(/usr/bin/stat -c '%a' "$hooks_dir")" = 500 || return 125
    unexpected_hooks=$(/usr/bin/find "$hooks_dir" -mindepth 1 -print -quit) \
      || return 125
    test -z "$unexpected_hooks" || return 125
    unexpected_config=$(/usr/bin/find "$state/config" -mindepth 1 \
      ! -path "$state/config/containers" \
      ! -path "$containers_conf" ! -path "$mounts_conf" -print -quit) \
      || return 125
    test -z "$unexpected_config" || return 125
    {
      printf '%s  %s\n' \
        "$CQ_PODMAN_SHA256" /usr/bin/podman \
        "$CQ_CRUN_SHA256" /usr/bin/crun \
        "$CQ_CONMON_SHA256" /usr/bin/conmon \
        "$CQ_PASTA_SHA256" /usr/bin/pasta \
        "$CQ_EMPTY_CONFIG_SHA256" "$containers_conf" \
        "$CQ_EMPTY_CONFIG_SHA256" "$mounts_conf" \
        "$ownership_sha256" "$ownership" \
        "$controller_stdin_expected_sha256" "$controller_stdin_expected" \
        "$controller_stdin_validator_sha256" "$controller_stdin_validator"
    } | /usr/bin/sha256sum -c - >> "$receipt_dir/controller.sha256" \
      || return 125
    printf '%s\n' "$controller_stdin_fifo_identity" \
      > "$controller_stdin_ready" || return 125
    test -f "$controller_stdin_ready" \
      && test ! -L "$controller_stdin_ready" || return 125
  fi

  local status
  CQ_CONTROLLER_CURRENT_STAGE=reset
  if [[ -n "$controller_stdin_fifo" ]]; then
    if (
      set -o pipefail
      /usr/bin/python3 "$controller_stdin_validator" \
        "$controller_stdin_expected" "$controller_stdin_observed" \
        < "$controller_stdin_fifo" \
        | "${podman_environment[@]}" "${podman_command[@]}" "$@"
    ); then
      status=0
    else
      status=$?
    fi
  elif [[ -n "$controller_stdin" ]]; then
    if "${podman_environment[@]}" "${podman_command[@]}" "$@" \
      < "$controller_stdin"; then
      status=0
    else
      status=$?
    fi
  else
    if "${podman_environment[@]}" "${podman_command[@]}" "$@"; then
      status=0
    else
      status=$?
    fi
  fi
  CQ_CONTROLLER_CURRENT_ACTION_ATTEMPTED=true
  test -d "$hooks_dir" && test ! -L "$hooks_dir" || return 125
  test "$(/usr/bin/stat -c '%a' "$hooks_dir")" = 500 || return 125
  unexpected_hooks=$(/usr/bin/find "$hooks_dir" -mindepth 1 -print -quit) \
    || return 125
  test -z "$unexpected_hooks" || return 125
  if [[ -n "$controller_stdin_fifo" ]]; then
    test -p "$controller_stdin_fifo" && test ! -L "$controller_stdin_fifo" \
      || return 125
    test "$(/usr/bin/stat -c '%d:%i' "$controller_stdin_fifo")" \
      = "$controller_stdin_fifo_identity" || return 125
    test -f "$controller_stdin_observed" \
      && test ! -L "$controller_stdin_observed" || return 125
    /usr/bin/cmp --silent \
      "$controller_stdin_expected" "$controller_stdin_observed" || return 125
    test -f "$controller_stdin_ready" \
      && test ! -L "$controller_stdin_ready" || return 125
    test "$(<"$controller_stdin_ready")" \
      = "$controller_stdin_fifo_identity" || return 125
  fi
  {
    printf '%s  %s\n' \
      "$CQ_PODMAN_SHA256" /usr/bin/podman \
      "$CQ_CRUN_SHA256" /usr/bin/crun \
      "$CQ_CONMON_SHA256" /usr/bin/conmon \
      "$CQ_PASTA_SHA256" /usr/bin/pasta \
      "$CQ_EMPTY_CONFIG_SHA256" "$containers_conf" \
      "$CQ_EMPTY_CONFIG_SHA256" "$mounts_conf" \
      "$ownership_sha256" "$ownership"
    if [[ -n "$controller_input" ]]; then
      printf '%s  %s\n' "$controller_input_sha256" "$controller_input"
    fi
    if [[ -n "$controller_stdin" ]]; then
      printf '%s  %s\n' "$controller_stdin_sha256" "$controller_stdin"
    fi
    if [[ -n "$controller_stdin_fifo" ]]; then
      printf '%s  %s\n' \
        "$controller_stdin_expected_sha256" "$controller_stdin_expected" \
        "$controller_stdin_expected_sha256" "$controller_stdin_observed" \
        "$controller_stdin_validator_sha256" "$controller_stdin_validator"
    fi
  } \
    | /usr/bin/sha256sum -c - >> "$receipt_dir/controller.sha256" \
    || return 125
  if [[ -n "$controller_stdin_validator" ]]; then
    /usr/bin/rm "$controller_stdin_validator" || return 125
  fi
  printf '%s\n' "$status" > "$receipt_dir/status.txt" || return 125
  local receipt_tmp receipt_tmp_name
  receipt_tmp=$(/usr/bin/mktemp "$receipt_dir/.receipt.sha256.XXXXXX") \
    || return 125
  receipt_tmp_name=${receipt_tmp##*/}
  if (
    cd "$receipt_dir" &&
      /usr/bin/sha256sum \
        controller.sha256 versions.txt version-argv.txt argv.txt status.txt \
        > "$receipt_tmp"
  ); then
    :
  else
    return 125
  fi
  cq_validate_sha256_manifest "$receipt_dir" "$receipt_tmp_name" \
    controller.sha256 versions.txt version-argv.txt argv.txt status.txt \
    || return 125
  /usr/bin/mv --no-target-directory \
    "$receipt_tmp" "$receipt_dir/receipt.sha256" || return 125
  local recorded_status
  recorded_status=$(cq_controller_receipt_status "$receipt_dir") || return 125
  test "$recorded_status" -eq "$status" || return 125
  return "$status"
}

cq_oci_controller() {
  cq_oci_controller_internal ready - "$@"
}

cq_retirement_reset_controller() {
  test "$#" -eq 6 || return 125
  local state=$1 owner=$2 store=$3 receipt_root=$4 receipt_name=$5
  local retirement_blocker=$6
  cq_oci_controller_internal retirement-reset "$retirement_blocker" \
    "$state" "$owner" "$store" "$receipt_root" "$receipt_name" \
    system reset --force
}

cq_record_podman_reconciliation_stop() {
  test "$#" -eq 9 || return 125
  local state=$1 owner=$2 store=$3 retirement_root=$4
  local receipt_name=$5 reason=$6 evidence=$7 evidence_sha256=$8
  local owned_record=$9
  /usr/bin/python3 - "$retirement_root/$receipt_name-reconciliation.json" \
    "$state/store-retirement-reconciliation.json" "$state" "$owner" \
    "$store" "$reason" "$evidence" "$evidence_sha256" "$owned_record" \
    <<'PY_STORAGE_RECONCILIATION_STOP'
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

(
    record_path, marker_path, state, owner, store, reason, evidence, expected,
    owned_record,
) = sys.argv[1:]
record_path = Path(record_path)
marker_path = Path(marker_path)
retired_path = Path(state) / "store-retired.json"
record = {
    "controller_stage": "not-started",
    "controller_status": None,
    "engine_attempted": False,
    "engine_status": None,
    "evidence": {"expected_sha256": expected, "path": evidence},
    "inventory_status": "not-attempted",
    "outcome": "reconciliation-required",
    "owner": owner,
    "reason": reason,
    "reconciliation_required": True,
    "reset_attempted": False,
    "schema": "io.nisavid.codiquary.podman-store-reconciliation-stop/v1",
    "state": state,
    "store": store,
}
record_bytes = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
marker = {
    "outcome": "reconciliation-required",
    "record": str(record_path),
    "record_sha256": hashlib.sha256(record_bytes).hexdigest(),
    "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
}
marker_bytes = (json.dumps(marker, indent=2, sort_keys=True) + "\n").encode()

if owned_record != "-":
    owned_path = Path(owned_record)
    owned = dict(record, reason="retirement-in-progress")
    owned_bytes = (json.dumps(owned, indent=2, sort_keys=True) + "\n").encode()
    owned_marker = dict(
        marker,
        record=str(owned_path),
        record_sha256=hashlib.sha256(owned_bytes).hexdigest(),
    )
    owned_marker_bytes = (
        json.dumps(owned_marker, indent=2, sort_keys=True) + "\n"
    ).encode()
    for path, content in (
        (owned_path, owned_bytes), (marker_path, owned_marker_bytes),
    ):
        metadata = path.lstat()
        if (
            not stat.S_ISREG(metadata.st_mode)
            or path.is_symlink()
            or path.resolve(strict=True) != path
            or stat.S_IMODE(metadata.st_mode) != 0o400
            or metadata.st_uid != os.getuid()
            or path.read_bytes() != content
        ):
            raise SystemExit("existing Podman retirement blocker changed")
    if record_path == owned_path:
        os.chmod(record_path, 0o600)
        record_path.write_bytes(record_bytes)
    else:
        with record_path.open("xb") as stream:
            stream.write(record_bytes)
    os.chmod(record_path, 0o400)
    os.chmod(marker_path, 0o600)
    marker_path.write_bytes(marker_bytes)
    os.chmod(marker_path, 0o400)
elif record_path.exists():
    raise SystemExit("unmarked existing Podman retirement blocker")
else:
    with marker_path.open("xb") as stream:
        stream.write(marker_bytes)
    os.chmod(marker_path, 0o400)
    if os.path.lexists(retired_path):
        os.unlink(marker_path)
        raise SystemExit("Podman store is already retired")
    with record_path.open("xb") as stream:
        stream.write(record_bytes)
    os.chmod(record_path, 0o400)

for path, expected in ((record_path, record_bytes), (marker_path, marker_bytes)):
    metadata = path.lstat()
    if (
        not stat.S_ISREG(metadata.st_mode)
        or path.is_symlink()
        or path.resolve(strict=True) != path
        or stat.S_IMODE(metadata.st_mode) != 0o400
        or metadata.st_uid != os.getuid()
        or path.read_bytes() != expected
    ):
        raise SystemExit("Podman retirement blocker publication failed")
PY_STORAGE_RECONCILIATION_STOP
}

cq_retire_podman_state() {
  test "$#" -eq 7 || return 125
  local state=$1 owner=$2 store=$3 receipt_root=$4
  local receipt_name=$5 evidence=$6 evidence_sha256=$7
  cq_validate_podman_state "$state" "$owner" "$store" || return 125
  [[ "$receipt_root" = /* && "$receipt_name" =~ ^[a-z0-9][a-z0-9-]*$ ]] \
    || return 125
  test -d "$receipt_root" && test ! -L "$receipt_root" \
    && test "$(cd "$receipt_root" && pwd -P)" = "$receipt_root" \
    && test "$(/usr/bin/stat -c '%u' "$receipt_root")" \
      -eq "$(/usr/bin/id -u)" \
    && test "$(/usr/bin/stat -c '%a' "$receipt_root")" = 700 || return 125
  [[ "$evidence" = /* && "$evidence" != *$'\n'* \
      && "$evidence_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125
  local reset_root
  for reset_root in "$state/root" "$state/runroot"; do
    if test "$receipt_root" = "$reset_root" \
        || [[ "$receipt_root" = "$reset_root/"* ]]; then
      cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
        "$state" "$receipt_name" receipt-destination-inside-reset-target \
        "$evidence" "$evidence_sha256" - || return 125
      return 125
    fi
  done
  local initial_stop_record="$receipt_root/$receipt_name-reconciliation.json"
  cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
    "$receipt_root" "$receipt_name" retirement-in-progress \
    "$evidence" "$evidence_sha256" - || return 125
  cq_validate_podman_retirement_blocker \
    "$state" "$owner" "$store" "$initial_stop_record" \
    retirement-in-progress || return 125

  local retirement_root="$receipt_root/storage-retirement"
  for reset_root in "$state/root" "$state/runroot"; do
    test "$retirement_root" != "$reset_root" \
      && [[ "$retirement_root" != "$reset_root/"* ]] || return 125
  done
  if test -e "$retirement_root"; then
    if ! test -d "$retirement_root" || test -L "$retirement_root" \
        || test "$(cd "$retirement_root" && pwd -P)" != "$retirement_root" \
        || test "$(/usr/bin/stat -c '%u' "$retirement_root")" \
          -ne "$(/usr/bin/id -u)" \
        || test "$(/usr/bin/stat -c '%a' "$retirement_root")" != 700; then
      cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
        "$receipt_root" "$receipt_name" retirement-destination-unsafe \
        "$evidence" "$evidence_sha256" "$initial_stop_record" || return 125
      return 125
    fi
  else
    if ! mkdir "$retirement_root" || ! chmod 700 "$retirement_root"; then
      cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
        "$receipt_root" "$receipt_name" retirement-destination-unavailable \
        "$evidence" "$evidence_sha256" "$initial_stop_record" || return 125
      return 125
    fi
  fi
  local retirement_record="$retirement_root/$receipt_name.json"
  local stop_record="$retirement_root/$receipt_name-reconciliation.json"
  test ! -e "$retirement_record" && test ! -e "$stop_record" || return 125

  local evidence_reason
  evidence_reason=$(/usr/bin/python3 - "$evidence" "$evidence_sha256" \
    "$state/root" "$state/runroot" <<'PY_STORAGE_EVIDENCE_PREFLIGHT'
import hashlib
import os
from pathlib import Path
import stat
import sys

path = Path(sys.argv[1])
expected = sys.argv[2]
roots = [Path(value) for value in sys.argv[3:]]
try:
    metadata = path.lstat()
except OSError:
    print("retained-evidence-missing")
    raise SystemExit
try:
    resolved = path.resolve(strict=True)
except OSError:
    print("retained-evidence-unsafe")
    raise SystemExit
if (
    not stat.S_ISREG(metadata.st_mode)
    or path.is_symlink()
    or resolved != path
    or metadata.st_uid != os.getuid()
):
    print("retained-evidence-unsafe")
elif any(path == root or root in path.parents for root in roots):
    print("retained-evidence-inside-reset-target")
else:
    try:
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        print("retained-evidence-read-failed")
    else:
        if actual != expected:
            print("retained-evidence-changed")
PY_STORAGE_EVIDENCE_PREFLIGHT
  ) || return 125
  if test -n "$evidence_reason"; then
    cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
      "$retirement_root" "$receipt_name" "$evidence_reason" \
      "$evidence" "$evidence_sha256" "$initial_stop_record" || return 125
    return 125
  fi

  local retained_evidence="$retirement_root/$receipt_name-evidence"
  for reset_root in "$state/root" "$state/runroot"; do
    test "$retained_evidence" != "$reset_root" \
      && [[ "$retained_evidence" != "$reset_root/"* ]] || return 125
  done
  if /usr/bin/python3 - "$evidence" "$retained_evidence" \
    "$evidence_sha256" <<'PY_STORAGE_RETAIN_EVIDENCE'
import hashlib
import os
from pathlib import Path
import sys

source = Path(sys.argv[1])
destination = Path(sys.argv[2])
expected = sys.argv[3]
content = source.read_bytes()
if hashlib.sha256(content).hexdigest() != expected:
    raise SystemExit("retained evidence changed during retention")
with destination.open("xb") as stream:
    stream.write(content)
os.chmod(destination, 0o400)
PY_STORAGE_RETAIN_EVIDENCE
  then
    :
  else
    cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \
      "$retirement_root" "$receipt_name" retained-evidence-copy-failed \
      "$evidence" "$evidence_sha256" "$initial_stop_record" || return 125
    return 125
  fi

  local controller_status
  CQ_CONTROLLER_CURRENT_STAGE=preflight
  CQ_CONTROLLER_CURRENT_ACTION_ATTEMPTED=false
  if cq_retirement_reset_controller "$state" "$owner" "$store" \
    "$receipt_root" "$receipt_name-reset" "$initial_stop_record"; then
    controller_status=0
  else
    controller_status=$?
  fi
  local controller_stage=$CQ_CONTROLLER_CURRENT_STAGE
  local reset_attempted=$CQ_CONTROLLER_CURRENT_ACTION_ATTEMPTED
  local engine_receipt="controller/$receipt_name-reset/receipt.sha256"
  local controller_receipt_dir="$receipt_root/controller/$receipt_name-reset"
  local engine_receipt_path="$receipt_root/$engine_receipt"
  local engine_receipt_sha256= receipt_status=
  if test "$reset_attempted" = true \
      && test -f "$engine_receipt_path" && test ! -L "$engine_receipt_path"; then
    engine_receipt_sha256=$(/usr/bin/sha256sum "$engine_receipt_path") \
      || return 125
    engine_receipt_sha256=${engine_receipt_sha256%% *}
    receipt_status=$(cq_controller_receipt_status \
      "$receipt_root/controller/$receipt_name-reset") || receipt_status=
  fi

  local outcome=reconciliation-required reconciliation=true reason=
  local inventory_status=not-attempted remaining_json=null
  local inventory_capture="$retirement_root/$receipt_name-inventory.tmp"
  if test "$controller_status" -eq 0 && test "$receipt_status" = 0 \
      && test "$reset_attempted" = true; then
    if (
      for directory in "$state/root" "$state/runroot"; do
        if test -e "$directory"; then
          test -d "$directory" && test ! -L "$directory" || exit 1
          /usr/bin/find "$directory" -mindepth 1 -print || exit 1
        fi
      done
    ) > "$inventory_capture"; then
      if remaining_json=$(/usr/bin/python3 - "$state" "$inventory_capture" \
        <<'PY_STORAGE_INVENTORY'
import json
from pathlib import Path
import sys

state = Path(sys.argv[1])
lines = Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()
print(json.dumps(sorted(Path(line).relative_to(state).as_posix() for line in lines)))
PY_STORAGE_INVENTORY
      ); then
        inventory_status=complete
      else
        remaining_json=null
        inventory_status=failed
        reason=inventory-conversion-failed
      fi
    else
      inventory_status=failed
      reason=inventory-traversal-failed
    fi
  elif test "$controller_stage" = preflight; then
    reason=controller-preflight-failed
  elif test "$controller_stage" = version; then
    reason=controller-version-failed
  else
    reason=reset-failed
  fi

  if test "$inventory_status" = complete \
      && test "$remaining_json" = '[]'; then
    local retained_reason
    retained_reason=$(/usr/bin/python3 - "$retained_evidence" \
      "$evidence_sha256" "$state/root" "$state/runroot" \
      <<'PY_STORAGE_RETAINED_STATUS'
import hashlib
import os
from pathlib import Path
import stat
import sys

path = Path(sys.argv[1])
expected = sys.argv[2]
roots = [Path(value) for value in sys.argv[3:]]
try:
    metadata = path.lstat()
    resolved = path.resolve(strict=True)
except OSError:
    print("retained-evidence-post-reset-missing")
else:
    if (
        not stat.S_ISREG(metadata.st_mode)
        or path.is_symlink()
        or resolved != path
        or metadata.st_uid != os.getuid()
        or stat.S_IMODE(metadata.st_mode) != 0o400
        or any(path == root or root in path.parents for root in roots)
    ):
        print("retained-evidence-post-reset-unsafe")
    else:
        try:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            print("retained-evidence-post-reset-read-failed")
        else:
            if actual != expected:
                print("retained-evidence-post-reset-changed")
PY_STORAGE_RETAINED_STATUS
    ) || return 125
    if test -z "$retained_reason"; then
      outcome=retired
      reconciliation=false
      reason=
    else
      reason=$retained_reason
    fi
  fi
  if test "$inventory_status" = complete \
      && test "$remaining_json" != '[]'; then
    reason=owned-resources-remain
  fi

  /usr/bin/python3 - "$retirement_record" "$state" "$owner" "$store" \
    "$retained_evidence" "$evidence_sha256" "$engine_receipt" \
    "$engine_receipt_sha256" "$controller_stage" "$controller_status" \
    "$reset_attempted" "$receipt_status" "$outcome" "$reconciliation" \
    "$inventory_status" "$remaining_json" "$reason" \
    <<'PY_STORAGE_RETIREMENT'
import json
from pathlib import Path
import sys

(
    output, state_raw, owner, store, evidence, evidence_sha256,
    engine_receipt, engine_receipt_sha256, controller_stage,
    controller_status, reset_attempted, engine_status, outcome,
    reconciliation, inventory_status, remaining_json, reason,
) = sys.argv[1:]
state = Path(state_raw)
record = {
    "controller_stage": controller_stage,
    "controller_status": int(controller_status),
    "driver": "overlay",
    "engine_attempted": reset_attempted == "true",
    "engine_receipt": engine_receipt if engine_receipt_sha256 else None,
    "engine_receipt_sha256": engine_receipt_sha256 or None,
    "engine_status": int(engine_status) if engine_status else None,
    "evidence": {"path": evidence, "sha256": evidence_sha256},
    "inventory_status": inventory_status,
    "outcome": outcome,
    "owner": owner,
    "reason": reason or None,
    "reconciliation_required": reconciliation == "true",
    "reset_attempted": reset_attempted == "true",
    "remaining_owned_resources": json.loads(remaining_json),
    "root": str(state / "root"),
    "runroot": str(state / "runroot"),
    "schema": "io.nisavid.codiquary.podman-store-retirement/v1",
    "state": str(state),
    "store": store,
}
with Path(output).open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
PY_STORAGE_RETIREMENT
  test ! -e "$inventory_capture" \
    || /usr/bin/rm -- "$inventory_capture" || return 125
  chmod 400 "$retirement_record" || return 125
  local retirement_record_sha256
  retirement_record_sha256=$(/usr/bin/sha256sum "$retirement_record") \
    || return 125
  retirement_record_sha256=${retirement_record_sha256%% *}
  local marker
  if test "$outcome" = retired; then
    marker="$state/store-retired.json"
  else
    marker="$state/store-retirement-reconciliation.json"
  fi
  /usr/bin/python3 - "$marker" "$outcome" "$retirement_record" \
    "$retirement_record_sha256" <<'PY_STORAGE_RETIREMENT_MARKER'
import json
import os
from pathlib import Path
import stat
import sys

output, outcome, record, record_sha256 = sys.argv[1:]
path = Path(output)
expected = {
    "outcome": outcome,
    "record": record,
    "record_sha256": record_sha256,
    "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
}
content = (json.dumps(expected, indent=2, sort_keys=True) + "\n").encode()
if path.exists():
    os.chmod(path, 0o600)
    path.write_bytes(content)
else:
    with path.open("xb") as stream:
        stream.write(content)
PY_STORAGE_RETIREMENT_MARKER
  chmod 400 "$marker" || return 125
  /usr/bin/python3 - "$marker" "$outcome" "$retirement_record" \
    "$retirement_record_sha256" <<'PY_STORAGE_RETIREMENT_MARKER_STATUS' \
    || return 125
import json
import os
from pathlib import Path
import stat
import sys

path = Path(sys.argv[1])
metadata = path.lstat()
expected = {
    "outcome": sys.argv[2],
    "record": sys.argv[3],
    "record_sha256": sys.argv[4],
    "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
}
if (
    not stat.S_ISREG(metadata.st_mode)
    or path.is_symlink()
    or path.resolve(strict=True) != path
    or stat.S_IMODE(metadata.st_mode) != 0o400
    or metadata.st_uid != os.getuid()
    or json.loads(path.read_text(encoding="utf-8")) != expected
):
    raise SystemExit("Podman retirement marker publication failed")
PY_STORAGE_RETIREMENT_MARKER_STATUS
  test "$outcome" = retired || return 125
  cq_storage_retirement_pre_removal_status \
    "$retirement_record" "$owner" "$state" "$store" "$initial_stop_record" \
    || return 125
  /usr/bin/rm -- "$state/store-retirement-reconciliation.json" || return 125
  cq_storage_retirement_record_status \
    "$retirement_record" "$owner" - unconsumed absent "$store" || return 125
}
```

### Preserve the task lifecycle

The controller fixes `PODMAN_NO_PAUSE_PROCESS=1` in its scrubbed environment
for both version and action calls. Every Podman call in this procedure,
including acquisition, construction, load, execution, wait, and removal, goes
through this controller. The setting prevents task state from requesting a
rootless pause process; the required harmless replay and independent host
observation still establish pinned-runtime and namespace compatibility.

Keep `cq_linux_run`'s ordinary ownership-gated, exactly-once cleanup. An
unverified owner or an indeterminate or failed controller or removal records
`reconciliation-required`, withholds completion, retains the exact state, and
blocks retry until an independent reconciler settles it. SIGKILL, executor
loss, kernel or host loss, and power loss remain outside in-process cleanup.
The attached-start FIFO readiness receipt binds only the FIFO device and inode.
The caller separately records the live Bash controller's PID, procfs starttime,
owning UID, and executable before it releases the preflight gate. The boundary
manifest binds that process receipt by digest. No step in this revision reads
the recorded identity back, so nothing yet rechecks it for change, reuse, or
survival; that recheck is owed with the host observation and completion steps,
which this revision does not contain.
Use fresh controller, phase, boundary, and receipt state for the corrected
replay, and renew every affected source, runtime, receipt, and review identity.

Acquisition, construction, and execution stores use the closed transition
sequence acquisition-to-construction-to-executor. The fixed storage parent
must already be a canonical nonsymlink directory owned by the invoking UID
with mode 0700. Preserve the phase's small manifests, digests, logs,
identities, and controller receipts, then call `cq_retire_podman_state` with
their exact retained-evidence digest. Before its first fallible retirement
mutation, retirement authenticates the receipt root and publishes a mode-0400
reconciliation record with a matching mode-0400 state-local marker. If that
blocker cannot be established and authenticated, retirement returns before
creating the retirement directory, copying evidence, or invoking reset.
The blocker remains authoritative while retirement authenticates the retained-
copy destination outside root and runroot, copies the evidence, verifies the
retained digest, and then uses the same explicit overlay root, runroot, owner,
store, and closed environment for
`system reset --force`. Its mode-0400 record names the controller stage and
status, whether reset and the engine were attempted, the engine receipt and
status when observed, the complete inventory result, the outcome, remaining
owned resources, and retained evidence. Retirement reauthenticates the
retained copy after reset and authenticates the completed record and final
marker while the early blocker remains. A successful retirement removes the
early marker only after that validation and then revalidates the terminal
marker. A reconciliation result retains its authenticated state-local marker.
Only an authenticated, unconsumed
predecessor record with a successful reset and complete empty inventory
permits its exact successor. Construction and executor begin with an
authenticated mode-0400 unready record and a private version-2 ownership
record. Preparation writes, modes, and authenticates the predecessor's
successor marker, reauthenticates the retirement record and private ownership
record, and completes every fallible transition validation while the
authenticated unready state still blocks use. It then publishes ownership and
removes the unready record as the final commit boundary before returning. A
writer, mode, or authentication failure publishes
no usable successor; the durable unready record blocks validation, controller
use, retirement, and later allocation before any engine action.
Missing, changed, unreadable, unsafe, or inside-store evidence; a validated
receipt root that lies inside root or runroot; an unsafe storage-retirement
child; failed retention or reset; incomplete inventory traversal or
conversion; failed post-reset retention; and remaining resources create a
durable reconciliation stop and grant no successor allocation. Successor
preparation rejects a wrong successor or an already consumed predecessor
before it creates any successor state; it writes no stop record and grants no
successor allocation. Validate the executor's terminal
retirement without inventing a successor. The executor can remain for the
next accepted Tough phase, but the final accepted phase must use the same
retirement path at end of use.

Disposable version-1 ownership records remain historical bytes. Do not upgrade,
rebind, or reuse them as version-2 transition evidence.

Retirement writes a stop record only after it has validated the ready state,
the receipt root (an existing canonical directory owned by the invoking UID
with mode 0700), and the shape of the evidence path and digest; a failure of
any of those checks returns before it writes any record. A receipt root that
passes them but lies inside root or runroot leaves its record in the
authenticated state, outside both reset targets. An unsafe storage-retirement
child under an authenticated receipt parent leaves its record in that parent.
The controller does not follow, repair, or write the rejected child.

From the repository root, check the controller environment and receipt
lifecycle with synthetic external adapters and a new scratch directory. Some
of those adapters inject failures; the checker's result lists each injection
channel:

```sh
CQ_LIFECYCLE_CHECK_WORK=${CQ_LIFECYCLE_CHECK_WORK:?set a new scratch directory}
python3 proofs/exact-target-tough/scripts/check-replay-lifecycle.py \
  docs/agents/replay-exact-target-tough-proof.md \
  "$CQ_LIFECYCLE_CHECK_WORK"
```

The checker's result includes a retirement correspondence list: a hand-kept,
non-exhaustive map from each retirement step to some of the lifecycle cases
and mutation controls that exercise it; a row does not list every such case.
No check reads or compares that list with the retirement steps above or their
order; the cases and controls carry the assertions.

### Restore the public Linux executor inputs

Run this acquisition in the same Bash shell after defining the controller
above. Set `CQ_RESTORATION_ROOT` to a new task-owned directory in durable task
storage. Set `CQ_EXPECTED_REVISION` and `CQ_EXPECTED_GUIDE_SHA256` to the
reviewed commit and the SHA-256 of this guide at that commit. The command
requires that exact clean source before it creates any output or controller
state. It creates every child path; an existing root stops it.

The command that runs the acquisition container requests one bind mount,
`CQ_ACQ` at `/out`. The proof
checkout, public source archives, Cargo homes, controller state, controller
receipts, and host home remain outside that mount. A system `mounts.conf` on
the host can add mounts to this container, and nothing in acquisition observes
or refuses them, as the controller description under Linux executor source and
admission states. The controller prepares its
closed configuration before the first OCI action. Anonymous registry
acquisition publishes the original manifest, config, and five compressed layer
blobs with one deterministic OCI archive and identity. Both acquisition and
construction load that held archive; neither phase exports the base from
Podman.

```sh
set -euo pipefail

CQ_EXPECTED_REVISION=${CQ_EXPECTED_REVISION:?set the reviewed Git revision}
CQ_EXPECTED_GUIDE_SHA256=${CQ_EXPECTED_GUIDE_SHA256:?set the reviewed guide SHA-256}
CQ_STORAGE_OWNER=${CQ_STORAGE_OWNER:?set the receipt-safe task storage owner}
[[ "$CQ_EXPECTED_REVISION" =~ ^[0-9a-f]{40}$ ]]
[[ "$CQ_EXPECTED_GUIDE_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_STORAGE_OWNER" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]]
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_GUIDE="$CQ_REPO/docs/agents/replay-exact-target-tough-proof.md"
CQ_OBSERVED_REVISION=$(git -C "$CQ_REPO" rev-parse --verify HEAD)
test "$CQ_OBSERVED_REVISION" = "$CQ_EXPECTED_REVISION"
test -z "$(git -C "$CQ_REPO" status --porcelain=v1 --untracked-files=all)"
test -f "$CQ_GUIDE" && test ! -L "$CQ_GUIDE"
CQ_OBSERVED_GUIDE_SHA256=$(sha256sum "$CQ_GUIDE" | awk '{print $1}')
test "$CQ_OBSERVED_GUIDE_SHA256" = "$CQ_EXPECTED_GUIDE_SHA256"
# Reviewed-source gate ends before output creation.

CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_RESTORATION_ROOT=${CQ_RESTORATION_ROOT:?set a new task-owned restoration root}
CQ_INPUTS="$CQ_RESTORATION_ROOT/public-sources"
CQ_PUBLIC="$CQ_RESTORATION_ROOT/executor-documentation"
CQ_ACQ="$CQ_RESTORATION_ROOT/executor-inputs"
CQ_BASE_ARCHIVE_ROOT="$CQ_RESTORATION_ROOT/base-archive"
CQ_BASE_ARCHIVE="$CQ_BASE_ARCHIVE_ROOT/base.oci.tar"
CQ_BASE_IDENTITY="$CQ_BASE_ARCHIVE_ROOT/base-oci-identity.json"
CQ_ACQ_STATE="$CQ_PODMAN_STORAGE_PARENT/$CQ_STORAGE_OWNER/acquisition"
CQ_ACQ_EVIDENCE="$CQ_RESTORATION_ROOT/acquisition-evidence"
CQ_ACQ_CONTROLLER="$CQ_ACQ_EVIDENCE/host-only-controller"
CQ_ACQ_LOGS="$CQ_ACQ_EVIDENCE/logs"
CQ_BASE=docker.io/library/rust@sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d

[[ "$CQ_RESTORATION_ROOT" = /* && "$CQ_RESTORATION_ROOT" != *,* && \
  "$CQ_RESTORATION_ROOT" != *$'\n'* ]]
CQ_RESTORATION_PARENT=$(dirname "$CQ_RESTORATION_ROOT")
test -d "$CQ_RESTORATION_PARENT" && test ! -L "$CQ_RESTORATION_PARENT"
test "$(cd "$CQ_RESTORATION_PARENT" && pwd -P)" = \
  "$CQ_RESTORATION_PARENT"
test ! -e "$CQ_RESTORATION_ROOT"
if test ! -e "$CQ_PODMAN_STORAGE_PARENT"; then
  mkdir "$CQ_PODMAN_STORAGE_PARENT"
  chmod 700 "$CQ_PODMAN_STORAGE_PARENT"
fi
test -d "$CQ_PODMAN_STORAGE_PARENT" && test ! -L "$CQ_PODMAN_STORAGE_PARENT"
test "$(cd "$CQ_PODMAN_STORAGE_PARENT" && pwd -P)" = \
  "$CQ_PODMAN_STORAGE_PARENT"
test "$(stat -c '%u' "$CQ_PODMAN_STORAGE_PARENT")" = "$(id -u)"
test "$(stat -c '%a' "$CQ_PODMAN_STORAGE_PARENT")" = 700
cq_validate_podman_storage_parent
mkdir -p \
  "$CQ_INPUTS/github-awslabs-tough" \
  "$CQ_INPUTS/crate-sequoia-openpgp" \
  "$CQ_PUBLIC/rust-image-metadata/bookworm" \
  "$CQ_ACQ" \
  "$CQ_ACQ_CONTROLLER" \
  "$CQ_ACQ_LOGS"
chmod 700 "$CQ_RESTORATION_ROOT" "$CQ_INPUTS" "$CQ_PUBLIC" \
  "$CQ_ACQ" "$CQ_ACQ_EVIDENCE" "$CQ_ACQ_CONTROLLER" \
  "$CQ_ACQ_LOGS"
printf 'revision\t%s\nguide_sha256\t%s\n' \
  "$CQ_OBSERVED_REVISION" "$CQ_OBSERVED_GUIDE_SHA256" \
  > "$CQ_ACQ_EVIDENCE/source-binding.tsv"
CQ_ACQ_SOURCE_BINDING_SHA256=$(sha256sum \
  "$CQ_ACQ_EVIDENCE/source-binding.tsv" | awk '{print $1}')
cq_prepare_podman_state \
  "$CQ_ACQ_STATE" "$CQ_STORAGE_OWNER" acquisition -

cq_download_public() {
  test "$#" -eq 3 || return 1
  local url=$1
  local destination=$2
  local expected=$3
  local temporary="$destination.partial"
  [[ "$expected" =~ ^[0-9a-f]{64}$ ]] || return 1
  test ! -e "$destination" && test ! -e "$temporary" || return 1
  /usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/curl --disable \
    --fail --location --proto '=https' --tlsv1.2 \
    --user-agent codiquary-public-input-restoration/1 \
    --output "$temporary" "$url"
  printf '%s  %s\n' "$expected" "$temporary" | /usr/bin/sha256sum -c -
  /usr/bin/mv --no-target-directory "$temporary" "$destination"
}

cq_download_public \
  https://codeload.github.com/awslabs/tough/tar.gz/98d8eb8b2ce63515d9b4981c938ef6453c5b5771 \
  "$CQ_INPUTS/github-awslabs-tough/98d8eb8b2ce63515d9b4981c938ef6453c5b5771.tar.gz" \
  a9d4bc2847cd7cee888d6fa7bf9301f787b032a9f2a8074392c1ef7f511acd86
cq_download_public \
  https://crates.io/api/v1/crates/sequoia-openpgp/2.4.1/download \
  "$CQ_INPUTS/crate-sequoia-openpgp/sequoia-openpgp-2.4.1.crate" \
  0fbc8f9818a6fad141d85993777ba298ee52c80a09bd23d45dda461a6b7c83cb
cq_download_public \
  https://raw.githubusercontent.com/rust-lang/docker-rust/0fc94fa4d5bac5532a9adf8e4f8b0fe6deca7d44/stable/bookworm/Dockerfile \
  "$CQ_PUBLIC/docker-rust-bookworm-Dockerfile" \
  ed16533e3dd876efc01a8b9198f5b94c00cae9a800aab1024bee7a0f99a7970a

/usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/python3 -I - \
  "$CQ_PUBLIC/rust-image-metadata/bookworm" \
  "$CQ_BASE_ARCHIVE_ROOT" <<'PY_OCI_METADATA'
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import ssl
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request

OCI_MANIFEST = "application/vnd.oci.image.manifest.v1+json"
OCI_CONFIG = "application/vnd.oci.image.config.v1+json"
OCI_LAYER_GZIP = "application/vnd.oci.image.layer.v1.tar+gzip"
OCI_INDEX = "application/vnd.oci.image.index.v1+json"
REFERENCE_ANNOTATION = "org.opencontainers.image.ref.name"
TOKEN_URL = (
    "https://auth.docker.io/token?service=registry.docker.io&"
    "scope=repository%3Alibrary%2Frust%3Apull"
)
REGISTRY_ORIGIN = "https://registry-1.docker.io"
REPOSITORY = "library/rust"
USER_AGENT = "codiquary-public-input-restoration/1"
CHUNK = 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def make_opener():
    context = ssl.create_default_context()
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context),
        NoRedirect(),
    )


def response_status(response):
    status = getattr(response, "status", None)
    if status is None:
        status = response.getcode()
    return status


def require_exact_response(response, url, status=200):
    if response_status(response) != status:
        raise ValueError("unexpected HTTP status")
    if response.geturl() != url:
        raise ValueError("request escaped its exact origin")


def read_limited(response, limit):
    payload = response.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("response exceeded its size limit")
    return payload


def response_digest(response, expected):
    observed = response.headers.get("Docker-Content-Digest")
    if observed is not None and observed != expected:
        raise ValueError("response digest mismatch")


def require_sha256_digest(value, name):
    if not isinstance(value, str) or not value.startswith("sha256:"):
        raise ValueError(f"{name} is not a sha256 digest")
    hexadecimal = value.removeprefix("sha256:")
    if len(hexadecimal) != 64 or any(character not in "0123456789abcdef" for character in hexadecimal):
        raise ValueError(f"{name} is not a lowercase sha256 digest")
    return hexadecimal


def require_descriptor(descriptor, media_type, name):
    if not isinstance(descriptor, dict):
        raise ValueError(f"{name} descriptor is not an object")
    digest = descriptor.get("digest")
    require_sha256_digest(digest, f"{name} digest")
    size = descriptor.get("size")
    if type(size) is not int or size < 0:
        raise ValueError(f"{name} size is invalid")
    if descriptor.get("mediaType") != media_type:
        raise ValueError(f"{name} media type mismatch")
    return digest, size


def token(opener):
    request = urllib.request.Request(TOKEN_URL, headers={"User-Agent": USER_AGENT})
    with opener.open(request) as response:
        require_exact_response(response, TOKEN_URL)
        payload = json.loads(read_limited(response, 64 * 1024))
    if not isinstance(payload, dict):
        raise ValueError("token response is not an object")
    value = payload.get("token")
    if not isinstance(value, str) or not value:
        raise ValueError("token is missing or empty")
    return value


def registry_request(url, bearer, accept=None):
    if not url.startswith(REGISTRY_ORIGIN + "/"):
        raise ValueError("authenticated request has the wrong origin")
    headers = {"Authorization": f"Bearer {bearer}", "User-Agent": USER_AGENT}
    if accept is not None:
        headers["Accept"] = accept
    return urllib.request.Request(url, headers=headers)


def manifest_bytes(opener, bearer, manifest_digest):
    url = f"{REGISTRY_ORIGIN}/v2/{REPOSITORY}/manifests/{manifest_digest}"
    request = registry_request(url, bearer, OCI_MANIFEST)
    with opener.open(request) as response:
        require_exact_response(response, url)
        response_digest(response, manifest_digest)
        content_type = response.headers.get("Content-Type")
        if content_type is None or content_type.split(";", 1)[0].strip() != OCI_MANIFEST:
            raise ValueError("manifest response media type mismatch")
        payload = read_limited(response, 16 * 1024 * 1024)
    if "sha256:" + hashlib.sha256(payload).hexdigest() != manifest_digest:
        raise ValueError("base manifest checksum mismatch")
    return payload


def redirect_url(response, initial_url):
    if response.code not in (307, 308):
        raise response
    if response.geturl() != initial_url:
        raise ValueError("redirect did not originate at the registry URL")
    location = response.headers.get("Location")
    if not isinstance(location, str) or not location:
        raise ValueError("blob redirect is missing a location")
    if any(character in location for character in "\r\n\\"):
        raise ValueError("blob redirect location is malformed")
    parsed = urllib.parse.urlsplit(location)
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("blob redirect port is malformed") from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or port not in (None, 443)
    ):
        raise ValueError("blob redirect is outside the closed HTTPS policy")
    return location


def open_blob(opener, bearer, url):
    try:
        return opener.open(registry_request(url, bearer)), url
    except urllib.error.HTTPError as error:
        location = redirect_url(error, url)
        error.close()
    redirected = urllib.request.Request(location, headers={"User-Agent": USER_AGENT})
    try:
        response = opener.open(redirected)
    except urllib.error.HTTPError as error:
        if error.code in (301, 302, 303, 307, 308):
            error.close()
            raise ValueError("second blob redirect is forbidden") from None
        error.close()
        raise ValueError("redirected blob request failed") from None
    return response, location


def fetch_blob(opener, bearer, descriptor, destination, name):
    digest, expected_size = require_descriptor(descriptor, descriptor["mediaType"], name)
    url = f"{REGISTRY_ORIGIN}/v2/{REPOSITORY}/blobs/{digest}"
    temporary = destination.with_name(destination.name + ".partial")
    if destination.exists() or temporary.exists():
        raise FileExistsError(f"pre-existing {name} output")
    response, response_url = open_blob(opener, bearer, url)
    with response:
        require_exact_response(response, response_url)
        response_digest(response, digest)
        length = response.headers.get("Content-Length")
        if length is not None and (not length.isascii() or not length.isdecimal() or int(length) != expected_size):
            raise ValueError(f"{name} response length mismatch")
        observed_size = 0
        observed_hash = hashlib.sha256()
        with temporary.open("xb") as stream:
            while chunk := response.read(CHUNK):
                observed_size += len(chunk)
                if observed_size > expected_size:
                    raise ValueError(f"{name} exceeded its declared size")
                observed_hash.update(chunk)
                stream.write(chunk)
            stream.flush()
            os.fsync(stream.fileno())
    if observed_size != expected_size:
        raise ValueError(f"{name} size mismatch")
    if "sha256:" + observed_hash.hexdigest() != digest:
        raise ValueError(f"{name} checksum mismatch")
    os.replace(temporary, destination)
    return destination


def diff_id(path):
    observed = hashlib.sha256()
    with path.open("rb") as compressed, gzip.GzipFile(fileobj=compressed) as stream:
        while chunk := stream.read(CHUNK):
            observed.update(chunk)
    return "sha256:" + observed.hexdigest()


def json_bytes(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=False).encode() + b"\n"


def add_tar_bytes(bundle, name, payload):
    member = tarfile.TarInfo(name)
    member.size = len(payload)
    member.mode = 0o644
    member.mtime = 0
    member.uid = 0
    member.gid = 0
    member.uname = ""
    member.gname = ""
    bundle.addfile(member, io.BytesIO(payload))


def add_tar_path(bundle, name, path):
    member = tarfile.TarInfo(name)
    member.size = path.stat().st_size
    member.mode = 0o644
    member.mtime = 0
    member.uid = 0
    member.gid = 0
    member.uname = ""
    member.gname = ""
    with path.open("rb") as stream:
        bundle.addfile(member, stream)


def archive_hash(path):
    observed = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK):
            observed.update(chunk)
    return observed.hexdigest()


def parse_image(manifest_bytes_value, config_bytes_value, manifest_digest, config_digest):
    if "sha256:" + hashlib.sha256(manifest_bytes_value).hexdigest() != manifest_digest:
        raise ValueError("archive manifest digest mismatch")
    manifest = json.loads(manifest_bytes_value)
    if not isinstance(manifest, dict) or manifest.get("schemaVersion") != 2:
        raise ValueError("manifest schema mismatch")
    if manifest.get("mediaType") != OCI_MANIFEST:
        raise ValueError("manifest media type mismatch")
    config_descriptor = manifest.get("config")
    observed_config_digest, observed_config_size = require_descriptor(
        config_descriptor, OCI_CONFIG, "config"
    )
    if observed_config_digest != config_digest:
        raise ValueError("manifest config digest mismatch")
    if observed_config_size != len(config_bytes_value):
        raise ValueError("manifest config size mismatch")
    if "sha256:" + hashlib.sha256(config_bytes_value).hexdigest() != config_digest:
        raise ValueError("config checksum mismatch")
    config = json.loads(config_bytes_value)
    if not isinstance(config, dict) or config.get("architecture") != "amd64" or config.get("os") != "linux":
        raise ValueError("config platform mismatch")
    rootfs = config.get("rootfs")
    if not isinstance(rootfs, dict) or rootfs.get("type") != "layers":
        raise ValueError("config rootfs mismatch")
    diff_ids = rootfs.get("diff_ids")
    layers = manifest.get("layers")
    if not isinstance(layers, list) or len(layers) != 5:
        raise ValueError("manifest layer count mismatch")
    if not isinstance(diff_ids, list) or len(diff_ids) != len(layers):
        raise ValueError("config diff_id count mismatch")
    layer_digests = []
    for index, (layer, observed_diff_id) in enumerate(zip(layers, diff_ids, strict=True)):
        digest, _ = require_descriptor(layer, OCI_LAYER_GZIP, f"layer {index}")
        require_sha256_digest(observed_diff_id, f"diff_id {index}")
        layer_digests.append(digest)
    if len(set(layer_digests)) != len(layer_digests):
        raise ValueError("layer digests are not unique")
    return manifest, config, diff_ids


def build_archive(path, manifest_bytes_value, config_bytes_value, manifest, reference, blobs):
    manifest_digest = "sha256:" + hashlib.sha256(manifest_bytes_value).hexdigest()
    index = {
        "schemaVersion": 2,
        "mediaType": OCI_INDEX,
        "manifests": [
            {
                "mediaType": OCI_MANIFEST,
                "digest": manifest_digest,
                "size": len(manifest_bytes_value),
                "annotations": {REFERENCE_ANNOTATION: reference},
            }
        ],
    }
    entries = {
        "oci-layout": json_bytes({"imageLayoutVersion": "1.0.0"}),
        "index.json": json_bytes(index),
    }
    for digest, source in blobs.items():
        entries["blobs/sha256/" + digest.removeprefix("sha256:")] = source
    with tarfile.open(path, "x", format=tarfile.USTAR_FORMAT) as bundle:
        for name in sorted(entries):
            value = entries[name]
            if isinstance(value, bytes):
                add_tar_bytes(bundle, name, value)
            else:
                add_tar_path(bundle, name, value)


def archive_member_stream(bundle, member):
    stream = bundle.extractfile(member)
    if stream is None:
        raise ValueError("archive member has no bytes")
    return stream


def archive_member_bytes(bundle, member):
    with archive_member_stream(bundle, member) as stream:
        return stream.read()


def verify_archive(path, manifest_digest, config_digest, reference):
    expected_blob_names = None
    with tarfile.open(path, "r:") as bundle:
        members = bundle.getmembers()
        names = [member.name for member in members]
        if len(names) != len(set(names)):
            raise ValueError("archive has duplicate members")
        for member in members:
            parts = Path(member.name).parts
            if member.name.startswith("/") or ".." in parts or "\\" in member.name:
                raise ValueError("archive has an unsafe member")
            if not member.isfile() or member.issym() or member.islnk():
                raise ValueError("archive has a non-regular member")
            if (
                member.mode != 0o644
                or member.mtime != 0
                or member.uid != 0
                or member.gid != 0
                or member.uname
                or member.gname
            ):
                raise ValueError("archive member metadata mismatch")
        named = {member.name: member for member in members}
        if "oci-layout" not in named or "index.json" not in named:
            raise ValueError("archive layout members are missing")
        if archive_member_bytes(bundle, named["oci-layout"]) != json_bytes({"imageLayoutVersion": "1.0.0"}):
            raise ValueError("OCI layout mismatch")
        index_bytes = archive_member_bytes(bundle, named["index.json"])
        index = json.loads(index_bytes)
        expected_descriptor = {
            "mediaType": OCI_MANIFEST,
            "digest": manifest_digest,
            "size": None,
            "annotations": {REFERENCE_ANNOTATION: reference},
        }
        if not isinstance(index, dict) or index.get("schemaVersion") != 2 or index.get("mediaType") != OCI_INDEX:
            raise ValueError("OCI index mismatch")
        descriptors = index.get("manifests")
        if not isinstance(descriptors, list) or len(descriptors) != 1:
            raise ValueError("OCI index manifest count mismatch")
        descriptor = descriptors[0]
        manifest_name = "blobs/sha256/" + manifest_digest.removeprefix("sha256:")
        if manifest_name not in named:
            raise ValueError("archive manifest blob is missing")
        manifest_bytes_value = archive_member_bytes(bundle, named[manifest_name])
        expected_descriptor["size"] = len(manifest_bytes_value)
        if descriptor != expected_descriptor:
            raise ValueError("OCI index descriptor mismatch")
        config_name = "blobs/sha256/" + config_digest.removeprefix("sha256:")
        if config_name not in named:
            raise ValueError("archive config blob is missing")
        config_bytes_value = archive_member_bytes(bundle, named[config_name])
        manifest, config, diff_ids = parse_image(
            manifest_bytes_value, config_bytes_value, manifest_digest, config_digest
        )
        blob_digests = [manifest_digest, config_digest] + [layer["digest"] for layer in manifest["layers"]]
        expected_blob_names = {"blobs/sha256/" + digest.removeprefix("sha256:") for digest in blob_digests}
        expected_names = sorted({"oci-layout", "index.json"} | expected_blob_names)
        if names != expected_names:
            raise ValueError("archive member set or order mismatch")
        for index_value, (layer, expected_diff_id) in enumerate(zip(manifest["layers"], diff_ids, strict=True)):
            layer_name = "blobs/sha256/" + layer["digest"].removeprefix("sha256:")
            member = named[layer_name]
            if member.size != layer["size"]:
                raise ValueError(f"archive layer {index_value} size mismatch")
            with archive_member_stream(bundle, member) as stream:
                observed_compressed = hashlib.sha256()
                while chunk := stream.read(CHUNK):
                    observed_compressed.update(chunk)
            if "sha256:" + observed_compressed.hexdigest() != layer["digest"]:
                raise ValueError(f"archive layer {index_value} digest mismatch")
            observed_uncompressed = hashlib.sha256()
            with archive_member_stream(bundle, member) as compressed:
                with gzip.GzipFile(fileobj=compressed) as stream:
                    while chunk := stream.read(CHUNK):
                        observed_uncompressed.update(chunk)
            observed_diff_id = "sha256:" + observed_uncompressed.hexdigest()
            if observed_diff_id != expected_diff_id:
                raise ValueError(f"archive layer {index_value} diff_id mismatch")
        if named[config_name].size != manifest["config"]["size"]:
            raise ValueError("archive config size mismatch")
    return {
        "architecture": config["architecture"],
        "archive_sha256": archive_hash(path),
        "config": manifest["config"],
        "diff_ids": diff_ids,
        "layers": [
            {
                "digest": layer["digest"],
                "diff_id": diff_ids[index_value],
                "mediaType": layer["mediaType"],
                "size": layer["size"],
            }
            for index_value, layer in enumerate(manifest["layers"])
        ],
        "manifest": {
            "digest": manifest_digest,
            "mediaType": OCI_MANIFEST,
            "size": len(manifest_bytes_value),
        },
        "os": config["os"],
        "reference": reference,
        "schema": "io.nisavid.codiquary.base-oci-identity/v1",
    }


def write_file(path, payload):
    temporary = path.with_name(path.name + ".partial")
    if path.exists() or temporary.exists():
        raise FileExistsError(f"pre-existing output: {path.name}")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def acquire(metadata_output, publication, manifest_digest, config_digest, reference, opener=None):
    require_sha256_digest(manifest_digest, "accepted manifest digest")
    require_sha256_digest(config_digest, "accepted config digest")
    partial = publication.with_name(publication.name + ".partial")
    if publication.exists() or partial.exists():
        raise FileExistsError("base archive output already exists")
    partial.mkdir(mode=0o700)
    blob_root = partial / "blobs" / "sha256"
    blob_root.mkdir(parents=True, mode=0o700)
    opener = make_opener() if opener is None else opener
    bearer = token(opener)
    fetched_manifest = manifest_bytes(opener, bearer, manifest_digest)
    manifest_blob = blob_root / manifest_digest.removeprefix("sha256:")
    write_file(manifest_blob, fetched_manifest)
    manifest = json.loads(fetched_manifest)
    if not isinstance(manifest, dict) or manifest.get("mediaType") != OCI_MANIFEST:
        raise ValueError("base manifest media type mismatch")
    config_descriptor = manifest.get("config")
    observed_config_digest, _ = require_descriptor(config_descriptor, OCI_CONFIG, "config")
    if observed_config_digest != config_digest:
        raise ValueError("base manifest config digest mismatch")
    config_blob = fetch_blob(
        opener,
        bearer,
        config_descriptor,
        blob_root / config_digest.removeprefix("sha256:"),
        "config",
    )
    config_bytes_value = config_blob.read_bytes()
    manifest, config, diff_ids = parse_image(
        fetched_manifest, config_bytes_value, manifest_digest, config_digest
    )
    blobs = {manifest_digest: manifest_blob, config_digest: config_blob}
    for index_value, (layer, expected_diff_id) in enumerate(zip(manifest["layers"], diff_ids, strict=True)):
        layer_path = fetch_blob(
            opener,
            bearer,
            layer,
            blob_root / layer["digest"].removeprefix("sha256:"),
            f"layer {index_value}",
        )
        if diff_id(layer_path) != expected_diff_id:
            raise ValueError(f"layer {index_value} diff_id mismatch")
        blobs[layer["digest"]] = layer_path
    archive_partial = partial / "base.oci.tar.partial"
    build_archive(
        archive_partial,
        fetched_manifest,
        config_bytes_value,
        manifest,
        reference,
        blobs,
    )
    identity = verify_archive(archive_partial, manifest_digest, config_digest, reference)
    identity_bytes = json.dumps(identity, indent=2, sort_keys=True).encode() + b"\n"
    write_file(partial / "base-oci-identity.json", identity_bytes)
    os.replace(archive_partial, partial / "base.oci.tar")
    write_file(metadata_output / "manifest.json", fetched_manifest)
    write_file(metadata_output / "config.json", config_bytes_value)
    for path in partial.rglob("*"):
        os.chmod(path, 0o500 if path.is_dir() else 0o400)
    os.chmod(partial, 0o500)
    os.replace(partial, publication)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected metadata and base-archive output directories")
    acquire(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        "sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d",
        "sha256:ef460ef3675d3011ccfbd2bfd1c9239f04c044eee0cc0a3de6aecfd9f390bf26",
        "docker.io/library/rust@sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d",
    )


if __name__ == "__main__":
    main()
PY_OCI_METADATA

(
  cd "$CQ_INPUTS"
  sha256sum -c "$CQ_PROOF/source-archives.sha256"
)
(
  cd "$CQ_PUBLIC"
  printf '%s  %s\n' \
    ed16533e3dd876efc01a8b9198f5b94c00cae9a800aab1024bee7a0f99a7970a \
    docker-rust-bookworm-Dockerfile \
    cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d \
    rust-image-metadata/bookworm/manifest.json \
    ef460ef3675d3011ccfbd2bfd1c9239f04c044eee0cc0a3de6aecfd9f390bf26 \
    rust-image-metadata/bookworm/config.json \
    | sha256sum -c -
)

CQ_BASE_ARCHIVE_SHA256=$(python3 -I - "$CQ_BASE_IDENTITY" <<'PY_BASE_ARCHIVE_SHA256'
import json
import re
from pathlib import Path
import sys

identity = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
archive_sha256 = identity.get("archive_sha256")
if (
    identity.get("schema") != "io.nisavid.codiquary.base-oci-identity/v1"
    or not isinstance(archive_sha256, str)
    or re.fullmatch(r"[0-9a-f]{64}", archive_sha256) is None
):
    raise SystemExit("base OCI identity has no valid archive digest")
print(archive_sha256)
PY_BASE_ARCHIVE_SHA256
)
[[ "$CQ_BASE_ARCHIVE_SHA256" =~ ^[0-9a-f]{64}$ ]]

cq_oci_controller "$CQ_ACQ_STATE" "$CQ_STORAGE_OWNER" acquisition \
  "$CQ_ACQ_CONTROLLER" base-load \
  --controller-input "$CQ_BASE_ARCHIVE" "$CQ_BASE_ARCHIVE_SHA256" \
  load --input "$CQ_BASE_ARCHIVE" \
  >"$CQ_ACQ_LOGS/base-load.log" 2>&1
cq_oci_controller "$CQ_ACQ_STATE" "$CQ_STORAGE_OWNER" acquisition \
  "$CQ_ACQ_CONTROLLER" base-inspect \
  image inspect "$CQ_BASE" \
  >"$CQ_ACQ/base-image-inspect.json"

/usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/python3 -I - \
  "$CQ_ACQ/base-image-inspect.json" \
  "$CQ_PUBLIC/rust-image-metadata/bookworm/manifest.json" \
  "$CQ_PUBLIC/rust-image-metadata/bookworm/config.json" \
  "$CQ_BASE_IDENTITY" <<'PY_BASE_INSPECT'
import hashlib
import json
from pathlib import Path
import sys

inspection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
manifest_bytes = Path(sys.argv[2]).read_bytes()
config_bytes = Path(sys.argv[3]).read_bytes()
identity = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))
manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
config_sha256 = hashlib.sha256(config_bytes).hexdigest()
if manifest_sha256 != "cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d":
    raise SystemExit("base manifest digest drift")
if config_sha256 != "ef460ef3675d3011ccfbd2bfd1c9239f04c044eee0cc0a3de6aecfd9f390bf26":
    raise SystemExit("base config digest drift")
if len(inspection) != 1:
    raise SystemExit("expected one base image inspection")
image = inspection[0]
if image["Digest"] != "sha256:" + manifest_sha256:
    raise SystemExit("base inspection manifest mismatch")
if image["Id"].removeprefix("sha256:") != config_sha256:
    raise SystemExit("base inspection config mismatch")
if image["Architecture"] != "amd64" or image["Os"] != "linux":
    raise SystemExit("base inspection platform mismatch")
if image["RootFS"]["Layers"] != identity["diff_ids"]:
    raise SystemExit("base inspection rootfs mismatch")
PY_BASE_INSPECT

CQ_EMPTY_STDIN="$CQ_ACQ_EVIDENCE/empty-stdin"
: > "$CQ_EMPTY_STDIN"
chmod 400 "$CQ_EMPTY_STDIN"
# The single-quoted program expands in the container.
# shellcheck disable=SC2016
cq_oci_controller "$CQ_ACQ_STATE" "$CQ_STORAGE_OWNER" acquisition \
  "$CQ_ACQ_CONTROLLER" debian-acquisition \
  --controller-stdin "$CQ_EMPTY_STDIN" "$CQ_EMPTY_CONFIG_SHA256" \
  run --rm --pull=never --network=pasta \
  --security-opt=no-new-privileges \
  --mount "type=bind,src=$CQ_ACQ,dst=/out,rw=true" \
  "$CQ_BASE" /bin/bash -c '
    set -euo pipefail

    dpkg-query -W > /out/base-packages.txt
    rustup component list --installed > /out/base-rust-components.txt
    for tool in cmake python3 ip; do
      if command -v "$tool"; then
        command -v "$tool"
      else
        printf "missing:%s\n" "$tool"
      fi
    done > /out/base-tool-paths.txt

    printf "%s\n" \
      "deb [check-valid-until=no] https://snapshot.debian.org/archive/debian/20260825T000000Z/ bookworm main" \
      > /out/debian.sources.list
    mkdir -p /out/apt-lists/partial /out/debs/partial
    chmod 1777 /out/apt-lists /out/apt-lists/partial /out/debs /out/debs/partial

    apt_options=(
      -o Dir::Etc::sourcelist=/out/debian.sources.list
      -o Dir::Etc::sourceparts=-
      -o Dir::State::lists=/out/apt-lists
      -o Dir::Cache::archives=/out/debs
      -o Acquire::Check-Valid-Until=false
    )

    apt-get "${apt_options[@]}" update
    apt-cache "${apt_options[@]}" policy \
      cmake libclang-14-dev python3 iproute2 \
      > /out/requested-package-policy.txt
    apt-get "${apt_options[@]}" --download-only --assume-yes \
      --no-install-recommends install \
      cmake libclang-14-dev python3 iproute2

    # The optional empty APT archive lock is acquisition housekeeping, not an
    # executor input.
    if [[ -e /out/debs/lock || -L /out/debs/lock ]]; then
      test -f /out/debs/lock
      test ! -L /out/debs/lock
      test ! -s /out/debs/lock
      rm -- /out/debs/lock
    fi

    (
      cd /out/debs
      find . -maxdepth 1 -type f -name "*.deb" -print \
        | LC_ALL=C sort \
        | while IFS= read -r archive; do sha256sum "$archive"; done \
        > /out/debs.sha256
    )
    find /out/debs -maxdepth 1 -type f -name "*.deb" -print \
      | LC_ALL=C sort \
      | while IFS= read -r archive; do
          printf "%s\t%s\t%s\t%s\n" \
            "$(basename "$archive")" \
            "$(dpkg-deb -f "$archive" Package)" \
            "$(dpkg-deb -f "$archive" Version)" \
            "$(dpkg-deb -f "$archive" Architecture)"
        done > /out/deb-packages.tsv
    (
      cd /out
      find apt-lists -type f -print \
        | LC_ALL=C sort \
        | while IFS= read -r file; do sha256sum "$file"; done \
        > apt-lists.sha256
    )
    rm -rf /out/apt-lists/partial /out/debs/partial
  ' >"$CQ_ACQ_LOGS/debian-acquisition.log" 2>&1

CQ_RUST_DIST="$CQ_ACQ/rust-dist"
mkdir "$CQ_RUST_DIST"
cq_download_public \
  https://static.rust-lang.org/dist/channel-rust-1.98.1.toml \
  "$CQ_RUST_DIST/channel-rust-1.98.1.toml" \
  a7c8774a5fd8441c997d94c029776cbc5eb111e9d72ab5d256fa69866644347e
cq_download_public \
  https://static.rust-lang.org/dist/channel-rust-1.98.1.toml.sha256 \
  "$CQ_RUST_DIST/channel-rust-1.98.1.toml.sha256" \
  48632299e2889ef236ef5411123148c86baef9816a662af28e98784771484260
expected_channel=$(/usr/bin/awk '{print $1}' \
  "$CQ_RUST_DIST/channel-rust-1.98.1.toml.sha256")
actual_channel=$(/usr/bin/sha256sum \
  "$CQ_RUST_DIST/channel-rust-1.98.1.toml" | /usr/bin/awk '{print $1}')
test "$actual_channel" = "$expected_channel"

/usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/python3 -I - \
  "$CQ_RUST_DIST" <<'PY_RUST_COMPONENTS'
import hashlib
import json
import os
from pathlib import Path
import sys
import tomllib
import urllib.parse
import urllib.request

output = Path(sys.argv[1])
manifest = tomllib.loads(
    (output / "channel-rust-1.98.1.toml").read_text(encoding="utf-8")
)
target = "x86_64-unknown-linux-gnu"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
receipt = []

for package in ("rustfmt-preview", "clippy-preview"):
    entry = manifest["pkg"][package]["target"][target]
    if not entry.get("available", False):
        raise SystemExit(f"unavailable Rust component: {package} {target}")
    url = entry["xz_url"]
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "static.rust-lang.org":
        raise SystemExit(f"unexpected Rust component origin: {url}")
    expected = entry["xz_hash"]
    destination = output / Path(parsed.path).name
    temporary = output / (destination.name + ".partial")
    digest = hashlib.sha256()
    request = urllib.request.Request(
        url, headers={"User-Agent": "codiquary-public-input-restoration/1"}
    )
    with opener.open(request) as response, temporary.open("xb") as stream:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            stream.write(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        raise SystemExit(f"Rust component checksum mismatch: {package}")
    os.replace(temporary, destination)
    receipt.append(
        {
            "file": destination.name,
            "package": package,
            "sha256": actual,
            "target": target,
            "url": url,
        }
    )

(output / "components.json").write_text(
    json.dumps(receipt, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
PY_RUST_COMPONENTS

CQ_RUST_INPUTS_TMP="$CQ_ACQ_EVIDENCE/.rust-dist-inputs.sha256.partial"
test ! -e "$CQ_RUST_INPUTS_TMP"
(
  cd "$CQ_RUST_DIST"
  find . -maxdepth 1 -type f ! -name inputs.sha256 -print \
    | LC_ALL=C sort \
    | while IFS= read -r file; do sha256sum "$file"; done
) > "$CQ_RUST_INPUTS_TMP"
/usr/bin/mv --no-target-directory \
  "$CQ_RUST_INPUTS_TMP" "$CQ_RUST_DIST/inputs.sha256"
(cd "$CQ_RUST_DIST" && sha256sum --check --strict inputs.sha256)

(
  cd "$CQ_ACQ"
  sha256sum --check --strict apt-lists.sha256
  (cd debs && sha256sum --check --strict ../debs.sha256)
  (cd rust-dist && sha256sum --check --strict inputs.sha256)
)

install -m 0644 "$CQ_PROOF/executor/inputs.sha256" \
  "$CQ_ACQ_EVIDENCE/committed-inputs.sha256"
: > "$CQ_ACQ_EVIDENCE/restored-inputs.sha256"
: > "$CQ_ACQ_EVIDENCE/input-classification.tsv"
while read -r committed relative; do
  case "$relative" in
    base/image-inspect.json)
      source="$CQ_ACQ/base-image-inspect.json"
      class=generated-observation
      ;;
    base/Dockerfile)
      source="$CQ_PUBLIC/docker-rust-bookworm-Dockerfile"
      class=reproducible-source
      ;;
    base/manifest.json|base/config.json)
      source="$CQ_PUBLIC/rust-image-metadata/bookworm/${relative##*/}"
      class=reproducible-source
      ;;
    apt-lists/*_InRelease|apt-lists/*_Packages.lz4|debs/*.deb|\
    rust-dist/channel-rust-1.98.1.toml|\
    rust-dist/channel-rust-1.98.1.toml.sha256|\
    rust-dist/clippy-1.98.1-x86_64-unknown-linux-gnu.tar.xz|\
    rust-dist/rustfmt-1.98.1-x86_64-unknown-linux-gnu.tar.xz)
      source="$CQ_ACQ/$relative"
      class=reproducible-source
      ;;
    debian.sources.list)
      source="$CQ_ACQ/$relative"
      class=fixed-recipe
      ;;
    *)
      source="$CQ_ACQ/$relative"
      class=generated-observation
      ;;
  esac
  test -f "$source" && test ! -L "$source"
  actual=$(sha256sum "$source" | awk '{print $1}')
  printf '%s  %s\n' "$actual" "$relative" \
    >> "$CQ_ACQ_EVIDENCE/restored-inputs.sha256"
  printf '%s\t%s\n' "$relative" "$class" \
    >> "$CQ_ACQ_EVIDENCE/input-classification.tsv"
  if [[ "$class" != generated-observation ]]; then
    test "$actual" = "$committed"
  fi
done < "$CQ_PROOF/executor/inputs.sha256"

awk '$2 != "base/Dockerfile" && $2 != "base/manifest.json" && \
  $2 != "base/config.json" {print $2}' \
  "$CQ_PROOF/executor/inputs.sha256" | LC_ALL=C sort \
  > "$CQ_ACQ_EVIDENCE/expected-executor-inputs.txt"
find "$CQ_ACQ" -type f -printf '%P\n' \
  | sed 's|^base-image-inspect\.json$|base/image-inspect.json|' \
  | LC_ALL=C sort \
  > "$CQ_ACQ_EVIDENCE/actual-executor-inputs.txt"
cmp "$CQ_ACQ_EVIDENCE/expected-executor-inputs.txt" \
  "$CQ_ACQ_EVIDENCE/actual-executor-inputs.txt"

input_diff_status=0
(
  cd "$CQ_ACQ_EVIDENCE"
  diff -u committed-inputs.sha256 restored-inputs.sha256 > input-diff.txt
) || input_diff_status=$?
test "$input_diff_status" -le 1

for receipt in base-load base-inspect debian-acquisition; do
  test "$(cq_controller_receipt_status \
    "$CQ_ACQ_CONTROLLER/controller/$receipt")" -eq 0
done

(
  cd "$CQ_RESTORATION_ROOT"
  find public-sources executor-documentation executor-inputs base-archive \
    acquisition-evidence -type f \
    ! -name restoration-files.sha256 -print \
    | LC_ALL=C sort \
    | while IFS= read -r file; do sha256sum "$file"; done \
    > acquisition-evidence/restoration-files.sha256
  sha256sum --check --strict acquisition-evidence/restoration-files.sha256
  grep -Fx \
    "$CQ_ACQ_SOURCE_BINDING_SHA256  acquisition-evidence/source-binding.tsv" \
    acquisition-evidence/restoration-files.sha256
)
CQ_ACQ_RETIREMENT_EVIDENCE_SHA256=$(sha256sum \
  "$CQ_ACQ_EVIDENCE/restoration-files.sha256" | awk '{print $1}')
cq_retire_podman_state \
  "$CQ_ACQ_STATE" "$CQ_STORAGE_OWNER" acquisition \
  "$CQ_ACQ_CONTROLLER" acquisition \
  "$CQ_ACQ_EVIDENCE/restoration-files.sha256" \
  "$CQ_ACQ_RETIREMENT_EVIDENCE_SHA256"
```

The 40 committed executor-input entries have three evidence classes. The fixed
Git Dockerfile, content-addressed OCI manifest and config, two Debian snapshot
index files, 19 Debian archives, Rust channel manifest and checksum, and two
Rust component archives are reproducible source bytes. `debian.sources.list`
is fixed recipe data. The other 11 entries are generated observations or
mechanical projections: local base inspection and inventories, APT state and
policy, package and checksum projections, and Rust component and checksum
projections. They remain observations even when their bytes reproduce.
Acquisition requires every reproducible source and fixed recipe
digest to match its committed digest. It records generated-byte differences
without treating historical equality as a prerequisite. Construction does
require equality: it accepts only a restoration root whose acquisition
recorded the revision and guide SHA-256 at which construction runs, and it
checks all 40 entries, generated observations included, against that
revision's committed manifest.

Freeze the complete restoration root without rewriting any receipt. Review the
separate `base-archive/` blob set, deterministic archive, identity,
`restoration-files.sha256`, every completed controller receipt,
`input-classification.tsv`, and `input-diff.txt`. The base archive outputs do
not change the 40-entry executor-input manifest or its 37 restored acquisition
paths. A reproducible-source mismatch stops restoration. A restoration root in
which a generated observation differs from its committed digest is review
evidence and cannot be a construction input. Review the new bytes and their
derivation, replace only those entries in `executor/inputs.sha256`, update the
Containerfile's embedded input-manifest digest to the SHA-256 of the completed
manifest, and commit both. Renew every affected source focus, then repeat
acquisition at the reviewed revision into a new restoration root. Construction
proceeds only from a root whose generated observations all equal that
revision's committed digests. `base/image-inspect.json` is the engine's raw
inspection output: it includes the storage driver's name and paths under the
acquisition store's root, so a repeated acquisition reproduces it only with
the same storage driver and the same store path, which contains the storage
owner. This procedure does not yet establish a sequence of acquisitions that
converges on a manifest that construction accepts. Matching bytes still
require this fresh receipt and review; equality does not turn the historical
run into current evidence.

Acquisition, construction, and execution are coordinator-owned phases. Call
`cq_prepare_podman_state` once for each fresh acquisition, construction, and
execution state before its first controller action. Construction revalidates
and loads the same reviewed base archive into fresh Podman state. It has no
Cargo home and its context contains only the reviewed Containerfile, input
manifest, and public input bytes. The source bundle is reviewed before
construction. The held archive must preserve the accepted base
platform-manifest, config, compressed-layer, and rootfs diff-ID sets; a changed
byte or relationship stops before load or build. The build itself uses
`--network=none --pull=never`. After iproute2 is installed
from held bytes, a build stage requires empty IPv4 and IPv6 route tables and
`ENETUNREACH` for both numeric TEST-NET probes. Its completed receipt is
retained in the image and repeated in the later preflight; the controller's
build argv and the build log bind that observation to the network-denied build.

Use this exact staging and offline-construction procedure after the source and
input bundle receives a clean review. It does not execute the derived image or
any proof candidate. Set `CQ_EXPECTED_REVISION` and
`CQ_EXPECTED_GUIDE_SHA256` to that review's source binding. Set
`CQ_ACQ_EVIDENCE` to the frozen acquisition evidence directory and
`CQ_EXPECTED_ACQUISITION_MANIFEST_SHA256` to the reviewed SHA-256 of its
`restoration-files.sha256`.

```sh
set -euo pipefail

CQ_EXPECTED_REVISION=${CQ_EXPECTED_REVISION:?set the reviewed Git revision}
CQ_EXPECTED_GUIDE_SHA256=${CQ_EXPECTED_GUIDE_SHA256:?set the reviewed guide SHA-256}
CQ_EXPECTED_ACQUISITION_MANIFEST_SHA256=${CQ_EXPECTED_ACQUISITION_MANIFEST_SHA256:?set the reviewed acquisition-manifest SHA-256}
CQ_STORAGE_OWNER=${CQ_STORAGE_OWNER:?set the same receipt-safe task storage owner}
[[ "$CQ_EXPECTED_REVISION" =~ ^[0-9a-f]{40}$ ]]
[[ "$CQ_EXPECTED_GUIDE_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_EXPECTED_ACQUISITION_MANIFEST_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_STORAGE_OWNER" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]]
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_GUIDE="$CQ_REPO/docs/agents/replay-exact-target-tough-proof.md"
CQ_OBSERVED_REVISION=$(git -C "$CQ_REPO" rev-parse --verify HEAD)
test "$CQ_OBSERVED_REVISION" = "$CQ_EXPECTED_REVISION"
test -z "$(git -C "$CQ_REPO" status --porcelain=v1 --untracked-files=all)"
test -f "$CQ_GUIDE" && test ! -L "$CQ_GUIDE"
CQ_OBSERVED_GUIDE_SHA256=$(sha256sum "$CQ_GUIDE" | awk '{print $1}')
test "$CQ_OBSERVED_GUIDE_SHA256" = "$CQ_EXPECTED_GUIDE_SHA256"

CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_ACQ=${CQ_ACQ:?set the frozen executor-acquisition directory}
CQ_ACQ_EVIDENCE=${CQ_ACQ_EVIDENCE:?set the frozen acquisition-evidence directory}
CQ_PUBLIC=${CQ_PUBLIC:?set the frozen public executor-documentation directory}
CQ_BASE_ARCHIVE_ROOT=${CQ_BASE_ARCHIVE_ROOT:?set the reviewed base-archive directory}
CQ_BASE_ARCHIVE="$CQ_BASE_ARCHIVE_ROOT/base.oci.tar"
CQ_BASE_IDENTITY="$CQ_BASE_ARCHIVE_ROOT/base-oci-identity.json"
CQ_BUILD=${CQ_BUILD:?set a fresh task-owned executor-build directory}
CQ_BUILD_STATE="$CQ_PODMAN_STORAGE_PARENT/$CQ_STORAGE_OWNER/construction"
CQ_BUILD_EVIDENCE=${CQ_BUILD_EVIDENCE:?set a fresh task-owned build-evidence directory}
CQ_BASE=docker.io/library/rust@sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d
CQ_TAG=localhost/codiquary-tough-proof:cycle-3-reviewed-source

[[ "$CQ_ACQ_EVIDENCE" = /* && "$CQ_ACQ_EVIDENCE" != *$'\n'* ]]
CQ_RESTORATION_ROOT=$(dirname "$CQ_ACQ_EVIDENCE")
test -d "$CQ_RESTORATION_ROOT" && test ! -L "$CQ_RESTORATION_ROOT"
test "$CQ_ACQ_EVIDENCE" = "$CQ_RESTORATION_ROOT/acquisition-evidence"
test "$CQ_ACQ" = "$CQ_RESTORATION_ROOT/executor-inputs"
test "$CQ_PUBLIC" = "$CQ_RESTORATION_ROOT/executor-documentation"
test "$CQ_BASE_ARCHIVE_ROOT" = "$CQ_RESTORATION_ROOT/base-archive"
for directory in \
  "$CQ_ACQ" "$CQ_PUBLIC" "$CQ_BASE_ARCHIVE_ROOT" "$CQ_ACQ_EVIDENCE" \
  "$CQ_ACQ_EVIDENCE/host-only-controller"; do
  test -d "$directory" && test ! -L "$directory"
done
CQ_ACQUISITION_MANIFEST="$CQ_ACQ_EVIDENCE/restoration-files.sha256"
test -f "$CQ_ACQUISITION_MANIFEST" && test ! -L "$CQ_ACQUISITION_MANIFEST"
CQ_OBSERVED_ACQUISITION_MANIFEST_SHA256=$(sha256sum \
  "$CQ_ACQUISITION_MANIFEST" | awk '{print $1}')
test "$CQ_OBSERVED_ACQUISITION_MANIFEST_SHA256" = \
  "$CQ_EXPECTED_ACQUISITION_MANIFEST_SHA256"
cmp -s \
  <(printf 'revision\t%s\nguide_sha256\t%s\n' \
    "$CQ_OBSERVED_REVISION" "$CQ_OBSERVED_GUIDE_SHA256") \
  "$CQ_ACQ_EVIDENCE/source-binding.tsv"
(
  cd "$CQ_RESTORATION_ROOT"
  sha256sum --check --strict acquisition-evidence/restoration-files.sha256
)
CQ_ACQ_CONTROLLER="$CQ_ACQ_EVIDENCE/host-only-controller"
CQ_ACQ_RETIREMENT="$CQ_ACQ_CONTROLLER/storage-retirement/acquisition.json"
cq_storage_retirement_status \
  "$CQ_ACQ_RETIREMENT" "$CQ_STORAGE_OWNER" "$CQ_BUILD_STATE"
for receipt in "base-load" "base-inspect" "debian-acquisition"; do
  test "$(cq_controller_receipt_status \
    "$CQ_ACQ_CONTROLLER/controller/$receipt")" -eq 0
done
# Prerequisite-evidence gate ends before output creation.

test ! -e "$CQ_BUILD"
test ! -e "$CQ_BUILD_STATE"
test ! -e "$CQ_BUILD_EVIDENCE"
mkdir -p "$CQ_BUILD/context/inputs/base" \
  "$CQ_BUILD_EVIDENCE/host-only-controller"
chmod 700 "$CQ_BUILD_EVIDENCE/host-only-controller"
printf 'revision\t%s\nguide_sha256\t%s\n' \
  "$CQ_OBSERVED_REVISION" "$CQ_OBSERVED_GUIDE_SHA256" \
  > "$CQ_BUILD_EVIDENCE/source-binding.tsv"
printf '%s  %s\n' \
  "$CQ_OBSERVED_ACQUISITION_MANIFEST_SHA256" "$CQ_ACQUISITION_MANIFEST" \
  > "$CQ_BUILD_EVIDENCE/acquisition-manifest.sha256"
sha256sum --check --strict \
  "$CQ_BUILD_EVIDENCE/acquisition-manifest.sha256"
cq_prepare_podman_state \
  "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_ACQ_RETIREMENT"

python3 - "$CQ_BUILD/context" "$CQ_BUILD_STATE" "$CQ_BASE_ARCHIVE_ROOT" \
  "$CQ_BUILD_EVIDENCE/host-only-controller" <<'PY'
from pathlib import Path
import sys

context, build_state, base_archive, receipts = (
    Path(value).resolve() for value in sys.argv[1:]
)
for name, protected in (
    ("build state", build_state),
    ("base archive", base_archive),
    ("controller receipts", receipts),
):
    if context == protected or context in protected.parents or protected in context.parents:
        raise SystemExit(f"build context overlaps {name}")
PY

install -m 0644 "$CQ_PROOF/executor/Containerfile" \
  "$CQ_BUILD/context/Containerfile"
install -m 0644 "$CQ_PROOF/executor/inputs.sha256" \
  "$CQ_BUILD/context/inputs.sha256"
install -m 0644 "$CQ_PUBLIC/docker-rust-bookworm-Dockerfile" \
  "$CQ_BUILD/context/inputs/base/Dockerfile"
install -m 0644 "$CQ_PUBLIC/rust-image-metadata/bookworm/manifest.json" \
  "$CQ_BUILD/context/inputs/base/manifest.json"
install -m 0644 "$CQ_PUBLIC/rust-image-metadata/bookworm/config.json" \
  "$CQ_BUILD/context/inputs/base/config.json"

while read -r expected relative; do
  case "$relative" in
    base/Dockerfile|base/manifest.json|base/config.json) continue ;;
    base/image-inspect.json) source="$CQ_ACQ/base-image-inspect.json" ;;
    *) source="$CQ_ACQ/$relative" ;;
  esac
  test -f "$source"
  install -D -m 0644 "$source" "$CQ_BUILD/context/inputs/$relative"
done < "$CQ_PROOF/executor/inputs.sha256"

(
  cd "$CQ_BUILD/context/inputs"
  sha256sum --check ../inputs.sha256
  sha256sum --check apt-lists.sha256
  (cd debs && sha256sum --check ../debs.sha256)
  (cd rust-dist && sha256sum --check inputs.sha256)
)
awk '{print $2}' "$CQ_BUILD/context/inputs.sha256" | LC_ALL=C sort \
  > "$CQ_BUILD/expected-inputs.txt"
find "$CQ_BUILD/context/inputs" -type f -printf '%P\n' | LC_ALL=C sort \
  > "$CQ_BUILD/actual-inputs.txt"
cmp "$CQ_BUILD/expected-inputs.txt" "$CQ_BUILD/actual-inputs.txt"
sha256sum "$CQ_BUILD/context/Containerfile" \
  "$CQ_BUILD/context/inputs.sha256" \
  > "$CQ_BUILD_EVIDENCE/executor-source.sha256"

CQ_BUILD_CONTROLLER="$CQ_BUILD_EVIDENCE/host-only-controller"

python3 -I - "$CQ_BASE_ARCHIVE" "$CQ_BASE_IDENTITY" <<'PY_BASE_ARCHIVE_VALIDATE'
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tarfile

OCI_MANIFEST = "application/vnd.oci.image.manifest.v1+json"
OCI_CONFIG = "application/vnd.oci.image.config.v1+json"
OCI_LAYER_GZIP = "application/vnd.oci.image.layer.v1.tar+gzip"
OCI_INDEX = "application/vnd.oci.image.index.v1+json"
REFERENCE = "docker.io/library/rust@sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d"
MANIFEST_DIGEST = "sha256:cdb2da72943ec036bf0c731ef5ac9e5fb2b1d17d3a9256a581bad64cf6fc093d"
CONFIG_DIGEST = "sha256:ef460ef3675d3011ccfbd2bfd1c9239f04c044eee0cc0a3de6aecfd9f390bf26"
CHUNK = 1024 * 1024


def sha256_stream(stream):
    observed = hashlib.sha256()
    while chunk := stream.read(CHUNK):
        observed.update(chunk)
    return observed.hexdigest()


def member_stream(bundle, member):
    stream = bundle.extractfile(member)
    if stream is None:
        raise ValueError("archive member has no data")
    return stream


def member_bytes(bundle, member):
    with member_stream(bundle, member) as stream:
        return stream.read()


archive = Path(sys.argv[1])
identity_path = Path(sys.argv[2])
if not archive.is_file() or archive.is_symlink():
    raise SystemExit("base archive is not a regular held file")
if not identity_path.is_file() or identity_path.is_symlink():
    raise SystemExit("base identity is not a regular held file")
recorded_identity = json.loads(identity_path.read_text(encoding="utf-8"))
with archive.open("rb") as stream:
    observed_archive_sha256 = sha256_stream(stream)
if recorded_identity.get("archive_sha256") != observed_archive_sha256:
    raise SystemExit("base archive receipt digest mismatch")

with tarfile.open(archive, "r:") as bundle:
    members = bundle.getmembers()
    names = [member.name for member in members]
    if len(names) != len(set(names)):
        raise SystemExit("base archive has duplicate members")
    index_candidates = [member for member in members if member.name == "index.json"]
    if len(index_candidates) == 1 and index_candidates[0].isfile():
        preliminary_index = json.loads(member_bytes(bundle, index_candidates[0]))
        preliminary_descriptors = preliminary_index.get("manifests")
        if (
            isinstance(preliminary_descriptors, list)
            and len(preliminary_descriptors) == 1
            and preliminary_descriptors[0].get("digest") != MANIFEST_DIGEST
        ):
            raise SystemExit("base archive exact manifest mismatch")
    for member in members:
        if (
            member.name.startswith("/")
            or ".." in Path(member.name).parts
            or "\\" in member.name
            or not member.isfile()
            or member.issym()
            or member.islnk()
        ):
            raise SystemExit("base archive has an unsafe or non-regular member")
        if (
            member.mode != 0o644
            or member.mtime != 0
            or member.uid != 0
            or member.gid != 0
            or member.uname
            or member.gname
        ):
            raise SystemExit("base archive member metadata mismatch")
    named = {member.name: member for member in members}
    try:
        layout_member = named["oci-layout"]
        index_member = named["index.json"]
        manifest_name = "blobs/sha256/" + MANIFEST_DIGEST.removeprefix("sha256:")
        config_name = "blobs/sha256/" + CONFIG_DIGEST.removeprefix("sha256:")
        manifest_member = named[manifest_name]
        config_member = named[config_name]
    except KeyError as error:
        raise SystemExit(f"base archive member is missing: {error.args[0]}") from None
    if member_bytes(bundle, layout_member) != b'{"imageLayoutVersion":"1.0.0"}\n':
        raise SystemExit("base archive OCI layout mismatch")
    index = json.loads(member_bytes(bundle, index_member))
    expected_index = {
        "schemaVersion": 2,
        "mediaType": OCI_INDEX,
        "manifests": [
            {
                "mediaType": OCI_MANIFEST,
                "digest": MANIFEST_DIGEST,
                "size": manifest_member.size,
                "annotations": {"org.opencontainers.image.ref.name": REFERENCE},
            }
        ],
    }
    if index != expected_index:
        raise SystemExit("base archive OCI index mismatch")
    manifest_bytes = member_bytes(bundle, manifest_member)
    if "sha256:" + hashlib.sha256(manifest_bytes).hexdigest() != MANIFEST_DIGEST:
        raise SystemExit("base archive exact manifest mismatch")
    manifest = json.loads(manifest_bytes)
    if manifest.get("schemaVersion") != 2 or manifest.get("mediaType") != OCI_MANIFEST:
        raise SystemExit("base archive manifest shape mismatch")
    config_descriptor = manifest.get("config")
    if not isinstance(config_descriptor, dict) or config_descriptor != {
        "digest": CONFIG_DIGEST,
        "mediaType": OCI_CONFIG,
        "size": config_member.size,
    }:
        raise SystemExit("base archive config descriptor mismatch")
    config_bytes = member_bytes(bundle, config_member)
    if "sha256:" + hashlib.sha256(config_bytes).hexdigest() != CONFIG_DIGEST:
        raise SystemExit("base archive config digest mismatch")
    config = json.loads(config_bytes)
    if config.get("architecture") != "amd64" or config.get("os") != "linux":
        raise SystemExit("base archive platform mismatch")
    rootfs = config.get("rootfs")
    if not isinstance(rootfs, dict) or rootfs.get("type") != "layers":
        raise SystemExit("base archive rootfs mismatch")
    diff_ids = rootfs.get("diff_ids")
    layers = manifest.get("layers")
    if not isinstance(layers, list) or len(layers) != 5:
        raise SystemExit("base archive layer count mismatch")
    if not isinstance(diff_ids, list) or len(diff_ids) != len(layers):
        raise SystemExit("base archive diff_id count mismatch")
    expected_names = {"oci-layout", "index.json", manifest_name, config_name}
    observed_layers = []
    for index_value, (layer, expected_diff_id) in enumerate(zip(layers, diff_ids, strict=True)):
        if not isinstance(layer, dict) or layer.get("mediaType") != OCI_LAYER_GZIP:
            raise SystemExit(f"base archive layer {index_value} media type mismatch")
        digest = layer.get("digest")
        size = layer.get("size")
        if (
            not isinstance(digest, str)
            or not digest.startswith("sha256:")
            or len(digest) != 71
            or any(character not in "0123456789abcdef" for character in digest.removeprefix("sha256:"))
            or type(size) is not int
            or size < 0
        ):
            raise SystemExit(f"base archive layer {index_value} descriptor mismatch")
        layer_name = "blobs/sha256/" + digest.removeprefix("sha256:")
        expected_names.add(layer_name)
        try:
            layer_member = named[layer_name]
        except KeyError:
            raise SystemExit(f"base archive layer {index_value} is missing") from None
        if layer_member.size != size:
            raise SystemExit(f"base archive layer {index_value} size mismatch")
        with member_stream(bundle, layer_member) as stream:
            if "sha256:" + sha256_stream(stream) != digest:
                raise SystemExit(f"base archive layer {index_value} digest mismatch")
        with member_stream(bundle, layer_member) as compressed:
            with gzip.GzipFile(fileobj=compressed) as stream:
                observed_diff_id = "sha256:" + sha256_stream(stream)
        if observed_diff_id != expected_diff_id:
            raise SystemExit(f"base archive layer {index_value} diff_id mismatch")
        observed_layers.append(
            {
                "digest": digest,
                "diff_id": expected_diff_id,
                "mediaType": OCI_LAYER_GZIP,
                "size": size,
            }
        )
    if names != sorted(expected_names):
        raise SystemExit("base archive member set or order mismatch")

observed_identity = {
    "architecture": "amd64",
    "archive_sha256": observed_archive_sha256,
    "config": config_descriptor,
    "diff_ids": diff_ids,
    "layers": observed_layers,
    "manifest": {
        "digest": MANIFEST_DIGEST,
        "mediaType": OCI_MANIFEST,
        "size": len(manifest_bytes),
    },
    "os": "linux",
    "reference": REFERENCE,
    "schema": "io.nisavid.codiquary.base-oci-identity/v1",
}
if recorded_identity != observed_identity:
    raise SystemExit("base archive identity content mismatch")
PY_BASE_ARCHIVE_VALIDATE

CQ_BASE_ARCHIVE_SHA256=$(python3 -I - "$CQ_BASE_IDENTITY" <<'PY_BUILD_BASE_ARCHIVE_SHA256'
import json
import re
from pathlib import Path
import sys

identity = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
archive_sha256 = identity.get("archive_sha256")
if (
    identity.get("schema") != "io.nisavid.codiquary.base-oci-identity/v1"
    or not isinstance(archive_sha256, str)
    or re.fullmatch(r"[0-9a-f]{64}", archive_sha256) is None
):
    raise SystemExit("base OCI identity has no valid archive digest")
print(archive_sha256)
PY_BUILD_BASE_ARCHIVE_SHA256
)
[[ "$CQ_BASE_ARCHIVE_SHA256" =~ ^[0-9a-f]{64}$ ]]

cq_oci_controller "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" base-load \
  --controller-input "$CQ_BASE_ARCHIVE" "$CQ_BASE_ARCHIVE_SHA256" \
  load \
  --input "$CQ_BASE_ARCHIVE" \
  > "$CQ_BUILD_EVIDENCE/base-load.txt"
cq_oci_controller "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" base-inspect \
  image inspect "$CQ_BASE" \
  > "$CQ_BUILD_EVIDENCE/base-after-load.json"
python3 -I - "$CQ_BUILD_EVIDENCE/base-after-load.json" \
  "$CQ_BASE_IDENTITY" <<'PY_BUILD_BASE_INSPECT'
import json
from pathlib import Path
import sys

inspection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
identity = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
if len(inspection) != 1:
    raise SystemExit("expected one build base inspection")
image = inspection[0]
if image["Digest"] != identity["manifest"]["digest"]:
    raise SystemExit("build base manifest mismatch")
if image["Id"].removeprefix("sha256:") != identity["config"]["digest"].removeprefix("sha256:"):
    raise SystemExit("build base config mismatch")
if image["Architecture"] != identity["architecture"] or image["Os"] != identity["os"]:
    raise SystemExit("build base platform mismatch")
if image["RootFS"]["Layers"] != identity["diff_ids"]:
    raise SystemExit("build base rootfs mismatch")
PY_BUILD_BASE_INSPECT

cq_oci_controller "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" \
  derived-offline-build build \
  --network=none --pull=never --platform linux/amd64 \
  --file "$CQ_BUILD/context/Containerfile" \
  --tag "$CQ_TAG" "$CQ_BUILD/context" \
  > "$CQ_BUILD_EVIDENCE/offline-build.txt" 2>&1
cq_oci_controller "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" \
  derived-inspect image inspect "$CQ_TAG" \
  > "$CQ_BUILD_EVIDENCE/derived-build-inspect.json"
cq_oci_controller "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" derived-save \
  save --format oci-archive \
  --output "$CQ_BUILD_EVIDENCE/executor.oci.tar" "$CQ_TAG"

python3 - "$CQ_BUILD_EVIDENCE/executor.oci.tar" \
  "$CQ_BUILD_EVIDENCE/derived-oci-identity.json" <<'PY'
import hashlib
import json
import pathlib
import sys
import tarfile

archive = pathlib.Path(sys.argv[1])
output = pathlib.Path(sys.argv[2])
archive_hash = hashlib.sha256()
with archive.open("rb") as stream:
    while chunk := stream.read(1024 * 1024):
        archive_hash.update(chunk)
with tarfile.open(archive, "r:*") as bundle:
    index = json.loads(bundle.extractfile("index.json").read())
    if len(index["manifests"]) != 1:
        raise SystemExit("expected one OCI manifest descriptor")
    descriptor = index["manifests"][0]
    manifest_digest = descriptor["digest"]
    manifest_bytes = bundle.extractfile(
        "blobs/sha256/" + manifest_digest.removeprefix("sha256:")
    ).read()
    if "sha256:" + hashlib.sha256(manifest_bytes).hexdigest() != manifest_digest:
        raise SystemExit("OCI manifest digest mismatch")
    manifest = json.loads(manifest_bytes)
    config_digest = manifest["config"]["digest"]
    config_bytes = bundle.extractfile(
        "blobs/sha256/" + config_digest.removeprefix("sha256:")
    ).read()
    if "sha256:" + hashlib.sha256(config_bytes).hexdigest() != config_digest:
        raise SystemExit("OCI config digest mismatch")
    config = json.loads(config_bytes)

identity = {
    "archive_sha256": archive_hash.hexdigest(),
    "architecture": config["architecture"],
    "config_sha256": config_digest.removeprefix("sha256:"),
    "diff_ids": config["rootfs"]["diff_ids"],
    "layer_digests": [entry["digest"] for entry in manifest["layers"]],
    "manifest_sha256": manifest_digest.removeprefix("sha256:"),
    "os": config["os"],
}
if identity["architecture"] != "amd64" or identity["os"] != "linux":
    raise SystemExit("derived image is not linux/amd64")
output.write_text(json.dumps(identity, indent=2, sort_keys=True) + "\n")
PY

for receipt in \
  base-load base-inspect derived-offline-build derived-inspect derived-save; do
  test "$(cq_controller_receipt_status \
    "$CQ_BUILD_CONTROLLER/controller/$receipt")" -eq 0
done

sha256sum \
  "$CQ_BASE_ARCHIVE" \
  "$CQ_BASE_IDENTITY" \
  "$CQ_BUILD_EVIDENCE/source-binding.tsv" \
  "$CQ_BUILD_EVIDENCE/acquisition-manifest.sha256" \
  "$CQ_BUILD_EVIDENCE/executor-source.sha256" \
  "$CQ_BUILD_EVIDENCE/base-load.txt" \
  "$CQ_BUILD_EVIDENCE/base-after-load.json" \
  "$CQ_BUILD_EVIDENCE/offline-build.txt" \
  "$CQ_BUILD_EVIDENCE/derived-build-inspect.json" \
  "$CQ_BUILD_EVIDENCE/executor.oci.tar" \
  "$CQ_BUILD_EVIDENCE/derived-oci-identity.json" \
  "$CQ_BUILD_CONTROLLER/controller/base-load/receipt.sha256" \
  "$CQ_BUILD_CONTROLLER/controller/base-inspect/receipt.sha256" \
  "$CQ_BUILD_CONTROLLER/controller/derived-offline-build/receipt.sha256" \
  "$CQ_BUILD_CONTROLLER/controller/derived-inspect/receipt.sha256" \
  "$CQ_BUILD_CONTROLLER/controller/derived-save/receipt.sha256" \
  > "$CQ_BUILD_EVIDENCE/executor-build-evidence.sha256"
CQ_BUILD_RETIREMENT_EVIDENCE_SHA256=$(sha256sum \
  "$CQ_BUILD_EVIDENCE/executor-build-evidence.sha256" | awk '{print $1}')
cq_retire_podman_state \
  "$CQ_BUILD_STATE" "$CQ_STORAGE_OWNER" construction \
  "$CQ_BUILD_CONTROLLER" construction \
  "$CQ_BUILD_EVIDENCE/executor-build-evidence.sha256" \
  "$CQ_BUILD_RETIREMENT_EVIDENCE_SHA256"
```

The tag in that procedure is only a build-time locator. It is never an
admitted executor root. Keep the reviewed base archive and identity frozen with
the derived OCI archive, its parsed identity, build inspection, every host-only
controller receipt, and the retained build-network-denial bytes. The admission
preflight below then records the
embedded package and component inventories, tool identities, and libclang
target. Freeze and review those bytes with the source bundle and Cargo
observations. The reviewed
platform-manifest digest identifies the held OCI image; its reviewed config
digest is also the local image ID used by Podman after an offline load. A tag,
an assumed output digest, or an unreviewed local image ID is insufficient.

The executing host is also fixed for the admitted Linux observation. Immediately
before every container, rehash `/usr/bin/podman`, `/usr/bin/crun`,
`/usr/bin/conmon`, and `/usr/bin/pasta` against the reviewed runtime receipt.
The proposed selection is Podman 6.1.0 with crun 1.29.1 and task-owned native
overlay state under `/var/tmp`. Runtime admission remains pending. It uses
`cgroupfs`, and the `file` event backend. A changed binary, runtime selection,
helper, image digest, or Podman state stops the run and renews review.

The Linux phase environment does not use rustup mediation. It exposes Cargo,
rustc, rustdoc, rustfmt, `cargo-fmt`, `clippy-driver`, and `cargo-clippy` only
from
`/usr/local/rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin`, sets the
Cargo and Rust front-end variables to those direct files, and omits
`RUSTUP_HOME` and `RUSTUP_TOOLCHAIN`. The image build and every admission
preflight require and hash those files. The `/usr/local/cargo/bin` rustup proxy
directory is not on the phase `PATH`.

### Restore the Linux Cargo resolution home

No first-slice or final command may reuse the resolution cache. After reviewing
the restored public source bytes, the coordinator reconstructs the prepared
source tree and populates one new task-owned resolution home with exactly two
online `cargo fetch --locked` actions, one per unchanged lock and without
`--target`, so Cargo requests all target dependencies. The unchanged normalizer
requires both locks' complete registry package union. This replaces, and does
not rely on, any existing ignored `.work/tough` tree. Start the block from a
clean shell, and set the two tool paths to direct Rust 1.98.1 binaries, chosen
as [Dependency checkpoint](#dependency-checkpoint) describes; this step installs
no host package or toolchain.

The block runs each of its rustc and Cargo commands, the two fetches included,
with a cleared environment and from the new, empty host home. The locks fix the
checksum of every registry crate, but they do not fix the registry, the proxy,
or the certificates that a configuration file can name. Before each command the
block therefore stops if a `.cargo/config`, `.cargo/config.toml`,
`rust-toolchain`, or `rust-toolchain.toml` exists in the host home or in any
directory above it, or if a `Cargo.toml` other than the repository root's
exists above the proof. An acquisition root inside the checkout stops the block
for the first of these reasons, as does one under a home directory that has a
`.cargo/config.toml`. Unlike the dependency checkpoint, this block needs no
fresh clone: it stops if a tracked file differs from the commit, but not for an
ignored file. As in the dependency checkpoint, the block does not prove
that the two tool paths are direct binaries, and Git's `http.proxy` can still
apply.

The `.codiquary-prepared-tree` file is the dependency-checkpoint source listing
created before this block installs the reviewed workspace lock. Its `Cargo.lock`
entry therefore binds the archived upstream lock, not the installed reviewed
lock. The separate installed-lock check and acquisition manifest below bind the
lock consumed by both fetches.

```sh
set -euo pipefail

CQ_REPO=$(git rev-parse --show-toplevel)
CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_INPUTS=${CQ_INPUTS:?set the reviewed restored public-source directory}
CQ_CARGO_ACQUISITION_ROOT=${CQ_CARGO_ACQUISITION_ROOT:?set a new task-owned Cargo acquisition root}
CQ_RESOLUTION_CARGO_HOME="$CQ_CARGO_ACQUISITION_ROOT/cargo-home"
CQ_CARGO_HOST_HOME="$CQ_CARGO_ACQUISITION_ROOT/host-home"
CQ_CARGO_ACQUISITION_EVIDENCE="$CQ_CARGO_ACQUISITION_ROOT/evidence"
CQ_CARGO_BIN=${CQ_CARGO_BIN:?set the direct Cargo 1.98.1 executable}
CQ_RUSTC_BIN=${CQ_RUSTC_BIN:?set the direct rustc 1.98.1 executable}

[[ "$CQ_CARGO_ACQUISITION_ROOT" = /* && \
  "$CQ_CARGO_ACQUISITION_ROOT" != *,* && \
  "$CQ_CARGO_ACQUISITION_ROOT" != *$'\n'* ]]
[[ "$CQ_CARGO_BIN" = /* && "$CQ_CARGO_BIN" != *$'\n'* && \
  "$CQ_RUSTC_BIN" = /* && "$CQ_RUSTC_BIN" != *$'\n'* ]]
test -f "$CQ_CARGO_BIN"
test ! -L "$CQ_CARGO_BIN"
test -x "$CQ_CARGO_BIN"
test -f "$CQ_RUSTC_BIN"
test ! -L "$CQ_RUSTC_BIN"
test -x "$CQ_RUSTC_BIN"
CQ_CARGO_ACQUISITION_PARENT=$(dirname "$CQ_CARGO_ACQUISITION_ROOT")
test -d "$CQ_CARGO_ACQUISITION_PARENT" \
  && test ! -L "$CQ_CARGO_ACQUISITION_PARENT"
test "$(cd "$CQ_CARGO_ACQUISITION_PARENT" && pwd -P)" = \
  "$CQ_CARGO_ACQUISITION_PARENT"
test ! -e "$CQ_CARGO_ACQUISITION_ROOT"
mkdir -p "$CQ_RESOLUTION_CARGO_HOME" "$CQ_CARGO_HOST_HOME" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE"
chmod 700 "$CQ_CARGO_ACQUISITION_ROOT" "$CQ_RESOLUTION_CARGO_HOME" \
  "$CQ_CARGO_HOST_HOME" "$CQ_CARGO_ACQUISITION_EVIDENCE"

cq_status=$(git -C "$CQ_REPO" status --porcelain=v1 --untracked-files=all)
test -z "$cq_status"
# Index flags, attributes, and settings can hide a changed file from git status,
# so compare again through an empty temporary repository that has none of them.
cq_extra=$(
  set -e
  cq_compare=$(mktemp -d)
  trap 'rm -rf -- "$cq_compare"' EXIT
  trap 'exit 129' HUP INT TERM
  cq_objects=$(git -C "$CQ_REPO" rev-parse --path-format=absolute --git-path objects)
  cq_git() {
    /usr/bin/env -i "PATH=$PATH" GIT_CONFIG_NOSYSTEM=1 GIT_ATTR_NOSYSTEM=1 \
      "GIT_DIR=$cq_compare" "GIT_WORK_TREE=$CQ_REPO" \
      "GIT_OBJECT_DIRECTORY=$cq_objects" git -C "$CQ_REPO" "$@"
  }
  cq_git init -q
  mkdir -p "$cq_compare/info"
  echo '* -text -ident !working-tree-encoding' >"$cq_compare/info/attributes"
  cq_git read-tree "$(git -C "$CQ_REPO" rev-parse HEAD)"
  cq_git ls-files --modified
)
if test -n "$cq_extra"; then
  printf '%s\n' "Tracked files differ from the commit:" "$cq_extra" >&2
  exit 1
fi
(
  cd "$CQ_INPUTS"
  sha256sum -c "$CQ_PROOF/source-archives.sha256"
)
printf '%s  %s\n' \
  20f4129bd3723347ee49a6b6a5126fa113d511ab6d4362dd2a569dc9badf2ba7 \
  "$CQ_PROOF/Cargo.lock" \
  dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  | sha256sum -c -

/usr/bin/env -i PATH=/usr/bin:/bin \
  bash "$CQ_PROOF/scripts/prepare-sources.sh" \
  --dependency-checkpoint "$CQ_INPUTS" "$CQ_PROOF/.work/tough"
cp "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  "$CQ_PROOF/.work/tough/Cargo.lock"
printf '%s  %s\n' \
  dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
  "$CQ_PROOF/.work/tough/Cargo.lock" \
  | sha256sum -c -

cargo_environment=(
  /usr/bin/env -i
  "HOME=$CQ_CARGO_HOST_HOME"
  "CARGO_HOME=$CQ_RESOLUTION_CARGO_HOME"
  CARGO_NET_GIT_FETCH_WITH_CLI=false
  CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse
  "RUSTC=$CQ_RUSTC_BIN"
  "PATH=$(dirname "$CQ_CARGO_BIN"):/usr/bin:/bin"
)
# Run one rustc or Cargo command from the new, empty host home with that
# environment. Cargo reads configuration from its working directory and from
# every directory above it, and looks for a workspace root above the manifest,
# so stop if either is there.
cargo_isolated() (
  cd "$CQ_CARGO_HOST_HOME" || exit 1
  directory=$(pwd -P) || exit 1
  while :; do
    for name in .cargo/config .cargo/config.toml \
        rust-toolchain rust-toolchain.toml; do
      if test -e "$directory/$name" || test -L "$directory/$name"; then
        printf '%s\n' \
          "Cargo configuration or toolchain file: $directory/$name" >&2
        exit 1
      fi
    done
    test "$directory" != / || break
    directory=$(dirname "$directory")
  done
  directory=$(dirname "$CQ_PROOF")
  while :; do
    if test "$directory" != "$CQ_REPO" \
        && { test -e "$directory/Cargo.toml" \
          || test -L "$directory/Cargo.toml"; }; then
      printf '%s\n' \
        "Cargo.toml above the proof: $directory/Cargo.toml" >&2
      exit 1
    fi
    test "$directory" != / || break
    directory=$(dirname "$directory")
  done
  exec "${cargo_environment[@]}" "$@"
)
case "$(cargo_isolated "$CQ_RUSTC_BIN" --version)" in
  "rustc 1.98.1 "*) ;;
  *) printf '%s\n' 'rustc 1.98.1 is required' >&2; exit 1 ;;
esac
case "$(cargo_isolated "$CQ_CARGO_BIN" --version)" in
  "cargo 1.98.1 "*) ;;
  *) printf '%s\n' 'Cargo 1.98.1 is required' >&2; exit 1 ;;
esac
cargo_isolated "$CQ_RUSTC_BIN" -Vv \
  > "$CQ_CARGO_ACQUISITION_EVIDENCE/rustc.txt"
cargo_isolated "$CQ_CARGO_BIN" -Vv \
  > "$CQ_CARGO_ACQUISITION_EVIDENCE/cargo.txt"

cargo_isolated "$CQ_CARGO_BIN" fetch \
  --manifest-path "$CQ_PROOF/Cargo.toml" --locked \
  --config net.offline=false \
  > "$CQ_CARGO_ACQUISITION_EVIDENCE/proof-fetch.log" 2>&1 \
  || { cat "$CQ_CARGO_ACQUISITION_EVIDENCE/proof-fetch.log" >&2; exit 1; }
cargo_isolated "$CQ_CARGO_BIN" fetch \
  --manifest-path "$CQ_PROOF/.work/tough/Cargo.toml" --locked \
  --config net.offline=false \
  > "$CQ_CARGO_ACQUISITION_EVIDENCE/tough-fetch.log" 2>&1 \
  || { cat "$CQ_CARGO_ACQUISITION_EVIDENCE/tough-fetch.log" >&2; exit 1; }

for prohibited in config config.toml credentials credentials.toml; do
  test ! -e "$CQ_RESOLUTION_CARGO_HOME/$prohibited"
done
(
  cd "$CQ_RESOLUTION_CARGO_HOME"
  find . -type f -print | LC_ALL=C sort \
    | while IFS= read -r file; do sha256sum "$file"; done \
    > "$CQ_CARGO_ACQUISITION_EVIDENCE/cargo-home-files.sha256"
)
sha256sum \
  "$CQ_PROOF/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  "$CQ_PROOF/.work/tough/Cargo.lock" \
  "$CQ_PROOF/.work/tough/.codiquary-prepared-tree" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE/rustc.txt" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE/cargo.txt" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE/proof-fetch.log" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE/tough-fetch.log" \
  "$CQ_CARGO_ACQUISITION_EVIDENCE/cargo-home-files.sha256" \
  > "$CQ_CARGO_ACQUISITION_EVIDENCE/cargo-acquisition.sha256"
```

Freeze that root and review the acquisition receipt before normalization.
Cargo acquisition is allowed network access; execution is not. The verified
resolution home is never mounted into an executor. Instead, construct a new
execution home containing only the crates.io `registry` subtree. Reject
configuration, credentials, symlinks, special files, alternate registries, and
every path outside the explicit cache/index/source shapes below. Normalize it
read-only. Reconstruct every `registry/src` tree from the corresponding
lock-authenticated `.crate` archive instead of copying resolution-home source
bytes; copy only Cargo's regular `.cargo-ok` completion marker. Bind every
relative path, type, mode, size, file hash, and archive-to-source tree digest in
one inventory. Review that inventory before loading or running the executor.

```sh
set -euo pipefail
CQ_RESOLUTION_CARGO_HOME=${CQ_RESOLUTION_CARGO_HOME:?set the verified resolution Cargo home}
CQ_EXECUTION_CARGO_HOME=${CQ_EXECUTION_CARGO_HOME:?set a new execution Cargo home}
CQ_CARGO_INVENTORY=${CQ_CARGO_INVENTORY:?set a new inventory JSON path}
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"

test -d "$CQ_RESOLUTION_CARGO_HOME"
test ! -e "$CQ_EXECUTION_CARGO_HOME"
test ! -e "$CQ_CARGO_INVENTORY"
mkdir -p "$(dirname "$CQ_CARGO_INVENTORY")"
printf '%s  %s\n' \
  20f4129bd3723347ee49a6b6a5126fa113d511ab6d4362dd2a569dc9badf2ba7 \
  "$CQ_PROOF/Cargo.lock" \
  dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  | sha256sum -c -

python3 - "$CQ_RESOLUTION_CARGO_HOME" "$CQ_EXECUTION_CARGO_HOME" \
  "$CQ_CARGO_INVENTORY" "$CQ_PROOF/Cargo.lock" \
  "$CQ_PROOF/locks/tough-workspace.Cargo.lock" <<'PY'
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tarfile
import tomllib

source_home = Path(sys.argv[1])
execution_home = Path(sys.argv[2])
inventory_path = Path(sys.argv[3])
lock_paths = [Path(sys.argv[4]), Path(sys.argv[5])]
source_id = "index.crates.io-1949cf8c6b5b557f"
crates_io_source = "registry+https://github.com/rust-lang/crates.io-index"
prohibited = {"config", "config.toml", "credentials", "credentials.toml"}

for name in prohibited:
    if (source_home / name).exists() or (source_home / name).is_symlink():
        raise SystemExit(f"prohibited resolution Cargo control file: {name}")
source_registry = source_home / "registry"
if not source_registry.is_dir() or source_registry.is_symlink():
    raise SystemExit("resolution Cargo home has no regular registry directory")

required = {}
for lock_path in lock_paths:
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    for package in lock["package"]:
        source = package.get("source")
        if source is None:
            continue
        checksum = package.get("checksum")
        if source != crates_io_source or checksum is None:
            raise SystemExit(
                f"unsupported non-path lock source: {package['name']} {package['version']}"
            )
        key = (package["name"], package["version"])
        previous = required.setdefault(key, checksum)
        if previous != checksum:
            raise SystemExit(f"conflicting locked checksum: {key}")

required_names = {f"{name}-{version}" for name, version in required}

def allowed(relative: Path, kind: str) -> bool:
    parts = relative.parts
    if parts == ("registry",):
        return kind == "directory"
    if parts == ("registry", "CACHEDIR.TAG"):
        return kind == "file"
    if len(parts) < 2 or parts[0] != "registry":
        return False
    area = parts[1]
    if area == "cache":
        if len(parts) == 2:
            return kind == "directory"
        if len(parts) == 3:
            return parts[2] == source_id and kind == "directory"
        return (
            len(parts) == 4
            and parts[2] == source_id
            and parts[3].endswith(".crate")
            and kind == "file"
        )
    if area == "index":
        if len(parts) == 2:
            return kind == "directory"
        if len(parts) == 3:
            return parts[2] == source_id and kind == "directory"
        if parts[2] != source_id:
            return False
        if len(parts) == 4 and parts[3] == "config.json":
            return kind == "file"
        if parts[3] == ".cache":
            return kind in {"directory", "file"}
        return False
    if area == "src":
        if len(parts) == 2:
            return kind == "directory"
        if len(parts) == 3:
            return parts[2] == source_id and kind == "directory"
        if parts[2] != source_id:
            return False
        if len(parts) == 4:
            return kind == "directory" and parts[3] in required_names
        return kind in {"directory", "file"}
    return False

for path in [source_registry, *source_registry.rglob("*")]:
    relative = Path("registry") if path == source_registry else Path("registry") / path.relative_to(source_registry)
    if "\n" in relative.as_posix():
        raise SystemExit(f"newline in Cargo path: {relative!s}")
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode):
        raise SystemExit(f"symlink in Cargo registry: {relative!s}")
    if stat.S_ISDIR(mode):
        kind = "directory"
    elif stat.S_ISREG(mode):
        kind = "file"
    else:
        raise SystemExit(f"special Cargo registry entry: {relative!s}")
    if not allowed(relative, kind):
        raise SystemExit(f"unallowlisted Cargo registry entry: {relative!s}")

cache_root = source_registry / "cache" / source_id
index_root = source_registry / "index" / source_id
source_root = source_registry / "src" / source_id
for label, path in (("cache", cache_root), ("index", index_root), ("source", source_root)):
    if not path.is_dir() or path.is_symlink():
        raise SystemExit(f"missing regular crates.io {label} directory")
expected_archives = {f"{name}-{version}.crate" for name, version in required}
observed_archives = {path.name for path in cache_root.iterdir() if path.is_file()}
if observed_archives != expected_archives:
    raise SystemExit(
        "registry archive set mismatch: "
        f"missing={sorted(expected_archives - observed_archives)!r} "
        f"extra={sorted(observed_archives - expected_archives)!r}"
    )
observed_sources = {path.name for path in source_root.iterdir() if path.is_dir()}
if observed_sources != required_names:
    raise SystemExit(
        "registry source set mismatch: "
        f"missing={sorted(required_names - observed_sources)!r} "
        f"extra={sorted(observed_sources - required_names)!r}"
    )

execution_home.mkdir(mode=0o755)
execution_registry = execution_home / "registry"
execution_registry.mkdir()
for name in ("CACHEDIR.TAG", "cache", "index"):
    source = source_registry / name
    destination = execution_registry / name
    if source.is_dir():
        shutil.copytree(source, destination)
    elif source.is_file() and not source.is_symlink():
        shutil.copy2(source, destination)
    else:
        raise SystemExit(f"missing regular registry entry: {name}")
execution_source_root = execution_registry / "src" / source_id
execution_source_root.mkdir(parents=True)

def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()

source_archive_bindings = []
for (name, version), expected_hash in sorted(required.items()):
    package_directory = f"{name}-{version}"
    archive = cache_root / f"{package_directory}.crate"
    actual_hash = hash_file(archive)
    if actual_hash != expected_hash:
        raise SystemExit(f"locked checksum mismatch: {name} {version}")

    destination_root = execution_source_root / package_directory
    destination_root.mkdir()
    records = {}
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            raw_name = member.name[:-1] if member.name.endswith("/") else member.name
            member_path = PurePosixPath(raw_name)
            if (
                not raw_name
                or "\n" in raw_name
                or member_path.is_absolute()
                or member_path.as_posix() != raw_name
                or ".." in member_path.parts
                or member_path.parts[0] != package_directory
            ):
                raise SystemExit(f"unsafe crate member: {member.name!r}")
            relative_parts = member_path.parts[1:]
            relative = "/".join(relative_parts) if relative_parts else "."
            if relative in records:
                raise SystemExit(f"duplicate crate member: {member.name!r}")
            if relative == "." and not member.isdir():
                raise SystemExit(f"crate root is not a directory: {member.name!r}")
            if member.isdir():
                records[relative] = {
                    "bytes": 0,
                    "member": member,
                    "path": relative,
                    "sha256": None,
                    "type": "directory",
                }
            elif member.isreg():
                if relative == ".cargo-ok":
                    raise SystemExit("crate archive contains reserved .cargo-ok")
                records[relative] = {
                    "bytes": member.size,
                    "member": member,
                    "path": relative,
                    "sha256": None,
                    "type": "file",
                }
            else:
                raise SystemExit(f"non-regular crate member: {member.name!r}")

        for relative, record in sorted(
            records.items(), key=lambda item: (item[0].count("/"), item[0])
        ):
            if relative == ".":
                continue
            destination = destination_root.joinpath(*PurePosixPath(relative).parts)
            if record["type"] == "directory":
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            extracted = bundle.extractfile(record["member"])
            if extracted is None:
                raise SystemExit(f"crate member has no bytes: {relative}")
            digest = hashlib.sha256()
            written = 0
            with destination.open("xb") as output:
                while chunk := extracted.read(1024 * 1024):
                    output.write(chunk)
                    digest.update(chunk)
                    written += len(chunk)
            if written != record["bytes"]:
                raise SystemExit(f"crate member size changed: {relative}")
            record["sha256"] = digest.hexdigest()

    marker_source = source_root / package_directory / ".cargo-ok"
    marker_mode = marker_source.lstat().st_mode
    if not stat.S_ISREG(marker_mode) or marker_source.is_symlink():
        raise SystemExit(f"missing regular Cargo completion marker: {package_directory}")
    marker_destination = destination_root / ".cargo-ok"
    shutil.copyfile(marker_source, marker_destination)
    public_records = [
        {key: value for key, value in record.items() if key != "member"}
        for _, record in sorted(records.items())
    ]
    tree_bytes = json.dumps(
        public_records, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    source_archive_bindings.append(
        {
            "archive_sha256": actual_hash,
            "cargo_ok_sha256": hash_file(marker_destination),
            "files": sum(record["type"] == "file" for record in public_records),
            "name": name,
            "source": crates_io_source,
            "source_directory": package_directory,
            "source_tree_sha256": hashlib.sha256(tree_bytes).hexdigest(),
            "version": version,
        }
    )

for path in sorted((execution_home / "registry").rglob("*"), reverse=True):
    os.chmod(path, 0o555 if path.is_dir() else 0o444)
os.chmod(execution_home / "registry", 0o555)
os.chmod(execution_home, 0o555)

entries = [
    {"bytes": 0, "mode": "0555", "path": ".", "sha256": None,
     "type": "directory"}
]
for path in [execution_home / "registry", *(execution_home / "registry").rglob("*")]:
    relative = path.relative_to(execution_home).as_posix()
    mode = path.lstat().st_mode
    if stat.S_ISDIR(mode):
        entries.append(
            {"bytes": 0, "mode": f"{stat.S_IMODE(mode):04o}", "path": relative,
             "sha256": None, "type": "directory"}
        )
    elif stat.S_ISREG(mode):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        entries.append(
            {"bytes": path.stat().st_size, "mode": f"{stat.S_IMODE(mode):04o}",
             "path": relative, "sha256": digest.hexdigest(), "type": "file"}
        )
    else:
        raise SystemExit(f"copied non-regular Cargo entry: {relative}")

inventory = {
    "allowed_root_entries": ["registry"],
    "entries": sorted(entries, key=lambda entry: entry["path"]),
    "schema": "io.nisavid.codiquary.execution-cargo-home/v2",
    "source_id": source_id,
    "source_archive_bindings": source_archive_bindings,
}
inventory_path.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n")
PY

sha256sum "$CQ_CARGO_INVENTORY" \
  > "$CQ_CARGO_INVENTORY.sha256"
```

The resolution home may contain Cargo acquisition locks or other coordinator
state, but none is copied. The execution home has exactly one top-level entry,
`registry`, and is mounted read-only. Every extracted source file now comes
from the lock-authenticated archive bytes; the resolution source tree supplies
only Cargo's recorded completion marker. The inventory is a renewed-review
input, not a self-approval receipt. Each phase receives six new task-owned
writable directories for target, temporary, home, output, fixture, and
prepared-source state. No writable directory crosses a phase boundary. The
executor's create command requests no mount of a host home, credential,
socket, device, or unrelated path. Executor admission can still admit a system
`mounts.conf` entry at a runtime-state file destination, as the controller
description under Linux executor source and admission states.

After the built OCI bundle and identity receive review, load that exact held
archive into empty execution state without network access. This step does not
start a container:

```sh
set -euo pipefail
CQ_EXECUTOR_ARCHIVE=${CQ_EXECUTOR_ARCHIVE:?set the reviewed executor.oci.tar path}
CQ_EXECUTOR_IDENTITY=${CQ_EXECUTOR_IDENTITY:?set the reviewed derived-oci-identity.json path}
CQ_EXECUTOR_IDENTITY_SHA256=${CQ_EXECUTOR_IDENTITY_SHA256:?set its reviewed SHA-256}
CQ_STORAGE_OWNER=${CQ_STORAGE_OWNER:?set the same receipt-safe task storage owner}
CQ_EXECUTION_STORE=executor
CQ_EXECUTION_STATE="$CQ_PODMAN_STORAGE_PARENT/$CQ_STORAGE_OWNER/$CQ_EXECUTION_STORE"
CQ_BUILD_RETIREMENT=${CQ_BUILD_RETIREMENT:?set the reviewed construction-retirement record}
CQ_BOUNDARY_EVIDENCE=${CQ_BOUNDARY_EVIDENCE:?set a fresh host-only boundary-receipt directory}

test -f "$CQ_EXECUTOR_ARCHIVE"
test -f "$CQ_EXECUTOR_IDENTITY"
[[ "$CQ_EXECUTOR_IDENTITY_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_STORAGE_OWNER" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]]
printf '%s  %s\n' "$CQ_EXECUTOR_IDENTITY_SHA256" "$CQ_EXECUTOR_IDENTITY" \
  | sha256sum -c -
test ! -e "$CQ_EXECUTION_STATE"
test ! -e "$CQ_BOUNDARY_EVIDENCE"
cq_storage_retirement_status \
  "$CQ_BUILD_RETIREMENT" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STATE"
mkdir -p "$CQ_BOUNDARY_EVIDENCE"
chmod 700 "$CQ_BOUNDARY_EVIDENCE"
cq_prepare_podman_state \
  "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" \
  "$CQ_BUILD_RETIREMENT"

CQ_EXECUTOR_IDENTITY_BINDING=$(python3 - "$CQ_EXECUTOR_ARCHIVE" \
  "$CQ_EXECUTOR_IDENTITY" <<'PY'
import hashlib
import json
import pathlib
import re
import sys

archive = pathlib.Path(sys.argv[1])
identity = json.loads(pathlib.Path(sys.argv[2]).read_text())
archive_sha256 = identity.get("archive_sha256")
config_sha256 = identity.get("config_sha256")
if (
    not isinstance(archive_sha256, str)
    or re.fullmatch(r"[0-9a-f]{64}", archive_sha256) is None
    or not isinstance(config_sha256, str)
    or re.fullmatch(r"[0-9a-f]{64}", config_sha256) is None
):
    raise SystemExit("reviewed executor identity has invalid digests")
archive_hash = hashlib.sha256()
with archive.open("rb") as stream:
    while chunk := stream.read(1024 * 1024):
        archive_hash.update(chunk)
if archive_hash.hexdigest() != archive_sha256:
    raise SystemExit("executor OCI archive differs from reviewed identity")
if identity["architecture"] != "amd64" or identity["os"] != "linux":
    raise SystemExit("reviewed executor is not linux/amd64")
print(archive_sha256, config_sha256)
PY
)
read -r CQ_EXECUTOR_ARCHIVE_SHA256 CQ_EXECUTOR_CONFIG_SHA256 \
  <<<"$CQ_EXECUTOR_IDENTITY_BINDING"
[[ "$CQ_EXECUTOR_ARCHIVE_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_EXECUTOR_CONFIG_SHA256" =~ ^[0-9a-f]{64}$ ]]
CQ_EXECUTOR_IMAGE_ID="sha256:$CQ_EXECUTOR_CONFIG_SHA256"

cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
  executor-load \
  --controller-input "$CQ_EXECUTOR_ARCHIVE" "$CQ_EXECUTOR_ARCHIVE_SHA256" \
  load --input "$CQ_EXECUTOR_ARCHIVE" \
  > "$CQ_BOUNDARY_EVIDENCE/load.txt"
cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
  executor-load-inspect image inspect \
  "$CQ_EXECUTOR_IMAGE_ID" \
  > "$CQ_BOUNDARY_EVIDENCE/load-image-inspect.json"

python3 -I - "$CQ_EXECUTOR_IDENTITY" \
  "$CQ_BOUNDARY_EVIDENCE/load-image-inspect.json" <<'PY'
import json
import pathlib
import sys

identity = json.loads(pathlib.Path(sys.argv[1]).read_text())
inspection = json.loads(pathlib.Path(sys.argv[2]).read_text())
if len(inspection) != 1:
    raise SystemExit("expected one local image inspection")
image = inspection[0]
if image["Id"].removeprefix("sha256:") != identity["config_sha256"]:
    raise SystemExit("loaded executor image ID mismatch")
if image["Architecture"] != identity["architecture"]:
    raise SystemExit("loaded executor architecture mismatch")
if image["Os"] != identity["os"]:
    raise SystemExit("loaded executor OS mismatch")
if image["RootFS"]["Layers"] != identity["diff_ids"]:
    raise SystemExit("loaded executor rootfs layers mismatch")
PY
```

Set the Linux boundary from a shell with no ambient Podman variables:

```sh
set -euo pipefail
CQ_REPO=$(git rev-parse --show-toplevel)
CQ_PROOF="$CQ_REPO/proofs/exact-target-tough"
CQ_SECCOMP_PROFILE="$CQ_PROOF/executor/seccomp.json"
CQ_INPUTS=${CQ_INPUTS:?set the verified public-source directory}
CQ_CARGO_HOME=${CQ_CARGO_HOME:?set the reviewed registry-only execution Cargo home}
CQ_CARGO_INVENTORY=${CQ_CARGO_INVENTORY:?set the reviewed Cargo-home inventory JSON}
CQ_CARGO_INVENTORY_SHA256=${CQ_CARGO_INVENTORY_SHA256:?set its reviewed SHA-256}
CQ_PHASE_STATE_ROOT=${CQ_PHASE_STATE_ROOT:?set a fresh empty task-owned phase-state directory}
CQ_EXECUTION_STATE=${CQ_EXECUTION_STATE:?set the admitted Podman execution-state directory}
CQ_STORAGE_OWNER=${CQ_STORAGE_OWNER:?set the receipt-safe task storage owner}
CQ_EXECUTION_STORE=${CQ_EXECUTION_STORE:?set the admitted Podman store name}
CQ_BOUNDARY_EVIDENCE=${CQ_BOUNDARY_EVIDENCE:?set the host-only boundary-receipt directory}
CQ_EXECUTOR_IDENTITY=${CQ_EXECUTOR_IDENTITY:?set the reviewed derived-oci-identity.json path}
CQ_EXECUTOR_IDENTITY_SHA256=${CQ_EXECUTOR_IDENTITY_SHA256:?set its reviewed SHA-256}

for directory in \
  "$CQ_REPO" "$CQ_INPUTS" "$CQ_CARGO_HOME" "$CQ_PHASE_STATE_ROOT" \
  "$CQ_EXECUTION_STATE" "$CQ_BOUNDARY_EVIDENCE"; do
  [[ "$directory" = /* && "$directory" != *,* && \
    "$directory" != *$'\n'* && -d "$directory" ]]
done
[[ "$CQ_EXECUTOR_IDENTITY" = /* && "$CQ_EXECUTOR_IDENTITY" != *,* && \
  "$CQ_EXECUTOR_IDENTITY" != *$'\n'* && -f "$CQ_EXECUTOR_IDENTITY" ]]
[[ "$CQ_CARGO_INVENTORY" = /* && "$CQ_CARGO_INVENTORY" != *,* && \
  "$CQ_CARGO_INVENTORY" != *$'\n'* && -f "$CQ_CARGO_INVENTORY" ]]
[[ "$CQ_SECCOMP_PROFILE" = /* && "$CQ_SECCOMP_PROFILE" != *,* && \
  "$CQ_SECCOMP_PROFILE" != *$'\n'* && -f "$CQ_SECCOMP_PROFILE" && \
  ! -L "$CQ_SECCOMP_PROFILE" ]]
[[ "$CQ_EXECUTOR_IDENTITY_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_CARGO_INVENTORY_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_STORAGE_OWNER" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]]
[[ "$CQ_EXECUTION_STORE" =~ ^[a-z0-9][a-z0-9-]{0,63}$ ]]
cq_validate_podman_state \
  "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE"
printf '%s  %s\n' \
  "$CQ_EXECUTOR_IDENTITY_SHA256" "$CQ_EXECUTOR_IDENTITY" \
  "$CQ_CARGO_INVENTORY_SHA256" "$CQ_CARGO_INVENTORY" \
  "$CQ_SECCOMP_SHA256" "$CQ_SECCOMP_PROFILE" \
  | sha256sum -c -
test -z "$(find "$CQ_PHASE_STATE_ROOT" -mindepth 1 -print -quit)"

python3 - \
  "$CQ_REPO" "$CQ_INPUTS" "$CQ_CARGO_HOME" "$CQ_PHASE_STATE_ROOT" \
  "$CQ_EXECUTION_STATE" \
  "$CQ_BOUNDARY_EVIDENCE" "$CQ_EXECUTOR_IDENTITY" \
  "$CQ_CARGO_INVENTORY" <<'PY'
from pathlib import Path
import sys

names = (
    "repo", "inputs", "cargo", "phase_state", "execution_state",
    "boundary_evidence", "executor_identity", "cargo_inventory",
)
paths = {name: Path(value).resolve() for name, value in zip(names, sys.argv[1:], strict=True)}
mounted = {name: paths[name] for name in names[:4]}
protected = {name: paths[name] for name in names[4:]}

def overlaps(left: Path, right: Path) -> bool:
    return left == right or left in right.parents or right in left.parents

for protected_name, protected_path in protected.items():
    for mounted_name, mounted_path in mounted.items():
        if overlaps(protected_path, mounted_path):
            raise SystemExit(
                f"host-only {protected_name} overlaps mounted {mounted_name}"
            )

mounted_items = list(mounted.items())
for index, (left_name, left_path) in enumerate(mounted_items):
    for right_name, right_path in mounted_items[index + 1:]:
        if overlaps(left_path, right_path):
            raise SystemExit(f"mounted path alias: {left_name} and {right_name}")
PY

CQ_EXECUTOR_MANIFEST_SHA256=$(python3 -c \
  'import json,sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' \
  "$CQ_EXECUTOR_IDENTITY")
CQ_EXECUTOR_CONFIG_SHA256=$(python3 -c \
  'import json,sys; print(json.load(open(sys.argv[1]))["config_sha256"])' \
  "$CQ_EXECUTOR_IDENTITY")
[[ "$CQ_EXECUTOR_MANIFEST_SHA256" =~ ^[0-9a-f]{64}$ ]]
[[ "$CQ_EXECUTOR_CONFIG_SHA256" =~ ^[0-9a-f]{64}$ ]]
CQ_EXECUTOR_IMAGE_ID="sha256:$CQ_EXECUTOR_CONFIG_SHA256"

CQ_PROOF_LOCK_SHA256=20f4129bd3723347ee49a6b6a5126fa113d511ab6d4362dd2a569dc9badf2ba7
CQ_TOUGH_LOCK_SHA256=dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc
CQ_RUST_TOOLCHAIN_BIN=/usr/local/rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin
CQ_NATIVE_PATH=$CQ_RUST_TOOLCHAIN_BIN:/opt/codiquary/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
CQ_LIBCLANG_PATH=/opt/codiquary/lib/libclang.so
CQ_RUST_TARGET=x86_64-unknown-linux-gnu
readonly CQ_EXECUTOR_IDENTITY CQ_EXECUTOR_MANIFEST_SHA256
readonly CQ_EXECUTOR_CONFIG_SHA256 CQ_EXECUTOR_IMAGE_ID
readonly CQ_EXECUTOR_IDENTITY_SHA256
readonly CQ_CARGO_HOME CQ_CARGO_INVENTORY CQ_CARGO_INVENTORY_SHA256
readonly CQ_SECCOMP_PROFILE CQ_SECCOMP_SHA256
readonly CQ_PHASE_STATE_ROOT
readonly CQ_EXECUTION_STATE CQ_STORAGE_OWNER CQ_EXECUTION_STORE
readonly CQ_BOUNDARY_EVIDENCE
readonly CQ_PROOF_LOCK_SHA256 CQ_TOUGH_LOCK_SHA256
readonly CQ_RUST_TOOLCHAIN_BIN CQ_NATIVE_PATH CQ_LIBCLANG_PATH CQ_RUST_TARGET
```

Define the one Linux execution entry point. Its Podman options are part of the
evidence contract. The executor explicitly selects
`proofs/exact-target-tough/executor/seccomp.json`, the unchanged
`podman-container-tools/container-libs` `common/v0.69.1` profile at commit
`e47c7ccf66a1b89b0807e053dd426ff26eedd7a7` (SHA-256
`9b755202516aee4b45d9d411ab800c20fe4f7af97166a93b7f07d5b16c1a4ecd`).
`seccomp.LICENSE` retains the upstream Apache-2.0 license. The controller binds
the selected bytes to the create receipt, and initialized admission derives
the complete Linux/amd64 projection for an empty capability bounding set and
requires exact parsed structural equality. The effective specification must
contain exactly one pathless PID, network, IPC, UTS, mount, and cgroup
namespace. This preserves rootless user-namespace behavior without admitting a
shared or joined execution namespace. `--network=none` creates an unconfigured
network namespace;
the same container proves empty IPv4 and IPv6 route tables and requires numeric
TEST-NET connections to fail with `ENETUNREACH` before it executes the phase
command. The image root and all externally sourced input mounts are read-only.
Only the six externally sourced mounts in a new phase-state directory are
writable, and no writable directory is mounted into another phase. The
controller first verifies the exact ten declared host binds, then initializes
the retained container without starting its process. A second inspection must
expose the task-state `OCIConfigPath`. Admission copies those authoritative
bytes, rejects every other host bind, and records task-state runtime binds and
the closed runtime pseudo-filesystem allowlist separately.

Admission reads each inspected process's exact unified cgroup membership with
its process and namespace identities, then requires those observations to stay
unchanged through the post-start gate. For `/sys/fs/cgroup`, it projects the
container's cgroup path through the controller's cgroup2 mount, requires the
path to end in this container's complete ID, and admits only that exact
read-only device and subtree. The inherited parent path is observed rather
than configured in the public procedure. In the same admitted private cgroup
namespace, preflight requires the process's unified membership to be exactly
`0::/` followed by one LF. This binds the namespace root to that process's
admitted cgroup. It then requires the cgroup mount root to be `/` in the
consumer's namespace-relative view, with every other mount field and the
mount chain unchanged. The controller's source record retains its original
subtree root. The [kernel cgroup namespace documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html#namespace)
defines the reader-relative paths and fixed namespace root.

Admission also reads the initialized process's PID, network, IPC, UTS, mount,
and cgroup namespace identities before start and requires the in-container
preflight to observe the same identities.
[Podman 6.1.0 initialization](https://github.com/containers/podman/blob/v6.1.0/libpod/container_internal.go#L1024-L1136)
performs OCI create, and its
[conmon runtime records the created process PID](https://github.com/containers/podman/blob/v6.1.0/libpod/oci_conmon_common.go#L1233-L1248)
before the state is saved; admission requires that positive inspected PID and a
stable process identity around the mountinfo read.
For the image root, every declared bind, and every task-state bind, it projects
the exact admitted source through the host mount table and requires the same
mountinfo device, root, source, filesystem, and access. The reviewed image and
task-owned Podman state control the image root; coordinator-selected paths
control declared binds; the closed Podman root and runroot control task-state
binds.

As recorded at this revision, the image-root part of that check cannot pass.
With the rootless native overlay store this procedure selects, the image root
is an overlay mount that Podman makes in a mount namespace of its own. That
mount is absent from the coordinator's mount table, which is the host mount
table the check reads, so the projection for the image root cannot equal the
container's record for `/`, and `cq_linux_run` returns `125` before the
container starts, in every phase. This is read from this procedure's source,
from the upstream source of Podman 6.1.0, container-libs at `common/v0.69.1`,
and crun 1.29.1, and from the Linux kernel's source, for which this procedure
pins no release; no run has observed it. The image-root admission must be
derived again through the mount table of the namespace that owns the mount, as
the `/dev/shm` admission is, and reviewed before a harmless admission is
authorized; that admission must then observe the repaired projection.

Runtime pseudo-filesystems are accepted only at exact destinations and
access modes in the admitted OCI mount list. For this fixed read-only
configuration, `/dev` must be a read-only tmpfs, while `/dev/shm` must be the
read-only task-state bind with exactly the option multiplicities emitted by
[Podman's two read-only bind branches](https://github.com/containers/podman/blob/v6.1.0/libpod/container_internal_common.go#L454-L459).
Security submounts are accepted only when the specification's complete
`maskedPaths` and `readonlyPaths` multiplicities equal the
[Podman 6.1.0 generator](https://github.com/containers/podman/blob/v6.1.0/pkg/specgen/generate/config_linux.go#L99-L126)
defaults from [`go.podman.io/common` 0.69.1](https://github.com/podman-container-tools/container-libs/blob/common/v0.69.1/common/pkg/config/default.go#L38-L86)
plus [Podman's tagged powercap hardening pass](https://github.com/containers/podman/blob/v6.1.0/libpod/container_internal_linux.go#L708-L712),
including only the kernel-owned thermal-throttle paths matched by that tagged
implementation. Admission observes each declared destination through the
stable initialized process root: a path that exists there is required to have
its mask or read-only remount, while a genuinely absent singleton mask remains
optional. Both the pre-start producer and the in-container consumer perform
that existence classification and reject a missing required record. Each
observed security submount must occupy one of those exact destinations with a
source equivalent to the kernel `/dev/null` selected
by crun, the
[crun 1.29.1 shared empty directory](https://github.com/containers/crun/blob/1.29.1/src/libcrun/status.c#L107-L125)
under the task's closed runtime state, crun's read-only tmpfs fallback, or a
read-only remount of the admitted parent pseudo-filesystem. In a rootless user
namespace, only crun's
[six required device destinations](https://github.com/containers/crun/blob/1.29.1/src/libcrun/linux.c#L2030-L2036)
may add mounts below `/dev`; each must project from the correspondingly numbered
kernel device on the host. The selected crun and the kernel control those
mounts.

The host retains that complete canonical projection and passes its exact bytes
to the attached start on standard input. The controller verifies those bytes
before and after start. Before the phase command can run, the in-container
preflight requires `/proc/self/mountinfo` to match the projection exactly and
emits only the container destinations, access, filesystem classes, source
control classes, and projection digest. A different start-time bind changes
the exact mount set or its device, root, source, filesystem, or access and
therefore stops before candidate execution. A path alias with the same device,
root, and mount source exposes the same effective source rather than different
bytes or authority.

The function runs in a subshell, so its traps, descriptors, helper functions,
and option-sensitive state cannot escape to the caller. The controller creates
and retains a named container. A created inspection must bind its exact ID,
name, image, and non-auto-remove state before the function owns it. From that
point, one exit handler covers every rejection through final publication and
attempts exactly one removal through the checked controller. A valid remove
receipt and matching returned ID record absence. An indeterminate create,
unverified identity, or unavailable checked removal records
`reconciliation-required` with retained-or-indeterminate state; it never falls
back to an ambient OCI command.

After ownership is established, the function validates declared mounts,
initializes the container, admits the effective OCI specification, and only
then starts it attached. It validates every completed controller receipt,
inspects a clean exited state, obtains the printed exit code through a
separately successful `podman wait`, and proves that the effective specification
did not change across attached start. The inspected, waited, and attached-start
statuses must agree. The function returns that status only after preflight,
complete phase-state inventory, checked cleanup, and atomic boundary receipt
succeed. A boundary, controller, Podman, or evidence failure returns status
`125` without a completed `boundary.sha256`; a child that returns `125` has a
completed exit-state and boundary receipt. Callers expecting a nonzero child
status must use an `if` condition to observe it without changing their own
`errexit` policy.

```sh
cq_linux_run() (
  local phase_input=none
  if [[ "${1:-}" == --phase-stdin ]]; then
    phase_input=caller
    shift
  else
    exec < /dev/null || return 125
  fi
  if [[ -z ${CQ_PHASE:-} ]]; then
    printf '%s\n' 'CQ_PHASE must name a receipt-safe phase' >&2
    return 125
  fi
  [[ "$CQ_PHASE" =~ ^[a-z0-9][a-z0-9-]*$ ]] || return 125
  test "${#CQ_PHASE}" -le 48 || return 125
  local phase_state="$CQ_PHASE_STATE_ROOT/$CQ_PHASE"
  local phase_target="$phase_state/target"
  local phase_tmp="$phase_state/tmp"
  local phase_home="$phase_state/home"
  local phase_output="$phase_state/output"
  local phase_fixtures="$phase_state/fixtures"
  local phase_work="$phase_state/work"
  local phase_boundary="$CQ_BOUNDARY_EVIDENCE/phases/$CQ_PHASE"
  local container_name="codiquary-$CQ_PHASE"
  test ! -e "$phase_state" || return 125
  test ! -e "$phase_boundary" || return 125
  mkdir -p \
    "$phase_target" "$phase_tmp" "$phase_home" "$phase_output" \
    "$phase_fixtures" "$phase_work" "$phase_boundary" || return 125
  chmod 700 \
    "$phase_state" "$phase_target" "$phase_tmp" "$phase_home" \
    "$phase_output" "$phase_fixtures" "$phase_work" \
    "$phase_boundary" || return 125

  local cleanup_armed=0
  local cleanup_attempted=0
  local cleanup_complete=0
  local container_id=
  local container_ownership="$phase_boundary/container-ownership.json"
  local cleanup_record="$phase_boundary/container-cleanup.json"
  local cleanup_stdout="$phase_boundary/container-remove.txt"
  local cleanup_stderr="$phase_boundary/container-remove-stderr.txt"
  local start_stdin_fifo=
  local start_stream_fd=
  local start_controller_pid=

  cq_linux_write_cleanup_record() {
    test "$#" -eq 5 || return 1
    local outcome=$1
    local ownership=$2
    local observed_state=$3
    local reconciliation_required=$4
    local reason=$5
    test ! -e "$cleanup_record" || return 1
    /usr/bin/python3 - "$cleanup_record" "$container_id" \
      "$outcome" "$ownership" "$observed_state" \
      "$reconciliation_required" "$reason" \
      "controller/$CQ_PHASE-remove/receipt.sha256" <<'PY_CLEANUP_RECORD'
import json
from pathlib import Path
import sys

(
    output_path,
    container_id,
    outcome,
    ownership,
    observed_state,
    reconciliation_required,
    reason,
    removal_receipt,
) = sys.argv[1:]
if outcome not in {"removed", "reconciliation-required"}:
    raise SystemExit("invalid cleanup outcome")
if ownership not in {"unknown", "verified"}:
    raise SystemExit("invalid cleanup ownership")
if observed_state not in {"absent", "retained-or-indeterminate"}:
    raise SystemExit("invalid cleanup state")
record = {
    "container_id": container_id or None,
    "outcome": outcome,
    "ownership": ownership,
    "reason": reason,
    "reconciliation_required": reconciliation_required == "true",
    "removal_receipt": removal_receipt if outcome == "removed" else None,
    "schema": "io.nisavid.codiquary.container-cleanup/v1",
    "state": observed_state,
}
with Path(output_path).open("x", encoding="utf-8") as output:
    output.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
PY_CLEANUP_RECORD
  }

  cq_linux_ownership_is_verified() {
    test -n "$container_id" || return 1
    test -f "$container_ownership" && test ! -L "$container_ownership" \
      || return 1
    /usr/bin/python3 - "$container_ownership" "$container_id" \
      "$container_name" "$CQ_EXECUTOR_CONFIG_SHA256" <<'PY_OWNERSHIP'
import json
from pathlib import Path
import sys

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
expected = {
    "container_id": sys.argv[2],
    "container_name": sys.argv[3],
    "image_config_sha256": sys.argv[4],
    "schema": "io.nisavid.codiquary.container-ownership/v1",
}
if record != expected:
    raise SystemExit("container ownership record changed")
PY_OWNERSHIP
  }

  cq_linux_remove_owned() {
    test "$cleanup_attempted" -eq 0 || return 1
    cleanup_attempted=1
    if ! cq_linux_ownership_is_verified; then
      cq_linux_write_cleanup_record \
        reconciliation-required unknown retained-or-indeterminate true \
        ownership-not-verified || :
      printf '%s\n' \
        'container cleanup requires reconciliation: ownership is unverified' >&2
      return 1
    fi

    local cleanup_call_status
    if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
      "$CQ_PHASE-remove" container rm "$container_id" \
      > "$cleanup_stdout" 2> "$cleanup_stderr"; then
      cleanup_call_status=0
    else
      cleanup_call_status=$?
    fi
    local cleanup_controller_status=
    local cleanup_valid=1
    if cleanup_controller_status=$(cq_controller_receipt_status \
      "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-remove"); then
      :
    else
      cleanup_valid=0
    fi
    if test "$cleanup_valid" -eq 1; then
      test "$cleanup_call_status" -eq "$cleanup_controller_status" \
        || cleanup_valid=0
      test "$cleanup_controller_status" -eq 0 || cleanup_valid=0
    fi
    local -a removed_ids=()
    if test "$cleanup_valid" -eq 1; then
      mapfile -t removed_ids < "$cleanup_stdout" || cleanup_valid=0
      test "${#removed_ids[@]}" -eq 1 || cleanup_valid=0
      test "${removed_ids[0]:-}" = "$container_id" || cleanup_valid=0
    fi
    if test "$cleanup_valid" -eq 1; then
      cq_linux_write_cleanup_record \
        removed verified absent false controller-verified-remove || return 1
      cleanup_complete=1
      return 0
    fi

    cq_linux_write_cleanup_record \
      reconciliation-required verified retained-or-indeterminate true \
      controller-remove-unavailable-or-invalid || :
    printf '%s\n' \
      'container cleanup requires reconciliation: checked removal failed' >&2
    return 1
  }

  # The start controller opens the FIFO for reading only after it publishes
  # readiness, and that open blocks until the FIFO has a writer. Once the
  # caller's endpoint is closed, keep supplying a momentary writer for as long
  # as the wait on the controller lasts.
  cq_linux_wait_start_controller() {
    (
      while :; do
        if test -p "$start_stdin_fifo"; then
          true <>"$start_stdin_fifo" || :
        fi
        /usr/bin/sleep 0.05 || :
      done
    ) > /dev/null 2>&1 &
    local start_writer_pid=$!
    wait "$start_controller_pid" 2>/dev/null || :
    if [[ "$start_writer_pid" != "$start_controller_pid" ]]; then
      kill -KILL "$start_writer_pid" 2>/dev/null || :
      wait "$start_writer_pid" 2>/dev/null || :
    fi
  }

  cq_linux_cleanup_on_exit() {
    local prior_status=$1
    trap - EXIT
    if [[ -n "$start_stream_fd" ]]; then
      exec {start_stream_fd}>&- 2>/dev/null || :
      start_stream_fd=
    fi
    if [[ "$start_controller_pid" =~ ^[1-9][0-9]*$ ]]; then
      cq_linux_wait_start_controller
      start_controller_pid=
    fi
    if [[ -n "$start_stdin_fifo" ]]; then
      /usr/bin/rm -f "$start_stdin_fifo" || :
    fi
    if test "$cleanup_armed" -eq 1 \
      && test "$cleanup_complete" -eq 0 \
      && test "$cleanup_attempted" -eq 0; then
      if cq_linux_ownership_is_verified; then
        cq_linux_remove_owned || :
      else
        cleanup_attempted=1
        cq_linux_write_cleanup_record \
          reconciliation-required unknown retained-or-indeterminate true \
          ownership-not-verified || :
        printf '%s\n' \
          'container cleanup requires reconciliation: ownership is unverified' >&2
      fi
    fi
    return "$prior_status"
  }
  trap 'cq_linux_cleanup_on_exit "$?"' EXIT

  local phase_command_stdin="$phase_boundary/phase-command-stdin.bin"
  if [[ "$phase_input" != caller || -t 0 ]]; then
    : > "$phase_command_stdin" || return 125
  else
    /usr/bin/python3 -c \
      'import pathlib,sys; output=pathlib.Path(sys.argv[1]); total=0; stream=output.open("xb");
while chunk := sys.stdin.buffer.read(1024 * 1024):
 total += len(chunk)
 if total > 4 * 1024 * 1024: raise SystemExit("phase stdin exceeds 4 MiB")
 stream.write(chunk)
stream.close()' \
      "$phase_command_stdin" || return 125
  fi
  chmod 600 "$phase_command_stdin" || return 125

  printf '%s  %s\n' \
    "$CQ_EXECUTOR_IDENTITY_SHA256" "$CQ_EXECUTOR_IDENTITY" \
    "$CQ_CARGO_INVENTORY_SHA256" "$CQ_CARGO_INVENTORY" \
    "$CQ_SECCOMP_SHA256" "$CQ_SECCOMP_PROFILE" \
    > "$phase_boundary/reviewed-inputs.sha256" || return 125
  /usr/bin/sha256sum --check --strict \
    "$phase_boundary/reviewed-inputs.sha256" \
    > "$phase_boundary/reviewed-inputs-check.txt" \
    || return 125

  /usr/bin/python3 - "$CQ_CARGO_HOME" "$CQ_CARGO_INVENTORY" \
    "$phase_boundary/observed-cargo-home-inventory.json" <<'PY_INVENTORY' \
    || return 125
import hashlib
import json
from pathlib import Path
import stat
import sys

root = Path(sys.argv[1])
expected_path = Path(sys.argv[2])
output_path = Path(sys.argv[3])
if {path.name for path in root.iterdir()} != {"registry"}:
    raise SystemExit("execution Cargo home top-level allowlist changed")

entries = [
    {"bytes": 0, "mode": f"{stat.S_IMODE(root.lstat().st_mode):04o}",
     "path": ".", "sha256": None, "type": "directory"}
]
registry = root / "registry"
for path in [registry, *registry.rglob("*")]:
    relative = path.relative_to(root).as_posix()
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode):
        raise SystemExit(f"symlink in execution Cargo home: {relative}")
    if stat.S_ISDIR(mode):
        entry = {"bytes": 0, "mode": f"{stat.S_IMODE(mode):04o}",
                 "path": relative, "sha256": None, "type": "directory"}
    elif stat.S_ISREG(mode):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        entry = {"bytes": path.stat().st_size,
                 "mode": f"{stat.S_IMODE(mode):04o}", "path": relative,
                 "sha256": digest.hexdigest(), "type": "file"}
    else:
        raise SystemExit(f"special execution Cargo entry: {relative}")
    entries.append(entry)

expected = json.loads(expected_path.read_text())
if (
    expected.get("schema") != "io.nisavid.codiquary.execution-cargo-home/v2"
    or not isinstance(expected.get("source_archive_bindings"), list)
):
    raise SystemExit("reviewed Cargo-home inventory has the wrong schema")
observed = {
    "allowed_root_entries": ["registry"],
    "entries": sorted(entries, key=lambda entry: entry["path"]),
    "schema": "io.nisavid.codiquary.execution-cargo-home/v2",
    "source_id": "index.crates.io-1949cf8c6b5b557f",
    "source_archive_bindings": expected["source_archive_bindings"],
}
if observed != expected:
    raise SystemExit("execution Cargo home differs from reviewed inventory")
output_path.write_text(json.dumps(observed, indent=2, sort_keys=True) + "\n")
PY_INVENTORY

  local image_receipt="$phase_boundary/image-inspect.json"
  local image_stderr="$phase_boundary/image-inspect-stderr.txt"
  local image_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-image-inspect" image inspect "$CQ_EXECUTOR_IMAGE_ID" \
    > "$image_receipt" 2> "$image_stderr"; then
    image_call_status=0
  else
    image_call_status=$?
  fi
  local image_controller_status
  image_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-image-inspect") \
    || return 125
  test "$image_call_status" -eq "$image_controller_status" || return 125
  test "$image_controller_status" -eq 0 || return 125
  /usr/bin/python3 - "$CQ_EXECUTOR_IDENTITY" "$image_receipt" <<'PY_IMAGE' \
    || return 125
import json
from pathlib import Path
import sys

identity = json.loads(Path(sys.argv[1]).read_text())
inspection = json.loads(Path(sys.argv[2]).read_text())
if len(inspection) != 1:
    raise SystemExit("expected one local image inspection")
image = inspection[0]
if image["Id"].removeprefix("sha256:") != identity["config_sha256"]:
    raise SystemExit("local image ID does not match reviewed OCI config")
if image["Architecture"] != identity["architecture"] or image["Os"] != identity["os"]:
    raise SystemExit("local image platform changed")
if image["RootFS"]["Layers"] != identity["diff_ids"]:
    raise SystemExit("local image rootfs differs from reviewed OCI config")
PY_IMAGE

  local -a create_arguments=(
    create --name "$container_name" --interactive
    --pull=never
    --network=none
    --no-hosts
    --cap-drop=all
    --security-opt=no-new-privileges
    --security-opt "seccomp=$CQ_SECCOMP_PROFILE"
    --read-only
    --read-only-tmpfs=false
    --ipc=private
    --pid=private
    --uts=private
    --pids-limit=2048
    --user=0:0
    --mount "type=bind,src=$CQ_REPO,dst=/repo,ro=true"
    --mount "type=bind,src=$CQ_INPUTS,dst=/inputs,ro=true"
    --mount "type=bind,src=$CQ_CARGO_HOME,dst=/cargo,ro=true"
    --mount "type=bind,src=$CQ_CARGO_INVENTORY,dst=/execution-cargo-home-inventory.json,ro=true"
    --mount "type=bind,src=$phase_target,dst=/phase/target"
    --mount "type=bind,src=$phase_tmp,dst=/phase/tmp"
    --mount "type=bind,src=$phase_home,dst=/phase/home"
    --mount "type=bind,src=$phase_output,dst=/phase/output"
    --mount "type=bind,src=$phase_fixtures,dst=/phase/fixtures"
    --mount "type=bind,src=$phase_work,dst=/repo/proofs/exact-target-tough/.work"
    "$CQ_EXECUTOR_IMAGE_ID"
    /usr/bin/env -i
    "HOME=/phase/home"
    "PATH=$CQ_NATIVE_PATH"
    "LC_ALL=C"
    "LANG=C"
    "CARGO_HOME=/cargo"
    "CARGO_TARGET_DIR=/phase/target"
    "CARGO_NET_OFFLINE=true"
    "CARGO_INCREMENTAL=0"
    "CARGO_TERM_COLOR=never"
    "TMPDIR=/phase/tmp"
    "CQ_RUST_TOOLCHAIN_BIN=$CQ_RUST_TOOLCHAIN_BIN"
    "CARGO=$CQ_RUST_TOOLCHAIN_BIN/cargo"
    "RUSTC=$CQ_RUST_TOOLCHAIN_BIN/rustc"
    "RUSTDOC=$CQ_RUST_TOOLCHAIN_BIN/rustdoc"
    "RUSTFMT=$CQ_RUST_TOOLCHAIN_BIN/rustfmt"
    "CC=/usr/bin/gcc"
    "CXX=/usr/bin/g++"
    "LD=/usr/bin/ld"
    "AR=/usr/bin/ar"
    "RANLIB=/usr/bin/ranlib"
    "CMAKE=/usr/bin/cmake"
    "CMAKE_GENERATOR=Unix Makefiles"
    "CMAKE_MAKE_PROGRAM=/usr/bin/make"
    "MAKE=/usr/bin/make"
    "PERL=/usr/bin/perl"
    "LIBCLANG_PATH=$CQ_LIBCLANG_PATH"
    "CQ_EXECUTOR_MANIFEST_SHA256=$CQ_EXECUTOR_MANIFEST_SHA256"
    "CQ_EXECUTOR_CONFIG_SHA256=$CQ_EXECUTOR_CONFIG_SHA256"
    "CQ_EXECUTOR_IMAGE_ID=$CQ_EXECUTOR_IMAGE_ID"
    "OPENSSL_NO_VENDOR=0"
    "AWS_LC_SYS_USE_SYSTEM=0"
    /bin/bash -c '
      set -euo pipefail
      trap '\''printf "%s\\n" CODIQUARY_EXECUTOR_PREFLIGHT_FAILED'\'' ERR
      printf "%s\n" CODIQUARY_EXECUTOR_PREFLIGHT_V1
      test -f /opt/codiquary/lib/libclang.so
      test "$(readlink -f /opt/codiquary/lib/libclang.so)" = \
        /usr/lib/x86_64-linux-gnu/libclang-14.so.14.0.6
      test ! -w /repo
      test ! -w /inputs
      test ! -w /cargo
      test ! -w /execution-cargo-home-inventory.json
      test "$CQ_RUST_TOOLCHAIN_BIN" = \
        /usr/local/rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin
      for tool in cargo rustc rustdoc rustfmt cargo-fmt clippy-driver cargo-clippy; do
        test -f "$CQ_RUST_TOOLCHAIN_BIN/$tool"
        test -x "$CQ_RUST_TOOLCHAIN_BIN/$tool"
      done
      printf "%s  %s\n" \
        20f4129bd3723347ee49a6b6a5126fa113d511ab6d4362dd2a569dc9badf2ba7 \
        /repo/proofs/exact-target-tough/Cargo.lock \
        dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
        /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
        | sha256sum -c -
      if touch /codiquary-root-write-probe 2>/dev/null; then
        rm -f /codiquary-root-write-probe
        echo "executor root is writable" >&2
        exit 1
      fi
      for directory in /phase/target /phase/tmp /phase/home /phase/output \
        /phase/fixtures /repo/proofs/exact-target-tough/.work; do
        touch "$directory/.codiquary-write-probe"
        rm "$directory/.codiquary-write-probe"
      done
      printf "executor_manifest_sha256=%s\n" "$CQ_EXECUTOR_MANIFEST_SHA256"
      printf "executor_config_sha256=%s\n" "$CQ_EXECUTOR_CONFIG_SHA256"
      printf "executor_image_id=%s\n" "$CQ_EXECUTOR_IMAGE_ID"
      printf "libclang_path=%s\n" "$LIBCLANG_PATH"
      readlink -f "$LIBCLANG_PATH"
      sha256sum \
        /opt/codiquary/executor/inputs.sha256 \
        /opt/codiquary/executor/added-debian-packages.tsv \
        /opt/codiquary/executor/added-rust-components.json \
        /opt/codiquary/executor/packages.tsv \
        /opt/codiquary/executor/rust-installer-components.txt \
        /opt/codiquary/executor/libclang-target.txt \
        /opt/codiquary/executor/build-network-denial.txt \
        /execution-cargo-home-inventory.json \
        "$CQ_RUST_TOOLCHAIN_BIN/cargo" "$CQ_RUST_TOOLCHAIN_BIN/rustc" \
        "$CQ_RUST_TOOLCHAIN_BIN/rustdoc" "$CQ_RUST_TOOLCHAIN_BIN/rustfmt" \
        "$CQ_RUST_TOOLCHAIN_BIN/cargo-fmt" \
        "$CQ_RUST_TOOLCHAIN_BIN/clippy-driver" \
        "$CQ_RUST_TOOLCHAIN_BIN/cargo-clippy" /usr/bin/gcc /usr/bin/g++ \
        /usr/bin/ld /usr/bin/ar /usr/bin/ranlib /usr/bin/cmake \
        /usr/bin/make /usr/bin/perl /usr/bin/python3 /bin/bash \
        /usr/bin/git /usr/bin/patch /usr/bin/tar /usr/bin/sha256sum \
        /usr/bin/sha512sum /usr/sbin/ip "$LIBCLANG_PATH"
      cat /opt/codiquary/executor/build-network-denial.txt
      cat /opt/codiquary/executor/packages.tsv
      cat /opt/codiquary/executor/rust-installer-components.txt
      cat /opt/codiquary/executor/libclang-target.txt
      "$CARGO" -Vv
      "$RUSTC" -Vv
      "$RUSTDOC" --version
      "$RUSTFMT" --version
      "$CQ_RUST_TOOLCHAIN_BIN/cargo-fmt" --version
      "$CQ_RUST_TOOLCHAIN_BIN/clippy-driver" --version
      "$CQ_RUST_TOOLCHAIN_BIN/cargo-clippy" --version
      gcc --version
      g++ --version
      cmake --version
      make --version
      perl -V:version
      python3 --version
      ip -o link show
      test -z "$(ip -o -4 route show)"
      test -z "$(ip -o -6 route show)"
      grep -E "^(Cap(Inh|Prm|Eff|Bnd|Amb)|NoNewPrivs):" /proc/self/status
      test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" \
        /proc/self/status)" -eq 5
      grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
      mount_provenance_path=/phase/tmp/.codiquary-pre-start-mount-provenance.json
      exec 3<&0
      python3 - "$mount_provenance_path" <<"PY_MOUNT_INPUT"
import os
from pathlib import Path
import sys

output_path = Path(sys.argv[1])
record = bytearray()
while True:
    byte = os.read(3, 1)
    if not byte:
        raise SystemExit("controller stdin ended before mount provenance")
    if byte == b"\n":
        break
    record.extend(byte)
    if len(record) > 1024 * 1024:
        raise SystemExit("mount provenance exceeds 1 MiB")
if not record:
    raise SystemExit("mount provenance is empty")
with output_path.open("xb") as output:
    output.write(record)
PY_MOUNT_INPUT
      exec 3<&-
      CQ_MOUNT_PROVENANCE_PATH=$mount_provenance_path \
        python3 - <<"PY_MOUNTS"
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re

declared_host_binds = {
    "/cargo": "ro",
    "/execution-cargo-home-inventory.json": "ro",
    "/inputs": "ro",
    "/phase/fixtures": "rw",
    "/phase/home": "rw",
    "/phase/output": "rw",
    "/phase/target": "rw",
    "/phase/tmp": "rw",
    "/repo": "ro",
    "/repo/proofs/exact-target-tough/.work": "rw",
}
runtime_state_destinations = {
    "/dev/shm",
    "/etc/hostname",
    "/etc/resolv.conf",
    "/run/.containerenv",
}
runtime_pseudo_destinations = {
    "/dev",
    "/dev/mqueue",
    "/dev/pts",
    "/proc",
    "/sys",
    "/sys/fs/cgroup",
}
runtime_device_destinations = {
    "/dev/full",
    "/dev/null",
    "/dev/random",
    "/dev/tty",
    "/dev/urandom",
    "/dev/zero",
}
source_controls = {
    "declared-host-bind",
    "oci-crun-host-device",
    "oci-masked-container-dev-null",
    "oci-masked-crun-empty-directory",
    "oci-masked-host-dev-null",
    "oci-masked-tmpfs",
    "oci-pseudo-filesystem",
    "oci-readonly-remount",
    "reviewed-image-root",
    "task-conmon-shm-bind",
    "task-process-cgroup",
    "task-state-bind",
}

provenance_text = Path(os.environ["CQ_MOUNT_PROVENANCE_PATH"]).read_text(
    encoding="utf-8"
)
provenance = json.loads(provenance_text)
canonical_provenance = json.dumps(
    provenance, separators=(",", ":"), sort_keys=True
)
if canonical_provenance != provenance_text:
    raise SystemExit("mount provenance is not canonical single-line JSON")
if (
    not isinstance(provenance, dict)
    or set(provenance)
    != {
        "container_id",
        "masked_paths",
        "mounts",
        "namespace_identities",
        "readonly_paths",
        "schema",
    }
    or provenance.get("schema")
    != "io.nisavid.codiquary.pre-start-mount-provenance/v3"
    or not isinstance(provenance.get("container_id"), str)
    or not re.fullmatch(r"[0-9a-f]{64}", provenance["container_id"])
    or not isinstance(provenance.get("masked_paths"), list)
    or not isinstance(provenance.get("readonly_paths"), list)
    or not isinstance(provenance.get("mounts"), list)
):
    raise SystemExit("mount provenance has the wrong schema")

namespace_proc_names = {
    "pid": "pid",
    "network": "net",
    "ipc": "ipc",
    "uts": "uts",
    "mount": "mnt",
    "cgroup": "cgroup",
}
expected_namespace_identities = provenance.get("namespace_identities")
if (
    not isinstance(expected_namespace_identities, dict)
    or set(expected_namespace_identities) != set(namespace_proc_names)
    or any(
        not isinstance(expected_namespace_identities[namespace_type], str)
        or not re.fullmatch(
            rf"{re.escape(proc_name)}:\[[1-9][0-9]*\]",
            expected_namespace_identities[namespace_type],
        )
        for namespace_type, proc_name in namespace_proc_names.items()
    )
):
    raise SystemExit("mount provenance has invalid namespace identities")
observed_namespace_identities = {
    namespace_type: os.readlink(f"/proc/self/ns/{proc_name}")
    for namespace_type, proc_name in namespace_proc_names.items()
}
if observed_namespace_identities != expected_namespace_identities:
    raise SystemExit("post-start namespace identities differ from pre-start admission")

if Path("/proc/self/cgroup").read_bytes() != b"0::/\n":
    raise SystemExit("post-start process is not at its private cgroup namespace root")

def counted_paths(values: list[object], label: str) -> Counter[str]:
    if any(
        not isinstance(value, str)
        or not value.startswith("/")
        or "\n" in value
        for value in values
    ):
        raise SystemExit(f"invalid {label} destination")
    return Counter(values)

def canonical_mount_chain(
    value: object, label: str, require_order: bool = False
) -> list[dict[str, str]]:
    if not isinstance(value, list) or not value:
        raise SystemExit(f"{label} has no mount chain")
    links = []
    mount_ids = set()
    for link in value:
        if (
            not isinstance(link, dict)
            or set(link) != {"mount_id", "parent_id"}
            or any(
                not isinstance(link[key], str)
                or not re.fullmatch(r"[1-9][0-9]*", link[key])
                for key in ("mount_id", "parent_id")
            )
            or link["mount_id"] in mount_ids
        ):
            raise SystemExit(f"{label} has an invalid mount chain")
        mount_ids.add(link["mount_id"])
        links.append(link)
    roots = [link for link in links if link["parent_id"] not in mount_ids]
    children = {}
    for link in links:
        if link["parent_id"] in mount_ids:
            children.setdefault(link["parent_id"], []).append(link)
    if len(roots) != 1 or any(len(group) != 1 for group in children.values()):
        raise SystemExit(f"{label} has an ambiguous mount chain")
    ordered = []
    current = roots[0]
    while current is not None:
        ordered.append(current)
        descendants = children.get(current["mount_id"], [])
        current = descendants[0] if descendants else None
    if len(ordered) != len(links):
        raise SystemExit(f"{label} has an ambiguous mount chain")
    if require_order and ordered != links:
        raise SystemExit(f"{label} has a non-canonical mount chain")
    return ordered

masked_path_counts = counted_paths(provenance["masked_paths"], "masked path")
readonly_path_counts = counted_paths(provenance["readonly_paths"], "readonly path")
if any(count != 1 for count in readonly_path_counts.values()):
    raise SystemExit("duplicate read-only path destination")
masked_paths = set(masked_path_counts)
readonly_paths = set(readonly_path_counts)
def existing_security_paths(
    root: Path, destinations: set[str], label: str
) -> set[str]:
    existing = set()
    for destination in destinations:
        candidate = root / destination.lstrip("/")
        try:
            candidate.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise SystemExit(
                f"{label} path could not be classified: {destination!r}"
            ) from error
        existing.add(destination)
    return existing

required_masked_paths = existing_security_paths(
    Path("/"), masked_paths, "post-start masked"
)
required_readonly_paths = existing_security_paths(
    Path("/"), readonly_paths, "post-start read-only"
)
required_security_destinations = required_masked_paths | required_readonly_paths
expected_mounts = {}
required_record_keys = {
    "access",
    "destination",
    "filesystem",
    "major_minor",
    "mount_chain",
    "root",
    "source",
    "source_control",
}
string_record_keys = required_record_keys - {"mount_chain"}
for record in provenance["mounts"]:
    if not isinstance(record, dict) or set(record) != required_record_keys:
        raise SystemExit("malformed mount provenance record")
    if any(
        not isinstance(record[key], str) or "\n" in record[key]
        for key in string_record_keys
    ):
        raise SystemExit("non-string or newline-bearing mount provenance field")
    destination = record["destination"]
    mount_chain = canonical_mount_chain(
        record["mount_chain"], f"mount provenance record {destination!r}", True
    )
    mask_multiplicity = masked_path_counts.get(destination, 0)
    if (
        (mask_multiplicity > 1 or len(mount_chain) > 1)
        and (
            len(mount_chain) != mask_multiplicity
            or not record["source_control"].startswith("oci-masked-")
        )
    ):
        raise SystemExit(f"unsupported mount provenance stack: {destination!r}")
    if (
        not destination.startswith("/")
        or destination in expected_mounts
        or record["access"] not in {"ro", "rw"}
        or not record["filesystem"]
        or not re.fullmatch(r"[0-9]+:[0-9]+", record["major_minor"])
        or not record["root"].startswith("/")
        or not record["source"]
        or record["source_control"] not in source_controls
    ):
        raise SystemExit(f"invalid mount provenance record: {destination!r}")
    expected_mounts[destination] = record

missing_required = required_security_destinations - set(expected_mounts)
if missing_required:
    raise SystemExit(
        "mount provenance is missing required security submounts: "
        f"{sorted(missing_required)!r}"
    )
if expected_mounts.get("/", {}).get("source_control") != "reviewed-image-root":
    raise SystemExit("mount provenance has no reviewed image root")
observed_declared_policy = {
    destination: record["access"]
    for destination, record in expected_mounts.items()
    if record["source_control"] == "declared-host-bind"
}
if observed_declared_policy != declared_host_binds:
    raise SystemExit("declared bind provenance policy changed")
for destination, record in expected_mounts.items():
    control = record["source_control"]
    if control == "reviewed-image-root" and destination != "/":
        raise SystemExit(f"unexpected image-root destination: {destination!r}")
    if control == "task-conmon-shm-bind" and destination != "/dev/shm":
        raise SystemExit(f"unexpected monitor-bound destination: {destination!r}")
    if control == "task-state-bind" and destination not in runtime_state_destinations:
        raise SystemExit(f"unallowlisted task-state bind: {destination!r}")
    if control == "oci-pseudo-filesystem" and destination not in runtime_pseudo_destinations:
        raise SystemExit(f"unallowlisted OCI pseudo-filesystem: {destination!r}")
    if control == "oci-crun-host-device" and destination not in runtime_device_destinations:
        raise SystemExit(f"unallowlisted crun device mount: {destination!r}")
    if control.startswith("oci-masked-") and destination not in masked_paths:
        raise SystemExit(f"unadmitted masked destination: {destination!r}")
    if control == "oci-readonly-remount" and destination not in readonly_paths:
        raise SystemExit(f"unadmitted read-only destination: {destination!r}")
if expected_mounts.get("/sys/fs/cgroup", {}).get("source_control") != "task-process-cgroup":
    raise SystemExit("cgroup mount is not bound to the inspected process")
if any(
    record["source_control"] == "task-process-cgroup" and destination != "/sys/fs/cgroup"
    for destination, record in expected_mounts.items()
):
    raise SystemExit("process cgroup source control used at another destination")

if expected_mounts.get("/dev/shm", {}).get("source_control") \
    != "task-conmon-shm-bind":
    raise SystemExit("shared-memory provenance lacks monitor source binding")

def decode_mountinfo(value: str) -> str:
    decoded = re.sub(
        r"\\([0-7]{3})",
        lambda match: chr(int(match.group(1), 8)),
        value,
    )
    if "\n" in decoded:
        raise SystemExit("newline in mountinfo field")
    return decoded

def projected_mount(record: dict[str, object]) -> dict[str, object]:
    return {
        key: value
        for key, value in record.items()
        if key not in {"mount_chain", "mount_id", "parent_id"}
    }

def parse_mountinfo(
    text: str, label: str, allow_stacks: bool = False
) -> dict[str, dict[str, object]]:
    raw_records = {}
    mount_ids = set()
    for line in text.splitlines():
        fields = line.split()
        try:
            separator = fields.index("-")
        except ValueError as error:
            raise SystemExit(f"{label} mountinfo record has no separator") from error
        if separator < 6 or len(fields) <= separator + 3:
            raise SystemExit(f"{label} mountinfo record is incomplete")
        root = decode_mountinfo(fields[3])
        destination = decode_mountinfo(fields[4])
        source = decode_mountinfo(fields[separator + 2])
        mount_id, parent_id = fields[:2]
        if (
            not root.startswith("/")
            or not destination.startswith("/")
            or not source
            or not re.fullmatch(r"[1-9][0-9]*", mount_id)
            or not re.fullmatch(r"[1-9][0-9]*", parent_id)
            or mount_id in mount_ids
        ):
            raise SystemExit(f"{label} has an invalid mount: {destination!r}")
        mount_ids.add(mount_id)
        mount_options = set(fields[5].split(","))
        if "ro" in mount_options and "rw" in mount_options:
            raise SystemExit(f"{label} mount has conflicting access: {destination!r}")
        if "ro" in mount_options:
            access = "ro"
        elif "rw" in mount_options:
            access = "rw"
        else:
            raise SystemExit(f"{label} mount has no access mode: {destination!r}")
        raw_records.setdefault(destination, []).append(
            {
                "access": access,
                "destination": destination,
                "filesystem": fields[separator + 1],
                "major_minor": fields[2],
                "mount_id": mount_id,
                "parent_id": parent_id,
                "root": root,
                "source": source,
            }
        )

    records = {}
    for destination, stack in raw_records.items():
        chain = canonical_mount_chain(
            [
                {"mount_id": record["mount_id"], "parent_id": record["parent_id"]}
                for record in stack
            ],
            f"{label} mount {destination!r}",
        )
        by_mount_id = {record["mount_id"]: record for record in stack}
        ordered_stack = [by_mount_id[link["mount_id"]] for link in chain]
        projection = projected_mount(ordered_stack[0])
        if any(projected_mount(record) != projection for record in ordered_stack[1:]):
            raise SystemExit(
                f"{label} stacked mount provenance differs: {destination!r}"
            )
        if len(ordered_stack) > 1 and not allow_stacks:
            raise SystemExit(f"{label} has a stacked mount: {destination!r}")
        records[destination] = {**projection, "mount_chain": chain}
    return records

def validate_namespace_stacks(
    records: dict[str, dict[str, object]],
    masked_counts: Counter[str],
    label: str,
    required_destinations: set[str] | None = None,
) -> None:
    required_destinations = required_destinations or set()
    missing_required = required_destinations - set(records)
    if missing_required:
        raise SystemExit(
            f"{label} is missing required security submounts: "
            f"{sorted(missing_required)!r}"
        )
    for destination, expected in masked_counts.items():
        if expected > 1 and destination not in records:
            raise SystemExit(f"{label} has an unsupported stack: {destination!r}")
    for destination, record in records.items():
        observed = len(record["mount_chain"])
        expected = masked_counts.get(destination, 0)
        if (expected > 1 or observed > 1) and observed != expected:
            raise SystemExit(f"{label} has an unsupported stack: {destination!r}")

def compare_mount_provenance(
    expected_mounts: dict[str, dict[str, object]],
    observed_mounts: dict[str, dict[str, object]],
) -> None:
    if set(observed_mounts) != set(expected_mounts):
        raise SystemExit(
            "post-start mount set differs from pre-start provenance: "
            f"missing={sorted(set(expected_mounts) - set(observed_mounts))!r} "
            f"extra={sorted(set(observed_mounts) - set(expected_mounts))!r}"
        )
    for destination, observed in observed_mounts.items():
        expected = {
            key: value
            for key, value in expected_mounts[destination].items()
            if key != "source_control"
        }
        if destination == "/sys/fs/cgroup":
            expected["root"] = "/"
        if observed != expected:
            raise SystemExit(
                f"post-start mount source provenance changed: {destination!r}"
            )

observed_mounts = parse_mountinfo(
    Path("/proc/self/mountinfo").read_text(), "post-start container", True
)
validate_namespace_stacks(
    observed_mounts,
    masked_path_counts,
    "post-start container",
    required_security_destinations,
)
compare_mount_provenance(expected_mounts, observed_mounts)

provenance_sha256 = hashlib.sha256(
    (canonical_provenance + "\n").encode("utf-8")
).hexdigest()
print(
    json.dumps(
        {
            "declared_host_binds": dict(sorted(declared_host_binds.items())),
            "image_root": {
                "access": expected_mounts["/"]["access"],
                "filesystem": expected_mounts["/"]["filesystem"],
                "source_control": expected_mounts["/"]["source_control"],
            },
            "mount_provenance_sha256": provenance_sha256,
            "namespace_identities": dict(sorted(observed_namespace_identities.items())),
            "runtime_mounts": {
                destination: {
                    "access": record["access"],
                    "filesystem": record["filesystem"],
                    "multiplicity": len(record["mount_chain"]),
                    "source_control": record["source_control"],
                }
                for destination, record in sorted(expected_mounts.items())
                if destination not in declared_host_binds and destination != "/"
            },
            "schema": "io.nisavid.codiquary.container-mount-projection/v5",
        },
        sort_keys=True,
    )
)
PY_MOUNTS
      rm -f "$mount_provenance_path"
      python3 - <<"PY_NETWORK"
import errno
import socket

probes = (
    (socket.AF_INET, ("192.0.2.1", 9), "ipv4"),
    (socket.AF_INET6, ("2001:db8::1", 9, 0, 0), "ipv6"),
)
for family, address, label in probes:
    sock = socket.socket(family, socket.SOCK_STREAM)
    sock.settimeout(1)
    try:
        sock.connect(address)
    except OSError as error:
        if error.errno != errno.ENETUNREACH:
            raise SystemExit(f"{label} denial was not ENETUNREACH: {error!r}")
        print(f"{label}_test_net=ENETUNREACH")
    else:
        raise SystemExit(f"{label} TEST-NET connection unexpectedly succeeded")
    finally:
        sock.close()
PY_NETWORK
      printf "%s\n" CODIQUARY_EXECUTOR_PREFLIGHT_COMPLETE
      IFS= read -r release_record
      test "$release_record" = CODIQUARY_RELEASE_V1
      exec "$@" > /phase/output/stdout.txt 2> /phase/output/stderr.txt
    ' cq-phase "$@"
  )

  local create_stdout="$phase_boundary/container-id.txt"
  local create_stderr="$phase_boundary/container-create-stderr.txt"
  local create_call_status
  cleanup_armed=1
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-create" \
    --controller-input "$CQ_SECCOMP_PROFILE" "$CQ_SECCOMP_SHA256" \
    "${create_arguments[@]}" \
    > "$create_stdout" 2> "$create_stderr"; then
    create_call_status=0
  else
    create_call_status=$?
  fi
  local create_controller_status
  create_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-create") || return 125
  test "$create_call_status" -eq "$create_controller_status" || return 125
  test "$create_controller_status" -eq 0 || return 125
  local -a container_ids=()
  mapfile -t container_ids < "$create_stdout" || return 125
  test "${#container_ids[@]}" -eq 1 || return 125
  container_id=${container_ids[0]}
  [[ "$container_id" =~ ^[0-9a-f]{64}$ ]] || return 125

  local created_inspect="$phase_boundary/container-created-inspect.json"
  local created_inspect_stderr="$phase_boundary/container-created-inspect-stderr.txt"
  local created_inspect_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-created-inspect" container inspect "$container_id" \
    > "$created_inspect" 2> "$created_inspect_stderr"; then
    created_inspect_call_status=0
  else
    created_inspect_call_status=$?
  fi
  local created_inspect_controller_status
  created_inspect_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-created-inspect") \
    || return 125
  test "$created_inspect_call_status" -eq \
    "$created_inspect_controller_status" || return 125
  test "$created_inspect_controller_status" -eq 0 || return 125

  /usr/bin/python3 - \
    "$created_inspect" "$phase_boundary/declared-mounts.json" \
    "$container_ownership" "$container_id" "$container_name" \
    "$CQ_EXECUTOR_CONFIG_SHA256" \
    "$CQ_REPO" /repo ro \
    "$CQ_INPUTS" /inputs ro \
    "$CQ_CARGO_HOME" /cargo ro \
    "$CQ_CARGO_INVENTORY" /execution-cargo-home-inventory.json ro \
    "$phase_target" /phase/target rw \
    "$phase_tmp" /phase/tmp rw \
    "$phase_home" /phase/home rw \
    "$phase_output" /phase/output rw \
    "$phase_fixtures" /phase/fixtures rw \
    "$phase_work" /repo/proofs/exact-target-tough/.work rw \
    <<'PY_DECLARED_MOUNTS' || return 125
import json
from pathlib import Path
import sys

inspection_path = Path(sys.argv[1])
output_path = Path(sys.argv[2])
ownership_path = Path(sys.argv[3])
container_id = sys.argv[4]
container_name = sys.argv[5]
config_sha256 = sys.argv[6]
mount_arguments = sys.argv[7:]
if len(mount_arguments) % 3:
    raise SystemExit("mount expectation arguments are incomplete")
expected = {}
for index in range(0, len(mount_arguments), 3):
    source, destination, access = mount_arguments[index:index + 3]
    if destination in expected or access not in {"ro", "rw"}:
        raise SystemExit("invalid duplicate mount expectation")
    expected[destination] = {
        "access": access,
        "source": Path(source).resolve(strict=True),
    }

inspection = json.loads(inspection_path.read_text(encoding="utf-8"))
if len(inspection) != 1:
    raise SystemExit("expected one created-container inspection")
container = inspection[0]
if container["Id"] != container_id:
    raise SystemExit("created container ID changed")
if container["Name"].removeprefix("/") != container_name:
    raise SystemExit("created container name changed")
if container["Image"].removeprefix("sha256:") != config_sha256:
    raise SystemExit("created container image changed")
if container["HostConfig"].get("AutoRemove") is not False:
    raise SystemExit("created container must be retained")
with ownership_path.open("x", encoding="utf-8") as output:
    output.write(
        json.dumps(
            {
                "container_id": container_id,
                "container_name": container_name,
                "image_config_sha256": config_sha256,
                "schema": "io.nisavid.codiquary.container-ownership/v1",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )

observed = {}
for mount in container["Mounts"]:
    destination = mount.get("Destination")
    if destination not in expected or destination in observed:
        raise SystemExit(f"undeclared or duplicate bind mount: {destination!r}")
    if mount.get("Type") != "bind" or type(mount.get("RW")) is not bool:
        raise SystemExit(f"mount is not a classified bind: {destination!r}")
    access = "rw" if mount["RW"] else "ro"
    source = Path(mount["Source"]).resolve(strict=True)
    if access != expected[destination]["access"]:
        raise SystemExit(f"mount access changed: {destination!r}")
    if source != expected[destination]["source"]:
        raise SystemExit(f"mount source changed: {destination!r}")
    observed[destination] = access
if set(observed) != set(expected):
    raise SystemExit(
        "declared bind-mount set changed: "
        f"missing={sorted(set(expected) - set(observed))!r}"
    )
output_path.write_text(
    json.dumps(
        {
            "mounts": dict(sorted(observed.items())),
            "schema": "io.nisavid.codiquary.declared-container-mounts/v1",
        },
        indent=2,
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
PY_DECLARED_MOUNTS

  local init_stdout="$phase_boundary/container-init.txt"
  local init_stderr="$phase_boundary/container-init-stderr.txt"
  local init_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-init" container init "$container_id" \
    > "$init_stdout" 2> "$init_stderr"; then
    init_call_status=0
  else
    init_call_status=$?
  fi
  local init_controller_status
  init_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-init") || return 125
  test "$init_call_status" -eq "$init_controller_status" || return 125
  test "$init_controller_status" -eq 0 || return 125

  local initialized_inspect="$phase_boundary/container-initialized-inspect.json"
  local initialized_inspect_stderr="$phase_boundary/container-initialized-inspect-stderr.txt"
  local initialized_inspect_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-initialized-inspect" container inspect "$container_id" \
    > "$initialized_inspect" 2> "$initialized_inspect_stderr"; then
    initialized_inspect_call_status=0
  else
    initialized_inspect_call_status=$?
  fi
  local initialized_inspect_controller_status
  initialized_inspect_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-initialized-inspect") \
    || return 125
  test "$initialized_inspect_call_status" -eq \
    "$initialized_inspect_controller_status" || return 125
  test "$initialized_inspect_controller_status" -eq 0 || return 125

  local shm_binding_observer="$phase_boundary/shm-source-binding-observer.py"
  test ! -e "$shm_binding_observer" || return 125
  /usr/bin/tee "$shm_binding_observer" >/dev/null <<'PY_SHM_SOURCE_BINDING' \
    || return 125
#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

SCHEMA = "io.nisavid.codiquary.conmon-shm-source-binding/v3"
REQUIRED_STATX_MASK = 0x1101
AT_FDCWD = -100
AT_SYMLINK_NOFOLLOW = 0x100
AT_NO_AUTOMOUNT = 0x800
SHM_OPTIONS = Counter(
    {
        "bind": 1,
        "nodev": 2,
        "noexec": 2,
        "nosuid": 2,
        "ro": 1,
        "rprivate": 1,
    }
)


class StatxTimestamp(ctypes.Structure):
    _fields_ = [
        ("tv_sec", ctypes.c_int64),
        ("tv_nsec", ctypes.c_uint32),
        ("reserved", ctypes.c_int32),
    ]


class Statx(ctypes.Structure):
    _fields_ = [
        ("stx_mask", ctypes.c_uint32),
        ("stx_blksize", ctypes.c_uint32),
        ("stx_attributes", ctypes.c_uint64),
        ("stx_nlink", ctypes.c_uint32),
        ("stx_uid", ctypes.c_uint32),
        ("stx_gid", ctypes.c_uint32),
        ("stx_mode", ctypes.c_uint16),
        ("spare0", ctypes.c_uint16),
        ("stx_ino", ctypes.c_uint64),
        ("stx_size", ctypes.c_uint64),
        ("stx_blocks", ctypes.c_uint64),
        ("stx_attributes_mask", ctypes.c_uint64),
        ("stx_atime", StatxTimestamp),
        ("stx_btime", StatxTimestamp),
        ("stx_ctime", StatxTimestamp),
        ("stx_mtime", StatxTimestamp),
        ("stx_rdev_major", ctypes.c_uint32),
        ("stx_rdev_minor", ctypes.c_uint32),
        ("stx_dev_major", ctypes.c_uint32),
        ("stx_dev_minor", ctypes.c_uint32),
        ("stx_mnt_id", ctypes.c_uint64),
        ("stx_dio_mem_align", ctypes.c_uint32),
        ("stx_dio_offset_align", ctypes.c_uint32),
        ("spare3", ctypes.c_uint64 * 12),
    ]


def fail(message: str) -> None:
    raise SystemExit(message)


def decode_mountinfo(value: str) -> str:
    decoded = re.sub(
        r"\\([0-7]{3})",
        lambda match: chr(int(match.group(1), 8)),
        value,
    )
    if "\n" in decoded:
        fail("newline in source-binding mountinfo field")
    return decoded


def parse_mountinfo(text: str, label: str) -> list[dict[str, str]]:
    records = []
    mount_ids = set()
    for line in text.splitlines():
        fields = line.split()
        try:
            separator = fields.index("-")
        except ValueError as error:
            raise SystemExit(f"{label} mountinfo record has no separator") from error
        if separator < 6 or len(fields) <= separator + 3:
            fail(f"{label} mountinfo record is incomplete")
        mount_id, parent_id = fields[:2]
        root = decode_mountinfo(fields[3])
        destination = decode_mountinfo(fields[4])
        source = decode_mountinfo(fields[separator + 2])
        if (
            not re.fullmatch(r"[1-9][0-9]*", mount_id)
            or not re.fullmatch(r"[1-9][0-9]*", parent_id)
            or mount_id in mount_ids
            or not root.startswith("/")
            or not destination.startswith("/")
            or not source
            or not re.fullmatch(r"[0-9]+:[0-9]+", fields[2])
        ):
            fail(f"{label} has an invalid mount: {destination!r}")
        mount_ids.add(mount_id)
        options = set(fields[5].split(","))
        if "ro" in options and "rw" in options:
            fail(f"{label} mount has conflicting access: {destination!r}")
        if "ro" in options:
            access = "ro"
        elif "rw" in options:
            access = "rw"
        else:
            fail(f"{label} mount has no access mode: {destination!r}")
        records.append(
            {
                "access": access,
                "destination": destination,
                "filesystem": fields[separator + 1],
                "major_minor": fields[2],
                "mount_id": mount_id,
                "parent_id": parent_id,
                "root": root,
                "source": source,
            }
        )
    return records


def process_identity(proc_root: Path, pid: int, label: str) -> dict[str, object]:
    process_root = proc_root / str(pid)
    process_stat = process_root.stat()
    raw_stat = (process_root / "stat").read_text(encoding="ascii")
    close_paren = raw_stat.rfind(")")
    remaining = raw_stat[close_paren + 2 :].split() if close_paren >= 0 else []
    if len(remaining) <= 19 or not remaining[19].isdigit() or remaining[19] == "0":
        fail(f"{label} process stat is incomplete")
    namespace_proc_names = {
        "user": "user",
        "mnt": "mnt",
        "ipc": "ipc",
        "pid": "pid",
        "net": "net",
        "uts": "uts",
        "cgroup": "cgroup",
    }
    namespaces = {}
    for name, proc_name in namespace_proc_names.items():
        identity = os.readlink(process_root / "ns" / proc_name)
        if not re.fullmatch(rf"{re.escape(proc_name)}:\[[1-9][0-9]*\]", identity):
            fail(f"{label} process has an invalid {name} namespace identity")
        namespaces[name] = identity
    membership = (process_root / "cgroup").read_bytes().decode("utf-8")
    match = re.fullmatch(r"0::(/[^\n\x00]*)\n", membership)
    if match is None:
        fail(f"{label} process has no exact unified cgroup membership")
    cgroup_path = match.group(1)
    if (
        PurePosixPath(cgroup_path).as_posix() != cgroup_path
        or cgroup_path.startswith("//")
        or ".." in cgroup_path.split("/")
        or any(ord(character) < 32 or ord(character) == 127 for character in cgroup_path)
    ):
        fail(f"{label} process cgroup path is not canonical")
    return {
        "cgroup_path": cgroup_path,
        "namespaces": namespaces,
        "pid": pid,
        "proc_inode": process_stat.st_ino,
        "starttime_ticks": remaining[19],
    }


def symlink_free_beneath(root: Path, absolute_path: Path, label: str) -> Path:
    if not absolute_path.is_absolute() or ".." in absolute_path.parts:
        fail(f"{label} is not an absolute canonical path")
    current = root
    for component in PurePosixPath(absolute_path.as_posix()).parts[1:]:
        current = current / component
        try:
            mode = current.lstat().st_mode
        except OSError as error:
            raise SystemExit(f"{label} component is inaccessible") from error
        if stat.S_ISLNK(mode):
            fail(f"{label} traverses a symlink")
    return current


def read_statx(path: Path, label: str) -> dict[str, object]:
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        call = libc.statx
    except AttributeError as error:
        raise SystemExit("statx is unavailable") from error
    call.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.POINTER(Statx),
    ]
    call.restype = ctypes.c_int
    result = Statx()
    encoded = os.fsencode(path)
    if call(
        AT_FDCWD,
        encoded,
        AT_SYMLINK_NOFOLLOW | AT_NO_AUTOMOUNT,
        REQUIRED_STATX_MASK,
        ctypes.byref(result),
    ) != 0:
        error_number = ctypes.get_errno()
        raise SystemExit(f"{label} statx failed: {errno.errorcode.get(error_number, error_number)}")
    observed = {
        "device_major": int(result.stx_dev_major),
        "device_minor": int(result.stx_dev_minor),
        "inode": int(result.stx_ino),
        "mask": int(result.stx_mask),
        "mode": int(result.stx_mode),
        "mount_id": int(result.stx_mnt_id),
        "type": "directory" if stat.S_ISDIR(result.stx_mode) else "other",
    }
    return observed


def statx_identity(path: Path, label: str) -> dict[str, object]:
    observed = read_statx(path, label)
    if observed["mask"] & REQUIRED_STATX_MASK != REQUIRED_STATX_MASK:
        fail(f"{label} statx mask omits required fields")
    if (
        observed["type"] != "directory"
        or observed["mode"] & 0o170000 != 0o040000
        or observed["inode"] <= 0
        or observed["mount_id"] <= 0
    ):
        fail(f"{label} statx identity is not a mounted directory")
    return observed


def validate_previous(current: dict[str, object], previous_path: Path) -> None:
    previous = json.loads(previous_path.read_text(encoding="utf-8"))
    if not isinstance(previous, dict) or previous.get("schema") != SCHEMA:
        fail("pre-start shared-memory observation is malformed")
    if previous.get("phase") != "pre-start":
        fail("pre-start shared-memory observation has the wrong phase")
    stable_fields = set(current) - {"phase"}
    if set(previous) != set(current) or any(
        previous[field] != current[field] for field in stable_fields
    ):
        fail("post-start shared-memory provenance changed")


if len(sys.argv) != 8:
    fail(
        "usage: shm-source-binding-observer.py PHASE INSPECTION RETAINED-OCI "
        "OUTPUT EXECUTION-STATE CONTAINER-ID PREVIOUS-OR-DASH"
    )
phase = sys.argv[1]
inspection_path = Path(sys.argv[2])
retained_oci_path = Path(sys.argv[3])
output_path = Path(sys.argv[4])
execution_state_argument = Path(sys.argv[5])
container_id = sys.argv[6]
previous_argument = sys.argv[7]
if phase not in {"pre-start", "post-start-gate"}:
    fail("shared-memory observation phase changed")
if (phase == "pre-start") != (previous_argument == "-"):
    fail("shared-memory observation phase is out of order")
if not re.fullmatch(r"[0-9a-f]{64}", container_id):
    fail("shared-memory observation container ID is invalid")
execution_state = execution_state_argument.resolve(strict=True)
if execution_state != execution_state_argument or execution_state.is_symlink():
    fail("execution state is symlink-confused")

inspection = json.loads(inspection_path.read_text(encoding="utf-8"))
if len(inspection) != 1 or inspection[0].get("Id") != container_id:
    fail("source observation is not bound to the initialized container")
container = inspection[0]
if container.get("GraphDriver", {}).get("Name") != "overlay":
    fail("source observation storage driver changed")
state = container.get("State")
if not isinstance(state, dict):
    fail("source observation has no container state")
container_pid = state.get("Pid")
monitor_pid = state.get("ConmonPid")
if (
    type(container_pid) is not int
    or container_pid <= 0
    or type(monitor_pid) is not int
    or monitor_pid <= 0
    or monitor_pid == container_pid
):
    fail("source observation has invalid process PIDs")

expected_userdata = (
    execution_state / "root" / "overlay-containers" / container_id / "userdata"
)
expected_oci_path = expected_userdata / "config.json"
raw_oci_path = container.get("OCIConfigPath")
if raw_oci_path != str(expected_oci_path):
    fail("effective OCI path is not bound to the exact container")
if expected_oci_path.resolve(strict=True) != expected_oci_path:
    fail("effective OCI path traverses a symlink")
oci_bytes = expected_oci_path.read_bytes()
if phase == "pre-start":
    with retained_oci_path.open("xb") as output:
        output.write(oci_bytes)
else:
    if oci_bytes != retained_oci_path.read_bytes():
        fail("effective OCI bytes changed")
spec = json.loads(oci_bytes)
shm_mounts = [
    mount
    for mount in spec.get("mounts", [])
    if isinstance(mount, dict) and mount.get("destination") == "/dev/shm"
]
expected_source = expected_userdata / "shm"
if len(shm_mounts) != 1:
    fail("effective OCI shared-memory mount is not unique")
shm_mount = shm_mounts[0]
if (
    set(shm_mount) != {"destination", "type", "source", "options"}
    or shm_mount.get("type") != "bind"
    or shm_mount.get("source") != str(expected_source)
    or not isinstance(shm_mount.get("options"), list)
    or any(not isinstance(option, str) for option in shm_mount["options"])
    or Counter(shm_mount["options"]) != SHM_OPTIONS
):
    fail("effective OCI shared-memory source shape changed")

expected_pidfile = (
    execution_state
    / "runroot"
    / "overlay-containers"
    / container_id
    / "userdata"
    / "conmon.pid"
)
try:
    pidfile_mode = expected_pidfile.lstat().st_mode
except OSError as error:
    raise SystemExit("conmon pidfile is inaccessible") from error
if (
    not stat.S_ISREG(pidfile_mode)
    or expected_pidfile.is_symlink()
    or expected_pidfile.resolve(strict=True) != expected_pidfile
):
    fail("conmon pidfile is not a symlink-free regular file")
# The pinned conmon writes decimal PID bytes without a line terminator.
pidfile_text = expected_pidfile.read_text(encoding="ascii")
if not re.fullmatch(r"[1-9][0-9]*", pidfile_text):
    fail("conmon pidfile is malformed")
if int(pidfile_text) != monitor_pid:
    fail("conmon pidfile does not name the inspected monitor")

proc_root = Path("/proc")
monitor_before = process_identity(proc_root, monitor_pid, "monitor")
container_before = process_identity(proc_root, container_pid, "container")
monitor_process_root = proc_root / str(monitor_pid)
container_process_root = proc_root / str(container_pid)
monitor_mountinfo = (monitor_process_root / "mountinfo").read_text(encoding="utf-8")
container_mountinfo = (container_process_root / "mountinfo").read_text(
    encoding="utf-8"
)
source_probe = symlink_free_beneath(
    monitor_process_root / "root", expected_source, "shared-memory source"
)
target_probe = symlink_free_beneath(
    container_process_root / "root", Path("/dev/shm"), "shared-memory target"
)
source_statx = statx_identity(source_probe, "shared-memory source")
target_statx = statx_identity(target_probe, "shared-memory target")
monitor_after = process_identity(proc_root, monitor_pid, "monitor")
container_after = process_identity(proc_root, container_pid, "container")
if monitor_before != monitor_after:
    fail("monitor identity changed during source observation")
if container_before != container_after:
    fail("container identity changed during source observation")
if monitor_before["namespaces"]["user"] != container_before["namespaces"]["user"]:
    fail("monitor and container user namespaces differ")
if monitor_before["namespaces"]["mnt"] == container_before["namespaces"]["mnt"]:
    fail("monitor does not provide a distinct source-owning mount namespace")

monitor_mounts = parse_mountinfo(monitor_mountinfo, "monitor")
owning = [
    record
    for record in monitor_mounts
    if Path(record["destination"]) == expected_source
    or Path(record["destination"]) in expected_source.parents
]
if not owning:
    fail("no monitor mount owns the shared-memory source")
deepest = max(len(PurePosixPath(record["destination"]).parts) for record in owning)
owner_candidates = [
    record
    for record in owning
    if len(PurePosixPath(record["destination"]).parts) == deepest
]
if len(owner_candidates) != 1:
    fail("shared-memory source owner is missing or stacked")
source_owner = owner_candidates[0]
if (
    source_owner["destination"] != str(expected_source)
    or source_owner["access"] != "rw"
    or source_owner["filesystem"] != "tmpfs"
    or source_owner["root"] != "/"
    or source_owner["source"] != "shm"
    or source_owner["mount_id"] != str(source_statx["mount_id"])
    or source_owner["major_minor"]
    != f'{source_statx["device_major"]}:{source_statx["device_minor"]}'
):
    fail("shared-memory source owner changed")
mounts_by_id = {record["mount_id"]: record for record in monitor_mounts}
ancestor_ids = set()
ancestor = source_owner
while ancestor is not None:
    if ancestor["mount_id"] in ancestor_ids:
        fail("shared-memory source ancestry is cyclic")
    ancestor_ids.add(ancestor["mount_id"])
    ancestor = mounts_by_id.get(ancestor["parent_id"])

target_candidates = [
    record
    for record in parse_mountinfo(container_mountinfo, "initialized container")
    if record["destination"] == "/dev/shm"
]
if len(target_candidates) != 1:
    fail("initialized shared-memory target is missing or stacked")
target_mount = target_candidates[0]
if (
    target_mount["access"] != "ro"
    or target_mount["filesystem"] != "tmpfs"
    or target_mount["root"] != "/"
    or target_mount["source"] != "shm"
    or target_mount["mount_id"] != str(target_statx["mount_id"])
    or target_mount["major_minor"]
    != f'{target_statx["device_major"]}:{target_statx["device_minor"]}'
):
    fail("initialized shared-memory target changed")
if (
    source_statx["device_major"] != target_statx["device_major"]
    or source_statx["device_minor"] != target_statx["device_minor"]
):
    fail("shared-memory source/target device mismatch")
if source_statx["inode"] != target_statx["inode"]:
    fail("shared-memory source/target inode mismatch")

observation = {
    "container_after": container_after,
    "container_before": container_before,
    "container_id": container_id,
    "conmon_pidfile": {
        "path": str(expected_pidfile),
        "pid": monitor_pid,
        "regular": True,
        "symlink_free": True,
    },
    "expected_task_source": str(expected_source),
    "monitor_after": monitor_after,
    "monitor_before": monitor_before,
    "oci_config_sha256": hashlib.sha256(oci_bytes).hexdigest(),
    "oci_shm_mount": shm_mount,
    "phase": phase,
    "schema": SCHEMA,
    "source_owner": source_owner,
    "source_owner_candidates": len(owner_candidates),
    "source_path_components_symlink_free": True,
    "source_projection": {
        key: source_owner[key]
        for key in ("filesystem", "major_minor", "root", "source")
    },
    "source_statx": source_statx,
    "target_mount": {
        **{key: target_mount[key] for key in (
            "access", "destination", "filesystem", "major_minor", "root", "source"
        )},
        "mount_chain": [
            {
                "mount_id": target_mount["mount_id"],
                "parent_id": target_mount["parent_id"],
            }
        ],
    },
    "target_statx": target_statx,
}
if phase == "post-start-gate":
    validate_previous(observation, Path(previous_argument))
with output_path.open("x", encoding="utf-8") as output:
    output.write(json.dumps(observation, indent=2, sort_keys=True) + "\n")
PY_SHM_SOURCE_BINDING
  chmod 500 "$shm_binding_observer" || return 125

  local pre_start_shm_binding="$phase_boundary/pre-start-shm-source-binding.json"
  /usr/bin/python3 "$shm_binding_observer" \
    pre-start "$initialized_inspect" \
    "$phase_boundary/effective-oci-config.json" "$pre_start_shm_binding" \
    "$CQ_EXECUTION_STATE" "$container_id" - || return 125

  /usr/bin/python3 - \
    "$initialized_inspect" "$phase_boundary/effective-oci-config.json" \
    "$phase_boundary/effective-mounts.json" \
    "$phase_boundary/pre-start-mount-provenance.json" \
    "$pre_start_shm_binding" \
    "$container_id" "$container_name" "$CQ_EXECUTOR_CONFIG_SHA256" \
    "$CQ_EXECUTION_STATE" "$CQ_SECCOMP_PROFILE" "$CQ_SECCOMP_SHA256" \
    "$CQ_REPO" /repo ro \
    "$CQ_INPUTS" /inputs ro \
    "$CQ_CARGO_HOME" /cargo ro \
    "$CQ_CARGO_INVENTORY" /execution-cargo-home-inventory.json ro \
    "$phase_target" /phase/target rw \
    "$phase_tmp" /phase/tmp rw \
    "$phase_home" /phase/home rw \
    "$phase_output" /phase/output rw \
    "$phase_fixtures" /phase/fixtures rw \
    "$phase_work" /repo/proofs/exact-target-tough/.work rw \
    <<'PY_EFFECTIVE_MOUNTS' || return 125
from collections import Counter
import glob
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

inspection_path = Path(sys.argv[1])
spec_copy_path = Path(sys.argv[2])
output_path = Path(sys.argv[3])
provenance_path = Path(sys.argv[4])
shm_binding_path = Path(sys.argv[5])
container_id = sys.argv[6]
container_name = sys.argv[7]
config_sha256 = sys.argv[8]
execution_state = Path(sys.argv[9]).resolve(strict=True)
seccomp_profile_path = Path(sys.argv[10]).resolve(strict=True)
seccomp_profile_sha256 = sys.argv[11]
mount_arguments = sys.argv[12:]
if len(mount_arguments) % 3:
    raise SystemExit("mount expectation arguments are incomplete")

expected_host_binds = {}
for index in range(0, len(mount_arguments), 3):
    source, destination, access = mount_arguments[index:index + 3]
    if destination in expected_host_binds or access not in {"ro", "rw"}:
        raise SystemExit("invalid duplicate mount expectation")
    expected_host_binds[destination] = {
        "access": access,
        "source": Path(source).resolve(strict=True),
    }

inspection = json.loads(inspection_path.read_text(encoding="utf-8"))
if len(inspection) != 1:
    raise SystemExit("expected one initialized-container inspection")
container = inspection[0]
if container["Id"] != container_id:
    raise SystemExit("initialized container ID changed")
if container["Name"].removeprefix("/") != container_name:
    raise SystemExit("initialized container name changed")
if container["Image"].removeprefix("sha256:") != config_sha256:
    raise SystemExit("initialized container image changed")
if container["HostConfig"].get("AutoRemove") is not False:
    raise SystemExit("initialized container must be retained")
state = container["State"]
if (
    state.get("Status") != "initialized"
    or state.get("Running") is not False
    or state.get("Paused") is not False
    or state.get("Restarting") is not False
    or state.get("OOMKilled") is not False
    or state.get("Dead") is not False
    or state.get("Error") != ""
):
    raise SystemExit("container did not reach a clean initialized state")
container_pid = state.get("Pid")
if type(container_pid) is not int or container_pid <= 0:
    raise SystemExit("initialized container has no positive process PID")

raw_oci_config_path = container.get("OCIConfigPath")
if (
    not isinstance(raw_oci_config_path, str)
    or not raw_oci_config_path.startswith("/")
    or "\n" in raw_oci_config_path
):
    raise SystemExit("initialized inspection has no absolute OCIConfigPath")
oci_config_path = Path(raw_oci_config_path)
resolved_oci_config_path = oci_config_path.resolve(strict=True)
if oci_config_path != resolved_oci_config_path:
    raise SystemExit("OCIConfigPath traverses a symlink")
if execution_state not in resolved_oci_config_path.parents:
    raise SystemExit("OCIConfigPath escaped task-owned Podman state")
oci_mode = resolved_oci_config_path.lstat().st_mode
if not stat.S_ISREG(oci_mode) or resolved_oci_config_path.is_symlink():
    raise SystemExit("OCIConfigPath is not a regular file")

spec_bytes = resolved_oci_config_path.read_bytes()
if spec_bytes != spec_copy_path.read_bytes():
    raise SystemExit("effective OCI specification changed during initialized admission")
spec = json.loads(spec_bytes)
if not isinstance(spec, dict) or spec.get("root", {}).get("readonly") is not True:
    raise SystemExit("effective OCI specification has a writable image root")
mounts = spec.get("mounts")
if not isinstance(mounts, list):
    raise SystemExit("effective OCI specification has no mount list")

def container_path(value: object) -> str:
    if not isinstance(value, str) or not value.startswith("/") or "\n" in value:
        raise SystemExit(f"invalid OCI mount destination: {value!r}")
    normalized = PurePosixPath(value).as_posix()
    if normalized != value or ".." in PurePosixPath(value).parts:
        raise SystemExit(f"non-canonical OCI mount destination: {value!r}")
    return value

def access_from(options: set[str]) -> str:
    if "ro" in options and "rw" in options:
        raise SystemExit("OCI mount declares both ro and rw")
    return "ro" if "ro" in options else "rw"

def mount_options(
    destination: str, mount_type: object, raw_options: object
) -> set[str]:
    if (
        not isinstance(raw_options, list)
        or any(not isinstance(option, str) for option in raw_options)
    ):
        raise SystemExit(f"malformed effective OCI mount: {destination!r}")
    option_counts = Counter(raw_options)
    if destination == "/dev/shm":
        expected_option_counts = Counter(
            {
                "bind": 1,
                "nodev": 2,
                "noexec": 2,
                "nosuid": 2,
                "ro": 1,
                "rprivate": 1,
            }
        )
        if mount_type != "bind" or option_counts != expected_option_counts:
            raise SystemExit(f"malformed effective OCI mount: {destination!r}")
    elif any(count != 1 for count in option_counts.values()):
        raise SystemExit(f"malformed effective OCI mount: {destination!r}")
    return set(option_counts)

runtime_state_policy = {
    "/dev/shm": ("directory", {"ro"}),
    "/etc/hostname": ("file", {"ro", "rw"}),
    "/etc/resolv.conf": ("file", {"ro", "rw"}),
    "/run/.containerenv": ("file", {"ro", "rw"}),
}
runtime_pseudo_policy = {
    "/dev": {("tmpfs", "tmpfs", "ro")},
    "/dev/mqueue": {("mqueue", "mqueue", "rw")},
    "/dev/pts": {("devpts", "devpts", "rw")},
    "/proc": {("proc", "proc", "rw")},
    "/sys": {("sysfs", "sysfs", "ro")},
    "/sys/fs/cgroup": {
        ("cgroup", "cgroup", "ro"),
        ("cgroup", "cgroup2", "ro"),
        ("cgroup2", "cgroup", "ro"),
        ("cgroup2", "cgroup2", "ro"),
    },
}
required_runtime_destinations = {
    "/dev",
    "/dev/mqueue",
    "/dev/pts",
    "/dev/shm",
    "/proc",
    "/sys",
    "/sys/fs/cgroup",
}
runtime_source_roots = [
    (execution_state / name).resolve(strict=True) for name in ("root", "runroot")
]
crun_empty_directory = (
    execution_state / "runtime" / "crun" / ".empty-directory"
)

root_config = spec.get("root")
raw_root_path = root_config.get("path") if isinstance(root_config, dict) else None
if (
    not isinstance(raw_root_path, str)
    or not raw_root_path
    or "\n" in raw_root_path
    or ".." in PurePosixPath(raw_root_path).parts
):
    raise SystemExit("effective OCI specification has no safe root path")
root_candidate = Path(raw_root_path)
if not root_candidate.is_absolute():
    root_candidate = resolved_oci_config_path.parent / root_candidate
root_source = root_candidate.resolve(strict=True)
root_mode = root_source.lstat().st_mode
if not stat.S_ISDIR(root_mode) or root_source.is_symlink():
    raise SystemExit("effective OCI root path is not a regular directory")
if not any(
    source_root == root_source or source_root in root_source.parents
    for source_root in runtime_source_roots
):
    raise SystemExit("effective OCI root escaped task-owned Podman state")

seccomp_linux_config = spec.get("linux")
if not isinstance(seccomp_linux_config, dict):
    raise SystemExit("effective OCI specification has no Linux policy")
if spec.get("process", {}).get("capabilities") != {}:
    raise SystemExit("effective OCI specification retained capabilities")

def seccomp_errno(symbolic: object, numeric: object) -> int | None:
    if symbolic:
        errno_values = {"EINVAL": 22, "ENOSYS": 38, "EPERM": 1}
        if not isinstance(symbolic, str) or symbolic not in errno_values:
            raise SystemExit(f"unsupported seccomp errno: {symbolic!r}")
        return errno_values[symbolic]
    if numeric is None or type(numeric) is int and 0 <= numeric <= 2**32 - 1:
        return numeric
    raise SystemExit(f"invalid seccomp errno: {numeric!r}")

def project_seccomp(profile: object) -> dict[str, object]:
    if not isinstance(profile, dict):
        raise SystemExit("reviewed seccomp profile is not an object")
    arch_map = profile.get("archMap")
    if not isinstance(arch_map, list):
        raise SystemExit("reviewed seccomp profile has no architecture map")
    native = [
        entry for entry in arch_map
        if isinstance(entry, dict)
        and entry.get("architecture") == "SCMP_ARCH_X86_64"
    ]
    if len(native) != 1 or not isinstance(native[0].get("subArchitectures"), list):
        raise SystemExit("reviewed seccomp profile has no unique amd64 mapping")
    projected = {
        "architectures": [
            native[0]["architecture"], *native[0]["subArchitectures"]
        ],
        "defaultAction": profile.get("defaultAction"),
        "defaultErrnoRet": seccomp_errno(
            profile.get("defaultErrno"), profile.get("defaultErrnoRet")
        ),
        "syscalls": [],
    }
    syscalls = profile.get("syscalls")
    if not isinstance(syscalls, list):
        raise SystemExit("reviewed seccomp profile has no syscall list")
    for call in syscalls:
        if not isinstance(call, dict):
            raise SystemExit("reviewed seccomp profile has a malformed syscall")
        includes = call.get("includes", {})
        excludes = call.get("excludes", {})
        if not isinstance(includes, dict) or not isinstance(excludes, dict):
            raise SystemExit("reviewed seccomp profile has a malformed filter")
        if "amd64" in excludes.get("arches", []):
            continue
        if includes.get("arches") and "amd64" not in includes["arches"]:
            continue
        if includes.get("caps"):
            continue
        name = call.get("name", "")
        names = call.get("names", [])
        if name and names:
            raise SystemExit("reviewed seccomp syscall has name and names")
        if name:
            names = [name]
        if not isinstance(names, list) or any(
            not isinstance(value, str) or not value for value in names
        ):
            raise SystemExit("reviewed seccomp syscall has invalid names")
        projected_call = {"names": names, "action": call.get("action")}
        errno_ret = seccomp_errno(call.get("errno"), call.get("errnoRet"))
        if errno_ret is not None:
            projected_call["errnoRet"] = errno_ret
        args = []
        for argument in call.get("args", []):
            projected_argument = {
                key: argument[key] for key in ("index", "value", "op")
            }
            if argument.get("valueTwo"):
                projected_argument["valueTwo"] = argument["valueTwo"]
            args.append(projected_argument)
        if args:
            projected_call["args"] = args
        projected["syscalls"].append(projected_call)
    return projected

seccomp_profile_bytes = seccomp_profile_path.read_bytes()
if hashlib.sha256(seccomp_profile_bytes).hexdigest() != seccomp_profile_sha256:
    raise SystemExit("reviewed seccomp profile digest changed")
reviewed_seccomp = json.loads(seccomp_profile_bytes)
expected_seccomp = project_seccomp(reviewed_seccomp)
if seccomp_linux_config.get("seccomp") != expected_seccomp:
    raise SystemExit("effective OCI seccomp policy differs from the reviewed profile")

linux_config = spec.get("linux")
if not isinstance(linux_config, dict):
    raise SystemExit("effective OCI specification has no Linux policy")

expected_namespace_types = {"pid", "network", "ipc", "uts", "mount", "cgroup"}
raw_namespaces = linux_config.get("namespaces")
if not isinstance(raw_namespaces, list):
    raise SystemExit("effective OCI specification has no namespace list")
namespace_types = []
for namespace in raw_namespaces:
    if (
        not isinstance(namespace, dict)
        or set(namespace) - {"type", "path"}
        or not isinstance(namespace.get("type"), str)
        or not isinstance(namespace.get("path", ""), str)
    ):
        raise SystemExit("effective OCI specification has a malformed namespace")
    namespace_type = namespace["type"]
    if namespace.get("path", ""):
        raise SystemExit(f"effective OCI specification joins {namespace_type!r} namespace")
    namespace_types.append(namespace_type)
namespace_type_counts = Counter(namespace_types)
if namespace_type_counts != Counter(expected_namespace_types):
    raise SystemExit(
        "effective OCI namespace types differ from the private contract: "
        f"missing={sorted((Counter(expected_namespace_types) - namespace_type_counts).elements())!r} "
        f"extra={sorted((namespace_type_counts - Counter(expected_namespace_types)).elements())!r}"
    )

def security_paths(field: str) -> list[str]:
    raw_paths = linux_config.get(field)
    if not isinstance(raw_paths, list):
        raise SystemExit(f"effective OCI specification has no {field}")
    paths = [container_path(value) for value in raw_paths]
    for path in paths:
        if not any(path.startswith(root + "/") for root in ("/proc", "/sys")):
            raise SystemExit(f"{field} escaped the runtime security trees: {path!r}")
    return paths

expected_masked_paths = {
    "/proc/acpi",
    "/proc/interrupts",
    "/proc/kcore",
    "/proc/keys",
    "/proc/latency_stats",
    "/proc/sched_debug",
    "/proc/scsi",
    "/proc/timer_list",
    "/proc/timer_stats",
    "/sys/devices/virtual/powercap",
    "/sys/firmware",
    "/sys/fs/selinux",
}
thermal_throttle_paths = {
    container_path(path)
    for path in glob.glob(
        "/sys/devices/system/cpu/cpu*/thermal_throttle"
    )
}
expected_masked_paths.update(thermal_throttle_paths)
expected_masked_path_counts = Counter(expected_masked_paths)
expected_masked_path_counts["/sys/devices/virtual/powercap"] += 1
expected_readonly_paths = {
    "/proc/asound",
    "/proc/bus",
    "/proc/fs",
    "/proc/irq",
    "/proc/sys",
    "/proc/sysrq-trigger",
}
expected_readonly_path_counts = Counter(expected_readonly_paths)

masked_path_counts = Counter(security_paths("maskedPaths"))
readonly_path_counts = Counter(security_paths("readonlyPaths"))
if masked_path_counts != expected_masked_path_counts:
    raise SystemExit(
        "effective OCI maskedPaths differ from the tagged Podman defaults: "
        f"missing={sorted((expected_masked_path_counts - masked_path_counts).elements())!r} "
        f"extra={sorted((masked_path_counts - expected_masked_path_counts).elements())!r}"
    )
if readonly_path_counts != expected_readonly_path_counts:
    raise SystemExit(
        "effective OCI readonlyPaths differ from the tagged Podman defaults: "
        f"missing={sorted((expected_readonly_path_counts - readonly_path_counts).elements())!r} "
        f"extra={sorted((readonly_path_counts - expected_readonly_path_counts).elements())!r}"
    )
masked_paths = set(masked_path_counts)
readonly_paths = set(readonly_path_counts)
if masked_paths & readonly_paths:
    raise SystemExit("effective OCI mask and read-only paths overlap")

declared_host_binds = []
runtime_state_binds = []
runtime_pseudo_filesystems = []
seen_destinations = set()
for mount in mounts:
    if not isinstance(mount, dict):
        raise SystemExit("effective OCI mount is not an object")
    destination = container_path(mount.get("destination"))
    if destination in seen_destinations:
        raise SystemExit(f"duplicate effective OCI mount: {destination!r}")
    seen_destinations.add(destination)
    mount_type = mount.get("type")
    source = mount.get("source")
    raw_options = mount.get("options", [])
    if (
        not isinstance(mount_type, str)
        or not isinstance(source, str)
        or "\n" in source
    ):
        raise SystemExit(f"malformed effective OCI mount: {destination!r}")
    options = mount_options(destination, mount_type, raw_options)
    access = access_from(options)
    is_bind = mount_type == "bind" or bool({"bind", "rbind"} & options)
    record = {
        "access": access,
        "destination": destination,
        "options": sorted(raw_options),
        "source": source,
        "type": mount_type,
    }

    if destination in expected_host_binds:
        if not is_bind or not source.startswith("/"):
            raise SystemExit(f"declared host mount is not a bind: {destination!r}")
        resolved_source = Path(source).resolve(strict=True)
        if resolved_source != expected_host_binds[destination]["source"]:
            raise SystemExit(f"declared host mount source changed: {destination!r}")
        if access != expected_host_binds[destination]["access"]:
            raise SystemExit(f"declared host mount access changed: {destination!r}")
        record["source"] = str(resolved_source)
        declared_host_binds.append(record)
        continue

    if is_bind:
        if destination not in runtime_state_policy or not source.startswith("/"):
            raise SystemExit(f"unallowlisted effective host mount: {destination!r}")
        if destination == "/dev/shm":
            shm_binding = json.loads(shm_binding_path.read_text(encoding="utf-8"))
            if (
                not isinstance(shm_binding, dict)
                or shm_binding.get("schema")
                != "io.nisavid.codiquary.conmon-shm-source-binding/v3"
                or shm_binding.get("phase") != "pre-start"
                or shm_binding.get("container_id") != container_id
                or shm_binding.get("expected_task_source") != source
                or shm_binding.get("oci_config_sha256")
                != hashlib.sha256(spec_bytes).hexdigest()
            ):
                raise SystemExit("shared-memory source observation changed")
            record["source"] = source
            runtime_state_binds.append(record)
            continue
        resolved_source = Path(source).resolve(strict=True)
        if not any(
            root == resolved_source or root in resolved_source.parents
            for root in runtime_source_roots
        ):
            raise SystemExit(f"runtime bind escaped task-owned state: {destination!r}")
        expected_kind, allowed_access = runtime_state_policy[destination]
        source_mode = resolved_source.lstat().st_mode
        observed_kind = (
            "directory" if stat.S_ISDIR(source_mode)
            else "file" if stat.S_ISREG(source_mode)
            else "other"
        )
        if observed_kind != expected_kind or access not in allowed_access:
            raise SystemExit(f"runtime bind shape changed: {destination!r}")
        record["source"] = str(resolved_source)
        runtime_state_binds.append(record)
        continue

    allowed_pseudo = runtime_pseudo_policy.get(destination, set())
    if (mount_type, source, access) not in allowed_pseudo:
        raise SystemExit(f"unallowlisted runtime pseudo-filesystem: {destination!r}")
    runtime_pseudo_filesystems.append(record)

observed_host_destinations = {
    record["destination"] for record in declared_host_binds
}
if observed_host_destinations != set(expected_host_binds):
    raise SystemExit(
        "effective host-bind set changed: "
        f"missing={sorted(set(expected_host_binds) - observed_host_destinations)!r}"
    )
observed_runtime_destinations = {
    record["destination"]
    for record in [*runtime_state_binds, *runtime_pseudo_filesystems]
}
if not required_runtime_destinations <= observed_runtime_destinations:
    raise SystemExit(
        "required runtime pseudo-filesystem is absent: "
        f"{sorted(required_runtime_destinations - observed_runtime_destinations)!r}"
    )

def decode_mountinfo(value: str) -> str:
    decoded = re.sub(
        r"\\([0-7]{3})",
        lambda match: chr(int(match.group(1), 8)),
        value,
    )
    if "\n" in decoded:
        raise SystemExit("newline in mountinfo field")
    return decoded

def canonical_mount_chain(
    value: object, label: str, require_order: bool = False
) -> list[dict[str, str]]:
    if not isinstance(value, list) or not value:
        raise SystemExit(f"{label} has no mount chain")
    links = []
    mount_ids = set()
    for link in value:
        if (
            not isinstance(link, dict)
            or set(link) != {"mount_id", "parent_id"}
            or any(
                not isinstance(link[key], str)
                or not re.fullmatch(r"[1-9][0-9]*", link[key])
                for key in ("mount_id", "parent_id")
            )
            or link["mount_id"] in mount_ids
        ):
            raise SystemExit(f"{label} has an invalid mount chain")
        mount_ids.add(link["mount_id"])
        links.append(link)
    roots = [link for link in links if link["parent_id"] not in mount_ids]
    children = {}
    for link in links:
        if link["parent_id"] in mount_ids:
            children.setdefault(link["parent_id"], []).append(link)
    if len(roots) != 1 or any(len(group) != 1 for group in children.values()):
        raise SystemExit(f"{label} has an ambiguous mount chain")
    ordered = []
    current = roots[0]
    while current is not None:
        ordered.append(current)
        descendants = children.get(current["mount_id"], [])
        current = descendants[0] if descendants else None
    if len(ordered) != len(links):
        raise SystemExit(f"{label} has an ambiguous mount chain")
    if require_order and ordered != links:
        raise SystemExit(f"{label} has a non-canonical mount chain")
    return ordered

def projected_mount(record: dict[str, object]) -> dict[str, object]:
    return {
        key: value
        for key, value in record.items()
        if key not in {"mount_chain", "mount_id", "parent_id"}
    }

def parse_mountinfo(
    text: str,
    label: str,
    allow_stacks: bool = False,
    preserve_stacks: bool = False,
) -> dict[str, object]:
    raw_records = {}
    mount_ids = set()
    for line in text.splitlines():
        fields = line.split()
        try:
            separator = fields.index("-")
        except ValueError as error:
            raise SystemExit(f"{label} mountinfo record has no separator") from error
        if separator < 6 or len(fields) <= separator + 3:
            raise SystemExit(f"{label} mountinfo record is incomplete")
        root = decode_mountinfo(fields[3])
        destination = decode_mountinfo(fields[4])
        source = decode_mountinfo(fields[separator + 2])
        mount_id, parent_id = fields[:2]
        if (
            not root.startswith("/")
            or not destination.startswith("/")
            or not source
            or not re.fullmatch(r"[1-9][0-9]*", mount_id)
            or not re.fullmatch(r"[1-9][0-9]*", parent_id)
            or mount_id in mount_ids
        ):
            raise SystemExit(f"{label} has an invalid mount: {destination!r}")
        mount_ids.add(mount_id)
        mount_options = set(fields[5].split(","))
        if "ro" in mount_options and "rw" in mount_options:
            raise SystemExit(f"{label} mount has conflicting access: {destination!r}")
        if "ro" in mount_options:
            access = "ro"
        elif "rw" in mount_options:
            access = "rw"
        else:
            raise SystemExit(f"{label} mount has no access mode: {destination!r}")
        raw_records.setdefault(destination, []).append(
            {
                "access": access,
                "destination": destination,
                "filesystem": fields[separator + 1],
                "major_minor": fields[2],
                "mount_id": mount_id,
                "parent_id": parent_id,
                "root": root,
                "source": source,
            }
        )

    records = {}
    for destination, stack in raw_records.items():
        chain = canonical_mount_chain(
            [
                {"mount_id": record["mount_id"], "parent_id": record["parent_id"]}
                for record in stack
            ],
            f"{label} mount {destination!r}",
        )
        by_mount_id = {record["mount_id"]: record for record in stack}
        ordered_stack = [by_mount_id[link["mount_id"]] for link in chain]
        if preserve_stacks:
            records[destination] = ordered_stack
            continue
        projection = projected_mount(ordered_stack[0])
        if any(projected_mount(record) != projection for record in ordered_stack[1:]):
            raise SystemExit(
                f"{label} stacked mount provenance differs: {destination!r}"
            )
        if len(ordered_stack) > 1 and not allow_stacks:
            raise SystemExit(f"{label} has a stacked mount: {destination!r}")
        records[destination] = {**projection, "mount_chain": chain}
    return records

def validate_namespace_stacks(
    records: dict[str, dict[str, object]],
    masked_counts: Counter[str],
    label: str,
    required_destinations: set[str] | None = None,
) -> None:
    required_destinations = required_destinations or set()
    missing_required = required_destinations - set(records)
    if missing_required:
        raise SystemExit(
            f"{label} is missing required security submounts: "
            f"{sorted(missing_required)!r}"
        )
    for destination, expected in masked_counts.items():
        if expected > 1 and destination not in records:
            raise SystemExit(f"{label} has an unsupported stack: {destination!r}")
    for destination, record in records.items():
        observed = len(record["mount_chain"])
        expected = masked_counts.get(destination, 0)
        if (expected > 1 or observed > 1) and observed != expected:
            raise SystemExit(f"{label} has an unsupported stack: {destination!r}")

process_root = Path("/proc") / str(container_pid)

def process_identity() -> tuple[int, str]:
    process_stat = process_root.stat()
    raw_stat = (process_root / "stat").read_text(encoding="ascii")
    close_paren = raw_stat.rfind(")")
    remaining = raw_stat[close_paren + 2:].split() if close_paren >= 0 else []
    if len(remaining) <= 19:
        raise SystemExit("initialized process stat is incomplete")
    return process_stat.st_ino, remaining[19]

namespace_proc_names = {
    "pid": "pid",
    "network": "net",
    "ipc": "ipc",
    "uts": "uts",
    "mount": "mnt",
    "cgroup": "cgroup",
}

def observe_namespace_identities() -> dict[str, str]:
    identities = {}
    for namespace_type, proc_name in namespace_proc_names.items():
        identity = os.readlink(process_root / "ns" / proc_name)
        if not re.fullmatch(rf"{re.escape(proc_name)}:\[[1-9][0-9]*\]", identity):
            raise SystemExit(
                f"initialized process has invalid {namespace_type} namespace identity"
            )
        identities[namespace_type] = identity
    return identities

process_identity_before = process_identity()
namespace_identities_before = observe_namespace_identities()
target_mountinfo = (process_root / "mountinfo").read_text(encoding="utf-8")
namespace_root = process_root / "root"

def existing_security_paths(
    root: Path, destinations: set[str], label: str
) -> set[str]:
    existing = set()
    for destination in destinations:
        candidate = root / destination.lstrip("/")
        try:
            candidate.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise SystemExit(
                f"{label} path could not be classified: {destination!r}"
            ) from error
        existing.add(destination)
    return existing

required_masked_paths = existing_security_paths(
    namespace_root, masked_paths, "initialized masked"
)
required_readonly_paths = existing_security_paths(
    namespace_root, readonly_paths, "initialized read-only"
)
process_identity_after = process_identity()
if process_identity_after != process_identity_before:
    raise SystemExit("initialized container process changed during mount observation")
namespace_identities_after = observe_namespace_identities()
if namespace_identities_after != namespace_identities_before:
    raise SystemExit("initialized container namespaces changed during mount observation")

target_mounts = parse_mountinfo(
    target_mountinfo, "initialized container", True
)
validate_namespace_stacks(
    target_mounts,
    masked_path_counts,
    "initialized container",
    required_masked_paths | required_readonly_paths,
)
host_mounts = parse_mountinfo(
    Path("/proc/self/mountinfo").read_text(encoding="utf-8"),
    "controller host",
    preserve_stacks=True,
)

def projected_source(source: Path) -> dict[str, str]:
    owning_stacks = [
        (destination, stack)
        for destination, stack in host_mounts.items()
        if source == Path(destination) or Path(destination) in source.parents
    ]
    if not owning_stacks:
        raise SystemExit(f"no host mount owns admitted source: {source!s}")
    deepest = max(
        len(PurePosixPath(destination).parts)
        for destination, _ in owning_stacks
    )
    candidates = [
        (destination, stack)
        for destination, stack in owning_stacks
        if len(PurePosixPath(destination).parts) == deepest
    ]
    if len(candidates) != 1 or len(candidates[0][1]) != 1:
        raise SystemExit(f"stacked host source mount rejected: {source!s}")
    host_mount = candidates[0][1][0]
    host_mounts_by_id = {
        record["mount_id"]: record
        for stack in host_mounts.values()
        for record in stack
    }
    ancestor_mount_ids = set()
    ancestor = host_mount
    while ancestor is not None:
        mount_id = ancestor["mount_id"]
        if mount_id in ancestor_mount_ids:
            raise SystemExit(f"ambiguous host source mount ancestry: {source!s}")
        ancestor_mount_ids.add(mount_id)
        ancestor = host_mounts_by_id.get(ancestor["parent_id"])
    if any(
        len(stack) > 1 and stack[-1]["mount_id"] not in ancestor_mount_ids
        for _, stack in owning_stacks
    ):
        raise SystemExit(f"hidden host source mount rejected: {source!s}")
    relative = source.relative_to(Path(host_mount["destination"]))
    projected_root = PurePosixPath(host_mount["root"]).joinpath(
        *PurePosixPath(relative.as_posix()).parts
    ).as_posix()
    return {
        "filesystem": host_mount["filesystem"],
        "major_minor": host_mount["major_minor"],
        "root": projected_root,
        "source": host_mount["source"],
    }

remaining_mounts = dict(target_mounts)
provenance_records = {}

def admit_exact(
    destination: str,
    expected: dict[str, object],
    source_control: str,
    expected_multiplicity: int = 1,
) -> None:
    observed = remaining_mounts.pop(destination, None)
    if (
        observed is None
        or projected_mount(observed) != projected_mount(expected)
        or len(observed["mount_chain"]) != expected_multiplicity
    ):
        raise SystemExit(f"initialized mount provenance mismatch: {destination!r}")
    provenance_records[destination] = {
        **observed,
        "source_control": source_control,
    }

root_projection = projected_source(root_source)
admit_exact(
    "/",
    {"access": "ro", "destination": "/", **root_projection},
    "reviewed-image-root",
)

for record in declared_host_binds:
    destination = record["destination"]
    projection = projected_source(Path(record["source"]))
    admit_exact(
        destination,
        {"access": record["access"], "destination": destination, **projection},
        "declared-host-bind",
    )

for record in runtime_state_binds:
    destination = record["destination"]
    if destination == "/dev/shm":
        projection = shm_binding["source_projection"]
        source_control = "task-conmon-shm-bind"
    else:
        projection = projected_source(Path(record["source"]))
        source_control = "task-state-bind"
    admit_exact(
        destination,
        {"access": record["access"], "destination": destination, **projection},
        source_control,
    )

post_start_pseudo_policy = {
    "/dev": {("tmpfs", "tmpfs", "/", "ro")},
    "/dev/mqueue": {("mqueue", "mqueue", "/", "rw")},
    "/dev/pts": {("devpts", "devpts", "/", "rw")},
    "/proc": {("proc", "proc", "/", "rw")},
    "/sys": {("sysfs", "sysfs", "/", "ro")},
}
for record in runtime_pseudo_filesystems:
    destination = record["destination"]
    observed = remaining_mounts.get(destination)
    if observed is None:
        raise SystemExit(f"initialized pseudo-filesystem is absent: {destination!r}")
    if destination == "/sys/fs/cgroup":
        # cgroupfs names this container's subtree with its complete container ID.
        cgroup_path = shm_binding["container_before"]["cgroup_path"]
        if PurePosixPath(cgroup_path).name != container_id:
            raise SystemExit("initialized process cgroup is not bound to this container")
        projection = projected_source(
            Path("/sys/fs/cgroup").joinpath(*PurePosixPath(cgroup_path).parts[1:])
        )
        if projection["filesystem"] != "cgroup2":
            raise SystemExit("controller cgroup source is not the unified hierarchy")
        admit_exact(
            destination,
            {
                "access": "ro",
                "destination": destination,
                "filesystem": "cgroup2",
                "major_minor": projection["major_minor"],
                "root": projection["root"],
                "source": record["source"],
            },
            "task-process-cgroup",
        )
        continue
    observed_tuple = (
        observed["filesystem"],
        observed["source"],
        observed["root"],
        observed["access"],
    )
    if observed_tuple not in post_start_pseudo_policy[destination]:
        raise SystemExit(
            f"initialized pseudo-filesystem source changed: {destination!r}"
        )
    admit_exact(destination, observed, "oci-pseudo-filesystem")

host_device_policy = {
    "/dev/full": (1, 7),
    "/dev/null": (1, 3),
    "/dev/random": (1, 8),
    "/dev/tty": (5, 0),
    "/dev/urandom": (1, 9),
    "/dev/zero": (1, 5),
}
for destination, (expected_major, expected_minor) in host_device_policy.items():
    observed = remaining_mounts.get(destination)
    if observed is None:
        continue
    source_path = Path(destination)
    source_mode = source_path.lstat()
    if (
        source_path.resolve(strict=True) != source_path
        or not stat.S_ISCHR(source_mode.st_mode)
        or os.major(source_mode.st_rdev) != expected_major
        or os.minor(source_mode.st_rdev) != expected_minor
    ):
        raise SystemExit(f"host source is not the required device: {destination!r}")
    projection = projected_source(source_path)
    admit_exact(
        destination,
        {"access": "rw", "destination": destination, **projection},
        "oci-crun-host-device",
    )

def projected_child_root(
    parent: dict[str, str], parent_path: str, child_path: str
) -> str:
    relative = PurePosixPath(child_path).relative_to(PurePosixPath(parent_path))
    return PurePosixPath(parent["root"]).joinpath(*relative.parts).as_posix()

for destination in sorted(readonly_paths):
    observed = remaining_mounts.get(destination)
    if observed is None:
        if destination in required_readonly_paths:
            raise SystemExit(
                f"required read-only remount is absent: {destination!r}"
            )
        continue
    parents = [
        (path, record)
        for path, record in provenance_records.items()
        if path != destination and PurePosixPath(path) in PurePosixPath(destination).parents
    ]
    if not parents:
        raise SystemExit(f"read-only mount has no admitted parent: {destination!r}")
    parent_path, parent = max(
        parents, key=lambda item: len(PurePosixPath(item[0]).parts)
    )
    expected = {
        "access": "ro",
        "destination": destination,
        "filesystem": parent["filesystem"],
        "major_minor": parent["major_minor"],
        "root": projected_child_root(parent, parent_path, destination),
        "source": parent["source"],
    }
    admit_exact(destination, expected, "oci-readonly-remount")

dev_mount = provenance_records.get("/dev")
if dev_mount is None:
    raise SystemExit("admitted /dev mount is absent")
dev_null_root = projected_child_root(dev_mount, "/dev", "/dev/null")
host_dev_null = Path("/dev/null")
host_dev_null_mode = host_dev_null.lstat()
if (
    host_dev_null.resolve(strict=True) != host_dev_null
    or not stat.S_ISCHR(host_dev_null_mode.st_mode)
    or os.major(host_dev_null_mode.st_rdev) != 1
    or os.minor(host_dev_null_mode.st_rdev) != 3
):
    raise SystemExit("host /dev/null is not the kernel null device")
host_dev_null_projection = projected_source(host_dev_null)
crun_empty_projection = None
try:
    crun_empty_mode = crun_empty_directory.lstat()
except FileNotFoundError:
    pass
else:
    if (
        crun_empty_directory.resolve(strict=True) != crun_empty_directory
        or not stat.S_ISDIR(crun_empty_mode.st_mode)
        or stat.S_IMODE(crun_empty_mode.st_mode) != 0o555
        or crun_empty_mode.st_uid != os.getuid()
        or crun_empty_mode.st_gid != os.getgid()
        or any(crun_empty_directory.iterdir())
    ):
        raise SystemExit("crun mask directory is not the closed empty directory")
    crun_empty_projection = projected_source(crun_empty_directory)
for destination in sorted(masked_paths):
    observed = remaining_mounts.get(destination)
    if observed is None:
        if destination in required_masked_paths:
            raise SystemExit(f"required masked mount is absent: {destination!r}")
        continue
    container_dev_null_mask = (
        observed["filesystem"] == dev_mount["filesystem"]
        and observed["major_minor"] == dev_mount["major_minor"]
        and observed["root"] == dev_null_root
        and observed["source"] == dev_mount["source"]
        and observed["access"] == "ro"
    )
    expected_multiplicity = masked_path_counts[destination]
    if len(observed["mount_chain"]) != expected_multiplicity:
        raise SystemExit(f"masked mount multiplicity changed: {destination!r}")
    host_dev_null_mask = projected_mount(observed) == {
        "access": "ro",
        "destination": destination,
        **host_dev_null_projection,
    }
    crun_empty_mask = (
        crun_empty_projection is not None
        and projected_mount(observed)
        == {
            "access": "ro",
            "destination": destination,
            **crun_empty_projection,
        }
    )
    isolated_tmpfs_mask = (
        observed["filesystem"] == "tmpfs"
        and observed["major_minor"] != dev_mount["major_minor"]
        and observed["root"] == "/"
        and observed["source"] == "tmpfs"
        and observed["access"] == "ro"
    )
    if container_dev_null_mask:
        source_control = "oci-masked-container-dev-null"
    elif host_dev_null_mask:
        source_control = "oci-masked-host-dev-null"
    elif crun_empty_mask:
        source_control = "oci-masked-crun-empty-directory"
    elif isolated_tmpfs_mask:
        source_control = "oci-masked-tmpfs"
    else:
        raise SystemExit(f"masked mount source changed: {destination!r}")
    admit_exact(
        destination, observed, source_control, expected_multiplicity
    )

if remaining_mounts:
    raise SystemExit(
        "initialized mount namespace has unadmitted destinations: "
        f"{sorted(remaining_mounts)!r}"
    )

spec_sha256 = hashlib.sha256(spec_bytes).hexdigest()
output_path.write_text(
    json.dumps(
        {
            "container_id": container_id,
            "declared_host_binds": sorted(
                declared_host_binds, key=lambda record: record["destination"]
            ),
            "oci_config_path": str(resolved_oci_config_path),
            "oci_config_sha256": spec_sha256,
            "masked_paths": sorted(masked_path_counts.elements()),
            "namespace_identities": dict(sorted(namespace_identities_before.items())),
            "readonly_paths": sorted(readonly_path_counts.elements()),
            "root_source": str(root_source),
            "shm_source_binding_sha256": hashlib.sha256(
                shm_binding_path.read_bytes()
            ).hexdigest(),
            "runtime_pseudo_filesystems": sorted(
                runtime_pseudo_filesystems,
                key=lambda record: record["destination"],
            ),
            "runtime_state_binds": sorted(
                runtime_state_binds, key=lambda record: record["destination"]
            ),
            "schema": "io.nisavid.codiquary.effective-mount-admission/v5",
        },
        indent=2,
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
provenance = {
    "container_id": container_id,
    "masked_paths": sorted(masked_path_counts.elements()),
    "mounts": sorted(
        provenance_records.values(), key=lambda record: record["destination"]
    ),
    "namespace_identities": dict(sorted(namespace_identities_before.items())),
    "readonly_paths": sorted(readonly_path_counts.elements()),
    "schema": "io.nisavid.codiquary.pre-start-mount-provenance/v3",
}
with provenance_path.open("x", encoding="utf-8") as output:
    output.write(json.dumps(provenance, separators=(",", ":"), sort_keys=True) + "\n")
PY_EFFECTIVE_MOUNTS

  local mount_provenance="$phase_boundary/pre-start-mount-provenance.json"
  local mount_provenance_sha256
  mount_provenance_sha256=$(/usr/bin/sha256sum "$mount_provenance") \
    || return 125
  mount_provenance_sha256=${mount_provenance_sha256%% *}
  [[ "$mount_provenance_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125
  local start_stdin="$phase_boundary/start-stdin-expected.bin"
  /usr/bin/python3 - "$mount_provenance" "$phase_command_stdin" \
    "$start_stdin" <<'PY_START_STDIN' || return 125
from pathlib import Path
import sys

provenance_path = Path(sys.argv[1])
phase_input_path = Path(sys.argv[2])
output_path = Path(sys.argv[3])
provenance = provenance_path.read_bytes()
if not provenance.endswith(b"\n") or b"\n" in provenance[:-1]:
    raise SystemExit("mount provenance must be one newline-terminated record")
with output_path.open("xb") as output:
    output.write(provenance)
    output.write(b"CODIQUARY_RELEASE_V1\n")
    output.write(phase_input_path.read_bytes())
PY_START_STDIN
  chmod 600 "$start_stdin" || return 125
  local start_stdin_sha256
  start_stdin_sha256=$(/usr/bin/sha256sum "$start_stdin") || return 125
  start_stdin_sha256=${start_stdin_sha256%% *}
  [[ "$start_stdin_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125

  local preflight_receipt="$phase_boundary/preflight.txt"
  local preflight_stderr="$phase_boundary/preflight-stderr.txt"
  start_stdin_fifo="$phase_boundary/start-stdin.fifo"
  local start_stdin_observed="$phase_boundary/start-stdin-observed.bin"
  local start_controller_ready="$phase_boundary/start-controller-ready.txt"
  local start_controller_done="$phase_boundary/start-controller-status.txt"
  /usr/bin/mkfifo --mode=600 "$start_stdin_fifo" || return 125
  test -p "$start_stdin_fifo" && test ! -L "$start_stdin_fifo" || return 125
  local start_call_status
  (
    local held_controller_status
    if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
      "$CQ_PHASE-start" \
      --controller-stdin-stream \
      "$start_stdin_fifo" "$start_stdin" "$start_stdin_sha256" \
      "$start_stdin_observed" "$start_controller_ready" \
      start --attach --interactive "$container_id"; then
      held_controller_status=0
    else
      held_controller_status=$?
    fi
    printf '%s\n' "$held_controller_status" > "$start_controller_done"
    exit "$held_controller_status"
  ) > "$preflight_receipt" 2> "$preflight_stderr" &
  start_controller_pid=$!
  exec {start_stream_fd}<>"$start_stdin_fifo" || return 125
  local start_controller_identity="$phase_boundary/start-controller-process.json"
  /usr/bin/python3 - "$start_controller_identity" \
    "$start_controller_pid" <<'PY_START_CONTROLLER_IDENTITY' || return 125
import json
import os
from pathlib import Path
import re
import stat
import sys

output_path = Path(sys.argv[1])
pid_text = sys.argv[2]
if re.fullmatch(r"[1-9][0-9]*", pid_text) is None:
    raise SystemExit("start-controller PID is malformed")
pid = int(pid_text)
uid = os.getuid()
process = Path("/proc") / pid_text
observed = process.lstat()
if not stat.S_ISDIR(observed.st_mode) or process.is_symlink() or observed.st_uid != uid:
    raise SystemExit("start controller is not an own-UID process directory")


def read_starttime() -> str:
    stat_path = process / "stat"
    stat_observed = stat_path.lstat()
    if not stat.S_ISREG(stat_observed.st_mode) or stat_path.is_symlink():
        raise SystemExit("start-controller stat identity is invalid")
    record = stat_path.read_text(encoding="utf-8")
    closing = record.rfind(")")
    fields = record[closing + 2 :].split() if closing >= 0 else []
    if len(fields) < 20 or re.fullmatch(r"[1-9][0-9]*", fields[19]) is None:
        raise SystemExit("start-controller starttime is invalid")
    return fields[19]


starttime = read_starttime()
exe_path = process / "exe"
if not stat.S_ISLNK(exe_path.lstat().st_mode):
    raise SystemExit("start-controller executable identity is invalid")
exe = os.readlink(exe_path)
if exe != "/usr/bin/bash":
    raise SystemExit("start-controller executable is not the reviewed Bash")
if read_starttime() != starttime:
    raise SystemExit("start-controller identity changed during capture")
record = {
    "exe": exe,
    "pid": pid,
    "schema": "io.nisavid.codiquary.start-controller-process/v1",
    "starttime": starttime,
    "uid": uid,
}
with output_path.open("x", encoding="utf-8", newline="\n") as output:
    output.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
os.chmod(output_path, 0o644)
PY_START_CONTROLLER_IDENTITY
  local held_gate_status=0
  local readiness_seen=0
  local readiness_attempt
  local expected_fifo_identity
  expected_fifo_identity=$(/usr/bin/stat -c '%d:%i' "$start_stdin_fifo") \
    || return 125
  for ((readiness_attempt = 0; readiness_attempt < 1200; readiness_attempt++)); do
    if test -f "$start_controller_ready" \
      && test ! -L "$start_controller_ready" \
      && test "$(<"$start_controller_ready")" = "$expected_fifo_identity"; then
      readiness_seen=1
      break
    fi
    if test -f "$start_controller_done"; then
      break
    fi
    /usr/bin/sleep 0.05
  done
  if test "$readiness_seen" -ne 1; then
    held_gate_status=125
    printf '%s\n' \
      'start controller rejected before FIFO readiness' \
      > "$phase_boundary/start-terminal-diagnostic.txt"
    printf '%s\n' \
      'start controller rejected before FIFO readiness' >&2
  elif /usr/bin/tee /dev/null \
    < "$mount_provenance" >&"$start_stream_fd"; then
    :
  else
    held_gate_status=125
  fi

  local gate_seen=0
  local gate_attempt
  if test "$held_gate_status" -eq 0; then
    for ((gate_attempt = 0; gate_attempt < 1200; gate_attempt++)); do
      if /usr/bin/grep -Fqx CODIQUARY_EXECUTOR_PREFLIGHT_COMPLETE \
        "$preflight_receipt"; then
        gate_seen=1
        break
      fi
      if /usr/bin/grep -Fqx CODIQUARY_EXECUTOR_PREFLIGHT_FAILED \
        "$preflight_receipt"; then
        break
      fi
      if test -f "$start_controller_done"; then
        break
      fi
      /usr/bin/sleep 0.05
    done
  fi

  local post_start_shm_binding=
  if test "$gate_seen" -ne 1; then
    held_gate_status=125
  else
    post_start_shm_binding="$phase_boundary/post-start-shm-source-binding.json"
    if /usr/bin/python3 "$shm_binding_observer" \
      post-start-gate "$initialized_inspect" \
      "$phase_boundary/effective-oci-config.json" "$post_start_shm_binding" \
      "$CQ_EXECUTION_STATE" "$container_id" "$pre_start_shm_binding"; then
      :
    else
      held_gate_status=125
    fi
  fi

  if test "$held_gate_status" -ne 0; then
    exec {start_stream_fd}>&-
    start_stream_fd=
    cq_linux_wait_start_controller
    start_controller_pid=
    /usr/bin/rm -f "$start_stdin_fifo"
    start_stdin_fifo=
    return 125
  fi

  local tail_write_status=0
  if printf '%s\n' CODIQUARY_RELEASE_V1 >&"$start_stream_fd"; then
    :
  else
    tail_write_status=125
  fi
  if test "$tail_write_status" -eq 0; then
    if /usr/bin/tee /dev/null < "$phase_command_stdin" >&"$start_stream_fd"; then
      :
    else
      tail_write_status=125
    fi
  fi
  if exec {start_stream_fd}>&-; then
    start_stream_fd=
    :
  else
    tail_write_status=125
  fi
  if wait "$start_controller_pid"; then
    start_call_status=0
  else
    start_call_status=$?
  fi
  start_controller_pid=
  /usr/bin/rm "$start_stdin_fifo" || return 125
  start_stdin_fifo=
  if test "$tail_write_status" -ne 0; then
    return 125
  fi
  local start_controller_status
  local recorded_background_status
  local stream_completion_valid=1
  if start_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-start"); then
    :
  else
    stream_completion_valid=0
  fi
  if recorded_background_status=$(/usr/bin/python3 -c \
    'import pathlib,sys; print(int(pathlib.Path(sys.argv[1]).read_text()))' \
    "$start_controller_done"); then
    :
  else
    stream_completion_valid=0
  fi
  if test "$stream_completion_valid" -eq 1; then
    test "$recorded_background_status" -eq "$start_call_status" \
      || stream_completion_valid=0
    test "$start_call_status" -eq "$start_controller_status" \
      || stream_completion_valid=0
  fi
  if test "$stream_completion_valid" -ne 1; then
    return 125
  fi

  local exit_inspect="$phase_boundary/container-exit-inspect.json"
  local exit_inspect_stderr="$phase_boundary/container-exit-inspect-stderr.txt"
  local exit_inspect_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-exit-inspect" container inspect "$container_id" \
    > "$exit_inspect" 2> "$exit_inspect_stderr"; then
    exit_inspect_call_status=0
  else
    exit_inspect_call_status=$?
  fi
  local exit_inspect_controller_status
  exit_inspect_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-exit-inspect") \
    || return 125
  test "$exit_inspect_call_status" -eq \
    "$exit_inspect_controller_status" || return 125
  test "$exit_inspect_controller_status" -eq 0 || return 125

  /usr/bin/python3 - \
    "$exit_inspect" "$phase_boundary/container-exit-state.json" \
    "$phase_boundary/child-status.txt" "$container_id" "$container_name" \
    "$CQ_EXECUTOR_CONFIG_SHA256" <<'PY_EXIT_STATE' || return 125
import json
from pathlib import Path
import sys

inspection_path = Path(sys.argv[1])
state_output_path = Path(sys.argv[2])
status_output_path = Path(sys.argv[3])
container_id = sys.argv[4]
container_name = sys.argv[5]
config_sha256 = sys.argv[6]
inspection = json.loads(inspection_path.read_text(encoding="utf-8"))
if len(inspection) != 1:
    raise SystemExit("expected one exited-container inspection")
container = inspection[0]
if container["Id"] != container_id:
    raise SystemExit("exited container ID changed")
if container["Name"].removeprefix("/") != container_name:
    raise SystemExit("exited container name changed")
if container["Image"].removeprefix("sha256:") != config_sha256:
    raise SystemExit("exited container image changed")
state = container["State"]
exit_code = state.get("ExitCode")
if type(exit_code) is not int or not 0 <= exit_code <= 255:
    raise SystemExit("container exit code is not an unsigned byte")
if (
    state.get("Status") != "exited"
    or state.get("Running") is not False
    or state.get("Paused") is not False
    or state.get("Restarting") is not False
    or state.get("OOMKilled") is not False
    or state.get("Dead") is not False
    or state.get("Error") != ""
):
    raise SystemExit("container did not reach a clean exited state")
for field in ("StartedAt", "FinishedAt"):
    value = state.get(field)
    if not isinstance(value, str) or not value or value.startswith("0001-"):
        raise SystemExit(f"container state has no valid {field}")
state_output_path.write_text(
    json.dumps(
        {
            "error": state["Error"],
            "exit_code": exit_code,
            "finished_at": state["FinishedAt"],
            "oom_killed": state["OOMKilled"],
            "schema": "io.nisavid.codiquary.container-exit-state/v1",
            "started_at": state["StartedAt"],
            "status": state["Status"],
        },
        indent=2,
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
status_output_path.write_text(f"{exit_code}\n", encoding="ascii")
PY_EXIT_STATE

  local child_status
  child_status=$(/usr/bin/python3 -c \
    'import pathlib,sys; print(int(pathlib.Path(sys.argv[1]).read_text()))' \
    "$phase_boundary/child-status.txt") || return 125

  local wait_stdout="$phase_boundary/container-wait.txt"
  local wait_stderr="$phase_boundary/container-wait-stderr.txt"
  local wait_call_status
  if cq_oci_controller "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" "$CQ_BOUNDARY_EVIDENCE" \
    "$CQ_PHASE-wait" wait --condition=exited "$container_id" \
    > "$wait_stdout" 2> "$wait_stderr"; then
    wait_call_status=0
  else
    wait_call_status=$?
  fi
  local wait_controller_status
  wait_controller_status=$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-wait") || return 125
  test "$wait_call_status" -eq "$wait_controller_status" || return 125
  test "$wait_controller_status" -eq 0 || return 125
  local -a waited_statuses=()
  mapfile -t waited_statuses < "$wait_stdout" || return 125
  test "${#waited_statuses[@]}" -eq 1 || return 125
  [[ "${waited_statuses[0]}" =~ ^(0|[1-9][0-9]{0,2})$ ]] || return 125
  test "$((10#${waited_statuses[0]}))" -le 255 || return 125
  test "${waited_statuses[0]}" -eq "$child_status" || return 125
  test "$start_controller_status" -eq "$child_status" || return 125
  test "$(/usr/bin/head -n 1 "$preflight_receipt")" = \
    CODIQUARY_EXECUTOR_PREFLIGHT_V1 || return 125
  test "$(/usr/bin/tail -n 1 "$preflight_receipt")" = \
    CODIQUARY_EXECUTOR_PREFLIGHT_COMPLETE || return 125
  /usr/bin/python3 - "$preflight_receipt" "$mount_provenance_sha256" \
    "$phase_boundary/post-start-mount-projection.json" \
    <<'PY_POST_START_MOUNTS' || return 125
import json
from pathlib import Path
import sys

preflight_path = Path(sys.argv[1])
expected_sha256 = sys.argv[2]
output_path = Path(sys.argv[3])
projections = []
for line in preflight_path.read_text(encoding="utf-8").splitlines():
    try:
        candidate = json.loads(line)
    except json.JSONDecodeError:
        continue
    if (
        isinstance(candidate, dict)
        and candidate.get("schema")
        == "io.nisavid.codiquary.container-mount-projection/v5"
    ):
        projections.append(candidate)
if len(projections) != 1:
    raise SystemExit("preflight did not emit one post-start mount projection")
projection = projections[0]
if projection.get("mount_provenance_sha256") != expected_sha256:
    raise SystemExit("post-start mount projection used different provenance")
output_path.write_text(
    json.dumps(projection, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
PY_POST_START_MOUNTS

  /usr/bin/python3 - \
    "$initialized_inspect" "$phase_boundary/effective-oci-config.json" \
    "$phase_boundary/effective-oci-config-recheck.json" "$container_id" \
    <<'PY_EFFECTIVE_RECHECK' || return 125
import hashlib
import json
from pathlib import Path
import sys

inspection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
retained_path = Path(sys.argv[2])
output_path = Path(sys.argv[3])
container_id = sys.argv[4]
if len(inspection) != 1 or inspection[0].get("Id") != container_id:
    raise SystemExit("initialized inspection no longer binds the retained container")
oci_config_path = Path(inspection[0]["OCIConfigPath"])
effective_bytes = oci_config_path.read_bytes()
retained_bytes = retained_path.read_bytes()
if effective_bytes != retained_bytes:
    raise SystemExit("effective OCI specification changed across attached start")
output_path.write_text(
    json.dumps(
        {
            "container_id": container_id,
            "oci_config_sha256": hashlib.sha256(retained_bytes).hexdigest(),
            "schema": "io.nisavid.codiquary.effective-oci-spec-recheck/v1",
        },
        indent=2,
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
PY_EFFECTIVE_RECHECK

  cq_linux_remove_owned || return 125

  /usr/bin/python3 - "$phase_state" \
    "$phase_boundary/phase-state-inventory.json" <<'PY_OUTPUT' \
    || return 125
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

root = Path(sys.argv[1])
output = Path(sys.argv[2])
state_names = {"fixtures", "home", "output", "target", "tmp", "work"}
if {path.name for path in root.iterdir()} != state_names:
    raise SystemExit("phase state has an unexpected top-level entry")
entries = []
for state_name in sorted(state_names):
    pending = [root / state_name]
    while pending:
        path = pending.pop()
        relative = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            entry = {"bytes": 0, "mode": f"{stat.S_IMODE(mode):04o}",
                     "path": relative, "sha256": None, "type": "directory"}
            # os.listdir raises when a directory cannot be listed, so an
            # unreadable directory fails the inventory instead of shortening it.
            pending.extend(path / name for name in os.listdir(path))
        elif stat.S_ISREG(mode):
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                while chunk := stream.read(1024 * 1024):
                    digest.update(chunk)
            entry = {"bytes": path.stat().st_size,
                     "mode": f"{stat.S_IMODE(mode):04o}", "path": relative,
                     "sha256": digest.hexdigest(), "type": "file"}
        elif stat.S_ISLNK(mode):
            if state_name in {"fixtures", "output"}:
                raise SystemExit(f"published phase symlink rejected: {relative}")
            target = os.readlink(path)
            target_bytes = os.fsencode(target)
            entry = {
                "bytes": len(target_bytes),
                "mode": f"{stat.S_IMODE(mode):04o}",
                "path": relative,
                "sha256": hashlib.sha256(target_bytes).hexdigest(),
                "target": target,
                "type": "symlink",
            }
        else:
            raise SystemExit(f"phase-state special file rejected: {relative}")
        entries.append(entry)
output.write_text(
    json.dumps({"entries": sorted(entries, key=lambda entry: entry["path"]),
                "schema": "io.nisavid.codiquary.phase-state/v1"},
               indent=2, sort_keys=True) + "\n"
)
PY_OUTPUT

  /usr/bin/sha256sum --check --strict \
    "$phase_boundary/reviewed-inputs.sha256" >/dev/null || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-image-inspect")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-create")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-created-inspect")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-init")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-initialized-inspect")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-start")" \
    -eq "$child_status" || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-exit-inspect")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-wait")" -eq 0 \
    || return 125
  test "$(cq_controller_receipt_status \
    "$CQ_BOUNDARY_EVIDENCE/controller/$CQ_PHASE-remove")" -eq 0 \
    || return 125

  local boundary_relative="phases/$CQ_PHASE"
  local -a boundary_entries=(
    "$boundary_relative/reviewed-inputs.sha256"
    "$boundary_relative/reviewed-inputs-check.txt"
    "$boundary_relative/phase-command-stdin.bin"
    "$boundary_relative/observed-cargo-home-inventory.json"
    "$boundary_relative/image-inspect.json"
    "$boundary_relative/image-inspect-stderr.txt"
    "$boundary_relative/container-id.txt"
    "$boundary_relative/container-create-stderr.txt"
    "$boundary_relative/container-created-inspect.json"
    "$boundary_relative/container-created-inspect-stderr.txt"
    "$boundary_relative/container-ownership.json"
    "$boundary_relative/declared-mounts.json"
    "$boundary_relative/container-init.txt"
    "$boundary_relative/container-init-stderr.txt"
    "$boundary_relative/container-initialized-inspect.json"
    "$boundary_relative/container-initialized-inspect-stderr.txt"
    "$boundary_relative/shm-source-binding-observer.py"
    "$boundary_relative/effective-oci-config.json"
    "$boundary_relative/pre-start-shm-source-binding.json"
    "$boundary_relative/effective-mounts.json"
    "$boundary_relative/pre-start-mount-provenance.json"
    "$boundary_relative/start-stdin-expected.bin"
    "$boundary_relative/start-stdin-observed.bin"
    "$boundary_relative/start-controller-ready.txt"
    "$boundary_relative/start-controller-process.json"
    "$boundary_relative/start-controller-status.txt"
    "$boundary_relative/preflight.txt"
    "$boundary_relative/preflight-stderr.txt"
    "$boundary_relative/post-start-shm-source-binding.json"
    "$boundary_relative/post-start-mount-projection.json"
    "$boundary_relative/container-exit-inspect.json"
    "$boundary_relative/container-exit-inspect-stderr.txt"
    "$boundary_relative/container-exit-state.json"
    "$boundary_relative/child-status.txt"
    "$boundary_relative/container-wait.txt"
    "$boundary_relative/container-wait-stderr.txt"
    "$boundary_relative/effective-oci-config-recheck.json"
    "$boundary_relative/container-remove.txt"
    "$boundary_relative/container-remove-stderr.txt"
    "$boundary_relative/container-cleanup.json"
    "$boundary_relative/phase-state-inventory.json"
    "controller/$CQ_PHASE-image-inspect/receipt.sha256"
    "controller/$CQ_PHASE-create/receipt.sha256"
    "controller/$CQ_PHASE-created-inspect/receipt.sha256"
    "controller/$CQ_PHASE-init/receipt.sha256"
    "controller/$CQ_PHASE-initialized-inspect/receipt.sha256"
    "controller/$CQ_PHASE-start/receipt.sha256"
    "controller/$CQ_PHASE-exit-inspect/receipt.sha256"
    "controller/$CQ_PHASE-wait/receipt.sha256"
    "controller/$CQ_PHASE-remove/receipt.sha256"
  )
  local boundary_tmp boundary_tmp_name boundary_tmp_relative
  boundary_tmp=$(/usr/bin/mktemp \
    "$phase_boundary/.boundary.sha256.XXXXXX") || return 125
  boundary_tmp_name=${boundary_tmp##*/}
  boundary_tmp_relative="$boundary_relative/$boundary_tmp_name"
  if (
    cd "$CQ_BOUNDARY_EVIDENCE" &&
      /usr/bin/sha256sum "${boundary_entries[@]}" > "$boundary_tmp"
  ); then
    :
  else
    return 125
  fi
  cq_validate_sha256_manifest "$CQ_BOUNDARY_EVIDENCE" \
    "$boundary_tmp_relative" "${boundary_entries[@]}" || return 125
  /usr/bin/mv --no-target-directory \
    "$boundary_tmp" "$phase_boundary/boundary.sha256" || return 125
  cq_validate_sha256_manifest "$CQ_BOUNDARY_EVIDENCE" \
    "$boundary_relative/boundary.sha256" "${boundary_entries[@]}" \
    || return 125
  trap - EXIT
  return "$child_status"
)
```

The first container after the offline load is only an admission observation.
Run it after the source/input review and before any Cargo metadata or candidate
command:

```sh
CQ_PHASE=executor-admission
cq_linux_run /usr/bin/true
```

That command must return zero and its receipts must show the reviewed local
config/image ID, matching rootfs diff IDs, exact executor inventory, selected
libclang target, closed Podman configuration before and after every action, a
clean initialized state, the retained effective OCI specification, exactly ten
declared host binds, only allowlisted task-state runtime binds and pseudo
filesystems, the exact initialized namespace types and identities and
security-submount set, matching
post-start device/root/source/filesystem/access provenance, dropped
capabilities, `NoNewPrivs`, empty route tables, and both `ENETUNREACH` results.
A failure releases no fallback command; correct or replace the boundary and
renew review. The block recorded at this revision cannot return zero under
rootless overlay, because its image-root admission cannot pass; that limit and
the repair it waits on are stated before the definition of `cq_linux_run`.

The controller, image inspection, initialized-container inspection, retained
OCI specification, effective-mount admission, preflight, status, and boundary
hashes remain in `CQ_BOUNDARY_EVIDENCE`, which is never mounted. Before start,
the host binds the retained OCI bytes, the initialized container and monitor
process identities, the monitor pidfile, and the exact monitor-owned `tmpfs`
object named as the OCI `/dev/shm` source to the initialized container's
read-only `/dev/shm` object. The observer repeats those bindings while attached
start is held at the preflight gate. A changed, missing, inaccessible,
malformed, stacked, or substituted record closes the staged stream without
releasing the phase command and enters the same checked cleanup path. If the
controller itself has become unusable, the cleanup record requires
reconciliation instead of claiming removal.

The preflight receives the hash-bound pre-start mount projection as the first
record on a controller-observed FIFO stream. The controller publishes the
FIFO's recorded identity only after configuration, hooks, executable bytes,
versions, inputs, and stream validator pass their final pre-reader checks. The
parent holds a read-write endpoint, waits for that readiness record or the
controller's terminal status through at most 1,200 polls 0.05 seconds apart,
and closes and removes the FIFO on every branch; an early controller rejection
therefore cannot strand a blocking writer. The controller opens the FIFO for
reading only after it publishes readiness, and that open blocks while the FIFO
has no writer. On every branch that ends before the release record is written,
the parent therefore closes its endpoint and then gives the FIFO a momentary
writer every 0.05 seconds for as long as its wait on the controller lasts. The
controller's reader can then open; it reaches end of file before any release
record, so the phase command is not released. A FIFO that cannot be opened
read-write is the exception: no writer can be supplied, and that wait is not
bounded. The preflight emits its completion marker and waits for one literal
release record. Only a successful repeated observation allows the host to
write that record; the controller requires the complete observed stream to
equal the precomputed expected bytes. `cq_linux_run` reads its caller's
standard input only when its first argument is `--phase-stdin`. It then
preserves up to 4 MiB of finite caller input after the release record;
terminal input is normalized to an empty phase input. Without that argument it
first replaces its own standard input with `/dev/null`, so that no command in
the function inherits the caller's, and it records an empty phase input. A
phase that declares no input therefore cannot consume a script that the
calling shell is reading from standard input. The provenance check consumes
exactly the first record, and the phase command then receives the preserved
caller bytes or EOF. The preflight writes to the container's stdout only until
its completion marker, then redirects the phase command's stdout and stderr
into that phase's fresh candidate-output mount. The phase command inherits no
descriptor for the host-only receipt directory. The host validates every
controller manifest's exact five
entries and their checksums before reading its status. It accepts child status
only from a retained container whose controller-owned inspection reports
`Status=exited`, an empty operational `Error`, no OOM kill, and the same exit
code returned by attached start and printed by a separately successful wait
action. It also requires the live `OCIConfigPath` bytes to equal the admitted
copy after the child exits. It then removes the stopped container, inventories
all six writable directories, validates the exact boundary-manifest shape and
checksums in a private same-directory temporary file, and atomically renames
that file to `boundary.sha256`. Candidate and fixture output reject symlinks;
the other fresh, non-reused phase directories record regular files,
directories, and symlinks, and reject special files. Candidate bytes can affect
their isolated phase state but cannot replace controller, effective-spec,
preflight, or completion evidence.

The reviewed OCI manifest plus the matching local config/image ID binds the
complete in-container executable search path, compiler support programs, shell
utilities, headers, and libraries. The per-command receipt rechecks the
procedure-selected front ends and exact libclang file at use. `env -i` prevents
host variables, including OpenSSL,
AWS-LC, pkg-config, bindgen, compiler, linker, Rust flag, and credential values,
from entering the container. Only the two explicit vendored-backend controls
are added.

The dependency review must reconcile the final executor inventory with every
reachable build script and proc macro. A newly required executable, library,
SDK, generator, environment input, Cargo-home entry, or writable mount stops
execution and renews that review.

Hosted macOS arm64 is a separate later admission. Linux-generated macOS target
metadata is not a hosted observation. Before hosted fixture-independent replay,
bind Bash 4.1 or newer, Python 3.11 or newer, GNU-compatible preparation and
checksum tools, Rust/Cargo 1.98.1 with rustfmt and Clippy, exact Xcode and SDK
identities, one exact libclang file, a fresh verified Cargo home, and an
OS-enforced offline boundary. Do not reuse `cq_linux_run` or report Linux
executor evidence as macOS qualification.

The coordinator populates the resolution Cargo home in a separate networked
acquisition boundary with exactly two `cargo fetch --locked` commands, one for
each reviewed root. It runs no build command. Construct and review the
registry-only execution home above, then verify its complete inventory and
locked contents again inside the admitted network-denied executor:

```sh
CQ_PHASE=cache-verification
cq_linux_run --phase-stdin /usr/bin/python3 - \
  /cargo \
  /repo/proofs/exact-target-tough/Cargo.lock \
  /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
  /execution-cargo-home-inventory.json \
  /phase/output/locked-cache-verification.json <<'PY'
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import sys
import tarfile
import tomllib

cargo_home = Path(sys.argv[1])
lock_paths = [Path(sys.argv[2]), Path(sys.argv[3])]
inventory_path = Path(sys.argv[4])
output_path = Path(sys.argv[5])

if {path.name for path in cargo_home.iterdir()} != {"registry"}:
    raise SystemExit("execution Cargo home top-level allowlist changed")
inventory_entries = [
    {"bytes": 0, "mode": f"{stat.S_IMODE(cargo_home.lstat().st_mode):04o}",
     "path": ".", "sha256": None, "type": "directory"}
]
registry = cargo_home / "registry"
for path in [registry, *registry.rglob("*")]:
    relative = path.relative_to(cargo_home).as_posix()
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode):
        raise SystemExit(f"symlink in execution Cargo home: {relative}")
    if stat.S_ISDIR(mode):
        entry = {"bytes": 0, "mode": f"{stat.S_IMODE(mode):04o}",
                 "path": relative, "sha256": None, "type": "directory"}
    elif stat.S_ISREG(mode):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        entry = {"bytes": path.stat().st_size,
                 "mode": f"{stat.S_IMODE(mode):04o}", "path": relative,
                 "sha256": digest.hexdigest(), "type": "file"}
    else:
        raise SystemExit(f"special execution Cargo entry: {relative}")
    inventory_entries.append(entry)
reviewed_inventory = json.loads(inventory_path.read_text())
source_id = "index.crates.io-1949cf8c6b5b557f"
crates_io_source = "registry+https://github.com/rust-lang/crates.io-index"
if (
    reviewed_inventory.get("schema")
    != "io.nisavid.codiquary.execution-cargo-home/v2"
    or reviewed_inventory.get("source_id") != source_id
):
    raise SystemExit("reviewed Cargo-home inventory has the wrong schema")

required = {}
lock_digests = {}
for label, lock_path in zip(("proof", "tough-workspace"), lock_paths, strict=True):
    lock_bytes = lock_path.read_bytes()
    lock_digests[label] = hashlib.sha256(lock_bytes).hexdigest()
    lock = tomllib.loads(lock_bytes.decode("utf-8"))
    for package in lock["package"]:
        source = package.get("source")
        checksum = package.get("checksum")
        if source is None:
            continue
        if source != crates_io_source or checksum is None:
            raise SystemExit(
                f"unsupported non-path lock source: {package['name']} {package['version']}"
            )
        key = (package["name"], package["version"])
        previous = required.setdefault(key, checksum)
        if previous != checksum:
            raise SystemExit(f"conflicting locked checksum: {key}")

cache_root = cargo_home / "registry" / "cache" / source_id
source_root = cargo_home / "registry" / "src" / source_id
for label, path in (("cache", cache_root), ("source", source_root)):
    if not path.is_dir() or path.is_symlink():
        raise SystemExit(f"missing regular crates.io {label} directory")
observed_archives = set(cache_root.glob("*.crate"))
verified = []
required_archives = set()
source_archive_bindings = []
required_sources = {f"{name}-{version}" for name, version in required}
observed_sources = {path.name for path in source_root.iterdir() if path.is_dir()}
if observed_sources != required_sources:
    missing = sorted(required_sources - observed_sources)
    extra = sorted(observed_sources - required_sources)
    raise SystemExit(f"registry source set mismatch: missing={missing!r} extra={extra!r}")

def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()

for (name, version), expected in sorted(required.items()):
    package_directory = f"{name}-{version}"
    archive = cache_root / f"{package_directory}.crate"
    if not archive.is_file() or archive.is_symlink():
        raise SystemExit(f"missing regular cached archive: {package_directory}")
    actual = hash_file(archive)
    if actual != expected:
        raise SystemExit(f"locked checksum mismatch: {name} {version}")
    required_archives.add(archive)
    verified.append(
        {
            "name": name,
            "sha256": actual,
            "source": crates_io_source,
            "version": version,
        }
    )

    source_directory = source_root / package_directory
    marker = source_directory / ".cargo-ok"
    marker_mode = marker.lstat().st_mode
    if not stat.S_ISREG(marker_mode) or marker.is_symlink():
        raise SystemExit(f"missing regular Cargo completion marker: {package_directory}")

    actual_directories = {"."}
    actual_files = set()
    for path in source_directory.rglob("*"):
        relative = path.relative_to(source_directory).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            actual_directories.add(relative)
        elif stat.S_ISREG(mode):
            if relative != ".cargo-ok":
                actual_files.add(relative)
        else:
            raise SystemExit(f"non-regular extracted source entry: {relative}")

    records = {}
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            raw_name = member.name[:-1] if member.name.endswith("/") else member.name
            member_path = PurePosixPath(raw_name)
            if (
                not raw_name
                or "\n" in raw_name
                or member_path.is_absolute()
                or member_path.as_posix() != raw_name
                or ".." in member_path.parts
                or member_path.parts[0] != package_directory
            ):
                raise SystemExit(f"unsafe crate member: {member.name!r}")
            relative_parts = member_path.parts[1:]
            relative = "/".join(relative_parts) if relative_parts else "."
            if relative in records:
                raise SystemExit(f"duplicate crate member: {member.name!r}")
            if relative == "." and not member.isdir():
                raise SystemExit(f"crate root is not a directory: {member.name!r}")
            if member.isdir():
                records[relative] = {
                    "bytes": 0,
                    "path": relative,
                    "sha256": None,
                    "type": "directory",
                }
                continue
            if not member.isreg() or relative == ".cargo-ok":
                raise SystemExit(f"non-regular or reserved crate member: {member.name!r}")
            extracted = bundle.extractfile(member)
            if extracted is None:
                raise SystemExit(f"crate member has no bytes: {relative}")
            digest = hashlib.sha256()
            observed_bytes = 0
            while chunk := extracted.read(1024 * 1024):
                digest.update(chunk)
                observed_bytes += len(chunk)
            if observed_bytes != member.size:
                raise SystemExit(f"crate member size changed: {relative}")
            source_file = source_directory.joinpath(*PurePosixPath(relative).parts)
            source_mode = source_file.lstat().st_mode
            if not stat.S_ISREG(source_mode) or source_file.is_symlink():
                raise SystemExit(f"extracted source file is not regular: {relative}")
            source_hash = hash_file(source_file)
            if source_file.stat().st_size != member.size or source_hash != digest.hexdigest():
                raise SystemExit(f"extracted source differs from archive: {relative}")
            records[relative] = {
                "bytes": member.size,
                "path": relative,
                "sha256": source_hash,
                "type": "file",
            }

    expected_directories = {"."}
    expected_files = set()
    for relative, record in records.items():
        if relative == ".":
            continue
        parts = PurePosixPath(relative).parts
        expected_directories.update(
            "/".join(parts[:length]) for length in range(1, len(parts))
        )
        if record["type"] == "directory":
            expected_directories.add(relative)
        else:
            expected_files.add(relative)
    if actual_directories != expected_directories or actual_files != expected_files:
        raise SystemExit(f"extracted source shape differs from archive: {package_directory}")

    public_records = [record for _, record in sorted(records.items())]
    tree_bytes = json.dumps(
        public_records, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    source_archive_bindings.append(
        {
            "archive_sha256": actual,
            "cargo_ok_sha256": hash_file(marker),
            "files": sum(record["type"] == "file" for record in public_records),
            "name": name,
            "source": crates_io_source,
            "source_directory": package_directory,
            "source_tree_sha256": hashlib.sha256(tree_bytes).hexdigest(),
            "version": version,
        }
    )

extras = sorted(str(path.relative_to(cargo_home)) for path in observed_archives - required_archives)
if extras:
    raise SystemExit("unreviewed registry archives in execution cache: " + ", ".join(extras))

observed_inventory = {
    "allowed_root_entries": ["registry"],
    "entries": sorted(inventory_entries, key=lambda entry: entry["path"]),
    "schema": "io.nisavid.codiquary.execution-cargo-home/v2",
    "source_archive_bindings": source_archive_bindings,
    "source_id": source_id,
}
if observed_inventory != reviewed_inventory:
    raise SystemExit("mounted Cargo home differs from reviewed inventory")

output_path.write_text(
    json.dumps(
        {
            "cargo_home_inventory_sha256": hashlib.sha256(
                inventory_path.read_bytes()
            ).hexdigest(),
            "inventory_entries": len(inventory_entries),
            "locks": lock_digests,
            "registry_archives": verified,
            "registry_source_bindings": source_archive_bindings,
        },
        indent=2,
        sort_keys=True,
    )
    + "\n",
    encoding="utf-8",
)
PY
```

Only after that exact cache verification and its executor-boundary receipt
succeed may the coordinator collect the two read-only Cargo metadata
observations from the admitted executor. This command regenerates no lock and
runs no build script, proc macro, library, fixture author, or test:

```sh
CQ_PHASE=executor-cargo-metadata
cq_linux_run /bin/bash -c '
  set -euo pipefail
  /bin/bash /repo/proofs/exact-target-tough/scripts/prepare-sources.sh \
    --dependency-checkpoint /inputs \
    /repo/proofs/exact-target-tough/.work/tough
  cp /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock
  printf "%s  %s\n" \
    20f4129bd3723347ee49a6b6a5126fa113d511ab6d4362dd2a569dc9badf2ba7 \
    /repo/proofs/exact-target-tough/Cargo.lock \
    dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock \
    | sha256sum -c -
  "$CARGO" metadata \
    --manifest-path /repo/proofs/exact-target-tough/Cargo.toml \
    --locked --offline --format-version 1 \
    --filter-platform x86_64-unknown-linux-gnu \
    >/phase/output/admitted-proof-metadata-linux-x86_64.json
  "$CARGO" metadata \
    --manifest-path /repo/proofs/exact-target-tough/.work/tough/Cargo.toml \
    --locked --offline --format-version 1 \
    --filter-platform x86_64-unknown-linux-gnu \
    >/phase/output/admitted-tough-workspace-metadata-linux-x86_64.json
'
```

Freeze and independently review the source/input bundle, complete native
controller receipts, build-denial observation, OCI identity and inventory,
Cargo-home inventory, host-only admission receipts, public preflight, cache
verification, complete phase-state inventories, and these metadata files as one
renewed dependency/execution checkpoint. No candidate command is admitted
until that review is clean. The same reviewed cache then remains read-only for
fixture authoring, red, green, and final Linux replay.

## Operational observation gates

The corrected source admits no operation by itself. Preserve these observations
at each transition; a changed source, input, controller, image, cache, phase
boundary, or evidence dependency invalidates every affected later gate.

1. **Dependency checkpoint:** before resolution or fetching, require a fresh
   clone of the clean reviewed source revision, exact two public source
   archives, fresh task-owned input, Cargo-home, Cargo working, and evidence
   directories outside the checkout, the Cargo home and working directory empty,
   direct Rust/Cargo 1.98.1 binaries, no Cargo configuration or toolchain file
   in or above the Cargo working directory, no `Cargo.toml` above the proof
   except the repository root's, and an empty index. Observe the recorded base
   commit, the hosted run's recorded revision, both runs' recorded tools, both
   generated locks, both hosted-target graphs, exact `-p tough` reachability,
   build scripts, proc macros, licenses, checksums, and the prepared path-source
   digest before any compilation.
2. **Offline OCI construction:** before staging or build, require the reviewed
   executor source/input bundle, acquired-file manifests, seven exact public
   base blobs, deterministic base archive, and its atomic identity. Observe
   valid controller receipts for acquisition base load/inspection, construction
   base load/inspection, build, derived inspection, and save, each bound to the
   closed empty configuration files; exact base manifest, config,
   compressed-layer, diff-ID, platform, and derived OCI identities; all held
   Debian and Rust-component installations; and retained IPv4/IPv6 build-denial
   bytes. No Podman save may intervene before either base load.
3. **Registry-only execution home:** before copying cache state, require both
   reviewed locks and a fresh resolution home populated only by their two
   fetches. Observe the exact crates.io archive set, every lock checksum, source
   reconstruction from those archive members, only regular `.cargo-ok` markers
   from resolution state, no unallowlisted entry, and the complete version-2
   inventory. Review its digest before loading or execution.
4. **OCI load:** before load, require the reviewed OCI archive, identity digest,
   build receipts, and registry-home inventory. Observe a valid load receipt
   bound to the same closed configuration and a local inspection matching the
   reviewed config, platform, and rootfs diff IDs. Loading grants no container
   execution.
5. **Harmless Linux admission:** before `executor-admission`, require fresh
   phase state and the clean source review covering the lifecycle controller.
   Observe exact ten-bind create inspection with only six writable phase
   destinations; successful initialization under the closed configuration; an
   `OCIConfigPath` inside task-owned state; exact effective-spec host binds;
   separately admitted runtime-state binds, pseudo-filesystems, masks, and
   read-only paths; stable initialized container and monitor process identities;
   the exact monitor pidfile and monitor-owned shared-memory source object;
   controller-to-namespace source projections for ordinary binds; a source
   projection for the image root, which the admission recorded at this
   revision cannot produce under rootless overlay and which waits on the
   repair named before the definition of `cq_linux_run`; a linked
   monitor-source/container-target projection for `/dev/shm`;
   and an exact post-start match on destinations, devices, roots, sources,
   filesystems, and access before the phase command is released. Also observe
   direct tool identities, empty
   routes, both `ENETUNREACH` probes, an unchanged effective specification after
   exit, clean exited state, successful wait and removal, the complete
   six-directory state inventory, and an atomically published boundary manifest
   whose entries and checksums validate.
6. **Locked cache verification:** before `cache-verification`, require the clean
   admission boundary. Observe every archive checksum and every archive-member
   path, type, length, and digest against its reconstructed `registry/src`
   counterpart, exact source and archive sets, both lock digests, the reviewed
   inventory digest, fresh phase state, and another valid lifecycle boundary.
7. **Read-only metadata:** before `executor-cargo-metadata`, require clean cache
   verification. Observe both exact offline target-filtered metadata graphs,
   unchanged locks and prepared source, fresh phase state, and a valid lifecycle
   boundary; then obtain the renewed combined provenance/dependency and
   execution review.
8. **Fixture author, red, and green:** before fixture authoring, require that
   renewed review. Before red, require reviewed public fixture integration and
   the one accepted test. Observe public-only fixture output; then Cargo status
   `101`, the exact failed-test line, and one behavioral sentinel from a fresh
   red phase. Before green, require the source correction under review and a
   new phase; observe the named passing test with no red sentinel. Neither phase
   may consume another phase's writable state.
9. **Final replay and hosted macOS:** before final Linux replay, require one
   clean whole-proof review on the complete final revision and every preceding
   Linux boundary. Observe the complete typed replay and evidence checksums on
   that revision. Hosted macOS requires its separate native tool, SDK, libclang,
   cache, offline-boundary, replay, and checksum observations before any
   cross-platform conclusion.

After the final Linux replay, preserve and authenticate every phase snapshot,
controller receipt, boundary manifest, source identity, and final replay result
before retiring the executor store. Point `CQ_EXECUTOR_RETIREMENT_EVIDENCE` at
the retained checksum manifest that covers those bytes; it must live outside
the executor state. Retirement is an exact owned-store operation, not a general
Podman cleanup:

```sh
CQ_EXECUTOR_RETIREMENT_EVIDENCE=${CQ_EXECUTOR_RETIREMENT_EVIDENCE:?set the retained end-of-use checksum manifest}
test -f "$CQ_EXECUTOR_RETIREMENT_EVIDENCE"
test ! -L "$CQ_EXECUTOR_RETIREMENT_EVIDENCE"
CQ_EXECUTOR_RETIREMENT_EVIDENCE_SHA256=$(sha256sum \
  "$CQ_EXECUTOR_RETIREMENT_EVIDENCE" | awk '{print $1}')
cq_retire_podman_state \
  "$CQ_EXECUTION_STATE" "$CQ_STORAGE_OWNER" "$CQ_EXECUTION_STORE" \
  "$CQ_BOUNDARY_EVIDENCE" executor-end-of-use \
  "$CQ_EXECUTOR_RETIREMENT_EVIDENCE" \
  "$CQ_EXECUTOR_RETIREMENT_EVIDENCE_SHA256"
test -f \
  "$CQ_BOUNDARY_EVIDENCE/storage-retirement/executor-end-of-use.json"
test -f "$CQ_EXECUTION_STATE/store-retired.json"
```

A failure of retirement's initial validation of the ready state, the receipt
root, or the shape of the evidence path and digest returns before retirement
writes any record, as the lifecycle section above states. If, after retirement
has published and authenticated its blocker, evidence cannot be retained and
authenticated, reset fails, inventory is incomplete, any owned root or runroot
entry remains, or the engine receipt cannot be authenticated, retirement stops
and leaves a `reconciliation-required` record and its state-local marker in
place.
Keep that state and its evidence for explicit reconciliation. Never remove a
foreign path, an unmarked default store, or retained evidence to force a clean
result.

This correction adds no synthetic child-`125` proof case. The retained-state,
successful-wait, and inspected-error branch is available for source review; a
dedicated runtime observation of child `125` would require separate scope
because the accepted case matrix does not contain it.

## TDD writing gate

After the coordinator returns a clean renewed dependency review, prepare the
single positive fixture and write only
`exact_match_reaches_observation_helper_once`. It must traverse Tough's real
`RepositoryLoader`, authenticate separately signed root, timestamp, snapshot,
and top-level targets metadata, match the closed six-field application intent,
consume and verify the inert target through EOF, create one held allocation,
and call the observation helper once. The counting transport, observation
helper, and proof-only clock are the only substitutions. Do not mock Tough,
Sequoia, OpenSSL, digest verification, or canonicalization.

The fixture author runs through `cq_linux_run` and writes only to the empty
fixture-output mount. This command is exact; no fixture may come from a host
toolchain or another image:

```sh
CQ_PHASE=fixture-author
cq_linux_run /bin/bash -c '
  set -euo pipefail
  /bin/bash /repo/proofs/exact-target-tough/scripts/prepare-sources.sh \
    --through-0002 /inputs /repo/proofs/exact-target-tough/.work/tough
  cp /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock
  "$CARGO" run \
    --manifest-path /repo/proofs/exact-target-tough/Cargo.toml \
    --locked --offline --target x86_64-unknown-linux-gnu \
    --bin author-fixtures -- --output /phase/fixtures
  cd /phase/fixtures
  find . -type f -print | LC_ALL=C sort \
    | while IFS= read -r path; do sha256sum "$path"; done \
    >/phase/output/fixture-author-output.sha256
'
```

The coordinator checks that receipt, integrates only the public outputs from
`$CQ_PHASE_STATE_ROOT/fixture-author/fixtures` into the fixture paths, and
proves that no secret key packet or disposable signing material was serialized.
The first-slice source worker then writes the one accepted red test against
those held public bytes.

For the first Linux slice, bind the reviewed source revision and both unchanged
locks. The red phase prepares its own Tough tree through patch 0002, installs
the reviewed upstream lock, preserves the listing, and runs the test without
sharing writable state with any other phase:

```sh
CQ_REVISION=${CQ_REVISION:?set the reviewed dependency-checkpoint revision}
test "$(git rev-parse HEAD)" = "$CQ_REVISION"
printf '%s  %s\n' \
  "$CQ_PROOF_LOCK_SHA256" "$CQ_PROOF/Cargo.lock" \
  "$CQ_TOUGH_LOCK_SHA256" "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  | /usr/bin/sha256sum -c -

```

The test must emit the unique behavioral sentinel below only after the named
test has started and observed zero helper calls where one is required. Cargo
status `101`, the exact failed-test line, and exactly one sentinel are all
required. A compile, link, executor, or infrastructure failure cannot satisfy
red.

```sh
CQ_PHASE=exact-match-red
red_status=0
if cq_linux_run /bin/bash -c '
  set -euo pipefail
  /bin/bash /repo/proofs/exact-target-tough/scripts/prepare-sources.sh \
    --through-0002 /inputs /repo/proofs/exact-target-tough/.work/tough
  cp /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock
  sha256sum /repo/proofs/exact-target-tough/.work/tough/.codiquary-prepared-tree \
    >/phase/output/red-prepared-tree.sha256
  printf "%s  %s\n" \
    dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock \
    | sha256sum -c -
  if "$CARGO" test \
      --manifest-path /repo/proofs/exact-target-tough/Cargo.toml \
      --locked --offline --target x86_64-unknown-linux-gnu --test exact_target \
      exact_match_reaches_observation_helper_once \
      -- --exact --nocapture \
      2>&1 | /usr/bin/tee /phase/output/exact-match-red.log; then
    test_status=0
  else
    test_status=$?
  fi
  exit "$test_status"
'; then
  red_status=0
else
  red_status=$?
fi
test "$red_status" -eq 101
grep -Fx 'test exact_match_reaches_observation_helper_once ... FAILED' \
  "$CQ_PHASE_STATE_ROOT/exact-match-red/output/exact-match-red.log"
test "$(grep -Fxc \
  'EXACT_TARGET_BEHAVIOR_RED: helper_calls=0 expected=1' \
  "$CQ_PHASE_STATE_ROOT/exact-match-red/output/exact-match-red.log")" -eq 1
```

Add only the behavior portions of patches 0001 and 0002 and the minimum verifier
implementation. The green phase starts with new writable state, prepares
through 0002, reinstalls the unchanged reviewed lock, preserves the new
listing, and then runs green through the same reviewed executor image:

```sh
printf '%s  %s\n' \
  "$CQ_PROOF_LOCK_SHA256" "$CQ_PROOF/Cargo.lock" \
  "$CQ_TOUGH_LOCK_SHA256" "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  | /usr/bin/sha256sum -c -

CQ_PHASE=exact-match-green
cq_linux_run /bin/bash -c '
  set -euo pipefail
  /bin/bash /repo/proofs/exact-target-tough/scripts/prepare-sources.sh \
    --through-0002 /inputs /repo/proofs/exact-target-tough/.work/tough
  cp /repo/proofs/exact-target-tough/locks/tough-workspace.Cargo.lock \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock
  sha256sum /repo/proofs/exact-target-tough/.work/tough/.codiquary-prepared-tree \
    >/phase/output/green-prepared-tree.sha256
  printf "%s  %s\n" \
    dec9e87d755121a7b8bffe1bd41576833d4315e17c4f1225ca35f769a17d9cdc \
    /repo/proofs/exact-target-tough/.work/tough/Cargo.lock \
    | sha256sum -c -
  "$CARGO" test \
    --manifest-path /repo/proofs/exact-target-tough/Cargo.toml \
    --locked --offline --target x86_64-unknown-linux-gnu --test exact_target \
    exact_match_reaches_observation_helper_once \
    -- --exact --nocapture \
    2>&1 | /usr/bin/tee /phase/output/exact-match-green.log
'
grep -Fx 'test exact_match_reaches_observation_helper_once ... ok' \
  "$CQ_PHASE_STATE_ROOT/exact-match-green/output/exact-match-green.log"
test "$(grep -Fc 'EXACT_TARGET_BEHAVIOR_RED:' \
  "$CQ_PHASE_STATE_ROOT/exact-match-green/output/exact-match-green.log")" -eq 0
```

Pipeline failure stops the shell. Add no hostile case in this slice. The
committed fixtures contain only public certificates and signed public bytes;
disposable signing material exists only in the fixture author's process memory
and is never serialized.

## Final replay gate

Do not run this section until the implementation, fixtures, three complete
patches, `prepared-tree.sha256`, both lockfiles, fixture oracle, replay script,
workflow, executor source, executor image, and this procedure have a clean
review on the same revision. The Linux final uses the same reviewed image
digest as fixture authoring, red, and green. Hosted macOS uses the same reviewed
source and locks but waits for its separate native admission.

Before the final replay starts, the coordinator acquires the repository policy
tooling on the host, at the reviewed revision. This is a coordinator-owned
acquisition step, so it may use the network. The requirements file pins every
package by hash and admits only binary wheels. The step stops if `.venv`
already exists, because pip accepts an installed package without checking its
hash; remove an existing `.venv` first.

```sh
CQ_REVISION=${CQ_REVISION:?set the clean reviewed revision}
(
  cd "$CQ_REPO"
  test "$(git rev-parse HEAD)" = "$CQ_REVISION"
  test -z "$(git status --porcelain=v1 --untracked-files=all)"
  test ! -e .venv
  python3 -m venv .venv
  .venv/bin/python -m pip install -r scripts/requirements-policy.txt
  test -z "$(git status --porcelain=v1 --untracked-files=all)"
)
```

The final replay itself uses no network:

```sh
CQ_REVISION=${CQ_REVISION:?set the clean reviewed revision}
test "$(git rev-parse HEAD)" = "$CQ_REVISION"
test -z "$(git status --porcelain=v1 --untracked-files=all)"
printf '%s  %s\n' \
  "$CQ_PROOF_LOCK_SHA256" "$CQ_PROOF/Cargo.lock" \
  "$CQ_TOUGH_LOCK_SHA256" "$CQ_PROOF/locks/tough-workspace.Cargo.lock" \
  | /usr/bin/sha256sum -c -

CQ_PHASE=final-linux-replay
cq_linux_run /bin/bash -c '
  set -euo pipefail
  repo=/repo
  proof=/repo/proofs/exact-target-tough
  target=x86_64-unknown-linux-gnu
  evidence=/phase/output

  test "$(git -C "$repo" rev-parse HEAD)" = "'$CQ_REVISION'"
  test -z "$(git -C "$repo" status --porcelain=v1 --untracked-files=all)"
  (cd /inputs && sha256sum -c "$proof/source-archives.sha256")
  /bin/bash "$proof/scripts/prepare-sources.sh" \
    --all /inputs "$proof/.work/tough"
  (cd "$proof/.work/tough" && sha256sum -c "$proof/prepared-tree.sha256")
  python3 "$proof/scripts/verify-fixtures.py" \
    "$repo/fixtures/conformance/exact-target-v1/manifest.json"

  "$CARGO" metadata --manifest-path "$proof/Cargo.toml" \
    --locked --offline --format-version 1 --filter-platform "$target" \
    >"$evidence/proof-metadata.json"
  "$CARGO" metadata --manifest-path "$proof/.work/tough/Cargo.toml" \
    --locked --offline --format-version 1 --filter-platform "$target" \
    >"$evidence/tough-metadata.json"
  "$CARGO" tree --manifest-path "$proof/Cargo.toml" \
    --locked --offline --target "$target" -e features \
    >"$evidence/proof-features.txt"
  "$CARGO" tree --manifest-path "$proof/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" -e features \
    >"$evidence/tough-package-features.txt"

  "$CARGO" fmt --manifest-path "$proof/Cargo.toml" --all -- --check
  "$CARGO" clippy --manifest-path "$proof/Cargo.toml" \
    --locked --offline --target "$target" --all-targets -- -D warnings
  "$CARGO" test --manifest-path "$proof/Cargo.toml" \
    --locked --offline --target "$target" --all-targets -- --nocapture \
    2>&1 | tee "$evidence/proof-tests.log"
  "$CARGO" test --manifest-path "$proof/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" --lib \
    2>&1 | tee "$evidence/tough-lib-tests.log"
  "$CARGO" test --manifest-path "$proof/.work/tough/Cargo.toml" \
    --locked --offline -p tough --target "$target" \
    --test raw_metadata_verification --test transport \
    --test expiration_enforcement --test interop \
    --test rotated_root --test target_path_safety \
    2>&1 | tee "$evidence/tough-relevant-tests.log"

  "$proof/scripts/replay.sh" \
    --manifest "$repo/fixtures/conformance/exact-target-v1/manifest.json" \
    --platform linux-x86_64 --output "$evidence"
  git -C "$repo" diff --check
  test -z "$(git -C "$repo" status --porcelain=v1 --untracked-files=all)"
  (
    cd "$evidence"
    find . -maxdepth 1 -type f ! -name evidence.sha256 -print \
      | LC_ALL=C sort \
      | while IFS= read -r path; do sha256sum "$path"; done \
      >evidence.sha256
  )
'

(
  cd "$CQ_REPO"
  . .venv/bin/activate
  ./scripts/check-repository.sh
)
test "$(git rev-parse HEAD)" = "$CQ_REVISION"
test -z "$(git status --porcelain=v1 --untracked-files=all)"
```

The repository policy check runs on the host, at the same revision, in the
policy environment that `CONTRIBUTING.md` sets up and that the acquisition step
above installed. It needs PyYAML, which the offline executor does not admit.

`replay.sh` must write `environment.json`, `source-and-locks.json`, and
`cases.jsonl`; `environment.json` must record
`CQ_EXECUTOR_MANIFEST_SHA256`, `CQ_EXECUTOR_CONFIG_SHA256`, and
`CQ_EXECUTOR_IMAGE_ID`, plus the SHA-256 of
`/execution-cargo-home-inventory.json`, the direct Rust toolchain directory,
and the admission hashes for Cargo, rustc, rustdoc, rustfmt, `cargo-fmt`,
`clippy-driver`, and `cargo-clippy`. The fixture manifest's typed
expectations—not exact command text—are the result oracle.
Review the procedure before the Linux run. After the separate hosted-macOS
admission and replay, review both platforms' checksums and typed results before
any dependent replay.
