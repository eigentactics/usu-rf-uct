#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Whole-crate Clippy sweep of the ESP32-C3 Rust libnet80211, per module and lint, as a ratchet.

Each Rust port compiles under its own `port_name` cfg (targets/esp32c3/rust/build-object.py), so
one `cargo clippy` sees only one configuration. The sweep runs clippy-driver once per port with
the same crate flags as the graded build, adds the panic and input-path lints as warnings, and
collects every diagnostic. A site seen under several cfgs counts once: findings are keyed by
(file, line, column, lint).

  panic sources       clippy::panic, unwrap_used, expect_used, unreachable, todo, unimplemented
  input-path lints    clippy::indexing_slicing, clippy::arithmetic_side_effects
  safety contract     clippy::not_unsafe_ptr_arg_deref (deny by default: a safe fn that
                      dereferences a raw-pointer argument), clippy::missing_safety_doc
  everything else     Clippy's default set and rustc's warnings, counted the same way, except
                      dead_code, unused_imports and unused_macros: whether an item is used depends
                      on which port's cfg is active, so those counts move with every new port
                      and say nothing about safety (CFG_ARTIFACTS)

`check` compares the tree with targets/esp32c3/rust/clippy-baseline.json and fails if any
(module, lint) count rises, if more ports fail to compile, or if a module absent from the
baseline has any panic-source, input-path or error-level finding. Improvements pass; run
`baseline` to record them, so the numbers only go down. The sweep needs the pinned toolchain's
clippy component (`rustup component add clippy --toolchain 1.100.1`); rust-toolchain.toml keeps
the minimal profile because its hash is bound into every Rust grade receipt.

    python3 -B tools/rust_clippy_audit.py report [-j N]
    python3 -B tools/rust_clippy_audit.py check [-j N]
    python3 -B tools/rust_clippy_audit.py baseline [-j N]
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
CRATE = ROOT / "targets/esp32c3/rust"
BASELINE = CRATE / "clippy-baseline.json"
PANIC_SOURCES = ("clippy::panic", "clippy::unwrap_used", "clippy::expect_used", "clippy::unreachable",
                 "clippy::todo", "clippy::unimplemented")
INPUT_PATH = ("clippy::indexing_slicing", "clippy::arithmetic_side_effects")
EXTRA_WARNINGS = PANIC_SOURCES + INPUT_PATH
CFG_ARTIFACTS = ("dead_code", "unused_imports", "unused_macros")


def build_object():
    return runpy.run_path(str(CRATE / "build-object.py"))


def clippy_command(port, metadata, crate_name):
    """The graded build's crate flags (build-object.py) with Clippy's extra lints as warnings."""
    command = ["clippy-driver", "--crate-name", crate_name(port), "--edition=2024",
               "--crate-type=lib", "--target=riscv32imc-unknown-none-elf",
               "--cfg", f'port_name="{port}"',
               "-C", "opt-level=s", "-C", "panic=abort", "-C", "codegen-units=1", "-C", "overflow-checks=on",
               "--emit", f"metadata={metadata}", "--error-format=json"]
    for lint in EXTRA_WARNINGS:
        command += ["-W", lint]
    return command + [str(CRATE / "src/lib.rs")]


def parse(stderr):
    """Clippy JSON diagnostics -> (findings, error lints). A finding is (file, line, column, lint, level)."""
    findings, errors = set(), set()
    for line in stderr.splitlines():
        if not line.startswith("{"):
            continue
        message = json.loads(line)
        code = (message.get("code") or {}).get("code")
        if message.get("$message_type") != "diagnostic" or not code or code in CFG_ARTIFACTS:
            continue
        span = next((s for s in message.get("spans", []) if s.get("is_primary")), None)
        if span is None:
            continue
        findings.add((Path(span["file_name"]).name, span["line_start"], span["column_start"], code,
                      message["level"]))
        if message["level"] == "error":
            errors.add(code)
    return findings, errors


def sweep_port(port, crate_name):
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(clippy_command(port, Path(tmp) / "out.rmeta", crate_name), cwd=CRATE,
                                capture_output=True, text=True)
    findings, errors = parse(result.stderr)
    return port, result.returncode, findings, errors


def summarize(results, modules=()):
    """Per-port sweep results -> {"modules": {module: {lint: sites}}, "failing_ports": [...]}.

    Every module in `modules` is listed even with no finding, so a clean module is held at zero."""
    sites, failing = set(), []
    for port, returncode, findings, _ in results:
        sites |= {(f, line, col, lint) for f, line, col, lint, _ in findings}
        if returncode:
            failing.append(port)
    counts = defaultdict(Counter, {module: Counter() for module in modules})
    for module, _, _, lint in sites:
        counts[module][lint] += 1
    return {"modules": {m: dict(sorted(c.items())) for m, c in sorted(counts.items())},
            "failing_ports": sorted(failing)}


def sweep(jobs=None, ports=None):
    build = build_object()
    ports = ports or build["FUNCTIONS"]
    with ThreadPoolExecutor(max_workers=jobs or os.cpu_count()) as pool:
        results = list(pool.map(lambda port: sweep_port(port, build["crate_name"]), ports))
    error_lints = sorted({lint for *_, errors in results for lint in errors})
    report = summarize(results, [path.name for path in sorted((CRATE / "src").glob("*.rs"))])
    report["error_lints"] = error_lints
    return report


def check(current, baseline):
    """Problems: a count that rose, more failing ports, or a new module with a forbidden finding."""
    problems = []
    error_lints = set(current.get("error_lints", ())) | set(baseline.get("error_lints", ()))
    old_modules = baseline.get("modules", {})
    for module, lints in sorted(current["modules"].items()):
        old = old_modules.get(module)
        if old is None:
            bad = {lint: n for lint, n in lints.items()
                   if lint in PANIC_SOURCES or lint in INPUT_PATH or lint in error_lints}
            if bad:
                problems.append(f"{module}: new module has " +
                                ", ".join(f"{n} {lint}" for lint, n in sorted(bad.items())))
            continue
        for lint, count in sorted(lints.items()):
            if count > old.get(lint, 0):
                problems.append(f"{module}: {lint} rose from {old.get(lint, 0)} to {count}")
    new_failures = sorted(set(current["failing_ports"]) - set(baseline.get("failing_ports", ())))
    if len(current["failing_ports"]) > len(baseline.get("failing_ports", ())) or new_failures:
        problems.append(f"ports failing Clippy rose from {len(baseline.get('failing_ports', ()))} to "
                        f"{len(current['failing_ports'])}; new: {', '.join(new_failures) or '-'}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("report", "check", "baseline"))
    parser.add_argument("-j", "--jobs", type=int)
    args = parser.parse_args()
    current = sweep(args.jobs)
    if args.command == "baseline":
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
    if args.command in ("report", "baseline"):
        totals = Counter()
        for module, lints in current["modules"].items():
            totals.update(lints)
            print(f"{module:32} " + ", ".join(f"{lint.removeprefix('clippy::')} {n}" for lint, n in lints.items()))
        print("total: " + ", ".join(f"{lint} {n}" for lint, n in totals.most_common()))
        print(f"failing ports: {len(current['failing_ports'])}; error lints: {', '.join(current['error_lints']) or '-'}")
        return 0
    problems = check(current, json.loads(BASELINE.read_text()))
    for problem in problems:
        print(problem)
    print(f"rust clippy ratchet: {len(current['modules'])} modules, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
