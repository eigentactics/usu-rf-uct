/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern uint8_t rf_2_ble_chan_tab[40];
extern void **r_ip_funcs_p;

typedef uint32_t (*cca_call2_t)(uint32_t, uint32_t);
typedef uint32_t (*cca_call3_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_cca_hw_handle(uint32_t arg, uint32_t rf_chan)
{
    uint32_t ble_chan = rf_2_ble_chan_tab[rf_chan];
    const volatile uint8_t *state =
        (const volatile uint8_t *)(uintptr_t)p_lld_cca;

    if (state[8] != ble_chan)
        return arg;

    uint32_t sample = ((cca_call2_t)r_ip_funcs_p[612 / 4])(arg, rf_chan);

    state = (const volatile uint8_t *)(uintptr_t)p_lld_cca;
    uint32_t result;
    if ((*(const volatile uint16_t *)(state + 4) & 0x10u) != 0u) {
        ((cca_call3_t)r_ip_funcs_p[2476 / 4])(arg, ble_chan, sample);
        result = ((cca_call2_t)r_ip_funcs_p[2488 / 4])(ble_chan, sample);
    } else {
        result = ((cca_call2_t)r_ip_funcs_p[2480 / 4])(arg, ble_chan);
    }

    state = (const volatile uint8_t *)(uintptr_t)p_lld_cca;
    uint16_t limit = *(const volatile uint16_t *)(state + 14);
    uint16_t count = *(const volatile uint16_t *)(state + 16);
    if (count < limit)
        return ((cca_call2_t)r_ip_funcs_p[2484 / 4])(ble_chan, sample);

    return result;
}
