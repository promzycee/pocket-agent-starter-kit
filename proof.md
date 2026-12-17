# HI-03 Proof: Pocket Agent Starter Kit

Quest: S2-HI-03, Build or Extend a Pocket Developer Starter Kit, 500 XP.
Scope preapproved by Jerry on 17 December 2026, with the conditions that the
final starter kit is functional, reproducible, and includes testing
evidence. This file is that evidence. All runs below are real, recorded on
17 December 2026, times in UTC.

## What was built

- `pocket_client.py`: standard library only client. `PocketRPC` covers
  Ethereum, Base, Arbitrum, Polygon and Optimism with timeouts, limited
  retries and plain English errors. `AgenticPortal` fetches the live
  catalogue at https://agent.pocket.network/services and prepares pay per
  call requests in dry run mode. Configuration is environment based, no
  secrets in code.
- `examples/01_first_rpc_call.py`, `examples/02_chain_health.py`,
  `examples/03_agent_service_call.py`: progressive runnable examples.
- `tests/test_pocket_client.py`: 17 unit tests, network mocked.
- `README.md`, `.env.example`, `.gitignore`.

Access model in all docs: paid pay per call is the production route, the
free public endpoint is a limited trial only.

## Unit tests, 19:10:10 UTC, 17 December 2026

Command: `python3 -m unittest discover -s tests -v`

Result: 17 tests ran in 0.011s, OK, exit code 0. Coverage includes config
defaults and environment overrides, template and timeout validation, chain
slugs, block number and balance conversion, bad address rejected before any
network call, plain English chain errors, 404 slug explanation, retry then
success, rate limit message pointing to the paid route, per chain health
reporting, catalogue parsing, empty catalogue error, and dry run safety.

## Example 01 live, 19:10:12 UTC

Command: `python3 examples/01_first_rpc_call.py`

```text
First Pocket RPC call succeeded.
Chain: ethereum (chain ID 1)
Latest block: 26652064
Endpoint: https://eth.api.pocket.network
```

## Example 02 live, 19:10:12 UTC

Command: `python3 examples/02_chain_health.py`

```text
Pocket chain health check
-------------------------
ethereum   OK    block 26652064 in 0.7s
base       OK    block 71721204 in 0.65s
arbitrum   OK    block 534242574 in 0.8s
polygon    OK    block 99219396 in 0.67s
optimism   OK    block 160967920 in 0.66s
-------------------------
5 of 5 chains healthy.
```

All five chains answered through Pocket public endpoints in under a second
each. An earlier probe the same evening confirmed the same five slugs:
ethereum 26652062, base 71721081, arbitrum 534242483, polygon 99219380,
optimism 160967908.

## Example 03 live catalogue, dry run call, 19:10:12 UTC

Command: `python3 examples/03_agent_service_call.py`

```text
Agentic Portal catalogue: 122 services live.
First services an agent can buy per call:
- Academic Literature Search: https://agent.pocket.network/services/literature-search
- Address Standardization: https://agent.pocket.network/services/address-standardization
- Agent Trust and Compliance: https://agent.pocket.network/services/agent-trust
- AgentSearch: https://agent.pocket.network/services/agentsearch-web-search-v1
- AgentSearch Web Extract: https://agent.pocket.network/services/agentsearch-web-extract-v1
- AgentSearch Web Render: https://agent.pocket.network/services/agentsearch-web-render-v1
- Akash Network CometBFT and LCD: https://agent.pocket.network/services/akash
- Arbitrum One Mainnet JSON-RPC: https://agent.pocket.network/services/arb-one
```

The prepared AgentSearch request printed with `"dry_run": true` and the note
that nothing was sent and nothing was charged. Browsing the catalogue is
free. A real paid call is deliberately left to the developer's own code and
payment setup, following the live price on the service page.

## Clean reproduction, 19:10:20 UTC

The repository folder was copied fresh to `/tmp/hi03-clean`, caches removed,
and run there with no setup:

- `python3 -m unittest discover -s tests`: 17 tests, OK.
- `python3 examples/01_first_rpc_call.py`: succeeded, Ethereum block
  26652064, chain ID 1.
- `python3 examples/02_chain_health.py`: 5 of 5 chains healthy.

## Checks

- Em dash grep across the repository: 0 matches.
- Secret grep for private keys, mnemonics, API keys and tokens: no secrets
  found. The only wallet address in the kit is a public example address in
  docs and tests.
- Standard library only: imports are json, os, re, time, urllib, plus
  unittest and mock in tests.

## Honest limitations

- Live evidence uses the public trial endpoint, which has tight rate
  limits. Production use needs paid pay per call access, set through
  `POCKET_ENDPOINT_TEMPLATE`.
- The catalogue client reads the structured data the catalogue page
  publishes. If that page format changes, `list_services` raises a plain
  English error pointing at the catalogue URL instead of failing silently.
- Example 03 prepares a paid call, it does not send one. No money was spent
  building or testing this kit.
- Five chains are wired in by default. More chains are one line each in
  `CHAINS`, following the Pocket supported chains list.
