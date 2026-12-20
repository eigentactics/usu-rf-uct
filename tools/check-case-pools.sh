#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Tier 2: generated case pools are reproducible, and stored libsmartconfig chains replay. For each sample in oracle/case-pool-pins.json, run
# its generator with the seed and args case-manifest.json pins (an iteration budget, never a time
# limit), twice, in fresh processes with PYTHONHASHSEED=0, into temporary directories, and require
# both pools to equal the pinned sha256. Needs uv and ESP-IDF (the generators build retail and C).
set -euo pipefail
cd "$(dirname "$0")/.."
: "${IDF_PATH:?check-case-pools needs ESP-IDF: source export.sh first}"
command -v uv >/dev/null || { echo "check-case-pools: needs uv" >&2; exit 1; }
export PYTHONHASHSEED=0
# The searches read generated oracle tables (oracle/README.md, "Generated tables"). In a clean
# clone they are absent: build the RV32 ones the generators need, in dependency order, from the
# diagnostic image tier 2's earlier step built (tools/check-wifi-workloads.sh).
# Tables this check generates are removed again on exit, so later tier-2 steps see the tree as
# it was (tests that need the full generated set keep skipping in a clean clone).
elf=local/cumulative-check/removed/c3_diagnostic.elf
made=()
tmp=$(mktemp -d)
cleanup() { rm -rf "$tmp"; ((${#made[@]})) && rm -f "${made[@]}"; return 0; }
trap cleanup EXIT
run() { uv run --quiet --with unicorn==2.1.4 --with pyelftools==0.32 python3 -B "$@"; }
need() { [[ -f $1 ]] || { echo "check-case-pools: generating $1"; made+=("$1"); shift; run "$@"; }; }
[[ -f oracle/rv32/calleeargs_live.json && -f oracle/rv32/calleeargs_slots.json ]] || {
    [[ -f $elf ]] || { echo "check-case-pools: $elf missing (run tier 2's diagnostic build first)" >&2; exit 1; }
    made+=(oracle/rv32/calleeargs_live.json oracle/rv32/calleeargs_slots.json)
    run oracle/rv32/calleeargs_live.py --osi-elf "$elf"; }
need oracle/rv32/calleeargs_btdm.json oracle/rv32/btdm_live_args.py --calleeargs
need oracle/rv32/calleeargs_links.json oracle/rv32/table_links.py
need tools/rom-survey/rom_tables.json tools/rom-survey/generate_rom_tables.py
need tools/rom-survey/rom_functions.json tools/rom-survey/generate_rom_functions.py
need tools/rom-survey/rom_exec.json tools/rom-survey/classify_rom_exec.py
# libsmartconfig chains (oracle/rv32/sc_pipeline.py): the fail-closed selftest, then every stored
# chain must replay to its stored capture (arena hash and argument registers). Runs here because
# it needs the tables generated above, which a clean clone lacks.
echo "check-case-pools: sc_pipeline selftest"
uv run --quiet --script oracle/rv32/sc_pipeline.py selftest
for chains in oracle/rv32/sc_chains/*.json; do
    [[ -e $chains ]] || continue
    echo "check-case-pools: replaying $chains"
    uv run --quiet --script oracle/rv32/sc_pipeline.py verify --chains "$chains"
done
# ... and none of them carries retail bytes: no non-trivial 16-byte window of a stored byte run
# occurs in the pinned C3 archives (tools/privacy_allow.txt admits their hex on this check).
echo "check-case-pools: sc_chains vendor-bytes check"
uv run --quiet --script oracle/rv32/sc_pipeline.py vendor-check
python3 - "$tmp" <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path
tmp = Path(sys.argv[1])
pins = json.loads(Path("oracle/case-pool-pins.json").read_text())["samples"]
manifest = {e["function"]: e for e in json.loads(Path("oracle/case-manifest.json").read_text())["rv32"]}
ledger = json.loads(Path("ledger/esp32c3.json").read_text())["entries"]
bad = 0
for s in pins:
    e = manifest[s["function"]]
    args = e.get("args") or []
    if "--require-iteration-bound" not in args:
        print(f"FAIL {s['function']}: its manifest entry has no iteration budget"); bad += 1; continue
    got = []
    for run in ("a", "b"):
        out = tmp / run / Path(s["file"]).parent
        out.mkdir(parents=True, exist_ok=True)
        cmd = ["uv", "run", "--quiet", "--script", f"oracle/rv32/{s['generator']}", s["function"],
               "--seed", str(e["seed"]), *args, "--out", str(out), "--write"]
        if s["generator"] in ("sc_cases.py", "mesh_cases.py"):
            cmd += ["--source", ledger[s["function"]]["source"].split(":", 1)[-1]]
        r = subprocess.run(cmd, capture_output=True, text=True)
        pool = tmp / run / s["file"]
        if r.returncode or not pool.is_file():
            print(f"FAIL {s['function']} run {run}: exit {r.returncode}, pool {'written' if pool.is_file() else 'missing'}")
            print(r.stderr[-800:]); bad += 1; break
        got.append(hashlib.sha256(pool.read_bytes()).hexdigest())
    else:
        ok = got[0] == got[1] == s["sha256"]
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {s['generator']:16} {s['function']}: {got[0][:16]} {got[1][:16]} (pinned {s['sha256'][:16]})")
sys.exit(1 if bad else 0)
PY
