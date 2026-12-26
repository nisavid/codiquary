#!/usr/bin/env python3
"""Check the replay controller lifecycle with synthetic external adapters.

Some adapters inject failures; the result lists each injection channel.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import stat
import subprocess
import sys


def fail(message: str) -> None:
    raise SystemExit(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_all(source: str, old: str, new: str, label: str) -> tuple[str, int]:
    count = source.count(old)
    if count == 0:
        fail(f"controller adaptation target is absent: {label}")
    return source.replace(old, new), count


def write_executable(path: Path, source: str) -> None:
    path.write_text(source.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    path.chmod(0o700)


def run_owned(command: list[str], work: Path) -> subprocess.CompletedProcess[bytes]:
    process = subprocess.Popen(
        command,
        cwd=work,
        env={
            "LC_ALL": "C",
            "PATH": "/usr/bin:/bin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": str(work),
        },
        start_new_session=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        stdout, stderr = process.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        (work / "timeout.stdout").write_bytes(stdout)
        (work / "timeout.stderr").write_bytes(stderr)
        fail("owned synthetic controller harness timed out and was reaped")
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


if len(sys.argv) != 3:
    fail("usage: check-replay-lifecycle.py GUIDE NEW-WORK-DIRECTORY")

guide_path = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()
if not guide_path.is_file():
    fail(f"guide is not a regular file: {guide_path}")
if work.exists():
    fail(f"work directory must be new: {work}")
work.mkdir(parents=True, mode=0o700)

guide_bytes = guide_path.read_bytes()
if b"\r" in guide_bytes:
    fail("guide must use LF line endings")
guide = guide_bytes.decode("utf-8")
guide_sha256 = hashlib.sha256(guide_bytes).hexdigest()
lifecycle_start = guide.find("cq_linux_run() (")
lifecycle_end = guide.find("\n```", lifecycle_start)
if lifecycle_start < 0 or lifecycle_end < 0:
    fail("lifecycle code block is absent or malformed")
lifecycle = guide[lifecycle_start:lifecycle_end]
fifo_protection = 'exec {start_stream_fd}<>"$start_stdin_fifo"'
identity_capture = '/usr/bin/python3 - "$start_controller_identity"'
identity_fragments = (
    'local start_controller_identity="$phase_boundary/start-controller-process.json"',
    '"schema": "io.nisavid.codiquary.start-controller-process/v1"',
    'if exe != "/usr/bin/bash":',
    'if read_starttime() != starttime:',
    '"$boundary_relative/start-controller-process.json"',
    fifo_protection,
    identity_capture,
)
for fragment in identity_fragments:
    if lifecycle.count(fragment) != 1:
        fail(f"start-controller process identity contract changed: {fragment}")
if lifecycle.find(fifo_protection) > lifecycle.find(identity_capture):
    fail("start-controller identity is captured before FIFO deadlock protection")
start = guide.find("CQ_PODMAN_SHA256=")
end = guide.find("\n```", start)
if start < 0 or end < 0:
    fail("controller code block is absent or malformed")
controller = guide[start:end]
received_controller_sha256 = hashlib.sha256(controller.encode()).hexdigest()
# Exactly two controller forms are admitted. The second differs from the first
# only by its missing PODMAN_NO_PAUSE_PROCESS=1 line, so a guide carrying it
# reaches the behavioral no-pause environment assertion below instead of
# stopping here.
accepted_controllers = {
    "bcead61e91fbfc5ffd447b8d35befe39ce59b2019e62de4841f9ca43d26fe011": (
        "reviewed final controller block"
    ),
    "78918d9afcc2a7f986e49a457f659acb6ad35bbc17447ee378c371dd1df6946e": (
        "reviewed final controller block with its PODMAN_NO_PAUSE_PROCESS=1 "
        "line removed"
    ),
}
if received_controller_sha256 not in accepted_controllers:
    fail("controller bytes differ from the reviewed final or no-pause-removed form")

for forbidden in ("/proc/", "/usr/bin/kill", "systemctl", "system migrate"):
    if forbidden in controller:
        fail(f"controller gained an unapproved actuation boundary: {forbidden}")

mapped_storage_parent = work / "mapped-var-tmp" / "codiquary-exact-target-tough"
mapped_storage_parent.mkdir(parents=True, mode=0o700)
controller, storage_parent_occurrences = replace_all(
    controller,
    "/var/tmp/codiquary-exact-target-tough",
    shlex.quote(str(mapped_storage_parent)),
    "explicit /var/tmp storage parent",
)

calls_path = work / "podman-calls.jsonl"
podman_stub = work / "podman-adapter.py"
tool_stub = work / "tool-adapter.py"
write_executable(
    podman_stub,
    f"""#!/usr/bin/python3
import json
import os
from pathlib import Path
import sys

record = {{"argv": sys.argv[1:], "environment": dict(os.environ)}}
with Path({str(calls_path)!r}).open("a", encoding="utf-8") as output:
    output.write(json.dumps(record, sort_keys=True) + "\\n")
if "mutate-input" in sys.argv:
    target = Path(sys.argv[sys.argv.index("mutate-input") + 1])
    target.write_text("changed\\n", encoding="utf-8")
if "version" in sys.argv:
    print("podman version 6.1.0")
if "version" in sys.argv and any("/argv-write-failure/" in argument for argument in sys.argv):
    argv_receipt = Path(__file__).resolve().parent / "receipts/controller/argv-write-failure-reset/argv.txt"
    argv_receipt.touch()
    argv_receipt.chmod(0o400)
if "version" in sys.argv and any("/version-failure/" in argument for argument in sys.argv):
    raise SystemExit(42)
if "synthetic-failure" in sys.argv:
    raise SystemExit(37)
if "reset" in sys.argv and any("retirement-failure" in argument for argument in sys.argv):
    raise SystemExit(37)
if "reset" in sys.argv and any("inventory-failure" in argument for argument in sys.argv):
    root = Path(sys.argv[sys.argv.index("--root") + 1])
    root.chmod(0o000)
if "reset" in sys.argv and any("conversion-failure" in argument for argument in sys.argv):
    root = Path(sys.argv[sys.argv.index("--root") + 1])
    descriptor = os.open(os.fsencode(root) + b"/\\xff", os.O_WRONLY | os.O_CREAT, 0o600)
    os.close(descriptor)
if "reset" in sys.argv and any("retained-removal" in argument for argument in sys.argv):
    Path({str(work / "receipts/storage-retirement/retained-removal-evidence")!r}).unlink()
if "reset" in sys.argv and any("retained-mutation" in argument for argument in sys.argv):
    retained = Path({str(work / "receipts/storage-retirement/retained-mutation-evidence")!r})
    retained.chmod(0o600)
    retained.write_text("changed\\n", encoding="utf-8")
    retained.chmod(0o400)
""",
)
write_executable(
    tool_stub,
    """#!/usr/bin/python3
import os
from pathlib import Path
import sys

if "id-adapter" in Path(sys.argv[0]).name:
    print(os.environ.get("SYNTHETIC_UID", str(os.getuid())))
else:
    print(Path(sys.argv[0]).name + " synthetic version")
""",
)
python_stub = work / "python-adapter.py"
write_executable(
    python_stub,
    """#!/usr/bin/python3
import os
from pathlib import Path
import subprocess
import sys

source = None
if len(sys.argv) > 1 and sys.argv[1] == "-":
    source = sys.stdin.buffer.read()
if (
    os.environ.get("SYNTHETIC_SUCCESSOR_AUTHENTICATION_FAILURE") == "1"
    and source is not None
    and b"marker_path = Path(sys.argv[2])" in source
    and b"storage successor marker is incomplete" in source
):
    marker = Path(sys.argv[3])
    marker.chmod(0o600)
    marker.write_text("{}\\n", encoding="utf-8")
    marker.chmod(0o400)
completed = subprocess.run(
    ["/usr/bin/python3", *sys.argv[1:]],
    input=source,
    stdout=sys.stdout.buffer,
    stderr=sys.stderr.buffer,
    check=False,
)
if (
    os.environ.get("SYNTHETIC_SUCCESSOR_WRITER_FAILURE") == "1"
    and source is not None
    and b"io.nisavid.codiquary.podman-store-successor/v1" in source
    and b'with marker.open("x"' in source
    and completed.returncode == 0
):
    raise SystemExit(73)
raise SystemExit(completed.returncode)
""",
)

adapters = {
    "podman": podman_stub,
    "crun": work / "crun-adapter.py",
    "conmon": work / "conmon-adapter.py",
    "pasta": work / "pasta-adapter.py",
    "id": work / "id-adapter.py",
    "python3": python_stub,
}
for name in ("crun", "conmon", "pasta", "id"):
    adapters[name].write_bytes(tool_stub.read_bytes())
    adapters[name].chmod(0o700)

adaptations: list[dict[str, object]] = []
mode_failure_target = '    chmod 400 "$successor_marker" || return 1'
if controller.count(mode_failure_target) != 1:
    fail("successor mode-failure adaptation target changed")
controller = controller.replace(
    mode_failure_target,
    '    if test "${SYNTHETIC_SUCCESSOR_MODE_FAILURE:-0}" = 1; then\n'
    "      return 1\n"
    "    fi\n"
    + mode_failure_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": mode_failure_target.strip(),
        "synthetic": "an environment-gated return before successor-marker chmod",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_SUCCESSOR_MODE_FAILURE=1"
        ).hexdigest(),
    }
)
final_validation_target = (
    '    cq_validate_podman_state_record \\\n'
    '      "$state" "$owner" "$store" "$ownership_output" unready || return 1'
)
if controller.count(final_validation_target) != 1:
    fail("final transition-validation adaptation target changed")
controller = controller.replace(
    final_validation_target,
    '    if test "${SYNTHETIC_FINAL_TRANSITION_VALIDATION_FAILURE:-0}" = 1; then\n'
    '      return 1\n'
    '    fi\n'
    + final_validation_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "final cq_validate_podman_state_record before transition publication",
        "synthetic": "an environment-gated failure of only final transition validation",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_FINAL_TRANSITION_VALIDATION_FAILURE=1"
        ).hexdigest(),
    }
)
early_blocker_publication_target = '''else:
    with marker_path.open("xb") as stream:
        stream.write(marker_bytes)
    os.chmod(marker_path, 0o400)
    if os.path.lexists(retired_path):
        os.unlink(marker_path)
        raise SystemExit("Podman store is already retired")
    with record_path.open("xb") as stream:
        stream.write(record_bytes)
    os.chmod(record_path, 0o400)
'''
if controller.count(early_blocker_publication_target) != 1:
    fail("early retirement-blocker publication adaptation target changed")
early_blocker_publication_synthetic = '''else:
    if os.environ.get("SYNTHETIC_MALFORMED_EARLY_BLOCKER_EVIDENCE") == "1":
        record["evidence"] = {"path": evidence}
        record_bytes = (json.dumps(record, indent=2, sort_keys=True) + "\\n").encode()
        marker["record_sha256"] = hashlib.sha256(record_bytes).hexdigest()
        marker_bytes = (json.dumps(marker, indent=2, sort_keys=True) + "\\n").encode()
    if os.environ.get("SYNTHETIC_EARLY_STATE_MARKER_WRITE_FAILURE") == "1":
        with marker_path.open("xb") as stream:
            stream.write(b"")
        raise SystemExit(73)
    with marker_path.open("xb") as stream:
        stream.write(marker_bytes)
    if os.environ.get("SYNTHETIC_EARLY_STATE_MARKER_MODE_FAILURE") == "1":
        raise SystemExit(74)
    os.chmod(marker_path, 0o400)
    if os.path.lexists(retired_path):
        os.unlink(marker_path)
        raise SystemExit("Podman store is already retired")
    if os.environ.get("SYNTHETIC_EARLY_RECONCILIATION_RECORD_WRITE_FAILURE") == "1":
        with record_path.open("xb") as stream:
            stream.write(b"")
        raise SystemExit(75)
    with record_path.open("xb") as stream:
        stream.write(record_bytes)
    if os.environ.get("SYNTHETIC_EARLY_RECONCILIATION_RECORD_MODE_FAILURE") == "1":
        raise SystemExit(76)
    os.chmod(record_path, 0o400)
'''
controller = controller.replace(
    early_blocker_publication_target,
    early_blocker_publication_synthetic,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "marker-first authenticated retirement-blocker publication",
        "synthetic": "four environment-gated write/mode failures and one closed-evidence failure",
        "synthetic_sha256": hashlib.sha256(
            early_blocker_publication_synthetic.encode()
        ).hexdigest(),
    }
)
overlapping_retirement_target = (
    '  [[ "$receipt_root" = /* && "$receipt_name" =~ ^[a-z0-9][a-z0-9-]*$ ]] \\\n'
)
if controller.count(overlapping_retirement_target) != 1:
    fail("overlapping-retirement adaptation target changed")
controller = controller.replace(
    overlapping_retirement_target,
    '  if test "${SYNTHETIC_OVERLAPPING_RETIREMENT:-0}" = 1; then\n'
    '    cq_synthetic_overlapping_retirement || exit 118\n'
    '  fi\n'
    + overlapping_retirement_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "first statement after cq_retire_podman_state's ready check",
        "synthetic": (
            "an environment-gated call of the harness function that acts as an "
            "overlapping retirement call"
        ),
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_OVERLAPPING_RETIREMENT=1"
        ).hexdigest(),
    }
)
retirement_record_writer_target = (
    '  /usr/bin/python3 - "$retirement_record" "$state" "$owner" "$store" \\\n'
)
if controller.count(retirement_record_writer_target) != 1:
    fail("retirement-record writer adaptation target changed")
controller = controller.replace(
    retirement_record_writer_target,
    '  if test "${SYNTHETIC_RETIREMENT_RECORD_WRITE_FAILURE:-0}" = 1; then\n'
    '    : > "$retirement_record"\n'
    '    return 125\n'
    '  fi\n'
    + retirement_record_writer_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "normal retirement-record writer",
        "synthetic": "a partial record followed by an environment-gated write failure",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_RETIREMENT_RECORD_WRITE_FAILURE=1"
        ).hexdigest(),
    }
)
retirement_record_mode_target = '  chmod 400 "$retirement_record" || return 125'
if controller.count(retirement_record_mode_target) != 1:
    fail("retirement-record mode adaptation target changed")
controller = controller.replace(
    retirement_record_mode_target,
    '  if test "${SYNTHETIC_RETIREMENT_RECORD_MODE_FAILURE:-0}" = 1; then\n'
    '    return 125\n'
    '  fi\n'
    + retirement_record_mode_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "normal retirement-record mode publication",
        "synthetic": "an environment-gated failure before mode publication",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_RETIREMENT_RECORD_MODE_FAILURE=1"
        ).hexdigest(),
    }
)
final_marker_writer_target = (
    '  /usr/bin/python3 - "$marker" "$outcome" "$retirement_record" \\\n'
    '    "$retirement_record_sha256" <<\'PY_STORAGE_RETIREMENT_MARKER\'\n'
)
if controller.count(final_marker_writer_target) != 1:
    fail("final retirement-marker writer adaptation target changed")
controller = controller.replace(
    final_marker_writer_target,
    '  if test "${SYNTHETIC_FINAL_RETIREMENT_MARKER_WRITE_FAILURE:-0}" = 1; then\n'
    '    return 125\n'
    '  fi\n'
    + final_marker_writer_target,
    1,
)
final_marker_mode_target = '  chmod 400 "$marker" || return 125'
if controller.count(final_marker_mode_target) != 1:
    fail("final retirement-marker mode adaptation target changed")
controller = controller.replace(
    final_marker_mode_target,
    '  if test "${SYNTHETIC_FINAL_RETIREMENT_MARKER_MODE_FAILURE:-0}" = 1; then\n'
    '    return 125\n'
    '  fi\n'
    + final_marker_mode_target,
    1,
)
adaptations.append(
    {
        "occurrences": 2,
        "production": "final retirement-marker write and mode publication",
        "synthetic": "two environment-gated final-marker failures",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_FINAL_RETIREMENT_MARKER_WRITE_FAILURE=1\n"
            b"SYNTHETIC_FINAL_RETIREMENT_MARKER_MODE_FAILURE=1"
        ).hexdigest(),
    }
)
final_blocker_removal_target = (
    '  /usr/bin/rm -- "$state/store-retirement-reconciliation.json" || return 125'
)
if controller.count(final_blocker_removal_target) != 1:
    fail("final retirement-blocker removal adaptation target changed")
controller = controller.replace(
    final_blocker_removal_target,
    '  if test "${SYNTHETIC_FINAL_BLOCKER_REMOVAL_FAILURE:-0}" = 1; then\n'
    '    return 125\n'
    '  fi\n'
    + final_blocker_removal_target,
    1,
)
adaptations.append(
    {
        "occurrences": 1,
        "production": "final state-local retirement-blocker removal",
        "synthetic": "an environment-gated failure before final blocker removal",
        "synthetic_sha256": hashlib.sha256(
            b"SYNTHETIC_FINAL_BLOCKER_REMOVAL_FAILURE=1"
        ).hexdigest(),
    }
)
for name, production in (
    ("podman", "/usr/bin/podman"),
    ("crun", "/usr/bin/crun"),
    ("conmon", "/usr/bin/conmon"),
    ("pasta", "/usr/bin/pasta"),
    ("id", "/usr/bin/id"),
    ("python3", "/usr/bin/python3"),
):
    replacement = shlex.quote(str(adapters[name]))
    controller, count = replace_all(controller, production, replacement, name)
    adaptations.append(
        {
            "occurrences": count,
            "production": production,
            "synthetic": str(adapters[name]),
            "synthetic_sha256": digest(adapters[name]),
        }
    )

for name, variable in (
    ("podman", "CQ_PODMAN_SHA256"),
    ("crun", "CQ_CRUN_SHA256"),
    ("conmon", "CQ_CONMON_SHA256"),
    ("pasta", "CQ_PASTA_SHA256"),
):
    prefix = f"{variable}="
    line = next((item for item in controller.splitlines() if item.startswith(prefix)), None)
    if line is None:
        fail(f"controller digest binding is absent: {variable}")
    controller = controller.replace(line, prefix + digest(adapters[name]), 1)

for production in (
    "/usr/bin/podman",
    "/usr/bin/crun",
    "/usr/bin/conmon",
    "/usr/bin/pasta",
    "/usr/bin/id",
    "/usr/bin/python3",
    "/usr/bin/fuse-overlayfs",
):
    if production in controller:
        fail(f"external actuation boundary survived adaptation: {production}")

owner = "synthetic-task"
store = "executor"
state = mapped_storage_parent / owner / store
receipts = work / "receipts"
input_path = work / "controller-input.txt"
harness = work / "controller-harness.bash"
harness_source = controller + f"""

