/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t llm_hdl_to_id(uint8_t handle, uint32_t arg1);
extern uint32_t lld_le_pkt_err_clear(uint32_t id);

uint32_t esp_ble_clear_all_rxerr_cnt(uint32_t handle, uint32_t arg1)
{
    uint32_t id = llm_hdl_to_id((uint8_t)handle, arg1);

    /* The original indirect call leaves id in a0. */
    typedef const uint8_t *(*platform_fn_t)(uint32_t);
    platform_fn_t platform_fn = (platform_fn_t)r_plf_funcs_p[14];
    const uint8_t *config = platform_fn(id);

    if (id >= config[13])
        return 1;

    return lld_le_pkt_err_clear(id);
}
