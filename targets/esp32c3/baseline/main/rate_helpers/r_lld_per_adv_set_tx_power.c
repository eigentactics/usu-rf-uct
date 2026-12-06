/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_power_fn)(uint32_t, void *)
    __attribute__((__may_alias__));
typedef uint32_t (*plf_lookup_fn)(uint32_t);
typedef uint16_t reg16_t __attribute__((__may_alias__));

uint32_t r_lld_per_adv_set_tx_power(void *adv, uint32_t power)
{
    rf_power_fn convert =
        *(rf_power_fn volatile *)(void *)(rwip_rf + 28u);
    uint32_t encoded = convert(power, adv);

    plf_lookup_fn lookup =
        (plf_lookup_fn)((void *volatile *)r_plf_funcs_p)[47];
    uint32_t read_base = lookup(1024u);
    uint32_t offset = (uint32_t)(uintptr_t)adv * 90u + 24u;

    lookup = (plf_lookup_fn)((void *volatile *)r_plf_funcs_p)[47];
    uint16_t old_value =
        *(volatile reg16_t *)(uintptr_t)(read_base + offset);

    uint32_t write_addr = lookup(1024u) + offset;
    *(volatile reg16_t *)(uintptr_t)write_addr =
        (uint16_t)((old_value & 0xff00u) | encoded);

    return write_addr;
}