set -eu
work={shlex.quote(str(work))}
owner={shlex.quote(owner)}
store={shlex.quote(store)}
state={shlex.quote(str(state))}
receipts={shlex.quote(str(receipts))}
input_path={shlex.quote(str(input_path))}
case_statuses="$work/case-statuses.tsv"
: > "$case_statuses"
cq_expect_status() {{
  test "$#" -ge 3
  expected=$1
  label=$2
  shift 2
  if "$@"; then
    actual=0
  else
    actual=$?
  fi
  printf '%s\t%s\n' "$label" "$actual" >> "$case_statuses"
  test "$actual" -eq "$expected"
}}
cq_assert_reconciliation_stop() {{
  test "$#" -eq 4
  stopped_state=$1
  stopped_owner=$2
  stopped_record=$3
  stopped_label=$4
  successor_state={shlex.quote(str(mapped_storage_parent))}/$stopped_owner/construction
  cq_expect_status 1 "$stopped_label-validation" \
    cq_validate_podman_state "$stopped_state" "$stopped_owner" acquisition
  cq_expect_status 125 "$stopped_label-controller" \
    cq_oci_controller "$stopped_state" "$stopped_owner" acquisition \
      "$receipts" "$stopped_label-blocked-controller" image exists synthetic
  cq_expect_status 1 "$stopped_label-successor" \
    cq_prepare_podman_state "$successor_state" "$stopped_owner" construction \
      "$stopped_record"
  test ! -e "$successor_state"
}}
mkdir -p "$receipts"
chmod 700 "$receipts"

chmod 777 {shlex.quote(str(mapped_storage_parent))}
unsafe_parent_state={shlex.quote(str(mapped_storage_parent / "unsafe-parent" / "acquisition"))}
cq_expect_status 1 unsafe-parent cq_prepare_podman_state \
  "$unsafe_parent_state" unsafe-parent acquisition -
test ! -e "$unsafe_parent_state"
chmod 700 {shlex.quote(str(mapped_storage_parent))}

unsafe_owner_root={shlex.quote(str(mapped_storage_parent / "unsafe-owner"))}
mkdir "$unsafe_owner_root"
chmod 777 "$unsafe_owner_root"
unsafe_owner_state="$unsafe_owner_root/acquisition"
cq_expect_status 1 unsafe-owner cq_prepare_podman_state \
  "$unsafe_owner_state" unsafe-owner acquisition -
test ! -e "$unsafe_owner_state"
rmdir "$unsafe_owner_root"

foreign_parent_state={shlex.quote(str(mapped_storage_parent / "foreign-parent" / "acquisition"))}
if SYNTHETIC_UID={os.getuid() + 1} cq_prepare_podman_state \
    "$foreign_parent_state" foreign-parent acquisition -; then
  foreign_parent_status=0
else
  foreign_parent_status=$?
fi
printf '%s\t%s\n' foreign-parent "$foreign_parent_status" >> "$case_statuses"
test "$foreign_parent_status" -eq 1
test ! -e "$foreign_parent_state"

home_state="$work/home-store/acquisition"
cq_expect_status 1 home-store cq_prepare_podman_state \
  "$home_state" synthetic-task acquisition -
test ! -e "$home_state"
for invalid_store in construction executor arbitrary; do
  invalid_state={shlex.quote(str(mapped_storage_parent))}/synthetic-task/$invalid_store
  cq_expect_status 1 "invalid-$invalid_store" cq_prepare_podman_state \
    "$invalid_state" synthetic-task "$invalid_store" -
  test ! -e "$invalid_state"
done

evidence="$work/retained-evidence.sha256"
printf '%s\n' retained-before-retirement > "$evidence"
evidence_sha256=$(/usr/bin/sha256sum "$evidence")
evidence_sha256=${{evidence_sha256%% *}}

cq_assert_malformed_evidence_preflight() {{
  test "$#" -eq 3
  malformed_destination=$1
  malformed_kind=$2
  malformed_label="malformed-$malformed_destination-$malformed_kind"
  malformed_owner=$malformed_label
  malformed_root={shlex.quote(str(mapped_storage_parent))}/$malformed_owner
  malformed_state="$malformed_root/acquisition"
  cq_prepare_podman_state "$malformed_state" "$malformed_owner" acquisition -
  case "$malformed_destination" in
    root|runroot) malformed_receipts="$malformed_state/$malformed_destination" ;;
    receipts) malformed_receipts="$receipts" ;;
    *) return 1 ;;
  esac
  malformed_evidence="$evidence"
  malformed_sha256=$evidence_sha256
  case "$malformed_kind" in
    relative) malformed_evidence=relative-evidence ;;
    newline) malformed_evidence="$work/malformed-evidence"$'\npath' ;;
    digest) malformed_sha256=ABC123 ;;
    *) return 1 ;;
  esac
  if test -f {shlex.quote(str(calls_path))}; then
    malformed_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    malformed_calls_before=0
  fi
  malformed_stdout="$work/$malformed_label.stdout"
  malformed_stderr="$work/$malformed_label.stderr"
  if cq_retire_podman_state "$malformed_state" "$malformed_owner" acquisition \
      "$malformed_receipts" "$malformed_label" \
      "$malformed_evidence" "$malformed_sha256" \
      >"$malformed_stdout" 2>"$malformed_stderr"; then
    malformed_status=0
  else
    malformed_status=$?
  fi
  printf '%s\t%s\n' "$malformed_label" "$malformed_status" >> "$case_statuses"
  if test -f {shlex.quote(str(calls_path))}; then
    malformed_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    malformed_calls_after=0
  fi
  test "$malformed_status" -eq 125 || exit 104
  test ! -e "$malformed_state/store-retirement-reconciliation.json" || exit 104
  test ! -e "$malformed_receipts/$malformed_label-reconciliation.json" || exit 104
  cq_expect_status 0 "$malformed_label-ready" \
    cq_validate_podman_state "$malformed_state" "$malformed_owner" acquisition
  test "$malformed_calls_after" -eq "$malformed_calls_before" || exit 104
  /usr/bin/python3 - "$work/$malformed_label-snapshot.json" \
    "$malformed_state" "$malformed_status" "$malformed_calls_before" \
    "$malformed_calls_after" "$malformed_stdout" "$malformed_stderr" \
    "$case_statuses" <<'PY_MALFORMED_PREFLIGHT_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, state, status, calls_before, calls_after, stdout, stderr, journal,
) = sys.argv[1:]
state_path = Path(state)
paths = [state_path, *state_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "reconciliation_marker": str(
            state_path / "store-retirement-reconciliation.json"
        ),
    }},
    "completion": {{"ready_state_retained": True}},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_gate": "complete-retirement-evidence-syntax-preflight",
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths if path.exists()
    ),
    "readiness": {{"reconciliation_marker": False}},
}}
Path(output).write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\\n")
PY_MALFORMED_PREFLIGHT_SNAPSHOT
  /usr/bin/chmod -R u+rwX "$malformed_root"
  /usr/bin/rm -rf -- "$malformed_root"
  test ! -e "$malformed_root"
}}

for malformed_destination in root runroot; do
  for malformed_kind in relative newline digest; do
    cq_assert_malformed_evidence_preflight \
      "$malformed_destination" "$malformed_kind" "$case_statuses"
  done
done
cq_assert_malformed_evidence_preflight receipts newline "$case_statuses"

if test "${{CQ_RUN_RETIREMENT_PUBLICATION_MATRIX:-1}}" = 1; then
record_write_owner=retirement-record-write-failure
record_write_state={shlex.quote(str(mapped_storage_parent / "retirement-record-write-failure" / "acquisition"))}
record_write_successor={shlex.quote(str(mapped_storage_parent / "retirement-record-write-failure" / "construction"))}
cq_prepare_podman_state "$record_write_state" "$record_write_owner" acquisition -
if test -f {shlex.quote(str(calls_path))}; then
  record_write_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  record_write_calls_before=0
fi
record_write_stdout="$work/retirement-record-write-failure.stdout"
record_write_stderr="$work/retirement-record-write-failure.stderr"
if SYNTHETIC_RETIREMENT_RECORD_WRITE_FAILURE=1 cq_retire_podman_state \
    "$record_write_state" "$record_write_owner" acquisition \
    "$receipts" retirement-record-write-failure \
    "$evidence" "$evidence_sha256" \
    >"$record_write_stdout" 2>"$record_write_stderr"; then
  record_write_status=0
else
  record_write_status=$?
fi
printf '%s\t%s\n' retirement-record-write-failure \
  "$record_write_status" >> "$case_statuses"
if test -f {shlex.quote(str(calls_path))}; then
  record_write_calls_at_failure=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  record_write_calls_at_failure=0
fi
if CQ_RETIREMENT_IN_PROGRESS_STATE="$record_write_state" \
    CQ_RETIREMENT_IN_PROGRESS_RECORD="$receipts/retirement-record-write-failure-reconciliation.json" \
    cq_oci_controller "$record_write_state" "$record_write_owner" acquisition \
      "$receipts" retirement-record-write-failure-ambient image exists synthetic; then
  ambient_reset_status=0
else
  ambient_reset_status=$?
fi
printf '%s\t%s\n' retirement-public-ambient-reset "$ambient_reset_status" \
  >> "$case_statuses"
test "$ambient_reset_status" -eq 125 || exit 102
cq_expect_status 1 retirement-record-write-failure-validation \
  cq_validate_podman_state "$record_write_state" "$record_write_owner" acquisition
cq_expect_status 125 retirement-record-write-failure-controller \
  cq_oci_controller "$record_write_state" "$record_write_owner" acquisition \
    "$receipts" retirement-record-write-failure-blocked image exists synthetic
cq_expect_status 125 retirement-record-write-failure-retirement \
  cq_retire_podman_state "$record_write_state" "$record_write_owner" acquisition \
    "$receipts" retirement-record-write-failure-repeat \
    "$evidence" "$evidence_sha256"
record_write_partial="$receipts/storage-retirement/retirement-record-write-failure.json"
cq_expect_status 1 retirement-record-write-failure-allocation \
  cq_prepare_podman_state "$record_write_successor" "$record_write_owner" \
    construction "$record_write_partial"
if test -f {shlex.quote(str(calls_path))}; then
  record_write_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  record_write_calls_after=0
fi
test "$record_write_status" -eq 125 || exit 102
test -f "$record_write_state/store-retirement-reconciliation.json" || exit 102
test "$record_write_calls_after" -eq "$record_write_calls_at_failure" || exit 102
test ! -e "$record_write_successor" || exit 102
/usr/bin/python3 - "$work/retirement-record-write-failure-snapshot.json" \
  "$record_write_state" "$record_write_successor" "$record_write_status" \
  "$record_write_calls_before" "$record_write_calls_at_failure" \
  "$record_write_calls_after" "$case_statuses" \
  "$record_write_stdout" "$record_write_stderr" \
  "$receipts/retirement-record-write-failure-reconciliation.json" \
  <<'PY_RETIREMENT_PUBLICATION_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, state, successor, status, calls_before, calls_at_failure,
    calls_after, journal, stdout, stderr, retirement_record,
) = sys.argv[1:]
state_path = Path(state)
paths = [state_path, *state_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "reconciliation_marker": str(
            state_path / "store-retirement-reconciliation.json"
        ),
        "retirement_record": retirement_record,
    }},
    "completion": {{"successor_exists": Path(successor).exists()}},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_at_failure": int(calls_at_failure),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_gate": "normal-retirement-record-write",
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths if path.exists()
    ),
    "readiness": {{
        "reconciliation_marker": (
            state_path / "store-retirement-reconciliation.json"
        ).exists(),
        "retired_marker": (state_path / "store-retired.json").exists(),
    }},
}}
Path(output).write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\\n")
PY_RETIREMENT_PUBLICATION_SNAPSHOT
/usr/bin/chmod -R u+rwX "${{record_write_state%/acquisition}}"
/usr/bin/rm -rf -- "${{record_write_state%/acquisition}}"
test ! -e "${{record_write_state%/acquisition}}"

cq_assert_retirement_publication_failure() {{
  test "$#" -eq 2
  publication_label=$1
  publication_gate=$2
  publication_owner=$publication_label
  publication_root={shlex.quote(str(mapped_storage_parent))}/$publication_owner
  publication_state="$publication_root/acquisition"
  publication_successor="$publication_root/construction"
  cq_prepare_podman_state "$publication_state" "$publication_owner" acquisition -
  case "$publication_label" in
    early-*)
      publication_receipts="$work/publication-receipts/$publication_label"
      mkdir -p "$publication_receipts"
      chmod 700 "$publication_receipts"
      test ! -e "$publication_receipts/storage-retirement" || exit 105
      ;;
    *) publication_receipts="$receipts" ;;
  esac
  if test -f {shlex.quote(str(calls_path))}; then
    publication_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    publication_calls_before=0
  fi
  publication_stdout="$work/$publication_label.stdout"
  publication_stderr="$work/$publication_label.stderr"
  {{
  case "$publication_label" in
    early-state-marker-write-failure)
      SYNTHETIC_EARLY_STATE_MARKER_WRITE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    early-state-marker-mode-failure)
      SYNTHETIC_EARLY_STATE_MARKER_MODE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    early-reconciliation-record-write-failure)
      SYNTHETIC_EARLY_RECONCILIATION_RECORD_WRITE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    early-reconciliation-record-mode-failure)
      SYNTHETIC_EARLY_RECONCILIATION_RECORD_MODE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    early-malformed-blocker-evidence)
      SYNTHETIC_MALFORMED_EARLY_BLOCKER_EVIDENCE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    retirement-record-mode-failure)
      SYNTHETIC_RETIREMENT_RECORD_MODE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    final-retirement-marker-write-failure)
      SYNTHETIC_FINAL_RETIREMENT_MARKER_WRITE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    final-retirement-marker-mode-failure)
      SYNTHETIC_FINAL_RETIREMENT_MARKER_MODE_FAILURE=1 cq_retire_podman_state \
        "$publication_state" "$publication_owner" acquisition "$publication_receipts" \
        "$publication_label" "$evidence" "$evidence_sha256" \
        && publication_status=0 || publication_status=$?
      ;;
    *) return 1 ;;
  esac
  }} >"$publication_stdout" 2>"$publication_stderr"
  printf '%s\t%s\n' "$publication_label" "$publication_status" >> "$case_statuses"
  if test -f {shlex.quote(str(calls_path))}; then
    publication_calls_at_failure=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    publication_calls_at_failure=0
  fi
  cq_expect_status 1 "$publication_label-validation" \
    cq_validate_podman_state "$publication_state" "$publication_owner" acquisition
  cq_expect_status 125 "$publication_label-controller" \
    cq_oci_controller "$publication_state" "$publication_owner" acquisition \
      "$publication_receipts" "$publication_label-blocked" image exists synthetic
  cq_expect_status 125 "$publication_label-retirement" \
    cq_retire_podman_state "$publication_state" "$publication_owner" acquisition \
      "$publication_receipts" "$publication_label-repeat" "$evidence" "$evidence_sha256"
  publication_record="$publication_receipts/storage-retirement/$publication_label.json"
  test -e "$publication_record" \
    || publication_record="$publication_receipts/$publication_label-reconciliation.json"
  cq_expect_status 1 "$publication_label-allocation" \
    cq_prepare_podman_state "$publication_successor" "$publication_owner" \
      construction "$publication_record"
  if test -f {shlex.quote(str(calls_path))}; then
    publication_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    publication_calls_after=0
  fi
  test "$publication_status" -eq 125 || exit 102
  test -e "$publication_state/store-retirement-reconciliation.json" || exit 102
  test "$publication_calls_after" -eq "$publication_calls_at_failure" || exit 102
  test ! -e "$publication_successor" || exit 102
  case "$publication_label" in
    early-*)
      # The blocker could not be established, so retirement must have returned
      # before any podman adapter call, retirement directory, or retained
      # evidence copy.
      test "$publication_calls_at_failure" -eq "$publication_calls_before" \
        || exit 105
      test ! -e "$publication_receipts/storage-retirement/$publication_label-evidence" \
        || exit 105
      test ! -e "$publication_receipts/storage-retirement" || exit 105
      ;;
  esac
  /usr/bin/python3 - "$work/$publication_label-snapshot.json" \
    "$publication_state" "$publication_successor" "$publication_status" \
    "$publication_calls_before" "$publication_calls_at_failure" \
    "$publication_calls_after" "$publication_gate" "$case_statuses" \
    "$publication_stdout" "$publication_stderr" "$publication_record" \
    <<'PY_RETIREMENT_PUBLICATION_CASE_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, state, successor, status, calls_before, calls_at_failure,
    calls_after, gate, journal, stdout, stderr, retirement_record,
) = sys.argv[1:]
state_path = Path(state)
paths = [state_path, *state_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "reconciliation_marker": str(
            state_path / "store-retirement-reconciliation.json"
        ),
        "retirement_record": retirement_record,
    }},
    "completion": {{"successor_exists": Path(successor).exists()}},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_at_failure": int(calls_at_failure),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_gate": gate,
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths if path.exists()
    ),
    "readiness": {{
        "reconciliation_marker": (
            state_path / "store-retirement-reconciliation.json"
        ).exists(),
        "retired_marker": (state_path / "store-retired.json").exists(),
    }},
}}
Path(output).write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\\n")
PY_RETIREMENT_PUBLICATION_CASE_SNAPSHOT
  /usr/bin/chmod -R u+rwX "$publication_root"
  /usr/bin/rm -rf -- "$publication_root"
  test ! -e "$publication_root"
}}

