# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL pointer arguments for the libbtdm_app generic cases (wave54..57; arity-crossarchive-01, btdm lane).

The catalog prototypes of these bodies were corrected against retail
(evidence/arity-crossarchive-01/btdm/prototype-changes.json), or a body's own
argument rule in its family now passes buffers (the hci_*_cmd_upk unpackers). A parameter
that the generic cases used to pass as a small integer (0 in cases 0, 3, 7 and 11 for v0) now
gets a buffer in every case, so it lost the zero that took one outcome of retail's own NULL check.
NULL_ARGS lists, per such body, the parameters that went from an integer to a buffer in the
generic cases and that retail tests against zero at entry (extern_arity_audit --catalog-retail's
"nullchecks"). Every NULL case was run on retail (btdm/retail_obs.py) without a fault. The shared
helper arity_null_args.py applies them (default NULL_CASES pairs); no body here needs the
pointer fill. Entries are added family by family (one increment each).
"""

# Per-body case pairs where the default ones put a NULL only in cases whose other inputs already
# decide the outcome (the verifier then refuses the fixture: a retail branch with one outcome):
# - rw_crypto_aes_encrypt_sync tests the key (a0), the plaintext (a1) and the result (a3)
#   only when the length a2 is 1..16 (bltu at +0x20); the default pairs (0, 3) put a0's NULL in
#   cases with a2 = 0, so beqz a0 at +0x24 never saw NULL. a0 is NULL in case 1 (a2 = 1), a1 in
#   case 5 (a2 = 3), a3 in case 8 (a2 = 2); case 4 (a2 = 1) keeps all three pointers, so the
#   length bound's low edge still reaches the encryption (the `a2 - 1u` mutants).
NULL_CASES_BY_BODY = {
    'rw_crypto_aes_encrypt_sync': ((1, 3), (5, 7), (8, 11)),
}

NULL_ARGS = {
    'ble_ll_scan_set_perfer_addr': (0,),  # spill follow-up: beqz a0 at +0x6
    'btdm_vnd_offload_task_register': (1,),
    'hci_le_ext_create_con_cmd_upk': (0,),
    'hci_le_set_ext_adv_en_cmd_upk': (0,),
    'hci_le_set_ext_scan_param_cmd_upk': (0,),
    'hci_vendor_ble_ext_cmd_upk': (0,),
    'llm_util_check_mesh_adv_report_list': (0,),
    'r_co_util_unpack': (0,),
    'r_lld_adv_evt_canceled_cbk_hack': (0,),
    'r_llm_adv_rep_flow_control_check_eco': (0, 1),
    'r_rwip_lpcycles_2_hus': (1,),
    'rw_crypto_aes_encrypt_sync': (0, 1, 3),
}
