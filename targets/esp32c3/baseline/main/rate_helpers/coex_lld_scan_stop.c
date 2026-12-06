/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_evt_end_reason[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t coex_schm_ble_scan_stop_interval_num_get(
    uint32_t interval, uint32_t window, uint32_t timestamp,
    uint32_t *adjustment);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uintptr_t alias_uptr __attribute__((__may_alias__));

static uint32_t scan_stop_impl(uint32_t result)
    __asm__("coex_lld_scan_stop_impl")
    __attribute__((__used__, __noinline__, __section__(C3_BTDM_SECTION(".iram1.11", ".text.coex_lld_scan_stop"))));

static uint32_t scan_stop_impl(uint32_t result)
{
    for (unsigned i = 0; i < 2; ++i) {
        uintptr_t slots = *(volatile alias_uptr *)lld_scan_env;
        uintptr_t entry = *(volatile alias_uptr *)(slots + 4u * i);
        if (entry == 0)
            continue;

        unsigned state = *(volatile uint8_t *)(entry + 60u);
        if (state == 0) {
            ((void (*)(void *, uint32_t))r_ip_funcs_p[430])(
                (void *)entry, 0);
            ((void (*)(uint32_t))r_ip_funcs_p[454])(0);

            uint32_t timestamp = *(volatile alias_u32 *)(entry + 4u);
            uint32_t window = *(volatile alias_u16 *)(entry + 50u);
            uint32_t interval = *(volatile alias_u16 *)(entry + 48u);
            uint32_t adjustment = 0;
            uint32_t intervals = coex_schm_ble_scan_stop_interval_num_get(
                interval, window, timestamp, &adjustment);

            interval = *(volatile alias_u16 *)(entry + 48u);
            uint32_t delta = adjustment;
            timestamp = *(volatile alias_u32 *)(entry + 4u);
            *(volatile alias_u32 *)(entry + 4u) =
                (timestamp + 2u * (interval * intervals + delta)) &
                UINT32_C(0x0ffffffe);
            window = *(volatile alias_u16 *)(entry + 50u);
            *(volatile alias_u32 *)(entry + 36u) = window - delta;

            result = ((uint32_t (*)(void *))r_ip_funcs_p[428])(
                (void *)entry);
        } else if (state == 1) {
            unsigned index = *(volatile uint8_t *)(entry + 56u);
            result = ((uint32_t (*)(uint32_t))r_plf_funcs_p[47])(1024u);

            uintptr_t control = (uintptr_t)result + 32u + 90u * index;
            *(volatile alias_u16 *)control = 1;

            volatile alias_u32 *reg =
                (volatile alias_u32 *)(uintptr_t)UINT32_C(0x60031000);
            uint32_t value = *reg;
            *reg = (value & UINT32_C(0xfeffffff)) | UINT32_C(0x01000000);
            *(volatile alias_u32 *)lld_scan_evt_end_reason = 1;
        }
    }

    return result;
}

/* If neither slot invokes a callback, the original returns incoming a0. */
__attribute__((__naked__, __section__(C3_BTDM_SECTION(".iram1.11", ".text.coex_lld_scan_stop"))))
uint32_t coex_lld_scan_stop(void)
{
    __asm__("tail coex_lld_scan_stop_impl");
}
