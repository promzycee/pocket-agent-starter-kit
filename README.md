# Pocket Agent Starter Kit

A reusable starter project for building on Pocket Network, made for AI agent
developers and app builders. Clone it, run the demo, and you have made your
first Pocket RPC call and browsed the Agentic Portal pay per call catalogue
in minutes. Python 3.9 or newer, standard library only, nothing to install.

## What you get

- `pocket_client.py`, a small client with two parts:
  - `PocketRPC`, a multi chain JSON-RPC client covering Ethereum, Base,
    Arbitrum, Polygon and Optimism, with timeouts, limited retries and
    plain English errors that tell you what to do next.
  - `AgenticPortal`, a client for the Agentic Portal service catalogue at
    https://agent.pocket.network/services, where AI agents buy data
    services per call, such as AgentSearch web search, page extraction and
    Academic Literature Search, paid per request with no API key
    management.
- `examples/`, three runnable examples, from first call to agent service.
- `tests/`, a unit test suite with mocked network, so it runs offline and
  never spends anything.
- `proof.md`, real test evidence from the day this kit was built, including
  a clean reproduction from a fresh copy.

## Quickstart

```bash
git clone <this repository>
cd pocket-agent-starter-kit
python3 examples/01_first_rpc_call.py
python3 examples/02_chain_health.py
python3 examples/03_agent_service_call.py
python3 -m unittest discover -s tests -v
```

Example 01 asks Pocket for the latest Ethereum block. Example 02 health
checks five chains in one run. Example 03 fetches the live Agentic Portal
catalogue and prepares an AgentSearch request in dry run mode, so nothing
is sent and nothing is charged.

Use it in your own code:

```python
from pocket_client import AgenticPortal, PocketRPC

rpc = PocketRPC()
print(rpc.block_number("ethereum"))
print(rpc.balance("base", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"))
print(rpc.health())

portal = AgenticPortal()
for service in portal.list_services()[:5]:
    print(service["name"], service["url"])
```

## Access model, stated plainly

The public Pocket endpoint is a limited trial with tight rate limits. It is
fine for learning and testing this kit. For production traffic, use Pocket
paid pay per call access. That is the production route, for RPC and for
Agentic Portal services alike.

This kit supports that move through environment variables, so your code does
not change when your access does:

```bash
export POCKET_ENDPOINT_TEMPLATE="https://{slug}.your-paid-endpoint.example"
export POCKET_TIMEOUT=15
export POCKET_RETRIES=2
```

See `.env.example`. No secrets belong in code or in your repository. If your
paid endpoint includes a key, keep it in your environment or a secrets
manager, and keep `.env` out of git. The included `.gitignore` already does
that.

## Architecture

```text
your agent or app
       |
       v
pocket_client.py
  PocketRPC ------- JSON-RPC ------> Pocket gateway and suppliers
  AgenticPortal --- catalogue -----> agent.pocket.network/services
                  \- dry run prep -> your own paid call, your payment setup
```

Design choices, and why:

- Standard library only. A starter kit should run anywhere Python runs,
  with no dependency fights on day one.
- Environment based configuration. The same code moves from the limited
  trial endpoint to paid production access without edits.
- Retries only where retrying helps: timeouts, connection problems and
  HTTP 429 or 5xx, with backoff. A wrong slug or a rejected call fails
  immediately with a plain English explanation.
- Dry run by default for paid services. Browsing the catalogue is free.
  Spending money is always a deliberate step in your own code, never a
  side effect of running an example.
- One failing chain never hides the others. The health check reports every
  chain, healthy or not.

## How this differs from the wallet monitor tutorial

My earlier CC-05 tutorial, Monitor One Wallet Across Five Chains, is a
single purpose script: watch one wallet, troubleshoot slow or failed
requests. This starter kit is the reusable foundation underneath that kind
of tool: an importable client library, an Agentic Portal catalogue client,
three progressive examples, configuration through the environment, and a
mocked test suite you can extend. Build your own monitor, agent or app on
top of it.

## Extending it

- Add a chain by adding its name and Pocket slug to `CHAINS` in
  `pocket_client.py`. Slugs follow the supported chains list at
  https://docs.pocket.network/developers/supported-chains
- Add a method by calling `rpc.call(chain, method, params)` and converting
  the result, the way `block_number` and `balance` do.
- Send a real Agentic Portal call by following the live price and call
  instructions on the service page, using `prepare_call` output as your
  starting point.

## Links

- Pocket Network: https://pocket.network
- Agentic Portal catalogue: https://agent.pocket.network/services
- Developer docs: https://docs.pocket.network/developers/
- Supported chains: https://docs.pocket.network/developers/supported-chains

Built by Promise Chidiebube (PixelClipz), Pocket ambassador, for Pocket
Season 2 quest S2-HI-03. Scope preapproved by Jerry on 17 December 2026.
