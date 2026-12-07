"""Keep the pull-request and `main`-branch copies of the gates' work jobs equal.

`pull-request-ci.yml` runs every required gate for pull requests. The
`main`-branch workflows run the same work on `main`. The pin policy forbids
local reusable workflows, so each gate's work job listed in COPIES exists
twice. This test fails when a copy's job definition differs in anything but
its display name and where its permissions are declared, or when the
permissions the job receives differ: its own block, or else its workflow's.
Workflow-level `env`, `defaults`, and `concurrency` are not compared.
"""

import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
PULL_REQUEST = "pull-request-ci.yml"
COPIES = {
    "cocogitto.yml": "conventional-commits",
    "codeql.yml": "analyze",
    "repository-policy.yml": "repository-policy",
    "rust-build.yml": "build",
}
ALLOWED_DIFFERENCES = {"name"}


def workflow(filename):
    with open(WORKFLOWS / filename, encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def comparable(document, job_id):
    job = document["jobs"][job_id]
    result = {key: value for key, value in job.items() if key not in ALLOWED_DIFFERENCES}
    result["permissions"] = job.get("permissions", document.get("permissions"))
    return result


class WorkflowCopiesTest(unittest.TestCase):
    def test_push_copies_match_pull_request_jobs(self):
        pull_request = workflow(PULL_REQUEST)
        for filename, job_id in COPIES.items():
            with self.subTest(workflow=filename, job=job_id):
                self.assertIn(job_id, pull_request["jobs"])
                self.assertEqual(
                    comparable(workflow(filename), job_id),
                    comparable(pull_request, job_id),
                    f"{filename} job {job_id!r} differs from {PULL_REQUEST}",
                )


if __name__ == "__main__":
    unittest.main()
