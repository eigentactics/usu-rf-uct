/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_osi_funcs_p;

uint32_t r_ble_util_buf_env_deinit(void)
{
    register uint32_t result __asm__("a0") =
        (uint32_t)(uintptr_t)p_ble_util_buf_env;

    if (result != 0) {
        void *callback = r_osi_funcs_p[31];

        /* Keep the raw a0 value left by the callback, even if it returns void. */
        __asm__ volatile (
            "jalr ra, 0(%1)"
            : "+r"(result)
            : "r"(callback)
            : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
              "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory"
        );
    }

    *(void *volatile *)&p_ble_util_buf_env = 0;
    return result;
}
