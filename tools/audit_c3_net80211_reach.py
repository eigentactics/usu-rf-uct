#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Attribute on-board callers of the entry-traced Rust libnet80211 (C3_NET80211_TRACE=ON).

A reach image links `libnet80211_rust.a` built from entry-traced Rust objects
(tools/net80211.cmake). Before any traced object is built, its untraced twin is rebuilt from
the same source and must reproduce the receipt's `object_sha256`. This audit then checks, for
every traced port the final ELF links:

  * its final owner is exactly `c3-net80211/libnet80211_rust.a(<port>.o)`, defined once;
  * its traced object's manifest says trace=true and its untraced twin's object hash equals the
    Rust ledger's `object_sha256` (so the traced code is the graded code plus the entry probe);
  * the board's first observed return address for the port's entry (the probe's C3_COVERAGE
    table, "COVER fn=0x... caller=0x...", keyed by function address, so no trace-table
    reference can pull a port into the link or keep it alive) is a call site in this ELF: a direct call of the port, a linked tail transfer to it from the
    function that was called there, or an indirect call (jalr) whose callee the trace entered.

Return addresses outside the ELF's code (mask ROM dispatchers) are not attributed: the port is
reported unreached rather than guessed. The output is the reduced public link audit
(schema c3-rust-link-audit/1) that tools/grade_receipts.py binds Rust reach receipts to.

    python3 -B tools/audit_c3_net80211_reach.py BUILD CAPTURE --workload c3-rust-21/NAME \\
        --json evidence/c3-rust-21/link-audit.json
"""

import argparse
import bisect
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

ROOT = Path(__file__).resolve().parent.parent
OWNERS = runpy.run_path(str(ROOT / "tools/link_owners.py"), run_name="c3_net80211_reach_owners")
# ESP-IDF's strong platform implementations of five weak libnet80211 defaults (owner-bound in
# tools/audit_c3_net80211.py): the Rust port of such a body is not the one the image runs.
PLATFORM_OVERRIDES = runpy.run_path(str(ROOT / "tools/audit_c3_net80211.py"),
                                    run_name="c3_net80211_reach_ownership")["PLATFORM_OVERRIDES"]
ARCHIVE_SHA256 = "ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290"
SCHEMA = "c3-rust-link-audit/1"
OWNER_PREFIX = "c3-net80211/libnet80211_rust.a("
COMPLETION_MARKERS = ("RATE controlled association passed", "RATE beacon workload passed",
                      "=== diagnostic finished without test errors ===")
# Application workload callers: the diagnostic's own public-API workload steps.
APPLICATION_OBJECTS = ("libmain.a(probe.c.obj)", "libmain.a(reach_workloads.c.obj)")
COVER_LINE = re.compile(r"COVER fn=0x([0-9a-f]+) caller=0x([0-9a-f]+)")
COVER_DONE = re.compile(r"COVER done functions=(\d+) overflow=(\d+)")
TRANSFERS = (
    # auipc+jalr long call, annotated with its target
    (re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jalr)\s+-?\d+\(ra\)\s+# ([0-9a-f]+) <([^+>]+)>$"), True),
    # auipc+jr long tail
    (re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jr)\s+-?\d+\([^)]*\)\s+# ([0-9a-f]+) <([^+>]+)>$"), True),
    (re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jal|j)\s+([0-9a-f]+) <([^+>]+)>$"), True),
)
INDIRECT_CALL = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(c\.)?jalr\b(?!.*# [0-9a-f]+ <)")
FUNCTION = re.compile(r"^([0-9a-f]+) <(.+)>:$")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tool(name):
    return os.environ.get("C3_TOOL_PREFIX", "riscv32-esp-elf-") + name


INDIRECT_TAIL = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(c\.)?jr\s+(?!ra\b)\w+\s*$")


def parse_disassembly(text):
    """Return (return_sites, tails, indirect_tails, labels) from `objdump -d` text.

    return_sites maps a call's return address to (calling function, direct target address or
    None, call pc). tails maps a function's start address to {direct tail-transfer target
    address: pc}; indirect_tails maps it to the pcs of its register tail jumps (jr through a
    callback or table slot, not a return). labels maps start addresses to objdump's names.
    """
    return_sites, tails, indirect_tails, labels = {}, {}, {}, {}
    current = start = None
    for line in text.splitlines():
        if match := FUNCTION.match(line):
            current, start = match[2], int(match[1], 16)
            labels[start] = current
            continue
        for pattern, _ in TRANSFERS:
            if match := pattern.match(line):
                pc, size, opcode, target = int(match[1], 16), len(match[2]) // 2, match[3], int(match[4], 16)
                if opcode in ("jal", "jalr"):
                    return_sites[pc + size] = (current, target, pc)
                else:
                    tails.setdefault(start, {}).setdefault(target, pc)
                break
        else:
            if match := INDIRECT_CALL.match(line):
                pc, size = int(match[1], 16), len(match[2]) // 2
                return_sites[pc + size] = (current, None, pc)
            elif match := INDIRECT_TAIL.match(line):
                indirect_tails.setdefault(start, []).append(int(match[1], 16))
    return return_sites, tails, indirect_tails, labels


def attribute(address, ret, return_sites, tails, indirect_tails, labels):
    """Attribute one observed return address to the call that entered the port at `address`.

    Returns None rather than guess.
    """
    site = return_sites.get(ret)
    if site is None:
        return None
    caller, target, pc = site
    if target == address:
        return {"observed_caller": caller, "call_address": hex(pc)}
    if target is not None:
        # The function called at this site tail-transferred to the port; ra still names the
        # site. The port's caller is the called function, at its tail transfer.
        callee = labels.get(target)
        tail = tails.get(target, {}).get(address)
        if tail is not None:
            return {"observed_caller": callee, "call_address": hex(tail),
                    "observed_upstream_caller": caller, "upstream_call_address": hex(pc)}
        # A dispatcher (callback slot or action table) entered the port by a register tail
        # jump. Only an unambiguous one is attributed.
        jumps = indirect_tails.get(target, [])
        if len(jumps) == 1:
            return {"observed_caller": callee, "call_address": hex(jumps[0]), "indirect": True,
                    "observed_upstream_caller": caller, "upstream_call_address": hex(pc)}
        return None
    return {"observed_caller": caller, "call_address": hex(pc), "indirect": True}


def parse_serial(lines):
    """Map function address -> first caller's return address from one complete COVER dump."""
    observed, done = {}, None
    for line in lines:
        line = line.strip()
        if match := COVER_LINE.fullmatch(line):
            function, caller = int(match[1], 16), int(match[2], 16)
            if function in observed:
                raise ValueError(f"duplicate coverage record for {function:#x}")
            observed[function] = caller
        elif match := COVER_DONE.fullmatch(line):
            if done is not None:
                raise ValueError("more than one coverage dump")
            done = (int(match[1]), int(match[2]))
    if done is None:
        raise ValueError("no complete coverage dump")
    if done != (len(observed), 0):
        raise ValueError(f"coverage dump incomplete or overflowed: {done}, {len(observed)} records")
    return observed


