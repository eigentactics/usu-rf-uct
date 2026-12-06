/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_hook_act_id_map[];
extern uint8_t s_ble_st_group_map[];
extern uint8_t coex_hook_wifi_sleep_flag[];
extern uint8_t bt_rf_coex_hooks[];
extern void **bt_rf_coex_hooks_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t bt_rf_coex_hook_register(void)
{
    /* The original leaves the incoming RV32 return register unchanged. */
    register uint32_t incoming_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(incoming_a0) : : "memory");

    *(volatile alias_u16 *)(coex_hook_act_id_map) = 0;

    *(volatile alias_u32 *)(s_ble_st_group_map + 0) = 0;
    *(volatile alias_u32 *)(s_ble_st_group_map + 4) = 0;
    *(volatile alias_u16 *)(s_ble_st_group_map + 8) = 0;

    volatile uint8_t *flags = coex_hook_wifi_sleep_flag;
    for (unsigned int i = 0; i < 9; ++i) {
        flags[2 * i + 1] = (uint8_t)(i != 0);
        flags[2 * i] = 0;
    }

    __asm__ volatile ("" : : : "memory");
    bt_rf_coex_hooks_p = (void **)bt_rf_coex_hooks;

    return incoming_a0;
}
