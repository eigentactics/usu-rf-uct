# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Results the real libphy callees return, for the wave43/wave44 stub-domain labels (libphy stub audit,
evidence/c3-snowball-08/libphy-stubs): tools/stub_retsets.py over the pinned retail archives, exact sets
(no load, entry or indirect marker) of callees whose result some caller reads (per call site, retail
disassembly). start_tx_tone_step is left out: its constant result (a register mask) is never read."""

STUB_RETURNS = {
    "ant_btrx_cfg": frozenset({0xff00ffff}),
    "phy_get_rf_cal_version": frozenset({0x4d3}),
    "rf_cal_data_backup": frozenset({0x0}),
    "rom_phy_dig_reg_backup": frozenset({0x15}),
    "tsens_dac_to_index": frozenset({0x0, 0x1, 0x2, 0x3, 0x4, 0x5}),
    "wait_freq_set_busy": frozenset({0x0, 0x1}),
}

# Bodies whose stubs use per-call sequence models (wave43 STATUS_SEQ / FTM_SEQ): results there come
# from the sequence, not the slot, so their cases are not checked against the slot.
SEQUENCE_MODEL_BODIES = frozenset({"ram2_rfpll_cap_correct", "phy_ftm_delay_cal"})