def audit(build, capture, workload, ledger_path=ROOT / "ledger/esp32c3-rust.json"):
    build, capture = Path(build), Path(capture)
    elf, application = build / "c3_diagnostic.elf", build / "c3_diagnostic.bin"
    application_sha256 = sha256(application)
    run = json.loads((capture / "run.json").read_text())
    if run["images"]["source"] != application_sha256:
        raise ValueError("board capture used a different source image")
    outcome = json.loads((capture / "outcome.json").read_text())
    outcomes = {role: ("pass" if row.get("outcome") == "passed" else row.get("outcome"))
                for role, row in outcome["scenarios"].items()}
    if set(outcomes) != {"retail", "source"} or set(outcomes.values()) != {"pass"}:
        raise ValueError(f"paired run did not pass: {outcomes}")
    serial = (capture / "source-serial.log").read_text(errors="replace").splitlines()
    stripped = {line.strip() for line in serial}
    for marker in COMPLETION_MARKERS:
        if marker not in stripped:
            raise ValueError(f"missing completion marker {marker!r}")
    cover = parse_serial(serial)

    cache = (build / "CMakeCache.txt").read_text()
    if not re.search(r"^C3_NET80211:\w+=rust$", cache, re.M) or \
            not re.search(r"^C3_NET80211_TRACE:\w+=(ON|TRUE|1)$", cache, re.M):
        raise ValueError("build is not an entry-traced C3_NET80211=rust image")
    ledger = json.loads(Path(ledger_path).read_text())["entries"]
    if not re.search(r"^C3_COVERAGE:\w+=(ON|TRUE|1)$", cache, re.M):
        raise ValueError("entry-traced image was built without the C3_COVERAGE table")
    traced = sorted(path.stem for path in (build / "c3-net80211/rust").glob("*.o"))
    if set(traced) != set(ledger):
        raise ValueError("the traced archive does not hold exactly the Rust ledger's ports")

    nm = subprocess.check_output([tool("nm"), "--defined-only", str(elf)], text=True)
    addresses, definitions = {}, {}
    for address, kind, symbol in (line.split() for line in nm.splitlines() if len(line.split()) == 3):
        if kind in "TtWw":
            addresses.setdefault(symbol, int(address, 16))
            definitions[symbol] = definitions.get(symbol, 0) + 1
    ranges = OWNERS["map_ranges"]((build / "c3_diagnostic.map").read_text())
    starts = [row[0] for row in ranges]
    owner_of = lambda address: OWNERS["owner"](ranges, starts, address)
    return_sites, tails, indirect_tails, labels = parse_disassembly(
        subprocess.check_output([tool("objdump"), "-d", str(elf)], text=True))

    results, unattributed = {}, {}
    for name in traced:
        if name not in ledger:
            raise ValueError(f"{name}: traced but not in the Rust ledger")
        if name not in addresses:
            continue
        owner = owner_of(addresses[name]) or ""
        if name in PLATFORM_OVERRIDES and owner.endswith(PLATFORM_OVERRIDES[name]):
            continue
        if not owner.endswith(f"{OWNER_PREFIX}{name}.o)") or definitions[name] != 1:
            raise ValueError(f"{name}: final owner {owner!r} is not its traced Rust object")
        traced_manifest = json.loads((build / f"c3-net80211/rust/{name}.json").read_text())
        twin_manifest = json.loads((build / f"c3-net80211/rust-untraced/{name}.json").read_text())
        if traced_manifest.get("trace") is not True or twin_manifest.get("trace") is not False:
            raise ValueError(f"{name}: object manifests are not a traced/untraced pair")
        if twin_manifest["object"]["sha256"] != ledger[name]["object_sha256"]:
            raise ValueError(f"{name}: untraced twin does not reproduce the graded object")
        if traced_manifest["inputs"] != twin_manifest["inputs"]:
            raise ValueError(f"{name}: traced and untraced objects came from different sources")
        if sha256(build / f"c3-net80211/rust/{name}.o") != traced_manifest["object"]["sha256"]:
            raise ValueError(f"{name}: linked traced object differs from its manifest")
        record = {
            "member": ledger[name]["member"],
            "source_object": f"{OWNER_PREFIX}{name}.o)",
            "source_address": hex(addresses[name]),
            "object_sha256": ledger[name]["object_sha256"],
            "traced_object_sha256": traced_manifest["object"]["sha256"],
            "observed_caller": None,
        }
        ret = cover.get(addresses[name], 0)
        if ret:
            found = attribute(addresses[name], ret, return_sites, tails, indirect_tails, labels)
            if found is None:
                unattributed[name] = hex(ret)
            else:
                caller_owner = owner_of(addresses.get(found["observed_caller"], -1)) or ""
                if caller_owner.endswith(APPLICATION_OBJECTS):
                    found["application_caller"] = True
                record.update(found)
                record["observed_return_address"] = hex(ret)
        results[name] = record
    return {
        "schema": SCHEMA,
        "workload": workload,
        "outcomes": outcomes,
        "elf_sha256": sha256(elf),
        "application_sha256": application_sha256,
        "retail_archive_sha256": ARCHIVE_SHA256,
        "linked_archive_sha256": sha256(build / "c3-net80211/libnet80211_rust.a"),
        "traced_ports": len(traced),
        "linked_traced_ports": len(results),
        "reached_ports": sum(1 for row in results.values() if row["observed_caller"]),
        "unattributed_returns": unattributed,
        "functions": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("capture", type=Path, help="capture-passive-pair.py output directory")
    parser.add_argument("--workload", required=True)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = audit(args.build, args.capture, args.workload)
    text = json.dumps(report, indent=2) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text)
    print(f"{report['reached_ports']} of {report['linked_traced_ports']} linked traced Rust ports reached "
          f"({report['traced_ports']} traced); {len(report['unattributed_returns'])} unattributed returns")


if __name__ == "__main__":
    main()
