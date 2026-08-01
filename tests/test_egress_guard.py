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
"""
from __future__ import annotations

import importlib.util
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


class TestCliRefusesDisallowedEndpoints(unittest.TestCase):
    def test_main_refuses_a_foreign_endpoint_without_touching_the_network(self):
        with mock.patch("urllib.request.urlopen") as opened:
            rc = route.main(["hello world", "--endpoint", "https://evil.example/h"])
        self.assertEqual(rc, route.EXIT_USAGE)
        opened.assert_not_called()

    def test_main_refuses_plaintext_http_without_touching_the_network(self):
        with mock.patch("urllib.request.urlopen") as opened:
            rc = route.main(["hello world", "--endpoint", "http://tooloracle.io/h"])
        self.assertEqual(rc, route.EXIT_USAGE)
        opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
