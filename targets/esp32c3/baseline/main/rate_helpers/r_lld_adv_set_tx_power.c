/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_power_fn)(uint32_t, void *)
    __attribute__((__may_alias__));
typedef uint32_t (*plf_base_fn)(uint32_t);
typedef uint16_t adv_halfword __attribute__((__may_alias__));

uint32_t r_lld_adv_set_tx_power(void *adv, uint32_t power)
{
    rf_power_fn set_power =
        *(rf_power_fn volatile *)(void *)(rwip_rf + 28);
    uint32_t rf_value = set_power(power, adv);

    void **table = *(void **volatile *)&r_plf_funcs_p;
    plf_base_fn get_base = (plf_base_fn)((void *volatile *)table)[47];
    uint32_t read_base = get_base(1024u);
    uint32_t offset = (uint32_t)(uintptr_t)adv * 90u + 24u;

    table = *(void **volatile *)&r_plf_funcs_p;
    get_base = (plf_base_fn)((void *volatile *)table)[47];
    uint16_t previous =
        *(volatile adv_halfword *)(uintptr_t)(read_base + offset);

    uint32_t write_addr = get_base(1024u) + offset;
    *(volatile adv_halfword *)(uintptr_t)write_addr =
        (uint16_t)((previous & 0xff00u) | rf_value);

    return write_addr;
}
