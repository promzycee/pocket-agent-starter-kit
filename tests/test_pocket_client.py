"""Unit tests for the Pocket Agent Starter Kit.

Network is mocked, so the suite runs offline and never spends anything.

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pocket_client import AgenticPortal, PocketError, PocketRPC


def fake_response(payload):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    context = mock.MagicMock()
    context.__enter__.return_value.read.return_value = body
    context.__exit__.return_value = False
    return context


class ConfigTests(unittest.TestCase):
    def test_default_template(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            rpc = PocketRPC()
        self.assertEqual(
            rpc.endpoint_for("ethereum"), "https://eth.api.pocket.network"
        )

    def test_env_template_override(self):
        env = {"POCKET_ENDPOINT_TEMPLATE": "https://{slug}.paid.example.com"}
        with mock.patch.dict(os.environ, env, clear=True):
            rpc = PocketRPC()
        self.assertEqual(
            rpc.endpoint_for("base"), "https://base.paid.example.com"
        )

    def test_template_without_slug_rejected(self):
        with self.assertRaises(PocketError):
            PocketRPC(endpoint_template="https://example.com")

    def test_bad_timeout_env_rejected(self):
        with mock.patch.dict(os.environ, {"POCKET_TIMEOUT": "soon"}, clear=True):
            with self.assertRaises(PocketError):
                PocketRPC()

    def test_negative_retries_rejected(self):
        with self.assertRaises(PocketError):
            PocketRPC(retries=-1)

    def test_chain_slugs(self):
        rpc = PocketRPC()
        self.assertTrue(rpc.endpoint_for("arbitrum").startswith("https://arb-one."))
        self.assertTrue(rpc.endpoint_for("polygon").startswith("https://poly."))
        self.assertTrue(rpc.endpoint_for("optimism").startswith("https://op."))


class RPCTests(unittest.TestCase):
    def test_block_number(self):
        rpc = PocketRPC(retries=0)
        with mock.patch(
            "urllib.request.urlopen",
            return_value=fake_response({"jsonrpc": "2.0", "id": 1, "result": "0x10"}),
        ):
            self.assertEqual(rpc.block_number("ethereum"), 16)

    def test_balance_conversion(self):
        rpc = PocketRPC(retries=0)
        wei = hex(2 * 10**18)
        with mock.patch(
            "urllib.request.urlopen",
            return_value=fake_response({"jsonrpc": "2.0", "id": 1, "result": wei}),
        ):
            balance = rpc.balance(
                "base", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
            )
        self.assertEqual(balance, 2.0)

    def test_bad_address_rejected_before_network(self):
        rpc = PocketRPC(retries=0)
        with mock.patch("urllib.request.urlopen") as opener:
            with self.assertRaises(PocketError):
                rpc.balance("ethereum", "not-an-address")
        opener.assert_not_called()

    def test_chain_error_is_plain_english(self):
        rpc = PocketRPC(retries=0)
        payload = {"jsonrpc": "2.0", "id": 1, "error": {"message": "method not found"}}
        with mock.patch("urllib.request.urlopen", return_value=fake_response(payload)):
            with self.assertRaises(PocketError) as caught:
                rpc.call("ethereum", "eth_nope")
        self.assertIn("method not found", str(caught.exception))

    def test_404_explains_slug(self):
        rpc = PocketRPC(retries=0)
        error = urllib.error.HTTPError("url", 404, "Not Found", None, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(PocketError) as caught:
                rpc.block_number("ethereum")
        self.assertIn("slug", str(caught.exception))

    def test_retry_then_success(self):
        rpc = PocketRPC(retries=1)
        error = urllib.error.HTTPError("url", 503, "Unavailable", None, io.BytesIO())
        ok = fake_response({"jsonrpc": "2.0", "id": 1, "result": "0x2a"})
        with mock.patch("urllib.request.urlopen", side_effect=[error, ok]):
            with mock.patch("time.sleep"):
                self.assertEqual(rpc.block_number("ethereum"), 42)

    def test_rate_limit_message_mentions_paid_route(self):
        rpc = PocketRPC(retries=0)
        error = urllib.error.HTTPError("url", 429, "Too Many", None, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(PocketError) as caught:
                rpc.block_number("ethereum")
        self.assertIn("paid pay per call", str(caught.exception))

    def test_health_reports_each_chain(self):
        rpc = PocketRPC(retries=0)
        ok = fake_response({"jsonrpc": "2.0", "id": 1, "result": "0x1"})
        error = urllib.error.HTTPError("url", 404, "Not Found", None, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=[ok, error]):
            results = rpc.health(["ethereum", "base"])
        self.assertTrue(results[0]["ok"])
        self.assertFalse(results[1]["ok"])
        self.assertIn("error", results[1])


CATALOGUE_HTML = """
<html><head>
<script type="application/ld+json">
{"@type": "ItemList", "itemListElement": [
  {"@type": "ListItem", "position": 1,
   "url": "https://agent.pocket.network/services/agentsearch-web-search-v1",
   "name": "AgentSearch",
   "item": {"@type": "WebAPI",
            "url": "https://agent.pocket.network/services/agentsearch-web-search-v1",
            "name": "AgentSearch",
            "description": "Web search built for agents."}},
  {"@type": "ListItem", "position": 2,
   "url": "https://agent.pocket.network/services/academic-search-v1",
   "name": "Academic Literature Search",
   "item": {"@type": "WebAPI",
            "url": "https://agent.pocket.network/services/academic-search-v1",
            "name": "Academic Literature Search",
            "description": "Search academic papers."}}
]}
</script>
</head><body>catalogue</body></html>
"""


class PortalTests(unittest.TestCase):
    def test_list_services_parses_catalogue(self):
        portal = AgenticPortal()
        with mock.patch(
            "urllib.request.urlopen",
            return_value=fake_response(CATALOGUE_HTML.encode()),
        ):
            services = portal.list_services()
        names = [service["name"] for service in services]
        self.assertEqual(names, ["AgentSearch", "Academic Literature Search"])

    def test_empty_catalogue_is_an_error(self):
        portal = AgenticPortal()
        with mock.patch(
            "urllib.request.urlopen",
            return_value=fake_response(b"<html><body>nothing</body></html>"),
        ):
            with self.assertRaises(PocketError):
                portal.list_services()

    def test_prepare_call_is_dry_run(self):
        portal = AgenticPortal()
        prepared = portal.prepare_call("AgentSearch", {"query": "pocket"})
        self.assertTrue(prepared["dry_run"])
        self.assertIn("nothing was charged", prepared["note"].lower())


if __name__ == "__main__":
    unittest.main()
