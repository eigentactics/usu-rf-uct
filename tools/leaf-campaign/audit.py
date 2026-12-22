# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Verify the combined diagnostic's replacement ownership and original callers."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess

from integration_targets import MEMBERS
from packet import sdk_archive, tool

getter = runpy.run_path(str(Path(__file__).resolve().parents[1] / "audit-getter-link.py"))
linked_owner = getter["linked_owner"]
linked_owner_by_address = getter["linked_owner_by_address"]
object_sections = getter["object_sections"]
REACH_RECEIPTS = Path(__file__).resolve().parents[1] / "reach-receipts"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rust_helpers(build):
    cache = (build / "CMakeCache.txt").read_text()
    match = re.search(r"^C3_RUST_HELPERS:\w+=(.*)$", cache, re.M)
    return {name for name in (match[1].split(";") if match else ()) if name}


def replacement_owner(owner, name, rust, extra_source_callers=()):
    if name in rust:
        return owner.endswith(f"/libmain.a({name}.o)")
    return (owner.endswith(f"/libmain.a({name}.c.obj)") or
            (name in extra_source_callers and "/libmain.a(" in owner and owner.endswith(".c.obj)")))


def trusted_unit(owner, caller, local, units):
    """The trusted C function whose translation unit holds a static caller, or None.

    A file-local helper of a reconstructed C file (fill_disconnect_event, static in
    ieee80211_sta_new_state.c) is usually inlined into that file's own function, which the audit
    then sees as the caller. A build that keeps it out of line (C3_COVERAGE's
    -finstrument-functions does) shows the helper instead, whose object is not named after it.
    Attribute such a call to the unit's function when that function is itself trusted (a traced
    body, a helper or a --source-caller), exactly as if the helper had been inlined; the linked
    path check then continues from that function. Global symbols, Rust objects and units of
    untrusted C are not attributed."""
    if not local:
        return None
    match = re.search(r"/libmain\.a\(([^()/]+)\.c\.obj\)$", owner)
    if not match or match[1] == caller or match[1] not in units:
        return None
    return match[1]


def direct_transfer(line):
    """Return (pc, instruction bytes, opcode, target, callee) for an annotated transfer."""
    patterns = (
        # A direct call beyond jal's range remains auipc+jalr after relaxation.
        r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jalr)\s+-?\d+\(ra\)\s+# ([0-9a-f]+) <([^+>]+)>$",
        # Rust and C wrappers commonly relax a long tail call to auipc+jr through t1.
        r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jr)\s+-?\d+\([^)]*\)\s+# ([0-9a-f]+) <([^+>]+)>$",
        r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(jal|j)\s+([0-9a-f]+) <([^+>]+)>$",
    )
    for pattern in patterns:
        if match := re.match(pattern, line):
            return (int(match[1], 16), len(match[2]) // 2, match[3],
                    int(match[4], 16), match[5])
    return None


def add_observation(observed, name, return_address):
    """Merge duplicate slots when an instrumented helper is replaced by Rust.

    The generated probe can temporarily contain both the helper slot and the Rust slot. One is
    necessarily zero; keep the reached slot, while still rejecting conflicting observations.
    """
    previous = observed.get(name)
    if previous is not None and previous and return_address and previous != return_address:
        raise ValueError(f"conflicting observations for {name}")
    observed[name] = previous or return_address


def known_raw_reach_return(name, return_address, receipts=REACH_RECEIPTS):
    """Whether the C twin's public reach receipt already records this unresolved address."""
    path = Path(receipts) / f"{name}.json"
    if not path.is_file():
        return False
    expected = hex(return_address)
    return any(row.get("result") == "pass" and row.get("caller") == expected
               for row in json.loads(path.read_text()).get("observations", ()))


