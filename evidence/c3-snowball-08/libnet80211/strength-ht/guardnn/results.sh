#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Regenerate results.txt: PROOF-ht-guarded-args.md's caller verdicts, then the same with the
# guarded-value-plus-constant rule refused (GUARDNN_NO_PLUS=1). Args: the 17 pinned archives.
set -uo pipefail
cd "$(dirname "$0")"
run() {
    local target=$1 reg=$2; shift 2
    echo "== $target $reg $*"
    python3 callers.py "$target" "$reg" "$@" "${ARS[@]}" | sed 's/components_[a-z0-9_]*_esp32c3_//'
    echo "exit $?"
}
ARS=("$@")
echo "# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
echo "# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0"
echo "# guardnn/results.sh output (strength-ht): caller verdicts for PROOF-ht-guarded-args.md"
for mode in plus noplus; do
    [[ $mode == noplus ]] && export GUARDNN_NO_PLUS=1
    echo "#### $mode"
    run ieee80211_setup_basic_htrates a0
    run ieee80211_ht_deattach a0
    run ieee80211_ht_node_init a0
    run ieee80211_add_htinfo_vendor a1
    run ieee80211_beacon_construct a3
    run ieee80211_add_htcap a1 --nn-entry ieee80211_beacon_construct=a3
    run ieee80211_add_htinfo a1 --nn-entry ieee80211_beacon_construct=a3
    run ieee80211_setup_htrates a0
    run ieee80211_ht_attach a0
    run ieee80211_add_htcap_vendor a1
    run ieee80211_add_htcap_body a1 --nn-entry ieee80211_add_htcap_vendor=a1
    run ieee80211_add_htinfo_body a1
    echo "## PROOF-ht-open-rom.md (strength-ht2): flash callers; REF lines are net80211_funcs_init's table stores"
    run ampdu_dispatch a0
    run ampdu_dispatch_as_many_as_possible a0
    run ampdu_dispatch_as_many_as_possible a1
    run ampdu_dispatch_all a0
    run ampdu_dispatch_all a1
    run ieee80211_ampdu_reorder a0
    run ieee80211_ampdu_request a0
    echo "## open or held (shown for the census)"
    run ampdu_dispatch_upto a0
    run ampdu_dispatch_upto a1
    run ieee80211_ampdu_reorder a1
    run ieee80211_ampdu_start_age_timer a0
    run ht_send_action_ba_addba a0
    run ht_send_action_ba_delba a0
done