cq_assert_retirement_publication_failure \
  early-state-marker-write-failure early-state-marker-write
cq_assert_retirement_publication_failure \
  early-state-marker-mode-failure early-state-marker-mode
cq_assert_retirement_publication_failure \
  early-reconciliation-record-write-failure early-reconciliation-record-write
cq_assert_retirement_publication_failure \
  early-reconciliation-record-mode-failure early-reconciliation-record-mode
cq_assert_retirement_publication_failure \
  early-malformed-blocker-evidence closed-retirement-blocker-evidence
cq_assert_retirement_publication_failure \
  retirement-record-mode-failure normal-retirement-record-mode
cq_assert_retirement_publication_failure \
  final-retirement-marker-write-failure final-retirement-marker-write
cq_assert_retirement_publication_failure \
  final-retirement-marker-mode-failure final-retirement-marker-mode
fi

# Private reset admission. Each case calls the six-argument reset wrapper, or
# the internal entry that wrapper calls, directly; each must be rejected with
# status 125 and no added podman adapter call. Each exit status names the case,
# so a removal control shows which admission predicate it reached. The count
# below reads the podman adapter's call log only.
cq_count_adapter_calls() {{
  if test -f {shlex.quote(str(calls_path))}; then
    /usr/bin/wc -l < {shlex.quote(str(calls_path))}
  else
    echo 0
  fi
}}
cq_expect_private_admission_rejected() {{
  test "$#" -ge 3
  private_exit=$1
  private_label=$2
  shift 2
  private_calls_before=$(cq_count_adapter_calls)
  if "$@" >"$work/$private_label.stdout" 2>"$work/$private_label.stderr"; then
    private_status=0
  else
    private_status=$?
  fi
  printf '%s\t%s\n' "$private_label" "$private_status" >> "$case_statuses"
  private_calls_after=$(cq_count_adapter_calls)
  test "$private_status" -eq 125 || exit "$private_exit"
  test "$private_calls_after" -eq "$private_calls_before" \
    || exit "$private_exit"
}}
private_parent={shlex.quote(str(mapped_storage_parent))}
cq_prepare_retiring_store() {{
  test "$#" -eq 3
  retiring_owner=$1
  retiring_root=$2
  retiring_reason=$3
  retiring_state="$private_parent/$retiring_owner/acquisition"
  cq_prepare_podman_state "$retiring_state" "$retiring_owner" acquisition -
  cq_record_podman_reconciliation_stop "$retiring_state" "$retiring_owner" \
    acquisition "$retiring_root" "$retiring_owner" "$retiring_reason" \
    "$evidence" "$evidence_sha256" -
  retiring_blocker="$retiring_root/$retiring_owner-reconciliation.json"
  cq_validate_podman_retirement_blocker "$retiring_state" "$retiring_owner" \
    acquisition "$retiring_blocker" "$retiring_reason"
}}
private_admission_root="$work/private-admission-receipts"
mkdir "$private_admission_root"
chmod 700 "$private_admission_root"

# A non-reset action: through the six-argument wrapper, and through the
# retirement-reset admission that the wrapper calls.
cq_prepare_retiring_store private-admission-action \
  "$private_admission_root" retirement-in-progress
cq_expect_private_admission_rejected 111 private-admission-wrapper-action \
  cq_retirement_reset_controller "$retiring_state" private-admission-action \
    acquisition "$receipts" private-admission-wrapper-action-reset \
    "$retiring_blocker" image exists synthetic
cq_expect_private_admission_rejected 112 private-admission-internal-action \
  cq_oci_controller_internal retirement-reset "$retiring_blocker" \
    "$retiring_state" private-admission-action acquisition "$receipts" \
    private-admission-internal-action-reset image exists synthetic

# An authenticated blocker whose path contains a newline.
private_newline_root="$work/private-admission-newline"$'\\n'"receipts"
mkdir "$private_newline_root"
chmod 700 "$private_newline_root"
cq_prepare_retiring_store private-admission-newline \
  "$private_newline_root" retirement-in-progress
cq_expect_private_admission_rejected 113 private-admission-newline-blocker \
  cq_retirement_reset_controller "$retiring_state" private-admission-newline \
    acquisition "$receipts" private-admission-newline-reset "$retiring_blocker"

# An authenticated blocker beside a retired marker, so only the retiring
# state-record guard rejects it.
cq_prepare_retiring_store private-admission-retired \
  "$private_admission_root" retirement-in-progress
: > "$retiring_state/store-retired.json"
cq_expect_private_admission_rejected 114 private-admission-retired-state \
  cq_retirement_reset_controller "$retiring_state" private-admission-retired \
    acquisition "$receipts" private-admission-retired-reset "$retiring_blocker"

# A ready store with a fabricated blocker: another store's authentic record.
fabricated_owner=private-admission-fabricated
fabricated_state="$private_parent/$fabricated_owner/acquisition"
cq_prepare_podman_state "$fabricated_state" "$fabricated_owner" acquisition -
fabricated_blocker="$private_admission_root/$fabricated_owner-reconciliation.json"
/usr/bin/cp -- \
  "$private_admission_root/private-admission-action-reconciliation.json" \
  "$fabricated_blocker"
chmod 400 "$fabricated_blocker"
cq_expect_private_admission_rejected 115 private-admission-fabricated-blocker \
  cq_retirement_reset_controller "$fabricated_state" "$fabricated_owner" \
    acquisition "$receipts" private-admission-fabricated-reset \
    "$fabricated_blocker"

# An authenticated blocker with a reason other than retirement-in-progress.
cq_prepare_retiring_store private-admission-reason \
  "$private_admission_root" receipt-destination-inside-reset-target
cq_expect_private_admission_rejected 116 private-admission-wrong-reason \
  cq_retirement_reset_controller "$retiring_state" private-admission-reason \
    acquisition "$receipts" private-admission-reason-reset "$retiring_blocker"

# The state left by an early publication failure: the marker is complete, but
# the reconciliation record never reached mode 0400.
early_owner=private-admission-early
early_state="$private_parent/$early_owner/acquisition"
cq_prepare_podman_state "$early_state" "$early_owner" acquisition -
if SYNTHETIC_EARLY_RECONCILIATION_RECORD_MODE_FAILURE=1 cq_retire_podman_state \
    "$early_state" "$early_owner" acquisition "$private_admission_root" \
    "$early_owner" "$evidence" "$evidence_sha256" \
    >"$work/private-admission-early-publication-setup.stdout" \
    2>"$work/private-admission-early-publication-setup.stderr"; then
  early_setup_status=0
else
  early_setup_status=$?
fi
printf '%s\t%s\n' private-admission-early-publication-setup \
  "$early_setup_status" >> "$case_statuses"
early_blocker="$private_admission_root/$early_owner-reconciliation.json"
test "$early_setup_status" -eq 125 || exit 117
test -f "$early_state/store-retirement-reconciliation.json" || exit 117
test -f "$early_blocker" || exit 117
cq_expect_private_admission_rejected 117 private-admission-early-publication \
  cq_retirement_reset_controller "$early_state" "$early_owner" \
    acquisition "$receipts" private-admission-early-reset "$early_blocker"

for private_owner in private-admission-action private-admission-newline \
    private-admission-retired private-admission-fabricated \
    private-admission-reason private-admission-early; do
  /usr/bin/chmod -R u+rwX "$private_parent/$private_owner"
  /usr/bin/rm -rf -- "$private_parent/$private_owner"
  test ! -e "$private_parent/$private_owner"
done

# Overlapping retirement calls on one owner and store. The synthetic hook
# after the ready check runs the first call's step, so the second call has
# already passed that check when it meets the first call's work. The second
# call must return 125, leave nothing of its own behind, and reach no podman
# adapter call.
cq_file_sha256() {{
  test "$#" -eq 1
  file_sha256=$(/usr/bin/sha256sum "$1") || return 1
  printf '%s\n' "${{file_sha256%% *}}"
}}
overlap_root="$work/retirement-overlap-receipts"
mkdir "$overlap_root"
chmod 700 "$overlap_root"

# The first call has published and authenticated its blocker. The second call
# must leave that marker and record byte-identical.
overlap_owner=retirement-overlap-blocker
overlap_state="$private_parent/$overlap_owner/acquisition"
overlap_marker="$overlap_state/store-retirement-reconciliation.json"
overlap_record="$overlap_root/$overlap_owner-first-reconciliation.json"
overlap_marker_sha256=
overlap_record_sha256=
cq_prepare_podman_state "$overlap_state" "$overlap_owner" acquisition -
cq_synthetic_overlapping_retirement() {{
  cq_record_podman_reconciliation_stop "$overlap_state" "$overlap_owner" \
    acquisition "$overlap_root" "$overlap_owner-first" retirement-in-progress \
    "$evidence" "$evidence_sha256" - || return 1
  cq_validate_podman_retirement_blocker "$overlap_state" "$overlap_owner" \
    acquisition "$overlap_record" retirement-in-progress || return 1
  overlap_marker_sha256=$(cq_file_sha256 "$overlap_marker") || return 1
  overlap_record_sha256=$(cq_file_sha256 "$overlap_record") || return 1
}}
overlap_calls_before=$(cq_count_adapter_calls)
if SYNTHETIC_OVERLAPPING_RETIREMENT=1 cq_retire_podman_state \
    "$overlap_state" "$overlap_owner" acquisition "$overlap_root" \
    "$overlap_owner-second" "$evidence" "$evidence_sha256" \
    >"$work/$overlap_owner.stdout" 2>"$work/$overlap_owner.stderr"; then
  overlap_status=0
else
  overlap_status=$?
fi
printf '%s\t%s\n' "$overlap_owner" "$overlap_status" >> "$case_statuses"
test "$overlap_status" -eq 125 || exit 119
test -n "$overlap_marker_sha256" || exit 119
test -n "$overlap_record_sha256" || exit 119
test "$(cq_file_sha256 "$overlap_marker")" = "$overlap_marker_sha256" \
  || exit 119
test "$(cq_file_sha256 "$overlap_record")" = "$overlap_record_sha256" \
  || exit 119
test "$(/usr/bin/stat -c '%a' "$overlap_marker")" = 400 || exit 119
test "$(/usr/bin/stat -c '%a' "$overlap_record")" = 400 || exit 119
test ! -e "$overlap_root/$overlap_owner-second-reconciliation.json" || exit 119
test ! -e "$overlap_root/storage-retirement" || exit 119
test "$(cq_count_adapter_calls)" -eq "$overlap_calls_before" || exit 119
cq_expect_status 0 "$overlap_owner-first-authentication" \
  cq_validate_podman_retirement_blocker "$overlap_state" "$overlap_owner" \
    acquisition "$overlap_record" retirement-in-progress

# The first call has completed: its retired marker is in place and its
# state-local blocker is gone. Like private-admission-retired-state, the case
# stands an empty retired marker in for that completed retirement. The second
# call must leave no blocker behind.
late_owner=retirement-overlap-completed
late_state="$private_parent/$late_owner/acquisition"
cq_prepare_podman_state "$late_state" "$late_owner" acquisition -
cq_synthetic_overlapping_retirement() {{
  : > "$late_state/store-retired.json" || return 1
}}
late_calls_before=$(cq_count_adapter_calls)
if SYNTHETIC_OVERLAPPING_RETIREMENT=1 cq_retire_podman_state \
    "$late_state" "$late_owner" acquisition "$overlap_root" \
    "$late_owner" "$evidence" "$evidence_sha256" \
    >"$work/$late_owner.stdout" 2>"$work/$late_owner.stderr"; then
  late_status=0
else
  late_status=$?
fi
printf '%s\t%s\n' "$late_owner" "$late_status" >> "$case_statuses"
test "$late_status" -eq 125 || exit 120
test ! -e "$late_state/store-retirement-reconciliation.json" || exit 120
test -f "$late_state/store-retired.json" || exit 120
test ! -s "$late_state/store-retired.json" || exit 120
test ! -e "$overlap_root/$late_owner-reconciliation.json" || exit 120
test ! -e "$overlap_root/storage-retirement" || exit 120
test "$(cq_count_adapter_calls)" -eq "$late_calls_before" || exit 120

for overlap_cleanup in "$overlap_owner" "$late_owner"; do
  /usr/bin/chmod -R u+rwX "$private_parent/$overlap_cleanup"
  /usr/bin/rm -rf -- "$private_parent/$overlap_cleanup"
  test ! -e "$private_parent/$overlap_cleanup"
done

final_removal_owner=final-blocker-removal-failure
final_removal_root={shlex.quote(str(mapped_storage_parent / "final-blocker-removal-failure"))}
final_removal_state="$final_removal_root/acquisition"
final_removal_successor="$final_removal_root/construction"
cq_prepare_podman_state "$final_removal_state" "$final_removal_owner" acquisition -
if test -f {shlex.quote(str(calls_path))}; then
  final_removal_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  final_removal_calls_before=0
fi
final_removal_stdout="$work/final-blocker-removal-failure.stdout"
final_removal_stderr="$work/final-blocker-removal-failure.stderr"
if SYNTHETIC_FINAL_BLOCKER_REMOVAL_FAILURE=1 cq_retire_podman_state \
    "$final_removal_state" "$final_removal_owner" acquisition \
    "$receipts" final-blocker-removal-failure \
    "$evidence" "$evidence_sha256" \
    >"$final_removal_stdout" 2>"$final_removal_stderr"; then
  final_removal_status=0
else
  final_removal_status=$?
fi
printf '%s\t%s\n' final-blocker-removal-failure \
  "$final_removal_status" >> "$case_statuses"
final_removal_record="$receipts/storage-retirement/final-blocker-removal-failure.json"
cq_expect_status 1 final-blocker-removal-failure-validation \
  cq_storage_retirement_status "$final_removal_record" \
    "$final_removal_owner" "$final_removal_successor"
cq_expect_status 1 final-blocker-removal-failure-ready-validation \
  cq_validate_podman_state "$final_removal_state" \
    "$final_removal_owner" acquisition
cq_expect_status 125 final-blocker-removal-failure-controller \
  cq_oci_controller "$final_removal_state" "$final_removal_owner" acquisition \
    "$receipts" final-blocker-removal-failure-blocked image exists synthetic
cq_expect_status 125 final-blocker-removal-failure-retirement \
  cq_retire_podman_state "$final_removal_state" "$final_removal_owner" acquisition \
    "$receipts" final-blocker-removal-failure-repeat \
    "$evidence" "$evidence_sha256"
cq_expect_status 1 final-blocker-removal-failure-allocation \
  cq_prepare_podman_state "$final_removal_successor" \
    "$final_removal_owner" construction "$final_removal_record"
if test -f {shlex.quote(str(calls_path))}; then
  final_removal_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  final_removal_calls_after=0
fi
test "$final_removal_status" -eq 125 || exit 103
test -f "$final_removal_state/store-retirement-reconciliation.json" || exit 103
test -f "$final_removal_state/store-retired.json" || exit 103
test ! -e "$final_removal_successor" || exit 103
test "$final_removal_calls_after" -eq "$((final_removal_calls_before + 2))" \
  || exit 103
/usr/bin/python3 - "$work/final-blocker-removal-failure-snapshot.json" \
  "$final_removal_state" "$final_removal_successor" \
  "$final_removal_status" "$final_removal_calls_before" \
  "$final_removal_calls_after" "$case_statuses" \
  "$final_removal_stdout" "$final_removal_stderr" \
  "$final_removal_record" <<'PY_FINAL_BLOCKER_REMOVAL_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, state, successor, status, calls_before, calls_after,
    journal, stdout, stderr, retirement_record,
) = sys.argv[1:]
state_path = Path(state)
paths = [state_path, *state_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "reconciliation_marker": str(
            state_path / "store-retirement-reconciliation.json"
        ),
        "retirement_record": retirement_record,
    }},
    "completion": {{"successor_exists": Path(successor).exists()}},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_gate": "completed-retirement-requires-blocker-absence",
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths if path.exists()
    ),
    "readiness": {{
        "reconciliation_marker": (
            state_path / "store-retirement-reconciliation.json"
        ).exists(),
        "retired_marker": (state_path / "store-retired.json").exists(),
    }},
}}
Path(output).write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\\n")
PY_FINAL_BLOCKER_REMOVAL_SNAPSHOT
/usr/bin/chmod -R u+rwX "$final_removal_root"
/usr/bin/rm -rf -- "$final_removal_root"
test ! -e "$final_removal_root"

acquisition_state={shlex.quote(str(mapped_storage_parent / "synthetic-task" / "acquisition"))}
construction_state={shlex.quote(str(mapped_storage_parent / "synthetic-task" / "construction"))}
cq_prepare_podman_state "$acquisition_state" "$owner" acquisition -
cq_retire_podman_state "$acquisition_state" "$owner" acquisition \
  "$receipts" acquisition-transition "$evidence" "$evidence_sha256"
acquisition_retirement="$receipts/storage-retirement/acquisition-transition.json"
cq_expect_status 1 acquisition-is-not-executor-closure \
  cq_storage_retirement_status "$acquisition_retirement" "$owner" -
cq_expect_status 1 skipped-construction cq_prepare_podman_state \
  "$state" "$owner" executor "$acquisition_retirement"
test ! -e "$state"
cq_prepare_podman_state "$construction_state" "$owner" construction \
  "$acquisition_retirement"
test -f "$acquisition_state/store-successor.json"
cq_expect_status 1 reused-acquisition cq_prepare_podman_state \
  "$construction_state" "$owner" construction "$acquisition_retirement"
