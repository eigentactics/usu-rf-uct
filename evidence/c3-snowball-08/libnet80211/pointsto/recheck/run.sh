#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-recheck: re-run the cited --rom-elf configurations of ptsto.py with the fixed load_rom addend and compare.
#
#   run.sh prep WORK                  (in a checkout: tool variants into WORK)
#   run.sh go WORK INPUTS ROMELF      (on the build host, after copying WORK there)
#   run.sh one WORK INPUTS ROMELF NAME VARIANT [options...]   (one extra run, e.g. --trace-args FN)
#
# WORK: an empty scratch directory (tool copies and raw outputs go there; keep it out of Git: the raw outputs name
# every analysed symbol). INPUTS: the extracted members and inputs of ../types/README.md "Reproduction" (pp/ n80/
# mesh/ espnow/ core/ smartconfig/ wapi/ coex/, osi.json, entry_refs.tsv, rom_bound_wifi.txt, esp32c3.rom.ld,
# esp32c3.rom.eco3.ld). ROMELF: esp-rom-elfs 20260528 esp32c3_rev3_rom.elf.
#
# Tool variants (each also dumps the global writes, GWRITES, into its --writes-out JSON; nothing else changes):
#   hist  ptsto.py at 8cc7400c (pt-index, the tool of the cited types/index runs; old addend)
#   new   ptsto.py at this commit's parent tree (pt-ppbases, the fixed addend)
#   mut   new with the old addend restored (ppbases controls' mutant 1): isolates the fix, all else equal
# Configurations (one global pass, --max-passes 1, as cited):
#   types  ../types/README.md "pt-types" column
#   index  ../index/README.md "index" column, A-TIDX nowhere (--tidx-sites /dev/null, the evidence-grade default)
#   ppb    ../ppbases/README.md "ppbases" column (new and mut only; hist lacks the options)
# Runs nice'd, under ulimit -v and oom_score_adj 1000, two at a time.
set -euo pipefail
MODE=$1; WORK=$(realpath -m "$2")
if [ "$MODE" = prep ]; then
HERE=$(cd "$(dirname "$0")" && pwd); PTDIR=$(dirname "$HERE"); REPO=$(git -C "$HERE" rev-parse --show-toplevel)
mkdir -p "$WORK"/{hist,new,mut,out}
DUMP="s/esc=sorted(map(str, ESC)),/gwrites=[[w[0].split('\/')[-1], w[1], w[2], w[3], w[4], str(w[5]), w[6], list(w[7]), w[8]] for w in sorted(GWRITES, key=str)], esc=sorted(map(str, ESC)),/"
# only the load/store line (the addi line right below it has the same text and was always NAME+k)
OLDADD="/if mn in STORES else 'R_RISCV_LO12_I', '%s%+#x' % (nm, k) if k else nm))/s/'%s%+#x' % (nm, k) if k else nm))/'%s%+#x' % (nm, k - int(mm[1])) if k - int(mm[1]) else nm))/"
git -C "$REPO" archive 8cc7400c evidence/c3-snowball-08/libnet80211/pointsto | tar -x -C "$WORK/hist" --strip-components=4
cp -r "$PTDIR"/. "$WORK/new/"; cp -r "$PTDIR"/. "$WORK/mut/"
sed -i "$DUMP" "$WORK/hist/ptsto.py" "$WORK/new/ptsto.py" "$WORK/mut/ptsto.py"
sed -i "$OLDADD" "$WORK/mut/ptsto.py"
for v in hist new mut; do
  grep -q 'gwrites=' "$WORK/$v/ptsto.py" || { echo "dump patch failed: $v"; exit 1; }
done
grep -q "(nm, k - int(mm\[1\]))" "$WORK/mut/ptsto.py" && grep -q "(nm, k - int(mm\[1\]))" "$WORK/hist/ptsto.py" \
  && ! grep -q "(nm, k - int(mm\[1\]))" "$WORK/new/ptsto.py" || { echo "addend variants wrong"; exit 1; }
sha256sum "$WORK"/{hist,new,mut}/ptsto.py
exit 0
fi
IN=$(realpath "$3"); ROM=$(realpath "$4")
M=( "$IN"/pp/*.o "$IN"/n80/*.o "$IN"/mesh/*.o "$IN"/espnow/*.o "$IN"/core/*.o "$IN"/smartconfig/*.o "$IN"/wapi/*.o "$IN"/coex/*.o )
sha256sum "$ROM"
base() {  # $1 = tool dir
  echo "--osi-arity $IN/osi.json --alloc node=372:1008 --alloc vap=372:580 \
    --alloc ebd=344:*@esf_buf_alloc_dynamic --alloc ebd=360:*@esf_buf_alloc_dynamic \
    --layout ebd=eb@0,lld@48,txd@60,buf@96 \
    --static-obj eb5=esf_buf.o:.LANCHOR5:48 --static-obj eb5=esf_buf.o:eb_space:48 \
    --static-obj txd5=esf_buf.o:.LANCHOR6:36 --static-obj txd5=esf_buf.o:eb_txdesc_space:36 \
    --rom-ld $IN/esp32c3.rom.ld --rom-ld $IN/esp32c3.rom.eco3.ld \
    --rom-elf $ROM --rom-bound $IN/rom_bound_wifi.txt \
    --ext-table $1/ext/ext_table.json --merge-writes \
    --exact-ret --fnptr --entry-refs $IN/entry_refs.tsv --auto-alloc --zero-init --copy-exact \
    --field vap:312:4 --field vap:324:4 --field node:0:4 --gfield g_ic:16:4 \
    --field ebd:4:4 --field ebd:64:4 --field ebd:76:4 --max-passes 1"
}
IDX="--index --gtable g_ic:320:4:25 --tidx-sites /dev/null"
PPB="$IDX --rom-init --data-zero --count-loops --ctz-range"
one() {  # name tooldir extra-options
  local n=$1 t=$2; shift 2
  ( set -f; ulimit -v $((16*1024*1024)); echo 1000 > /proc/self/oom_score_adj
    cd "$t" && PTSTO_DEBUG=esctype nice -n 19 python3 -B ./ptsto.py $(base "$t") "$@" --writes-out "$WORK/out/$n.json" "${M[@]}" \
      > "$WORK/out/$n.txt" 2> "$WORK/out/$n.err"; echo "$n exit $?" >> "$WORK/out/status" ) &
}
if [ "$MODE" = one ]; then   # run.sh one WORK INPUTS ROMELF NAME VARIANT [options...]: one extra run (e.g. --trace-args)
  n=$5; v=$6; shift 6; one "$n" "$WORK/$v" "$@"; wait; tail -1 "$WORK/out/status"; exit 0
fi
one types-hist "$WORK/hist"; one types-new "$WORK/new"; wait
one types-mut "$WORK/mut"; one index-hist "$WORK/hist" $IDX; wait
one index-new "$WORK/new" $IDX; one index-mut "$WORK/mut" $IDX; wait
one ppb-new "$WORK/new" $PPB; one ppb-mut "$WORK/mut" $PPB; wait
cat "$WORK/out/status"