def audit(build, names, log=None, extra_source_callers=(), helpers=None,
          observation_callers=()):
    """helpers maps a traced C helper (no registry member of its own) to the retail local
    symbol it replaces, e.g. scan_add_ssid -> scan_add_ssid.isra.0."""
    helpers = dict(helpers or {})
    rust = rust_helpers(build)
    elf = build / "c3_diagnostic.elf"
    source_map = (build / "c3_diagnostic.map").read_text().split(
        "Linker script and memory map\n", 1)[1].split("Cross Reference Table\n", 1)[0]
    loaded = set(re.findall(r"^LOAD (.*[/\\]libnet80211\.a)$", source_map, re.M))
    stock = sdk_archive()
    if loaded:
        selected, = loaded
        selected = (build / selected).resolve()
        if selected == stock or digest(selected) == digest(stock):
            raise ValueError("the final link still selects the unmodified retail archive")
    else:
        # Archive-out (tools/archive-out/archive_out.cmake): libnet80211.a is not on the link
        # line, so no retail body can be linked from it (blob_bytes.py --require-out proves the map).
        selected = None
    defined = re.findall(r"^([0-9a-f]+)\s+([TtWw])\s+(\S+)$",
                         subprocess.check_output([tool("nm"), "--defined-only", elf], text=True), re.M)
    addresses = {name: int(addr, 16) for addr, _, name in defined}
    local = {name for _, kind, name in defined if kind == "t"} - \
        {name for _, kind, name in defined if kind != "t"}
    definitions = {}
    for _, _, name in defined:
        definitions[name] = definitions.get(name, 0) + 1
    sections = {member: (object_sections(stock, member),
                         object_sections(selected, member, allow_missing=True) if selected else {})
                for member in {MEMBERS[name] for name in names}}
    observation_callers = set(observation_callers)
    source_symbols = set(names) | set(helpers) | set(extra_source_callers) | observation_callers
    units = (set(names) | set(helpers) | set(extra_source_callers)) - rust
    traced = list(names) + [name for name in helpers if name not in names]
    callers = {name: {} for name in traced}
    unit_of = {}  # static C caller -> the trusted function of its unit (trusted_unit)
    dump = subprocess.check_output([tool("objdump"), "-d", elf], text=True)
    caller = None
    return_sites = {}
    indirect_return_sites = {}
    # Traced functions whose start address the code takes (e.g. libmesh's function table that
    # hostap_recv_mgmt.c's recv_assoc calls is_esp_mesh_assoc through).
    address_taken = set()
    for line in dump.splitlines():
        if match := re.fullmatch(r"[0-9a-f]+ <(.+)>:", line):
            caller = match[1]
        if (taken := re.search(r"\s(?:addi|lui|auipc|li|mv)\s.*# ([0-9a-f]+) <([^+>]+)>$", line)) and \
                taken[2] in callers and int(taken[1], 16) == addresses.get(taken[2]):
            address_taken.add(taken[2])
        transfer = direct_transfer(line)
        if not transfer and (match := re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+jalr\b", line)):
            pc = int(match[1], 16)
            indirect_return_sites[pc + len(match[2]) // 2] = (caller, pc)
        if transfer:
            pc, size, opcode, target, callee = transfer
            if opcode in ("jal", "jalr"):
                return_sites[pc + size] = (caller, callee, pc)
            if callee in callers and target == addresses[callee]:
                try:
                    owner = linked_owner(source_map, ".text." + caller, addresses[caller])
                except ValueError:
                    owner = linked_owner_by_address(source_map, addresses[caller])
                retail = owner.endswith((".o)", ".obj)")) and any(lib in owner for lib in ("libnet80211.a(", "libwpa_supplicant.a(", "libpp.a(", "libcore.a(", "libesp_wifi.a("))
                replacement = replacement_owner(owner, caller, rust, extra_source_callers)
                observation = caller in observation_callers and owner.endswith("/libmain.a(probe.c.obj)")
                unit = None if retail or replacement or observation else \
                    trusted_unit(owner, caller, caller in local and definitions[caller] == 1, units)
                if unit:
                    unit_of[caller] = unit
                if retail or replacement or observation or unit:
                    callers[callee][pc] = (caller, pc + size if opcode in ("jal", "jalr") else None)
    application_sha256 = digest(build / "c3_diagnostic.bin")
    observed = {}
    observed_all = {}
    if log:
        run = json.loads((log.parent / "run.json").read_text())
        if run["images"]["source"] != application_sha256:
            raise ValueError("board capture used a different source image")
        serial = log.read_text(errors="replace").splitlines()
        for expected in ("RATE controlled association passed", "RATE beacon workload passed",
                         "=== diagnostic finished without test errors ==="):
            if expected not in serial:
                raise ValueError(f"missing completion marker {expected!r}")
        for line in serial:
            if match := re.fullmatch(r"RATE caller (\w+) return=0x([0-9a-f]+)", line):
                add_observation(observed, match[1], int(match[2], 16))
            if match := re.fullmatch(r"RATE callers (\w+) returns=((?:0x[0-9a-f]+,?)*) more=(\d+)", line):
                if match[1] in observed_all:
                    raise ValueError(f"duplicate caller list for {match[1]}")
                observed_all[match[1]] = ([int(r, 16) for r in match[2].split(",") if r], int(match[3]))
        if set(observed) != set(traced):
            raise ValueError("serial trace symbol set differs from the requested functions")
    def attribute(name, ret):
        """Attribute one on-board return address to a linked call of name in this ELF."""
        parent, direct_callee, call_pc = return_sites.get(ret, (None, None, None))
        if direct_callee == name and call_pc in callers[name]:
            return dict(observed_caller=parent, call_address=hex(call_pc))
        # A tail transfer preserves the caller's caller return address.
        # The directly called function must own a linked tail to this body.
        tails = [pc for pc, (origin, nxt) in callers[name].items()
                 if origin == direct_callee and nxt is None]
        if len(tails) == 1:
            return dict(observed_caller=direct_callee, call_address=hex(tails[0]),
                        observed_upstream_caller=parent, upstream_call_address=hex(call_pc))
        if direct_callee is None and ret in indirect_return_sites and any(
                nxt is None for _, nxt in callers[name].values()):
            up_parent, up_pc = indirect_return_sites[ret]
            return dict(observed_caller=up_parent, observed_upstream_caller=up_parent,
                        upstream_call_address=hex(up_pc))
        # An indirect call (jalr through a function table) from a retail function or a trusted
        # C caller, to a body whose address the image takes.
        if direct_callee is None and ret in indirect_return_sites and name in address_taken:
            up_parent, up_pc = indirect_return_sites[ret]
            if up_parent in addresses:
                try:
                    owner = linked_owner(source_map, ".text." + up_parent, addresses[up_parent])
                except ValueError:
                    owner = linked_owner_by_address(source_map, addresses[up_parent])
            else:
                owner = ""
            retail = owner.endswith((".o)", ".obj)")) and any(
                lib in owner for lib in ("libnet80211.a(", "libwpa_supplicant.a(", "libpp.a(", "libcore.a(",
                                         "libesp_wifi.a(", "libmesh.a("))
            replacement = replacement_owner(owner, up_parent, rust, extra_source_callers)
            if retail or replacement:
                return dict(observed_caller=up_parent, call_address=hex(up_pc), indirect=True)
        # Some ESP-IDF callback dispatchers return from mask ROM, outside the application ELF's
        # attribution map. Accept only an exact address already published for this body's C twin;
        # the static linked-path check above remains independently mandatory.
        if known_raw_reach_return(name, ret):
            return dict(observed_caller=hex(ret), call_address=hex(ret),
                        prior_c_reach_address=True)
        raise ValueError(f"{name}: cannot attribute observed return address {ret:#x}")

    results = {}
    missing_linked_paths = []
    for name in traced:
        section = ".text." + name
        if name in helpers:
            # No member edit of its own: the retail clone must simply be gone from the link.
            member = None
            retail_symbol = helpers[name] or name
            if definitions.get(retail_symbol, 0) != (retail_symbol == name):
                raise ValueError(f"retail {retail_symbol} is still linked beside C {name}")
        else:
            member = MEMBERS[name]
            original, replaced = sections[member]
            if not original.get(section) or section in replaced:
                raise ValueError(f"{member} did not lose {section}")
        address = addresses[name]
        owner = linked_owner(source_map, section, address)
        if not replacement_owner(owner, name, rust) or name + "_retail" in addresses:
            raise ValueError(f"unexpected final owner or surviving retail alias for {name}")
        origins = {unit_of.get(origin, origin) for origin, _ in callers[name].values()}
        # The composed setup_rates replaces the only immediate retail caller
        # of is_support_rate. Verify there is still a path from retail into it.
        ancestors = set(origins)
        pending = list(origins.intersection(traced))
        while pending:
            parent = pending.pop()
            upstream = {unit_of.get(origin, origin) for origin, _ in callers[parent].values()} - ancestors
            pending.extend(upstream.intersection(traced))
            ancestors.update(upstream)
        if not ancestors.difference(source_symbols) and not ancestors.intersection(extra_source_callers):
            missing_linked_paths.append(name)
        record = dict(member=member or f"(helper replacing retail {helpers[name] or name})", source_object=owner, source_address=hex(address),
                      retail_callers=sorted(origins.difference(source_symbols)))
        if origins.intersection(source_symbols):
            record["source_callers"] = sorted(origins.intersection(source_symbols))
        if static := {origin: unit_of[origin] for origin, _ in callers[name].values() if origin in unit_of}:
            record["static_callers"] = dict(sorted(static.items()))
        if log and observed[name]:
            record.update(attribute(name, observed[name]))
            record["observed_return_address"] = hex(observed[name])
        elif log:
            record["observed_caller"] = None
        if log and name in observed_all:
            returns, more = observed_all[name]
            if observed[name] and observed[name] not in returns and not more:
                raise ValueError(f"{name}: last caller {observed[name]:#x} missing from its caller list")
            record["observed_callers"] = [dict(attribute(name, ret), observed_return_address=hex(ret))
                                          for ret in returns]
            record["unrecorded_distinct_callers"] = more
        results[name] = record
    if missing_linked_paths:
        raise ValueError("no linked path from retail to: " + ", ".join(missing_linked_paths))
    return dict(elf_sha256=digest(elf), application_sha256=application_sha256,
                retail_archive_sha256=digest(stock), linked_archive_sha256=digest(selected) if selected else None, functions=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("symbols", nargs="+", choices=MEMBERS)
    parser.add_argument("--serial", type=Path, help="also check on-board return addresses against final call sites")
    parser.add_argument("--retain-observations", type=Path, help="require bodies reached in a previous caller audit")
    parser.add_argument("--not-reached", action="append", default=[],
                        help="a retained body this workload provably skips (exempt from --retain-observations)")
    parser.add_argument("--source-caller", action="append", default=[],
                        help="source caller covered by a separate link audit")
    parser.add_argument("--observation-caller", action="append", default=[],
                        help="application workload caller trusted only for board return-address attribution")
    parser.add_argument("--helper", action="append", default=[], metavar="NAME[=RETAIL_SYMBOL]",
                        help="traced C helper with no registry member, and the retail local symbol it replaces "
                             "(default: the same name, which must then be defined exactly once)")
    parser.add_argument("--require-reached", action="append", default=[], metavar="NAME[=CALLER,...]",
                        help="fail unless the board observed NAME, from at least one of the listed linked callers")
    args = parser.parse_args()
    helpers = {name: retail or None for name, _, retail in (item.partition("=") for item in args.helper)}
    if args.require_reached and not args.serial:
        parser.error("--require-reached requires --serial")
    if args.retain_observations and not args.serial:
        parser.error("--retain-observations requires --serial")
    result = audit(args.build, args.symbols, args.serial, args.source_caller, helpers,
                   args.observation_caller)
    for requirement in args.require_reached:
        name, _, wanted = requirement.partition("=")
        row = result["functions"].get(name)
        if row is None:
            parser.error(f"--require-reached {name}: not a traced body")
        seen = {entry["observed_caller"] for entry in row.get("observed_callers", [])} | {row["observed_caller"]}
        seen.discard(None)
        if not seen:
            parser.error(f"required body {name} was not reached on the board")
        if wanted and not seen & set(wanted.split(",")):
            parser.error(f"required body {name} reached only from {sorted(seen)}, not {wanted}")
    if args.retain_observations:
        prior = json.loads(args.retain_observations.read_bytes())
        prior_archive = prior.get("retail_archive_sha256")
        if prior_archive is None and prior.get("schema") != "c3-rust-link-audit/1":
            parser.error("reference audit has neither a retail archive hash nor the reduced Rust audit schema")
        if prior_archive is not None and prior_archive != result["retail_archive_sha256"]:
            parser.error("reference audit belongs to a different retail archive")
        required = {name for name, row in prior["functions"].items() if row["observed_caller"]}
        required -= set(args.not_reached)
        reached = {name for name, row in result["functions"].items() if row["observed_caller"]}
        if required - reached:
            parser.error("lost caller observations: " + ", ".join(sorted(required - reached)))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
