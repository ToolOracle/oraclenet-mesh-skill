"""Claim and secret guards for the files that ship to the registry.

Scope matters. Only the shipped skill payload is scanned. CHANGELOG.md and
reports/ legitimately quote the removed claims in order to record that they were
removed — scanning those would make the correction trip its own guard.

The matcher is negation-aware for the same reason: SKILL.md must be able to say
"never claim every response is signed" without that sentence registering as the
claim it forbids. Every check reports its hit count, so a rule that silently
stops matching anything is visible rather than passing quietly.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "oraclenet-mesh"

# Exactly the files that are published. Nothing else.
SHIPPED = (
    [SKILL_DIR / "SKILL.md"]
    + sorted((SKILL_DIR / "references").glob("*.md"))
    + sorted((SKILL_DIR / "scripts").glob("*.py"))
)

NEGATION_CUES = (
    "no ", "not ", "never", "cannot", "can't", "without", "refus", "forbid",
    "removed", "false", "avoid", "unverified", "do not", "does not", "must not",
    "stop", "unsigned", "is not",
)

# Scoped cues negate only the match they directly follow, inside the same clause
# and within SCOPED_WINDOW characters. Unlike NEGATION_CUES they never negate a
# whole line, so "send X-PAYMENT ...; the old field is ignored" is still a hit.
SCOPED_NEGATIONS = ("is ignored",)
SCOPED_WINDOW = 24
_CLAUSE_END = re.compile(r"[.;:!?]|\band\b|\bbut\b|\bor\b", re.IGNORECASE)


def scoped_negated(line: str, pattern: re.Pattern[str]) -> bool:
    """True only if EVERY match of pattern on the line is directly followed by a scoped cue."""
    matches = list(pattern.finditer(line))
    if not matches:
        return False
    for m in matches:
        tail = line[m.end(): m.end() + SCOPED_WINDOW]
        clause = _CLAUSE_END.split(tail, maxsplit=1)[0].lower()
        if not any(cue in clause for cue in SCOPED_NEGATIONS):
            return False
    return True


def is_negated(line: str, pattern: re.Pattern[str]) -> bool:
    return any(cue in line.lower() for cue in NEGATION_CUES) or scoped_negated(line, pattern)


def find_assertions(pattern: re.Pattern[str], *, negation_aware: bool = True) -> list[str]:
    """Return 'file:line: text' for every non-negated match across shipped files."""
    hits: list[str] = []
    for path in SHIPPED:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not pattern.search(line):
                continue
            if negation_aware and is_negated(line, pattern):
                continue
            hits.append(f"{path.relative_to(REPO)}:{lineno}: {line.strip()}")
    return hits


class TestMatcherIsNotVacuous(unittest.TestCase):
    """A guard that can never fire is not a guard. Prove the matcher works."""

    def test_detector_fires_on_a_synthetic_assertion(self):
        pattern = re.compile(r"official partner", re.IGNORECASE)
        sample = "OracleNet is an official partner of ExampleCorp."
        self.assertTrue(pattern.search(sample))
        self.assertFalse(
            any(cue in sample.lower() for cue in NEGATION_CUES),
            "synthetic assertion was wrongly treated as negated",
        )

    def test_detector_ignores_a_synthetic_negation(self):
        sample = "No official partnership or affiliation with any agent platform."
        self.assertTrue(any(cue in sample.lower() for cue in NEGATION_CUES))

    def test_shipped_file_set_is_populated(self):
        self.assertGreaterEqual(len(SHIPPED), 6, f"shipped file set looks wrong: {SHIPPED}")
        for path in SHIPPED:
            self.assertTrue(path.is_file(), f"shipped file missing: {path}")


class TestRemovedClaims(unittest.TestCase):
    """Claims that were false or unsupported at the v3 baseline."""

    def test_no_hardcoded_catalog_size(self):
        hits = find_assertions(
            re.compile(r"\b\d{2,4}[- ]oracle\b|\b\d{2,4}\s+oracles\b|\b\d{2,4}[- ]tool\s+catalog\b", re.IGNORECASE),
            negation_aware=False,
        )
        self.assertEqual(hits, [], f"{len(hits)} hardcoded catalog-size claim(s): {hits}")

    def test_no_hardcoded_tool_count(self):
        hits = find_assertions(
            re.compile(r"\b(?:twenty|20)\s+(?:top-level\s+)?(?:quantum_\*\s+)?tools?\b", re.IGNORECASE),
            negation_aware=False,
        )
        self.assertEqual(hits, [], f"{len(hits)} hardcoded tool-count claim(s): {hits}")

    def test_no_latency_guarantee(self):
        hits = find_assertions(
            re.compile(r"(?:within|in|under|~)\s*<?\s*\d+\s*(?:ms|milliseconds)\b", re.IGNORECASE),
            negation_aware=False,
        )
        self.assertEqual(hits, [], f"{len(hits)} latency claim(s): {hits}")

    def test_no_stale_issuer_claim(self):
        hits = find_assertions(
            re.compile(r"issuer key is planned|planned but not yet deployed|dedicated .{0,40}not yet deployed", re.IGNORECASE),
            negation_aware=False,
        )
        self.assertEqual(hits, [], f"{len(hits)} stale issuer-state claim(s): {hits}")

    def test_no_headline_price_guarantee(self):
        hits = find_assertions(
            re.compile(r"(?:common baseline|baseline)\s+is\s+\$?0?\.\d+|costs?\s+\$0\.01\s+per\s+call", re.IGNORECASE),
        )
        self.assertEqual(hits, [], f"{len(hits)} headline-price claim(s): {hits}")

    def test_no_welcome_bonus_promise(self):
        hits = find_assertions(
            re.compile(r"grants?\s+a\s+.{0,20}welcome\s+credit|welcome\s+bonus\s+is\s+(?:granted|available)", re.IGNORECASE),
        )
        self.assertEqual(hits, [], f"{len(hits)} welcome-bonus promise(s): {hits}")


class TestForbiddenClaims(unittest.TestCase):
    """Claims that must never appear, in this or any future version."""

    def test_no_partnership_claim(self):
        hits = find_assertions(
            re.compile(
                r"(?:official\s+)?partner(?:ship|ed)?\s+(?:with|of)\s+"
                r"(?:openclaw|ironclaw|hermes|near|anthropic|clawhub)",
                re.IGNORECASE,
            ),
        )
        self.assertEqual(hits, [], f"{len(hits)} partnership claim(s): {hits}")

    def test_no_blanket_signature_claim(self):
        hits = find_assertions(
            re.compile(r"(?:all|every)\s+(?:\w+\s+){0,3}responses?\s+(?:are|is)\s+signed", re.IGNORECASE),
        )
        self.assertEqual(hits, [], f"{len(hits)} blanket signature claim(s): {hits}")

    def test_no_regulatory_certification_claim(self):
        hits = find_assertions(
            re.compile(r"\b(?:is\s+certified|regulator[- ]approved|regulatory\s+certification|officially\s+audited)\b", re.IGNORECASE),
        )
        self.assertEqual(hits, [], f"{len(hits)} certification claim(s): {hits}")

    def test_no_financial_or_legal_advice_claim(self):
        hits = find_assertions(
            re.compile(r"\b(?:provides|offers|gives)\s+(?:investment|legal|compliance|tax)\s+advice\b", re.IGNORECASE),
        )
        self.assertEqual(hits, [], f"{len(hits)} advice claim(s): {hits}")


MARKDOWN = [p for p in SHIPPED if p.suffix == ".md"]


def find_in(paths, pattern: re.Pattern[str], *, negation_aware: bool = True) -> list[str]:
    hits: list[str] = []
    for path in paths:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not pattern.search(line):
                continue
            if negation_aware and is_negated(line, pattern):
                continue
            hits.append(f"{path.relative_to(REPO)}:{lineno}: {line.strip()}")
    return hits


class TestCommercialSurface(unittest.TestCase):
    """Only FREE or PAID; only what is actually for sale; x402 v2 only."""

    def test_no_legacy_v1_paid_route_is_advertised(self):
        hits = find_in(MARKDOWN, re.compile(r"/x402/"))
        self.assertEqual(hits, [], f"legacy /x402/ route presented as usable: {hits}")

    def test_no_units_credits_or_rewards(self):
        hits = find_in(SHIPPED, re.compile(r"usage units|\bcredits?\b|rewards?\.json|\brewards\b", re.IGNORECASE),
                       negation_aware=False)
        self.assertEqual(hits, [], f"units/credits/rewards wording: {hits}")

    def test_held_product_is_not_advertised(self):
        """compliance_preflight is on HOLD: it must not appear as purchasable."""
        hits = find_in(SHIPPED, re.compile(r"compliance_preflight", re.IGNORECASE), negation_aware=False)
        self.assertEqual(hits, [], f"held product named: {hits}")

    def test_v2_payment_header_is_named_and_v1_header_only_negated(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("PAYMENT-SIGNATURE", text)
        hits = find_in(MARKDOWN, re.compile(r"X-PAYMENT"))
        self.assertEqual(hits, [], f"legacy X-PAYMENT header presented as usable: {hits}")

    def test_shipped_urls_stay_inside_the_network_scope(self):
        allowed = {"tooloracle.io", "feedoracle.io", "github.com"}
        hosts = set()
        for path in SHIPPED:
            for host in re.findall(r"https?://(?:[^/@\s]*@)?([A-Za-z0-9.\-]+)", path.read_text(encoding="utf-8")):
                hosts.add(host.lower())
        self.assertLessEqual(hosts, allowed, f"out-of-scope host(s): {sorted(hosts - allowed)}")


class TestNoSecrets(unittest.TestCase):
    """No credential material may ship, in any form."""

    PATTERNS = (
        ("PEM private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
        ("GitHub PAT", re.compile(r"\b(?:ghp_|gho_|ghu_|ghs_|github_pat_)[A-Za-z0-9_]{20,}")),
        ("registry token", re.compile(r"\bclh_[A-Za-z0-9_\-]{20,}")),
        ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
        ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
        ("Slack token", re.compile(r"\bxox[bpsa]-[A-Za-z0-9-]{10,}")),
        ("hex secret", re.compile(r"(?<![\w/])(?:0x)?[0-9a-fA-F]{64}(?![\w/])")),
    )

    def test_no_secret_material_in_shipped_files(self):
        findings = []
        for label, pattern in self.PATTERNS:
            for path in SHIPPED:
                for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if pattern.search(line):
                        findings.append(f"{label} at {path.relative_to(REPO)}:{lineno}")
        self.assertEqual(findings, [], f"{len(findings)} secret finding(s): {findings}")

    def test_secret_patterns_actually_match_samples(self):
        """Guard against a typo turning a secret rule into a no-op."""
        samples = {
            "PEM private key": "-----BEGIN RSA PRIVATE KEY-----",
            "GitHub PAT": "ghp_" + "a" * 36,
            "registry token": "clh_" + "b" * 40,
            "OpenAI-style key": "sk-" + "c" * 32,
            "AWS access key": "AKIA" + "D" * 16,
            "Slack token": "xoxb-" + "f" * 24,
            "hex secret": "0x" + "e" * 64,
        }
        for label, pattern in self.PATTERNS:
            self.assertRegex(samples[label], pattern, f"rule {label!r} no longer matches its own sample")


class TestNoInternalPaths(unittest.TestCase):
    def test_no_absolute_internal_paths(self):
        pattern = re.compile(r"(?:/root/|/home/[a-z]\w*/|[A-Z]:\\Users\\|/Users/[a-z]\w*/)")
        findings = []
        for path in SHIPPED + [REPO / "README.md", REPO / "CHANGELOG.md"]:
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    findings.append(f"{path.relative_to(REPO)}:{lineno}: {line.strip()}")
        self.assertEqual(findings, [], f"{len(findings)} internal path leak(s): {findings}")


class TestNoAutomaticPayment(unittest.TestCase):
    """The shipped scripts must have no way to spend money."""

    def test_scripts_never_send_a_payment_header(self):
        pattern = re.compile(r"X-PAYMENT|x_payment|xpayment|PAYMENT-SIGNATURE", re.IGNORECASE)
        findings = []
        for script in (SKILL_DIR / "scripts").glob("*.py"):
            for lineno, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    findings.append(f"{script.name}:{lineno}: {line.strip()}")
        self.assertEqual(findings, [], f"payment header present in shipped script(s): {findings}")

    def test_scripts_never_load_key_material(self):
        """Assignment or lookup of key material, not mere mention.

        route.py names 'PRIVATE KEY' inside a detection pattern precisely so it
        can refuse to transmit one. A substring rule would flag the guard as the
        thing it guards against, so match the act of loading a secret instead.
        """
        pattern = re.compile(
            r"(?:private_key|privkey|mnemonic|seed_phrase|wallet_key|secret_key)\s*=(?!=)"
            r"|getenv\s*\(|environ\s*[\[.(]",
            re.IGNORECASE,
        )
        findings = []
        for script in (SKILL_DIR / "scripts").glob("*.py"):
            for lineno, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    findings.append(f"{script.name}:{lineno}: {line.strip()}")
        self.assertEqual(findings, [], f"key material loaded: {findings}")

    def test_scripts_perform_no_file_or_process_io(self):
        """A script that cannot open a file or spawn a process cannot exfiltrate one."""
        pattern = re.compile(r"\bopen\s*\(|\bsubprocess\b|\bos\.system\b|\bsocket\.|\beval\s*\(|\bexec\s*\(")
        findings = []
        for script in (SKILL_DIR / "scripts").glob("*.py"):
            for lineno, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    findings.append(f"{script.name}:{lineno}: {line.strip()}")
        self.assertEqual(findings, [], f"unexpected file/process IO: {findings}")

    def test_key_material_rule_matches_its_own_sample(self):
        """Positive control: the rule must fire on a real load, or it proves nothing."""
        pattern = re.compile(
            r"(?:private_key|privkey|mnemonic|seed_phrase|wallet_key|secret_key)\s*=(?!=)"
            r"|getenv\s*\(|environ\s*[\[.(]",
            re.IGNORECASE,
        )
        for sample in ('private_key = "abc"', 'os.getenv("WALLET")', 'os.environ["KEY"]'):
            self.assertRegex(sample, pattern, f"rule no longer matches {sample!r}")
        self.assertNotRegex('("PEM private key block", re.compile(r"BEGIN PRIVATE KEY"))', pattern)

    def test_documentation_states_the_free_first_rule(self):
        """Positive control: the safety rule must be present, not merely unviolated."""
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").lower()
        self.assertIn("free discovery first", text)
        self.assertIn("no silent payment", text)


if __name__ == "__main__":
    unittest.main()
