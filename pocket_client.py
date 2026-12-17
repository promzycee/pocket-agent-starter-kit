"""Pocket Agent Starter Kit client.

A small, dependency free client for Pocket Network, built for AI agent
developers and app builders who want their first Pocket integration running
in minutes.

Two things live here:

1. PocketRPC: a multi chain JSON-RPC client. One method call, any supported
   chain, with timeouts, limited retries and plain English errors.
2. AgenticPortal: a client for the Agentic Portal service catalogue at
   https://agent.pocket.network/services, where AI agents buy data services
   per call, such as web search, page extraction and academic literature
   search, paid per request with no API key management.

Access model, stated plainly: the public Pocket endpoint is a limited trial
with tight rate limits. It is fine for learning and testing. For production
traffic, use Pocket paid pay per call access. This client supports that move
through environment variables, so your code does not change when your access
does.

Configuration comes from the environment, never from code:

    POCKET_ENDPOINT_TEMPLATE   Default https://{slug}.api.pocket.network
    POCKET_TIMEOUT             Seconds per request, default 15
    POCKET_RETRIES             Extra attempts after the first, default 2

No secrets belong in this file or in your repository. If your paid endpoint
includes a key, keep it in your environment or a secrets manager.

Python 3.9 or newer, standard library only.
"""

import json
import os
import re
import time
import urllib.error
import urllib.request

DEFAULT_ENDPOINT_TEMPLATE = "https://{slug}.api.pocket.network"
CATALOGUE_URL = "https://agent.pocket.network/services"

# Chain name to Pocket endpoint slug. Slugs follow the Pocket supported
# chains list at https://docs.pocket.network/developers/supported-chains
CHAINS = {
    "ethereum": "eth",
    "base": "base",
    "arbitrum": "arb-one",
    "polygon": "poly",
    "optimism": "op",
}


class PocketError(Exception):
    """A Pocket request failed. The message says what to do next."""


def _env_float(name, default):
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        raise PocketError(
            f"{name} must be a number, got {raw!r}. Fix it in your environment."
        )


def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        raise PocketError(
            f"{name} must be a whole number, got {raw!r}. Fix it in your environment."
        )


class PocketRPC:
    """Multi chain JSON-RPC client for Pocket Network.

    Example:
        rpc = PocketRPC()
        block = rpc.block_number("ethereum")
        balance = rpc.balance("base", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")
    """

    def __init__(self, endpoint_template=None, timeout=None, retries=None):
        self.endpoint_template = (
            endpoint_template
            or os.environ.get("POCKET_ENDPOINT_TEMPLATE")
            or DEFAULT_ENDPOINT_TEMPLATE
        )
        if "{slug}" not in self.endpoint_template:
            raise PocketError(
                "Endpoint template must contain {slug}, for example "
                "https://{slug}.api.pocket.network"
            )
        self.timeout = timeout if timeout is not None else _env_float("POCKET_TIMEOUT", 15)
        self.retries = retries if retries is not None else _env_int("POCKET_RETRIES", 2)
        if self.timeout <= 0:
            raise PocketError("Timeout must be greater than zero seconds.")
        if self.retries < 0:
            raise PocketError("Retries cannot be negative.")

    def endpoint_for(self, chain):
        slug = CHAINS.get(chain.lower(), chain.lower())
        return self.endpoint_template.format(slug=slug)

    def call(self, chain, method, params=None):
        """Send one JSON-RPC call to a chain and return the result value.

        Raises PocketError with a plain English explanation on failure.
        Retries only on timeouts, connection problems and HTTP 429 or 5xx.
        """
        url = self.endpoint_for(chain)
        body = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}
        ).encode()
        last_error = None
        for attempt in range(self.retries + 1):
            if attempt:
                time.sleep(1.5 * attempt)
            request = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"}
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode())
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    raise PocketError(
                        f"HTTP 404 from {url}. The chain slug is probably wrong. "
                        "Check the slug in the Pocket supported chains list."
                    )
                if error.code == 429:
                    last_error = PocketError(
                        "Rate limited. The public endpoint is a limited trial with "
                        "tight rate limits. Slow down, add backoff, or move "
                        "production traffic to paid pay per call access."
                    )
                    continue
                if error.code >= 500:
                    last_error = PocketError(
                        f"HTTP {error.code} from {url}. The endpoint or a supplier "
                        "had a problem. Retrying is reasonable."
                    )
                    continue
                raise PocketError(f"HTTP {error.code} from {url}. Check the endpoint.")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                last_error = PocketError(
                    f"Could not reach {url} ({error}). Check your internet "
                    "connection, then retry. For production traffic use paid "
                    "pay per call access instead of the limited trial endpoint."
                )
                continue
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise PocketError(
                    f"The endpoint at {url} replied with something that is not "
                    "JSON. Check that the endpoint template is correct."
                )
            if "error" in payload:
                detail = payload["error"]
                message = detail.get("message", detail) if isinstance(detail, dict) else detail
                raise PocketError(f"Chain rejected the call: {message}")
            if "result" not in payload:
                raise PocketError(f"Unexpected reply from {url}: {payload}")
            return payload["result"]
        raise last_error

    def block_number(self, chain):
        """Latest block number on a chain, as an integer."""
        return int(self.call(chain, "eth_blockNumber"), 16)

    def chain_id(self, chain):
        """Chain ID reported by the endpoint, as an integer."""
        return int(self.call(chain, "eth_chainId"), 16)

    def balance(self, chain, address):
        """Native balance of an address, in whole native tokens."""
        if not re.fullmatch(r"0x[0-9a-fA-F]{40}", address or ""):
            raise PocketError(
                "Address must be a 42 character 0x wallet address. "
                f"Got {address!r}."
            )
        wei = int(self.call(chain, "eth_getBalance", [address, "latest"]), 16)
        return wei / 10**18

    def health(self, chains=None):
        """Check several chains at once. Returns a list of result dicts.

        One slow or failing chain never hides the others. Each entry has
        chain, ok, block_number or error, and seconds taken.
        """
        results = []
        for chain in chains or list(CHAINS):
            started = time.time()
            try:
                block = self.block_number(chain)
                results.append(
                    {
                        "chain": chain,
                        "ok": True,
                        "block_number": block,
                        "seconds": round(time.time() - started, 2),
                    }
                )
            except PocketError as error:
                results.append(
                    {
                        "chain": chain,
                        "ok": False,
                        "error": str(error),
                        "seconds": round(time.time() - started, 2),
                    }
                )
        return results


