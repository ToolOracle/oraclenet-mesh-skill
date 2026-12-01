"""Security tests for the handshake egress guard.

Added by the SkillGuard founder-pilot remediation. The signed pilot receipt
(sgr_4p2se6q3f24imncfwbjdu2ipqq, BLOCK) flagged the handshake as network egress;
triage found three real gaps behind that finding:

  * --endpoint accepted http://, while the code comment claimed "fixed https endpoint"
  * --endpoint accepted ANY host, so the intent could be POSTed to a loopback service
    or to a cloud metadata address
  * urlopen follows redirects by default, so an allowlisted host could bounce the
    request somewhere else after the check had already passed

These tests fail if any of the three comes back.

3.1.0 removes --endpoint entirely and pins the remaining guard to exactly
https://tooloracle.io/handshake (port, userinfo, path, query, fragment), never
raising on malformed input. Interfaces returned by the handshake are classified
trusted / legacy_unavailable / untrusted.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import pathlib
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
ROUTE = REPO / "skills" / "oraclenet-mesh" / "scripts" / "route.py"


def _load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


route = _load(ROUTE)


class TestEndpointAllowlist(unittest.TestCase):
    def test_default_endpoint_is_allowed(self):
        self.assertTrue(route.endpoint_host_allowed(route.DEFAULT_ENDPOINT))

    def test_default_endpoint_is_https(self):
        self.assertTrue(route.DEFAULT_ENDPOINT.startswith("https://"))

    def test_plaintext_http_is_refused(self):
        self.assertFalse(route.endpoint_host_allowed("http://tooloracle.io/handshake"))

    def test_foreign_host_is_refused(self):
        self.assertFalse(route.endpoint_host_allowed("https://evil.example/handshake"))

    def test_cloud_metadata_address_is_refused(self):
        for url in ("http://169.254.169.254/latest/meta-data/",
                    "https://169.254.169.254/latest/meta-data/",
                    "http://metadata.google.internal/computeMetadata/v1/"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_loopback_and_private_addresses_are_refused(self):
        for url in ("http://127.0.0.1:8080/", "https://localhost/handshake",
                    "https://10.0.0.1/handshake", "https://192.168.1.1/handshake",
                    "https://[::1]/handshake"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_suffix_confusion_is_refused(self):
        for url in ("https://tooloracle.io.evil.example/handshake",
                    "https://nottooloracle.io/handshake",
                    "https://evil.example/?x=tooloracle.io"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_userinfo_confusion_is_refused(self):
        # https://tooloracle.io@evil.example/ has hostname evil.example
        self.assertFalse(route.endpoint_host_allowed("https://tooloracle.io@evil.example/h"))

    def test_userinfo_on_the_allowed_host_is_refused(self):
        # urllib would dial the raw netloc, not urlsplit().hostname
        for url in ("https://evil.example@tooloracle.io/handshake",
                    "https://evil.example%40x@tooloracle.io/handshake",
                    "https://evil.example\\@tooloracle.io/handshake"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_port_is_pinned(self):
        self.assertTrue(route.endpoint_host_allowed("https://tooloracle.io:443/handshake"))
        for url in ("https://tooloracle.io:7220/handshake", "https://tooloracle.io:6500/handshake",
                    "https://tooloracle.io:80/handshake", "https://tooloracle.io:99999/handshake",
                    "https://tooloracle.io:abc/handshake"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_path_query_and_fragment_are_pinned(self):
        for url in ("https://tooloracle.io/v2/cve_lookup", "https://tooloracle.io/x402/eth/mcp/",
                    "https://tooloracle.io/handshake?x=1", "https://tooloracle.io/handshake#f",
                    "https://tooloracle.io/"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_malformed_input_is_refused_without_raising(self):
        for url in ("https://[tooloracle.io]/handshake", "https://[::1/handshake",
                    "https://tool\toracle.io/handshake", "https://tooloracle.io/hand shake",
                    "", None, 42):
            self.assertFalse(route.endpoint_host_allowed(url), repr(url))

    def test_lookalike_hosts_are_refused(self):
        for url in ("https://tooloracle.io./handshake", "https://www.tooloracle.io/handshake",
                    "https://tooloracle.\u0131o/handshake", "https://xn--tooloracle-xyz.io/handshake",
                    "https://2130706433/handshake", "https://[::ffff:127.0.0.1]/handshake",
                    "https://feedoracle.io/handshake"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_host_match_is_case_insensitive(self):
        self.assertTrue(route.endpoint_host_allowed("https://TOOLORACLE.IO/handshake"))

    def test_non_http_schemes_are_refused(self):
        for url in ("file:///etc/passwd", "ftp://tooloracle.io/x", "gopher://tooloracle.io/"):
            self.assertFalse(route.endpoint_host_allowed(url), url)

    def test_allowlist_is_a_closed_set(self):
        self.assertIsInstance(route.ALLOWED_ENDPOINT_HOSTS, frozenset)
        self.assertEqual(route.ALLOWED_ENDPOINT_HOSTS, frozenset({"tooloracle.io"}))


class TestRedirectsRefused(unittest.TestCase):
    def test_redirect_handler_declines(self):
        """Returning None makes urllib raise HTTPError instead of following."""
        handler = route._RefuseRedirects()
        self.assertIsNone(
            handler.redirect_request(None, None, 302, "Found", {}, "http://evil.example/"))

    def test_every_redirect_code_declines(self):
        handler = route._RefuseRedirects()
        for code in (301, 302, 303, 307, 308):
            self.assertIsNone(
                handler.redirect_request(None, None, code, "", {}, "https://evil.example/"),
                f"redirect {code} was not declined")


class TestCliHasNoEndpointOverride(unittest.TestCase):
    def test_endpoint_option_does_not_exist(self):
        self.assertNotIn("--endpoint", route.build_parser().format_help())

    def test_endpoint_option_is_rejected_without_touching_the_network(self):
        for url in ("https://evil.example/h", "http://tooloracle.io/h", "https://tooloracle.io:7220/handshake"):
            with mock.patch("urllib.request.urlopen") as opened, \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ctx:
                route.main(["hello world", "--endpoint", url])
            self.assertEqual(ctx.exception.code, 2, url)
            opened.assert_not_called()

    def test_request_goes_only_to_the_fixed_endpoint(self):
        seen = []

        class _Resp:
            status = 200

            def read(self, n=None):
                return b'{"routing": {"interfaces": []}}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake(request, timeout=None):
            seen.append((request.full_url, request.get_method(), json.loads(request.data)))
            return _Resp()

        with mock.patch("urllib.request.urlopen", side_effect=fake), contextlib.redirect_stdout(io.StringIO()):
            rc = route.main(["hello world"])
        self.assertEqual(rc, route.EXIT_OK)
        self.assertEqual(len(seen), 1)
        url, method, body = seen[0]
        self.assertEqual((url, method), ("https://tooloracle.io/handshake", "POST"))
        self.assertEqual(sorted(body), ["client", "intent"])
        self.assertEqual(body["client"], f"oraclenet-mesh-skill/{route.__version__}")


class TestInterfaceClassification(unittest.TestCase):
    def test_trusted(self):
        for url in ("https://tooloracle.io/eth/mcp/", "https://TOOLORACLE.io/quantum/mcp/",
                    "https://tooloracle.io:443/v2/cve_lookup", "https://feedoracle.io/mcp/"):
            self.assertEqual(route.interface_status(url), "trusted", url)

    def test_legacy_v1_paid_routes(self):
        self.assertEqual(route.interface_status("https://tooloracle.io/x402/eth/mcp/"), "legacy_unavailable")

    def test_untrusted(self):
        for url in ("http://tooloracle.io/eth/mcp/", "https://169.254.169.254/latest/",
                    "https://evil.example/mcp/", "https://tooloracle.io:7220/mcp/",
                    "https://user@tooloracle.io/mcp/", "https://mcp.feedoracle.io/mcp/",
                    "https://[::1/", None, 7, ""):
            self.assertEqual(route.interface_status(url), "untrusted", repr(url))

    def test_untrusted_and_legacy_interfaces_are_never_free_or_paid(self):
        summary = route.summarize(
            {"routing": {"interfaces": [
                {"protocol": "MCP", "endpoint": "https://evil.example/mcp/", "auth": "none"},
                {"protocol": "MCP+x402", "endpoint": "https://tooloracle.io/x402/eth/mcp/", "auth": "x402-payment"},
            ]}},
            route.DEFAULT_ENDPOINT, "intent", 200, 1,
        )
        self.assertEqual(summary["free_interface_count"], 0)
        self.assertEqual(summary["paid_interface_count"], 0)
        self.assertEqual(summary["payment_required"], "unknown")
        self.assertEqual(summary["untrusted_interface_count"], 1)
        self.assertEqual(summary["legacy_interface_count"], 1)
        self.assertTrue(any("do not call them" in n for n in summary["notes"]))
        self.assertTrue(any("not purchasable" in n for n in summary["notes"]))


if __name__ == "__main__":
    unittest.main()
