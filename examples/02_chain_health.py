"""Example 02: health check across five chains.

Run from the repository root:

    python3 examples/02_chain_health.py

Checks Ethereum, Base, Arbitrum, Polygon and Optimism through Pocket in
one run. A failing chain is reported in plain English and never hides the
others. This is the pattern an agent or app uses before trusting an
endpoint with real work.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pocket_client import PocketRPC


def main():
    rpc = PocketRPC()
    print("Pocket chain health check")
    print("-------------------------")
    results = rpc.health()
    for entry in results:
        if entry["ok"]:
            print(
                f"{entry['chain']:<10} OK    block {entry['block_number']} "
                f"in {entry['seconds']}s"
            )
        else:
            print(f"{entry['chain']:<10} FAIL  {entry['error']}")
    healthy = sum(1 for entry in results if entry["ok"])
    print("-------------------------")
    print(f"{healthy} of {len(results)} chains healthy.")
    return 0 if healthy else 1


if __name__ == "__main__":
    raise SystemExit(main())
