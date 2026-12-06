# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wrong-C mutants of the C3 reconstructions that validate a fixture only after name adaptation.

Integrator rule (2026-12-04): an adapted source counts as a fixture validation only if the fixture
accepts it AND rejects its wrong-C mutants.  Each entry is {label: (old, new)} (or a tuple of such
pairs) on the text of the C3 source, before the name substitutions are applied (c3trial.py).
"""
MUTANTS = {
    "bt_track_pll_cap": {
        "tracker called twice": ("return ram1_bt_track_pll_cap();", "ram1_bt_track_pll_cap();\n    return ram1_bt_track_pll_cap();"),
        "tracker not called": ("return ram1_bt_track_pll_cap();", "return 0;"),
    },
    "ram_tsens_temp_read": {
        "temperature code not stored": ("    phy_param.temp_code = (int16_t)value;\n", ""),
        "stores the code plus one": ("(int16_t)value;", "(int16_t)(value + 1);"),
        "sensor read twice": ("uint32_t value = phy_get_tsens_value();", "uint32_t value = (phy_get_tsens_value(), phy_get_tsens_value());"),
    },
    "coex_dbg_output": {
        "arguments swapped": ("((int)event, (int)sig)", "((int)sig, (int)event)"),
        "test inverted": ("!= NULL", "== NULL"),
        "event plus one": ("(int)event,", "(int)event + 1,"),
    },
    "coex_set_gpio_debug_cb": {
        "stores NULL": ("s_coex_gpio_debug_cb = cb;", "s_coex_gpio_debug_cb = 0;"),
        "nothing stored": ("    s_coex_gpio_debug_cb = cb;\n", "    (void)cb;\n"),
    },
    "phy_get_tsens_value": {
        "sensor read twice": ("return tsens_temp_read1();", "tsens_temp_read1();\n    return tsens_temp_read1();"),
        "sensor not read": ("return tsens_temp_read1();", "return 0;"),
    },
}
