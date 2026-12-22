#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# phyparam_summaries.py controls. ctl_summaries.S passes phy_param + K to callees by seven channels
# (table slot, spilled slot + stack pointer, ninth argument, retain, returned pointer, unresolved
# indirect call, and a near miss), stores the pointer into phy_param itself (retain), and returns a
# pointer from a callee that was passed none; each site must get its expected verdict, and two mutations must
# flip one: M1 (no table install: the slot's content is unknown, so the call is open) and M2 (the
# callee writes 229 instead of 230: no hit). Needs riscv32-esp-elf-as on PATH; skips without it.
set -uo pipefail
cd "$(dirname "$0")"
command -v riscv32-esp-elf-as >/dev/null || { echo "SKIPPED phyparam_summaries controls: needs riscv32-esp-elf-as"; exit 0; }
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
fail=0
run() {   # run NAME [--defsym ...]
    local n=$1; shift
    riscv32-esp-elf-as -march=rv32imc_zicsr "$@" -o "$D/$n.o" ctl_summaries.S || { echo "FAIL assemble $n"; fail=1; return; }
    python3 -I phyparam_summaries.py --json "$D/$n.json" "$D/$n.o" > "$D/$n.out" 2>/dev/null
}
want() {  # want NAME ROOT VERDICT [ROOT-ROW-KIND]
    python3 - "$D/$1.json" "$2" "$3" "${4:-}" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); root, want, rowkind = sys.argv[2], sys.argv[3], sys.argv[4]
if rowkind:
    got = "HIT" if any(r["root"].endswith(":" + root) and r["row"][0] == rowkind and r["verdict"] == "HIT" for r in d["root_rows"]) else "none"
else:
    got = ",".join(s["verdict"] for s in d["sites"] if s["root"].endswith(":" + root)) or "none"
print(("ok  " if got == want else "FAIL") + f" {sys.argv[1].split('/')[-1][:-5]} {root} {rowkind or 'site'}: {got} (want {want})")
sys.exit(got != want)
PY
}
run base
want base c_indirect HIT || fail=1
want base c_indirect_miss no-write || fail=1
want base c_spill HIT || fail=1
want base c_stackarg HIT || fail=1
want base c_retain HIT || fail=1
want base c_return no-write || fail=1
want base c_return HIT store || fail=1
want base c_open HIT || fail=1
want base c_selfstore HIT retain || fail=1
want base c_retcall HIT store || fail=1
run m1 --defsym NOINSTALL=1
want m1 c_indirect HIT || fail=1
grep -q "slot 700 (no known content)" "$D/m1.out" && echo "ok   m1 c_indirect: slot 700 reported with no known content" || { echo "FAIL m1: slot 700 not reported unknown"; fail=1; }
run m2 --defsym MISS=1
want m2 c_indirect no-write || fail=1
exit $fail
