"""Package contract: structure, frontmatter, and version consistency.

Offline only. No network access, no payment, no external dependency beyond
PyYAML, which is a test-time dependency — the shipped scripts are standard
library only.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "oraclenet-mesh"
SKILL_MD = SKILL_DIR / "SKILL.md"

EXPECTED_VERSION = "3.2.1"  # SKILL.md frontmatter, README, CHANGELOG
SCRIPT_VERSION = "3.1.1"  # route.py / smoke_test.py __version__ and curl client marker (unchanged since 3.1.1)
PUBLISHED_BASELINE = "3.2.0"  # registry version preceding this release
EXPECTED_SLUG = "oraclenet-mesh"

REQUIRED_FILES = (
    REPO / "README.md",
    REPO / "CHANGELOG.md",
    REPO / "LICENSE",
    SKILL_MD,
    SKILL_DIR / "scripts" / "route.py",
    SKILL_DIR / "scripts" / "smoke_test.py",
    SKILL_DIR / "references" / "route-recipes.md",
    SKILL_DIR / "references" / "verification.md",
    SKILL_DIR / "references" / "x402-safety.md",
)


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (frontmatter_yaml, body). Raises AssertionError if malformed."""
    if not text.startswith("---\n"):
        raise AssertionError("SKILL.md does not start with a '---' frontmatter fence")
    end = text.find("\n---\n", 3)
    if end == -1:
        raise AssertionError("SKILL.md frontmatter is not terminated by '---'")
    return text[4:end], text[end + 5:]


class TestRequiredFiles(unittest.TestCase):
    def test_all_required_files_exist(self):
        missing = [str(p.relative_to(REPO)) for p in REQUIRED_FILES if not p.is_file()]
        self.assertEqual(missing, [], f"missing required file(s): {missing}")

    def test_no_stray_python_outside_scripts(self):
        """Skill payload must not smuggle executable code outside scripts/."""
        stray = [
            str(p.relative_to(REPO))
            for p in SKILL_DIR.rglob("*.py")
            if p.parent != SKILL_DIR / "scripts"
        ]
        self.assertEqual(stray, [], f"unexpected python outside scripts/: {stray}")

    def test_scripts_are_standard_library_only(self):
        """The shipped scripts must not import third-party packages."""
        allowed = {
            "__future__", "argparse", "json", "re", "sys", "time", "urllib",
            "pathlib", "typing", "os", "dataclasses", "route",
        }
        pattern = re.compile(r"^\s*(?:from|import)\s+([a-zA-Z_][\w.]*)", re.MULTILINE)
        for script in (SKILL_DIR / "scripts").glob("*.py"):
            for match in pattern.finditer(script.read_text(encoding="utf-8")):
                root = match.group(1).split(".")[0]
                self.assertIn(
                    root, allowed,
                    f"{script.name} imports non-stdlib module {root!r}",
                )


class TestFrontmatter(unittest.TestCase):
    def setUp(self):
        self.raw, self.body = split_frontmatter(SKILL_MD.read_text(encoding="utf-8"))
        self.fm = yaml.safe_load(self.raw)

    def test_frontmatter_parses_to_mapping(self):
        self.assertIsInstance(self.fm, dict, "frontmatter did not parse to a mapping")

    def test_required_keys_present(self):
        for key in ("name", "description", "version", "tags", "license"):
            self.assertIn(key, self.fm, f"frontmatter is missing {key!r}")

    def test_name_matches_slug(self):
        self.assertEqual(self.fm["name"], EXPECTED_SLUG)

    def test_version_is_expected(self):
        self.assertEqual(str(self.fm["version"]), EXPECTED_VERSION)

    def test_tags_are_unique_lowercase_strings(self):
        tags = self.fm["tags"]
        self.assertIsInstance(tags, list)
        self.assertGreaterEqual(len(tags), 1)
        self.assertLessEqual(len(tags), 10, "more than 10 tags")
        self.assertEqual(len(tags), len(set(tags)), f"duplicate tags: {tags}")
        for tag in tags:
            self.assertIsInstance(tag, str)
            self.assertRegex(tag, r"^[a-z0-9]+(?:-[a-z0-9]+)*$", f"malformed tag {tag!r}")

    def test_description_mentions_the_benefit_not_only_architecture(self):
        """v3 leads with the user benefit; guard against regressing to architecture-first."""
        description = self.fm["description"].lower()
        self.assertTrue(
            any(word in description for word in ("live", "current", "cutoff")),
            "description no longer leads with the live-data benefit",
        )

    def test_openclaw_runtime_metadata_is_declared(self):
        openclaw = (self.fm.get("metadata") or {}).get("openclaw")
        self.assertIsInstance(openclaw, dict, "metadata.openclaw missing")
        any_bins = (openclaw.get("requires") or {}).get("anyBins")
        self.assertEqual(sorted(any_bins or []), ["curl", "python3"])
        self.assertNotIn("env", openclaw.get("requires") or {}, "the skill needs no environment variables")

    def test_only_standard_metadata_keys(self):
        """Non-standard keys (identity, entry_points, mcp, compatibility) are gone."""
        self.assertEqual(sorted((self.fm.get("metadata") or {}).keys()), ["openclaw"])
        self.assertNotIn("category", self.fm)

    def test_no_verified_platform_self_claim(self):
        self.assertNotRegex(self.raw, r"(?im)^\s*verified\s*:", "frontmatter self-claims verification")

    def test_body_declares_the_network_scope(self):
        self.assertIn("## Network scope and data sent", self.body)
        for needle in ("https://tooloracle.io/handshake", "Never follow a redirect", "feedoracle.io"):
            self.assertIn(needle, self.body)

    def test_script_commands_use_basedir(self):
        """Agents run commands from an unknown cwd; bundled scripts need {baseDir}."""
        offenders = []
        for path in [SKILL_MD, *sorted((SKILL_DIR / "references").glob("*.md"))]:
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"python3?\s+\S*scripts/", line) and "{baseDir}/scripts/" not in line:
                    offenders.append(f"{path.name}:{lineno}")
        self.assertEqual(offenders, [], f"relative script path(s): {offenders}")

    def test_body_is_not_empty(self):
        self.assertGreater(len(self.body.strip()), 500, "SKILL.md body is suspiciously short")


