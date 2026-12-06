/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_prog_delay[];

uint32_t r_lld_cca_lbt_handle(uint32_t time)
{
    typedef void (*cca_callback_t)(int32_t);
    typedef uintptr_t (*platform_callback_t)(uint32_t);

    uintptr_t env = (uintptr_t)p_lld_cca;
    uint8_t index = *(volatile uint8_t *)(env + 8u);
    uintptr_t entry_base = *(volatile uint32_t *)(env + 40u);
    uintptr_t entry = entry_base + 12u * index;
    cca_callback_t cca_callback = (cca_callback_t)r_ip_funcs_p[607];
    uint16_t config = *(volatile uint16_t *)(env + 4u);

    if (((config >> 8) & 0x0fu) == 2u) {
        cca_callback(0);
        uint8_t flags = *(volatile uint8_t *)entry;
        *(volatile uint8_t *)entry = (uint8_t)(flags & 0x7fu);
    } else {
        int32_t arg = *(volatile int8_t *)(env + 7u);
        cca_callback(arg);
    }

    env = (uintptr_t)p_lld_cca;
    config = *(volatile uint16_t *)(env + 4u);
    if ((config >> 12) == 1u) {
        uint8_t slot = *(volatile uint8_t *)(env + 13u);
        uint16_t start = *(volatile uint16_t *)(env + 16u);
        uint16_t end = *(volatile uint16_t *)(env + 20u);
        uint16_t delta = (uint16_t)(start - end);
        platform_callback_t platform_callback =
            (platform_callback_t)r_plf_funcs_p[47];
        uintptr_t base = platform_callback(1024u);
        *(volatile uint16_t *)(base + 90u * slot + 32u) = delta;
    }

    uint32_t scheduled = time + (uint32_t)rwip_prog_delay[0] - 1u;
    uint8_t flags = *(volatile uint8_t *)entry;
    *(volatile uint32_t *)(entry + 4u) = scheduled;
    *(volatile uint8_t *)entry = (uint8_t)((flags & 0xf5u) | 0x41u);
    return scheduled;
}
