/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct ble_log_ctrl_state {
    uint32_t reserved[6];
    uint32_t module_mask;
    uint32_t *module_types;
};

/* The link must resolve this name to the original anchor storage. */
extern struct ble_log_ctrl_state *ble_log_ctrl_anchor __asm__("w59_ble_log_LANCHOR2");

int r_ble_log_ctrl_mod_type(uint32_t module, uint32_t type)
{
    struct ble_log_ctrl_state *state = ble_log_ctrl_anchor;
    if (state == 0)
        return -1;

    uint32_t *types = state->module_types;
    if (types == 0)
        return -1;

    if (module > 15u)
        return -2;

    if ((state->module_mask & (UINT32_C(1) << module)) == 0)
        return -3;

    types[module] = type;
    return 0;
}
