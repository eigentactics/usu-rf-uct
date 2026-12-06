/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*word_fn)(uint32_t);
typedef void (*diagnostic_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*queue_fn)(void *, void *);

uint32_t r_ble_util_buf_rx_free(uint32_t rx_addr, uint32_t buf)
{
    const uint32_t index =
        (uint8_t)((rx_addr + UINT32_C(0xffff87fb)) >> 10);

    if (index > 8u) {
        ((diagnostic_fn)r_plf_funcs_p[3])(index, rx_addr,
                                        "ble_util_buf.c", 291u);
    }

    const uint32_t mapped = ((word_fn)r_plf_funcs_p[47])(rx_addr);
    if (mapped != buf) {
        if (buf == 0u) {
            buf = ((word_fn)r_plf_funcs_p[47])(rx_addr);
        }
        return ((word_fn)r_osi_funcs_p[31])(buf - 5u);
    }

    ((word_fn)r_osi_funcs_p[5])(mapped);

    const uintptr_t env = (uintptr_t)p_ble_util_buf_env;
    ((queue_fn)r_modules_funcs_p[17])(
        (void *)(env + 8u),
        (void *)(env + (index + 24u) * 8u));

    const uint32_t result = ((word_fn)r_ip_funcs_p[169])(0u);
    return ((word_fn)r_osi_funcs_p[6])(result);
}
