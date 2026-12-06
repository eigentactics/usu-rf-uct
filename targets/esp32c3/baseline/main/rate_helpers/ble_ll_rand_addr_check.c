/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern uint8_t co_null_bdaddr[];

uint32_t ble_ll_rand_addr_check(void)
{
    const unsigned char *env = p_llm_env;

    if (env == NULL)
        return 0;

    return memcmp(env + 18, co_null_bdaddr, 6) != 0;
}
