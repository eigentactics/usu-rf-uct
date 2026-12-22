#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate guarded-args.txt (PROOF-refresh-guarded-args.md): strength-ht's guardnn/callers.py
# verdicts for every relocation naming each body, in all 17 pinned archives, with and without the
# guarded-value-plus-constant rule. ieee80211_crypto_decap exits 1 on its two REF lines (the
# net80211_funcs_init slot store; PROOF-refresh-decap-open-rom.md). Args: the 17 pinned archives.
set -uo pipefail
G="$(cd "$(dirname "$0")/../strength-ht/guardnn" && pwd)"
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# refresh/guarded-args.sh output (n80-refresh): caller verdicts for PROOF-refresh-guarded-args.md"
for mode in plus noplus; do
    [[ $mode == noplus ]] && export GUARDNN_NO_PLUS=1
    echo "#### $mode"
    for t in chm_set_home_channel ieee80211_phy_init ieee80211_recv_action hostap_recv_mgmt cnx_node_join \
             ieee80211_alloc_proberesp ieee80211_assoc_req_construct ieee80211_assoc_resp_construct \
             ieee80211_crypto_decap; do
        echo "== $t a0"
        (cd "$G" && python3 callers.py "$t" a0 "$@") | sed 's/components_[a-z0-9_]*_esp32c3_//'
        echo "exit ${PIPESTATUS[0]}"
    done
done
