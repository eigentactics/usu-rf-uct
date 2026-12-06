/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];

typedef const uint8_t *h4tl_eif_ptr __attribute__((__may_alias__));
typedef uint32_t (*h4tl_flow_off_fn)(void) __attribute__((__may_alias__));
typedef void (*h4tl_flow_on_fn)(void) __attribute__((__may_alias__));

uint32_t r_h4tl_stop(void)
{
    const uint8_t *eif = *(const h4tl_eif_ptr *)(const void *)h4tl_env;
    uint32_t result = (*(const h4tl_flow_off_fn *)(const void *)(eif + 12))();

    if (result == 0) {
        eif = *(const h4tl_eif_ptr *)(const void *)h4tl_env;
        (*(const h4tl_flow_on_fn *)(const void *)(eif + 8))();
    }

    return result;
}
