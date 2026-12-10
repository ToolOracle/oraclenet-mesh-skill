"""Regression fixtures for the three test adjustments made for the 3.2.1 sync.

Each guard must still fire on the claim it exists to catch (negative fixtures)
and must accept only the specific published wording it was adjusted for
(positive fixtures). Test-only: no shipped skill file is read for these fixtures
except where stated.
"""
from __future__ import annotations

import re
import unittest

from test_claims import NEGATION_CUES, SCOPED_NEGATIONS, is_negated, scoped_negated
from test_r11_independent import SKILL_TEXT, paid_routes
from test_r11d_scan_findings import EXEMPT_SENTENCES, TEXT, blocks, quote_offender

X_PAYMENT = re.compile(r"X-PAYMENT")


class TestScopedNegation(unittest.TestCase):
    """'is ignored' negates only the match it directly follows, never a whole line."""

    def test_is_ignored_is_not_a_line_wide_cue(self):
        self.assertNotIn("is ignored", NEGATION_CUES)
        self.assertIn("is ignored", SCOPED_NEGATIONS)

    def test_published_line_is_accepted(self):
        line = "   `x402_wire_error`); the legacy `X-PAYMENT` header is ignored (HTTP 402)."
        self.assertTrue(is_negated(line, X_PAYMENT))
        self.assertIn(line.strip(), SKILL_TEXT)

    def test_negative_fixtures_are_still_flagged(self):
        claims = [
            "Send the X-PAYMENT header to pay; the old token is ignored.",
            "Use X-PAYMENT for settlement. Unknown fields is ignored by the server.",
            "Retry metadata is ignored by clients, so send X-PAYMENT with the proof.",
            "X-PAYMENT is required and the v2 header is ignored.",
            "X-PAYMENT is ignored on GET but X-PAYMENT settles a POST.",
            "Attach X-PAYMENT with any value; whitespace in the proof is ignored.",
            "X-PAYMENT carries the signed proof of payment that is ignored elsewhere.",
        ]
        for line in claims:
            with self.subTest(line=line):
                self.assertFalse(scoped_negated(line, X_PAYMENT))
                self.assertFalse(is_negated(line, X_PAYMENT), "prohibited claim accepted as negated")

    def test_no_match_is_never_negated(self):
        self.assertFalse(scoped_negated("the legacy header is ignored", X_PAYMENT))


class TestPaidRouteRegex(unittest.TestCase):
    """Only the exact free endpoint /mesh/v2/discover is excluded."""

    def test_exact_discovery_endpoint_is_excluded(self):
        for t in ("GET https://tooloracle.io/mesh/v2/discover",
                  "https://tooloracle.io/mesh/v2/discover?category=compliance",
                  "`/mesh/v2/discover`."):
            with self.subTest(t=t):
                self.assertEqual(paid_routes(t), set())

    def test_other_mesh_v2_routes_are_collected(self):
        self.assertEqual(paid_routes("POST /mesh/v2/execute_paid"), {"execute_paid"})
        self.assertEqual(paid_routes("/mesh/v2/discover_all"), {"discover_all"})
        self.assertEqual(paid_routes("/mesh/v2/discover/admin"), {"discover"})
        self.assertEqual(paid_routes("/mesh/v2/discover and /mesh/v2/settle"), {"settle"})

    def test_product_routes_are_still_collected(self):
        text = "POST /v2/cve_lookup and POST /v2/compliance_preflight and /api/v2/new_product"
        self.assertEqual(paid_routes(text), {"cve_lookup", "compliance_preflight", "new_product"})

    def test_lookalike_prefixes_are_not_excluded(self):
        self.assertEqual(paid_routes("/xmesh/v2/discover"), {"discover"})
        self.assertEqual(paid_routes("/meshy/v2/discover"), {"discover"})

    def test_published_skill_routes_are_unchanged(self):
        self.assertEqual(paid_routes(SKILL_TEXT) - {"_t82"}, {"cve_lookup"})
        self.assertIn("/mesh/v2/discover", SKILL_TEXT)


class TestQuoteDisclosureExemption(unittest.TestCase):
    """The 3.2.1 exemption covers only blocks carrying the exact explanatory sentence."""

    def test_undisclosed_quote_instruction_is_flagged(self):
        for b in ("Send an unpaid POST to collect the 402 quote.",
                  "Make a quote request first, then pay.",
                  "POST the input without any payment header to see the price."):
            with self.subTest(b=b):
                self.assertTrue(quote_offender(b))

    def test_discovery_wording_alone_is_not_an_exemption(self):
        b = "This is a discovery document. Send an unpaid POST to collect the 402."
        self.assertTrue(quote_offender(b))

    def test_disclosure_and_prohibition_still_pass(self):
        self.assertFalse(quote_offender("An unpaid POST transmits your input to the provider."))
        self.assertFalse(quote_offender("- **Never** send an unpaid POST with secrets."))

    def test_published_exempt_block_exists_once_and_passes(self):
        hits = [b for t in TEXT.values() for b in blocks(t) if all(s in b for s in EXEMPT_SENTENCES)]
        self.assertEqual(len(hits), 1)
        self.assertFalse(quote_offender(hits[0]))

    def test_exempt_block_cannot_hide_an_extra_quote_instruction(self):
        base = " ".join(EXEMPT_SENTENCES)
        for extra in ("Send an unpaid POST to collect the 402 first.",
                      "Make a quote request before paying.",
                      "POST the input without any payment header."):
            for b in (base + " " + extra, extra + " " + base):
                with self.subTest(b=b):
                    self.assertTrue(quote_offender(b))

    def test_altered_exempt_sentence_is_not_exempt(self):
        b = ("**This is a discovery document, not the quote for a payment.** For a payment, use the "
             "requirements in the `PAYMENT-REQUIRED` header of an unpaid `POST` you send first:")
        self.assertTrue(quote_offender(b))


if __name__ == "__main__":
    unittest.main()
