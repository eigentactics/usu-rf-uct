/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t llm_hdl_to_id(uint8_t handle, uint32_t arg1);
extern void lld_le_pkt_err_get(uint32_t id, uint32_t *count, uint32_t arg);

uint32_t esp_ble_get_rxerr_cnt(uint32_t handle, uint32_t arg1,
                              uint32_t count_addr, uint32_t arg)
{
    uint32_t extra = 0;

    uint32_t id = llm_hdl_to_id((uint8_t)handle, arg1);
    typedef const uint8_t *(*platform_fn)(uint32_t);
    platform_fn get_config = (platform_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *config = get_config(id);

    if (id >= config[13])
        return 1;

    uint32_t *count = (uint32_t *)(uintptr_t)count_addr;
    lld_le_pkt_err_get(id, count, arg);

    if (handle == 1 || handle == 2) {
        lld_le_pkt_err_get(handle == 1 ? 11u : 10u, &extra, 0);
        *count += extra;
    }

    return 0;
}
