"""Example 01: your first Pocket RPC call.

Run from the repository root:

    python3 examples/01_first_rpc_call.py

It asks Pocket for the latest Ethereum block number and chain ID through
the public trial endpoint. No account, no key, nothing to install.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pocket_client import PocketError, PocketRPC


def main():
    rpc = PocketRPC()
    try:
        block = rpc.block_number("ethereum")
        chain_id = rpc.chain_id("ethereum")
    except PocketError as error:
        print(f"First call failed: {error}")
        return 1
    print("First Pocket RPC call succeeded.")
    print(f"Chain: ethereum (chain ID {chain_id})")
    print(f"Latest block: {block}")
    print(f"Endpoint: {rpc.endpoint_for('ethereum')}")
    print(
        "Note: the public endpoint is a limited trial with tight rate "
        "limits. For production traffic, set POCKET_ENDPOINT_TEMPLATE to "
        "your paid pay per call endpoint. Your code stays the same."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
