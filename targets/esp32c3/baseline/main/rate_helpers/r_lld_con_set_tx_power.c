/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_power_fn)(uint32_t, uint32_t);
typedef uint32_t (*platform_addr_fn)(uint32_t);
typedef rf_power_fn rf_power_slot __attribute__((__may_alias__));

uint32_t r_lld_con_set_tx_power(uint32_t link_id, uint32_t power)
{
    rf_power_fn select_power = *(const rf_power_slot *)(rwip_rf + 28);
    uint32_t selected = select_power(power, link_id);

    platform_addr_fn get_addr =
        (platform_addr_fn)((void *volatile *)r_plf_funcs_p)[47];
    uint32_t read_base = get_addr(1024u);
    uint32_t offset = link_id * 90u + 24u;

    get_addr = (platform_addr_fn)((void *volatile *)r_plf_funcs_p)[47];
    uint16_t old_value =
        *(volatile uint16_t *)(uintptr_t)(read_base + offset);

    uint32_t write_addr = get_addr(1024u) + offset;
    *(volatile uint16_t *)(uintptr_t)write_addr =
        (uint16_t)((old_value & 0xff00u) | selected);

    return write_addr;
}
