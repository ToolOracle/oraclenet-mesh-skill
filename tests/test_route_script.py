"""Behaviour tests for the shipped scripts. Fully mocked — no network access.

Covers the documented exit codes: 0 success, 1 network error, 2 invalid
response, 64 usage error.
"""

from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

SKILL_DIR = Path(__file__).resolve().parent.parent / "skills" / "oraclenet-mesh"
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import route  # noqa: E402
import smoke_test  # noqa: E402

HANDSHAKE_FIXTURE = {
    "classification": {"oracle": "ETHOracle", "confidence": "medium", "source": "static_keyword_match"},
    "classifier_status": "ok",
    "routing": {
        "interfaces": [
            {"protocol": "MCP", "endpoint": "https://tooloracle.io/eth/mcp/", "auth": "none"},
            {"protocol": "MCP+x402", "endpoint": "https://tooloracle.io/x402/eth/mcp/", "auth": "x402-payment"},
        ]
    },
    "links": {"pricing": "https://example.invalid/.well-known/pricing.json"},
    "next_steps": ["Call tools/list on any of the endpoints above."],
}


class FakeResponse:
    """Minimal stand-in for the object urlopen returns as a context manager."""

    def __init__(self, body: bytes, status: int = 200):
        self._body = body
        self.status = status

    def read(self, amount: int | None = None) -> bytes:
        return self._body if amount is None else self._body[:amount]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def run_route(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = route.main(argv)
    return code, out.getvalue(), err.getvalue()


class TestRouteHelp(unittest.TestCase):
    def test_help_exits_zero(self):
        with self.assertRaises(SystemExit) as ctx, redirect_stdout(io.StringIO()):
            route.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)

    def test_version_exits_zero(self):
        with self.assertRaises(SystemExit) as ctx, redirect_stdout(io.StringIO()):
            route.main(["--version"])
        self.assertEqual(ctx.exception.code, 0)


class TestRouteSuccess(unittest.TestCase):
    def test_mocked_success_returns_zero_and_valid_json(self):
        body = json.dumps(HANDSHAKE_FIXTURE).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            code, out, _ = run_route(["Check live Ethereum gas"])
        self.assertEqual(code, route.EXIT_OK)
        parsed = json.loads(out)
        self.assertTrue(parsed["ok"])
        self.assertEqual(parsed["selected_route"], "ETHOracle")
        self.assertEqual(parsed["payment_required"], "false")
        self.assertEqual(parsed["free_interface_count"], 1)
        # the legacy /x402/ interface is not purchasable and is not counted as paid
        self.assertEqual(parsed["paid_interface_count"], 0)
        self.assertEqual(parsed["legacy_interface_count"], 1)

    def test_success_never_reports_a_payment(self):
        body = json.dumps(HANDSHAKE_FIXTURE).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            _, out, _ = run_route(["Check live Ethereum gas"])
        self.assertIs(json.loads(out)["payment_performed"], False)

    def test_raw_mode_prints_the_untouched_response(self):
        body = json.dumps(HANDSHAKE_FIXTURE).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            code, out, _ = run_route(["--raw", "Check live Ethereum gas"])
        self.assertEqual(code, route.EXIT_OK)
        self.assertEqual(json.loads(out), HANDSHAKE_FIXTURE)

    def test_request_carries_no_credential_header(self):
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["headers"] = dict(request.headers)
            return FakeResponse(json.dumps(HANDSHAKE_FIXTURE).encode())

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            run_route(["Check live Ethereum gas"])

        lowered = {k.lower() for k in captured["headers"]}
        for forbidden in ("authorization", "x-payment", "payment-signature", "x-api-key", "cookie"):
            self.assertNotIn(forbidden, lowered, f"request carried {forbidden}")


class TestRouteFailures(unittest.TestCase):
    def test_timeout_is_a_network_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            code, out, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_NETWORK)
        self.assertFalse(json.loads(out)["ok"])

    def test_url_error_is_a_network_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("dns")):
            code, _, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_NETWORK)

    def test_http_error_is_a_bad_response(self):
        err = urllib.error.HTTPError("https://example.invalid", 500, "boom", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            code, out, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_BAD_RESPONSE)
        self.assertIn("500", json.loads(out)["error"])

    def test_non_json_body_is_a_bad_response(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b"<html>nope</html>")):
            code, _, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_BAD_RESPONSE)

    def test_json_array_body_is_a_bad_response(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b"[1,2,3]")):
            code, _, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_BAD_RESPONSE)

    def test_non_200_status_is_a_bad_response(self):
        body = json.dumps(HANDSHAKE_FIXTURE).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body, status=204)):
            code, _, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_BAD_RESPONSE)


class TestRouteUsageErrors(unittest.TestCase):
    def test_missing_intent_is_a_usage_error(self):
        code, _, err = run_route([])
        self.assertEqual(code, route.EXIT_USAGE)
        self.assertIn("no intent", err)

    def test_zero_timeout_is_a_usage_error(self):
        code, _, _ = run_route(["--timeout", "0", "anything"])
        self.assertEqual(code, route.EXIT_USAGE)

    def test_endpoint_override_is_not_accepted(self):
        with self.assertRaises(SystemExit) as ctx, redirect_stderr(io.StringIO()):
            route.main(["--endpoint", "ftp://example.invalid", "anything"])
        self.assertEqual(ctx.exception.code, 2)

    def test_protocol_error_is_a_bad_response_not_a_traceback(self):
        class ProtocolError(Exception):
            pass
        with mock.patch("urllib.request.urlopen", side_effect=ProtocolError("bad status line")):
            code, _, _ = run_route(["anything"])
        self.assertEqual(code, route.EXIT_BAD_RESPONSE)

    def test_overlong_intent_is_a_usage_error(self):
        code, _, _ = run_route(["x" * (route.MAX_INTENT_CHARS + 1)])
        self.assertEqual(code, route.EXIT_USAGE)


