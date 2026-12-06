/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *get_rxctrl_addr(void *, void *);
extern void **g_phyFuns;

typedef uint32_t rx_word_t __attribute__((__may_alias__));
typedef uint32_t (*rx_freq_fn)(uint32_t, uint32_t);

uint32_t get_rx_freq_local(void *arg0, void *arg1)
{
    const volatile rx_word_t *ctrl = get_rxctrl_addr(arg0, arg1);
    uint32_t word0 = ctrl[0];
    uint32_t code;

    if ((word0 & 0xc000u) != 0u)
        code = ((word0 >> 10) & 0x30u) + (ctrl[1] & 0x7fu);
    else
        code = (word0 >> 8) & 0x1fu;

    void **table = *(void **volatile *)&g_phyFuns;
    uint32_t word4 = ctrl[4];
    rx_freq_fn fn = (rx_freq_fn)((void *volatile *)table)[55];

    return fn(code, word4);
}
