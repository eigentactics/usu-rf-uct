#!/bin/bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Controls for the osi_arity.py parser fix (pt-stack) and the callback-registration slots in OSI_RETAIN.
# Needs riscv32-esp-elf-as on PATH; no ESP-IDF tree (a fake header is generated).
cd "$(dirname "$0")"; PT=..; D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; fail=0
ok()   { echo "ok   $1"; }
bad()  { echo "FAIL $1"; fail=1; }
# 1. the parser: a header whose slots 200/204 take a callback parameter
mkdir -p "$D/idf/components/esp_wifi/include/esp_private"
python3 - "$D/idf/components/esp_wifi/include/esp_private/wifi_os_adapter.h" <<'PY'
import sys
L = ['typedef struct wifi_osi_funcs_t {', '    int32_t _version;']
for off in range(4, 380, 4):
    if off == 176: L.append('    void (* _free)(void *p);')
    elif off == 372: L.append('    void *(* _wifi_zalloc)(size_t size);')
    elif off == 200: L.append('    int (* _coex_schm_register_cb)(int, int (* cb)(int));')
    elif off == 204: L.append('    int (* _coex_register_start_cb)(int (* cb)(void));')
    elif off == 208: L.append('    int (* _three)(void *a, int (*f)(int, int), int b);')
    else: L.append('    void (* _s%d)(void);' % off)
L.append('} wifi_osi_funcs_t;')
open(sys.argv[1], 'w').write('\n'.join(L) + '\n')
PY
python3 "$PT/osi_arity.py" "$D/idf" > "$D/osi.json" || bad 'osi_arity: parse'
got=$(python3 -c "import json,sys; d=json.load(open('$D/osi.json')); print(d['200'], d['204'], d['208'], d['176'])")
[[ $got == "['_coex_schm_register_cb', 2, False] ['_coex_register_start_cb', 1, False] ['_three', 3, False] ['_free', 1, False]" ]] && ok "osi_arity: callback parameters [$got]" || bad "osi_arity: [$got]"
# 2. ptsto: the registered callback argument escapes through the retaining slot
riscv32-esp-elf-as -march=rv32imc -mno-relax -o "$D/reg.o" c_osireg.S || exit 1
echo '{"456": ["_coex_schm_register_cb", 2, false]}' > "$D/fixed.json"
echo '{"456": ["cb", 1, false]}' > "$D/old.json"
esc() { PTSTO_DEBUG=fnesc python3 "$PT/ptsto.py" --osi-arity "$1" --fnptr "$D/reg.o" 2>&1 >/dev/null | grep -o 'G-ESC [^ ]*g_obj at [^)]*) [a-z:_|-]*' | awk '{print $NF}' | xargs; }
e=$(esc "$D/fixed.json"); [[ $e == *osi-slot:_coex_schm_register_cb* ]] && ok "register-cb: the callback argument escapes [$e]" || bad "register-cb: [$e]"
e=$(esc "$D/old.json"); [[ -z $e ]] && ok "register-cb (old table): nothing escaped (the gap)" || bad "register-cb old: [$e]"
exit $fail