class AgenticPortal:
    """Client for the Agentic Portal service catalogue.

    The catalogue lists pay per call data services for AI agents, such as
    AgentSearch web search and Academic Literature Search, each priced per
    request. Browsing the catalogue is free. Calling a service is a paid
    pay per call action, so this starter kit only prepares calls by default
    and never spends money on its own.
    """

    def __init__(self, catalogue_url=None, timeout=None):
        self.catalogue_url = catalogue_url or CATALOGUE_URL
        self.timeout = timeout if timeout is not None else _env_float("POCKET_TIMEOUT", 15)

    def list_services(self):
        """Fetch the live catalogue and return a list of service dicts.

        Each entry has name, url and description, read from the structured
        data the catalogue page publishes. Raises PocketError if the
        catalogue cannot be reached or understood.
        """
        request = urllib.request.Request(
            self.catalogue_url, headers={"User-Agent": "pocket-agent-starter-kit"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                html = response.read().decode("utf-8", "replace")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            raise PocketError(
                f"Could not reach the Agentic Portal catalogue at "
                f"{self.catalogue_url} ({error}). Check your internet "
                "connection, then retry."
            )
        services = self._parse_catalogue(html)
        if not services:
            raise PocketError(
                "The catalogue page loaded but no services could be read from "
                f"it. Browse it directly at {self.catalogue_url} and check "
                "whether the page format has changed."
            )
        return services

    @staticmethod
    def _parse_catalogue(html):
        services = []
        seen = set()
        for block in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', html, re.S
        ):
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            for entry in _walk(data):
                if not isinstance(entry, dict):
                    continue
                name = entry.get("name")
                url = entry.get("url") or entry.get("@id")
                if not name or not url or "/services/" not in str(url):
                    continue
                if url in seen:
                    continue
                seen.add(url)
                services.append(
                    {
                        "name": name,
                        "url": url,
                        "description": (entry.get("description") or "").strip(),
                    }
                )
        return services

    def prepare_call(self, service_name, payload):
        """Prepare a pay per call service request without sending it.

        Returns a dict describing exactly what would be sent. Sending a real
        paid call is a deliberate step you take in your own code with your
        own payment setup, following the service page instructions. This
        starter kit never spends money by default.
        """
        return {
            "dry_run": True,
            "service": service_name,
            "catalogue": self.catalogue_url,
            "payload": payload,
            "note": (
                "Nothing was sent and nothing was charged. Open the service "
                "page in the catalogue for its live price per call and call "
                "instructions, then send the request from your own code with "
                "your own payment setup."
            ),
        }


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)
