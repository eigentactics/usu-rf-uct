#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate results.txt for PROOF-ht-open-rom.md (events without instruction text). Needs riscv32-esp-elf binutils on PATH, the ESP-IDF
# Python (pyelftools) as $PY, and the C3 ROM ELFs (esp-rom-elfs) in $ROMDIR. Args: the 17 pinned archives.
set -uo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# romslots/run.sh output (strength-ht2)"
NAMES='(__call_)?(ampdu_dispatch(_all|_as_many_as_possible|_upto)?|ieee80211_ampdu_reorder|ieee80211_ampdu_start_age_timer|sta_input|ieee80211_encap_esfbuf)'
for r in 0 3 101; do
    E="$ROMDIR/esp32c3_rev${r}_rom.elf"
    echo "## rev$r $(sha256sum "$E" | cut -c1-16)"
    # comment-free input: objdump's "# <symbol>" annotations are stripped before any tool reads it
    riscv32-esp-elf-objdump -d "$E" | sed 's/[[:space:]]*#.*$//' > "$D/rom$r.dis"
    echo "### romslots.py rom (CFG dataflow, constant-tracked seeds): every event"
    python3 romslots.py rom "$D/rom$r.dis" | cut -f1-4
    echo "### romslots.py rom --lo12seed (over-approximate seeds): SLOT-READ events"
    python3 romslots.py rom "$D/rom$r.dis" --lo12seed | awk -F'\t' '$3=="SLOT-READ"' | cut -f1-4
    addrs=$(riscv32-esp-elf-nm "$E" | awk -v N="^${NAMES}\$" '$3 ~ N {print $1}' | sort -u)
    echo "### ROM copies and __call_ stubs: $(riscv32-esp-elf-nm "$E" | awk -v N="^${NAMES}\$" '$3 ~ N {print $3"="$1}' | sort | xargs)"
    echo "### instruction references to those addresses (romaddr.py)"
    python3 romaddr.py "$D/rom$r.dis" $addrs | awk '!/^DIRECT/ || 1'
    echo "### data words equal to those addresses (romwords.py)"
    $PY romwords.py "$E" $addrs
done
echo "## flash: romslots.py flash over every member of the pinned archives (events only)"
for a in "$@"; do
    (cd "$D" && mkdir -p x && cd x && rm -f ./* && ar x "$a")
    for o in "$D"/x/*; do
        riscv32-esp-elf-objdump -dr "$o" > "$D/m.dis" 2>/dev/null || continue
        python3 romslots.py flash "$D/m.dis" | cut -f1-4 | sed "s|^|$(basename "$a"):$(basename "$o")\t|"
    done
done
