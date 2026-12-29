"""Tests for compose_lint. Run: python -m unittest -v (from mcp-server/)."""

import glob
import os
import unittest

from compose_lint import format_report, lint_compose

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GOOD = """
services:
  web:
    image: nginx:1.27.3
    restart: unless-stopped
    mem_limit: 256m
    cpus: 0.5
    pids_limit: 100
    read_only: true
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    logging:
      driver: json-file
      options: {max-size: "10m", max-file: "3"}
    healthcheck:
      test: ["CMD", "true"]
"""


def service(extra="", drop=()):
    """GOOD with lines removed (by key prefix) and extra lines appended."""
    lines = [
        ln for ln in GOOD.split("\n") if not any(ln.strip().startswith(d) for d in drop)
    ]
    return "\n".join(lines) + extra


def issues(text):
    return lint_compose(text)[0]


def advisories(text):
    return lint_compose(text)[1]


class PerService(unittest.TestCase):
    def test_good_service_is_clean(self):
        found, adv, count = lint_compose(GOOD)
        self.assertEqual((found, adv, count), ([], [], 1))

    def test_second_service_is_checked(self):
        found = issues(GOOD + "  bare:\n    image: redis:7.4.9\n")
        self.assertTrue(found)
        self.assertTrue(all(f.startswith("bare: ") for f in found))
        for word in ("restart", "mem_limit", "cpus", "pids_limit", "log", "cap_drop", "no-new"):
            self.assertTrue(any(word in f for f in found), word)

    def test_comment_does_not_satisfy_a_check(self):
        text = service("    # cap_drop: [ALL] removed\n", drop=("cap_drop",))
        self.assertTrue(any("cap_drop" in f for f in issues(text)))

    def test_each_missing_control_is_an_issue(self):
        for key, word in [
            ("restart", "restart"),
            ("mem_limit", "mem_limit"),
            ("cpus", "cpus"),
            ("pids_limit", "pids_limit"),
            ("cap_drop", "cap_drop"),
            ("security_opt", "no-new-privileges"),
        ]:
            found = issues(service(drop=(key,)))
            self.assertEqual(len(found), 1, (key, found))
            self.assertIn(word, found[0])

    def test_logging_without_max_size(self):
        text = service(drop=("options",))
        self.assertTrue(any("max-size" in f for f in issues(text)))

    def test_deploy_limits_count(self):
        text = service(
            "    deploy:\n      resources:\n        limits: {memory: 1g, cpus: '1', pids: 50}\n",
            drop=("mem_limit", "cpus", "pids_limit"),
        )
        self.assertEqual(issues(text), [])

    def test_anchor_merge_is_resolved(self):
        text = (
            "x-sec: &sec\n  cap_drop: [ALL]\n  security_opt: ['no-new-privileges:true']\n"
            + service("    <<: *sec\n", drop=("cap_drop", "security_opt"))
        )
        self.assertEqual(issues(text), [])


class ImagePins(unittest.TestCase):
    def pin(self, image):
        return issues(GOOD.replace("nginx:1.27.3", image))

    def test_flagged(self):
        for image in ("nginx", "nginx:latest", '"nginx:latest"', "localhost:5000/app",
                      "ghcr.io/org/app", "ghcr.io/org/app:latest"):
            self.assertEqual(len(self.pin(image)), 1, image)

    def test_accepted(self):
        for image in ("nginx:1.27", "localhost:5000/app:1.2", "nginx@sha256:abc",
                      "nginx:${TAG}", "ghcr.io/org/app:v1.2.0"):
            self.assertEqual(self.pin(image), [], image)


class Secrets(unittest.TestCase):
    def test_literal_is_an_issue(self):
        for env in ("      DB_PASSWORD: abc\n", "      - API_KEY=abc123\n"):
            found = issues(service("    environment:\n" + env))
            self.assertEqual(len(found), 1, env)
            self.assertNotIn("abc", found[0])  # never echo the value

    def test_file_and_secret_path_are_clean(self):
        env = "      DB_PASSWORD_FILE: /run/secrets/db\n      GF_ADMIN_PASSWORD__FILE: /run/secrets/g\n"
        found, adv, _ = lint_compose(service("    environment:\n" + env))
        self.assertEqual((found, adv), ([], []))

    def test_interpolated_is_an_advisory(self):
        text = service("    environment:\n      DB_PASSWORD: ${DB_PASSWORD}\n")
        self.assertEqual(issues(text), [])
        self.assertTrue(any("DB_PASSWORD" in a for a in advisories(text)))


class Exceptions(unittest.TestCase):
    def test_privileged_is_an_advisory_not_a_cap_drop_issue(self):
        text = service("    privileged: true\n", drop=("cap_drop",))
        self.assertEqual(issues(text), [])
        self.assertTrue(any("privileged" in a for a in advisories(text)))

    def test_exception_comment_downgrades_hardening_only(self):
        text = service("    # EXCEPTION: entrypoint drops privileges itself\n",
                       drop=("security_opt", "mem_limit"))
        found, adv, _ = lint_compose(text)
        self.assertEqual(len(found), 1)
        self.assertIn("mem_limit", found[0])
        self.assertTrue(any("no-new-privileges" in a for a in adv))

    def test_exception_comment_is_scoped_to_its_service(self):
        text = service("    # EXCEPTION: documented\n") + "\n  other:\n    image: a:1\n"
        self.assertTrue(any(f.startswith("other: ") and "cap_drop" in f for f in issues(text)))


class Advisories(unittest.TestCase):
    def test_where_possible_items(self):
        text = service("    container_name: web\n    ports: ['0.0.0.0:80:80']\n",
                       drop=("read_only", "healthcheck", "test:"))
        found, adv, _ = lint_compose(text)
        self.assertEqual(found, [])
        for word in ("healthcheck", "writable", "container_name", "0.0.0.0"):
            self.assertTrue(any(word in a for a in adv), word)

    def test_plain_port_is_not_flagged(self):
        self.assertEqual(advisories(service("    ports: ['8080:80']\n")), [])


class DocumentLevel(unittest.TestCase):
    def test_version_key(self):
        self.assertTrue(any("version" in f for f in issues("version: '3.8'\n" + GOOD)))

    def test_snippet_mode(self):
        found, _, count = lint_compose("    environment:\n      - POSTGRES_PASSWORD=hunter2\n")
        self.assertIsNone(count)
        self.assertEqual(len(found), 1)
        self.assertIn("Snippet mode", format_report(found, [], count))

    def test_invalid_yaml_does_not_raise(self):
        self.assertIsNone(lint_compose("services:\n  a: [unclosed\n")[2])

    def test_report_prefixes(self):
        self.assertTrue(format_report([], [], 1).startswith("No issues found"))
        self.assertTrue(format_report(["a: x"], [], 1).startswith("Issues found:"))


class RepoFiles(unittest.TestCase):
    """Every compose file the guide ships must pass its own linter."""

    def test_repo_compose_files_have_no_issues(self):
        files = [os.path.join(REPO, "docker-compose.yml")]
        files += glob.glob(os.path.join(REPO, "*", "docker-compose.yml"))
        files += glob.glob(os.path.join(REPO, "recipes", "*", "docker-compose.yml"))
        self.assertGreaterEqual(len(files), 6)
        for path in files:
            with open(path, encoding="utf-8") as handle:
                found, _, count = lint_compose(handle.read())
            self.assertEqual(found, [], path)
            self.assertGreaterEqual(count, 1, path)


if __name__ == "__main__":
    unittest.main()
