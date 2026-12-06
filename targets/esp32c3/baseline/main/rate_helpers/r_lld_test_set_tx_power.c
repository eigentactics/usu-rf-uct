/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_power_fn)(uint32_t, void *);
typedef rf_power_fn rf_power_slot __attribute__((__may_alias__));
typedef uint32_t (*plf_base_fn)(uint32_t);

static plf_base_fn load_plf_base_fn(void)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    return (plf_base_fn)((void *volatile *)table)[47];
}

uint32_t r_lld_test_set_tx_power(void *selector, uint32_t power)
{
    rf_power_fn set_power = *(const volatile rf_power_slot *)(rwip_rf + 28);
    uint32_t rf_result = set_power(power, selector);

    uint32_t first_base = load_plf_base_fn()(1024u);
    uint32_t offset = (uint32_t)(uintptr_t)selector * 90u + 24u;
    plf_base_fn get_second_base = load_plf_base_fn();

    uint32_t first_addr = first_base + offset;
    uint16_t old_value = *(volatile uint16_t *)(uintptr_t)first_addr;

    uint32_t second_base = get_second_base(1024u);
    uint32_t second_addr = second_base + offset;
    *(volatile uint16_t *)(uintptr_t)second_addr =
        (uint16_t)((old_value & 0xff00u) | rf_result);

    return second_addr;
}
