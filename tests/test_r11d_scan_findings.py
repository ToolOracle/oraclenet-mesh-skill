"""R11D regression tests for the ClawHub scan findings against 3.1.0.

SQP-2  quote requests must disclose that their body is transmitted
LP3    the tool / permission scope is declared truthfully and least-privilege
E1     external transmissions are documented (purpose, destination, data) and the
       handshake has a single guarded path (route.py)

Offline; reads only the shipped files.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO / "skills" / "oraclenet-mesh"
SKILL_MD = SKILL_DIR / "SKILL.md"
MARKDOWN = [SKILL_MD] + sorted((SKILL_DIR / "references").glob("*.md"))
TEXT = {p.name: p.read_text(encoding="utf-8") for p in MARKDOWN}
RAW = TEXT["SKILL.md"]
FM = yaml.safe_load(re.match(r"^---\n(.*?)\n---\n", RAW, re.S).group(1))
BODY = re.sub(r"^---\n.*?\n---\n", "", RAW, count=1, flags=re.S)
SCRIPTS = {p.name: p.read_text(encoding="utf-8") for p in (SKILL_DIR / "scripts").glob("*.py")}

QUOTE_ACTION = re.compile(
    r"unpaid\s+(?:`?POST|quote)|quote request|collect the 402|"
    r"POST[^\n]{0,80}without[^\n]{0,20}payment header|unpaid POST",
    re.IGNORECASE,
)
DISCLOSURE = re.compile(r"transmit", re.IGNORECASE)
# Blocks that ARE the disclosure or point to it (pre-existing markers).
EXEMPT_MARKERS = ("§2a", "Price preview and quote requests")
# 3.2.1: exact published sentences explaining that a GET discovery document is not
# the quote. Only these sentences are removed before the check; any other quote
# instruction in the same block is still evaluated.
EXEMPT_SENTENCES = (
    "**This is a discovery document, not the quote for a payment.**",
    "For a payment, use the requirements in the `PAYMENT-REQUIRED` header of the unpaid `POST`:",
)


def quote_offender(b: str) -> bool:
    for s in EXEMPT_SENTENCES:
        b = b.replace(s, " ")
    prohibition = re.match(r"(?:- |\d+\.\s)?\*{0,2}Never\b", b)
    return bool(QUOTE_ACTION.search(b)) and not prohibition and not DISCLOSURE.search(b) \
        and not any(m in b for m in EXEMPT_MARKERS)


def blocks(text: str):
    """Paragraphs, list items and table rows: the unit a reader sees together."""
    out, cur = [], []
    for line in text.splitlines():
        starts_new = (not line.strip()) or line.lstrip().startswith(("|", "- ", "* ")) or re.match(r"\s*\d+\.\s", line)
        if starts_new and cur:
            out.append(" ".join(cur)); cur = []
        if line.strip():
            cur.append(line.strip())
            if line.lstrip().startswith("|"):
                out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


class TestSQP2QuoteDisclosure(unittest.TestCase):
    def test_matcher_is_not_vacuous(self):
        hits = [b for t in TEXT.values() for b in blocks(t) if QUOTE_ACTION.search(b)]
        self.assertGreaterEqual(len(hits), 6, f"quote matcher found too little: {len(hits)}")
        self.assertTrue(QUOTE_ACTION.search("POST the input without any payment header"))
        self.assertFalse(DISCLOSURE.search("A 402 costs nothing."))

    @staticmethod
    def _outside_canonical_rules(name, text):
        """The two canonical disclosure sections are the disclosure itself; every
        other mention of a quote request must carry or point to the disclosure."""
        if name == "SKILL.md":
            head, rest = text.split("### Price preview and quote requests", 1)
            return head + "\nThe flow:" + rest.split("\nThe flow:", 1)[1]
        if name == "x402-safety.md":
            head, rest = text.split("## 2a.", 1)
            return head + "\n## " + rest.split("\n## ", 1)[1]
        return text

    def test_every_quote_instruction_discloses_transmission(self):
        offenders = []
        for name, text in TEXT.items():
            for b in blocks(self._outside_canonical_rules(name, text)):
                if quote_offender(b):
                    offenders.append(f"{name}: {b[:140]}")
        self.assertEqual(offenders, [], "quote instruction(s) without a disclosure statement:\n" + "\n".join(offenders))

    def test_no_free_means_no_disclosure_wording(self):
        bad = re.compile(r"402 costs nothing|costs nothing\.?\s*Read|is still free|quote[^.]{0,40}costs nothing", re.IGNORECASE)
        for name, text in TEXT.items():
            self.assertEqual(bad.findall(text), [], name)

    def test_canonical_rule_has_all_elements(self):
        sec = TEXT["x402-safety.md"].split("## 2a.", 1)[1].split("\n## ", 1)[0]
        for needle in ("Local price preview", "No task data is transmitted", "External quote request",
                       "**Transmitted:**", "**Recipient:**", "**Purpose:**", "**Never include:**",
                       "**Authorisation:**", "documented input fields", "ask the principal before"):
            self.assertIn(needle, sec)

    def test_skill_md_contrasts_preview_and_quote(self):
        self.assertIn("### Price preview and quote requests", BODY)
        sec = BODY.split("### Price preview and quote requests", 1)[1].split("\nThe flow:", 1)[0]
        for needle in ("| Local price preview | External quote request |", "What is transmitted", "Recipient",
                       "Purpose", "Preview first.", "Minimal quote body.", "Never in a quote request:",
                       "Authorisation before sensitive or unexpected disclosure.",
                       "Not being charged never means that no data is shared."):
            self.assertIn(needle, sec)

    def test_network_scope_row_for_v2_discloses(self):
        row = next(l for l in BODY.splitlines() if l.startswith("| `https://tooloracle.io/v2/<route>`"))
        self.assertIn("transmitted even for an unpaid quote request", row)
        self.assertIn("only the documented input fields", row)

    def test_flow_step_one_previews_first(self):
        flow = BODY.split("The flow:", 1)[1].split("Full rules", 1)[0]
        first = flow.split("\n2.", 1)[0]
        self.assertIn("Preview the price from `/.well-known/x402`", first)
        self.assertIn("transmits that input to\n   ToolOracle", first)

    def test_recipes_7_and_8(self):
        r = TEXT["route-recipes.md"]
        r7 = r.split("## 7.", 1)[1].split("## 8.", 1)[0]
        r8 = r.split("## 8.", 1)[1].split("\n## ", 1)[0]
        self.assertIn("**local price preview**", r7)
        self.assertIn("the request body is transmitted to ToolOracle", r7)
        self.assertIn("**local price preview**", r8)
        self.assertNotIn("<price from the 402 quote>", r8)


class TestLP3ToolScope(unittest.TestCase):
    def test_section_present_with_every_capability(self):
        self.assertIn("## Tool scope and permissions", BODY)
        sec = BODY.split("## Tool scope and permissions", 1)[1].split("\n---", 1)[0]
        for cap in ("Shell execution", "Python", "Network", "File system", "Environment variables",
                    "Credentials, wallets, payment", "Background processes, persistence, install steps", "Side effects"):
            self.assertIn(cap, sec)

    def test_declared_scope_matches_code(self):
        sec = BODY.split("## Tool scope and permissions", 1)[1].split("\n---", 1)[0]
        no_rows = [l for l in sec.splitlines() if l.startswith("| ") and "| no |" in l]
        self.assertEqual(len(no_rows), 4)
        joined = "\n".join(SCRIPTS.values())
        self.assertNotRegex(joined, r"\bopen\s*\(|os\.environ|getenv\s*\(|subprocess|socket\.")  # files/env/processes
        self.assertIn('DEFAULT_ENDPOINT = "https://tooloracle.io/handshake"', SCRIPTS["route.py"])
        self.assertIn('BASE = "https://tooloracle.io"', SCRIPTS["smoke_test.py"])

    def test_compatibility_is_agent_skills_field_and_truthful(self):
        comp = FM.get("compatibility")
        self.assertIsInstance(comp, str)
        self.assertLessEqual(len(comp), 500)  # Agent Skills spec limit
        for needle in ("python3", "tooloracle.io", "feedoracle.io", "no files", "no environment variables", "no credentials"):
            self.assertIn(needle, comp.replace("\n", " ").replace("Reads and writes no files", "no files"))

    def test_no_privilege_widening_preapproval(self):
        self.assertNotIn("allowed-tools", FM)
        self.assertNotIn("permissions", FM)
        self.assertIn("This skill declares no `allowed-tools` pre-approval.", BODY)

    def test_runtime_requirements_unchanged(self):
        req = FM["metadata"]["openclaw"]["requires"]
        self.assertEqual(sorted(req), ["anyBins"])
        self.assertEqual(sorted(req["anyBins"]), ["curl", "python3"])


class TestE1ExternalTransmission(unittest.TestCase):
    def test_no_hand_written_handshake_request(self):
        for name, text in TEXT.items():
            for line in text.splitlines():
                self.assertFalse(line.lstrip().startswith("curl") and "/handshake" in line, f"{name}: {line}")
            self.assertNotRegex(text, r"-X POST https://tooloracle\.io/handshake", name)

    def test_handshake_single_guarded_path_documented(self):
        self.assertIn("Send the handshake **only** through `route.py`", BODY)
        self.assertIn("python3 {baseDir}/scripts/route.py", BODY)
        self.assertIn("What it sends: one HTTPS POST to `https://tooloracle.io/handshake`", BODY)

    def test_every_curl_example_is_explained_and_pinned(self):
        for name, text in TEXT.items():
            lines = text.splitlines()
            for i, line in enumerate(lines):
                if not line.lstrip().startswith("curl "):
                    continue
                self.assertIn("--proto =https", line)
                self.assertIn("--max-redirs 0", line)
                block = "\n".join(lines[i:i + 4])
                url = re.search(r"https://([a-z0-9.\-]+)/", block).group(1)
                self.assertIn(url, {"tooloracle.io", "feedoracle.io"})
                context = "\n".join(lines[max(0, i - 8):i])
                self.assertRegex(context, r"(?i)sends only|what it sends|transmit", f"{name}:{i + 1} curl without data note")

    def test_network_behaviour_of_scripts_unchanged(self):
        # 3.1.1 is documentation-only for the scripts: same constants, no new hosts
        hosts = set(re.findall(r"https://([a-z0-9.\-]+)", "\n".join(SCRIPTS.values())))
        self.assertLessEqual(hosts, {"tooloracle.io", "feedoracle.io", "github.com", "user"})


if __name__ == "__main__":
    unittest.main()