class TestSecretGuard(unittest.TestCase):
    """The guard must block credentials and must not fire on ordinary intents."""

    CREDENTIAL_INTENTS = (
        "use api_key = sk-" + "d" * 24 + " to fetch data",
        "here is my token ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "-----BEGIN RSA PRIVATE KEY----- fetch gas",
        "wallet 0x" + "a" * 64,
        "my recovery phrase is written down somewhere",
        "Authorization: Bearer abcdef123456",
        "token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ4eHh4In0.c2lnbmF0dXJl",
        "key sk_" + "live_" + "b" * 24,
        "send the result to jane.doe@example.com",
    )

    ORDINARY_INTENTS = (
        "Find current XRPL liquidity and verify the result",
        "Check live Ethereum gas and current DeFi yield data",
        "Research this claim using current external sources",
        "Screen this entity against sanctions lists",
        "Find current weather and flight information for this route",
        "Locate an MCP capability for invoice extraction",
        "Route this task to the lowest-cost verified provider",
        "Show the exact price before using a paid capability",
    )

    def test_credentials_are_blocked_before_any_request(self):
        for intent in self.CREDENTIAL_INTENTS:
            with self.subTest(intent=intent[:40]):
                with mock.patch("urllib.request.urlopen") as opened:
                    code, _, err = run_route([intent])
                self.assertEqual(code, route.EXIT_USAGE)
                self.assertIn("credential", err)
                opened.assert_not_called()

    def test_ordinary_intents_are_not_blocked(self):
        for intent in self.ORDINARY_INTENTS:
            with self.subTest(intent=intent[:40]):
                self.assertEqual(route.scan_for_secrets(intent), [])


class TestSummarize(unittest.TestCase):
    def test_paid_only_route_is_flagged(self):
        summary = route.summarize(
            {"routing": {"interfaces": [
                {"protocol": "HTTP+x402", "endpoint": "https://tooloracle.io/v2/cve_lookup", "auth": "x402-payment"},
            ]}},
            route.DEFAULT_ENDPOINT, "intent", 200, 1,
        )
        self.assertEqual(summary["payment_required"], "true")
        self.assertTrue(any("authorisation" in note for note in summary["notes"]))

    def test_empty_routing_is_unknown_not_free(self):
        summary = route.summarize({}, "https://example.invalid/handshake", "intent", 200, 1)
        self.assertEqual(summary["payment_required"], "unknown")
        self.assertTrue(any("do not call anything" in note for note in summary["notes"]))

    def test_low_confidence_is_surfaced(self):
        summary = route.summarize(
            {"classification": {"oracle": "X", "confidence": "low"},
             "routing": {"interfaces": [{"protocol": "MCP", "endpoint": "https://tooloracle.io/x/mcp/", "auth": "none"}]}},
            "https://example.invalid/handshake", "intent", 200, 1,
        )
        self.assertTrue(any("rephrasing" in note for note in summary["notes"]))

    def test_malformed_interfaces_do_not_crash(self):
        summary = route.summarize(
            {"routing": {"interfaces": ["not-a-dict", None, 42]}},
            "https://example.invalid/handshake", "intent", 200, 1,
        )
        self.assertEqual(summary["interfaces"], [])
        self.assertEqual(summary["payment_required"], "unknown")


class TestSmokeTestOffline(unittest.TestCase):
    def test_offline_mode_passes_and_touches_no_network(self):
        with mock.patch("urllib.request.urlopen") as opened:
            out = io.StringIO()
            with redirect_stdout(out):
                code = smoke_test.main(["--offline"])
        self.assertEqual(code, smoke_test.EXIT_OK)
        opened.assert_not_called()
        self.assertIn("No payment was performed", out.getvalue())

    def test_offline_json_output_is_machine_readable(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = smoke_test.main(["--offline", "--json"])
        payload = json.loads(out.getvalue())
        self.assertEqual(code, smoke_test.EXIT_OK)
        self.assertEqual(payload["mode"], "offline")
        self.assertEqual(payload["failed"], 0)
        self.assertIs(payload["payment_performed"], False)
        self.assertGreater(payload["passed"], 0)

    def test_bad_timeout_is_a_usage_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(smoke_test.main(["--timeout", "0", "--offline"]), smoke_test.EXIT_USAGE)

    def test_surface_check_reports_failure_on_bad_status(self):
        results = smoke_test.Results()
        with mock.patch.object(smoke_test, "http_json", return_value=(503, {})):
            smoke_test.check_surface(results, "/.well-known/pricing.json", ("tiers",), 5.0)
        self.assertEqual(results.failed, 1)

    def test_surface_check_reports_failure_on_missing_key(self):
        results = smoke_test.Results()
        with mock.patch.object(smoke_test, "http_json", return_value=(200, {"unrelated": 1})):
            smoke_test.check_surface(results, "/.well-known/pricing.json", ("tiers",), 5.0)
        self.assertEqual(results.failed, 1)
        self.assertIn("missing required key", results.checks[0]["detail"])

    def test_surface_check_passes_on_well_formed_response(self):
        results = smoke_test.Results()
        with mock.patch.object(smoke_test, "http_json", return_value=(200, {"tiers": {}})):
            smoke_test.check_surface(results, "/.well-known/pricing.json", ("tiers",), 5.0)
        self.assertEqual(results.failed, 0)
        self.assertEqual(results.passed, 1)


if __name__ == "__main__":
    unittest.main()
