/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*report_fn)(uint32_t, void *, const char *, uint32_t);
typedef uint32_t (*release_fn)(void *);
typedef void (*enter_fn)(uint32_t);
typedef uint32_t (*enqueue_fn)(void *, void *);
typedef uint32_t (*leave_fn)(uint32_t);

uint32_t r_ble_util_buf_adv_tx_free(void *buf)
{
    uint32_t addr = (uint32_t)(uintptr_t)buf;
    uint32_t index = (uint8_t)((addr - UINT32_C(0x2400)) >> 11);

    if (index > 9u) {
        ((report_fn)r_plf_funcs_p[3])(index, buf, "ble_util_buf.c", 478u);
    }

    uint32_t release_result = ((release_fn)r_plf_funcs_p[45])(buf);
    ((enter_fn)r_osi_funcs_p[5])(release_result);

    unsigned char *env = p_ble_util_buf_env;
    uint32_t enqueue_result =
        ((enqueue_fn)r_modules_funcs_p[17])(env + 24u,
                                           env + 8u * (index + 45u));

    return ((leave_fn)r_osi_funcs_p[6])(enqueue_result);
}
