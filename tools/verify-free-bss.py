# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Verify the pinned C3 BSS destructor's allocation releases against its retail trace."""

import argparse
from pathlib import Path


def verify(path, role, expected):
    rows = [line for line in path.read_text().splitlines() if line.startswith("FREE BSS ")]
    expected = [f"FREE BSS image={role}", *expected, "FREE BSS PASS"]
    for got, want in zip(rows, expected):
        if got != want:
            raise ValueError(f"{path}: expected {want!r}, observed {got!r}")
    if len(rows) != len(expected):
        raise ValueError(f"{path}: expected {len(expected)} probe rows, observed {len(rows)}")
    return rows[1:-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retail", type=Path)
    parser.add_argument("source", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        # N is the node. A and B identify the actual allocations stored at +52 and +56.
        cases = [f"FREE BSS mask={mask} status=0 order={order} null_frees=0 "
                 f"locked={1 | (mask << 1):x} empty=1"
                 for mask, order in enumerate(("N", "AN", "BN", "ABN"))]
        cases.append("FREE BSS null_entry returned=1 frees=0")
        reference = verify(args.retail, "retail", cases)
        if args.source:
            verify(args.source, "source", reference)
            print(f"{args.source}: all five destructor cases match retail")
        else:
            print(f"{args.retail}: verified all five retail destructor cases")
    except (OSError, ValueError) as err:
        parser.exit(1, f"FREE BSS FAIL: {err}\n")


if __name__ == "__main__":
    main()
