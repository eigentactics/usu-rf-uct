#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bisect a board-level divergence by keeping whole libnet80211.a members retail.

Builds a hybrid of the reconstructed diagnostic in which the named members keep
their retail code (and data) and every C source defining one of their globals is
left out, then flashes it and runs the workload once. Repeat with halves of the
member list to find which reconstruction breaks a workload that retail passes.

    python3 -B tools/hybrid_board.py --port /dev/serial/by-id/<your-board> --interface wlp4s0 \\
        --keep wl_cnx.o ieee80211_sta.o --output local/hybrid/run-1

The source build (default local/cumulative-check/removed) supplies the C3_*
settings and the object-to-member map. Environment: the C3_AP_*/C3_PROBE_*
variables used for that build. Pass if the probe prints the --expect line.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS = ROOT / "tools"
TOOLS = sorted(Path.home().glob(".espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin"))
STOCK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / "components/esp_wifi/lib/esp32c3/libnet80211.a"


def nm_globals(path):
    out = subprocess.run([str(TOOLS[-1] / "riscv32-esp-elf-nm"), "--defined-only", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return {p[2] for p in (l.split() for l in out.splitlines()) if len(p) == 3 and p[1] in "TDBRGSVW"}


def member_globals():
    members = subprocess.run(["ar", "t", str(STOCK)], capture_output=True, text=True, check=True).stdout.split()
    table = {}
    import tempfile
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(["ar", "x", str(STOCK)], cwd=work, check=True)
        for member in members:
            if member.endswith(".o"):
                table[member] = nm_globals(Path(work) / member)
    return table


def member_imports(members):
    """Undefined symbols of the kept retail members."""
    import tempfile
    names = set()
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(["ar", "x", str(STOCK), *members], cwd=work, check=True)
        for member in members:
            out = subprocess.run([str(TOOLS[-1] / "riscv32-esp-elf-nm"), "-u", str(Path(work) / member)],
                                 capture_output=True, text=True, check=True).stdout
            names |= {l.split()[-1] for l in out.splitlines() if l.strip()}
    return sorted(names)


def source_members(build):
    """{source path: set(members)} for C sources defining retail member globals."""
    owners = {}
    by_member = member_globals()
    owner_of = {}
    for member, names in by_member.items():
        for name in names:
            owner_of.setdefault(name, set()).add(member)
    for entry in json.loads((build / "compile_commands.json").read_text()):
        source = entry["file"]
        if "/esp-idf/components/" in source or not source.endswith(".c"):
            continue
        obj = Path(entry["directory"]) / entry["output"]
        if not obj.exists():
            continue
        members = set()
        for name in nm_globals(obj):
            members |= owner_of.get(name, set())
        if members:
            owners[source] = members
    return owners


def cache_settings(build):
    settings = []
    for line in (build / "CMakeCache.txt").read_text().splitlines():
        if (m := re.match(r"^(C3_[A-Z0-9_]+):[A-Z]+=(.*)$", line)) and m.group(1) not in (
                "C3_KEEP_RETAIL_MEMBERS", "C3_DROP_SOURCES", "C3_COVERAGE"):
            settings += ["-D", f"{m.group(1)}={m.group(2)}"]
    return settings


def load_capture():
    spec = importlib.util.spec_from_file_location("capture_pair", ANALYSIS / "capture-passive-pair.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ANALYSIS))
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=Path, required=True)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--keep", nargs="*", default=[], help="members to keep retail")
    parser.add_argument("--keep-all-but", nargs="*", help="keep every member except these")
    parser.add_argument("--keep-function", nargs="*", default=[],
                        help="keep these single functions retail (drops rate_helpers/<name>.c)")
    parser.add_argument("--source-build", type=Path, default=ROOT / "local/cumulative-check/removed")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expect", default="RATE softap client passed")
    parser.add_argument("--restore", type=Path, default=ROOT / "build/esp32c3_prime.bin")
    parser.add_argument("--no-board", action="store_true", help="build only")
    args = parser.parse_args()
    owners = source_members(args.source_build)
    all_members = sorted({m for ms in owners.values() for m in ms})
    keep = set(args.keep)
    if args.keep_all_but is not None:
        keep = set(all_members) - set(args.keep_all_but)
    drop = sorted(src for src, ms in owners.items() if ms & keep)
    mixed = sorted(src for src in drop if owners[src] - keep)
    if mixed:
        raise SystemExit(f"sources span kept and replaced members: {mixed[:5]}")
    function_sources = [str(ROOT / "targets/esp32c3/baseline/main/rate_helpers" / f"{name}.c") for name in args.keep_function]
    drop = sorted(set(drop) | {s for s in function_sources if s in owners})
    ledger = json.loads((ANALYSIS / "replacements.json").read_text())["entries"]
    kept_function_members = {ledger[name]["member"] for name in args.keep_function}
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    drop_file = args.output / "drop-sources.txt"
    drop_file.write_text("".join(f"{s}\n{Path(s).name}\n" for s in drop))
    # Kept bodies import other retail symbols; siblings removed from their member now live in C.
    siblings = {re.sub(r"(\.(constprop|isra|part)\.\d+)+$", "", key.split("@")[0])
                for key, e in ledger.items() if e["member"] in kept_function_members
                and key not in args.keep_function and "." not in re.sub(r"(\.(constprop|isra|part)\.\d+)+$", "", key)}
    forced = sorted(set(member_imports(sorted(keep | kept_function_members))) | siblings)
    variant = hashlib.sha256(" ".join(sorted(keep) + ["fn:" + f for f in sorted(args.keep_function)]).encode()).hexdigest()[:12]
    build = ROOT / "local/hybrid/build" / variant
    cmd = ["idf.py", "-C", str(ROOT / "targets/esp32c3/baseline"), "-B", str(build), "-D", f"SDKCONFIG={build}/sdkconfig",
           *cache_settings(args.source_build), "-D", f"C3_KEEP_RETAIL_MEMBERS={';'.join(sorted(keep))}",
           "-D", f"C3_DROP_SOURCES={drop_file}", "-D", f"C3_KEEP_RETAIL_FUNCTIONS={';'.join(args.keep_function)}",
           "-D", f"C3_HYBRID_UNDEFINED={';'.join(forced)}", "build"]
    with (args.output / "build.log").open("w") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    image = build / "c3_diagnostic.bin"
    summary = dict(keep=sorted(keep), keep_functions=sorted(args.keep_function), dropped_sources=len(drop), image=str(image),
                   image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())
    if args.no_board:
        print(json.dumps(summary, indent=1))
        return
    cap = load_capture()
    ssid, bssid = os.environ["C3_AP_SSID"], os.environ["C3_AP_BSSID"]
    channel, psk = int(os.environ["C3_SCAN_CHANNEL"]), os.environ.get("C3_AP_PSK") or None
    with ExitStack() as stack:
        cap.lock(stack, f"c3-{args.port.name}.lock")
        cap.lock(stack, f"c3-ap-{args.interface}.lock")
        ap = cap.add_access_point(stack, args.interface, channel, "wpa2-ccmp" if psk else "open", ssid, False, psk)
        sta = cap.add_softap_client(stack, args.interface, os.environ["C3_PROBE_SSID"], os.environ["C3_PROBE_PSK"])
        stack.callback(cap.restore_platform, args.port, args.restore, args.output, print)
        cap.flash(args.port, image, args.output / "flash.log")
        joiner = cap.SoftapJoiner(ap, sta, args.output / "softap.log")
        log = args.output / "serial.log"
        try:
            cap.capture(args.port, log, lambda line: line == cap.STATUS_LINE, on_line=joiner, timeout=150)
        except (RuntimeError, TimeoutError) as exc:
            summary["capture_error"] = str(exc)
        finally:
            try:
                joiner.finish()
            except Exception as exc:  # the verdict comes from the serial log
                summary["joiner_error"] = str(exc)
        text = log.read_text(errors="replace")
        summary["passed"] = args.expect in text
    (args.output / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(("PASS" if summary["passed"] else "FAIL"), "keep members:", " ".join(sorted(keep)) or "(none)",
          "functions:", " ".join(args.keep_function) or "(none)")


if __name__ == "__main__":
    main()
