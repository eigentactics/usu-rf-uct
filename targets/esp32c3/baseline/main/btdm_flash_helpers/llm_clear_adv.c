/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *p_llm_env;

extern uint32_t r_llm_adv_hdl_to_id(uint32_t handle, uint32_t flag);
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_llm_adv_set_release_hack(uint32_t id);

uint8_t llm_clear_adv(void)
{
    unsigned char *env = p_llm_env;

    if (env[215] == 2)
        return 12;

    env[215] = 1;

    uint32_t id = r_llm_adv_hdl_to_id(255, 0);
    const unsigned char *opts = r_sdk_config_get_opts();

    if (id >= opts[13])
        return 0;

    env = p_llm_env;
    /* The table pointer at offset 8 is a little-endian RV32 word. */
    uint32_t table_addr = (uint32_t)env[8]
                        | ((uint32_t)env[9] << 8)
                        | ((uint32_t)env[10] << 16)
                        | ((uint32_t)env[11] << 24);
    const unsigned char *table = (const unsigned char *)(uintptr_t)table_addr;
    uint32_t state = table[68u * id + 64u];

    if (state == 1) {
        r_llm_adv_set_release_hack(id);
        return 0;
    }

    r_ble_log_internal_x1(0x802e01b5u, (state << 16) | (id << 8) | 12u);
    return 12;
}