cq_retire_podman_state "$construction_state" "$owner" construction \
  "$receipts" construction-transition "$evidence" "$evidence_sha256"
construction_retirement="$receipts/storage-retirement/construction-transition.json"
cq_expect_status 1 construction-is-not-executor-closure \
  cq_storage_retirement_status "$construction_retirement" "$owner" -
cq_prepare_podman_state "$state" "$owner" executor \
  "$construction_retirement"
test -f "$construction_state/store-successor.json"

successor_failure_owner=successor-writer-failure
successor_failure_acquisition={shlex.quote(str(mapped_storage_parent / "successor-writer-failure" / "acquisition"))}
successor_failure_construction={shlex.quote(str(mapped_storage_parent / "successor-writer-failure" / "construction"))}
cq_prepare_podman_state "$successor_failure_acquisition" \
  "$successor_failure_owner" acquisition -
cq_retire_podman_state "$successor_failure_acquisition" \
  "$successor_failure_owner" acquisition "$receipts" \
  successor-writer-failure "$evidence" "$evidence_sha256"
successor_failure_retirement="$receipts/storage-retirement/successor-writer-failure.json"
successor_failure_stdout="$work/successor-writer-failure.stdout"
successor_failure_stderr="$work/successor-writer-failure.stderr"
if SYNTHETIC_SUCCESSOR_WRITER_FAILURE=1 cq_prepare_podman_state \
    "$successor_failure_construction" "$successor_failure_owner" construction \
    "$successor_failure_retirement" \
    >"$successor_failure_stdout" 2>"$successor_failure_stderr"; then
  successor_writer_status=0
else
  successor_writer_status=$?
fi
printf '%s\t%s\n' successor-writer "$successor_writer_status" >> "$case_statuses"
test "$successor_writer_status" -eq 1
test -f "$successor_failure_acquisition/store-successor.json"
test "$(/usr/bin/stat -c '%a' \
  "$successor_failure_acquisition/store-successor.json")" != 400

if test -f {shlex.quote(str(calls_path))}; then
  successor_failure_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  successor_failure_calls_before=0
fi
if cq_validate_podman_state "$successor_failure_construction" \
    "$successor_failure_owner" construction; then
  successor_validation_status=0
else
  successor_validation_status=$?
fi
printf '%s\t%s\n' successor-writer-validation \
  "$successor_validation_status" >> "$case_statuses"
if cq_oci_controller "$successor_failure_construction" \
    "$successor_failure_owner" construction "$receipts" \
    successor-writer-blocked image exists synthetic; then
  successor_controller_status=0
else
  successor_controller_status=$?
fi
printf '%s\t%s\n' successor-writer-controller \
  "$successor_controller_status" >> "$case_statuses"
if cq_retire_podman_state "$successor_failure_construction" \
    "$successor_failure_owner" construction "$receipts" \
    successor-writer-retirement "$evidence" "$evidence_sha256"; then
  successor_retirement_status=0
else
  successor_retirement_status=$?
fi
printf '%s\t%s\n' successor-writer-retirement \
  "$successor_retirement_status" >> "$case_statuses"
successor_failure_executor={shlex.quote(str(mapped_storage_parent / "successor-writer-failure" / "executor"))}
successor_failure_construction_retirement="$receipts/storage-retirement/successor-writer-retirement.json"
if cq_prepare_podman_state "$successor_failure_executor" \
    "$successor_failure_owner" executor \
    "$successor_failure_construction_retirement"; then
  successor_allocation_status=0
else
  successor_allocation_status=$?
fi
printf '%s\t%s\n' successor-writer-allocation \
  "$successor_allocation_status" >> "$case_statuses"
if test -f {shlex.quote(str(calls_path))}; then
  successor_failure_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  successor_failure_calls_after=0
fi
/usr/bin/python3 - \
  "$work/successor-writer-failure-snapshot.json" \
  "$case_statuses" "$successor_failure_construction" \
  "$successor_failure_executor" "$successor_failure_calls_before" \
  "$successor_failure_calls_after" "$successor_writer_status" \
  "$successor_failure_stdout" "$successor_failure_stderr" \
  <<'PY_SUCCESSOR_FAILURE_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, journal, construction, executor, calls_before, calls_after,
    status, stdout, stderr,
) = sys.argv[1:]
construction_path = Path(construction)
paths = [construction_path, *construction_path.rglob("*")]
allocated = sum(path.lstat().st_blocks * 512 for path in paths)
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "controller_receipt": str(
            Path(journal).parent
            / "receipts/controller/successor-writer-blocked/receipt.sha256"
        ),
        "retirement_receipt": str(
            Path(journal).parent
            / "receipts/controller/successor-writer-retirement-reset/receipt.sha256"
        ),
    }},
    "completion": {{
        "predecessor_successor_marker_authenticated": False,
        "successor_ownership_published": (
            construction_path / "store-ownership.json"
        ).exists(),
    }},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": allocated,
    "readiness": {{
        "executor_exists": Path(executor).exists(),
        "transition_unready": (
            construction_path / "store-transition-unready.json"
        ).is_file(),
    }},
}}
Path(output).write_text(
    json.dumps(snapshot, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
)
PY_SUCCESSOR_FAILURE_SNAPSHOT
test "$successor_validation_status" -eq 1
test "$successor_controller_status" -eq 125
test ! -e "$receipts/controller/successor-writer-blocked"
test "$successor_retirement_status" -eq 125
test ! -e "$receipts/controller/successor-writer-retirement-reset"
test "$successor_allocation_status" -eq 1
test ! -e "$successor_failure_executor"
test "$successor_failure_calls_after" -eq "$successor_failure_calls_before"
test -f "$successor_failure_construction/store-transition-unready.json"
test ! -e "$successor_failure_construction/store-ownership.json"
/usr/bin/chmod -R u+rwX \
  {shlex.quote(str(mapped_storage_parent / "successor-writer-failure"))}
/usr/bin/rm -rf -- \
  {shlex.quote(str(mapped_storage_parent / "successor-writer-failure"))}
test ! -e \
  {shlex.quote(str(mapped_storage_parent / "successor-writer-failure"))}

cq_assert_late_transition_failure() {{
  test "$#" -eq 2
  failure_label=$1
  failure_variable=$2
  failure_owner="successor-$failure_label-failure"
  failure_root={shlex.quote(str(mapped_storage_parent))}/$failure_owner
  failure_acquisition="$failure_root/acquisition"
  failure_construction="$failure_root/construction"
  failure_executor="$failure_root/executor"
  failure_stdout="$work/successor-$failure_label-failure.stdout"
  failure_stderr="$work/successor-$failure_label-failure.stderr"
  cq_prepare_podman_state "$failure_acquisition" "$failure_owner" acquisition -
  cq_retire_podman_state "$failure_acquisition" "$failure_owner" acquisition \
    "$receipts" "successor-$failure_label-failure" "$evidence" "$evidence_sha256"
  failure_record="$receipts/storage-retirement/successor-$failure_label-failure.json"
  if test -f {shlex.quote(str(calls_path))}; then
    failure_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    failure_calls_before=0
  fi
  if test "$failure_variable" = mode; then
    if SYNTHETIC_SUCCESSOR_MODE_FAILURE=1 cq_prepare_podman_state \
        "$failure_construction" "$failure_owner" construction "$failure_record" \
        >"$failure_stdout" 2>"$failure_stderr"; then
      failure_status=0
    else
      failure_status=$?
    fi
  else
    if SYNTHETIC_SUCCESSOR_AUTHENTICATION_FAILURE=1 cq_prepare_podman_state \
        "$failure_construction" "$failure_owner" construction "$failure_record" \
        >"$failure_stdout" 2>"$failure_stderr"; then
      failure_status=0
    else
      failure_status=$?
    fi
  fi
  printf '%s\t%s\n' "successor-$failure_label" "$failure_status" >> "$case_statuses"
  test "$failure_status" -eq 1
  test -f "$failure_acquisition/store-successor.json"
  if test "$failure_variable" = mode; then
    test "$(/usr/bin/stat -c '%a' "$failure_acquisition/store-successor.json")" != 400
  else
    test "$(/usr/bin/stat -c '%a' "$failure_acquisition/store-successor.json")" = 400
  fi
  cq_expect_status 1 "successor-$failure_label-validation" \
    cq_validate_podman_state "$failure_construction" "$failure_owner" construction
  cq_expect_status 125 "successor-$failure_label-controller" \
    cq_oci_controller "$failure_construction" "$failure_owner" construction \
      "$receipts" "successor-$failure_label-blocked" image exists synthetic
  cq_expect_status 125 "successor-$failure_label-retirement" \
    cq_retire_podman_state "$failure_construction" "$failure_owner" construction \
      "$receipts" "successor-$failure_label-retirement" "$evidence" "$evidence_sha256"
  failure_construction_record="$receipts/storage-retirement/successor-$failure_label-retirement.json"
  cq_expect_status 1 "successor-$failure_label-allocation" \
    cq_prepare_podman_state "$failure_executor" "$failure_owner" executor \
      "$failure_construction_record"
  if test -f {shlex.quote(str(calls_path))}; then
    failure_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
  else
    failure_calls_after=0
  fi
  /usr/bin/python3 - "$work/successor-$failure_label-failure-snapshot.json" \
    "$case_statuses" "$failure_construction" "$failure_executor" \
    "$failure_calls_before" "$failure_calls_after" "$failure_stdout" \
    "$failure_stderr" "$failure_label" "$failure_status" \
    <<'PY_LATE_TRANSITION_FAILURE_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, journal, construction, executor, calls_before, calls_after,
    stdout, stderr, label, status,
) = sys.argv[1:]
construction_path = Path(construction)
paths = [construction_path, *construction_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "controller_receipt": str(
            Path(journal).parent
            / f"receipts/controller/successor-{{label}}-blocked/receipt.sha256"
        ),
        "retirement_receipt": str(
            Path(journal).parent
            / f"receipts/controller/successor-{{label}}-retirement-reset/receipt.sha256"
        ),
    }},
    "completion": {{
        "predecessor_successor_marker_authenticated": False,
        "successor_ownership_published": (
            construction_path / "store-ownership.json"
        ).exists(),
    }},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths
    ),
    "readiness": {{
        "executor_exists": Path(executor).exists(),
        "transition_unready": (
            construction_path / "store-transition-unready.json"
        ).is_file(),
    }},
}}
Path(output).write_text(
    json.dumps(snapshot, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
)
PY_LATE_TRANSITION_FAILURE_SNAPSHOT
  test "$failure_calls_after" -eq "$failure_calls_before"
  test -f "$failure_construction/store-transition-unready.json"
  test ! -e "$failure_construction/store-ownership.json"
  test ! -e "$failure_executor"
  /usr/bin/chmod -R u+rwX "$failure_root"
  /usr/bin/rm -rf -- "$failure_root"
  test ! -e "$failure_root"
}}

cq_assert_late_transition_failure mode mode
cq_assert_late_transition_failure authentication authentication

final_failure_owner=successor-final-validation-failure
final_failure_root={shlex.quote(str(mapped_storage_parent))}/$final_failure_owner
final_failure_acquisition="$final_failure_root/acquisition"
final_failure_construction="$final_failure_root/construction"
final_failure_executor="$final_failure_root/executor"
cq_prepare_podman_state "$final_failure_acquisition" "$final_failure_owner" acquisition -
cq_retire_podman_state "$final_failure_acquisition" "$final_failure_owner" acquisition \
  "$receipts" successor-final-validation-failure "$evidence" "$evidence_sha256"
final_failure_record="$receipts/storage-retirement/successor-final-validation-failure.json"
if test -f {shlex.quote(str(calls_path))}; then
  final_failure_calls_before=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  final_failure_calls_before=0
fi
final_failure_stdout="$work/successor-final-validation-failure.stdout"
final_failure_stderr="$work/successor-final-validation-failure.stderr"
if SYNTHETIC_FINAL_TRANSITION_VALIDATION_FAILURE=1 cq_prepare_podman_state \
    "$final_failure_construction" "$final_failure_owner" construction \
    "$final_failure_record" \
    >"$final_failure_stdout" 2>"$final_failure_stderr"; then
  final_failure_status=0
else
  final_failure_status=$?
fi
printf '%s\t%s\n' successor-final-validation "$final_failure_status" >> "$case_statuses"
if test -f "$final_failure_construction/store-transition-unready.json"; then
  final_failure_unready_before=true
else
  final_failure_unready_before=false
fi
if test -f "$final_failure_construction/store-ownership.json"; then
  final_failure_ownership_before=true
else
  final_failure_ownership_before=false
fi
if cq_validate_podman_state "$final_failure_construction" \
    "$final_failure_owner" construction; then
  final_failure_validation_status=0
else
  final_failure_validation_status=$?
fi
printf '%s\t%s\n' successor-final-validation-validation \
  "$final_failure_validation_status" >> "$case_statuses"
if cq_oci_controller "$final_failure_construction" \
    "$final_failure_owner" construction "$receipts" \
    successor-final-validation-blocked image exists synthetic; then
  final_failure_controller_status=0
else
  final_failure_controller_status=$?
fi
printf '%s\t%s\n' successor-final-validation-controller \
  "$final_failure_controller_status" >> "$case_statuses"
if cq_retire_podman_state "$final_failure_construction" \
    "$final_failure_owner" construction "$receipts" \
    successor-final-validation-retirement "$evidence" "$evidence_sha256"; then
  final_failure_retirement_status=0
else
  final_failure_retirement_status=$?
fi
printf '%s\t%s\n' successor-final-validation-retirement \
  "$final_failure_retirement_status" >> "$case_statuses"
final_failure_construction_record="$receipts/storage-retirement/successor-final-validation-retirement.json"
if cq_prepare_podman_state "$final_failure_executor" "$final_failure_owner" executor \
    "$final_failure_construction_record"; then
  final_failure_allocation_status=0
else
  final_failure_allocation_status=$?
fi
printf '%s\t%s\n' successor-final-validation-allocation \
  "$final_failure_allocation_status" >> "$case_statuses"
if test -f {shlex.quote(str(calls_path))}; then
  final_failure_calls_after=$(/usr/bin/wc -l < {shlex.quote(str(calls_path))})
else
  final_failure_calls_after=0
