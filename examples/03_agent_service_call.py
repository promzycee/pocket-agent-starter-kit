"""Example 03: browse the Agentic Portal and prepare a pay per call request.

Run from the repository root:

    python3 examples/03_agent_service_call.py

This fetches the live Agentic Portal catalogue, prints real services an AI
agent can buy per call, then prepares one AgentSearch request in dry run
mode. Dry run is the safe default: nothing is sent and nothing is charged.
A real paid call is a deliberate step you take in your own code with your
own payment setup, following the service page instructions.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pocket_client import AgenticPortal, PocketError


def main():
    portal = AgenticPortal()
    try:
        services = portal.list_services()
    except PocketError as error:
        print(f"Catalogue fetch failed: {error}")
        return 1
    print(f"Agentic Portal catalogue: {len(services)} services live.")
    print("First services an agent can buy per call:")
    for service in services[:8]:
        print(f"- {service['name']}: {service['url']}")
    print()
    prepared = portal.prepare_call(
        "AgentSearch", {"query": "Pocket Network pay per call for AI agents"}
    )
    print("Prepared AgentSearch request, dry run, nothing sent or charged:")
    print(json.dumps(prepared, indent=2))
    print()
    print(
        "Live prices per call are shown on each service page in the "
        "catalogue. Paid pay per call is the production route. The free "
        "public RPC endpoint is only a limited trial."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
