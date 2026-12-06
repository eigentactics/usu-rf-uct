/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*k4_check_fn)(void *, void *);
typedef void (*k4_start_fn)(void *, void *, const uint8_t *, uint32_t);

static const uint8_t aes_k4_id6[4] = {0x01, 0x36, 0x64, 0x69};

uint32_t r_aes_k4_continue(void *context, void *result)
{
    uint8_t *ctx = context;
    uint8_t *out = result;
    k4_check_fn check = (k4_check_fn)r_modules_funcs_p[832 / 4];
    uint32_t status = check(context, result);

    if (status == 0)
        return 0;

    if (ctx[52] == 0) {
        out[0] &= 0x3f;
        return status;
    }

    void *key = memcpy(ctx + 53, result, 16);
    void **modules = r_modules_funcs_p;
    ctx[52] = 0;
    k4_start_fn start = (k4_start_fn)modules[836 / 4];
    start(context, key, aes_k4_id6, 4);
    return 0;
}
