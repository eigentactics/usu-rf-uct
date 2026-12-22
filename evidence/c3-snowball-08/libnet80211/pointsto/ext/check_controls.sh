#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ext_check.py controls: five ext_table.json entries checked against the pinned libphy.a and the C3 rev3
# ROM ELF must pass as committed, and each with one deliberately wrong fact must fail. Needs ESP-IDF
# (IDF_PATH, for libphy.a) and esp-rom-elfs (IDF_TOOLS_PATH or ~/.espressif); skips without them.
set -uo pipefail
cd "$(dirname "$0")"
: "${IDF_PATH:=}"
rom=$(ls "${IDF_TOOLS_PATH:-$HOME/.espressif}"/tools/esp-rom-elfs/*/esp32c3_rev3_rom.elf 2>/dev/null | tail -1)
phy="$IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a"
if [[ -z $IDF_PATH || ! -f $phy || -z $rom ]]; then echo "SKIPPED ext_check controls: needs IDF_PATH and esp-rom-elfs"; exit 0; fi
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
(cd "$D" && riscv32-esp-elf-ar x "$phy") || exit 1
fail=0
mk() {   # mk OUT [NAME FIELD VALUE-JSON]: the five control entries, optionally with one changed field
python3 - "$@" <<'PY'
import json, sys
t = json.load(open('ext_table.json'))['functions']
names = ['ant_dft_cfg', 'register_chipv7_phy_init_param', 'crc32_le', 'set_rx_sense', 'phy_set_most_tpw']
c = {n: dict(t[n]) for n in names}
c['crc32_le']['check'] = {'where': 'rom'}            # the ROM body itself (no app ELF needed)
if len(sys.argv) > 2:
    n, f, v = sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
    if f.startswith('args.'):
        i, k = f.split('.')[1:]; c[n]['args'] = [dict(a) for a in c[n]['args']]
        if v is None: c[n]['args'][int(i)].pop(k, None)
        else: c[n]['args'][int(i)][k] = v
    elif v is None: c[n].pop(f, None)
    else: c[n][f] = v
    if f == 'nargs': c[n]['args'] = c[n]['args'][:v]
json.dump({'functions': c}, open(sys.argv[1], 'w'))
PY
}
run() { python3 ext_check.py --table "$1" --rom-elf "$rom" --obj "$D"/*.o > "$D/out.txt" 2>&1; }
mk "$D/t.json"; run "$D/t.json" && echo "ok   committed entries pass" || { echo "FAIL committed entries"; cat "$D/out.txt"; fail=1; }
while read -r name field value why; do
    mk "$D/w.json" "$name" "$field" "$value"
    if run "$D/w.json"; then echo "FAIL wrong $name $field=$value was accepted ($why)"; fail=1
    else echo "ok   wrong $name $field=$value rejected: $(grep -v 'warn:' "$D/out.txt" | grep -m1 '^	- ' | sed 's/^\t- //')"; fi
done <<'W'
ant_dft_cfg nargs 0 arity
register_chipv7_phy_init_param nargs 0 arity
register_chipv7_phy_init_param args.0.cesc null contents-escape
crc32_le ret "scalar" ret
set_rx_sense mmio_note null mmio
phy_set_most_tpw args.0.narrow_store null retain
W
exit $fail
