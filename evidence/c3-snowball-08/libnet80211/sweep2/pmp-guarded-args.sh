#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate pmp-guarded-args.txt (PROOF-sweep2-pmp-guarded-args.md): caller verdicts for each body's
# tested entry register, with the [P-abort-PMP] rule (guardnn_pmp.py) and with plain guardnn.py.
# ieee80211_ampdu_reorder exits 1 on its two REF lines (net80211_funcs_init slot 92; PROOF-ht-open-rom).
# Args: the 17 pinned archives. Caller names on the held list (HELD, default the untracked
# local/embargo/claims-audit-held-names.json) are printed as "held (private); see coordinator".
set -uo pipefail
ARS=("$@")
H="$(cd "$(dirname "$0")" && pwd)"
G="$H/../strength-ht/guardnn"
HELD=${HELD:-$H/../../../../local/embargo/claims-audit-held-names.json}
redact() { [[ -f $HELD ]] || { cat; return; }; python3 -c '
import json, re, sys
held = json.load(open(sys.argv[1]))
for l in sys.stdin:
    for n in held:
        l = re.sub(r"\.text\." + re.escape(n) + r"\+0x[0-9a-f]+", "held (private); see coordinator", l)
    sys.stdout.write(l)
' "$HELD"; }
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# sweep2/pmp-guarded-args.sh output (n80-sweep2): caller verdicts for PROOF-sweep2-pmp-guarded-args.md"
for mode in pmp plain; do
    echo "#### $mode"
    for t in "cnx_node_leave a0" "ieee80211_setup_phy_mode a0" "ieee80211_parse_htcap a0" "ieee80211_ampdu_reorder a1"; do
        echo "== $t"
        if [[ $mode == pmp ]]; then (cd "$G" && python3 "$H/guardnn_pmp.py" --callers $t "${ARS[@]}")
        else (cd "$G" && python3 callers.py $t "${ARS[@]}"); fi | sed 's/components_[a-z0-9_]*_esp32c3_//' | redact
        echo "exit ${PIPESTATUS[0]}"
    done
done
