/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

static const uint8_t aes_k3_id64[5] = {0x01, 0x34, 0x36, 0x64, 0x69};

uint32_t r_aes_k3_continue(void *context, uint32_t source)
{
    typedef uint32_t (*check_fn)(void *, uint32_t);
    typedef void (*continue_fn)(void *, void *, const uint8_t *, uint32_t);

    uint8_t *state = context;
    check_fn check = (check_fn)r_modules_funcs_p[208];
    uint32_t result = check(context, source);

    if (result == 0 || state[52] == 0)
        return result;

    void *key = memcpy(state + 53, (const void *)(uintptr_t)source, 16);
    void **modules = r_modules_funcs_p;
    state[52] = 0;

    continue_fn next = (continue_fn)modules[209];
    next(context, key, aes_k3_id64, 5);
    return 0;
}
