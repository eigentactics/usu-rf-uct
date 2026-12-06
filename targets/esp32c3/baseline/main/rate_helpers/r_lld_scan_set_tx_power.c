/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_callback_t)(uint32_t, uint32_t)
    __attribute__((__may_alias__));
typedef uint32_t (*plf_callback_t)(uint32_t);
typedef uint16_t register_halfword_t __attribute__((__may_alias__));

static inline plf_callback_t load_plf_callback(void)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    return (plf_callback_t)((void *volatile *)table)[47];
}

uint32_t r_lld_scan_set_tx_power(uint32_t index, uint32_t power)
{
    rf_callback_t rf_callback =
        *(rf_callback_t const volatile *)(rwip_rf + 28);
    uint32_t setting = rf_callback(power, index);

    uint32_t read_base = load_plf_callback()(1024u);
    plf_callback_t write_base_callback = load_plf_callback();
    uint32_t offset = index * 90u + 24u;
    uint16_t previous =
        *(volatile register_halfword_t *)(uintptr_t)(read_base + offset);

    uint32_t address = write_base_callback(1024u) + offset;
    *(volatile register_halfword_t *)(uintptr_t)address =
        (uint16_t)((previous & 0xff00u) | setting);
    return address;
}
