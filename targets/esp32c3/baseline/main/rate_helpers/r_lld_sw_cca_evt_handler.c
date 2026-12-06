/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*rv32_word_fn)(uint32_t);

uint32_t r_lld_sw_cca_evt_handler(void)
{
    uint32_t result = ((rv32_word_fn)r_modules_funcs_p[59])(13u);

    /* The tail call receives a0 as left by the first call. */
    return ((rv32_word_fn)r_ip_funcs_p[298])(result);
}
