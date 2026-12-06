#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate everything the prototype's scripts read but the branch does not commit:
#   torture/torture_{O2,Os,O0}.elf, torture/torture_host   (run_torture.py)
#   torture/torture_fp_{O2,Os,O0}.elf, torture/torture_fp_host, torture/fp_ref_host   (run_torture_fp.py, fp_vectors.py)
#   dis/*.dis listings of the pinned archives, ROM and torture ELFs (check_decode.py)
#   dis/target.set: mnemonics used by S3 libphy + libcoexist  (run_torture.py coverage line)
# Inputs are checked against inputs.sha256 first; a mismatch stops the build.
# Usage: source ~/esp/esp-idf/export.sh; ./build.sh   [--no-decode-inputs  to skip the big listings]
set -euo pipefail
cd "$(dirname "$0")"
: "${IDF_PATH:?source esp-idf export.sh first}"
ROMDIR="${ESP_ROM_ELF_DIR:-$HOME/.espressif/tools/esp-rom-elfs/20260528}"
ROMDIR="${ROMDIR%/}"
resolve() { case "$1" in rom:*) echo "$ROMDIR/${1#rom:}";; *) echo "$IDF_PATH/$1";; esac; }
while read -r sum rel; do
  [[ -z "$sum" || "$sum" == \#* ]] && continue
  f=$(resolve "$rel"); got=$(sha256sum "$f" | cut -d' ' -f1)
  [[ "$got" == "$sum" ]] || { echo "pin mismatch: $f ($got != $sum)" >&2; exit 1; }
done < inputs.sha256

CC=xtensa-esp32s3-elf-gcc OBJDUMP=xtensa-esp32s3-elf-objdump
for o in O2 Os O0; do
  $CC -$o -mlongcalls -ffreestanding -nostdlib -T torture/link.ld -o torture/torture_$o.elf torture/torture.c -lgcc
done
gcc -O2 -DHOST -o torture/torture_host torture/torture.c
python3 -B gen_vectors.py > /dev/null          # vectors/xv.S, xv.json (seeded, deterministic)

mkdir -p dis
for o in O2 Os O0; do $OBJDUMP -d torture/torture_$o.elf > dis/torture_$o.dis; done
# FP torture (run_torture_fp.py): target and host reference are both built with -ffp-contract=off
# -frounding-math, so the only fused operations are the explicit __builtin_fmaf calls.
# torture/fp_ref_host is the host-FPU reference that fp_vectors.py checks xtemu against.
FPFLAGS="-ffp-contract=off -frounding-math"
for o in O2 Os O0; do
  $CC -$o -mlongcalls -ffreestanding -nostdlib $FPFLAGS -T torture/link.ld -Wl,-e,torture_fp -o torture/torture_fp_$o.elf torture/torture_fp.c -lgcc
  $OBJDUMP -d torture/torture_fp_$o.elf > dis/torture_fp_$o.dis
done
gcc -O2 -DHOST $FPFLAGS -fno-math-errno -o torture/torture_fp_host torture/torture_fp.c -lm
gcc -O1 $FPFLAGS -fno-math-errno -o torture/fp_ref_host torture/fp_ref.c -lm
python3 -B silicon_fp/gen_fpv.py > /dev/null   # silicon_fp/main/fpv.S, fpv_table.h (needs fp_ref_host, above)
lib() { resolve "$(awk -v n="/$1" 'index($2, n) == length($2) - length(n) + 1 {print $2}' inputs.sha256)"; }
$OBJDUMP -d "$(lib libphy.a)" > dis/libphy.dis
$OBJDUMP -d "$(lib libcoexist.a)" > dis/libcoexist.dis
awk '$1 ~ /^[0-9a-f]+:$/ && NF >= 3 {print $3}' dis/libphy.dis dis/libcoexist.dis | sort -u > dis/target.set
if [[ "${1:-}" != "--no-decode-inputs" ]]; then
  for a in libbtbb libbttestmode librftest libbtdm_app libmesh libnet80211 libpp; do
    $OBJDUMP -d "$(lib $a.a)" > dis/x_$a.dis
  done
  $OBJDUMP -d "$(resolve rom:esp32s3_rev0_rom.elf)" > dis/rom.dis
fi
echo "built: torture ELFs, torture_host, dis/ ($(grep -vc '^\.byte$' dis/target.set) target mnemonics)"
