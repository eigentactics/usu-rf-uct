# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare complete getter probe sequences from retail and candidate ESP32-C3 images."""

import argparse
import re
from pathlib import Path


# Expected status, count, head ID, tail ID, number of fully released node groups,
# bulk count, and output record identities. A zero identity is an untouched buffer.
STEPS = {
    "empty":           (-1,  0, 0, 0, 0, 0, [0]),
    "public-null":     (258, 1, 1, 1, 0, 0, []),
    "singleton":       (0,   0, 0, 0, 1, 0, [1]),
    "empty-again":     (-1,  0, 0, 0, 1, 0, [0]),
    "first":           (0,   2, 2, 3, 1, 0, [1]),
    "second":          (0,   1, 3, 3, 2, 0, [2]),
    "discard-last":    (0,   0, 0, 0, 3, 0, []),
    "before-clear":    (0,   2, 2, 3, 1, 0, [1]),
    "clear-remainder": (0,   0, 0, 0, 3, 0, []),
    "after-clear":     (-1,  0, 0, 0, 3, 0, [0]),
    "bulk-limited":    (0,   0, 0, 0, 3, 2, [1, 2]),
}

ROW = re.compile(
    r"GETTER step=(?P<step>[a-z-]+) status=(?P<status>-?\d+) count=(?P<count>\d+) "
    r"head=(?P<head>-?\d+) tail=(?P<tail>-?\d+) freed=(?P<freed>[0-9a-f]{3}) "
    r"locked=(?P<locked>[0-9a-f]{3}) before_decrement=(?P<before_decrement>\d+) "
    r"bulk=(?P<bulk>\d+) record=(?P<record>-|[0-9a-f]+)"
)


def validate(path):
    lines = [line for line in path.read_text().splitlines() if line.startswith("GETTER ")]
    if len(lines) != len(STEPS) + 2 or lines[-1:] != ["GETTER PILOT PASS"]:
        raise ValueError(f"{path}: expected exactly one complete passing {len(STEPS)}-step sequence")
    image = re.fullmatch(r"GETTER PILOT image=(retail|mixed|removed)", lines[0])
    if image is None:
        raise ValueError(f"{path}: expected the build role before the first step")

    results = {}
    for (name, expected), line in zip(STEPS.items(), lines[1:-1]):
        match = ROW.fullmatch(line)
        if match is None or match["step"] != name:
            raise ValueError(f"{path}: expected step {name}, saw {line}")
        status, count, head, tail, released, bulk, identities = expected
        mask = (1 << (3 * released)) - 1
        single_dequeue = name in {"singleton", "first", "second", "discard-last", "before-clear"}
        required = dict(status=status, count=count, head=head, tail=tail, freed=mask, locked=mask,
                        before_decrement=3 if single_dequeue else 0, bulk=bulk)
        for field, value in required.items():
            actual = int(match[field], 16 if field in ("freed", "locked") else 10)
            if actual != value:
                raise ValueError(f"{path}: {name} {field} = {actual}, expected {value}")
        output = b"" if match["record"] == "-" else bytes.fromhex(match["record"])
        if len(output) != len(identities) * 92:
            raise ValueError(f"{path}: {name} has {len(output)} output bytes")
        for index, identity in enumerate(identities):
            record = output[92 * index:92 * (index + 1)]
            if identity == 0:
                if record != b"\xa5" * 92:
                    raise ValueError(f"{path}: {name} wrote into the output on an empty queue")
            elif (record[:6] != bytes.fromhex("0243335052") + bytes([identity]) or
                  record[6:39] != f"pilot-{identity}".encode().ljust(33, b"\0") or
                  record[39] != 1 + 5 * (identity - 1)):
                raise ValueError(f"{path}: {name} record {index + 1} contains the wrong AP")
        results[name] = output
    return image[1], results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retail", type=Path)
    parser.add_argument("candidates", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        role, reference = validate(args.retail)
        if role != "retail":
            raise ValueError(f"{args.retail}: reference role is {role}, expected retail")
        seen_roles = {role}
        for path in args.candidates:
            role, result = validate(path)
            if role in seen_roles:
                raise ValueError(f"{path}: repeated image role {role}")
            seen_roles.add(role)
            for name in STEPS:
                if result[name] != reference[name]:
                    raise ValueError(f"{path}: {name} record bytes differ from retail")
            print(f"{path}: {len(STEPS)} queue, ownership, and output checks match retail")
    except (ValueError, OSError) as error:
        parser.exit(1, f"GETTER PILOT FAIL: {error}\n")


if __name__ == "__main__":
    main()
