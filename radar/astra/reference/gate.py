# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Check the reference, timing and signal contrast. No radio access."""
from math import log10


class Stop(ValueError):
    """No usable comparison. Do not proceed."""


def require(ok, message):
    if not ok:
        raise Stop(message)


def fields(lines, name, count=1):
    prefix = f"REF {name} "
    rows = [dict(item.split("=", 1) for item in line.split()[2:])
            for line in lines if line.startswith(prefix)]
    require(len(rows) == count, f"expected {count} {name} replies")
    return rows


def power(lines, name, minimum, count=1):
    values = []
    for row in fields(lines, name, count):
        require(int(row["n"]) >= minimum and
                0 < int(row["lo"]) <= int(row["med"]) <= int(row["hi"]),
                f"incomplete {name} window")
        values.append(int(row["med"]))
    return values


def check(source, witness, dry):
    """Inputs are lists of stripped USB lines for one command per board."""
    frames = 2 if dry else 1
    for board, role in ((source, "s"), (witness, "w")):
        cfg, = fields(board, "cfg")
        require((cfg["role"], cfg["ch"], cfg["side"], cfg["qdbm"], cfg["gain"],
                 cfg["fft"]) == (role, "1", "0", "40", "159", "1"), "settings")
        require(board[-1] == "REF done" and "REF rejected" not in board, "incomplete")
    for sent in fields(source, "sent", frames):
        require(sent["rc"] == "0" and sent["result"] == "1" and sent["rate"] == "0"
                and 920 <= int(sent["elapsed"]) <= 9000, "send or ACK")
    for match in fields(witness, "match", frames):
        require(match["gain"] == "79" and match["fft"] == "0" and match["len"] == "91"
                and match["rate"] == "0" and 700 <= int(match["delay"]) <= 1250,
                "reference metadata")
    stats, = fields(witness, "stats")
    gated, = fields(witness, "gated")
    require(stats["own"] == "1" and gated["own"] == str(frames - 1)
            and stats["errors"] == gated["errors"] == "0" and gated["locked"] == "1",
            "window or gain error")
    prior = power(witness, "prior", 45, frames)
    frame = power(witness, "frame", 28, frames)
    require(min(frame) >= 2 * max(prior), "weak packet reference")
    if dry:
        marker, = fields(witness, "marker")
        require(0 < int(marker["offset"]) <= 1000, "timing uncertainty")
        return frame
    loop, = fields(source, "loopback")
    require(loop["ok"] == loop["off"] == "1" and loop["calls"] == "2"
            and int(loop["tone"]) == 0x20070020 and int(loop["sample"]) == 2500
            and 60000 <= int(loop["at"]) <= 60500 and int(loop["hold"]) == 4400
            and 4400 <= int(loop["entire"]) <= 6000 and (int(loop["i"]) or int(loop["q"])),
            "local tone check")
    off = [power(witness, k, 95)[0] for k in ("before", "after")]
    on = [power(witness, k, 45)[0] for k in ("early", "middle", "late")]
    # Use raw on power against background-subtracted frame power. A quiet
    # window could mean no radiation or a missed tone. Never pass silence.
    require(min(on) >= 2 * max(off), "no distinct rise across all three windows")
    require(max(on) <= frame[0] - prior[0], "cannot bound tone below frame")
    return 10 * log10(max(on) / (frame[0] - prior[0]))


def review(source, witness, dry):
    """Review one pair of USB replies. This never authorizes another burst."""
    try:
        value = check(source, witness, dry)
    except Stop:
        raise
    except (ValueError, KeyError, IndexError, OverflowError) as exc:
        raise Stop("bad reply") from exc
    if dry:
        return "Reference and marker checks passed"
    return f"Maximum median relative to net frame power {value:+.2f} dB. Attribution still required."


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("witness", type=Path)
    parser.add_argument("--dry", action="store_true", help="expect two normal frames")
    args = parser.parse_args()
    try:
        print(review(args.source.read_text().splitlines(), args.witness.read_text().splitlines(),
                     args.dry))
    except Stop as exc:
        parser.exit(1, f"Stop. {exc}\n")
