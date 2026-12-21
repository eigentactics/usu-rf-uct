#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate results.txt for PROOF-ht-open-rom.md. Needs riscv32-esp-elf binutils on PATH, the ESP-IDF
# Python (pyelftools) as $PY, and the C3 ROM ELFs (esp-rom-elfs) in $ROMDIR. Args: the 17 pinned archives.
set -uo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# romslots/run.sh output (strength-ht2)"
for r in 0 3 101; do
    E="$ROMDIR/esp32c3_rev${r}_rom.elf"
    echo "## rev$r $(sha256sum "$E" | cut -c1-16)"
    riscv32-esp-elf-objdump -d "$E" > "$D/rom$r.dis"
    echo "### every net80211_funcs slot read (rom function, pointer load, slot offset, slot load, use, use address)"
    python3 romslots.py "$D/rom$r.dis"
    echo "### references to the jump-table stubs and ROM copies (each count includes the definition line(s))"
    for s in __call_ampdu_dispatch __call_ampdu_dispatch_all __call_ampdu_dispatch_as_many_as_possible \
             __call_ampdu_dispatch_upto __call_ieee80211_ampdu_reorder __call_ieee80211_ampdu_start_age_timer \
             ampdu_dispatch ampdu_dispatch_all ampdu_dispatch_as_many_as_possible ampdu_dispatch_upto \
             ieee80211_ampdu_reorder ieee80211_ampdu_start_age_timer; do
        echo "$s: $(grep -c "<$s>" "$D/rom$r.dis")"
    done
    addrs=$(riscv32-esp-elf-nm "$E" | awk '$3 ~ /^(__call_)?(ampdu_dispatch(_all|_as_many_as_possible|_upto)?|ieee80211_ampdu_reorder|ieee80211_ampdu_start_age_timer)$/ {print $1}' | sort -u)
    echo "### data words equal to those addresses: $(echo $addrs)"
    $PY romwords.py "$E" $addrs
    echo "### instruction-formed references (auipc pairs, lui candidates)"
    python3 romaddr.py "$D/rom$r.dis" $addrs
done
echo "## flash: net80211_funcs slot reads (function, offset) in the pinned archives"
for a in "$@"; do
    (cd "$D" && mkdir -p x && cd x && rm -f ./* && ar x "$a")
    for o in "$D"/x/*; do
        riscv32-esp-elf-objdump -dr "$o" | awk -v M="$(basename "$a"):$(basename "$o")" '
            /^[0-9a-f]+ <[^.][^>]*>:/ {fn=$2}
            /R_RISCV_LO12_I[ \t]+net80211_funcs$/ {want=6; next}
            want>0 && /^[ \t]+[0-9a-f]+:\t/ {want--; if ($3=="lw" || $3=="sw" || $3=="addi") print M, fn, $3, $4}'
    done
done