fi
/usr/bin/python3 - "$work/successor-final-validation-failure-snapshot.json" \
  "$case_statuses" "$final_failure_construction" "$final_failure_executor" \
  "$final_failure_calls_before" "$final_failure_calls_after" \
  "$final_failure_unready_before" "$final_failure_ownership_before" \
  "$final_failure_status" "$final_failure_stdout" "$final_failure_stderr" \
  "$final_failure_record" \
  <<'PY_FINAL_TRANSITION_FAILURE_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, journal, construction, executor, calls_before, calls_after,
    unready_before, ownership_before, status, stdout, stderr, retirement_record,
) = sys.argv[1:]
construction_path = Path(construction)
paths = [construction_path, *construction_path.rglob("*")]
snapshot = {{
    "actual_subprocess": {{
        "status": int(status),
        "stderr": Path(stderr).read_text(encoding="utf-8"),
        "stdout": Path(stdout).read_text(encoding="utf-8"),
    }},
    "boundary": {{
        "reconciliation_marker": str(
            construction_path / "store-transition-unready.json"
        ),
        "retirement_record": retirement_record,
    }},
    "completion": {{
        "successor_ownership_published": ownership_before == "true",
    }},
    "effects": {{
        "adapter_calls_after": int(calls_after),
        "adapter_calls_before": int(calls_before),
    }},
    "intended_gate": "final-transition-validation-before-publication",
    "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
    "pre_cleanup_allocated_bytes": sum(
        path.lstat().st_blocks * 512 for path in paths
    ),
    "readiness": {{
        "executor_exists": Path(executor).exists(),
        "transition_unready": unready_before == "true",
    }},
}}
Path(output).write_text(
    json.dumps(snapshot, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
)
PY_FINAL_TRANSITION_FAILURE_SNAPSHOT
test "$final_failure_status" -eq 1 || exit 101
test "$final_failure_validation_status" -eq 1 || exit 101
test "$final_failure_controller_status" -eq 125 || exit 101
test "$final_failure_retirement_status" -eq 125 || exit 101
test "$final_failure_allocation_status" -eq 1 || exit 101
test "$final_failure_unready_before" = true || exit 101
test "$final_failure_ownership_before" = false || exit 101
test "$final_failure_calls_after" -eq "$final_failure_calls_before" || exit 101
test ! -e "$final_failure_executor" || exit 101
/usr/bin/chmod -R u+rwX "$final_failure_root"
/usr/bin/rm -rf -- "$final_failure_root"
test ! -e "$final_failure_root"

cq_oci_controller "$state" "$owner" "$store" "$receipts" success image exists synthetic

failure_status=0
if cq_oci_controller "$state" "$owner" "$store" "$receipts" action-failure \\
    image exists synthetic-failure; then
  failure_status=0
else
  failure_status=$?
fi
test "$failure_status" -eq 37
printf '%s\t%s\n' action-failure "$failure_status" >> "$case_statuses"

printf '%s\\n' original > "$input_path"
input_sha256=$(/usr/bin/sha256sum "$input_path")
input_sha256=${{input_sha256%% *}}
mutation_status=0
if cq_oci_controller "$state" "$owner" "$store" "$receipts" changed-input \\
    --controller-input "$input_path" "$input_sha256" \\
    debug mutate-input "$input_path"; then
  mutation_status=0
else
  mutation_status=$?
fi
test "$mutation_status" -eq 125
printf '%s\t%s\n' changed-input "$mutation_status" >> "$case_statuses"
test ! -e "$receipts/controller/changed-input/receipt.sha256"

cp -a "$receipts/controller/success" "$receipts/controller/omitted-evidence"
rm "$receipts/controller/omitted-evidence/status.txt"
cq_expect_status 1 omitted-evidence cq_controller_receipt_status \
  "$receipts/controller/omitted-evidence"

chmod 700 "$state/config"
mode_status=0
if cq_oci_controller "$state" "$owner" "$store" "$receipts" changed-mode image exists synthetic; then
  mode_status=0
else
  mode_status=$?
fi
test "$mode_status" -eq 125
printf '%s\t%s\n' changed-mode "$mode_status" >> "$case_statuses"
test ! -e "$receipts/controller/changed-mode"
chmod 500 "$state/config"

foreign_owner=foreign-task
foreign_store=acquisition
foreign_state={shlex.quote(str(mapped_storage_parent / "foreign-task" / "acquisition"))}
cq_prepare_podman_state "$foreign_state" "$foreign_owner" "$foreign_store" -
foreign_status=0
if cq_retire_podman_state "$foreign_state" "$owner" "$foreign_store" \
    "$receipts" foreign-target "$evidence" "$evidence_sha256"; then
  foreign_status=0
else
  foreign_status=$?
fi
test "$foreign_status" -eq 125
printf '%s\t%s\n' foreign-target "$foreign_status" >> "$case_statuses"
test -f "$foreign_state/store-ownership.json"

missing_owner=missing-task
missing_store=acquisition
missing_state={shlex.quote(str(mapped_storage_parent / "missing-task" / "acquisition"))}
cq_prepare_podman_state "$missing_state" "$missing_owner" "$missing_store" -
missing_status=0
if cq_retire_podman_state "$missing_state" "$missing_owner" "$missing_store" \
    "$receipts" missing-evidence "$work/absent-evidence" "$evidence_sha256"; then
  missing_status=0
else
  missing_status=$?
fi
test "$missing_status" -eq 125
printf '%s\t%s\n' missing-evidence "$missing_status" >> "$case_statuses"
test -f "$missing_state/store-ownership.json"
test -f "$missing_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/missing-evidence-reconciliation.json"
cq_assert_reconciliation_stop "$missing_state" "$missing_owner" \
  "$receipts/storage-retirement/missing-evidence-reconciliation.json" \
  missing-evidence

changed_owner=changed-evidence
changed_state={shlex.quote(str(mapped_storage_parent / "changed-evidence" / "acquisition"))}
cq_prepare_podman_state "$changed_state" "$changed_owner" acquisition -
changed_evidence="$work/changed-evidence"
printf '%s\n' original > "$changed_evidence"
changed_sha256=$(/usr/bin/sha256sum "$changed_evidence")
changed_sha256=${{changed_sha256%% *}}
printf '%s\n' changed > "$changed_evidence"
if cq_retire_podman_state "$changed_state" "$changed_owner" acquisition \
    "$receipts" changed-evidence "$changed_evidence" "$changed_sha256"; then
  changed_status=0
else
  changed_status=$?
fi
printf '%s\t%s\n' changed-evidence "$changed_status" >> "$case_statuses"
test "$changed_status" -eq 125
test -f "$changed_state/store-retirement-reconciliation.json"
cq_assert_reconciliation_stop "$changed_state" "$changed_owner" \
  "$receipts/storage-retirement/changed-evidence-reconciliation.json" \
  changed-evidence

inside_owner=inside-evidence
inside_state={shlex.quote(str(mapped_storage_parent / "inside-evidence" / "acquisition"))}
cq_prepare_podman_state "$inside_state" "$inside_owner" acquisition -
inside_evidence="$inside_state/root/retained-evidence"
printf '%s\n' inside > "$inside_evidence"
inside_sha256=$(/usr/bin/sha256sum "$inside_evidence")
inside_sha256=${{inside_sha256%% *}}
if cq_retire_podman_state "$inside_state" "$inside_owner" acquisition \
    "$receipts" inside-evidence "$inside_evidence" "$inside_sha256"; then
  inside_status=0
else
  inside_status=$?
fi
printf '%s\t%s\n' inside-evidence "$inside_status" >> "$case_statuses"
test "$inside_status" -eq 125
test -f "$inside_state/store-retirement-reconciliation.json"
cq_assert_reconciliation_stop "$inside_state" "$inside_owner" \
  "$receipts/storage-retirement/inside-evidence-reconciliation.json" \
  inside-evidence

retention_owner=retention-failure
retention_state={shlex.quote(str(mapped_storage_parent / "retention-failure" / "acquisition"))}
cq_prepare_podman_state "$retention_state" "$retention_owner" acquisition -
mkdir "$receipts/storage-retirement/retention-failure-evidence"
if cq_retire_podman_state "$retention_state" "$retention_owner" acquisition \
    "$receipts" retention-failure "$evidence" "$evidence_sha256"; then
  retention_status=0
else
  retention_status=$?
fi
printf '%s\t%s\n' retention-failure "$retention_status" >> "$case_statuses"
test "$retention_status" -eq 125
test -f "$retention_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/retention-failure-reconciliation.json"
cq_assert_reconciliation_stop "$retention_state" "$retention_owner" \
  "$receipts/storage-retirement/retention-failure-reconciliation.json" \
  retention-failure

read_owner=evidence-read-failure
read_state={shlex.quote(str(mapped_storage_parent / "evidence-read-failure" / "acquisition"))}
cq_prepare_podman_state "$read_state" "$read_owner" acquisition -
read_evidence="$work/unreadable-evidence"
printf '%s\n' unreadable > "$read_evidence"
read_sha256=$(/usr/bin/sha256sum "$read_evidence")
read_sha256=${{read_sha256%% *}}
chmod 000 "$read_evidence"
if cq_retire_podman_state "$read_state" "$read_owner" acquisition \
    "$receipts" evidence-read-failure "$read_evidence" "$read_sha256"; then
  read_status=0
else
  read_status=$?
fi
printf '%s\t%s\n' evidence-read-failure "$read_status" >> "$case_statuses"
test "$read_status" -eq 125
test -f "$read_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/evidence-read-failure-reconciliation.json"
cq_assert_reconciliation_stop "$read_state" "$read_owner" \
  "$receipts/storage-retirement/evidence-read-failure-reconciliation.json" \
  evidence-read-failure
chmod 600 "$read_evidence"

for unsafe_destination in root runroot; do
  unsafe_receipt_owner="unsafe-receipt-$unsafe_destination"
  unsafe_receipt_state={shlex.quote(str(mapped_storage_parent))}/$unsafe_receipt_owner/acquisition
  cq_prepare_podman_state "$unsafe_receipt_state" \
    "$unsafe_receipt_owner" acquisition -
  unsafe_receipt_root="$unsafe_receipt_state/$unsafe_destination"
  if cq_retire_podman_state "$unsafe_receipt_state" \
      "$unsafe_receipt_owner" acquisition "$unsafe_receipt_root" \
      "unsafe-$unsafe_destination" "$evidence" "$evidence_sha256"; then
    unsafe_receipt_status=0
  else
    unsafe_receipt_status=$?
  fi
  printf '%s\t%s\n' "unsafe-receipt-$unsafe_destination" \
    "$unsafe_receipt_status" >> "$case_statuses"
  test "$unsafe_receipt_status" -eq 125
  test ! -e "$unsafe_receipt_root/storage-retirement"
  unsafe_receipt_record="$unsafe_receipt_state/unsafe-$unsafe_destination-reconciliation.json"
  test -f "$unsafe_receipt_record" || exit 97
  test -f "$unsafe_receipt_state/store-retirement-reconciliation.json" || exit 97
  cq_expect_status 0 "unsafe-receipt-$unsafe_destination-blocker-authentication" \
    cq_validate_podman_retirement_blocker "$unsafe_receipt_state" \
      "$unsafe_receipt_owner" acquisition "$unsafe_receipt_record" \
      receipt-destination-inside-reset-target
  cq_assert_reconciliation_stop "$unsafe_receipt_state" \
    "$unsafe_receipt_owner" "$unsafe_receipt_record" \
    "unsafe-receipt-$unsafe_destination"
done

unsafe_child_owner=unsafe-retirement-child
unsafe_child_state={shlex.quote(str(mapped_storage_parent / "unsafe-retirement-child" / "acquisition"))}
unsafe_child_receipts="$work/unsafe-retirement-child-receipts"
mkdir "$unsafe_child_receipts"
chmod 700 "$unsafe_child_receipts"
ln -s "$work" "$unsafe_child_receipts/storage-retirement"
cq_prepare_podman_state "$unsafe_child_state" "$unsafe_child_owner" acquisition -
if cq_retire_podman_state "$unsafe_child_state" "$unsafe_child_owner" acquisition \
    "$unsafe_child_receipts" unsafe-retirement-child \
    "$evidence" "$evidence_sha256"; then
  unsafe_child_status=0
else
  unsafe_child_status=$?
fi
printf '%s\t%s\n' unsafe-retirement-child "$unsafe_child_status" >> "$case_statuses"
test "$unsafe_child_status" -eq 125
test -L "$unsafe_child_receipts/storage-retirement"
test ! -e "$work/unsafe-retirement-child-reconciliation.json"
unsafe_child_record="$unsafe_child_receipts/unsafe-retirement-child-reconciliation.json"
test -f "$unsafe_child_record" || exit 97
test -f "$unsafe_child_state/store-retirement-reconciliation.json" || exit 97
cq_assert_reconciliation_stop "$unsafe_child_state" "$unsafe_child_owner" \
  "$unsafe_child_record" unsafe-retirement-child

preflight_owner=controller-preflight
preflight_state={shlex.quote(str(mapped_storage_parent / "controller-preflight" / "acquisition"))}
cq_prepare_podman_state "$preflight_state" "$preflight_owner" acquisition -
chmod 700 "$preflight_state/hooks"
printf '%s\n' unexpected > "$preflight_state/hooks/unexpected"
chmod 500 "$preflight_state/hooks"
if cq_retire_podman_state "$preflight_state" "$preflight_owner" acquisition \
    "$receipts" controller-preflight "$evidence" "$evidence_sha256"; then
  preflight_status=0
else
  preflight_status=$?
fi
printf '%s\t%s\n' controller-preflight "$preflight_status" >> "$case_statuses"
test "$preflight_status" -eq 125
test -f "$preflight_state/store-retirement-reconciliation.json"
test ! -e "$receipts/controller/controller-preflight-reset"
cq_assert_reconciliation_stop "$preflight_state" "$preflight_owner" \
  "$receipts/storage-retirement/controller-preflight.json" \
  controller-preflight

version_owner=version-failure
version_state={shlex.quote(str(mapped_storage_parent / "version-failure" / "acquisition"))}
cq_prepare_podman_state "$version_state" "$version_owner" acquisition -
if cq_retire_podman_state "$version_state" "$version_owner" acquisition \
    "$receipts" version-failure "$evidence" "$evidence_sha256"; then
  version_status=0
else
  version_status=$?
fi
printf '%s\t%s\n' version-failure "$version_status" >> "$case_statuses"
test "$version_status" -eq 125
test -f "$version_state/store-retirement-reconciliation.json"
test -f "$receipts/controller/version-failure-reset/versions.txt"
test ! -e "$receipts/controller/version-failure-reset/argv.txt"
cq_assert_reconciliation_stop "$version_state" "$version_owner" \
  "$receipts/storage-retirement/version-failure.json" version-failure

argv_write_owner=argv-write-failure
argv_write_state={shlex.quote(str(mapped_storage_parent / "argv-write-failure" / "acquisition"))}
cq_prepare_podman_state "$argv_write_state" "$argv_write_owner" acquisition -
if cq_retire_podman_state "$argv_write_state" "$argv_write_owner" acquisition \
    "$receipts" argv-write-failure "$evidence" "$evidence_sha256"; then
  argv_write_status=0
else
  argv_write_status=$?
fi
printf '%s\t%s\n' argv-write-failure "$argv_write_status" >> "$case_statuses"
test "$argv_write_status" -eq 125
test -f "$receipts/controller/argv-write-failure-reset/argv.txt"
test ! -e "$receipts/controller/argv-write-failure-reset/status.txt"
test -f "$argv_write_state/store-retirement-reconciliation.json"
cq_assert_reconciliation_stop "$argv_write_state" "$argv_write_owner" \
  "$receipts/storage-retirement/argv-write-failure.json" argv-write-failure
/usr/bin/python3 - "$receipts/storage-retirement/argv-write-failure.json" <<'PY_G1_ARGV'
import json
from pathlib import Path
import sys

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if (
    record["controller_stage"] != "action-preflight"
    or record["controller_status"] != 125
    or record["engine_attempted"] is not False
    or record["engine_receipt"] is not None
    or record["engine_status"] is not None
    or record["reset_attempted"] is not False
):
    raise SystemExit(96)
PY_G1_ARGV

nonreset_owner=preexisting-nonreset-receipt
nonreset_state={shlex.quote(str(mapped_storage_parent / "preexisting-nonreset-receipt" / "acquisition"))}
cq_prepare_podman_state "$nonreset_state" "$nonreset_owner" acquisition -
cq_oci_controller "$nonreset_state" "$nonreset_owner" acquisition \
  "$receipts" preexisting-nonreset-receipt-reset image exists synthetic
cq_expect_status 0 preexisting-nonreset-receipt-complete \
  cq_controller_receipt_status \
  "$receipts/controller/preexisting-nonreset-receipt-reset"
if cq_retire_podman_state "$nonreset_state" "$nonreset_owner" acquisition \
    "$receipts" preexisting-nonreset-receipt "$evidence" "$evidence_sha256"; then
  nonreset_receipt_status=0
else
  nonreset_receipt_status=$?
fi
printf '%s\t%s\n' preexisting-nonreset-receipt \
  "$nonreset_receipt_status" >> "$case_statuses"
test "$nonreset_receipt_status" -eq 125
test -f "$nonreset_state/store-retirement-reconciliation.json"
cq_assert_reconciliation_stop "$nonreset_state" "$nonreset_owner" \
  "$receipts/storage-retirement/preexisting-nonreset-receipt.json" \
  preexisting-nonreset-receipt
/usr/bin/python3 - \
  "$receipts/storage-retirement/preexisting-nonreset-receipt.json" \
  <<'PY_G1_NONRESET'
import json
from pathlib import Path
import sys

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if (
    record["controller_stage"] != "preflight"
    or record["controller_status"] != 125
    or record["engine_attempted"] is not False
    or record["engine_receipt"] is not None
    or record["engine_status"] is not None
    or record["reset_attempted"] is not False
):
    raise SystemExit(98)
PY_G1_NONRESET

stale_owner=preexisting-receipt
stale_state={shlex.quote(str(mapped_storage_parent / "preexisting-receipt" / "acquisition"))}
cq_prepare_podman_state "$stale_state" "$stale_owner" acquisition -
cq_oci_controller "$stale_state" "$stale_owner" acquisition \
  "$receipts" preexisting-receipt-reset system reset --force
if cq_retire_podman_state "$stale_state" "$stale_owner" acquisition \
    "$receipts" preexisting-receipt "$evidence" "$evidence_sha256"; then
  stale_receipt_status=0
else
  stale_receipt_status=$?
fi
printf '%s\t%s\n' preexisting-receipt "$stale_receipt_status" >> "$case_statuses"
test "$stale_receipt_status" -eq 125
test -f "$stale_state/store-retirement-reconciliation.json"
cq_assert_reconciliation_stop "$stale_state" "$stale_owner" \
  "$receipts/storage-retirement/preexisting-receipt.json" preexisting-receipt
/usr/bin/python3 - "$receipts/storage-retirement/preexisting-receipt.json" <<'PY_G1_STALE'
import json
from pathlib import Path
import sys

record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if (
    record["controller_stage"] != "preflight"
    or record["controller_status"] != 125
    or record["engine_attempted"] is not False
    or record["engine_receipt"] is not None
    or record["engine_status"] is not None
    or record["reset_attempted"] is not False
):
    raise SystemExit(96)
PY_G1_STALE

failure_owner=retirement-failure
failure_store=acquisition
failure_state={shlex.quote(str(mapped_storage_parent / "retirement-failure" / "acquisition"))}
cq_prepare_podman_state "$failure_state" "$failure_owner" "$failure_store" -
failure_status=0
if cq_retire_podman_state "$failure_state" "$failure_owner" "$failure_store" \
    "$receipts" failed-retirement "$evidence" "$evidence_sha256"; then
  failure_status=0
else
  failure_status=$?
fi
test "$failure_status" -eq 125
printf '%s\t%s\n' failed-retirement "$failure_status" >> "$case_statuses"
test -f "$failure_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/failed-retirement.json"
cq_assert_reconciliation_stop "$failure_state" "$failure_owner" \
  "$receipts/storage-retirement/failed-retirement.json" failed-retirement

inventory_owner=inventory-failure
inventory_state={shlex.quote(str(mapped_storage_parent / "inventory-failure" / "acquisition"))}
cq_prepare_podman_state "$inventory_state" "$inventory_owner" acquisition -
if cq_retire_podman_state "$inventory_state" "$inventory_owner" acquisition \
    "$receipts" inventory-failure "$evidence" "$evidence_sha256"; then
  inventory_status=0
else
  inventory_status=$?
fi
printf '%s\t%s\n' inventory-failure "$inventory_status" >> "$case_statuses"
test "$inventory_status" -eq 125 || exit 99
test -d "$inventory_state/root" && test ! -L "$inventory_state/root" \
  || exit 98
if /usr/bin/find "$inventory_state/root" -mindepth 1 -print \
    > "$work/inventory-first-traversal.txt"; then
  inventory_first_traversal=0
else
  inventory_first_traversal=$?
fi
printf '%s\t%s\n' inventory-first-traversal \
  "$inventory_first_traversal" >> "$case_statuses"
test "$inventory_first_traversal" -ne 0 || exit 98
if /usr/bin/find "$inventory_state/runroot" -mindepth 1 -print \
    > "$work/inventory-second-traversal.txt"; then
  inventory_second_traversal=0
else
  inventory_second_traversal=$?
fi
printf '%s\t%s\n' inventory-second-traversal \
  "$inventory_second_traversal" >> "$case_statuses"
test "$inventory_second_traversal" -eq 0 || exit 98
test ! -s "$work/inventory-second-traversal.txt" || exit 98
test -f "$inventory_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/inventory-failure.json"
cq_assert_reconciliation_stop "$inventory_state" "$inventory_owner" \
  "$receipts/storage-retirement/inventory-failure.json" inventory-failure

conversion_owner=conversion-failure
conversion_state={shlex.quote(str(mapped_storage_parent / "conversion-failure" / "acquisition"))}
cq_prepare_podman_state "$conversion_state" "$conversion_owner" acquisition -
if cq_retire_podman_state "$conversion_state" "$conversion_owner" acquisition \
    "$receipts" conversion-failure "$evidence" "$evidence_sha256"; then
  conversion_status=0
else
  conversion_status=$?
fi
printf '%s\t%s\n' conversion-failure "$conversion_status" >> "$case_statuses"
test "$conversion_status" -eq 125
test -f "$conversion_state/store-retirement-reconciliation.json"
test -f "$receipts/storage-retirement/conversion-failure.json"
cq_assert_reconciliation_stop "$conversion_state" "$conversion_owner" \
  "$receipts/storage-retirement/conversion-failure.json" conversion-failure

for retained_case in retained-removal retained-mutation; do
  retained_owner=$retained_case
  retained_state={shlex.quote(str(mapped_storage_parent))}/$retained_owner/acquisition
  cq_prepare_podman_state "$retained_state" "$retained_owner" acquisition -
  if cq_retire_podman_state "$retained_state" "$retained_owner" acquisition \
      "$receipts" "$retained_case" "$evidence" "$evidence_sha256"; then
    retained_status=0
  else
    retained_status=$?
  fi
  printf '%s\t%s\n' "$retained_case" "$retained_status" >> "$case_statuses"
  test "$retained_status" -eq 125
  test -f "$retained_state/store-retirement-reconciliation.json"
  test -f "$receipts/storage-retirement/$retained_case.json"
  test ! -e "$retained_state/store-retired.json"
  cq_assert_reconciliation_stop "$retained_state" "$retained_owner" \
    "$receipts/storage-retirement/$retained_case.json" "$retained_case"
done

terminal_owner=terminal-control
terminal_state={shlex.quote(str(mapped_storage_parent / "terminal-control" / "acquisition"))}
terminal_successor={shlex.quote(str(mapped_storage_parent / "terminal-control" / "construction"))}
cq_prepare_podman_state "$terminal_state" "$terminal_owner" acquisition -
cq_retire_podman_state "$terminal_state" "$terminal_owner" acquisition \
  "$receipts" terminal-control "$evidence" "$evidence_sha256"
terminal_record="$receipts/storage-retirement/terminal-control.json"
terminal_retained="$receipts/storage-retirement/terminal-control-evidence"
terminal_marker="$terminal_state/store-retired.json"
cq_expect_status 1 terminal-acquisition-is-not-executor-closure \
  cq_storage_retirement_status "$terminal_record" "$terminal_owner" -

mv "$terminal_retained" "$terminal_retained.saved"
cq_expect_status 1 terminal-missing-retained cq_storage_retirement_status \
  "$terminal_record" "$terminal_owner" -
cq_expect_status 1 successor-missing-retained cq_prepare_podman_state \
  "$terminal_successor" "$terminal_owner" construction "$terminal_record"
mv "$terminal_retained.saved" "$terminal_retained"

cp "$terminal_retained" "$terminal_retained.saved"
chmod 600 "$terminal_retained"
printf '%s\n' changed > "$terminal_retained"
chmod 400 "$terminal_retained"
cq_expect_status 1 terminal-changed-retained cq_storage_retirement_status \
  "$terminal_record" "$terminal_owner" -
cq_expect_status 1 successor-changed-retained cq_prepare_podman_state \
  "$terminal_successor" "$terminal_owner" construction "$terminal_record"
mv "$terminal_retained.saved" "$terminal_retained"
chmod 400 "$terminal_retained"

cp "$terminal_record" "$terminal_record.saved"
chmod 600 "$terminal_record"
printf '%s\n' '{{}}' > "$terminal_record"
chmod 400 "$terminal_record"
cq_expect_status 1 terminal-malformed-record cq_storage_retirement_status \
  "$terminal_record" "$terminal_owner" -
cq_expect_status 1 successor-malformed-record cq_prepare_podman_state \
  "$terminal_successor" "$terminal_owner" construction "$terminal_record"
mv "$terminal_record.saved" "$terminal_record"
chmod 400 "$terminal_record"

cp "$terminal_marker" "$terminal_marker.saved"
chmod 600 "$terminal_marker"
printf '%s\n' '{{}}' > "$terminal_marker"
chmod 400 "$terminal_marker"
cq_expect_status 1 terminal-mismatched-marker cq_storage_retirement_status \
  "$terminal_record" "$terminal_owner" -
cq_expect_status 1 successor-mismatched-marker cq_prepare_podman_state \
  "$terminal_successor" "$terminal_owner" construction "$terminal_record"
mv "$terminal_marker.saved" "$terminal_marker"
chmod 400 "$terminal_marker"

cq_assert_noninteger_zero() {{
  test "$#" -eq 3
  zero_label=$1
  zero_field=$2
  zero_kind=$3
  cp "$terminal_record" "$terminal_record.saved"
  cp "$terminal_marker" "$terminal_marker.saved"
  chmod 600 "$terminal_record" "$terminal_marker"
  /usr/bin/python3 - "$terminal_record" "$terminal_marker" \
    "$zero_field" "$zero_kind" <<'PY_NONINTEGER_ZERO'
import hashlib
import json
import os
from pathlib import Path
import sys

record_path, marker_path, field, kind = sys.argv[1:]
record_path = Path(record_path)
marker_path = Path(marker_path)
record = json.loads(record_path.read_text(encoding="utf-8"))
record[field] = False if kind == "false" else 0.0
record_bytes = (json.dumps(record, indent=2, sort_keys=True) + "\\n").encode()
record_path.write_bytes(record_bytes)
marker = json.loads(marker_path.read_text(encoding="utf-8"))
marker["record_sha256"] = hashlib.sha256(record_bytes).hexdigest()
marker_path.write_text(
    json.dumps(marker, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
)
os.chmod(record_path, 0o400)
os.chmod(marker_path, 0o400)
PY_NONINTEGER_ZERO
  cq_expect_status 1 "$zero_label" cq_storage_retirement_status \
    "$terminal_record" "$terminal_owner" "$terminal_successor"
  mv "$terminal_record.saved" "$terminal_record"
  mv "$terminal_marker.saved" "$terminal_marker"
  chmod 400 "$terminal_record" "$terminal_marker"
}}

cq_expect_status 0 terminal-successor-status-baseline \
  cq_storage_retirement_status "$terminal_record" "$terminal_owner" \
    "$terminal_successor"
cq_assert_noninteger_zero terminal-controller-status-false \
  controller_status false
cq_assert_noninteger_zero terminal-controller-status-float-zero \
  controller_status float
cq_assert_noninteger_zero terminal-engine-status-false engine_status false
cq_assert_noninteger_zero terminal-engine-status-float-zero engine_status float

cq_expect_status 1 terminal-acquisition-still-not-executor-closure \
  cq_storage_retirement_status "$terminal_record" "$terminal_owner" -
cq_prepare_podman_state "$terminal_successor" "$terminal_owner" construction \
  "$terminal_record"
test -f "$terminal_state/store-successor.json"

cq_retire_podman_state "$state" "$owner" "$store" \
  "$receipts" executor-retirement "$evidence" "$evidence_sha256"
test -f "$state/store-retired.json"
test -f "$foreign_state/store-ownership.json"
retirement="$receipts/storage-retirement/executor-retirement.json"
if cq_storage_retirement_status "$retirement" "$owner" \
    {shlex.quote(str(mapped_storage_parent / "synthetic-task" / "retired"))}; then
  terminal_wrong_status=0
else
  terminal_wrong_status=$?
fi
printf '%s\t%s\n' terminal-wrong-successor "$terminal_wrong_status" \
  >> "$case_statuses"
test "$terminal_wrong_status" -eq 1
arbitrary_terminal_state={shlex.quote(str(mapped_storage_parent / "synthetic-task" / "arbitrary-terminal"))}
arbitrary_terminal_record="$receipts/storage-retirement/coherent-arbitrary-terminal.json"
/usr/bin/cp -a "$state" "$arbitrary_terminal_state"
/usr/bin/python3 - "$retirement" "$arbitrary_terminal_record" \
  "$arbitrary_terminal_state" <<'PY_COHERENT_ARBITRARY_TERMINAL'
import hashlib
import json
import os
from pathlib import Path
import sys

source, destination, state = map(Path, sys.argv[1:])
record = json.loads(source.read_text(encoding="utf-8"))
record.update(
    {{
        "root": str(state / "root"),
        "runroot": str(state / "runroot"),
        "state": str(state),
        "store": "arbitrary-terminal",
    }}
)
record_bytes = (json.dumps(record, indent=2, sort_keys=True) + "\\n").encode()
destination.write_bytes(record_bytes)
os.chmod(destination, 0o400)
marker = state / "store-retired.json"
os.chmod(marker, 0o600)
marker.write_text(
    json.dumps(
        {{
            "outcome": "retired",
            "record": str(destination),
            "record_sha256": hashlib.sha256(record_bytes).hexdigest(),
            "schema": "io.nisavid.codiquary.podman-store-retirement-marker/v1",
        }},
        indent=2,
        sort_keys=True,
    )
    + "\\n",
    encoding="utf-8",
)
os.chmod(marker, 0o400)
PY_COHERENT_ARBITRARY_TERMINAL
arbitrary_terminal_calls_before=$(cq_count_adapter_calls)
arbitrary_terminal_stdout="$work/coherent-arbitrary-terminal.stdout"
arbitrary_terminal_stderr="$work/coherent-arbitrary-terminal.stderr"
if cq_storage_retirement_status "$arbitrary_terminal_record" "$owner" - \
    >"$arbitrary_terminal_stdout" 2>"$arbitrary_terminal_stderr"; then
  arbitrary_terminal_status=0
else
  arbitrary_terminal_status=$?
fi
printf '%s\t%s\n' coherent-arbitrary-terminal "$arbitrary_terminal_status" \
  >> "$case_statuses"
arbitrary_terminal_calls_after=$(cq_count_adapter_calls)
test "$arbitrary_terminal_status" -eq 1
test "$arbitrary_terminal_calls_after" -eq "$arbitrary_terminal_calls_before"
/usr/bin/python3 - "$work/coherent-arbitrary-terminal-snapshot.json" \
  "$arbitrary_terminal_state" "$arbitrary_terminal_record" \
  "$case_statuses" "$arbitrary_terminal_status" \
  "$arbitrary_terminal_stdout" "$arbitrary_terminal_stderr" \
  "$arbitrary_terminal_calls_before" "$arbitrary_terminal_calls_after" \
  <<'PY_COHERENT_ARBITRARY_TERMINAL_SNAPSHOT'
import json
from pathlib import Path
import sys

(
    output, state, record, journal, status, stdout, stderr, calls_before,
    calls_after,
) = sys.argv[1:]
state_path = Path(state)
paths = [state_path, *state_path.rglob("*")]
Path(output).write_text(
    json.dumps(
        {{
            "actual_subprocess": {{
                "status": int(status),
                "stderr": Path(stderr).read_text(encoding="utf-8"),
                "stdout": Path(stdout).read_text(encoding="utf-8"),
            }},
            "boundary": {{"retirement_record": record}},
            "completion": {{"terminal_authenticated": int(status) == 0}},
            "effects": {{
                "adapter_calls_after": int(calls_after),
                "adapter_calls_before": int(calls_before),
            }},
            "intended_gate": "closed-executor-terminal-role",
            "intended_journal": Path(journal).read_text(encoding="utf-8").splitlines(),
            "pre_cleanup_allocated_bytes": sum(
                path.lstat().st_blocks * 512 for path in paths if path.exists()
            ),
            "readiness": {{
                "retired_marker": (state_path / "store-retired.json").exists(),
                "retirement_record": Path(record).exists(),
            }},
        }},
        indent=2,
        sort_keys=True,
    )
    + "\\n",
    encoding="utf-8",
)
PY_COHERENT_ARBITRARY_TERMINAL_SNAPSHOT
/usr/bin/chmod -R u+rwX "$arbitrary_terminal_state"
/usr/bin/rm -rf -- "$arbitrary_terminal_state"
test ! -e "$arbitrary_terminal_state"
cq_storage_retirement_status "$retirement" "$owner" -
printf '%s\t%s\n' terminal-authentication 0 >> "$case_statuses"
"""
write_executable(harness, harness_source)

completed = run_owned(["/usr/bin/bash", "--noprofile", "--norc", str(harness)], work)
(work / "harness.stdout").write_bytes(completed.stdout)
(work / "harness.stderr").write_bytes(completed.stderr)
if completed.returncode != 0:
    fail(
        "controller harness failed: "
        f"status={completed.returncode} stderr={completed.stderr.decode(errors='replace').strip()}"
    )

common_snapshot_names = [
    "retirement-record-write-failure",
    "early-state-marker-write-failure",
    "early-state-marker-mode-failure",
    "early-reconciliation-record-write-failure",
    "early-reconciliation-record-mode-failure",
    "early-malformed-blocker-evidence",
    "retirement-record-mode-failure",
    "final-retirement-marker-write-failure",
    "final-retirement-marker-mode-failure",
    "final-blocker-removal-failure",
    "successor-final-validation-failure",
    "coherent-arbitrary-terminal",
]
common_snapshot_keys = {
    "actual_subprocess",
    "boundary",
    "completion",
    "effects",
    "intended_gate",
    "intended_journal",
    "pre_cleanup_allocated_bytes",
    "readiness",
}
common_case_evidence: dict[str, dict[str, object]] = {}
for name in common_snapshot_names:
    snapshot_path = work / f"{name}-snapshot.json"
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if (
        set(snapshot) != common_snapshot_keys
        or set(snapshot["actual_subprocess"]) != {"status", "stderr", "stdout"}
        or not isinstance(snapshot["actual_subprocess"]["status"], int)
        or not isinstance(snapshot["actual_subprocess"]["stderr"], str)
        or not isinstance(snapshot["actual_subprocess"]["stdout"], str)
        or not isinstance(snapshot["boundary"], dict)
        or not snapshot["boundary"]
        or not isinstance(snapshot["intended_journal"], list)
        or not snapshot["intended_journal"]
        or type(snapshot["pre_cleanup_allocated_bytes"]) is not int
        or snapshot["pre_cleanup_allocated_bytes"] <= 0
    ):
        fail(f"common lifecycle evidence is incomplete: {name}")
    common_case_evidence[name] = {
        "bytes": snapshot_path.stat().st_size,
        "path": snapshot_path.name,
        "sha256": digest(snapshot_path),
    }

disposed_common_roots = [
    mapped_storage_parent / "retirement-record-write-failure",
    *(
        mapped_storage_parent / name
        for name in common_snapshot_names[1:-1]
    ),
    mapped_storage_parent / "final-blocker-removal-failure",
    mapped_storage_parent / "successor-final-validation-failure",
]
if any(path.exists() for path in disposed_common_roots):
    fail("common lifecycle case disposal is incomplete")

calls = [json.loads(line) for line in calls_path.read_text().splitlines()]

correspondence_case_markers = (
    "malformed-root-relative",
    "unsafe-receipt-root",
    "retirement-record-write-failure",
    "final-blocker-removal-failure",
    "terminal-authentication",
)


def run_mutation_control(
    label: str,
    target: str,
    replacement: str,
    expected_status: int,
    additional: tuple[tuple[str, str], ...] = (),
    run_publication_matrix: bool = False,
) -> dict[str, int | str]:
    if harness_source.count(target) != 1:
        fail(f"mutation control target changed: {label}")
    control = work / f"control-{label}"
    control.mkdir(mode=0o700)
    control_parent = control / "mapped-var-tmp/codiquary-exact-target-tough"
    control_parent.mkdir(parents=True, mode=0o700)
    adapter_digest_rebindings: list[tuple[str, str]] = []
    for adapter in adapters.values():
        destination = control / adapter.name
        destination.write_text(
            adapter.read_text(encoding="utf-8").replace(str(work), str(control)),
            encoding="utf-8",
        )
        destination.chmod(0o700)
        if digest(adapter) != digest(destination):
            adapter_digest_rebindings.append((digest(adapter), digest(destination)))
    control_source = harness_source.replace(target, replacement, 1)
    for original_digest, adapted_digest in adapter_digest_rebindings:
        if control_source.count(original_digest) != 1:
            fail(f"mutation control adapter digest target changed: {label}")
        control_source = control_source.replace(
            original_digest, adapted_digest, 1
        )
    if not run_publication_matrix:
        control_source = control_source.replace(
            "${CQ_RUN_RETIREMENT_PUBLICATION_MATRIX:-1}",
            "${CQ_RUN_RETIREMENT_PUBLICATION_MATRIX:-0}",
            1,
        )
    for extra_target, extra_replacement in additional:
        if control_source.count(extra_target) != 1:
            fail(f"mutation control additional target changed: {label}")
        control_source = control_source.replace(
            extra_target, extra_replacement, 1
        )
    if any(
        control_source.count(marker) != harness_source.count(marker)
        for marker in correspondence_case_markers
    ):
        fail(f"mutation control changed a correspondence case label: {label}")
    control_source = control_source.replace(str(work), str(control))
    control_harness = control / "controller-harness.bash"
    write_executable(control_harness, control_source)
    observed = run_owned(
        ["/usr/bin/bash", "--noprofile", "--norc", str(control_harness)],
        control,
    )
    (control / "control.stdout").write_bytes(observed.stdout)
    (control / "control.stderr").write_bytes(observed.stderr)
    (control / "control-status.txt").write_text(
        f"{observed.returncode}\n", encoding="ascii"
    )
    if observed.returncode != expected_status:
        fail(
            f"mutation control did not reach its decisive assertion: {label} "
            f"status={observed.returncode} expected={expected_status}"
        )
    receipt: dict[str, object] = {
        "case_labels_preserved": True,
        "guide_sha256": guide_sha256,
        "label": label,
        "status": observed.returncode,
    }
    if label == "early-retirement-blocker-removed":
        allocated_paths = [control, *control.rglob("*")]
        receipt["causal_receipt"] = {
            "actual_subprocess": {
                "status": observed.returncode,
                "stderr": observed.stderr.decode(errors="replace"),
                "stdout": observed.stdout.decode(errors="replace"),
            },
            "effects": {
                "adapter_calls": len(
                    (control / "podman-calls.jsonl")
                    .read_text(encoding="utf-8")
                    .splitlines()
                ),
            },
            "first_affected_operation": "retirement-public-ambient-reset",
            "intended_gate": "authenticated early retirement blocker",
            "intended_journal": (
                control / "case-statuses.tsv"
            ).read_text(encoding="utf-8").splitlines(),
            "pre_cleanup_allocated_bytes": sum(
                path.lstat().st_blocks * 512 for path in allocated_paths
            ),
        }
    return receipt


mutation_controls = [
    run_mutation_control(
        "wrong-status",
        'test "$failure_status" -eq 37',
        'test "$failure_status" -eq 0 || exit 93',
        93,
    ),
    run_mutation_control(
        "missing-stop-marker",
        'test -f "$missing_state/store-retirement-reconciliation.json"',
        'rm "$missing_state/store-retirement-reconciliation.json"\n'
        'test -f "$missing_state/store-retirement-reconciliation.json" || exit 94',
        94,
    ),
    run_mutation_control(
        "missing-successor-marker",
        'test -f "$acquisition_state/store-successor.json"',
        'rm "$acquisition_state/store-successor.json"\n'
        'test -f "$acquisition_state/store-successor.json" || exit 95',
        95,
    ),
    run_mutation_control(
        "incorrect-reset-attempt",
        'local reset_attempted=$CQ_CONTROLLER_CURRENT_ACTION_ATTEMPTED',
        'local reset_attempted=false\n'
        '  test -f "$receipt_root/controller/$receipt_name-reset/argv.txt" '
        '&& reset_attempted=true',
        96,
    ),
    run_mutation_control(
        "nonreset-receipt-collision-inference",
        '    or record["reset_attempted"] is not False\n'
        '):\n'
        '    raise SystemExit(98)\n'
        'PY_G1_NONRESET',
        '    or record["reset_attempted"] is not True\n'
        '):\n'
        '    raise SystemExit(98)\n'
        'PY_G1_NONRESET',
        98,
    ),
    run_mutation_control(
        "unsafe-destination-missing-stop",
        'cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \\\n'
        '        "$state" "$receipt_name" receipt-destination-inside-reset-target \\\n'
        '        "$evidence" "$evidence_sha256" - || return 125',
        ':',
        97,
    ),
    run_mutation_control(
        "first-traversal-status",
        '/usr/bin/find "$directory" -mindepth 1 -print || exit 1',
        '/usr/bin/find "$directory" -mindepth 1 -print',
        99,
    ),
    run_mutation_control(
        "transition-commit-removed",
        '    && test ! -e "$state/store-transition-unready.json" || return 1',
        '    && : || return 1',
        100,
        (
            (
                '    ownership_output="$state/.store-ownership.json.unready"',
                '    if test "${SYNTHETIC_SUCCESSOR_WRITER_FAILURE:-0}" = 1; then\n'
                '      ownership_output="$state/store-ownership.json"\n'
                '    else\n'
                '      ownership_output="$state/.store-ownership.json.unready"\n'
                '    fi',
            ),
            (
                '  if test "$predecessor_retirement" != -; then\n'
                '    cq_storage_retirement_record_status \\\n'
                '      "$predecessor_retirement" "$owner" "$state" committed absent - \\\n'
                '      || return 1\n'
                '  fi',
                ':',
            ),
            (
                'test "$successor_validation_status" -eq 1',
                'test "$successor_validation_status" -eq 1 || exit 100',
            ),
        ),
    ),
    run_mutation_control(
        "final-validation-after-publication",
        '    if test "${SYNTHETIC_FINAL_TRANSITION_VALIDATION_FAILURE:-0}" = 1; then\n'
        '      return 1\n'
        '    fi\n'
        '    cq_validate_podman_state_record \\\n'
        '      "$state" "$owner" "$store" "$ownership_output" unready || return 1',
        '    if test "${SYNTHETIC_FINAL_TRANSITION_VALIDATION_FAILURE:-0}" = 1; then\n'
        '      /usr/bin/mv --no-target-directory \\\n'
        '        "$ownership_output" "$state/store-ownership.json" || return 1\n'
        '      /usr/bin/rm -- "$transition_unready" || return 1\n'
        '      return 1\n'
        '    fi\n'
        '    cq_validate_podman_state_record \\\n'
        '      "$state" "$owner" "$store" "$ownership_output" unready || return 1',
        101,
    ),
    run_mutation_control(
        "completed-retirement-blocker-check-removed",
        'if blocker_status == "absent":\n'
        '    if blocker.exists():\n'
        '        raise SystemExit("storage retirement blocker remains")\n'
        'else:',
        'if blocker_status == "absent":\n'
        '    pass\n'
        'else:',
        1,
    ),
    run_mutation_control(
        "complete-evidence-preflight-removed",
        '  [[ "$evidence" = /* && "$evidence" != *$\'\\n\'* \\\n'
        '      && "$evidence_sha256" =~ ^[0-9a-f]{64}$ ]] || return 125',
        '  :',
        104,
    ),
    run_mutation_control(
        "terminal-role-closure-removed",
        '    or (terminal and expected_terminal_store not in closed_stores)\n'
        '    or (terminal and store != expected_terminal_store)\n',
        '',
        1,
    ),
    run_mutation_control(
        "validated-completion-order-misordered",
        '  cq_storage_retirement_pre_removal_status \\\n'
        '    "$retirement_record" "$owner" "$state" "$store" "$initial_stop_record" \\\n'
        '    || return 125\n'
        '  if test "${SYNTHETIC_FINAL_BLOCKER_REMOVAL_FAILURE:-0}" = 1; then\n'
        '    return 125\n'
        '  fi\n'
        '  /usr/bin/rm -- "$state/store-retirement-reconciliation.json" || return 125',
        '  if test "${SYNTHETIC_FINAL_BLOCKER_REMOVAL_FAILURE:-0}" = 1; then\n'
        '    return 125\n'
        '  fi\n'
        '  /usr/bin/rm -- "$state/store-retirement-reconciliation.json" || return 125\n'
        '  cq_storage_retirement_pre_removal_status \\\n'
        '    "$retirement_record" "$owner" "$state" "$store" "$initial_stop_record" \\\n'
        '    || return 125',
        125,
    ),
    run_mutation_control(
        "early-retirement-blocker-removed",
        '  "$record_write_status" >> "$case_statuses"\n'
        'if test -f ',
        '  "$record_write_status" >> "$case_statuses"\n'
        'rm "$record_write_state/store-retirement-reconciliation.json"\n'
        'if test -f ',
        102,
        run_publication_matrix=True,
    ),
    run_mutation_control(
        "retirement-blocker-publication-after-evidence-copy",
        '  cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \\\n'
        '    "$receipt_root" "$receipt_name" retirement-in-progress \\\n'
        '    "$evidence" "$evidence_sha256" - || return 125\n'
        '  cq_validate_podman_retirement_blocker \\\n'
        '    "$state" "$owner" "$store" "$initial_stop_record" \\\n'
        '    retirement-in-progress || return 125\n',
        '',
        105,
        (
            (
                '  local controller_status\n'
                '  CQ_CONTROLLER_CURRENT_STAGE=preflight\n',
                '  cq_record_podman_reconciliation_stop "$state" "$owner" "$store" \\\n'
                '    "$receipt_root" "$receipt_name" retirement-in-progress \\\n'
                '    "$evidence" "$evidence_sha256" - || return 125\n'
                '  cq_validate_podman_retirement_blocker \\\n'
                '    "$state" "$owner" "$store" "$initial_stop_record" \\\n'
                '    retirement-in-progress || return 125\n'
                '  local controller_status\n'
                '  CQ_CONTROLLER_CURRENT_STAGE=preflight\n',
            ),
        ),
        run_publication_matrix=True,
    ),
    run_mutation_control(
        "private-reset-action-admission-removed",
        '      test "$#" -eq 3 && test "$1" = system \\\n'
        '        && test "$2" = reset && test "$3" = --force || return 125\n',
        '      :\n',
        112,
    ),
    run_mutation_control(
        "private-reset-blocker-path-admission-removed",
        '      [[ "$retirement_blocker" = /* \\\n'
        '        && "$retirement_blocker" != *$\'\\n\'* ]] || return 125\n',
        '      :\n',
        113,
    ),
    run_mutation_control(
        "private-reset-retiring-state-admission-removed",
        '      cq_validate_podman_state_record \\\n'
        '        "$state" "$owner" "$store" "$state/store-ownership.json" retiring \\\n'
        '        || return 125\n',
        '      :\n',
        114,
    ),
    run_mutation_control(
        "private-reset-blocker-authentication-admission-removed",
        '      cq_validate_podman_retirement_blocker \\\n'
        '        "$state" "$owner" "$store" "$retirement_blocker" \\\n'
        '        retirement-in-progress || return 125\n',
        '      :\n',
        116,
    ),
    run_mutation_control(
        "retirement-blocker-create-only-removed",
        '    with marker_path.open("xb") as stream:\n'
        '        stream.write(marker_bytes)\n',
        '    if marker_path.exists():\n'
        '        os.chmod(marker_path, 0o600)\n'
        '    with marker_path.open("wb") as stream:\n'
        '        stream.write(marker_bytes)\n',
        119,
    ),
    run_mutation_control(
        "retired-store-recheck-removed",
        '    if os.path.lexists(retired_path):\n'
        '        os.unlink(marker_path)\n'
        '        raise SystemExit("Podman store is already retired")\n',
        '',
        120,
    ),
]

observed_case_statuses = {
    name: int(value)
    for name, value in (
        line.split("\t", 1)
        for line in (work / "case-statuses.tsv").read_text(encoding="utf-8").splitlines()
    )
}
controls_by_label = {
    str(control["label"]): control for control in mutation_controls
}


def observed_statuses(*labels: str) -> dict[str, int]:
    return {label: observed_case_statuses[label] for label in labels}


# A hand-kept, non-exhaustive map from each retirement protocol step to some
# of the lifecycle cases and mutation controls that exercise it. No check
# reads, parses, or compares a retirement table or the guide's prose against
# these rows or their order; a row is only as accurate as its last review.
retirement_contract_correspondence_scope = (
    "hand-kept, non-exhaustive map from retirement protocol step to lifecycle "
    "cases and mutation controls; no check reads or compares a retirement "
    "table, the guide's prose, or the order of these rows"
)
retirement_contract_correspondence = [
    {
        "causal_controls": [
            controls_by_label["complete-evidence-preflight-removed"],
        ],
        "controller_predicate_or_transition": (
            "cq_retire_podman_state complete absolute, newline-free, "
            "64-lowercase-hex evidence predicate before every writer"
        ),
        "lifecycle_cases": [
            "malformed-root-relative",
            "malformed-root-newline",
            "malformed-root-digest",
            "malformed-runroot-relative",
            "malformed-runroot-newline",
            "malformed-runroot-digest",
            "malformed-receipts-newline",
        ],
        "observed_outcomes": observed_statuses(
            "malformed-root-relative",
            "malformed-root-relative-ready",
            "malformed-root-newline",
            "malformed-root-newline-ready",
            "malformed-root-digest",
            "malformed-root-digest-ready",
            "malformed-runroot-relative",
            "malformed-runroot-relative-ready",
            "malformed-runroot-newline",
            "malformed-runroot-newline-ready",
            "malformed-runroot-digest",
            "malformed-runroot-digest-ready",
            "malformed-receipts-newline",
            "malformed-receipts-newline-ready",
        ),
        "row_id": "ready-preflight",
    },
    {
        "causal_controls": [
            controls_by_label["unsafe-destination-missing-stop"],
            controls_by_label[
                "retirement-blocker-publication-after-evidence-copy"
            ],
        ],
        "controller_predicate_or_transition": (
            "cq_record_podman_reconciliation_stop marker-first publication "
            "and cq_validate_podman_retirement_blocker authentication, "
            "before the retirement directory, the retained evidence copy, or "
            "any podman adapter call"
        ),
        "lifecycle_cases": [
            "unsafe-receipt-root",
            "unsafe-receipt-runroot",
            "early-state-marker-write-failure",
            "early-state-marker-mode-failure",
            "early-reconciliation-record-write-failure",
            "early-reconciliation-record-mode-failure",
            "early-malformed-blocker-evidence",
        ],
        "observed_outcomes": observed_statuses(
            "unsafe-receipt-root",
            "unsafe-receipt-root-blocker-authentication",
            "unsafe-receipt-root-validation",
            "unsafe-receipt-root-controller",
            "unsafe-receipt-root-successor",
            "unsafe-receipt-runroot",
            "unsafe-receipt-runroot-blocker-authentication",
            "unsafe-receipt-runroot-validation",
            "unsafe-receipt-runroot-controller",
            "unsafe-receipt-runroot-successor",
            "early-state-marker-write-failure",
            "early-state-marker-mode-failure",
            "early-reconciliation-record-write-failure",
            "early-reconciliation-record-mode-failure",
            "early-malformed-blocker-evidence",
        ),
        "row_id": "blocker-publication",
    },
    {
        "causal_controls": [
            controls_by_label["early-retirement-blocker-removed"],
            controls_by_label["private-reset-action-admission-removed"],
            controls_by_label["private-reset-blocker-path-admission-removed"],
            controls_by_label[
                "private-reset-retiring-state-admission-removed"
            ],
            controls_by_label[
                "private-reset-blocker-authentication-admission-removed"
            ],
            controls_by_label["retirement-blocker-create-only-removed"],
            controls_by_label["retired-store-recheck-removed"],
        ],
        "controller_predicate_or_transition": (
            "cq_validate_podman_state_record retiring guard, public ready "
            "controller rejection, and the private retirement-reset "
            "admission: only system reset --force, an absolute newline-free "
            "blocker path, a retiring state record, and an authenticated "
            "retirement-in-progress blocker; for a retirement call that "
            "overlaps another after its own ready check, the create-only "
            "first publication of cq_record_podman_reconciliation_stop and "
            "its retired-marker check under the new marker"
        ),
        "lifecycle_cases": [
            "retirement-record-write-failure",
            "private-admission-wrapper-action",
            "private-admission-internal-action",
            "private-admission-newline-blocker",
            "private-admission-retired-state",
            "private-admission-fabricated-blocker",
            "private-admission-wrong-reason",
            "private-admission-early-publication",
            "retirement-overlap-blocker",
            "retirement-overlap-completed",
        ],
        "observed_outcomes": observed_statuses(
            "retirement-record-write-failure",
            "retirement-record-write-failure-validation",
            "retirement-record-write-failure-controller",
            "retirement-record-write-failure-retirement",
            "retirement-record-write-failure-allocation",
            "private-admission-wrapper-action",
            "private-admission-internal-action",
            "private-admission-newline-blocker",
            "private-admission-retired-state",
            "private-admission-fabricated-blocker",
            "private-admission-wrong-reason",
            "private-admission-early-publication-setup",
            "private-admission-early-publication",
            "retirement-overlap-blocker",
            "retirement-overlap-blocker-first-authentication",
            "retirement-overlap-completed",
        ),
        "row_id": "retiring",
    },
    {
        "causal_controls": [
            controls_by_label["completed-retirement-blocker-check-removed"],
        ],
        "controller_predicate_or_transition": (
            "authorizing cq_storage_retirement_record_status requires "
            "state-local blocker absence"
        ),
        "lifecycle_cases": ["final-blocker-removal-failure"],
        "observed_outcomes": observed_statuses(
            "final-blocker-removal-failure",
            "final-blocker-removal-failure-validation",
            "final-blocker-removal-failure-ready-validation",
            "final-blocker-removal-failure-controller",
            "final-blocker-removal-failure-retirement",
            "final-blocker-removal-failure-allocation",
        ),
        "row_id": "failure-while-retiring",
    },
    {
        "causal_controls": [
            controls_by_label["validated-completion-order-misordered"],
            controls_by_label["terminal-role-closure-removed"],
        ],
        "controller_predicate_or_transition": (
            "private pre-removal consistency before blocker removal "
            "(validated-completion-order-misordered), authorizing "
            "post-removal validation, and exact executor terminal closure "
            "(terminal-role-closure-removed)"
        ),
        "lifecycle_cases": [
            "acquisition-is-not-executor-closure",
            "construction-is-not-executor-closure",
            "coherent-arbitrary-terminal",
            "terminal-authentication",
        ],
        "observed_outcomes": observed_statuses(
            "acquisition-is-not-executor-closure",
            "construction-is-not-executor-closure",
            "coherent-arbitrary-terminal",
            "terminal-authentication",
        ),
        "row_id": "validated-completion",
    },
]
if len(calls) != 48:
    fail(f"expected forty-eight version/action adapter calls, observed {len(calls)}")


def global_argv(call_state: Path) -> list[str]:
    return [
        "--root", str(call_state / "root"),
        "--runroot", str(call_state / "runroot"),
        "--storage-driver", "overlay",
        "--runtime", str(adapters["crun"]),
        "--conmon", str(adapters["conmon"]),
        "--cgroup-manager", "cgroupfs",
        "--events-backend", "file",
        "--hooks-dir", str(call_state / "hooks"),
    ]


for call in calls:
    argv = call["argv"]
    if "--root" not in argv:
        fail("adapter call omitted the bounded root")
    call_state = Path(argv[argv.index("--root") + 1]).parent
    expected_environment = {
        "CONTAINERS_CONF": str(call_state / "config/containers/containers.conf"),
        "HOME": str(call_state / "home"),
        "PATH": "/usr/bin:/bin",
        "PODMAN_NO_PAUSE_PROCESS": "1",
        "XDG_CONFIG_HOME": str(call_state / "config"),
        "XDG_RUNTIME_DIR": str(call_state / "runtime"),
    }
    environment = dict(call["environment"])
    if environment.pop("LC_CTYPE", None) != "C.UTF-8":
        fail("adapter locale initialization changed")
    if environment != expected_environment:
        fail("adapter call did not receive the exact no-pause environment")
    if argv[: len(global_argv(call_state))] != global_argv(call_state):
        fail("adapter call escaped the bounded controller argv")

for transition_state in (
    mapped_storage_parent / "synthetic-task/acquisition",
    mapped_storage_parent / "synthetic-task/construction",
    mapped_storage_parent / "successor-writer-failure/acquisition",
    mapped_storage_parent / "successor-mode-failure/acquisition",
    mapped_storage_parent / "successor-authentication-failure/acquisition",
    mapped_storage_parent / "successor-final-validation-failure/acquisition",
    mapped_storage_parent / "terminal-control/acquisition",
):
    matching = [
        call for call in calls
        if call["argv"] == global_argv(transition_state) + ["system", "reset", "--force"]
    ]
    if len(matching) != 1:
        fail(f"bounded transition reset changed: {transition_state}")

case_actions = {
    "success": ["image", "exists", "synthetic"],
    "action-failure": ["image", "exists", "synthetic-failure"],
    "changed-input": ["debug", "mutate-input", str(input_path)],
}
for name, action in case_actions.items():
    action_calls = [
        call for call in calls
        if call["argv"] == global_argv(state) + action
    ]
    if len(action_calls) != 1:
        fail(f"{name} action adapter argv differs from the controller argv")

    receipt = receipts / "controller" / name
    version_receipt = shlex.split((receipt / "version-argv.txt").read_text())
    action_receipt = shlex.split((receipt / "argv.txt").read_text())
    environment_argv = [
        "/usr/bin/env", "-i",
        f"HOME={state / 'home'}",
        f"XDG_CONFIG_HOME={state / 'config'}",
        f"XDG_RUNTIME_DIR={state / 'runtime'}",
        f"CONTAINERS_CONF={state / 'config/containers/containers.conf'}",
        "PODMAN_NO_PAUSE_PROCESS=1",
        "PATH=/usr/bin:/bin",
    ]
    command_argv = [str(adapters["podman"]), *global_argv(state)]
    if version_receipt != environment_argv + command_argv + ["version"]:
        fail(f"{name} version receipt does not bind the executed environment and argv")
    if action_receipt != environment_argv + command_argv + action:
        fail(f"{name} action receipt does not bind the executed environment and argv")

    if name != "changed-input":
        manifest = (receipt / "receipt.sha256").read_text().splitlines()
        expected_files = [
            "controller.sha256", "versions.txt", "version-argv.txt",
            "argv.txt", "status.txt",
        ]
        if [line.split("  ", 1)[1] for line in manifest] != expected_files:
            fail(f"{name} receipt manifest shape changed")
        for line in manifest:
            expected_digest, relative = line.split("  ", 1)
            if digest(receipt / relative) != expected_digest:
                fail(f"{name} receipt digest mismatch: {relative}")

nonreset_state = mapped_storage_parent / "preexisting-nonreset-receipt/acquisition"
nonreset_action = ["image", "exists", "synthetic"]
nonreset_action_calls = [
    call for call in calls
    if call["argv"] == global_argv(nonreset_state) + nonreset_action
]
if len(nonreset_action_calls) != 1:
    fail("prior non-reset receipt action changed")
nonreset_receipt = receipts / "controller/preexisting-nonreset-receipt-reset"
nonreset_environment_argv = [
    "/usr/bin/env", "-i",
    f"HOME={nonreset_state / 'home'}",
    f"XDG_CONFIG_HOME={nonreset_state / 'config'}",
    f"XDG_RUNTIME_DIR={nonreset_state / 'runtime'}",
    f"CONTAINERS_CONF={nonreset_state / 'config/containers/containers.conf'}",
    "PODMAN_NO_PAUSE_PROCESS=1",
    "PATH=/usr/bin:/bin",
]
nonreset_command_argv = [
    str(adapters["podman"]), *global_argv(nonreset_state)
]
if shlex.split(
    (nonreset_receipt / "version-argv.txt").read_text()
) != nonreset_environment_argv + nonreset_command_argv + ["version"]:
    fail("prior non-reset version receipt changed")
if shlex.split(
    (nonreset_receipt / "argv.txt").read_text()
) != nonreset_environment_argv + nonreset_command_argv + nonreset_action:
    fail("prior non-reset action receipt changed")
nonreset_manifest = (nonreset_receipt / "receipt.sha256").read_text().splitlines()
if [line.split("  ", 1)[1] for line in nonreset_manifest] != [
    "controller.sha256", "versions.txt", "version-argv.txt",
    "argv.txt", "status.txt",
]:
    fail("prior non-reset receipt manifest shape changed")
for line in nonreset_manifest:
    expected_digest, relative = line.split("  ", 1)
    if digest(nonreset_receipt / relative) != expected_digest:
        fail(f"prior non-reset receipt digest mismatch: {relative}")

for reset_state in (
    mapped_storage_parent / "preexisting-receipt/acquisition",
    mapped_storage_parent / "retirement-failure/acquisition",
    mapped_storage_parent / "inventory-failure/acquisition",
    mapped_storage_parent / "conversion-failure/acquisition",
    mapped_storage_parent / "retained-removal/acquisition",
    mapped_storage_parent / "retained-mutation/acquisition",
    state,
):
    reset_calls = [
        call for call in calls
        if call["argv"] == global_argv(reset_state) + ["system", "reset", "--force"]
    ]
    if len(reset_calls) != 1:
        fail(f"retirement did not use one bounded system-reset action: {reset_state}")

argv_write_reset_calls = [
    call for call in calls
    if call["argv"] == global_argv(
        mapped_storage_parent / "argv-write-failure/acquisition"
    ) + ["system", "reset", "--force"]
]
if argv_write_reset_calls:
    fail("argv receipt failure invoked reset")

nonreset_collision_reset_calls = [
    call for call in calls
    if call["argv"] == global_argv(nonreset_state) + ["system", "reset", "--force"]
]
if nonreset_collision_reset_calls:
    fail("prior non-reset receipt collision invoked reset")

for rejected_state in (
    mapped_storage_parent / "unsafe-receipt-root/acquisition",
    mapped_storage_parent / "unsafe-receipt-runroot/acquisition",
    mapped_storage_parent / "unsafe-retirement-child/acquisition",
):
    rejected_reset_calls = [
        call for call in calls
        if call["argv"] == global_argv(rejected_state) + ["system", "reset", "--force"]
    ]
    if rejected_reset_calls:
        fail(f"unsafe receipt destination invoked reset: {rejected_state}")

retirement_record = json.loads(
    (receipts / "storage-retirement/executor-retirement.json").read_text()
)
if retirement_record != {
    "controller_stage": "reset",
    "controller_status": 0,
    "driver": "overlay",
    "engine_attempted": True,
    "engine_receipt": "controller/executor-retirement-reset/receipt.sha256",
    "engine_receipt_sha256": digest(
        receipts / "controller/executor-retirement-reset/receipt.sha256"
    ),
    "engine_status": 0,
    "evidence": {
        "path": str(
            receipts / "storage-retirement/executor-retirement-evidence"
        ),
        "sha256": digest(work / "retained-evidence.sha256"),
    },
    "inventory_status": "complete",
    "outcome": "retired",
    "owner": owner,
    "reason": None,
    "reconciliation_required": False,
    "reset_attempted": True,
    "remaining_owned_resources": [],
    "root": str(state / "root"),
    "runroot": str(state / "runroot"),
    "schema": "io.nisavid.codiquary.podman-store-retirement/v1",
    "state": str(state),
    "store": store,
}:
    fail("successful retirement record changed")

for name, reason in (
    ("missing-evidence", "retained-evidence-missing"),
    ("changed-evidence", "retained-evidence-changed"),
    ("inside-evidence", "retained-evidence-inside-reset-target"),
    ("retention-failure", "retained-evidence-copy-failed"),
    ("evidence-read-failure", "retained-evidence-read-failed"),
):
    record = json.loads(
        (
            receipts
            / f"storage-retirement/{name}-reconciliation.json"
        ).read_text()
    )
    if (
        record["reason"] != reason
        or record["controller_stage"] != "not-started"
        or record["controller_status"] is not None
        or record["engine_attempted"] is not False
        or record["engine_status"] is not None
        or record["inventory_status"] != "not-attempted"
        or record["reset_attempted"] is not False
    ):
        fail(f"{name} reconciliation stop changed")

reset_failure = json.loads(
    (receipts / "storage-retirement/failed-retirement.json").read_text()
)
if (
    reset_failure["controller_stage"] != "reset"
    or reset_failure["controller_status"] != 37
    or reset_failure["engine_attempted"] is not True
    or reset_failure["engine_status"] != 37
    or reset_failure["inventory_status"] != "not-attempted"
    or reset_failure["remaining_owned_resources"] is not None
    or reset_failure["reason"] != "reset-failed"
    or reset_failure["reset_attempted"] is not True
):
    fail("reset failure reconciliation record changed")
inventory_failure = json.loads(
    (receipts / "storage-retirement/inventory-failure.json").read_text()
)
if (
    inventory_failure["controller_stage"] != "reset"
    or inventory_failure["controller_status"] != 0
    or inventory_failure["engine_status"] != 0
    or inventory_failure["inventory_status"] != "failed"
    or inventory_failure["remaining_owned_resources"] is not None
    or inventory_failure["reason"] != "inventory-traversal-failed"
    or inventory_failure["reset_attempted"] is not True
):
    fail("inventory failure reconciliation record changed")

conversion_failure = json.loads(
    (receipts / "storage-retirement/conversion-failure.json").read_text()
)
if (
    conversion_failure["controller_status"] != 0
    or conversion_failure["engine_status"] != 0
    or conversion_failure["inventory_status"] != "failed"
    or conversion_failure["remaining_owned_resources"] is not None
    or conversion_failure["reason"] != "inventory-conversion-failed"
):
    fail("inventory conversion failure reconciliation record changed")

for name, reason in (
    ("retained-removal", "retained-evidence-post-reset-missing"),
    ("retained-mutation", "retained-evidence-post-reset-changed"),
):
    record = json.loads((receipts / f"storage-retirement/{name}.json").read_text())
    if (
        record["controller_status"] != 0
        or record["engine_status"] != 0
        or record["inventory_status"] != "complete"
        or record["remaining_owned_resources"] != []
        or record["outcome"] != "reconciliation-required"
        or record["reason"] != reason
    ):
        fail(f"{name} post-reset reconciliation record changed")

for name, stage, attempted in (
    ("controller-preflight", "preflight", False),
    ("version-failure", "version", False),
):
    record = json.loads((receipts / f"storage-retirement/{name}.json").read_text())
    if (
        record["controller_stage"] != stage
        or record["controller_status"] != 125
        or record["engine_attempted"] is not attempted
        or record["engine_status"] is not None
        or record["reset_attempted"] is not attempted
        or record["inventory_status"] != "not-attempted"
        or record["reason"] != f"controller-{stage}-failed"
    ):
        fail(f"{name} controller-stage record changed")

case_status_rows = [line.split("\t", 1) for line in (work / "case-statuses.tsv").read_text().splitlines()]
if any(len(row) != 2 or not row[1].isdigit() for row in case_status_rows):
    fail("case status journal is malformed")
case_statuses = {name: int(value) for name, value in case_status_rows}
if len(case_statuses) != len(case_status_rows):
    fail("case status journal contains duplicate labels")

result = {
    "adaptations": adaptations,
    "case_statuses": case_statuses,
    "cases": {
        "action-failure": {"recorded_status": case_statuses["action-failure"], "receipt_complete": True},
        "changed-input": {"status": case_statuses["changed-input"], "receipt_complete": False},
        "changed-mode": {"status": case_statuses["changed-mode"], "controller_invoked": False},
        "controller-preflight-failure": {"status": case_statuses["controller-preflight"], "reset_attempted": False},
        "controller-version-failure": {"status": case_statuses["version-failure"], "reset_attempted": False},
        "controller-argv-receipt-failure": {"status": case_statuses["argv-write-failure"], "reset_attempted": False},
        "controller-preexisting-nonreset-receipt": {"status": case_statuses["preexisting-nonreset-receipt"], "prior_receipt_status": case_statuses["preexisting-nonreset-receipt-complete"], "reset_attempted": False},
        "controller-preexisting-receipt": {"status": case_statuses["preexisting-receipt"], "reset_attempted": False},
        "evidence-read-failure": {"status": case_statuses["evidence-read-failure"], "durable_stop": True},
        "inventory-conversion-failure": {"status": case_statuses["conversion-failure"], "durable_stop": True},
        "omitted-evidence": {"receipt_accepted": False},
        "post-reset-retained-mutation": {"status": case_statuses["retained-mutation"], "durable_stop": True},
        "post-reset-retained-removal": {"status": case_statuses["retained-removal"], "durable_stop": True},
        "retirement-evidence-failure": {"status": case_statuses["missing-evidence"], "controller_invoked": False},
        "retirement-evidence-changed": {"status": case_statuses["changed-evidence"], "controller_invoked": False},
        "retirement-evidence-inside-reset": {"status": case_statuses["inside-evidence"], "controller_invoked": False},
        "retirement-evidence-retention-failure": {"status": case_statuses["retention-failure"], "controller_invoked": False},
        "retirement-foreign-target": {"status": case_statuses["foreign-target"], "controller_invoked": False},
        "retirement-inventory-failure": {"status": case_statuses["inventory-failure"], "state_retained": True},
        "retirement-first-traversal-failure": {"first_status": case_statuses["inventory-first-traversal"], "second_status": case_statuses["inventory-second-traversal"], "durable_stop": True},
        "retirement-reset-failure": {"status": case_statuses["failed-retirement"], "state_retained": True},
        "retirement-success": {"status": 0, "foreign_state_retained": True},
        "store-transition-bypass": {"status": case_statuses["skipped-construction"], "controller_invoked": False},
        "successor-writer-failure": {"status": case_statuses["successor-writer"], "authenticated": False},
        "successor-mode-failure": {"status": case_statuses["successor-mode"], "authenticated": False},
        "successor-authentication-failure": {"status": case_statuses["successor-authentication"], "authenticated": False},
        "successor-final-validation-failure": {"status": case_statuses["successor-final-validation"], "durable_stop": True},
        "unsafe-parent-or-owner": {"status": case_statuses["unsafe-parent"], "controller_invoked": False},
        "unsafe-receipt-root": {"root_status": case_statuses["unsafe-receipt-root"], "runroot_status": case_statuses["unsafe-receipt-runroot"]},
        "unsafe-retirement-child": {"status": case_statuses["unsafe-retirement-child"], "durable_stop": True},
        "success": {"recorded_status": 0, "receipt_complete": True},
    },
    "adapted_controller_sha256": hashlib.sha256(controller.encode()).hexdigest(),
    "filesystem_adaptation": {
        "occurrences": storage_parent_occurrences,
        "production": "/var/tmp/codiquary-exact-target-tough",
        "synthetic": str(mapped_storage_parent),
    },
    "mutation_controls": mutation_controls,
    "common_case_evidence": common_case_evidence,
    "guide_sha256": guide_sha256,
    "process_identity_contract": "separate FIFO and live Bash PID/starttime/UID/exe receipts",
    "received_controller_sha256": received_controller_sha256,
    "retirement_contract_correspondence": retirement_contract_correspondence,
    "result": "passed",
    "retirement_contract_correspondence_scope": (
        retirement_contract_correspondence_scope
    ),
    "received_controller_form": accepted_controllers[received_controller_sha256],
    "scope": (
        "real controller gates and receipts with synthetic external executable "
        "adapters; the controller text also carries the environment-gated "
        "exact-text patches recorded in adaptations; failures are injected "
        "through the channels listed in injection_channels, which are those "
        "patches, adapter triggers, and harness mutation controls; inputs and "
        "preconditions that a lifecycle case arranges in its own fixture are "
        "part of the case, not an injection channel; the checker requires each "
        "recorded podman adapter environment to hold LC_CTYPE=C.UTF-8 and "
        "otherwise equal the controller's exact environment"
    ),
    "injection_channels": [
        "exact-text controller patches gated by SYNTHETIC_* environment "
        "variables, each recorded in adaptations",
        "the /usr/bin/python3 interposer: "
        "SYNTHETIC_SUCCESSOR_AUTHENTICATION_FAILURE=1 rewrites the successor "
        "marker before its validation, and SYNTHETIC_SUCCESSOR_WRITER_FAILURE=1 "
        "exits 73 after the marker writer succeeds",
        "the podman adapter, keyed on argv substrings: mutate-input rewrites "
        "its named input; /argv-write-failure/ with version pre-creates a "
        "read-only argv receipt; /version-failure/ with version exits 42; "
        "synthetic-failure exits 37; with reset, retirement-failure exits 37, "
        "inventory-failure sets the store root to mode 000, conversion-failure "
        "creates a non-UTF-8 name under the root, and retained-removal and "
        "retained-mutation remove or rewrite the retained evidence copy",
        "the id adapter, which reports SYNTHETIC_UID (default: the invoking "
        "user's UID); the crun, conmon, and pasta adapters only print a "
        "synthetic version",
        "harness mutation controls, each identified by its label in "
        "mutation_controls: a control applies one or more exact-text "
        "replacements to a relocated copy of the harness, and a control run "
        "without the publication matrix also has that matrix's default "
        "switched off",
    ],
}
(work / "result.json").write_text(
    json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
print(json.dumps(result, sort_keys=True))