class TestVersionConsistency(unittest.TestCase):
    def test_scripts_declare_the_same_version(self):
        for name in ("route.py", "smoke_test.py"):
            text = (SKILL_DIR / "scripts" / name).read_text(encoding="utf-8")
            match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
            self.assertIsNotNone(match, f"{name} has no __version__")
            self.assertEqual(match.group(1), SCRIPT_VERSION, f"{name} version mismatch")

    def test_readme_and_changelog_carry_the_version(self):
        self.assertIn(EXPECTED_VERSION, (REPO / "README.md").read_text(encoding="utf-8"))
        changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## [{EXPECTED_VERSION}]", changelog, "CHANGELOG has no entry for this version")

    def test_version_is_higher_than_published_baseline(self):
        """The release must outrank the latest version already on the registry."""
        def parse(v):
            return tuple(int(part) for part in v.split("."))
        self.assertGreater(parse(EXPECTED_VERSION), parse(PUBLISHED_BASELINE))
        self.assertGreater(parse(EXPECTED_VERSION), parse("2.1.0"))

    def test_user_agent_and_client_marker_carry_the_version(self):
        text = (SKILL_DIR / "scripts" / "route.py").read_text(encoding="utf-8")
        self.assertIn('CLIENT_ID = f"oraclenet-mesh-skill/{__version__}"', text)
        for path in [SKILL_MD, *sorted((SKILL_DIR / "references").glob("*.md"))]:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.lstrip().startswith("curl "):
                    self.assertIn(f'-A "oraclenet-mesh-skill/{SCRIPT_VERSION} (curl)"', line,
                                  f"curl example without client marker in {path.name}")


class TestInstallCommands(unittest.TestCase):
    def test_registry_install_command_uses_the_real_slug(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"clawhub install {EXPECTED_SLUG}", readme)

    def test_no_unverified_runtime_install_commands(self):
        """Commands for runtimes that could not be exercised must not be presented as verified."""
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        for forbidden in ("hermes skills tap", "hermes skills install", "ironclaw mcp add", "hermes mcp add"):
            self.assertNotIn(forbidden, readme, f"README still advertises unverified command: {forbidden!r}")

    def test_script_paths_in_docs_resolve(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        for rel in re.findall(r"skills/oraclenet-mesh/scripts/(\w+\.py)", readme):
            self.assertTrue((SKILL_DIR / "scripts" / rel).is_file(), f"README references missing script {rel}")


class TestMarkdownLinks(unittest.TestCase):
    """Relative links only — remote URLs are not fetched here."""

    def test_relative_links_resolve(self):
        broken = []
        for md in list(REPO.glob("*.md")) + list(SKILL_DIR.rglob("*.md")):
            for target in re.findall(r"\[[^\]]+\]\(([^)#:]+)\)", md.read_text(encoding="utf-8")):
                if target.startswith(("http", "mailto", "#", "/")):
                    continue
                if not (md.parent / target).exists():
                    broken.append(f"{md.relative_to(REPO)} -> {target}")
        self.assertEqual(broken, [], f"broken relative link(s): {broken}")


class TestRegistryPackageShape(unittest.TestCase):
    """What the registry will receive must match what this repo declares."""

    def test_skill_dir_contains_only_expected_top_level_entries(self):
        entries = sorted(
            p.name for p in SKILL_DIR.iterdir()
            if not p.name.startswith(".") and p.name != "__pycache__"
        )
        self.assertEqual(
            entries,
            ["SKILL.md", "references", "scripts"],
            f"unexpected package contents: {entries}",
        )

    def test_no_hand_written_generated_artifacts(self):
        """skill-card.md is generated by the registry (`clawhub skill verify --card`).

        The publish CLI drops it from the upload, so a hand-written copy here
        would be silently ignored and would drift from the real card.
        """
        self.assertFalse(
            (SKILL_DIR / "skill-card.md").exists(),
            "skill-card.md is a generated artifact and must not be committed",
        )

    def test_bundled_file_table_matches_disk(self):
        """The 'Bundled files' table in SKILL.md must not list files that do not exist."""
        text = SKILL_MD.read_text(encoding="utf-8")
        for rel in re.findall(r"`((?:scripts|references)/[\w./-]+)`", text):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"SKILL.md references missing file {rel}")

    def test_no_json_syntax_errors_in_fenced_json_blocks(self):
        """Every ```json block that is meant to be literal JSON must parse."""
        for md in [SKILL_MD] + list((SKILL_DIR / "references").glob("*.md")):
            for block in re.findall(r"```json\n(.*?)```", md.read_text(encoding="utf-8"), re.DOTALL):
                if "..." in block or "|" in block:
                    continue  # illustrative, not literal
                try:
                    json.loads(block)
                except json.JSONDecodeError as exc:
                    self.fail(f"invalid JSON block in {md.name}: {exc}")


if __name__ == "__main__":
    unittest.main()
