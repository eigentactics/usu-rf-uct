#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate the small-sweep screen outputs (README "Commands"): argument-test shapes, caller verdicts
# (guardnn_pmp.py --callers), call-site constants (callconst.py), per-constant arm reachability
# (pathconst.py), the log-slot reaching definitions (review-05 rd.py) and the broad class-P screen
# (broadconst.py). Light: about 20 minutes, < 1 GB.
#   bash run.sh RECEIPTS_DIR OUTDIR
# Needs riscv32-esp-elf binutils on PATH and IDF_PATH; the archives are checked against
# tools/c3-radio-archives.sha256. Caller names on the held list (HELD, default the untracked
# local/embargo/claims-audit-held-names.json) are printed as "held (private); see coordinator".
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../../.." && pwd)
RC=$(cd "${1:?RECEIPTS_DIR}" && pwd); OUT=${2:?OUTDIR}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
HELD=${HELD:-$ROOT/local/embargo/claims-audit-held-names.json}
(cd "$IDF_PATH" && sha256sum -c --quiet "$ROOT/tools/c3-radio-archives.sha256")
ARS=($(awk -v i="$IDF_PATH" '{print i"/"$2}' "$ROOT/tools/c3-radio-archives.sha256"))
M=$OUT/members; rm -rf "$M"; mkdir -p "$M/mesh"
(cd "$M/mesh" && riscv32-esp-elf-ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libmesh.a")
for a in libmesh libnet80211 libpp libespnow libcore; do mkdir -p "$M/$a.a"; (cd "$M/$a.a" && riscv32-esp-elf-ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/$a.a"); done
hdr() { echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
        echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"; echo "# small-sweep: $1"; }
redact() { [[ -f $HELD ]] || { cat; return; }; python3 -c '
import json, re, sys
held = json.load(open(sys.argv[1]))
for l in sys.stdin:
    for n in held:
        l = re.sub(r"(\.text\.)?" + re.escape(n) + r"\+0x[0-9a-f]+", "held (private); see coordinator", l)
    sys.stdout.write(l)
' "$HELD"; }
# 1. the one-way sites of the graded bodies not approved before review 94
python3 - "$ROOT" "$RC" > "$OUT/resid.json" <<'PY'
import json, sys
root, rc = sys.argv[1], sys.argv[2]
E = json.load(open(root + "/ledger/esp32c3.json"))["entries"]
inf = json.load(open(root + "/tools/infeasible_sites.json"))["sites"]
import os
out = {}
for f in sorted(os.listdir(rc)):
    k = f[:-5]
    e = E.get(k)
    if not e or e.get("archive") != "libmesh.a":
        continue
    r = json.load(open(os.path.join(rc, f)))
    bd = r.get("beyond_domain_sites") or {}
    # approvals older than this lane's review (94) are left out; review 94's own sites stay in
    ap = {hex(int(x["site"], 16)) for x in inf.get(k, []) if x.get("archive") == "libmesh.a"
          and "infeasible-review-94" not in x.get("reviewer", "")}
    ss = [hex(int(s, 16)) for s, v in r["conditional_branch_edges"].items()
          if int(s, 16) >= 0 and (len(v) != 2 or s in bd) and hex(int(s, 16)) not in ap]
    if ss:
        out[k] = sorted(ss, key=lambda x: int(x, 16))
json.dump(out, sys.stdout, indent=0)
PY
# 2. argument-test shapes
{ hdr "argtests.py (body, site, kind, member, register origins)"; python3 -B "$H/argtests.py" "$M/mesh" "$OUT/resid.json"; } | redact > "$OUT/argtests.out"
# 3. caller verdicts for every arg-zero / arg-const site's argument register
G="$ROOT/evidence/c3-snowball-08/libnet80211/strength-ht/guardnn"
{ hdr "guardnn_pmp.py --callers BODY REG over the 17 pinned archives, for every arg-zero/arg-const site"
  grep -P '\targ-(zero|const)\t' "$OUT/argtests.out" | while IFS=$'\t' read -r b s k m o; do
    for r in $(python3 -c 'import json,sys; print(" ".join(sorted({v if isinstance(v, str) else v[0] for v in json.loads(sys.argv[1]).values() if (v if isinstance(v, str) else (v[0] if len(v) == 1 else "")).startswith("a")})))' "$o"); do
        set +e; res=$(cd "$G" && python3 -B "$ROOT/evidence/c3-snowball-08/libnet80211/sweep2/guardnn_pmp.py" --callers "$b" "$r" "${ARS[@]}" 2>&1); ec=$?; set -e
        echo "== $b $s $r exit=$ec"; { echo "$res" | grep -v '^$' || true; } | sed 's/components_[a-z0-9_]*_esp32c3_//'
    done
  done; } > "$OUT/guard-raw.txt"
redact < "$OUT/guard-raw.txt" > "$OUT/guard-rows.txt"
# 4. call-site constants, then per-constant arm reachability for the all-constant rows
{ hdr "callconst.py: value sets of the argument register at every call site"; python3 -B "$H/callconst.py" "$M" "$OUT/guard-raw.txt"; } | redact > "$OUT/callconst.out"
python3 - "$OUT/callconst.out" > "$OUT/spec.json" <<'PY'
import json, sys
blocks, cur = {}, None
for l in open(sys.argv[1]):
    l = l.rstrip()
    if l.startswith("#"):
        continue
    if l.startswith("=="):
        cur = tuple(l.split()[1:4]); blocks.setdefault(cur, []); continue
    blocks[cur].append(l)
spec = []
for (b, s, r), v in blocks.items():
    vals = [x.split(" = ")[1] if " = " in x else "open" for x in v]
    if v and all(all(t.lstrip("-").isdigit() for t in x.split(" | ")) for x in vals):
        spec.append([b, s, r, sorted({int(t) for x in vals for t in x.split(" | ")})])
json.dump(spec, sys.stdout)
PY
{ hdr "pathconst.py: arms reached per caller constant (body, site, reg, constant, arms)"; python3 -B "$H/pathconst.py" "$M/mesh" "$OUT/spec.json"; } > "$OUT/pathconst.out"
# 5. log-slot reaching definitions (review-05 rd.py, unmodified), without the instruction column
python3 -c 'import json; print(json.dumps([dict(body=b, site=s, test="") for b, s in [("esp_mesh_best_effort_tx", "0x48"), ("esp_mesh_best_effort_tx", "0x10e"), ("esp_mesh_push_to_tcpip_queue", "0xc2"), ("esp_mesh_push_to_tcpip_queue", "0xfe"), ("esp_mesh_push_to_tcpip_queue", "0x15c"), ("esp_mesh_push_to_tcpip_queue", "0x24a"), ("esp_mesh_push_to_tcpip_queue", "0x2ca"), ("mesh_select_parent", "0x16c"), ("scan_result_print", "0xa2")]]))' > "$OUT/logslot-sites.json"
(cd "$G" && python3 -B rd.py "$M/mesh" "$OUT/logslot-sites.json" "$OUT/logslot-rd-full.tsv")
{ hdr "review-05 rd.py over the 9 log-slot sites (body, site, class, reaching-definition classes, register, NULL arm, body check)"
  cut -f1-7 "$OUT/logslot-rd-full.tsv"; } > "$OUT/logslot-rd.tsv"
# 6. broad class-P screen: callers.py rows for every body with an unapproved site (about 12 minutes),
#    then broadconst.py over the analysis-debt sites of census.json
{ hdr "callers.py BODY a0 over the 17 pinned archives, for every body with an unapproved one-way site"
  for b in $(python3 -c 'import json,sys; print(" ".join(sorted(json.load(open(sys.argv[1])))))' "$OUT/resid.json"); do
      echo "== $b"; { (cd "$G" && python3 -B callers.py "$b" a0 "${ARS[@]}" 2>&1) | grep -v '^$' || true; } | sed 's/components_[a-z0-9_]*_esp32c3_//'
  done; } > "$OUT/callers-all-raw.txt"
{ hdr "broadconst.py: analysis-debt sites fixed by caller constants (body, site, reg, constants, arms, in-domain arms, letter)"
  python3 -B "$H/broadconst.py" "$M" "$OUT/callers-all-raw.txt" "$OUT/resid.json" "$H/census.json"; } | redact > "$OUT/broadconst.out"
echo "outputs in $OUT"
